# KGC KRONOS: setup and first use

For Boss, in plain steps. KRONOS is a window where you type what Excel should do in plain words. Claude
(through Claude Code) writes a recipe, KRONOS tests it on practice data, and you get a macro file to import into
Excel. Since D147 (6 Dec 2026) KRONOS uses only Claude Code; the company and IT have approved Claude.

**You need, in this order:** IT's OK for two programs (step 1), Claude Code signed in (steps 2 and 3),
KRONOS.exe (step 4). Then you try it (steps 5 to 8).

Practice requests with invented data only, for now. KRONOS never opens, changes or runs your workbooks.

## 1. Ask IT to approve two installs

Send IT this message. Both are needed; nothing else is installed, and nothing about Excel's security changes.

> **To IT: two programs for one user's work PC**
>
> 1. **KGC KRONOS (KRONOS.exe)**, a small Windows app (one file, about 15 to 20 MB) we build ourselves from
>    public source code (github.com/4ptech1/KGC-KRONOS). The version to approve is on the release page, with its
>    SHA-256 checksum. GitHub builds it and runs its self-test before publishing it.
>    - It is **not digitally signed**, so Windows may warn about it.
>    - It unpacks itself into a temporary folder each time it starts.
>    - It writes only to `Documents\KGC KRONOS` (its records and the macro files it saves) and that temporary folder.
>    - It makes **no network connection of its own**. It never opens, changes or runs Excel files, and never
>      deletes or moves files.
> 2. **Claude Code**, Anthropic's own command-line tool (the npm package `@anthropic-ai/claude-code`; it needs
>    Node.js), signed in with the user's Claude account. KRONOS starts it only to turn a typed request into a
>    recipe, with all its tools turned off, so it cannot run commands or read files. This is the only part that uses
>    the internet: the typed request (never a file) goes to Anthropic, over HTTPS. If the PC reaches the internet
>    through a proxy, Claude Code needs to be allowed through it. KRONOS was checked with Claude Code CLI version
>    2.1.337.
>
> Please tell us where KRONOS.exe may be saved and run from, and whether Claude Code may be installed and reach
> Anthropic's servers.

## 2. Install Claude Code and sign in

1. If Node.js is not on the PC yet, install it the way IT approves (the LTS version from nodejs.org).
2. Install Claude Code. Click **Start**, type `powershell`, press **Enter** (a blue window opens), type this and
   press **Enter**:

   ```powershell
   npm.cmd install -g @anthropic-ai/claude-code
   ```

   *Expected:* after a minute or two, a line like "added 3 packages". (Type `npm.cmd`, not `npm`: Windows blocks the
   short form in PowerShell.)
3. Check it is installed. Click **Start**, type `cmd`, press **Enter** (a black window opens), type
   `claude --version` and press **Enter**.
   *Expected:* a version number, such as `2.1.337 (Claude Code)`. If it says the command is not found, close the
   black window, open a new one and try again; if it still isn't found, the install did not finish.
4. Sign in. In the same black window type `claude auth login` and press **Enter**. A browser page opens: sign in
   with **your own Claude account** (Pro or Max) and click **Authorize**.
   *Expected:* the black window says **Login successful**.
   Never paste the code or link from that page into a chat: it is a one-time key to your account.
5. Check it. Type `claude auth status` and press **Enter**.
   *Expected:* a few lines with `"loggedIn": true`. If it says `"loggedIn": false`, do step 4 again.

## 3. Turn off Claude's "Help improve Claude"

1. Open claude.ai and sign in.
2. Click your name or picture, then **Settings**, then **Privacy**.
3. Turn **Help improve Claude** to **off**.

*Expected:* the switch shows off. (Anthropic sometimes renames settings, so the words may differ slightly.)

## 4. Download KRONOS.exe

