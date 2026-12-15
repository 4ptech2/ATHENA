// ATHENA's start module, for BlueForce's launcher (KB-2, D182; docs/athena-component.md, "How BlueForce starts it").
//
// BlueForce loads it from its ATHENA folder, athena\app\blueforce\athena_start.mjs:
//
//     import { startAthena, stopOnExit } from '<BlueForce>/athena/app/blueforce/athena_start.mjs';
//     const athena = await startAthena({ athena: '<BlueForce>\\athena', data: '<ATHENA data folder>', log: '...' });
//     stopOnExit(athena);
//     // BlueForce's own server sends every request under /athena/ to athena.proxy(req, res)
//
// It uses Node's own modules only (no npm, no fetch, nothing newer than Node 16.17), so the same file runs in
// Electron 22 (Node 16) and Electron 45 (Node 22). It never throws for a problem it expects: `state` and `reason` say
// what happened, and BlueForce works on without ATHENA.
//
// ATHENA listens on 127.0.0.1 only and refuses every request without the key this module makes at each start. The
// key stays in this process: never in a log, a reason or the run file, and never in the page, which reaches ATHENA
// through proxy().

import { spawn, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

export const PORT = 5185;
export const API = Object.freeze([4]);   // the API versions of reader/cv_service.py this module knows
// The calls BlueForce's page may make through proxy(): the built calls of the contract (docs/athena-component.md),
// as reader/cv_service.py serves them. tests/test_athena_start.py keeps the three in step.
export const CALLS = Object.freeze(['GET /health', 'POST /read', 'POST /checked', 'POST /fill/xlsx', 'POST /fill/docx',
  'POST /ready', 'POST /ready/xlsx']);
export const MAX_BODY = 64 * 1024 * 1024;   // bytes, as reader/cv_service.py's MAX_BODY
const RUN_FILE = 'athena-run.json';
const KEY_FILE = /^athena-key-[0-9a-f]{16}\.txt$/;
const LEFTOVER = /^(athena-key-[0-9a-f]{16}\.txt|athena-run\.json(\.[0-9a-f]{12}\.tmp)?)$/;
const KEY = /^[0-9a-f]{64}$/;
// Never passed on to ATHENA's Python: they would point it, or the reader, at another Python's files or Tesseract.
const HIDDEN = new Set(['PYTHONHOME', 'PYTHONPATH', 'TESSDATA_PREFIX', 'TESSERACT_EXE']);
const LOOPBACK = /^(127\.0\.0\.1|localhost)(:\d{1,5})?$/i;
const LOG_LIMIT = 5 * 1024 * 1024;   // bytes: a longer log becomes <log>.old at the next start
const WINDOWS = process.platform === 'win32';

// Start ATHENA, or use the one this BlueForce started before. Options:
//   athena     the athena\ folder in BlueForce's folder
//   data       this computer's ATHENA data folder (outside athena\, which an update replaces)
//   root       the worker documents folder, whose files ATHENA may read by path (optional)
//   origin     BlueForce's page origin, such as http://localhost:5182, if the page calls ATHENA directly (optional;
//              not needed when the page goes through proxy())
//   port       5185
//   keyFolder  where the key file and the run file go: %LOCALAPPDATA%\BlueForce\athena on Windows,
//              ~/.blueforce/athena elsewhere; one ATHENA per key folder
//   log        ATHENA's log file, appended to (default: athena.log in the data folder)
//   waitMs     how long ATHENA may take to answer, 30000
//   apis       the API versions this BlueForce knows, [4]
//   python     tests only: the Python to run instead of athena\python\python.exe
// The answer: { state, reason, health, adopted, log, port, headers(), proxy(req, res), stop() }. state is ready,
// missing (no ATHENA here, or not whole), too-old (an API this BlueForce does not know), stranger (something else
// answers on the port) or failed, and stopped after stop().
export function startAthena(options) {
  return Athena.start(options || {});
}

// Stop ATHENA when this process ends: at its exit (synchronously, as Node's exit allows), and on Ctrl+C, a stop or a
// closed console (SIGINT, SIGTERM, SIGHUP, and SIGBREAK on Windows). A launcher killed outright runs none of these:
// then ATHENA stops by itself, as it watches the process that started it (--parent-pid). Gives a function that undoes
// this.
export function stopOnExit(athena) {
  return Athena.stopOnExit(athena);
}

class Athena {
  state = 'failed';
  reason = '';
  health = null;   // the last /health answer
  adopted = false;   // true when this is the ATHENA this BlueForce started earlier, still running
  log = null;
  port = PORT;
  #key = null;
  #keyFile = null;
  #keyFolder = null;
  #origin = null;
  #child = null;
  #pid = null;
  #stopping = null;

  static async start(options) {
    const athena = new Athena();
    try {
      await athena.#start(options);
    } catch (error) {
      try {
        await athena.#end();
      } catch (ignored) {
        // ending it is all that is left to try
      }
      athena.#set('failed', `ATHENA could not start (${nameOf(error)}).`);
    }
    return athena;
  }

  // The header BlueForce's own server-side calls send to ATHENA; the page uses proxy() and never sees it.
  headers() {
    return this.state === 'ready' && this.#key ? { 'X-Reader-Token': this.#key } : {};
  }

  // Stop ATHENA: only the process this module started, or for an earlier one it adopted, the process that answers
  // with this key and names itself. Waits up to 10 s, then removes the key file and the run file. Twice is fine.
  stop() {
    if (!this.#stopping) this.#stopping = this.#stop();
    return this.#stopping;
  }

  // For BlueForce's server: a request under /athena/ goes to ATHENA with the key, if it is one of CALLS and comes
  // from BlueForce's own page. Its answer streams back.
  proxy(req, res) {
    try {
      this.#proxy(req, res);
    } catch (error) {
      refuse(res, 500, `ATHENA's proxy failed (${nameOf(error)}).`);
    }
  }

  static stopOnExit(athena) {
    const now = () => athena.#stopNow();
    const signals = ['SIGINT', 'SIGTERM', 'SIGHUP'].concat(WINDOWS ? ['SIGBREAK'] : []);
    const undo = () => {
      process.removeListener('exit', now);
      for (const signal of signals) process.removeListener(signal, onSignal);
    };
    const onSignal = (signal) => {
      now();
      undo();
      if (process.listenerCount(signal) === 0) {   // nobody else handles it: end as the signal would have
        try {
          process.kill(process.pid, signal);
        } catch (error) {
          process.exit(1);
        }
      }
    };
    process.once('exit', now);
    for (const signal of signals) process.once(signal, onSignal);
    return undo;
  }

  #set(state, reason) {
    this.state = state;
    this.reason = reason;
  }

  async #start(o) {
    const port = o.port === undefined ? PORT : o.port;
    const waitMs = o.waitMs === undefined ? 30000 : o.waitMs;
    const apis = o.apis === undefined ? API.slice() : o.apis;
    if (!Number.isInteger(port) || port < 1 || port > 65535) return this.#set('failed', 'The port is a number from 1 to 65535.');
    if (typeof waitMs !== 'number' || !(waitMs > 0)) return this.#set('failed', 'waitMs is a number of milliseconds above 0.');
    if (!Array.isArray(apis) || !apis.length || !apis.every(Number.isInteger)) {
      return this.#set('failed', 'apis lists the API versions this BlueForce knows, such as [4].');
    }
    this.port = port;

    // 1. Is ATHENA there?
    if (typeof o.athena !== 'string' || !o.athena) return this.#set('failed', 'No ATHENA folder was given.');
    const home = path.resolve(o.athena);
    const python = o.python === undefined ? path.join(home, 'python', 'python.exe') : o.python;
    const script = path.join(home, 'app', 'reader', 'cv_service.py');
    const manifest = readJson(path.join(home, 'MANIFEST.json'), 4 * 1024 * 1024);
    if (!manifest || manifest.component !== 'ATHENA' || !isFile(script) || (o.python === undefined && !isFile(python))) {
      return this.#set('missing', 'ATHENA is not in this copy of BlueForce, or is not whole.');
    }

    // 2. Folders: never inside athena\, which an update replaces.
    if (typeof o.data !== 'string' || !o.data) return this.#set('failed', 'No data folder was given for ATHENA.');
    const data = path.resolve(o.data);
    const keyFolder = o.keyFolder ? path.resolve(o.keyFolder) : defaultKeyFolder();
    if (!keyFolder) return this.#set('failed', "There is no folder for ATHENA's key: give keyFolder.");
    const log = path.resolve(o.log || path.join(data, 'athena.log'));
    const root = o.root ? path.resolve(o.root) : null;
    const own = real(home);
    for (const [what, folder] of [['data folder', data], ['worker documents folder', root], ['key folder', keyFolder],
      ['log', log]]) {
      if (folder && within(real(folder), own)) {
        return this.#set('failed', `ATHENA's ${what} must be outside ATHENA's own folder, which an update replaces.`);
      }
    }
    if (root && !isFolder(root)) return this.#set('failed', 'The worker documents folder was not found.');
    if (o.origin !== undefined && o.origin !== null &&
        !(typeof o.origin === 'string' && /^https?:\/\/[^\s/?#]+$/.test(o.origin))) {
      return this.#set('failed', 'origin is the page origin, such as http://localhost:5182.');
    }
    this.#origin = o.origin ? o.origin.toLowerCase() : null;
    this.#keyFolder = keyFolder;
    this.log = log;

    // 3. One copy: if something answers on the port, it is either the ATHENA this BlueForce started, or a stranger.
    const probe = await ask(port, null, 1000);
    if (probe.answer !== 'free') {
      if (!(await this.#adopt(probe, apis))) this.#set('stranger', `Something else is using port ${port}.`);
      return;
    }

    // 4. A fresh key. Nothing of ours runs on the port, so any key or run file left in the folder is stale.
    removeLeftovers(keyFolder);
    fs.mkdirSync(keyFolder, { recursive: true, mode: 0o700 });
    const key = crypto.randomBytes(32).toString('hex');
    const keyFile = path.join(keyFolder, `athena-key-${crypto.randomBytes(8).toString('hex')}.txt`);
    fs.writeFileSync(keyFile, key, { flag: 'wx', mode: 0o600 });
    this.#key = key;
    this.#keyFile = keyFile;

    // 5. Start it, its output into the log (a file: a full pipe can stop a server).
    fs.mkdirSync(data, { recursive: true });
    fs.mkdirSync(path.dirname(log), { recursive: true });
    keepLogShort(log);
    const args = ['-I', '-B', script, '--data', data, '--port', String(port), '--token-file', keyFile,
      '--parent-pid', String(process.pid)];
    if (root) args.push('--root', root);
    if (o.origin) args.push('--allow-origin', o.origin);
    const out = fs.openSync(log, 'a', 0o600);
    let child;
    try {
      child = spawn(python, args, { cwd: data, env: environment(), stdio: ['ignore', out, out], windowsHide: true });
    } finally {
      fs.closeSync(out);
    }
    this.#child = child;
    this.#pid = child.pid || null;
    let ended = null;
    const ending = new Promise((resolve) => {
      child.once('error', (error) => { ended = ended || { error }; resolve(); });
      child.once('exit', (code, signal) => { ended = ended || { code, signal }; resolve(); });
    });

    // 6. Healthy before use.
    const deadline = Date.now() + waitMs;
    for (;;) {
      if (ended) break;
      const answer = await ask(port, key, Math.max(1, Math.min(1000, deadline - Date.now())));
      if (ended) break;
      if (answer.status === 200 && answer.body && answer.body.ok === true && Number.isInteger(answer.body.api)) {
        this.health = answer.body;
        if (!apis.includes(answer.body.api)) {
          await this.#end();
          return this.#set('too-old', `This ATHENA speaks API ${answer.body.api}, and this BlueForce knows API ` +
            `${apis.join(', ')}: update them together.`);
        }
        writeRun(keyFolder, { pid: this.#pid, port, keyFile, started: new Date().toISOString() });
        child.once('exit', (code, signal) => {
          if (this.state === 'ready' && !this.#stopping) {
            this.#forget();
            this.#set('failed', `ATHENA stopped unexpectedly (exit code ${code === null ? signal : code}). Its log: ${log}`);
          }
        });
        return this.#set('ready', 'ATHENA is running.');
      }
      if (Date.now() >= deadline) {
        await this.#end();
        return this.#set('failed', `ATHENA did not answer within ${Math.ceil(waitMs / 1000)} s. Its log: ${log}`);
      }
      await Promise.race([pause(250), ending]);
    }
    this.#forget();
    if (ended.error) return this.#set('failed', `ATHENA's Python could not be started (${nameOf(ended.error)}).`);
    this.#set('failed', `ATHENA stopped while starting (exit code ${ended.code === null ? ended.signal : ended.code}). ` +
      `Its log: ${log}`);
  }

  // The port answers: adopt it only when it is the ATHENA the run file names, proved by its key. It refuses a call
  // without the key (so it holds one) and answers this one (so it holds this one).
  async #adopt(probe, apis) {
    if (probe.answer !== 'answered' || probe.status !== 401) return false;
    const run = readJson(path.join(this.#keyFolder, RUN_FILE), 64 * 1024);
    if (!run || run.port !== this.port || typeof run.keyFile !== 'string') return false;
    const keyFile = path.resolve(run.keyFile);
    if (!same(path.dirname(keyFile), this.#keyFolder) || !KEY_FILE.test(path.basename(keyFile))) return false;
    let key;
    try {
      key = fs.readFileSync(keyFile, 'utf8').trim();
    } catch (error) {
      return false;
    }
    if (!KEY.test(key)) return false;
    const answer = await ask(this.port, key, 2000);
    const body = answer.body;
    if (answer.status !== 200 || !body || body.ok !== true || !apis.includes(body.api)) return false;
    this.#key = key;
    this.#keyFile = keyFile;
    this.#pid = Number.isInteger(body.pid) && body.pid > 0 ? body.pid : null;
    this.health = body;
    this.adopted = true;
    this.#set('ready', 'ATHENA was already running, and this BlueForce uses it.');
    return true;
  }

  async #stop() {
    const child = this.#child;
    if (child && running(child)) {
      await this.#end();
    } else if (this.adopted && this.#pid && this.#key) {
      const answer = await ask(this.port, this.#key, 2000);   // still the ATHENA this key opens, in that process?
      if (answer.status === 200 && answer.body && answer.body.pid === this.#pid) await endProcess(this.#pid);
      this.#forget();
    } else {
      this.#forget();
    }
    if (this.state === 'ready') this.#set('stopped', 'ATHENA was stopped.');
  }

  // End the child this module started (by its process number, never by a program's name) and remove its files.
  async #end() {
    const child = this.#child;
    if (child && running(child)) {
      if (WINDOWS) {
        spawn(taskkill(), ['/PID', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' })
          .on('error', () => {});
      } else {
        child.kill('SIGTERM');
      }
      if (!(await exited(child, 10000)) && !WINDOWS) {
        child.kill('SIGKILL');
        await exited(child, 2000);
      }
    }
    this.#forget();
  }

  // At the process's exit, nothing can wait: end the child at once. An adopted ATHENA is left to the program that
  // started it, which it watches: its process number can't be checked again here.
  #stopNow() {
    const child = this.#child;
    if (child && running(child)) {
      if (WINDOWS) {
        spawnSync(taskkill(), ['/PID', String(child.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore', timeout: 10000 });
      } else {
        try {
          process.kill(child.pid, 'SIGTERM');
        } catch (error) {
          // it has ended already
        }
      }
      this.#forget();
      if (this.state === 'ready') this.#set('stopped', 'ATHENA was stopped.');
    }
  }

  // Remove this ATHENA's key file, and the run file when it names that key file; forget the key.
  #forget() {
    const keyFile = this.#keyFile;
    if (keyFile) {
      const run = path.join(this.#keyFolder, RUN_FILE);
      const recorded = readJson(run, 64 * 1024);
      if (recorded && typeof recorded.keyFile === 'string' && same(recorded.keyFile, keyFile)) removeFile(run);
      removeFile(keyFile);
    }
    this.#keyFile = null;
    this.#key = null;
  }

  #proxy(req, res) {
    const host = String(req.headers.host || '');
    if (!LOOPBACK.test(host)) return refuse(res, 400, 'Ask for 127.0.0.1 or localhost.');
    const origin = req.headers.origin;
    if ((origin !== undefined && origin.toLowerCase() !== this.#origin && origin.toLowerCase() !== `http://${host.toLowerCase()}`) ||
        String(req.headers['sec-fetch-site'] || '').toLowerCase() === 'cross-site') {
      return refuse(res, 403, 'This page may not use ATHENA.');
    }
    const url = String(req.url || '').split('?')[0];
    const call = url.startsWith('/athena/') ? url.slice('/athena'.length) : url;
    if (!CALLS.includes(`${req.method} ${call}`)) return refuse(res, 404, 'Not found.');
    if (this.state !== 'ready' || !this.#key) return refuse(res, 503, `ATHENA is not running (${this.state}).`);
    const headers = { Host: `127.0.0.1:${this.port}`, 'X-Reader-Token': this.#key };
    if (req.headers.accept) headers.Accept = req.headers.accept;
    if (req.method === 'POST') {
      const length = req.headers['content-length'];
      if (length === undefined || !/^\d{1,20}$/.test(length)) return refuse(res, 411, 'Content-Length is needed.');
      if (Number(length) > MAX_BODY) return refuse(res, 413, `At most ${MAX_BODY / (1024 * 1024)} MB at a time.`);
      headers['Content-Length'] = length;
      if (req.headers['content-type']) headers['Content-Type'] = req.headers['content-type'];
    }
    const upstream = http.request({ host: '127.0.0.1', port: this.port, method: req.method, path: call, headers, agent: false });
    upstream.on('response', (answer) => {
      const out = { 'Content-Type': answer.headers['content-type'] || 'application/json; charset=utf-8',
        'Cache-Control': 'no-store' };
      if (answer.headers['content-length'] !== undefined) out['Content-Length'] = answer.headers['content-length'];
      res.writeHead(answer.statusCode, out);
      answer.on('error', () => res.destroy());
      answer.pipe(res);
    });
    upstream.on('error', (error) => {
      if (res.headersSent) return res.destroy();
      if (error.code === 'ECONNREFUSED' && this.state === 'ready' && !this.#stopping) {
        this.#set('failed', 'ATHENA is no longer running.');
      }
      refuse(res, 503, 'ATHENA is not answering.');
    });
    res.on('close', () => {
      if (!res.writableFinished) upstream.destroy();   // the page went away: so does the call
    });
    if (req.method === 'POST') req.pipe(upstream);
    else upstream.end();
  }
}

// GET /health on 127.0.0.1:port, with the key if given. answer: free (nothing took the connection: on Windows a
// refused connection to this PC can take 2 s, so a connection not made in time counts as free too), answered (with
// status and body), silent (connected, no answer in time) or broken (connected, then cut).
function ask(port, key, waitMs) {
  return new Promise((resolve) => {
    let connected = false;
    let done = false;
    const headers = { Host: `127.0.0.1:${port}` };
    if (key) headers['X-Reader-Token'] = key;
    const request = http.request({ host: '127.0.0.1', port, method: 'GET', path: '/health', headers, agent: false });
    const finish = (result) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      request.destroy();
      resolve(result);
    };
    const timer = setTimeout(() => finish({ answer: connected ? 'silent' : 'free' }), waitMs);
    request.on('socket', (socket) => {
      if (!socket.connecting) connected = true;
      else socket.once('connect', () => { connected = true; });
    });
    request.on('error', () => finish({ answer: connected ? 'broken' : 'free' }));
    request.on('response', (response) => {
      const chunks = [];
      let size = 0;
      response.on('data', (chunk) => {
        size += chunk.length;
        if (size > 64 * 1024) finish({ answer: 'answered', status: response.statusCode, body: null });
        else chunks.push(chunk);
      });
      response.on('end', () => {
        let body = null;
        try {
          body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
        } catch (error) {
          body = null;
        }
        finish({ answer: 'answered', status: response.statusCode, body });
      });
      response.on('error', () => finish({ answer: 'answered', status: response.statusCode, body: null }));
    });
    request.end();
  });
}

function refuse(res, status, message) {
  if (res.headersSent) return res.destroy();
  const body = Buffer.from(JSON.stringify({ error: message }), 'utf8');
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Content-Length': body.length,
    'Cache-Control': 'no-store', Connection: 'close' });
  res.end(body);
}

function endProcess(pid) {   // an adopted ATHENA, after it named itself with this key
  if (WINDOWS) {
    spawnSync(taskkill(), ['/PID', String(pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore', timeout: 10000 });
    return until(() => !alive(pid), 10000);
  }
  try {
    process.kill(pid, 'SIGTERM');
  } catch (error) {
    return Promise.resolve(true);
  }
  return until(() => !alive(pid), 10000).then((gone) => {
    if (!gone) {
      try {
        process.kill(pid, 'SIGKILL');
      } catch (error) {
        // it has ended
      }
    }
    return gone;
  });
}

function alive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === 'EPERM';
  }
}

async function until(test, ms) {
  const deadline = Date.now() + ms;
  while (Date.now() < deadline) {
    if (test()) return true;
    await pause(100);
  }
  return test();
}

function running(child) {
  return Boolean(child.pid) && child.exitCode === null && child.signalCode === null;
}

function exited(child, ms) {
  if (!running(child)) return Promise.resolve(true);
  return new Promise((resolve) => {
    const onExit = () => {
      clearTimeout(timer);
      resolve(true);
    };
    const timer = setTimeout(() => {
      child.removeListener('exit', onExit);
      resolve(false);
    }, ms);
    child.once('exit', onExit);
  });
}

function pause(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function taskkill() {   // by its full path, so no other program of that name is run
  return path.join(process.env.SystemRoot || process.env.windir || 'C:\\Windows', 'System32', 'taskkill.exe');
}

function environment() {
  const env = {};
  for (const [name, value] of Object.entries(process.env)) {
    if (!HIDDEN.has(name.toUpperCase())) env[name] = value;
  }
  return env;
}

function defaultKeyFolder() {
  const base = WINDOWS ? process.env.LOCALAPPDATA : process.env.HOME;
  if (!base) return null;
  return WINDOWS ? path.join(base, 'BlueForce', 'athena') : path.join(base, '.blueforce', 'athena');
}

function writeRun(keyFolder, run) {   // whole or not at all; it names the key file, never the key
  const target = path.join(keyFolder, RUN_FILE);
  const part = `${target}.${crypto.randomBytes(6).toString('hex')}.tmp`;
  try {
    fs.writeFileSync(part, JSON.stringify(run), { flag: 'wx', mode: 0o600 });
    fs.renameSync(part, target);
  } catch (error) {
    removeFile(part);   // ATHENA runs; only a later start can't adopt it
  }
}

function removeLeftovers(keyFolder) {
  let names = [];
  try {
    names = fs.readdirSync(keyFolder);
  } catch (error) {
    return;
  }
  for (const name of names) if (LEFTOVER.test(name)) removeFile(path.join(keyFolder, name));
}

function keepLogShort(log) {
  try {
    if (fs.statSync(log).size > LOG_LIMIT) fs.renameSync(log, `${log}.old`);
  } catch (error) {
    // no log yet, or it can't be moved: it is appended to
  }
}

function removeFile(file) {
  try {
    fs.unlinkSync(file);
  } catch (error) {
    // already gone
  }
}

function readJson(file, limit) {
  try {
    if (fs.statSync(file).size > limit) return null;
    return JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
  } catch (error) {
    return null;
  }
}

function isFile(file) {
  try {
    return fs.statSync(file).isFile();
  } catch (error) {
    return false;
  }
}

function isFolder(folder) {
  try {
    return fs.statSync(folder).isDirectory();
  } catch (error) {
    return false;
  }
}

// The path with links and junctions followed as far as it exists, so no folder reaches into athena\ through one.
function real(file) {
  const rest = [];
  let current = path.resolve(file);
  for (;;) {
    try {
      return path.join(fs.realpathSync.native(current), ...rest);
    } catch (error) {
      const parent = path.dirname(current);
      if (parent === current) return path.resolve(file);
      rest.unshift(path.basename(current));
      current = parent;
    }
  }
}

function within(child, parent) {   // child is parent or inside it; on Windows, without regard to case
  const relative = WINDOWS ? path.relative(parent.toLowerCase(), child.toLowerCase()) : path.relative(parent, child);
  return relative === '' || (relative !== '..' && !relative.startsWith(`..${path.sep}`) && !path.isAbsolute(relative));
}

function same(a, b) {
  const [x, y] = [path.resolve(a), path.resolve(b)];
  return WINDOWS ? x.toLowerCase() === y.toLowerCase() : x === y;
}

function nameOf(error) {
  return (error && (error.code || error.name)) || 'Error';
}
