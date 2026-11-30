"""How the run looks in the window: the banner, a heading for each stage,
progress bars, a spinner while waiting on something with no count, and
colour for what went well, what was skipped and what failed.

Colour and moving lines only when the output is a terminal; written to a
file (python notes_wiki.py > log.txt) it's plain lines. NO_COLOR=1 turns
colour off.
"""
import os
import sys
import threading
import time

OUT = sys.stdout
LIVE = OUT.isatty()
COLOUR = LIVE and not os.environ.get("NO_COLOR")

if COLOUR and os.name == "nt":
    try:                                   # let the Windows console read colour codes
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            k.SetConsoleMode(h, mode.value | 4)
    except Exception:
        COLOUR = False

try:
    "█░⠋✓".encode(OUT.encoding or "ascii")
    FANCY = True
except (UnicodeEncodeError, LookupError):
    FANCY = False

FULL, EMPTY = ("█", "░") if FANCY else ("#", "-")
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏" if FANCY else "|/-\\"
TICK, CROSS, DOT, ARROW = ("✓", "✗", "·", "▸") if FANCY else ("+", "x", "-", ">")


def paint(text, *codes):
    return f"\033[{';'.join(map(str, codes))}m{text}\033[0m" if COLOUR else text


def green(t): return paint(t, 32)
def yellow(t): return paint(t, "38;2;255;200;60")
def red(t): return paint(t, 31)
def grey(t): return paint(t, 90)
def bold(t): return paint(t, 1)
def cyan(t): return paint(t, 36)
def accent(t): return paint(t, "38;2;255;140;40")


def width():
    try:
        return os.get_terminal_size(OUT.fileno()).columns
    except (OSError, ValueError):
        return 100


def clock(seconds):
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


_line = threading.Lock()
active = [0]            # a spinner is drawing: the status line keeps out
drawn = [0.0]           # when a bar last drew: the status line waits a moment after
stage_start = [0.0]     # when the current stage began (watch.py ignores older progress lines)
waiting = lambda: ""    # what the run waits on (watch.py), shown beside a spinner


def _say(text=""):
    with _line:
        if LIVE:
            OUT.write("\r\033[K")
        OUT.write(text + "\n")
        OUT.flush()


# ---------------------------------------------------------------- the banner
# "podbox liner notes" beside a boxed note, drawn in pixels two to a character
# (▀ ▄ █). Each glyph is nine rows: ascenders 0-1, x-height 2-6, descenders 7-8.
MARK = ["##########", "#........#", "#....##..#", "#....#.#.#", "#....#...#",
        "#....#...#", "#..###...#", "#.####...#", "#..##....#", "##########"]
GLYPHS = {
    "o": ["....", "....", ".##.", "#..#", "#..#", "#..#", ".##.", "....", "...."],
    "p": ["....", "....", "###.", "#..#", "#..#", "#..#", "###.", "#...", "#..."],
    "d": ["...#", "...#", ".###", "#..#", "#..#", "#..#", ".###", "....", "...."],
    "b": ["#...", "#...", "###.", "#..#", "#..#", "#..#", "###.", "....", "...."],
    "x": ["....", "....", "#..#", "#..#", ".##.", "#..#", "#..#", "....", "...."],
    "l": ["#", "#", "#", "#", "#", "#", "#", ".", "."],
    "i": ["#", ".", "#", "#", "#", "#", "#", ".", "."],
    "n": ["....", "....", "###.", "#..#", "#..#", "#..#", "#..#", "....", "...."],
    "e": ["....", "....", ".##.", "#..#", "####", "#...", ".###", "....", "...."],
    "r": ["...", "...", "###", "#..", "#..", "#..", "#..", "...", "..."],
    "t": ["...", ".#.", "###", ".#.", ".#.", ".#.", "..#", "...", "..."],
    "s": ["....", "....", ".###", "#...", ".##.", "...#", "###.", "....", "...."],
    " ": ["..", "..", "..", "..", "..", "..", "..", "..", ".."],
}
TITLE = "podbox liner notes"
SUNSET = ((255, 200, 60), (255, 160, 40), (255, 110, 30), (240, 70, 70), (200, 50, 120))


def _pixels(text, mark=True):
    rows = [MARK[r] + "..." if mark else "" for r in range(10)]
    for i, ch in enumerate(text):
        glyph = GLYPHS[ch] + ["." * len(GLYPHS[ch][0])]
        for r in range(10):
            rows[r] += glyph[r] + ("." if i < len(text) - 1 else "")
    return rows


