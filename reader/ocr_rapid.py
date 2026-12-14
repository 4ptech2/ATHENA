"""The CV reader's optional second OCR engine (D150): RapidOCR, PaddleOCR's models through ONNX Runtime, on the CPU.

Installed apart (requirements-reader-ocr2.txt, pinned by SHA-256); its models come inside its wheel, so nothing is
downloaded at run time. The reader works with Tesseract alone when it is missing.

ONNX Runtime needs Microsoft's C++ runtime 14.40 or newer. An older msvcp140.dll in Windows (Boss's PC has 14.29) makes
`import onnxruntime` crash the whole program, which no `try` can catch. So the engine is first tried in a separate
process; if the runtime is too old, a newer msvcp140.dll that came inside the pinned wheels (shapely's or numpy's) is
loaded first under its own name, from a copy in the temp folder. Nothing in Windows or the installed packages changes.
"""
import ctypes
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VERSION = 1            # raise it when this engine reads differently: the reader's text cache follows it
NEEDED = (14, 40)      # the C++ runtime ONNX Runtime 1.32 is built for
_engine = None
_why_not = None


def _file_version(path):
    """(major, minor, build, private) of a Windows file, or None."""
    if os.name != "nt":
        return None
    version = ctypes.windll.version
    size = version.GetFileVersionInfoSizeW(str(path), None)
    if not size:
        return None
    block = ctypes.create_string_buffer(size)
    if not version.GetFileVersionInfoW(str(path), 0, size, block):
        return None
    info, length = ctypes.c_void_p(), ctypes.c_uint()
    if not version.VerQueryValueW(block, "\\", ctypes.byref(info), ctypes.byref(length)) or length.value < 52:
        return None
    words = (ctypes.c_uint32 * 13).from_address(info.value)
    ms, ls = words[2], words[3]
    return ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF


def _runtime_in_use():
    """The msvcp140.dll Windows would give ONNX Runtime: one already loaded, else Python's folder, else System32."""
    if os.name != "nt":
        return None
    kernel = ctypes.windll.kernel32
    kernel.GetModuleHandleW.restype = ctypes.c_void_p
    handle = kernel.GetModuleHandleW("msvcp140.dll")
    if handle:
        buffer = ctypes.create_unicode_buffer(1024)
        kernel.GetModuleFileNameW(ctypes.c_void_p(handle), buffer, 1024)
        return Path(buffer.value), True
    for folder in (Path(sys.executable).parent, Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"):
        if (folder / "msvcp140.dll").is_file():
            return folder / "msvcp140.dll", False
    return None


def _newer_runtime():
    """The newest msvcp140*.dll inside the installed wheels' .libs folders, if it is new enough."""
    found = []
    for site in {Path(p) for p in sys.path if p.endswith("site-packages")}:
        for dll in site.glob("*.libs/msvcp140*.dll"):
            version = _file_version(dll)
            if version and version[:2] >= NEEDED:
                found.append((version, dll))
    return max(found)[1] if found else None


def _prepare_runtime():
    """None when ONNX Runtime can load, else why not. May load a newer msvcp140.dll first."""
    if os.name != "nt":
        return None
    in_use = _runtime_in_use()
    if in_use:
        version = _file_version(in_use[0])
        if version and version[:2] >= NEEDED:
            return None
        if in_use[1]:
            return f"an older C++ runtime ({'.'.join(map(str, version or ()))}) is already loaded"
    newer = _newer_runtime()
    if not newer:
        return "Microsoft's C++ runtime is older than 14.40 and no newer copy came with the packages"
    version = ".".join(map(str, _file_version(newer)))
    copy = Path(tempfile.gettempdir()) / f"athena-reader-msvcp140-{version}" / "msvcp140.dll"
    if not copy.is_file():
        copy.parent.mkdir(exist_ok=True)
        shutil.copyfile(newer, copy)
    ctypes.WinDLL(str(copy))
    return None


def _load():
    reason = _prepare_runtime()
    if reason:
        raise RuntimeError(reason)
    import onnxruntime  # noqa: F401
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def engine():
    """The RapidOCR engine, or None (then `why_not()` says why). Tried once in a separate process first, because a
    wrong runtime crashes instead of raising."""
    global _engine, _why_not
    if _engine or _why_not:
        return _engine
    if not importlib.util.find_spec("rapidocr_onnxruntime"):   # found, not imported: importing loads ONNX Runtime
        _why_not = "not installed (requirements-reader-ocr2.txt)"
        return None
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    try:
        done = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "--probe"], capture_output=True,
                              timeout=180, **flags)
        probe = done.stdout.decode("utf-8", "replace").strip().splitlines()
    except (OSError, subprocess.TimeoutExpired) as error:
        done, probe = None, [str(error)]
    if not done or done.returncode != 0 or not probe or probe[-1] != "ok":
        _why_not = (probe[-1] if probe and done and done.returncode == 1 else "crashed when loaded on this computer")
        return None
    try:
        _engine = _load()
    except Exception as error:   # e.g. an older runtime already loaded in this program: never imported then
        _why_not = str(error)
    return _engine


def why_not():
    return _why_not


def _rows(found):
    """RapidOCR's text pieces ([corners, text, score]) to lines: pieces on the same row, close together, joined left
    to right. Returns (text, confidence 0 to 100, one box per line)."""
    pieces = []
    for corners, text, score in found or []:
        text = re.sub(r"\s+", " ", str(text)).strip()
        if not text:
            continue
        xs, ys = [float(p[0]) for p in corners], [float(p[1]) for p in corners]
        pieces.append({"box": [min(xs), min(ys), max(xs), max(ys)], "text": text, "score": float(score)})
    pieces.sort(key=lambda p: ((p["box"][1] + p["box"][3]) / 2, p["box"][0]))
    rows = []
    for piece in pieces:
        box = piece["box"]
        height = box[3] - box[1]
        for row in rows:
            last = row[-1]["box"]
            overlap = min(box[3], last[3]) - max(box[1], last[1])
            gap = box[0] - last[2]
            if overlap > 0.5 * min(height, last[3] - last[1]) and -height < gap < 4 * max(height, last[3] - last[1]):
                row.append(piece)
                break
        else:
            rows.append([piece])
    for row in rows:
        row.sort(key=lambda p: p["box"][0])
    rows.sort(key=lambda r: (min(p["box"][1] for p in r), min(p["box"][0] for p in r)))
    lines = [" ".join(p["text"] for p in row) for row in rows]
    boxes = [[round(min(p["box"][0] for p in row)), round(min(p["box"][1] for p in row)),
              round(max(p["box"][2] for p in row)), round(max(p["box"][3] for p in row))] for row in rows]
    letters = sum(len(p["text"]) for p in pieces)
    confidence = round(100 * sum(p["score"] * len(p["text"]) for p in pieces) / letters) if letters else 0
    return "\n".join(lines), confidence, boxes


def read(picture):
    """(text, confidence, boxes) of one upright picture, like cv_text.ocr_image."""
    found, _ = engine()(str(picture))
    return _rows(found)


if __name__ == "__main__" and sys.argv[1:] == ["--probe"]:
    try:
        _load()
    except Exception as error:
        print(error)
        sys.exit(1)
    print("ok")
