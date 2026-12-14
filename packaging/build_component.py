"""Build ATHENA's private runtime for BlueForce (KB-1, D180, docs/athena-component.md): the folder athena\\.

    python packaging/build_component.py --out DIR [--commit HEAD] [--python DIR] [--tesseract DIR]

ATHENA lives inside BlueForce (D178): BlueForce's folder carries athena\\, which runs on a computer that has no Python
and no Tesseract installed. This script makes that folder from this PC's own Python and Tesseract (no downloads) and
this repo at one commit, using only Python's standard library:

  athena/python/      a trimmed copy of Python: the programs and DLLs, Lib without its tests, tkinter, IDLE and the
                      site-packages, then only the distributions ATHENA imports (lark, openpyxl with et_xmlfile,
                      pypdfium2), each file checked against the hash its installer recorded; python311._pth makes the
                      copy ignore PYTHONPATH, PYTHONHOME, the registry and any other Python on the computer
  athena/tesseract/   tesseract.exe and only the DLLs it loads (found by reading the programs' import tables), with
                      the eng, hin and osd data and the configs the reader's word table needs
  athena/app/         this repo's compiler/, reader/, vcl/, blueforce/ (the start module BlueForce's launcher loads,
                      KB-2), vba/ForgeLib.bas and the data files they read, exactly as committed (git archive): never
                      samples/, tests/, docs/, data/verified or data/eval
  athena/licences/    the licence texts, and NOTICE.txt, which says where each one came from
  athena/MANIFEST.json  the commit, the API, the versions, what the copy still needs from Windows, and every
                      file's path, size and SHA-256

The second OCR engine, RapidOCR, stays out (D180): it would triple the size and can crash on computers with an older
C++ runtime; the reader works without it. DIR must be outside the repo (or under its git-ignored build/), and new or
empty: nothing is ever overwritten. The folder is written as athena.partial and renamed when it is whole.
Exit 0 when built, 1 otherwise.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
LICENCES = ROOT / "packaging" / "offline" / "licences"
DEFAULT_PYTHON = Path(sys.base_prefix)
DEFAULT_TESSERACT = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR"
FOLDER = "athena"

# ---------- what goes in ----------

PYTHON_TOP = ("python.exe", "pythonw.exe", "python311.dll", "python3.dll", "vcruntime140.dll", "vcruntime140_1.dll")
DLLS_LEFT_OUT = re.compile(r"(_tkinter\.pyd|tcl\d+t\.dll|tk\d+t\.dll|_test\w*\.pyd|_ctypes_test\.pyd|.*\.ico|.*\.cat)",
                           re.I)
LIB_LEFT_OUT = {"test", "tkinter", "idlelib", "turtledemo", "ensurepip", "site-packages", "venv", "lib2to3"}
LIB_TESTS = {"test", "tests", "idle_test"}   # a package's own tests, at any depth
DISTRIBUTIONS = ("lark", "openpyxl", "et_xmlfile", "pypdfium2")   # what reader/ and compiler/ import (no RapidOCR)
PTH = ("Lib", r"Lib\site-packages", "DLLs", r"..\app\reader", r"..\app\compiler", r"..\app\vcl", "import site")

LANGUAGES = ("eng", "hin", "osd")   # the reader's eng+hin, and osd for turning a page the right way up
TESSDATA_FOLDERS = ("configs", "tessconfigs")   # the reader asks for the word table, configs/tsv

APP_PATHS = ("compiler", "reader", "vcl", "blueforce", "vba/ForgeLib.bas", "data/library.json", "data/domain",
             "data/templates")
NEVER = ("samples/", "tests/", "docs/", "data/verified/", "data/eval/", "data/repair/", "data/results/", "dist/",
         "build/", "web/", "packaging/", "train/", "app/", "specs/")

API = re.compile(rb"^API = (\d+)", re.M)

# What the copy may still take from the computer: Windows' own DLLs, there on every Windows 10 and later. A Visual C++
# runtime (vcruntime*, msvcp*) or any other library is not on every computer, so a copy that needs one is refused.
WINDOWS_SETS = re.compile(r"(api|ext)-ms-win-[a-z0-9-]+\.dll")
WINDOWS_DLLS = frozenset(f"{name}.dll" for name in (
    "advapi32", "bcrypt", "cabinet", "cfgmgr32", "comctl32", "comdlg32", "crypt32", "dbghelp", "dnsapi", "dwmapi", "gdi32",
    "gdiplus", "imm32", "iphlpapi", "kernel32", "kernelbase", "mpr", "msi", "msimg32", "msvcrt", "mswsock", "ncrypt",
    "netapi32", "normaliz", "ntdll", "ole32", "oleaut32", "powrprof", "psapi", "rpcrt4", "secur32", "setupapi", "shell32",
    "shlwapi", "ucrtbase", "urlmon", "user32", "userenv", "usp10", "uxtheme", "version", "winhttp", "wininet", "winmm",
    "wintrust", "wldap32", "ws2_32", "wtsapi32")) | {"winspool.drv"}


def not_windows(names):
    """The DLLs among names that Windows itself may not have."""
    return sorted(n for n in names if n.lower() not in WINDOWS_DLLS and not WINDOWS_SETS.fullmatch(n.lower()))


class Refused(Exception):
    """The build cannot go on: a folder, a file or a check is not what it must be."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---------- the programs' import tables ----------

