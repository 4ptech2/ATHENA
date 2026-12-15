// The tests of blueforce/athena_start.mjs (KB-2, D182), for Node's own test runner on Node 16 (Electron 22) and
// Node 22 (Electron 45):
//
//     node --test tests/node/athena_start.test.mjs
//
// Each test starts a fake ATHENA (tests/node/fake_athena.py) in its own temp folders, with ATHENA_TEST_PYTHON, else
// python3 (python on Windows). Two tests start the real reader/cv_service.py instead, from a temp athena\ holding a
// copy of reader/ and compiler/; they are skipped, with the reason, where that Python can't run it, unless
// ATHENA_REAL_SERVICE_REQUIRED=1 (tests/test_athena_start.py sets it), which makes that a failure. Invented data only.
import test from 'node:test';
import { strict as assert } from 'node:assert';
import { spawn, spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { API, CALLS, MAX_BODY, PORT, startAthena, stopOnExit } from '../../blueforce/athena_start.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const WINDOWS = process.platform === 'win32';
const COMMIT = '0123456789abcdef0123456789abcdef01234567';   // invented
const CV = 'CURRICULUM VITAE\nName: SAMPLE KUMAR TESTER\nPost Applied For: TIG + ARC Welder (6G)\n' +
  'Mobile No: +91 90000 12345\nEmail: sample@example.invalid\n';   // an invented person
const PYTHON = process.env.ATHENA_TEST_PYTHON || (WINDOWS ? 'python' : 'python3');
const NO_PYTHON = (() => {
  const done = spawnSync(PYTHON, ['-c', 'import sys; print(sys.version_info >= (3, 8))'],
    { encoding: 'utf8', windowsHide: true });
  return done.status === 0 && done.stdout.trim() === 'True' ? false : `no Python 3.8 or later to run as ${PYTHON}`;
})();
const NO_REAL = (() => {
  if (NO_PYTHON) return NO_PYTHON;
  const done = spawnSync(PYTHON, ['-I', '-B', '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import cv_service',
    path.join(REPO, 'reader')], { encoding: 'utf8', windowsHide: true });
  if (done.status === 0) return false;
  const why = `${PYTHON} can't run reader/cv_service.py: ${(done.stderr || '').trim().split('\n').pop()}`;
  if (process.env.ATHENA_REAL_SERVICE_REQUIRED === '1') throw new Error(why);
  return why;
})();

process.env.FAKE_ATHENA_TEST_PID = String(process.pid);   // a fake ATHENA ends when this test process does

// ---- helpers ----------------------------------------------------------------------------------------------------

// Every ATHENA and launcher a test starts. remove() stops what still runs before it deletes the test's folders, so a
// test that fails half-way leaves nothing running: a forgotten one would keep this process, and on Windows its files,
// in use.
const started = new Set();
const launchers = new Map();   // the launcher's process -> the promise of its end

async function start(given) {
  const athena = await startAthena(given);
  started.add(athena);
  return athena;
}

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function limit(promise, ms, timedOut) {   // the promise's value, or timedOut after ms; the timer keeps nothing alive
  return Promise.race([promise, new Promise((resolve) => setTimeout(() => resolve(timedOut), ms).unref())]);
}

function folders() {
  const top = fs.mkdtempSync(path.join(os.tmpdir(), 'athena-start-'));
  return { top, athena: path.join(top, 'BlueForce', 'athena'), data: path.join(top, 'ATHENA data'),
    keys: path.join(top, 'keys'), log: path.join(top, 'logs', 'athena.log') };
}

function fakeAthena() {
  const f = folders();
  fs.mkdirSync(path.join(f.athena, 'app', 'reader'), { recursive: true });
  fs.writeFileSync(path.join(f.athena, 'MANIFEST.json'), JSON.stringify({ component: 'ATHENA', commit: COMMIT }));
  fs.copyFileSync(path.join(HERE, 'fake_athena.py'), path.join(f.athena, 'app', 'reader', 'cv_service.py'));
  return f;
}

function realAthena() {   // the repo's own reader, compiler and domain data, as athena\app holds them
  const f = folders();
  for (const [part, kind] of [['reader', '.py'], ['compiler', '.py'], [path.join('data', 'domain'), '']]) {
    fs.mkdirSync(path.join(f.athena, 'app', part), { recursive: true });
    for (const name of fs.readdirSync(path.join(REPO, part))) {
      if (name.endsWith(kind)) fs.copyFileSync(path.join(REPO, part, name), path.join(f.athena, 'app', part, name));
    }
  }
  fs.writeFileSync(path.join(f.athena, 'MANIFEST.json'), JSON.stringify({ component: 'ATHENA', commit: COMMIT }));
  return f;
}

function options(f, port, extra) {
  return Object.assign({ athena: f.athena, data: f.data, keyFolder: f.keys, log: f.log, port, python: PYTHON,
    waitMs: 30000 }, extra || {});
}

async function remove(f) {
  await Promise.all([...launchers].map(async ([child, exit]) => {   // as BlueForce closes, then outright
    child.kill('SIGTERM');
    if ((await limit(exit, 5000, 'running')) === 'running') child.kill('SIGKILL');
  }));
  launchers.clear();
  const athenas = [...started];
  started.clear();
  const stopped = await Promise.allSettled(athenas.map((athena) => athena.stop()));
  fs.rmSync(f.top, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
  const failed = stopped.find((result) => result.status === 'rejected');
  if (failed) throw failed.reason;   // stop() must never fail: BlueForce calls it as it closes
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function listen(server, port) {
  return new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(port || 0, '127.0.0.1', () => resolve(server.address().port));
  });
}

function close(server) {
  return new Promise((resolve) => server.close(() => resolve()));
}

async function withEnv(vars, work) {
  const before = {};
  for (const [name, value] of Object.entries(vars)) {
    before[name] = process.env[name];
    process.env[name] = value;
  }
  try {
    return await work();
  } finally {
    for (const [name, value] of Object.entries(before)) {
      if (value === undefined) delete process.env[name];
      else process.env[name] = value;
    }
  }
}

// One HTTP call: { status, headers, bytes, json }.
function call(port, method, url, how) {
  const { headers = {}, body = null } = how || {};
  return new Promise((resolve, reject) => {
    const sent = Object.assign({}, headers);
    if (body !== null && sent['Content-Length'] === undefined && sent['Transfer-Encoding'] === undefined) {
      sent['Content-Length'] = Buffer.byteLength(body);
    }
    const request = http.request({ host: '127.0.0.1', port, method, path: url, headers: sent, agent: false });
    request.on('error', reject);
    request.setTimeout(30000, () => request.destroy(new Error(`no answer within 30 s to ${method} ${url}`)));
    request.on('response', (response) => {
      const chunks = [];
      response.on('data', (chunk) => chunks.push(chunk));
      response.on('end', () => {
        const bytes = Buffer.concat(chunks);
        let json = null;
        try {
          json = JSON.parse(bytes.toString('utf8'));
        } catch (error) {
          json = null;
        }
        resolve({ status: response.statusCode, headers: response.headers, bytes, json });
      });
    });
    if (body !== null) request.end(body);
    else request.end();
  });
}

function refused(port) {   // nothing listens there any more
  return call(port, 'GET', '/health').then(() => false, (error) => error.code === 'ECONNREFUSED');
}

function gone(pid) {   // ended; one that ended and waits for its parent to collect it counts as ended
  try {
    process.kill(pid, 0);
  } catch (error) {
    return error.code !== 'EPERM';
  }
  if (process.platform === 'linux') {
    try {
      return fs.readFileSync(`/proc/${pid}/stat`, 'utf8').split(') ').pop().split(' ')[0] === 'Z';
    } catch (error) {
      return true;
    }
  }
  return false;
}

async function eventually(check, ms) {
  const deadline = Date.now() + (ms || 20000);
  while (Date.now() < deadline) {
    if (await check()) return true;
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  return Boolean(await check());
}

function sha256(text) {
  return crypto.createHash('sha256').update(text).digest('hex');
}

function launcher(f, opts, how) {   // tests/node/fake_launcher.mjs, as BlueForce's launcher, with its report file
  const report = path.join(f.top, 'report.json');
  const child = spawn(process.execPath, [path.join(HERE, 'fake_launcher.mjs'), JSON.stringify(opts), report, how],
    { stdio: 'ignore', windowsHide: true });
  const exit = new Promise((resolve) => child.once('exit', (code, signal) => {
    launchers.delete(child);
    resolve({ code, signal });
  }));
  launchers.set(child, exit);
  return { child, ended: () => limit(exit, 30000, 'the launcher did not end within 30 s'),
    report: () => eventually(() => fs.existsSync(report), 60000).then(() => JSON.parse(fs.readFileSync(report, 'utf8'))) };
}

// ---- the module's promises --------------------------------------------------------------------------------------

test('it knows the service\'s calls, size limit, port and API', () => {
  assert.deepEqual([...CALLS], ['GET /health', 'POST /read', 'POST /checked', 'POST /fill/xlsx', 'POST /fill/docx',
    'POST /ready', 'POST /ready/xlsx']);
  assert.equal(MAX_BODY, 64 * 1024 * 1024);
  assert.equal(PORT, 5185);
  assert.deepEqual([...API], [4]);
});

test('missing: no ATHENA here, or not whole, and nothing is made', async () => {
  const f = folders();
  try {
    const port = await freePort();
    const cases = [
      () => {},   // no athena\ at all
      () => {
        fs.mkdirSync(path.join(f.athena, 'app', 'reader'), { recursive: true });
        fs.writeFileSync(path.join(f.athena, 'MANIFEST.json'), JSON.stringify({ component: 'Other' }));
        fs.writeFileSync(path.join(f.athena, 'app', 'reader', 'cv_service.py'), '');
      },
      () => {
        fs.writeFileSync(path.join(f.athena, 'MANIFEST.json'), JSON.stringify({ component: 'ATHENA' }));
        fs.unlinkSync(path.join(f.athena, 'app', 'reader', 'cv_service.py'));
      },
      () => fs.writeFileSync(path.join(f.athena, 'app', 'reader', 'cv_service.py'), ''),   // no python\python.exe
    ];
    for (const make of cases) {
      make();
      const opts = options(f, port);
      delete opts.python;
      const athena = await start(opts);
      assert.equal(athena.state, 'missing', athena.reason);
      assert.equal(athena.reason, 'ATHENA is not in this copy of BlueForce, or is not whole.');
      assert.deepEqual(athena.headers(), {});
      for (const made of [f.data, f.keys, f.log]) assert.equal(fs.existsSync(made), false, made);
      await athena.stop();
    }
  } finally {
    await remove(f);
  }
});

test('folders inside athena\\ are refused: an update replaces it', async () => {
  const f = fakeAthena();
  try {
    const port = await freePort();
    const link = path.join(f.top, 'link');
    fs.symlinkSync(f.athena, link, WINDOWS ? 'junction' : 'dir');
    for (const extra of [{ data: f.athena }, { data: path.join(f.athena, 'data') }, { data: path.join(link, 'data') },
      { root: path.join(f.athena, 'app') }, { keyFolder: path.join(f.athena, 'keys') },
      { log: path.join(f.athena, 'logs', 'athena.log') }]) {
      const athena = await start(options(f, port, extra));
      assert.equal(athena.state, 'failed', JSON.stringify(extra));
      assert.match(athena.reason, /must be outside ATHENA's own folder, which an update replaces\.$/);
    }
    if (WINDOWS) {   // a folder name's case does not matter there
      const athena = await start(options(f, port, { data: path.join(f.athena.toUpperCase(), 'data') }));
      assert.equal(athena.state, 'failed');
    }
    assert.deepEqual(fs.readdirSync(f.athena).sort(), ['MANIFEST.json', 'app']);
    for (const made of [f.keys, f.log]) assert.equal(fs.existsSync(made), false, made);
    const athena = await start(options(f, port, { root: path.join(f.top, 'no such folder') }));
    assert.deepEqual([athena.state, athena.reason], ['failed', 'The worker documents folder was not found.']);
  } finally {
    await remove(f);
  }
});

test('ready: the key opens it, the run file names the key file, and stop() ends it', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  const hidden = { PYTHONHOME: path.join(f.top, 'nowhere'), PYTHONPATH: path.join(f.top, 'nowhere'),
    TESSDATA_PREFIX: path.join(f.top, 'nowhere'), TESSERACT_EXE: path.join(f.top, 'nowhere.exe') };
  if (!WINDOWS) hidden.PythonPath = path.join(f.top, 'nowhere');   // the same name in another case, on Windows
  await withEnv(hidden, async () => {
    const athena = await start(options(f, port, { root: f.top, origin: 'http://localhost:5182' }));
    try {
      assert.equal(athena.state, 'ready', athena.reason);
      assert.equal(athena.adopted, false);
      assert.equal(athena.log, path.resolve(f.log));
      const key = athena.headers()['X-Reader-Token'];
      assert.match(key, /^[0-9a-f]{64}$/);
      assert.equal((await call(port, 'GET', '/health')).status, 401);
      assert.equal((await call(port, 'GET', '/health', { headers: { 'X-Reader-Token': 'f'.repeat(64) } })).status, 401);
      const health = await call(port, 'GET', '/health', { headers: athena.headers() });
      assert.equal(health.status, 200);
      assert.deepEqual(athena.health, health.json);

      const seen = health.json.seen;   // what the fake was given
      const given = (name) => seen.argv[seen.argv.indexOf(name) + 1];
      assert.deepEqual(seen.hidden, []);
      assert.equal(fs.realpathSync(seen.cwd), fs.realpathSync(f.data));
      assert.equal(given('--data'), path.resolve(f.data));
      assert.equal(given('--port'), String(port));
      assert.equal(given('--parent-pid'), String(process.pid));
      assert.equal(given('--root'), path.resolve(f.top));
      assert.equal(given('--allow-origin'), 'http://localhost:5182');
      const keyFile = given('--token-file');
      assert.equal(path.dirname(keyFile), path.resolve(f.keys));
      assert.match(path.basename(keyFile), /^athena-key-[0-9a-f]{16}\.txt$/);
      assert.equal(fs.readFileSync(keyFile, 'utf8'), key);
      if (!WINDOWS) {
        assert.equal(fs.statSync(keyFile).mode & 0o777, 0o600);
        assert.equal(fs.statSync(f.keys).mode & 0o777, 0o700);
      }

      const runFile = path.join(f.keys, 'athena-run.json');
      const run = JSON.parse(fs.readFileSync(runFile, 'utf8'));
      assert.deepEqual(Object.keys(run).sort(), ['keyFile', 'pid', 'port', 'started']);
      assert.deepEqual([run.port, run.keyFile, Number.isInteger(run.pid) && run.pid > 0], [port, keyFile, true]);
      assert.ok(!Number.isNaN(Date.parse(run.started)));
      assert.deepEqual(fs.readdirSync(f.keys).sort(), [path.basename(keyFile), 'athena-run.json']);

      const log = fs.readFileSync(f.log, 'utf8');   // a file, with both of ATHENA's streams
      assert.match(log, /fake ATHENA is starting/);
      assert.match(log, /fake ATHENA writes to stderr too/);
      for (const text of [fs.readFileSync(runFile, 'utf8'), log, JSON.stringify(athena), athena.reason]) {
        assert.ok(!text.includes(key), 'the key is only in its file');
      }

      const pid = health.json.pid;
      await athena.stop();
      assert.equal(athena.state, 'stopped');
      assert.ok(await eventually(() => gone(pid)), 'ATHENA was stopped');
      assert.deepEqual(fs.readdirSync(f.keys), []);
      assert.deepEqual(athena.headers(), {});
      await athena.stop();   // twice is fine
      assert.equal(athena.state, 'stopped');
    } finally {
      await athena.stop();
      await remove(f);
    }
  });
});

test('stranger: something else answers on the port, and nothing is started', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const sockets = [];
  const servers = [
    http.createServer((req, res) => res.end('hello')),
    http.createServer((req, res) => { res.writeHead(401); res.end('{"error": "a key"}'); }),   // no run file
    net.createServer((socket) => { sockets.push(socket); }),   // takes the connection, never answers
    net.createServer((socket) => socket.destroy()),   // takes it and cuts it
  ];
  try {
    for (const server of servers) {
      const port = await listen(server);
      const athena = await start(options(f, port));
      assert.deepEqual([athena.state, athena.reason], ['stranger', `Something else is using port ${port}.`]);
      assert.equal(athena.adopted, false);
      assert.deepEqual(athena.headers(), {});
      for (const made of [f.keys, f.log, f.data]) assert.equal(fs.existsSync(made), false, made);
      await athena.stop();
      for (const socket of sockets) socket.destroy();
      await close(server);
    }
  } finally {
    await remove(f);
  }
});

test('a reader without a key is never adopted, even when the run file names its port', async () => {
  const f = fakeAthena();   // as a reader started by hand would be: it answers anyone, so it does not hold our key
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ ok: true, api: 4, engine: 'ATHENA CV reader', pid: 999999 }));
  });
  try {
    const port = await listen(server);
    fs.mkdirSync(f.keys);
    const keyFile = path.join(f.keys, 'athena-key-0123456789abcdef.txt');
    fs.writeFileSync(keyFile, 'b'.repeat(64));
    fs.writeFileSync(path.join(f.keys, 'athena-run.json'), JSON.stringify({ pid: 999999, port, keyFile, started: 'x' }));
    const athena = await start(options(f, port));
    assert.deepEqual([athena.state, athena.adopted], ['stranger', false]);
    assert.deepEqual(athena.headers(), {});
    await athena.stop();
    assert.deepEqual(fs.readdirSync(f.keys).sort(), ['athena-key-0123456789abcdef.txt', 'athena-run.json']);
  } finally {
    await close(server);
    await remove(f);
  }
});

