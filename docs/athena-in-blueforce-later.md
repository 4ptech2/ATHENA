# ATHENA inside BlueForce, later: the Windows clash, KB-5, KB-6 and KB-7 (D184)

A design only (D184, the away session's W4): this file changes no code. It plans the last three steps of ATHENA inside
BlueForce (D178): KB-5 the package, KB-6 a clean computer, KB-7 updates. They come after KB-2 (one start, D182), KB-3 (the macro
maker in the ATHENA menu) and KB-4 (worker documents). First it answers the Windows-version clash, which decides where ATHENA can
run at all. Each step becomes its own plan, branch and decision when Boss says go.

**Two BlueForces.** BlueForce's code is not in this repo, so what BlueForce must do is written here for Claude on Boss's PC.
Facts this repo cannot see are marked **(check on Boss's PC)**.

- **The taskbar app**, on Boss's PC: Electron 45 (Node 22). Its launcher serves the password page (5183) and the app (5182).
- **The network app**, for other PCs and the office server: Electron 22.3.27 (Node 16). Electron 22 is the last Electron that runs
  on Windows 7. Its updates are UP-2 to UP-4.
  - UP-2: a locked update zip with a SHA-256 manifest.
  - UP-3: the server installs it, swapping `app` and `app-previous`, with a health check and rollback.
  - UP-4: each PC takes the new client from the server into `%LOCALAPPDATA%\BlueForce\app-new`, checks the hashes, swaps, restarts,
    and rolls back if the new version has not started within 60 s.

**Already built, which these steps stand on:**

- KB-1 (D180): `athena\`, about 105 MB in 1,143 files. Its `MANIFEST.json` lists every file's path, size and SHA-256. It needs only
  Windows' own DLLs.
- KB-2 (D182): `athena\app\blueforce\athena_start.mjs` starts ATHENA with a fresh key, adopts its own earlier copy, proxies the
  page's calls and stops it. `/health` gives `commit`, `abilities` and `pid`, and ATHENA stops by itself when its launcher dies.
- The reader (D180) and the start module (D182) refuse a data folder inside `athena\`, and the document filer refuses an output
  folder there (D181).

The office server's exact Windows version is written nowhere here: this repo is public.

## 1. The Windows-version clash (answered)

**What.** ATHENA's private runtime is a 64-bit Python 3.11 and a 64-bit Tesseract. Python 3.11 needs 64-bit Windows 8.1 or later.
So it cannot run on the office server (an older Windows Server) or on the 32-bit Windows 7 clients.

**Boss's answer (14 Dec 2026, in the away session): capable PCs only.**

- ATHENA's abilities run only on **64-bit Windows 10 or later**.
- The server and older PCs run BlueForce without them, as BlueForce runs today when ATHENA is missing.
- The server moves to a newer Windows later. That is already a risk in the master plan, and nothing in ATHENA waits for it.

**Why Windows 10 and not 8.1:**

- KB-1 built and checked the copy to need only the DLLs that every Windows 10 has (D180).
- Windows 8.1 gets one of them, the C runtime (`ucrtbase.dll`), only from an update.
- Windows 8.1 has had no security fixes since January 2023.

**The choices, and why the others lost:**

| Choice | For | Against |
| --- | --- | --- |
| **A. Capable PCs only (chosen)** | Nothing new to build or prove. BlueForce works everywhere. An old PC gets ATHENA by itself when it is replaced | A person on an old PC uses a capable PC for ATHENA's work |
| B. Move the server to a newer Windows first | The server could later run ATHENA too (for example, worker documents beside the files) | It waits on IT and money, and does not help the 32-bit Windows 7 clients |
| C. One capable PC serves ATHENA to the others over the network | Old PCs get the abilities | ATHENA listens on 127.0.0.1 by design, so workers' documents never cross the network to it. Serving the network would need encryption, real logins and a firewall rule: new security work and new risk |
| D. Only the macro maker, run in the page with Pyodide as ATHENA Offline did | It runs in old PCs' browsers (Chrome 109 is the last for Windows 7) | It is one ability of four: Tesseract cannot run there. D178 retired ATHENA Offline for users, and it would be a second way to run ATHENA to keep tested |
| E. An older Python for old Windows | None | Refused, as the brief says: Python 3.8 is the last for Windows 7 and gets no fixes. A 32-bit Windows 7 also needs a 32-bit Python and Tesseract, a second runtime to build and prove |

**Which BlueForce.** Both. Boss's taskbar app runs on a capable PC. The network app reaches the old PCs and the server, so the answer
matters most there.

**Steps** (what choice A means):

1. **`startAthena` checks Windows first** (built with KB-5). It needs 64-bit Windows with version 10.0 or above. It reads Windows' own
   version number, and asks whether Windows is 64-bit even when BlueForce itself is a 32-bit program. ARM PCs count as unsupported
   until one is tried. On any other PC:
   - the new state is `unsupported`, with the reason "ATHENA's abilities need 64-bit Windows 10 or later. This computer runs BlueForce
     without them.";
   - nothing is started.
2. **BlueForce treats every state but `ready` as "ATHENA is not here"** and shows `athena.reason`, so a new state never breaks an older
   BlueForce.
3. **Every PC gets the same client package, `athena\` included** (KB-5, question 2). An old PC carries it and never starts it.
4. **On a capable PC everything stays on that PC:** its own ATHENA on 127.0.0.1, with its own key. Files reach ATHENA through
   BlueForce on the same PC.
5. **The server stores the client package for the PCs** (KB-7), but its own install leaves `athena\` out and never starts ATHENA. Its
   check after an install (UP-3) does not ask for ATHENA. Once its Windows is upgraded it can run ATHENA like any capable PC, under a
   plan of its own.

**Done when:**

- `startAthena` gives `unsupported` on an old or 32-bit Windows, and starts nothing;
- BlueForce shows that line and works on;
- a capable PC reaches `ready`.

**Tests.** Node tests fake the Windows version and the processor, on Node 16 and 22:

- 6.1 (Windows 7) and 6.3 (Windows 8.1): `unsupported`;
- 10.0, 64-bit: goes on to start;
- 10.0, 64-bit Windows under a 32-bit BlueForce: goes on to start;
- 32-bit Windows: `unsupported`;
- ARM: `unsupported`.

No old PC is needed: the check runs before anything else.

**Risks:**

1. No one has listed which office PCs are 32-bit or older (question 1).
2. People on old PCs still ask for ATHENA's work, and must move to a capable PC.
3. ARM PCs are untried.

**Questions for Boss:**

1. May I ask IT, through you, for a list of BlueForce's PCs with their Windows version and whether each is 32-bit or 64-bit?
   It would stay outside this repo. *Recommendation:* yes, before KB-5 reaches the network app.
2. Should a person on an old PC be able to send a CV to a capable PC's ATHENA? *Recommendation:* no (choice C). ATHENA stays on
   127.0.0.1, and the person uses a capable PC.
3. Should 64-bit Windows 8.1 PCs count as capable? *Recommendation:* no, only Windows 10 or later, for the reasons above.

## 2. KB-5, the package

**What.** BlueForce's build makes one folder that starts on a PC with no Node, Python or Tesseract installed. It holds the BlueForce
app, its launcher and `athena\`. This section covers:

- where `athena\` sits;
- the manifest check at start;
- the key folder's permissions;
- ATHENA's data folder;
- that the package holds no real data.

**Which BlueForce.** Both:

- first the taskbar app on Boss's PC (Electron 45);
- then the network app's client, for capable PCs (Electron 22.3.27);
- the server only stores the client package (section 1).

**The layout**, on a PC with the network app. The taskbar app is the same, in its own program folder.

```
%LOCALAPPDATA%\BlueForce\
  app\                      BlueForce's program folder, which an update swaps (UP-4)
    athena\                 ATHENA's runtime (KB-1): python\, tesseract\, app\, licences\, MANIFEST.json
  app-new\, app-previous\   an update being checked, and the version before it (UP-4)
  athena\                   ATHENA's key folder (KB-2): a key file and athena-run.json, only while ATHENA runs
<BlueForce's data folder>\  BlueForce's own data on this PC (check on Boss's PC): never replaced, backed up
  athena-data\              ATHENA's data folder (--data): text\, checked\, athena.log, corpus_candidates\
```

**Where `athena\` sits.**

- **Inside BlueForce's program folder, the folder an update swaps.** BlueForce and ATHENA are then replaced and rolled back together
  (KB-7).
- **A plain folder, never inside `app.asar`.** Python cannot read inside that archive, and no program can be started from it.
- **BlueForce's main process tells the launcher where the program folder is,** and the launcher gives `startAthena` the folder
  `<program folder>\athena`.

**Nothing to install:**

- **No Node.** The launcher runs on Electron's own Node: BlueForce starts its own program with `ELECTRON_RUN_AS_NODE=1`, or runs the
  launcher inside its main process. The first way needs Electron's `RunAsNode` fuse left on in BlueForce's build (check on Boss's PC).
  The start module already runs on Node 16 and 22 (D182).
- **No Python or Tesseract.** `athena\` brings both (KB-1).

**The manifest check at start** (the start module, step 1):

- **The cheap check, at every start.** Every file that `MANIFEST.json` lists is there, with its size, and the totals agree. It costs
  about 1,100 file sizes: well under a second (to measure on Boss's PC). If it fails:
  - the new state is `damaged`, with the reason "ATHENA's files are not whole. Update or reinstall BlueForce.";
  - nothing is started;
  - `missing` stays for "no ATHENA here".
- **The full check, by hashes.** Every file's SHA-256 is checked against the manifest, and no file may be there that the manifest does
  not list. About 105 MB to read: a few seconds (to measure). It runs:
  1. after an install or an update, before it is accepted. In KB-7, UP-4's own hash check of the update covers `athena\`, so this is
     one check, not two;
  2. when the cheap check fails, to name in the log what is wrong. It names paths only, and they are ATHENA's own files, never data;
  3. when a person presses "Check ATHENA" in BlueForce's settings.

  It never runs on a timer.
- **One new export does both:** `checkAthena(folder, {full})` in the start module. BlueForce, the updater and the tests all use the
  same check. It reads only `athena\`.
- **What the check is for:** a half-copied update, a disk fault, or an antivirus that took a file away. It cannot stop someone who can
  already write into this Windows user's folders, because they could change the manifest too. The update zip's lock covers that
  (KB-7).

**The key folder's permissions.** The folder is `%LOCALAPPDATA%\BlueForce\athena`, KB-2's default.

- **Today.** Like the rest of `%LOCALAPPDATA%`, only this Windows user, the system and administrators can read it.
- **KB-5 makes it private on its own,** so that a parent folder whose rights someone loosened cannot expose the key:
  - When the start module makes the folder, it removes the rights inherited from the parent. It gives full control to this user and
    to SYSTEM only. It uses `icacls` by its full path, with SIDs, so Windows' language does not matter.
  - At each start it reads the rights back in SDDL form (`icacls /save`, also with SIDs). It starts ATHENA only if no one else has
    access. Otherwise the state is `failed`, with the reason "ATHENA's key folder can be read by other Windows users."
- **On Windows, a file's mode (`0o600`) does nothing.** The folder's rights are what keep the key private. Elsewhere the folder stays
  0700 and the file 0600, as now.
- **The key is new at each start, and exists only while ATHENA runs** (KB-2), so a key copied from an old run is worthless.

**ATHENA's data folder.**

- **It sits beside BlueForce's own data on that PC.** It is never inside `athena\`, and never inside the program folder either: an
  update swaps the whole program folder, so a data folder anywhere inside it would move to `app-previous` and be deleted with it.
- **The start module gets a new option, `program`.** Today it refuses data only inside `athena\`. With BlueForce's program folder in
  `program`, it also refuses there the data folder, the worker documents folder, the key folder and the log.
- **On Boss's PC, the taskbar app keeps the data folder `service.json` names today,** so the answers already checked stay.
- **On a working PC it holds real data** (masked CV text, checked answers). That is why it never goes into a package, an update or
  this repo.

**No real data in the package.**

- **`athena\` holds only what KB-1 puts in it,** checked by its manifest:
  - a commit of this public repo without `samples\`, `tests\`, `docs\`, `data\verified` or `data\eval`;
  - Python and Tesseract themselves.
- **BlueForce's build adds a last step, the package scan,** which looks at the whole package before it is zipped:
  1. `athena\` passes the full check: exactly the manifest's files and hashes;
  2. every other file is on BlueForce's own build list (check on Boss's PC how it lists them);
  3. there is no data anywhere. That means none of:
     - the folders `athena-data\`, `checked\`, `uploads\`, `text\`, `corpus_candidates\` or `BlueForce-Data\`;
     - a `*.log`, a key file, a run file or `service.json`;
     - a PDF, picture, Word or Excel file outside the folders the two lists name;
  4. it prints counts only.

  A package that fails the scan is not made.

**Steps, in order:**

1. **ATHENA (this repo), the start module:**
   - the Windows check (`unsupported`, section 1);
   - the cheap check (`damaged`);
   - `checkAthena(folder, {full})`;
   - the `program` option;
   - the key folder's rights on Windows.

   Tests run on Node 16 and 22. The Windows-only parts skip elsewhere, with their reason.
2. **ATHENA, `packaging/check_package.py`:** the package scan, with tests on invented folders.
3. **BlueForce (Claude on Boss's PC):**
   - the build puts `athena\` (built by `build_component.py` from a named commit) in the program folder;
   - the launcher runs on Electron's Node and passes `program`;
   - BlueForce shows the new states and a "Check ATHENA" button;
   - the scan is the build's last step.
4. **Order:** the taskbar app on Boss's PC first, then the network app's client.

**Done when:**

- a BlueForce package built on Boss's PC, copied to a new folder and started with that PC's Python, Node and Tesseract hidden (as
  `check_component.py` hides them), shows ATHENA `ready` with its commit;
- the scan passes;
- a file taken out of `athena\` gives `damaged`;
- the key folder's rights list only this user and SYSTEM.

**Tests:**

- `tests/node/athena_start.test.mjs`, on Node 16 and 22:
  - a size changed: `damaged`, and nothing started;
  - one byte changed with the same size: the cheap check passes, and the full check names the file;
  - a file the manifest does not list: the full check names it;
  - a data folder or log inside `program`: refused;
  - the Windows check, with faked versions.
- A Windows-only Node test: the key folder's rights (SDDL) after a start, and a refusal when the folder lets Everyone in.
- `tests/test_check_package.py`, with invented packages: a clean one passes; one with a `checked\` folder, a `.log`, a key file or an
  unlisted PDF fails.
- `tests/test_athena_start.py` keeps `checkAthena`'s reading of the manifest in step with the fields `build_component.py` writes.

**Risks:**

1. **Electron's `RunAsNode` fuse may be off** in BlueForce's build. The launcher must then run inside the main process.
2. **The network app's page may come from the server.** The `/athena/` proxy must run on the PC where ATHENA runs, never on the server
   (check on Boss's PC how the network app serves its page).
3. **An antivirus may take away `python.exe`, a DLL or `tesseract.exe`.** `damaged` says so. If it happens, IT can allow BlueForce's
   folder.
4. **Long paths.** The longest path inside `athena\` is about 110 characters, a pypdfium2 licence file (check the real manifest). The
   path of `athena\` itself must then stay under about 145 characters, for Windows' old limit of 260. For comparison,
   `%LOCALAPPDATA%\BlueForce\app-previous\athena\` is about 70 to 85.
5. **Windows 11's Smart App Control,** which is on in some new installs, can block a program or DLL that has no known signature. KB-6
   tries a new Windows 11.

**Questions for Boss:**

1. Should ATHENA's data folder be backed up with BlueForce's own data? *Recommendation:* yes. It holds the answers people checked,
   which cost their time.
2. Should every PC get the same package, `athena\` included, even old PCs that cannot run it (about 105 MB each)?
   *Recommendation:* yes, one package for all. There is nothing for the updater to get wrong, and a new PC that replaces an old one
   has ATHENA at once.
3. Should the "Check ATHENA" button be for everyone, or only for your admin login? *Recommendation:* everyone. It only reads files and
   says whether ATHENA is whole.
4. On the network app, should each PC keep its own checked answers, or should they go to the server? *Recommendation:* each PC keeps
   its own for now, so nothing of ATHENA's crosses the network. Gathering them is planned with the server's upgrade. Training already
   takes its answers from the master list or a person's correction (KR-4, D162).

## 3. KB-6, a clean computer

**What.** Prove that a PC, or a Windows user, with no Python, Tesseract or Node runs all four abilities from BlueForce's package
alone:

- CV reading;
- worker documents (KB-4);
- Excel and Word copies;
- the macro maker (KB-3).

It comes after KB-3, KB-4 and KB-5.

**Which BlueForce.** First the taskbar app's package, on Boss's PC. Then the network app's client, on one capable office PC.

**Three ways, compared:**

| | Windows Sandbox | A new Windows user on Boss's PC | A second PC |
| --- | --- | --- | --- |
| Clean? | Yes: a fresh copy of this PC's Windows at each start, gone when it closes. Nothing other programs installed is there, such as a Visual C++ runtime, so it also tests KB-1's promise of "Windows' own DLLs only" | Partly. Python and Tesseract installed for Boss alone stay hidden. Anything installed for all users (often Node.js and Python's `py` launcher) stays visible, and so does a system-wide PATH | Yes, if nothing was ever installed on it: check first |
| What it needs | Windows 10 or 11 Pro, Enterprise or Education (not Home), virtualization on in the BIOS, and the "Windows Sandbox" feature turned on (an administrator and a restart): **Boss's yes** | An administrator to add a standard user | A spare 64-bit Windows 10 or 11 PC, and IT's OK |
| What it proves best | No Python, Tesseract, Node or C runtime anywhere | A normal user without administrator rights, with no `%LOCALAPPDATA%\BlueForce` yet | A real colleague's PC: its antivirus, its Windows and the office network (the network app) |
| Who runs it | Claude on Boss's PC starts it, and a script inside does the rest: nobody clicks | Boss signs in once as that user, and one file runs the check | Whoever sits at it double-clicks one file |
| Against | It is not an office PC, and there is no Office inside to open the copies (they are opened on Boss's PC) | Not truly clean | Hard to find one never touched |

*Recommendation:* all three, in this order:

1. Windows Sandbox (needs Boss's yes);
2. a new standard user on Boss's PC;
3. one capable office PC with the network app.

For the third, the new PC in March is a perfectly clean PC on its first day, before IT installs Python for training
(`docs/athena-storage-plan.md`, S4).

**Sample data only.** Never a real worker, CV, document or workbook, and never `samples\kgc\`. The samples are:

- **An invented CV and ID card:** the reader tests' own ("Sample Kumar Tester", in `tests/test_cv_reader.py`). A small script writes
  them as a typed PDF and a scanned PDF, into a folder outside the repo.
- **The demo NCR register and its three PROVEN recipes** (`docs/demo/`).
- **The look-alike templates** (`data/templates/`), for the Excel and Word copies.
- **One invented worker in BlueForce,** made for the test and deleted after it.

**Steps** (what KB-6 builds):

1. **`packaging/clean_pc/make_samples.py`** writes the invented samples above into a folder outside the repo.
2. **`packaging/clean_pc/clean_pc_check.mjs`** runs on BlueForce's own Electron as Node, since no Node is installed. It does the test
   below, and writes only counts and pass or fail to a results folder.
3. **`packaging/clean_pc/run-clean-pc-check.cmd`** starts it. It is the one file a person double-clicks, as a new user or on the
   office PC.
4. **`packaging/clean_pc/clean-pc.wsb`**, filled in from a template. Inside the Sandbox it shows two folders read-only: the package,
   and the check with its samples. It also gives a results folder the Sandbox can write to, turns the network off, and runs the check
   when the Sandbox starts:

   ```xml
   <Configuration>
     <Networking>Disable</Networking>
     <MappedFolders>
       <MappedFolder><HostFolder>C:\BlueForce-Test\package</HostFolder><SandboxFolder>C:\Package</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>
       <MappedFolder><HostFolder>C:\BlueForce-Test\check</HostFolder><SandboxFolder>C:\Check</SandboxFolder><ReadOnly>true</ReadOnly></MappedFolder>
       <MappedFolder><HostFolder>C:\BlueForce-Test\results</HostFolder><SandboxFolder>C:\Results</SandboxFolder><ReadOnly>false</ReadOnly></MappedFolder>
     </MappedFolders>
     <LogonCommand><Command>C:\Check\run-clean-pc-check.cmd</Command></LogonCommand>
   </Configuration>
   ```

**The test, in order.** It is the same everywhere.

- Steps 3 to 6 go through BlueForce's own `/athena/` route, which needs BlueForce's login to let a test user in (check on Boss's PC).
  Where it cannot, the check calls ATHENA directly with the key.
- A person may also try the same steps in BlueForce's own windows, but nobody has to.

1. **Nothing installed:**
   - `where python`, `where py`, `where node` and `where tesseract` all find nothing;
   - no `PYTHONHOME`, `PYTHONPATH`, `TESSDATA_PREFIX` or `TESSERACT_EXE` is set.
2. **Install BlueForce from the package,** as a colleague would, and start it. Expected: ATHENA is `ready`, with its commit
   (7 characters), API 4 and the four abilities. The time to `ready` is noted, for the first start and the second.
3. **CV reading:** read the invented worker's typed CV and scanned ID card. The form fills, with a confidence per field. One field is
   checked and saved, and is kept (`/checked`).
4. **Excel and Word copies:** make the invented worker's Excel copy and Word BF CV. Both arrive, and are opened later on Boss's PC.
5. **Worker documents:** file the invented worker's documents. They are listed by kind.
6. **The macro maker,** through `POST /macro` (KB-3): ask with the demo register, and paste the practice example's answer. No AI is
   needed, since Claude Code is not installed: PROVEN, and the .bas comes back. Help and Suggest's tick are the page's own parts, which
   this repo's browser tests cover (D183).
7. **Stopping:**
   - Close BlueForce: no `python.exe` or `tesseract.exe` of ATHENA's is left, and the key folder is empty.
   - Start it again and end its launcher outright: ATHENA ends by itself within a few seconds. This is the `--parent-pid` watch's
     Windows path.
8. **Nothing written into the program folder:** the full check passes.
9. **The results:** counts and pass or fail only. In the Sandbox, closing it then removes everything.

**Done when:**

- the test passes in Windows Sandbox and as a new standard user;
- steps 1 to 8 pass on one capable office PC with the network app;
- the times to `ready` are written in that step's report;
- nothing real was used.

**Tests:**

- `make_samples.py` has a unit test: the files it writes hold only the invented text.
- `clean_pc_check.mjs` is run here against a fake ATHENA, as the start module's tests do. That proves its steps and its counts,
  though not Windows.
- The real proof is the run on the three computers.

**Risks:**

1. **The Sandbox may be impossible.** Boss's Windows may be a Home edition, or virtualization may be off. The new standard user and
   the office PC then carry the proof.
2. **Office.** Inside the Sandbox, the copies can only be checked as files. They are opened in Excel and Word on Boss's PC.
3. **A colleague's antivirus may hold the first start up** (KB-7, risk 1). This is the place to measure it.

**Questions for Boss:**

1. May Windows Sandbox be turned on, on your PC? It needs an administrator and a restart, and it changes nothing else.
   *Recommendation:* yes. It is the cleanest test, and it repeats with nobody clicking.
2. Which office PC may run the network app's test, and who sits at it for ten minutes? *Recommendation:* a capable PC that IT's
   list shows (section 1, question 1), or the new PC in March on its first day.

## 4. KB-7, updates

**What.** ATHENA travels inside BlueForce's updates (UP-2 to UP-4). One update replaces BlueForce and `athena\` together, is checked
as one and is undone as one. ATHENA's data folder and key folder are never touched.

**Which BlueForce.**

- **The network app.** The server installs the update zip (UP-3), and the PCs take the new client from the server (UP-4).
- **The server does not run ATHENA** (section 1), so its own check after an install does not ask for ATHENA.
- **The taskbar app on Boss's PC** follows the same rules when Claude rebuilds it there.

**The manifest in the update zip (UP-2):**

- UP-2's manifest lists every file of the new client with its SHA-256, `athena\` included. `athena\MANIFEST.json` is one of those
  files.
- When the zip is made, a check proves that the two manifests agree: every `athena\` file in UP-2's manifest has the hash that
  `athena\MANIFEST.json` gives it, and neither lists a file the other lacks. A PC then needs only UP-2's own check.
- At its top, UP-2's manifest also names ATHENA's `commit` and `api`, taken from `athena\MANIFEST.json`. The server can then show which
  ATHENA a client update carries, and the PC knows what to expect after the swap.
- The zip's lock covers `athena\` like everything else in it.

**Stopping ATHENA before the swap.** Windows refuses to rename a folder while a program inside it runs, so ATHENA stops first. A
Windows test proves this on Boss's PC.

1. **BlueForce waits for a quiet moment,** as it does for itself, and for ATHENA too: until `/health` says it is not busy (no read
   under way), for at most 2 minutes. Then it stops it anyway: a read in progress is lost, and is simply done again.
2. **The launcher calls `athena.stop()`.** That ends ATHENA by its process, never by a program's name (KB-2). If the updater is a
   process of its own, it uses a new export, `stopRunning({keyFolder})`. That stops the ATHENA the run file names, and only after that
   ATHENA proves itself with the key, as an adopted ATHENA is stopped today.
3. **The updater checks that ATHENA is gone:** no run file, and nothing on 5185 answers to our key. If the rename still fails because
   a file is held open, the update stops before any change, and the old version runs on. It tries again at the next start.

**The swap.** As UP-4 plans it, the running `app` becomes `app-previous`, and `app-new` becomes `app`. `athena\` is inside `app`, so it
moves with BlueForce. The data folder and the key folder are outside `app`, and stay where they are.

**The health check after the swap,** inside UP-4's 60 s:

- **BlueForce starts as usual.** Its launcher calls `startAthena`, which removes the old run's leftovers and makes a fresh key.
- **The update is good for ATHENA when all of these hold:**
  - `athena.state` is `ready`;
  - `/health` answered with the key;
  - its `api` is one this BlueForce knows;
  - its `commit` equals the commit UP-2's manifest named.
- **`startAthena` adopts an earlier ATHENA only when its commit equals `athena\MANIFEST.json`'s** (a KB-7 change). A stale ATHENA
  from the old version proves itself with the key, is stopped, and the new one is started.
- **Two states do not roll back:**
  - `unsupported`: on that PC ATHENA is not part of the check;
  - `stranger` (something else on 5185): rolling back would not help, so the update stays and BlueForce shows the line.
- **Anything else rolls back:** `missing`, `damaged`, `too-old`, `failed`, a commit that differs, or no answer in time.

**Rollback.** UP-4 does it as it does for BlueForce:

- the new ATHENA is stopped (`athena.stop()`) and BlueForce closes;
- the old `app` comes back with its own `athena\`, and starts;
- its `startAthena` makes a fresh key and starts the old ATHENA.

The PC should also tell the server that it rolled back, so Boss sees it (check on Boss's PC whether UP-4 already does).

**ATHENA's data folder is never touched:**

- **The updater stays in the program folders.** It never writes, moves or deletes anything outside `app`, `app-new` and
  `app-previous`. KB-5 already keeps the data folder, the key folder and the log outside them.
- **A rollback must be able to read what the new version wrote.** Within an API version, ATHENA's data files only gain fields and
  never lose or rename them, so the old version reads what the new one kept. A change the old version cannot read needs a new API
  number, and a plan of its own (with Boss's yes) before such an update can be rolled back.
- **A check before and after,** in the update rehearsal and in KB-6's script: the data folder's files and hashes are the same after an
  update and after a rollback. ATHENA's own log is left out.

**Size.** `athena\` is about 105 MB of a client update, nearly all of it Python and Tesseract, which change rarely.

- At first every update carries all of it: it is simple, and the hash check proves it.
- Later, if the office network is slow, the PC can copy the files that are the same (by hash) from its current `app\athena` into
  `app-new`, and download only the rest (question 1).

**Steps:**

1. **ATHENA (this repo), a new module `blueforce/athena_update.mjs`** for the updater and the zip build. It uses Node's own modules
   only, as `athena_start.mjs` does. It holds:
   - the agreement check between the two manifests;
   - `stopRunning({keyFolder, whenIdle})`;
   - the health rule above.

   With it, `athena_start.mjs` adopts only the same commit. Tests run on Node 16 and 22.
2. **BlueForce (Claude on Boss's PC):**
   - UP-2's zip build calls the agreement check, and writes ATHENA's commit and API in its manifest;
   - UP-4 stops ATHENA before the swap, adds ATHENA to its 60-second check, and rolls both back;
   - UP-3 leaves ATHENA out of the server's own check.
3. **Both:** the update rehearsal below runs on Boss's PC, then in KB-6's Sandbox, before the first real update goes to the server.

**Done when**, on a capable PC or in Windows Sandbox:

- an update from version A to version B swaps both, and `/health` names B's commit within 60 s;
- an update to a B whose ATHENA is broken rolls back to A, which answers with A's commit;
- across both, the data folder is unchanged, apart from the log;
- an old PC, or a faked `unsupported`, updates BlueForce without asking for ATHENA.

**Tests:**

- **`tests/node/athena_update.test.mjs`,** on Node 16 and 22:
  - `stopRunning` stops only an ATHENA that proves itself, and waits while `/health` says busy, up to its limit;
  - the agreement check catches a hash that differs, a file in only one manifest, and a commit that differs;
  - the health rule gives the right outcome for each state.
- **An update rehearsal with fake ATHENAs** (`tests/node/fake_athena.py` with two commits), in temporary folders:
  - A runs, is stopped, and the folders are swapped;
  - B starts, and its commit is checked;
  - a broken B goes back to A;
  - the data folder's hashes are compared before and after.
- **Windows only** (Boss's PC): renaming `app` fails while ATHENA runs from it, and works after `stop()`.

**Risks:**

1. **The first start after an update is slower.** An antivirus looks at each new file when it is first opened, and 1,100 files may
   push ATHENA past 60 s and cause a false rollback. It helps that the full hash check before the swap reads every file, so the
   antivirus looks at them then. The first start is measured on the clean PC (KB-6).
2. **An antivirus may hold a new file open right after the download,** so the rename fails. The updater tries a few times, then again
   at the next start; nothing is ever half-changed.
3. **A new data format the old version cannot read would make rollback unsafe.** The rule above prevents it. When such a change
   comes, a test reads the new files with the old reader.
4. **A client update is about 105 MB bigger.** That is slow on a weak office network (question 1).
5. **The server cannot check ATHENA** (old Windows), so a broken ATHENA in an update is found only on the first PC that takes it.
   That PC then rolls back by itself. It helps to run the rehearsal on Boss's PC before the zip goes to the server.

**Questions for Boss:**

1. Should each update carry all of ATHENA (about 105 MB to each PC), or only the files that changed? *Recommendation:* all of it at
   first, and only the changed files later if the office network turns out slow.
2. If ATHENA fails its check after an update but BlueForce itself is fine, should the PC roll back both? *Recommendation:* yes, both.
   They are built and tested together, and a BlueForce without its ATHENA loses abilities people use every day.
3. May an update stop ATHENA in the middle of a CV read, after waiting 2 minutes? *Recommendation:* yes. The read is done again, and
   only the wait is lost.

## What each step changes, and where

| Step | ATHENA's side (this repo) | BlueForce's side (Claude on Boss's PC) |
| --- | --- | --- |
| Clash | the Windows check in the start module (`unsupported`), built with KB-5 | shows `athena.reason` for every state but `ready` |
| KB-5 | the start module: `damaged`, `checkAthena`, the `program` option and the key folder's rights. `packaging/check_package.py` | where `athena\` goes in the build, the launcher on Electron's Node, the new states, "Check ATHENA", and the scan as the build's last step |
| KB-6 | `packaging/clean_pc/`: the samples, the check, the Sandbox file and the double-click file | the runs on the three computers |
| KB-7 | `blueforce/athena_update.mjs`: the agreement check, `stopRunning` and the health rule. Adoption by commit | UP-2's manifest lines; UP-4's stop, check and rollback; UP-3 leaving ATHENA out of the server's check |

**The order:**

- KB-5 after KB-3 and KB-4, or beside them;
- KB-6 after all three;
- KB-7 after KB-6, once UP-2 to UP-4 exist in BlueForce.

Each step gets its own decision when it is built. When KB-5 adds `unsupported` and `damaged`, they are added to the states table in
`docs/athena-component.md`.