def banner_lines(mark=True):
    rows, out = _pixels(TITLE, mark), []
    for r in range(0, 10, 2):
        out.append("".join("\u2588" if a == b == "#" else "\u2580" if a == "#" else "\u2584" if b == "#" else " "
                           for a, b in zip(rows[r], rows[r + 1])).rstrip())
    return out


def rgb(t, colour, *more):
    return paint(t, "38;2;%d;%d;%d" % colour, *more)


def banner(subtitle):
    """The title, as wide as the window allows, then the subtitle."""
    lines = []
    if FANCY:
        for mark in (True, False):
            if width() > max(map(len, banner_lines(mark))):
                lines = banner_lines(mark)
                break
    print()
    if lines:
        for n, line in enumerate(lines):
            print(rgb(line, SUNSET[n], 1))
    else:
        print(rgb(TITLE.upper(), SUNSET[1], 1))
    print(grey(subtitle))


# ---------------------------------------------------------------- stages
class Stage:
    """A heading now, and its time when it's done."""
    def __init__(self, title):
        self.title, self.start = title, time.time()
        stage_start[0] = self.start
        _say()
        _say(bold(accent(f"{ARROW} {title}")))

    def done(self, summary=""):
        took = grey(f"({clock(time.time() - self.start)})")
        _say(f"  {green(TICK)} {summary or 'done'} {took}")


def info(text):
    _say(f"  {grey(DOT)} {text}")


def good(text):
    _say(f"  {green(TICK)} {text}")


def warn(text):
    _say(f"  {yellow('!')} {yellow(text)}")


def error(text):
    _say(f"  {red(CROSS)} {red(text)}")


# ---------------------------------------------------------------- progress
class Bar:
    """done/total with a bar and the time left, on one line kept up to date;
    a single line at the end when the output isn't a terminal."""
    def __init__(self, label, total):
        self.label, self.total, self.n = label, max(total, 0), 0
        self.start, self.last, self.note = time.time(), 0.0, ""
        self._draw(force=True)

    def update(self, step=1, note=""):
        self.n += step
        if note:
            self.note = note
        self._draw()

    def _draw(self, force=False):
        if not LIVE or not self.total:
            return
        now = time.time()
        if not force and now - self.last < 0.1 and self.n < self.total:
            return
        self.last = drawn[0] = now
        size = max(10, min(30, width() - len(self.label) - 40))
        filled = int(size * self.n / self.total)
        bar = accent(FULL * filled) + grey(EMPTY * (size - filled))
        spent = now - self.start
        left = clock(spent / self.n * (self.total - self.n)) + " left" if self.n else ""
        note = grey(self.note[: max(0, width() - size - len(self.label) - 36)])
        with _line:
            OUT.write(f"\r\033[K  {self.label} {bar} {self.n}/{self.total}  {grey(left)}  {note}")
            OUT.flush()

    def close(self, summary=""):
        took = grey(f"({clock(time.time() - self.start)})")
        _say(f"  {green(TICK)} {self.label}: {summary or f'{self.n} of {self.total}'} {took}")


class Spinner:
    """A turning mark and the time spent, while waiting on something that has
    no count. Used as `with show.Spinner("Asking Wikidata"):`."""
    def __init__(self, label, note=None):
        self.label, self.note = label, note

    def __enter__(self):
        self.start, self.stop = time.time(), threading.Event()
        active[0] += 1
        if LIVE:
            self.thread = threading.Thread(target=self._turn, daemon=True)
            self.thread.start()
        return self

    def _turn(self):
        n = 0
        while not self.stop.wait(0.1):
            extra = " · ".join(x for x in ((self.note or (lambda: ""))(), waiting()) if x)
            extra = (" " + extra)[: max(0, width() - len(self.label) - 14)]
            with _line:
                OUT.write(f"\r\033[K  {accent(SPIN[n % len(SPIN)])} {self.label} "
                          f"{grey(clock(time.time() - self.start) + extra)}")
                OUT.flush()
            n += 1

    def __exit__(self, *exc):
        self.stop.set()
        active[0] = max(0, active[0] - 1)
        if LIVE:
            self.thread.join()
            with _line:
                OUT.write("\r\033[K")
                OUT.flush()
        return False