test('it adopts only the ATHENA its run file names, proved by the key', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  const first = await start(options(f, port));
  try {
    assert.equal(first.state, 'ready', first.reason);
    const second = await start(options(f, port));
    assert.deepEqual([second.state, second.adopted], ['ready', true]);
    assert.equal(second.reason, 'ATHENA was already running, and this BlueForce uses it.');
    assert.equal(second.health.pid, first.health.pid);
    assert.deepEqual(second.headers(), first.headers());

    const runFile = path.join(f.keys, 'athena-run.json');
    const run = fs.readFileSync(runFile, 'utf8');
    const recorded = JSON.parse(run);
    const otherKey = path.join(f.keys, 'athena-key-0123456789abcdef.txt');
    fs.writeFileSync(otherKey, 'a'.repeat(64));
    const outside = path.join(f.top, 'athena-key-0123456789abcdef.txt');
    fs.copyFileSync(recorded.keyFile, outside);
    for (const changed of [{ keyFile: otherKey }, { keyFile: outside }, { port: port + 1 }, { keyFile: 7 }]) {
      fs.writeFileSync(runFile, JSON.stringify(Object.assign({}, recorded, changed)));
      const third = await start(options(f, port));
      assert.equal(third.state, 'stranger', JSON.stringify(changed));
    }
    fs.writeFileSync(runFile, 'not JSON');
    assert.equal((await start(options(f, port))).state, 'stranger');
    fs.writeFileSync(runFile, run);
    fs.unlinkSync(otherKey);

    const pid = first.health.pid;
    await second.stop();   // ends the process it adopted, once that process names itself with the key
    assert.equal(second.state, 'stopped');
    assert.ok(await eventually(() => gone(pid)));
    assert.deepEqual(fs.readdirSync(f.keys), []);
    assert.ok(await eventually(() => first.state === 'failed'), 'the first one sees its ATHENA has gone');
    assert.match(first.reason, /^ATHENA stopped unexpectedly \(exit code .+\)\. Its log: /);
  } finally {
    await first.stop();
    await remove(f);
  }
});