def pe_imports(path):
    """The DLL names a Windows program or DLL loads at start or on first use (its import and delay-import tables)."""
    try:
        return _pe_imports(Path(path).read_bytes())
    except (struct.error, ValueError, IndexError):   # cut short, or a name without its end
        raise Refused(f"{Path(path).name} is not a readable Windows program") from None


def _pe_imports(data):
    if data[:2] != b"MZ":
        raise ValueError("no MZ")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("no PE")
    sections, optional_size = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    optional = pe + 24
    wide = struct.unpack_from("<H", data, optional)[0] == 0x20B   # PE32+ (64-bit), else PE32
    base = struct.unpack_from("<Q", data, optional + 24)[0] if wide else struct.unpack_from("<I", data, optional + 28)[0]
    count = struct.unpack_from("<I", data, optional + (108 if wide else 92))[0]   # how many data directories it has
    directories = optional + (112 if wide else 96)
    table = optional + optional_size
    spans = [struct.unpack_from("<IIII", data, table + 40 * i + 8) for i in range(sections)]

    def offset(rva):
        for size, address, raw_size, raw in spans:
            if address <= rva < address + max(size, raw_size):
                return rva - address + raw
        raise ValueError("an import points outside the file")

    def text(rva):
        start = offset(rva)
        return data[start:data.index(b"\0", start)].decode("ascii")

    names = []
    for index, width, at in ((1, 20, 12), (13, 32, 4)):   # imports: Name at +12; delay imports: DllNameRVA at +4
        if index >= count:
            continue
        rva, size = struct.unpack_from("<II", data, directories + 8 * index)
        if not rva or not size:
            continue
        place = offset(rva)
        while True:
            entry = data[place:place + width]
            if len(entry) < width:
                raise ValueError("an import table runs past the end of the file")   # never read as fewer imports
            if not any(entry):
                break
            name = struct.unpack_from("<I", entry, at)[0]
            if index == 13 and not entry[0] & 1:   # an old delay import gives an address, not an RVA
                name -= base
            names.append(text(name))
            place += width
    return names


def dll_closure(starts, folder):
    """(the files under folder that starts load, directly or through each other; the DLLs they need from Windows).
    A DLL is the folder's when a file of that name, in any case, is directly in it."""
    here = {p.name.lower(): p.name for p in Path(folder).iterdir() if p.is_file()}
    inside, windows, todo = set(), set(), [Path(folder) / s for s in starts]
    while todo:
        path = todo.pop()
        if path.name in inside:
            continue
        inside.add(path.name)
        for name in pe_imports(path):
            if name.lower() in here:
                todo.append(Path(folder) / here[name.lower()])
            else:
                windows.add(name.lower())
    return inside, windows


def windows_needs(folder):
    """The DLLs the programs, DLLs and modules under folder need and do not hold themselves, by name."""
    files = [p for p in Path(folder).rglob("*") if p.is_file() and p.suffix.lower() in (".exe", ".dll", ".pyd")]
    held = {p.name.lower() for p in files}
    return sorted({name.lower() for p in files for name in pe_imports(p)} - held)


# ---------- the parts ----------

def _record(dist_info):
    """[(path relative to site-packages, the sha256 its installer recorded or None)] from a RECORD file."""
    with (dist_info / "RECORD").open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.reader(handle) if row]
    out = []
    for row in rows:
        digest = None
        if len(row) > 1 and row[1].startswith("sha256="):
            raw = row[1][len("sha256="):]
            digest = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)).hex()
        out.append((row[0], digest))
    return out


