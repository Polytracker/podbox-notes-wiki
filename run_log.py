"""
run_log.py -- a full log of each Update iPod run, in "Update iPod log.txt".

Everything a run prints goes into the log as well as onto the screen, one
line at a time, each with the time it was written. A line that the screen
keeps rewriting (a progress bar, a spinner, a countdown) goes in once, as it
last stood, and any key or token in a web address it quotes as "…". The
waits behind those lines are written as lines of their own
(`event()`): which source was slow or busy, for what, which try, and how
long the wait was. So after a run you can tell what it waited on and why.

The log is started afresh for each run; the run before is kept as
"Update iPod log (previous).txt". Update iPod.bat names the log in
PODBOX_RUN_LOG, so every step of one run writes to the same file; run on
its own, notes_wiki.py starts a log of its own in the same place.

  python run_log.py SCRIPT.py [ARGS...]   runs a Python script, its output logged
  python run_log.py --note TEXT           adds a line to the log
  python run_log.py --done NAME CODE      a step's end, with its exit code

Only the standard library, so it can start before anything else is imported.
"""
import os
import re
import runpy
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = "PODBOX_RUN_LOG"
DEFAULT = HERE / "Update iPod log.txt"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# keys and tokens in web addresses an error line quotes: kept out of the log
SECRET = re.compile(r"(?i)\b((?:api_?key|auth_key|token|key|secret|access_token)=)[^&\s\"']+")
_lock = threading.Lock()
_state = {"path": None, "tag": ""}


def path():
    return _state["path"]


def previous(p):
    return p.with_name(p.stem + " (previous)" + p.suffix)


def new(p=None):
    """Starts a fresh log: the last one kept as "(previous)", a heading with
    the date and time. Returns its path, also put in PODBOX_RUN_LOG for every
    step that comes after."""
    p = Path(p or os.environ.get(ENV) or DEFAULT)
    try:
        if p.exists():
            os.replace(p, previous(p))
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"Update iPod log, {time.strftime('%A %d %B %Y, %H:%M:%S')}\n"
                    "Each line has the time it was written. Lines a window rewrites (progress,\n"
                    "countdowns) are written once, as they last stood.\n\n")
    except OSError:
        return None
    os.environ[ENV] = str(p)
    return p


def clean(text):
    """What a line shows once a window has drawn it: the part after its last
    carriage return, without colour codes."""
    return SECRET.sub(r"\1…", ANSI.sub("", text.split("\r")[-1])).rstrip()


def _append(lines):
    p = _state["path"]
    if not p or not lines:
        return
    stamp = time.strftime("%H:%M:%S")
    tag = f"[{_state['tag']}] " if _state["tag"] else ""
    with _lock:
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write("".join(f"{stamp}  {tag}{line}\n" for line in lines))
        except OSError:
            pass


def event(text):
    """A line for the log only: something the screen showed only for a moment."""
    text = clean(text)
    if text:
        _append([text])


class Tee:
    """A stream that writes to the screen as before, and each finished line,
    as it last stood, to the log."""
    def __init__(self, out):
        self._out, self._part = out, ""

    def __getattr__(self, name):                    # isatty, fileno, encoding, flush...
        return getattr(self._out, name)

    def write(self, text):
        n = self._out.write(text)
        if _state["path"] and text:
            parts = (self._part + text).split("\n")
            self._part = parts[-1][-2000:]
            _append([line for line in (clean(l) for l in parts[:-1]) if line.strip()])
        return n

    def close_line(self):
        if self._part and clean(self._part).strip():
            _append([clean(self._part)])
        self._part = ""


def start(tag="", create=True):
    """Logs this process's output, if a run log is named (PODBOX_RUN_LOG);
    else starts one (with create). Call it before anything that keeps a copy of
    sys.stdout (wiki.show does)."""
    if _state["path"]:
        return _state["path"]
    p = os.environ.get(ENV)
    p = Path(p) if p else (new() if create else None)
    if not p:
        return None
    _state["path"], _state["tag"] = p, tag
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name)
        if stream is not None and not isinstance(stream, Tee):
            setattr(sys, name, Tee(stream))
    import atexit
    atexit.register(_finish)
    return p


def _finish():
    for stream in (sys.stdout, sys.stderr):
        while stream is not None and not isinstance(stream, Tee) and hasattr(stream, "_out"):
            stream = stream._out                    # watch's own wrapper around it
        if isinstance(stream, Tee):
            stream.close_line()


def main(argv):
    if argv[:1] == ["--note"]:
        if os.environ.get(ENV):
            _state["path"] = Path(os.environ[ENV])
            event(" ".join(argv[1:]))
        return 0
    if argv[:1] == ["--done"] and len(argv) == 3:
        if os.environ.get(ENV):
            _state["path"] = Path(os.environ[ENV])
            code = argv[2]
            event(f"{argv[1]}: " + ("finished" if code == "0" else f"stopped with exit code {code}"))
        return 0
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    script = Path(argv[0]).resolve()
    sys.modules.setdefault("run_log", sys.modules[__name__])   # one log, whoever imports it
    start()
    event(f"Running {script.name} {' '.join(argv[1:])}".rstrip())
    sys.argv = [str(script)] + argv[1:]
    sys.path.insert(0, str(script.parent))
    began = time.time()
    code = 0
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
        if not isinstance(e.code, (int, type(None))):
            print(e.code, file=sys.stderr)
    except BaseException:
        import traceback
        traceback.print_exc()
        code = 1
    event(f"{script.name} " + ("finished" if code == 0 else f"stopped with exit code {code}")
          + f" after {int(time.time() - began)} s")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