test('an adopted ATHENA that has ended is not ended again by its old process number', { skip: NO_PYTHON }, async () => {
  // By then the number may name another program: stop() ends it only while ATHENA still answers with the key and names
  // that number. Here /health names a stand-in program, and ATHENA has gone before stop().
  const f = fakeAthena();
  const port = await freePort();
  const standIn = spawn(process.execPath, ['-e', 'setInterval(() => {}, 1000)'], { stdio: 'ignore', windowsHide: true });
  try {
    await withEnv({ FAKE_ATHENA_PID: String(standIn.pid) }, async () => {
      const first = await start(options(f, port));
      assert.equal(first.state, 'ready', first.reason);
      const second = await start(options(f, port));
      assert.deepEqual([second.state, second.adopted, second.health.pid], ['ready', true, standIn.pid]);
      await first.stop();   // ATHENA has ended: the number the second one holds names only the stand-in
      assert.ok(await refused(port));
      await second.stop();
      assert.equal(second.state, 'stopped');
      await pause(500);
      assert.deepEqual([standIn.exitCode, standIn.signalCode], [null, null], 'the stand-in program was ended');
    });
  } finally {
    standIn.kill('SIGKILL');
    await remove(f);
  }
});

test('too-old: an API this BlueForce does not know is stopped at once', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  await withEnv({ FAKE_ATHENA: 'wrong-api' }, async () => {
    try {
      const athena = await start(options(f, port));
      assert.equal(athena.state, 'too-old', athena.reason);
      assert.equal(athena.reason, 'This ATHENA speaks API 3, and this BlueForce knows API 4: update them together.');
      assert.equal(athena.health.api, 3);
      assert.ok(await eventually(() => gone(athena.health.pid)));
      assert.deepEqual(fs.readdirSync(f.keys), []);
      assert.deepEqual(athena.headers(), {});
      const knowing = await start(options(f, port, { apis: [3, 4] }));   // a BlueForce that knows API 3
      assert.equal(knowing.state, 'ready', knowing.reason);
      await knowing.stop();
    } finally {
      await remove(f);
    }
  });
});