def site_packages(python):
    """{path under python/: source} for the distributions ATHENA imports, as their RECORDs list them, each file
    refused unless its bytes match the hash its installer recorded (a changed install is never copied). Only RECORD
    itself has no hash; direct_url.json is left out, as it names the folder the package was installed from."""
    packages = Path(python) / "Lib" / "site-packages"
    files = {}
    for name in DISTRIBUTIONS:
        found = sorted(packages.glob(f"{name}-*.dist-info"))
        if len(found) != 1:
            raise Refused(f"site-packages must hold exactly one {name}, found {len(found)}")
        if not (found[0] / "RECORD").is_file():
            raise Refused(f"{found[0].name} has no RECORD: the install cannot be checked")
        for rel, digest in _record(found[0]):
            if not rel or "\\" in rel:
                raise Refused(f"{name}: its RECORD has a name pip never writes: {rel!r}")
            parts = PurePosixPath(rel).parts
            if parts[0] == ".." or "__pycache__" in parts or rel == f"{found[0].name}/direct_url.json":
                continue   # a program for Scripts\, a cache Python makes again, or where it was installed from
            if ".." in parts or rel.startswith(("/", "\\")) or ":" in rel:
                raise Refused(f"{name}: its RECORD names {rel}, outside site-packages")
            if digest is None and rel != f"{found[0].name}/RECORD":
                raise Refused(f"{name}: {rel} has no hash in its RECORD, so it cannot be checked")
            source = packages / rel
            if not source.is_file():
                raise Refused(f"{name}: {rel} is in its RECORD but not installed")
            if digest and sha256(source.read_bytes()) != digest:
                raise Refused(f"{name}: {rel} does not match its RECORD: the install was changed")
            files[f"Lib/site-packages/{rel}"] = source
    return files


def python_files(python):
    """{path under python/: source}: the programs, DLLs\\ and Lib\\, trimmed, and the site-packages ATHENA needs."""
    python = Path(python)
    files = {}
    for name in PYTHON_TOP:
        if not (python / name).is_file():
            raise Refused(f"{python} has no {name}: is it a Python 3.11 folder?")
        files[name] = python / name
    for path in sorted((python / "DLLs").iterdir()):
        if path.is_file() and not DLLS_LEFT_OUT.fullmatch(path.name):
            files[f"DLLs/{path.name}"] = path
    lib = python / "Lib"
    for path in sorted(lib.rglob("*")):
        rel = path.relative_to(lib)
        if not path.is_file() or rel.parts[0] in LIB_LEFT_OUT or "__pycache__" in rel.parts:
            continue
        if LIB_TESTS & set(rel.parts[:-1]):
            continue
        files[f"Lib/{rel.as_posix()}"] = path
    files.update(site_packages(python))
    return files


def tesseract_files(tesseract):
    """{path under tesseract/: source}, and the DLLs it needs from Windows."""
    tesseract = Path(tesseract)
    if not (tesseract / "tesseract.exe").is_file():
        raise Refused(f"{tesseract} has no tesseract.exe")
    inside, windows = dll_closure(["tesseract.exe"], tesseract)
    if not_windows(windows):
        raise Refused(f"Tesseract needs {', '.join(not_windows(windows))}, which it does not hold and Windows may not have")
    files = {name: tesseract / name for name in sorted(inside)}
    data = tesseract / "tessdata"
    for lang in LANGUAGES:
        if not (data / f"{lang}.traineddata").is_file():
            raise Refused(f"Tesseract has no {lang}.traineddata")
        files[f"tessdata/{lang}.traineddata"] = data / f"{lang}.traineddata"
    for folder in TESSDATA_FOLDERS:
        for path in sorted((data / folder).rglob("*")):
            if path.is_file():
                files[f"tessdata/{path.relative_to(data).as_posix()}"] = path
    if "tessdata/configs/tsv" not in files:
        raise Refused("Tesseract has no tessdata/configs/tsv, which the reader's word table needs")
    return files, sorted(windows)


def app_files(commit):
    """{path under app/: bytes}: APP_PATHS at commit, exactly as committed."""
    archive = subprocess.run(["git", "-C", str(ROOT), "-c", "core.autocrlf=false", "archive", "--format=tar", commit,
                              "--", *APP_PATHS], capture_output=True, check=False)   # the committed bytes, unconverted
    if archive.returncode:
        raise Refused(f"git archive failed: {archive.stderr.decode('utf-8', 'replace').strip()}")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as tar:
        for member in tar:
            if not member.isfile():
                continue
            if member.name.startswith(NEVER) or "__pycache__" in member.name.split("/"):
                raise Refused(f"{member.name} must never travel in athena\\app")
            files[member.name] = tar.extractfile(member).read()
    if "reader/cv_service.py" not in files:
        raise Refused(f"commit {commit} has no reader/cv_service.py")
    return files