1. Open https://github.com/4ptech1/KGC-KRONOS/releases and click the newest release named "KGC KRONOS" and a
   version number. (A release named "KRONOS Offline" is a different thing: the copy that runs in the browser with
   nothing installed, `docs/kronos-offline.md`.)
2. Under **Assets**, click **KRONOS.exe**. Save it in the folder IT approved.
3. Optional check that the file is the one GitHub built: in the black window go to that folder and type
   `certutil -hashfile KRONOS.exe SHA256`. *Expected:* a long code that matches the **SHA-256** on the release page.

## 5. Start it for the first time

1. Double-click **KRONOS.exe**. The first start takes a few seconds, because it unpacks itself.
2. If Windows shows **Windows protected your PC**, click **More info**, then **Run anyway**. (If IT blocks it,
   stop and tell IT; see "If something goes wrong".)
3. A window **Before you start** opens. *Expected:* a tick next to "Claude Code is installed", "Its command line
   works with this version" and "Claude Code is signed in". (A cross next to the last one: sign in again as in
   section 2, then reopen KRONOS.)
4. Optional: click **Test Claude**. It makes one short call. *Expected:* "Claude answered, so it is installed and
   signed in."
5. Tick **I turned off "Help improve Claude"** and **I'll use practice requests with invented data
   only, for now**, then click **Done**.

*Expected:* the main window, "What should Excel do?", with 1 Ask highlighted.

## 6. Your first practice request

1. In KRONOS, type: *In the Orders sheet, delete every row whose Status says Cancelled, then sort what's left by
   Order Date, newest first.* and click **Ask Claude**.
2. Watch the working panel. It says what it is doing and each try. **Cancel** stops it at any time.
   *Expected:* after a minute or so, the **Review** step.
3. If Claude asks a question, the **Questions** step appears: type your answer and click **Send answer**.
4. On **Review**, read **PROVEN** (green) and then what the macro does, **assumes**, **changes** and **never does**.
   Tick **I checked these assumptions**, then click **Next: Save the macro**.
   Optional: **Ask Claude to check the meaning** sends Claude your request and the recipe (never a file) and shows
   whether Claude thinks they **MATCH**, with its reasons. It is advice: it changes nothing, and you decide.
   If it says **NOT PROVEN** (amber), click **Try again** or **Change my request**.
5. On **Save**, type the sheet name (**Orders**), click **Save macro file...** and click **Save**.
   *Expected:* "Saved:" and the file's location, and "Saved beside it:" a second file whose name ends in
   `_practice.bas`. That second file is the **practice run**.

## 7. Try it in Excel on practice data (no real data involved)

The practice run builds, in a new workbook, exactly the made-up data KRONOS tested the macro with, runs the macro
the same way, and lists what happened. KRONOS then tells you whether Excel did exactly what its tests did.

1. In Excel 2016 click **File > New > Blank workbook**. (It must be a new, empty workbook: the practice run refuses
   to start in any workbook that has something in it, so it can never change real data.)
2. Press **Alt+F11** (the macro editor opens). Click **File > Import File...**, choose the macro file KRONOS saved,
   click **Open**. Do the same again for the `_practice.bas` file.
   *Expected:* two modules under **Modules**: one named after the macro, and **modKronosPractice**.
3. Close the editor, press **Alt+F8**, choose **TryOnPracticeData**, click **Run**.
   *Expected:* after a few seconds, "Practice run done: ... lines on the sheet ForgePilot". New sheets appear: the
   practice data, and **ForgePilot** with a list in column A.
4. On the sheet **ForgePilot**, click the **A** column header and press **Ctrl+C**.
5. In KRONOS, on the **Save** step, click **Check a practice run...**, click in the box, press **Ctrl+V**, then
   **Check**.
   *Expected:* a green tick: "Excel did exactly what KRONOS's tests did". If it says something is different, don't
   use the macro on real data: open **History** and send that run's report to Claude Code.
6. Close the practice workbook without saving it.

## 8. Use the macro on your own workbook (on a copy)