test('an ATHENA that ends while starting: failed, with its exit code and log', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  await withEnv({ FAKE_ATHENA: 'exit' }, async () => {
    try {
      const athena = await start(options(f, port));
      assert.equal(athena.state, 'failed');
      assert.equal(athena.reason, `ATHENA stopped while starting (exit code 3). Its log: ${path.resolve(f.log)}`);
      assert.match(fs.readFileSync(f.log, 'utf8'), /fake ATHENA is starting/);
      assert.deepEqual(fs.readdirSync(f.keys), []);
    } finally {
      await remove(f);
    }
  });
});

test('an ATHENA that never answers is stopped when the time runs out', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  await withEnv({ FAKE_ATHENA: 'never-healthy' }, async () => {
    try {
      const athena = await start(options(f, port, { waitMs: 2500 }));
      assert.equal(athena.state, 'failed');
      assert.equal(athena.reason, `ATHENA did not answer within 3 s. Its log: ${path.resolve(f.log)}`);
      const pid = Number(fs.readFileSync(path.join(f.data, 'fake.pid'), 'utf8'));
      assert.ok(await eventually(() => gone(pid)));
      assert.ok(await refused(port));
      assert.deepEqual(fs.readdirSync(f.keys), []);
    } finally {
      await remove(f);
    }
  });
});