def licence_files(python, tesseract):
    """{path under licences/: bytes}, with NOTICE.txt naming each part, its licence and where its text came from."""
    python, tesseract = Path(python), Path(tesseract)
    packages = python / "Lib" / "site-packages"
    out = {"python-LICENSE.txt": (python / "LICENSE.txt").read_bytes()}
    for name in ("lark-MIT.txt", "openpyxl-MIT.txt", "et_xmlfile-MIT.txt", "et_xmlfile-PSF.txt"):
        out[name] = (LICENCES / name).read_bytes()
    pdfium = next(packages.glob("pypdfium2-*.dist-info")) / "licenses"
    for path in sorted(pdfium.rglob("*")):
        if path.is_file():
            out[f"pypdfium2/{path.relative_to(pdfium).as_posix()}"] = path.read_bytes()
    for name in ("LICENSE", "AUTHORS"):
        if not (tesseract / "doc" / name).is_file():
            raise Refused(f"Tesseract's doc folder has no {name}, which its licence asks to travel with it")
        out[f"tesseract-{name}.txt"] = (tesseract / "doc" / name).read_bytes()
    return out


NOTICE = """ATHENA's private runtime: what is in athena\\ and under which licence (KB-1, D180).

Nothing here was downloaded: every part was copied from the Python and Tesseract installed on Boss's PC.

athena\\app        ATHENA's own code, from the KGC-ATHENA repository at commit {commit}.
athena\\python     Python {python} (Python Software Foundation License): python-LICENSE.txt, from the Python folder.
                  lark (MIT): lark-MIT.txt. openpyxl (MIT): openpyxl-MIT.txt. et_xmlfile (MIT, with PSF parts):
                  et_xmlfile-MIT.txt and et_xmlfile-PSF.txt; these three from the repo's packaging/offline/licences.
                  pypdfium2 and the PDFium it carries (Apache 2.0, BSD-3-Clause, CC-BY-4.0, and PDFium's own parts:
                  FreeType, libjpeg-turbo, libpng, ICU and others): pypdfium2\\, copied whole from its install.
                  Each package's own licence files also travel in its .dist-info folder.
athena\\tesseract  Tesseract {tesseract} (Apache 2.0, copyright Google and the Tesseract contributors):
                  tesseract-LICENSE.txt and tesseract-AUTHORS.txt, from Tesseract's doc folder. Leptonica {leptonica}
                  (BSD 2-clause, copyright Dan Bloomberg and others) and the libraries Tesseract's DLLs hold (libjpeg,
                  libpng, libtiff, zlib, libwebp, OpenJPEG, giflib and others, each under its own permissive licence)
                  came inside the Tesseract install, which holds no licence texts for them; the texts for the same
                  projects in pypdfium2\\BUILD_LICENSES apply.
                  Its data (eng, hin, osd) is from the tessdata project, Apache 2.0.

RapidOCR, the reader's optional second OCR engine, is not in this copy (D180).
"""


def _version(command, pattern):
    """The first match of pattern in what command prints, or "unknown"."""
    try:
        done = subprocess.run(command, capture_output=True, timeout=60, check=False)
    except OSError:
        return "unknown"
    found = re.search(pattern, (done.stdout + done.stderr).decode("utf-8", "replace"))
    return found[1] if found else "unknown"


def versions(python, tesseract):
    """(python, tesseract, leptonica): what the programs themselves say."""
    return (_version([str(Path(python) / "python.exe"), "-I", "-c", "import platform; print(platform.python_version())"],
                     r"(\d+\.\d+\.\d+)"),
            _version([str(Path(tesseract) / "tesseract.exe"), "--version"], r"tesseract v?(\S+)"),
            _version([str(Path(tesseract) / "tesseract.exe"), "--version"], r"leptonica-(\S+)"))


# ---------- the folder ----------