KRONOS's **Save** screen lists these steps with your macro's exact name. In short, on a **copy** of your workbook,
in Excel 2016:

1. Press **Alt+F11** (the macro editor opens).
2. Click **File > Import File...**, choose the macro file KRONOS saved (not the `_practice.bas` one), click **Open**.
3. Close the editor, press **Alt+F8**, choose the macro named on KRONOS's Save screen, click **Run**.
   *Expected:* a message saying it finished, with its result (for a job like this one, how many rows it removed).
4. To keep the macro, save the workbook as an **Excel Macro-Enabled Workbook (.xlsm)**.

Use one KRONOS macro per workbook (each carries its own copy of the shared helpers, and two would clash).

## Where KRONOS keeps things

Everything is in `Documents\KGC KRONOS`:

| Folder or file | What it holds |
| --- | --- |
| `runs\` | one folder per request: your words, the whole conversation, each recipe, the report |
| `macros\` | the macro files you saved, each with its `_practice.bas` practice run |
| `corpus_candidates\` | requests you offered as training examples ("Suggest for the corpus") |
| `settings.json` | your settings |
| `crash.log` | only if KRONOS ever stops on an error |

**History** (top right) lists past runs, shows their reports, and can bring a past recipe back to Review with
**Use this macro again** (it is tested again first). Nothing here goes to GitHub. To erase your records, close KRONOS and delete the folder.

**On the new PC (from March 2027):** KRONOS's records go in `KRONOS\work` on the 300 GB your manager reserved for it,
the same folders as above. Its own setup and guide come with the day-one kit (`docs/kronos-storage-plan.md`, D91).

## If something goes wrong

| You see | What it means | Do this |
| --- | --- | --- |
| Windows won't run KRONOS.exe | IT has blocked it, or it is not allowed to run from that folder | Tell IT; ask where it may run |
| "Claude Code isn't installed on this PC" | KRONOS can't find the `claude` command | Step 2; then close and reopen KRONOS |
| "Claude Code isn't signed in" | You need to sign in again | In the black window, `claude auth login` |
| "Claude Code can't reach Anthropic over the internet" | The PC is offline, or a firewall or proxy blocks Claude Code (KRONOS stops it after a few seconds instead of waiting) | Check the internet works; on the work PC, tell IT Claude Code must reach Anthropic over HTTPS |
| "Your Claude usage limit is used up for now" | Your Claude plan's limit for now is used up | Wait until it resets (the Details say when), then **Try again** |
| "Claude took longer than 5 minutes" | The request was big, or the connection is slow | Try again, or make the request smaller; **Settings** can allow more time |
| "Windows would not start Claude Code" | A security rule blocks it | Tell IT |
| "This builds practice sheets, so it runs only in a new, empty workbook" | The practice run found something in this workbook and stopped, changing nothing | **File > New > Blank workbook**, import both files there, run it again |
| "Excel did something different from KRONOS's tests" | The macro behaved differently in your Excel | Don't use it on real data; send the run's report from **History** to Claude Code |
| NOT PROVEN after 3 tries | Claude couldn't write a recipe that passed every test | **Change my request** (name the sheets and headers); nothing is ever offered as a macro unless it is proven |
| Anything else | | Look in `Documents\KGC KRONOS\crash.log`, and tell Claude Code what the window said |

## For the pilot (Phase 4)

Do three practice requests of your own, with invented data, each with its practice run in Excel (step 7). After
each, open **History**, select the run, and copy its report to Claude Code, with a word about anything confusing. Claude Code reads them and fixes what the
real Claude Code and your real PC show.

## Updating and removing

- **Update:** download the newer KRONOS.exe from the Releases page and replace the old one. Your records stay.
- **Remove:** delete KRONOS.exe, and `Documents\KGC KRONOS` if you want the records gone too. To remove Claude Code
  as well: `npm.cmd uninstall -g @anthropic-ai/claude-code` in PowerShell.