test('a slow start is waited for, and a Python that is not there is reported', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  try {
    await withEnv({ FAKE_ATHENA: 'slow' }, async () => {
      const athena = await start(options(f, port));
      assert.equal(athena.state, 'ready', athena.reason);
      await athena.stop();
    });
    const athena = await start(options(f, port, { python: path.join(f.top, 'no-python') }));
    assert.deepEqual([athena.state, athena.reason], ['failed', "ATHENA's Python could not be started (ENOENT)."]);
    assert.deepEqual(fs.readdirSync(f.keys), []);
  } finally {
    await remove(f);
  }
});

test('the options are checked before anything starts', async () => {
  const f = fakeAthena();
  try {
    for (const [extra, reason] of [
      [{ port: 0 }, 'The port is a number from 1 to 65535.'],
      [{ port: '5185' }, 'The port is a number from 1 to 65535.'],
      [{ waitMs: 0 }, 'waitMs is a number of milliseconds above 0.'],
      [{ apis: [] }, 'apis lists the API versions this BlueForce knows, such as [4].'],
      [{ athena: '' }, 'No ATHENA folder was given.'],
      [{ data: '' }, 'No data folder was given for ATHENA.'],
      [{ origin: 'http://localhost:5182/page' }, 'origin is the page origin, such as http://localhost:5182.'],
    ]) {
      const athena = await start(options(f, 5185, extra));
      assert.deepEqual([athena.state, athena.reason], ['failed', reason], JSON.stringify(extra));
    }
    assert.equal((await start()).state, 'failed');
    for (const made of [f.keys, f.log, f.data]) assert.equal(fs.existsSync(made), false, made);
  } finally {
    await remove(f);
  }
});

