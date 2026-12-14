"""ATHENA Offline's wizard (D89): ATHENA.exe's own engine, with the AI step done by copy and paste.

A browser can't start Claude Code, so the person copies ATHENA's message into an AI chat and pastes the AI's reply
back.
Everything else is athena_engine.Run exactly as ATHENA.exe uses it: the conversation, read_reply, prove, the repair
messages, MAX_TRIES and MAX_QUESTIONS, the best attempt, the saved .bas and its practice run. Only the AI is new:
PasteAI answers with the reply the person pasted, and with none it says "waiting", so the run stops where ATHENA.exe
would wait for Claude Code.

    wizard = Wizard(data_folder, today)
    wizard.ask(id, request)                 # a new run; it waits for the AI's first reply
    wizard.message(id, instructions=True)   # what to copy: the prompt and the whole conversation, as Claude Code gets it
    wizard.paste(id, reply)                 # the AI's reply: a question, or a recipe proven (or repaired up to 3 tries)
    wizard.answer(id, text)                 # the person's answer to the AI's question
    wizard.recipe(id, text, file)           # a recipe read from a file, proven with no AI
    wizard.send_problems(id)                # a recipe from a file that isn't proven goes to the AI with its problems
    wizard.meaning_message(id)              # the meaning check to copy (D176): ATHENA.exe's message to Claude Code
    wizard.meaning(id, answer)              # the AI's pasted verdict: MATCH or MISMATCH with reasons, advice only
    wizard.suggest(id, invented=True)       # Suggest for the corpus (D183): one file to give Claude Code
    wizard.save(id, values)                 # the .bas, the practice run, the import steps
    wizard.view(id)                         # what the page shows

Each call returns plain data. The page keeps the actions it made, so that after Cancel (which stops the browser's
Python) restore() rebuilds every run from them.
"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import athena_engine as engine  # noqa: E402
from athena_ai import AiError, render  # noqa: E402
from athena_recipes import title_of  # noqa: E402
from vcl_codegen import CompileError, starter_value  # noqa: E402
from vcl_corpus import PLAIN_TEXT, plain_text  # noqa: E402

WAITING = "waiting for the AI's reply"
MIN_REQUEST = 20   # characters, as ATHENA.exe asks (app/athena_controller.py)
BOOK_HEADING = "The workbook it will run on (ATHENA read it; the data is mine):"
# Suggest for the corpus (D183): the files of ATHENA.exe's candidate folder (vcl_corpus.make_candidate), as one file
CANDIDATE_FILES = ("task.txt", "spec.vcl", "meta.json")
CANDIDATE_WHAT = ("A corpus candidate from ATHENA (D78, D183): the request, its proven recipe and the checks' results, "
                  "the files ATHENA.exe keeps in corpus_candidates/<run>/, for Claude Code to add with vclc corpus-add.")
UNTICKED = "Tick that this request, and any workbook it describes, use invented data only."


class WizardError(Exception):
    """Something the person can put right, in plain words."""


class PasteAI:
    """The AI of a copy-and-paste chat: it answers with the reply the person pasted, once."""
    name = "an AI chat (copy and paste)"

    def __init__(self):
        self.pending = None
        self.pending_meaning = None   # the meaning check's pasted answer (D176)

    def ask(self, conversation):
        if self.pending is None:
            raise AiError(WAITING)
        text, self.pending = self.pending, None
        return text

    def ask_meaning(self, message):
        if self.pending_meaning is None:
            raise AiError(WAITING)
        text, self.pending_meaning = self.pending_meaning, None
        return text


def request_text(request, book=None):
    """The request as the AI gets it: with the chosen workbook's description below it when there is one (D89)."""
    request = request.strip()
    if book and book.strip():
        return f"{request}\n\n{BOOK_HEADING}\n{book.strip()}"
    return request


# Where the person sends a practice run's differences (D177): ATHENA Offline keeps no report for Claude Code to read
PRACTICE_ADVICE = "send the differences below, with the recipe, to Claude Code."