def _same(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def check_out(out):
    """out, resolved: outside the repo or under its build/, and new or empty. The repo is also found by what the
    folders are, not only by how they are written (\\\\?\\D:\\..., a share of the same drive)."""
    out = Path(out).resolve()
    existing = out
    while not existing.exists() and existing != existing.parent:
        existing = existing.parent
    chain = [existing, *existing.parents]
    inside = out == ROOT or ROOT in out.parents or any(_same(p, ROOT) for p in chain)
    build = ROOT / "build"
    in_build = out == build or build in out.parents or any(_same(p, build) for p in chain)
    if inside and not in_build:
        raise Refused(f"{out} is inside the repo: choose a folder outside it, or under build/")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise Refused(f"{out} is not empty: choose a new folder (nothing is ever overwritten)")
    return out


def resolve(commit):
    done = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", f"{commit}^{{commit}}"],
                          capture_output=True, check=False)
    if done.returncode:
        raise Refused(f"{commit} is not a commit of this repo")
    return done.stdout.decode("ascii").strip()


def build(out, commit="HEAD", python=DEFAULT_PYTHON, tesseract=DEFAULT_TESSERACT, say=print, found_versions=None):
    """Write out/athena. Returns the manifest."""
    out = check_out(out)
    commit = resolve(commit)
    python, tesseract = Path(python), Path(tesseract)
    app = app_files(commit)
    api = API.search(app["reader/cv_service.py"])
    py_version, tess_version, lept_version = found_versions or versions(python, tesseract)
    tess, tess_windows = tesseract_files(tesseract)
    parts = {f"python/{rel}": src for rel, src in python_files(python).items()}
    parts.update({f"tesseract/{rel}": src for rel, src in tess.items()})
    written = {f"app/{rel}": data for rel, data in app.items()}
    written["python/python311._pth"] = ("\r\n".join(PTH) + "\r\n").encode("ascii")
    written.update({f"licences/{rel}": data for rel, data in licence_files(python, tesseract).items()})
    written["licences/NOTICE.txt"] = NOTICE.format(commit=commit, python=py_version, tesseract=tess_version,
                                                   leptonica=lept_version).replace("\n", "\r\n").encode("utf-8")
    clash = set(parts) & set(written)
    if clash:
        raise Refused(f"two parts want the same path: {sorted(clash)[0]}")
    partial = out / f"{FOLDER}.partial"
    out.mkdir(parents=True, exist_ok=True)
    partial.mkdir()
    entries = []
    try:
        whole = partial.resolve()
        for rel in sorted(set(parts) | set(written)):
            target = partial / rel
            if whole not in target.resolve().parents:
                raise Refused(f"{rel} would be written outside the new folder")
            target.parent.mkdir(parents=True, exist_ok=True)
            if rel in parts:
                shutil.copyfile(parts[rel], target)
            else:
                target.write_bytes(written[rel])
            body = target.read_bytes()
            entries.append({"path": rel, "size": len(body), "sha256": sha256(body)})
        manifest = {
            "component": "ATHENA", "commit": commit, "api": int(api[1]) if api else None,
            "python": py_version, "tesseract": tess_version, "leptonica": lept_version,
            "languages": list(LANGUAGES), "rapidocr": False,
            "fromWindows": {"python": windows_needs(partial / "python"), "tesseract": tess_windows},
            "files": len(entries), "bytes": sum(e["size"] for e in entries), "entries": entries,
        }
        if not_windows(manifest["fromWindows"]["python"]):
            raise Refused(f"Python needs {', '.join(not_windows(manifest['fromWindows']['python']))}, which it does not "
                          "hold and Windows may not have")
        (partial / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
        partial.rename(out / FOLDER)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)   # only the folder this run made
        raise
    say(f"ATHENA component from {commit[:7]}: {manifest['files']} files, {manifest['bytes'] / 1e6:.1f} MB "
        f"(Python {py_version}, Tesseract {tess_version}, API {manifest['api']})")
    say(str(out / FOLDER))
    return manifest


def main(argv):
    ap = argparse.ArgumentParser(prog="build_component.py", description="Build athena\\, ATHENA's private runtime.")
    ap.add_argument("--out", required=True, help="a new or empty folder, outside the repo or under build/")
    ap.add_argument("--commit", default="HEAD", help="the repo commit whose code travels (default HEAD)")
    ap.add_argument("--python", default=str(DEFAULT_PYTHON), help="the Python 3.11 folder to copy from")
    ap.add_argument("--tesseract", default=str(DEFAULT_TESSERACT), help="the Tesseract folder to copy from")
    args = ap.parse_args(argv)
    try:
        build(args.out, args.commit, args.python, args.tesseract)
    except (Refused, OSError, ValueError) as exc:
        print(f"build_component.py: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