test('the proxy: only the contract\'s calls, only from BlueForce\'s page, with the key added', { skip: NO_PYTHON },
  async () => {
    const f = fakeAthena();
    const port = await freePort();
    const athena = await start(options(f, port, { origin: 'http://localhost:5182' }));
    const server = http.createServer((req, res) => athena.proxy(req, res));
    try {
      assert.equal(athena.state, 'ready', athena.reason);
      const web = await listen(server);
      let answer = await call(web, 'GET', '/athena/health');
      assert.deepEqual([answer.status, answer.json.api, answer.headers['cache-control']], [200, 4, 'no-store']);
      assert.equal((await call(web, 'GET', '/athena/health?from=page')).status, 200);
      assert.equal((await call(web, 'GET', '/health')).status, 200);   // a server that strips /athena first

      const body = JSON.stringify({ worker: 'W-0001', files: [] });
      answer = await call(web, 'POST', '/athena/read', { body, headers: { 'Content-Type': 'application/json',
        Cookie: 'session=invented', Authorization: 'Basic aW52ZW50ZWQ=', 'X-Reader-Token': 'not-the-key',
        Origin: `http://127.0.0.1:${web}`, 'Sec-Fetch-Site': 'same-origin', Connection: 'keep-alive' } });
      assert.equal(answer.status, 200);
      const seen = answer.json.headers;
      assert.equal(seen['x-reader-token'], athena.headers()['X-Reader-Token']);
      assert.equal(seen.host, `127.0.0.1:${port}`);
      assert.equal(seen['content-type'], 'application/json');
      for (const name of ['cookie', 'authorization', 'origin', 'sec-fetch-site']) assert.equal(seen[name], undefined, name);
      assert.deepEqual([answer.json.path, answer.json.length, answer.json.sha256], ['/read', Buffer.byteLength(body), sha256(body)]);
      const json = { 'Content-Type': 'application/json' };
      assert.equal((await call(web, 'POST', '/athena/checked', { body: '{}',
        headers: Object.assign({ Origin: 'http://localhost:5182' }, json) })).status, 200);   // the origin it was given
      assert.equal((await call(web, 'POST', '/athena/checked', { body: '{}',
        headers: Object.assign({ Origin: 'HTTP://LOCALHOST:5182' }, json) })).status, 200);
      for (const ready of ['/ready', '/ready/xlsx']) {   // D185: the work-ready check and its Excel list
        answer = await call(web, 'POST', `/athena${ready}`, { body: '{}', headers: json });
        assert.deepEqual([answer.status, answer.json.path, answer.json.headers['x-reader-token']],
          [200, ready, athena.headers()['X-Reader-Token']]);
      }

      for (const [headers, status] of [[{ Origin: 'http://evil.example' }, 403], [{ Origin: 'null' }, 403],
        [{ Origin: `http://localhost:${web}.evil.example` }, 403], [{ 'Sec-Fetch-Site': 'cross-site' }, 403],
        [{ Host: 'evil.example' }, 400], [{ Host: `evil.example:${web}` }, 400], [{ Host: `127.0.0.1.evil.example:${web}` }, 400]]) {
        const refusedCall = await call(web, 'POST', '/athena/read', { body: '{}', headers: Object.assign({}, json, headers) });
        assert.equal(refusedCall.status, status, JSON.stringify(headers));
        assert.equal(typeof refusedCall.json.error, 'string');
      }
      for (const [method, url] of [['GET', '/athena/read'], ['POST', '/athena/health'], ['POST', '/athena/documents'],
        ['POST', '/athena/macro'], ['DELETE', '/athena/health'], ['GET', '/athena/../athena/health'], ['GET', '/athena/'],
        ['GET', '/athena/health/'], ['GET', '/athena/Health'], ['OPTIONS', '/athena/read'], ['GET', '/other']]) {
        const answered = await call(web, method, url, method === 'POST' ? { body: '{}', headers: json } : {});
        assert.deepEqual([answered.status, answered.json && answered.json.error], [404, 'Not found.'], `${method} ${url}`);
      }

      answer = await call(web, 'POST', '/athena/read', { headers: Object.assign({ 'Content-Length': String(MAX_BODY + 1) }, json) });
      assert.deepEqual([answer.status, answer.json.error], [413, 'At most 64 MB at a time.']);
      answer = await call(web, 'POST', '/athena/read', { body: '{}', headers: Object.assign({ 'Transfer-Encoding': 'chunked' }, json) });
      assert.deepEqual([answer.status, answer.json.error], [411, 'Content-Length is needed.']);

      const direct = await call(port, 'POST', '/fill/docx', { body: '{}', headers: Object.assign({}, athena.headers(), json) });
      const through = await call(web, 'POST', '/athena/fill/docx', { body: '{}', headers: json });
      assert.equal(through.status, 200);
      assert.ok(through.bytes.length > 2000000);
      assert.ok(through.bytes.equals(direct.bytes), 'a large answer streams back byte for byte');

      await athena.stop();
      answer = await call(web, 'GET', '/athena/health');
      assert.deepEqual([answer.status, answer.json.error], [503, 'ATHENA is not running (stopped).']);
    } finally {
      await athena.stop();
      await close(server);
      await remove(f);
    }
  });