class Wizard:
    def __init__(self, data, today=None):
        self.data = data
        self.today = dt.date.fromisoformat(today) if isinstance(today, str) else today
        self.runs = {}
        self.from_files = set()   # runs whose recipe came from a file: no request to check its meaning against

    # ---------- starting ----------

    def _run(self, id):
        if id not in self.runs:
            raise WizardError("ATHENA lost this request (the page was reloaded); start it again.")
        return self.runs[id]

    def ask(self, id, request, book=None, step=None):
        if len(request.strip()) < MIN_REQUEST:
            raise WizardError("Write a little more: say which sheet, which columns, and what should change.")
        run = engine.Run(request_text(request, book), PasteAI(), self.data, self.today, progress=_progress(step), offline=True)
        self.runs[id] = run
        self.from_files.discard(id)
        run.start()
        return self.view(id)

    def recipe(self, id, text, file="", step=None):
        if not text.strip():
            raise WizardError("The recipe is empty.")
        where = f" from {file}" if file else ""
        run = engine.Run(f"A recipe{where}: {title_of(text)}", PasteAI(), self.data, self.today, progress=_progress(step), offline=True)
        self.runs[id] = run
        self.from_files.add(id)
        run.recheck(text)
        return self.view(id)

    # ---------- the conversation ----------

    def message(self, id, instructions=True):
        """What the person copies to the AI. With instructions: the Orchestrator prompt and the whole conversation,
        exactly what ATHENA.exe sends Claude Code. Without (the claude.ai Orchestrator, which holds the instructions and
        the conversation): only the newest message."""
        run = self._run(id)
        conversation = run.conversation()
        if not conversation or conversation[-1]["role"] != "user":
            raise WizardError("There is nothing to send to the AI right now.")
        if instructions:
            return render(engine.PROMPT.read_text(encoding="utf-8"), conversation)
        return conversation[-1]["text"].rstrip("\n") + "\n"

    def paste(self, id, reply, step=None):
        run = self._run(id)
        if not waiting(run):
            raise WizardError("ATHENA isn't waiting for an AI reply on this request.")
        if not reply.strip():
            raise WizardError("Paste the AI's whole reply first.")
        run.progress = _progress(step)
        run.ai.pending = reply
        run.retry()
        return self.view(id)

    def answer(self, id, text, step=None):
        run = self._run(id)
        if run.status != "question":
            raise WizardError("The AI hasn't asked a question.")
        if not text.strip():
            raise WizardError("Write your answer first.")
        run.progress = _progress(step)
        run.answer(text)
        return self.view(id)

    def send_problems(self, id, step=None):
        run = self._run(id)
        run.progress = _progress(step)
        try:
            run.send_problems()
        except ValueError as ex:
            raise WizardError(str(ex)) from None
        return self.view(id)

    # ---------- the meaning check (D176, after D175) ----------

    def _proven_request(self, id):
        run = self._run(id)
        if id in self.from_files:
            raise WizardError("A recipe from a file has no request to compare it with, so it has no meaning check.")
        if run.status != "proven" or run.proven() is None:
            raise WizardError("Only a PROVEN recipe has its meaning checked.")
        return run

    def meaning_message(self, id):
        """What the person copies into a new AI chat: exactly the message ATHENA.exe sends Claude Code."""
        run = self._proven_request(id)
        return engine.meaning_message(run.asked(), run.proven().proof)

    def meaning(self, id, answer):
        """The AI's pasted answer, read as ATHENA.exe reads Claude Code's: a verdict with reasons, or none. Advice
        only: the recipe, its proof and its status stay as they are."""
        run = self._proven_request(id)
        if not answer.strip():
            raise WizardError("Paste the AI's whole answer first.")
        run.ai.pending_meaning = answer
        run.check_meaning()
        return self.view(id)

    # ---------- saving ----------

    def save(self, id, values=None):
        """The proven recipe's module (with a starter macro filled with the real sheet names), its practice run and
        the import steps, as ATHENA.exe's Save writes them (Run.save_module)."""
        run = self._run(id)
        if run.proven() is None:
            raise WizardError("Only a proven recipe can be saved.")
        if run.proven().proof.offline_only:   # D118
            raise WizardError(engine.OFFLINE_SAVE)
        needs = run.starter_args() or []
        clean = {}
        for name, typ in needs:
            text = str((values or {}).get(name, "")).strip()
            if not text:
                raise WizardError(f"Fill in {name} first.")
            try:
                starter_value(name, typ, text)
            except CompileError as ex:
                raise WizardError(str(ex)[0].upper() + str(ex)[1:] + ".") from None
            clean[name] = text
        try:
            path = run.save_module(clean)
        except ValueError as ex:
            raise WizardError(str(ex)) from None
        practice = run.practice_file
        out = {"bas_name": path.name, "bas": path.read_bytes().decode("ascii"), "macro": run.macro,
               "steps": engine.import_steps(path.name, run.macro),
               "practice_name": practice.name if practice else "",
               "practice": practice.read_bytes().decode("ascii") if practice else "",
               "practice_note": run.practice_note,
               "practice_steps": engine.practice_steps(path.name, practice.name) if practice else []}
        return out

    # ---------- the practice run (D81, D177) ----------

    def check_practice(self, id, pasted):
        """What Excel wrote in the practice run (column A of the sheet ForgePilot, pasted), checked against ATHENA's
        practice tests as ATHENA.exe's Check a practice run does: {agrees, words, details}. Advice only: the recipe,
        its status and the conversation stay as they are."""
        run = self._run(id)
        attempt = run.proven()
        if attempt is None:
            raise WizardError("Only a proven recipe has a practice run.")
        if attempt.proof.offline_only:   # D118: no macro, so no practice run
            raise WizardError(engine.OFFLINE_SAVE)
        text, why = engine.practice_module(attempt.proof)
        if text is None:
            raise WizardError(f"This recipe has no practice run: {why}.")
        if not str(pasted).strip():
            raise WizardError(engine.PRACTICE_EMPTY)
        try:
            problems = run.check_practice(pasted)
        except ValueError as ex:   # a paste it can't read: engine.PRACTICE_NOT_WHOLE
            raise WizardError(str(ex)) from None
        agrees, words, details = engine.practice_verdict(problems, pasted, PRACTICE_ADVICE)
        return {"agrees": agrees, "words": words, "details": details}

    # ---------- suggest for the corpus (D183; ATHENA.exe's since D78) ----------

    def _suggestable(self, id):
        run = self._run(id)
        if id in self.from_files:
            raise WizardError("A recipe from a file or from ATHENA's library has no request of yours to go with it, so it "
                              "can't be suggested for the corpus.")
        if run.status != "proven" or run.proven() is None:
            raise WizardError("Only a PROVEN recipe can be suggested for the corpus.")
        return run

    @staticmethod
    def _refused(run):
        """The corpus's refusal of the run's request in plain words, the gate's own (vcl_corpus.plain_text), or ""."""
        if plain_text(run.candidate_request().strip()):
            return ""
        return engine.not_suggested([f"{run.name}: task.txt {PLAIN_TEXT}"])

    def suggest(self, id, invented=False):
        """The proven recipe offered for the corpus, as ATHENA.exe's Suggest for the corpus makes it (Run.suggest: the
        gates of `vclc corpus-add`, with the tests' strength measured), packed into one file for the person to download
        and give Claude Code: {"name": "ATHENA candidate <run>.json", "text": the file, "request": its request}. Only
        once the person has ticked that the request, and any workbook it describes, use invented data only (invented is
        True: the repo is public, D70); never for a recipe from a file or the library, which has no request of the
        person's. The request is kept as the AI saw it, with any workbook description (Boss, 14 Dec 2026). Asking
        again gives the same file. Nothing goes into the repo's data/."""
        run = self._suggestable(id)
        refused = self._refused(run)
        if refused:   # the corpus's own rule for the request, before the slow part (measuring the tests)
            raise WizardError(refused)
        if invented is not True:
            raise WizardError(UNTICKED)
        folder, problems = run.suggest()
        if problems and not (problems == [f"{folder.name}: already suggested"] and folder.is_dir()):
            raise WizardError(engine.not_suggested(problems))
        files = {name: (folder / name).read_text(encoding="utf-8") for name in CANDIDATE_FILES}
        candidate = {"what": CANDIDATE_WHAT, "run": folder.name, "invented_data_only": True, "files": files,
                     "tests": [{"checks": row["checks"], "passed": row["passed"]}
                               for row in engine.test_rows(run.proven().proof)],
                     "mutation": json.loads(files["meta.json"])["mutation"]}
        return {"name": f"ATHENA candidate {folder.name}.json", "request": files["task.txt"].rstrip("\n"),
                "text": json.dumps(candidate, indent=1, ensure_ascii=True) + "\n"}

    # ---------- what the page shows ----------

    def view(self, id):
        run = self._run(id)
        best = run.best()
        proof = best.proof if best else None
        status = "waiting" if waiting(run) else run.status
        newest = next((m for m in reversed(run.messages) if m["role"] == "user"), None)
        note = "" if status == "waiting" else run.note
        if note == "the edited spec is not proven":   # the engine's words for a recipe checked with no AI: a file's
            note = "the recipe did not pass its checks"
        out = {"id": id, "status": status, "note": note, "question": run.question,
               "request": run.request, "newest": newest["kind"] if newest else "",
               "tries": run.turn_tries, "max_tries": engine.MAX_TRIES,
               "attempts": [{"number": a.number, "source": a.source, "words": engine.plain_result(a),
                             "proven": a.proof is not None and a.proof.ok} for a in run.attempts],
               "best": None, "starter": None, "meaning": run.shown_meaning(),
               "can_check_meaning": id not in self.from_files and run.status == "proven" and run.proven() is not None}
        # Suggest for the corpus (D183): the same runs as the meaning check, the request exactly as it would go in, and
        # what the corpus would say of it, at once (its gate would say it only after measuring the tests)
        out["can_suggest"] = out["can_check_meaning"]
        out["suggest_request"] = run.candidate_request().strip() if out["can_suggest"] else ""
        out["suggest_refused"] = self._refused(run) if out["can_suggest"] else ""
        if proof is not None:
            out["best"] = {"number": best.number, "proven": proof.ok, "kind": proof.kind, "name": proof.name,
                           "title": title_of(proof.spec), "spec": proof.spec, "summary": engine.summary(proof),
                           "offline_only": proof.offline_only,   # D118: no .bas; filled or changed in the page
                           "ai_texts": [{"line": n, "text": t} for n, t in proof.ai_texts],   # D112
                           "tests": engine.test_rows(proof), "problems": engine.feedback(proof),
                           "findings": [{"stage": f.stage, "line": f.line, "severity": f.severity,
                                         "message": str(f.message), "code": f.code} for f in proof.findings]}
            if proof.ok:
                needs = run.starter_args()
                hints = engine.sheet_hints(proof.spec)
                out["starter"] = None if needs is None else [{"name": n, "type": t, "default": hints.get(n, "")}
                                                             for n, t in needs]
        return out

    # ---------- after Cancel ----------

    def restore(self, actions, step=None):
        """Rebuild every run from the page's actions, in order: [id, "ask", request, book] | [id, "recipe", text, file]
        | [id, "paste", reply] | [id, "answer", text] | [id, "problems"] | [id, "meaning", answer]. Returns the views of
        the runs."""
        self.runs, self.from_files = {}, set()
        for action in actions:
            id, kind, rest = action[0], action[1], action[2:]
            if kind == "ask":
                self.ask(id, rest[0], rest[1] if len(rest) > 1 else None, step)
            elif kind == "recipe":
                self.recipe(id, rest[0], rest[1] if len(rest) > 1 else "", step)
            elif kind == "paste":
                self.paste(id, rest[0], step)
            elif kind == "answer":
                self.answer(id, rest[0], step)
            elif kind == "problems":
                self.send_problems(id, step)
            elif kind == "meaning":
                self.meaning(id, rest[0])
        return {id: self.view(id) for id in self.runs}


def waiting(run):
    """True when the run stopped because it needs the AI's reply (PasteAI had none to give)."""
    return run.status == "ai_error" and WAITING in run.note


def _progress(step):
    step = step or (lambda name: None)
    return lambda kind, info: step(kind) if kind in ("checking", "testing", "building") else None
