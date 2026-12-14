"""The bridge between ATHENA Offline's page and the engine (D86, docs/athena-offline.md).

ATHENA Offline runs this repo's toolchain inside the browser, through Pyodide (Python compiled to WebAssembly).
The page's worker (web/worker.js) writes the very same compiler/, vcl/ and vba/ files into Pyodide's file system
and calls check(); the tests call it in normal Python. Both get the same canonical JSON text, so "the browser gives
the same results" is one string comparison. Every answer comes from athena_engine: this module only reads the
pasted reply, proves it and turns the proof into plain data; it holds no engine logic of its own.

    import athena_web
    athena_web.check(text)                       # the JSON text below
    athena_web.check(text, today="2026-11-14")   # pins TODAY for the TESTs (a date or an ISO date)

The JSON: reply ("spec", "question" or "none"), question, proven, words (the result in plain words), kind, name,
findings, tests, problems (as vclc prints them: what the AI gets back), module (the VBA module's name) and bas (the
.bas text with Windows line endings, "" unless proven).

The upload (D87, compiler/athena_book.py) has three more calls, each answering canonical JSON text:

    athena_web.describe_book(data, name)                    # the workbook's sheets, headings, sample rows and AI text
    athena_web.arguments(text)                              # the recipe's ARGS with defaults, and whether it uses files
    athena_web.apply_changes(text, data, name, args_json, today=None, step=None)
                                                            # (JSON text, the changed copy's bytes or b"")
Each answers {"ok": false, "message": ...} for a file or recipe it can't use, in words for the person.

Recipes from a file (D89, compiler/athena_recipes.py): a .vcl, .txt, .md or Word .docx file the person opens.

    athena_web.read_recipe_file(data, name)                 # {"ok", "name", "recipes": [{"title", "text"}], "message"}

The wizard (D89, compiler/athena_wizard.py): ATHENA.exe's engine with copy and paste for the AI step.

    athena_web.wizard_reset(data_folder, today=None)        # a fresh wizard (the page's start, and after Cancel)
    athena_web.wizard_call(action, id, args_json, step=None)
        # action: ask, recipe, message, paste, answer, problems, meaning_message, meaning, practice, suggest, save,
        # view, restore -> {"ok", ...}; suggest (D183): [true] once the person ticked "invented data only" ->
        # {"ok", "suggestion": {"name", "text", "request"}}, the candidate file to download
    athena_web.words()                                      # EXAMPLE, TIPS, NEVER and the prompt's SHA-256
    athena_web.apply_changes_many(texts_json, data, name, args_list_json, today=None, step=None, read_data=None,
                                  read_name="")
        # several recipes, one after another, on one copy of the workbook (athena_book.apply_many); read_data is
        # the workbook a recipe only reads (D120)
    athena_web.fill_document(text, template, template_name, args_json, today=None, book_data=None, book_name="",
                             step=None)
        # (JSON text, the filled .docx's bytes or b""): a DOCUMENT recipe on the person's Word template (D121)

The recipe finder (D129, compiler/athena_finder.py): the proven recipes closest to a request, adapted to a workbook.

    athena_web.find(request, headings_json)                 # {"ok", "results": [...], "weak"}; headings: {sheet: [...]}
    athena_web.propose(id, headings_json)                   # {"ok", "renames", "missing", "sheet_map"} for that recipe
    athena_web.adapt(id, headings_json, accepted_json, today=None)
                                                            # {"ok", "id", "text", "renames", "missing", "message"}
"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from errcodes import tag  # noqa: E402
from athena_engine import Attempt, bas_text, feedback, module_name, plain_result, prove, read_reply  # noqa: E402


def result(text, today=None, step=None):
    """The pasted reply (an AI's whole reply, or a recipe on its own), proven by the engine, as plain data.
    step(name) hears each stage as it starts: checking, testing, building."""
    if isinstance(today, str):
        today = datetime.date.fromisoformat(today)
    reply = read_reply(text)
    out = {"reply": reply.kind, "question": "", "proven": False, "kind": "", "name": "", "findings": [], "tests": [],
           "problems": [], "module": "", "bas": "", "offline_only": False}
    if reply.kind == "question":
        out.update(question=reply.text, words="the AI asked a question instead of writing a recipe")
        return out
    if reply.kind == "none":
        out.update(problems=[f"{reply.problem}{tag(reply.problem)}"], words=plain_result(Attempt(1, "person")))
        return out
    proof = prove(reply.text, today, step=step, offline=True)   # ATHENA Offline proves its own recipes (D118)
    out.update(proven=proof.ok, words=plain_result(Attempt(1, "person", reply, proof)), kind=proof.kind,
               name=proof.name, problems=feedback(proof),
               findings=[{"stage": f.stage, "line": f.line, "severity": f.severity, "message": str(f.message),
                          "code": f.code} for f in proof.findings],
               tests=[{"line": t.line, "passed": t.passed, "result": t.result, "errors": t.errors,
                       "failed": [{"message": str(m), "code": c} for m, c in t.failed]} for t in proof.tests])
    out["offline_only"] = proof.offline_only   # D118: proven, but no VBA (a DOCUMENT or a read= recipe)
    if proof.ok and proof.module:
        out.update(module=module_name(proof.name), bas=bas_text(module_name(proof.name), proof.module))
    return out


def canonical(data):
    """One JSON text for one result: sorted keys, no spaces, every character kept as it is."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def check(text, today=None, step=None):
    """result() as canonical JSON text: what the page's worker hands to the page."""
    return canonical(result(text, today, step))


# ---------------------------------------------------------------- the upload (D87)

def _book():
    import athena_book   # here, so that checking a recipe never needs the workbook reader
    return athena_book


def _bytes(data):
    """A workbook's bytes, from bytes or from the Uint8Array the page's worker hands over."""
    return bytes(data.to_py() if hasattr(data, "to_py") else data)


def describe_book(data, name):
    """The uploaded workbook, described (canonical JSON text)."""
    book = _book()
    try:
        return canonical({"ok": True, **book.describe(_bytes(data), str(name))})
    except book.BookError as ex:
        return canonical({"ok": False, "message": str(ex)})


def arguments(text):
    """What a recipe's procedure takes, and whether it works with files (canonical JSON text)."""
    book = _book()
    try:
        return canonical({"ok": True, "args": book.arguments(text), "files": book.uses_files(text)})
    except book.BookError as ex:
        return canonical({"ok": False, "message": str(ex)})


def apply_changes(text, data, name, args_json, today=None, step=None):
    """Make a recipe's changes on a copy of the uploaded workbook: (canonical JSON text, the copy's bytes or b"").
    step(name) hears each stage as it starts: checking, testing, building, reading, running, writing."""
    book = _book()
    args = json.loads(args_json) if isinstance(args_json, str) else dict(args_json or {})
    try:
        result, out = book.apply(text, _bytes(data), str(name), args, today, step)
    except book.BookError as ex:
        return canonical({"ok": False, "message": str(ex)}), b""
    return canonical(result), out or b""


# ---------- recipes from a file (D89) ----------

def read_recipe_file(data, name):
    """The recipes in a file the person opened (canonical JSON text)."""
    import athena_recipes
    return canonical(athena_recipes.read_recipes(_bytes(data), str(name)))


# ---------- the wizard (D89) ----------

_WIZARD = {}


def wizard_reset(data_folder="/athena-data", today=None):
    """A fresh wizard: the page's start, and its first call after Cancel stopped the browser's Python."""
    import athena_wizard
    _WIZARD["wizard"] = athena_wizard.Wizard(data_folder, today)
    return canonical({"ok": True})


def wizard_call(action, id, args_json, step=None):
    """One wizard action, as canonical JSON: {"ok": true, "view" | "text" | "saved" | "views": ...} or
    {"ok": false, "message": ...} for something the person can put right."""
    import athena_wizard
    if "wizard" not in _WIZARD:
        wizard_reset()
    w = _WIZARD["wizard"]
    args = json.loads(args_json) if isinstance(args_json, str) else list(args_json or [])
    try:
        if action == "ask":
            return canonical({"ok": True, "view": w.ask(id, args[0], args[1] if len(args) > 1 else None, step)})
        if action == "recipe":
            return canonical({"ok": True, "view": w.recipe(id, args[0], args[1] if len(args) > 1 else "", step)})
        if action == "message":
            return canonical({"ok": True, "text": w.message(id, bool(args[0]) if args else True)})
        if action == "paste":
            return canonical({"ok": True, "view": w.paste(id, args[0], step)})
        if action == "answer":
            return canonical({"ok": True, "view": w.answer(id, args[0], step)})
        if action == "problems":
            return canonical({"ok": True, "view": w.send_problems(id, step)})
        if action == "meaning_message":   # the meaning check (D176)
            return canonical({"ok": True, "text": w.meaning_message(id)})
        if action == "meaning":
            return canonical({"ok": True, "view": w.meaning(id, args[0])})
        if action == "practice":   # the practice-run check (D177)
            return canonical({"ok": True, "result": w.check_practice(id, args[0] if args else "")})
        if action == "suggest":   # Suggest for the corpus (D183): only a JSON true is the tick
            return canonical({"ok": True, "suggestion": w.suggest(id, bool(args) and args[0] is True)})
        if action == "save":
            return canonical({"ok": True, "saved": w.save(id, args[0] if args else {})})
        if action == "view":
            return canonical({"ok": True, "view": w.view(id)})
        if action == "restore":
            return canonical({"ok": True, "views": w.restore(args[0] if args else [], step)})
    except athena_wizard.WizardError as ex:
        return canonical({"ok": False, "message": str(ex)})
    raise ValueError(f"no wizard action {action!r}")


def words():
    """ATHENA's own words for the page (the same as ATHENA.exe's), and the Orchestrator prompt's SHA-256, by which
    the page knows whether the prompt changed since the person last put it in their Orchestrator project."""
    import hashlib
    import athena_words
    from athena_engine import PROMPT
    prompt = PROMPT.read_bytes()
    return canonical({"example": athena_words.EXAMPLE, "tips": athena_words.TIPS, "never": athena_words.NEVER,
                      "prompt": prompt.decode("utf-8"), "prompt_sha256": hashlib.sha256(prompt).hexdigest()})


def apply_changes_many(texts_json, data, name, args_list_json, today=None, step=None, read_data=None, read_name=""):
    """Several recipes, one after another, on one copy of the uploaded workbook: (canonical JSON, the copy's bytes or b"").
    read_data, read_name: the workbook a recipe only reads (D120), or None; it is never changed or written."""
    book = _book()
    texts = json.loads(texts_json) if isinstance(texts_json, str) else list(texts_json)
    args_list = json.loads(args_list_json) if isinstance(args_list_json, str) else list(args_list_json or [])
    read = (_bytes(read_data), str(read_name)) if read_data is not None else None
    try:
        result, out = book.apply_many(texts, _bytes(data), str(name), args_list, today, step, read)
    except book.BookError as ex:
        return canonical({"ok": False, "message": str(ex)}), b""
    return canonical(result), out or b""


def fill_document(text, template, template_name, args_json, today=None, book_data=None, book_name="", step=None):
    """Fill the person's Word template with a DOCUMENT recipe (D121): (canonical JSON text, the new .docx's bytes or b"").
    book_data, book_name: the workbook the recipe reads, or None. Neither file is changed."""
    book = _book()
    args = json.loads(args_json) if isinstance(args_json, str) else dict(args_json or {})
    read = (_bytes(book_data), str(book_name)) if book_data is not None else None
    try:
        result, out = book.fill_document(text, _bytes(template), str(template_name), args, today, read, step)
    except book.BookError as ex:
        return canonical({"ok": False, "message": str(ex)}), b""
    return canonical(result), out or b""


# ---------- the recipe finder (D129) ----------

def _headings(headings_json):
    value = json.loads(headings_json) if isinstance(headings_json, str) and headings_json else headings_json
    return {str(k): [str(h) for h in v if str(h).strip()] for k, v in (value or {}).items()}


def find(request, headings_json=None):
    """The closest proven recipes in ATHENA's library (canonical JSON text). weak: even the best matches few of the
    request's words, so the page says nothing in the library matches well."""
    import athena_finder as kf
    results = kf.search(str(request), _headings(headings_json) or None)
    return canonical({"ok": True, "results": results, "weak": not results or results[0]["strength"] < kf.WEAK})


def propose(item_id, headings_json=None):
    """The column renames the finder would make for one library recipe on this workbook (canonical JSON text)."""
    import athena_finder as kf
    try:
        plan = kf.proposal(kf.entry(str(item_id))["spec"], _headings(headings_json))
    except kf.FinderError as ex:
        return canonical({"ok": False, "message": str(ex)})
    return canonical({"ok": True, **plan})


def adapt(item_id, headings_json=None, accepted_json=None, today=None):
    """The library recipe with the renames the person ticked, proven again (canonical JSON text). text is the recipe
    to hand to the wizard; when the renamed recipe isn't proven, ok is false and text is the original."""
    import athena_finder as kf
    if isinstance(today, str) and today:
        today = datetime.date.fromisoformat(today)
    accepted = json.loads(accepted_json) if isinstance(accepted_json, str) and accepted_json else accepted_json
    try:
        spec = kf.entry(str(item_id))["spec"]
    except kf.FinderError as ex:
        return canonical({"ok": False, "id": str(item_id), "text": "", "message": str(ex), "renames": [], "missing": []})
    out = kf.adapt(spec, _headings(headings_json), accepted, today or None)
    return canonical({"id": str(item_id), **out})