test('stopOnExit: a launcher that ends takes its ATHENA with it', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  try {
    const run = launcher(f, options(f, port), 'exit');
    const report = await run.report();
    assert.equal(report.state, 'ready', report.reason);
    assert.deepEqual(await run.ended(), { code: 0, signal: null });
    assert.ok(await eventually(() => gone(report.health.pid)), 'ATHENA ended with the launcher');
    assert.deepEqual(fs.readdirSync(f.keys), []);
  } finally {
    await remove(f);
  }
});

test('stopOnExit: a launcher stopped by a signal takes its ATHENA with it, then ends as the signal would',
  { skip: NO_PYTHON || (WINDOWS && 'Windows ends a program outright, with no signal to handle') }, async () => {
    const f = fakeAthena();
    const port = await freePort();
    try {
      const run = launcher(f, options(f, port), 'wait');
      const report = await run.report();
      assert.equal(report.state, 'ready', report.reason);
      run.child.kill('SIGTERM');
      assert.deepEqual(await run.ended(), { code: null, signal: 'SIGTERM' });
      assert.ok(await eventually(() => gone(report.health.pid)));
      assert.deepEqual(fs.readdirSync(f.keys), []);
    } finally {
      await remove(f);
    }
  });

test('stopOnExit can be undone', { skip: NO_PYTHON }, async () => {
  const f = fakeAthena();
  const port = await freePort();
  const athena = await start(options(f, port));
  try {
    const before = ['exit', 'SIGINT', 'SIGTERM'].map((name) => process.listenerCount(name));
    const undo = stopOnExit(athena);
    assert.deepEqual(['exit', 'SIGINT', 'SIGTERM'].map((name) => process.listenerCount(name)), before.map((n) => n + 1));
    undo();
    assert.deepEqual(['exit', 'SIGINT', 'SIGTERM'].map((name) => process.listenerCount(name)), before);
  } finally {
    await athena.stop();
    await remove(f);
  }
});

// ---- the real reader ----------------------------------------------------------------------------------------------

test('the real reader: ready with its key, through the proxy, then stopped', { skip: NO_REAL }, async () => {
  const f = realAthena();
  const port = await freePort();
  const athena = await start(options(f, port));
  const server = http.createServer((req, res) => athena.proxy(req, res));
  try {
    assert.equal(athena.state, 'ready', `${athena.reason}\n${fs.existsSync(f.log) ? fs.readFileSync(f.log, 'utf8') : ''}`);
    const health = athena.health;
    assert.deepEqual([health.ok, health.api, health.engine, health.commit], [true, 4, 'ATHENA CV reader', COMMIT]);
    assert.ok(health.abilities.includes('cv-reading'));
    assert.equal(health.abilities.includes('copies'), health.fill.includes('xlsx'));
    assert.ok(health.abilities.includes('ready-check'), 'the work-ready rules travel in data/domain (D185)');
    assert.equal((await call(port, 'GET', '/health')).status, 401);

    const web = await listen(server);
    const json = { 'Content-Type': 'application/json' };
    const read = await call(web, 'POST', '/athena/read', { headers: json, body: JSON.stringify({ worker: 'W-0001',
      files: [{ name: 'cv.txt', data: Buffer.from(CV).toString('base64'), kind: 'cv' }] }) });
    assert.equal(read.status, 200, read.bytes.toString());
    assert.equal(read.json.worker, 'W-0001');
    assert.ok(read.json.bfCv, 'the invented CV was read');
    const sheet = await call(web, 'POST', '/athena/fill/xlsx', { headers: json,
      body: JSON.stringify({ sheets: [{ name: 'Workers', columns: ['Name'], rows: [['Sample Tester']] }] }) });
    assert.equal(sheet.status, health.fill.includes('xlsx') ? 200 : 501, sheet.bytes.toString());
    const ready = await call(web, 'POST', '/athena/ready', { headers: json, body: JSON.stringify({ asOf: '2026-12-15',
      workers: [{ worker: 'W-0001', documents: ['CV'], bfCv: { trade: 'Fitter' } }] }) });
    assert.equal(ready.status, 200, ready.bytes.toString());
    assert.deepEqual([ready.json.asOf, ready.json.results[0].ready, ready.json.results[0].counts],
      ['2026-12-15', false, { ok: 0, missing: 3, expired: 0, expiring: 0, toCheck: 1 }]);
    assert.equal((await call(web, 'POST', '/athena/checked', { headers: Object.assign({ Origin: 'http://evil.example' }, json),
      body: '{}' })).status, 403);

    await athena.stop();
    assert.ok(await eventually(() => gone(health.pid)));
    assert.ok(await refused(port));
    assert.deepEqual(fs.readdirSync(f.keys), []);
  } finally {
    await athena.stop();
    await close(server);
    await remove(f);
  }
});

test('the real reader stops by itself when its launcher is killed outright', { skip: NO_REAL }, async () => {
  const f = realAthena();
  const port = await freePort();
  let pid = null;
  try {
    const run = launcher(f, options(f, port), 'wait');
    const report = await run.report();
    assert.equal(report.state, 'ready', report.reason);
    pid = report.health.pid;
    run.child.kill('SIGKILL');   // no exit handler of the launcher runs (on Windows: ended outright)
    await run.ended();
    assert.ok(await eventually(() => gone(pid), 30000), 'ATHENA outlived its launcher');
    assert.ok(await refused(port));
    assert.match(fs.readFileSync(f.log, 'utf8'), /has ended, so the CV reader stops/);
    assert.equal(fs.readdirSync(f.keys).length, 2, 'the killed launcher left its key and run file');
    const next = await start(options(f, port));   // the next start removes them
    try {
      assert.equal(next.state, 'ready', next.reason);
      assert.equal(fs.readdirSync(f.keys).filter((name) => name.startsWith('athena-key-')).length, 1);
    } finally {
      await next.stop();
    }
  } finally {
    if (pid && !gone(pid)) process.kill(pid, 'SIGKILL');
    await remove(f);
  }
});
