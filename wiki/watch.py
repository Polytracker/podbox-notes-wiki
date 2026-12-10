"""What the run is waiting on, and for how long.

At every moment the person running it should be able to tell what's
happening, why it's waiting, for how long, what happens next, and that it
isn't stuck (Joe, 26 and 30 Nov). In a window that is one line, rewritten
four times a second:

  waiting on a slow request   Points (2 of 3) · waiting on MusicBrainz 0:12 · try 3 of 6
  between tries               Points (2 of 3) · MusicBrainz is busy (503) · try 3 of 6 in 7 s

and a printed line, which stays, when a source gives up on an item or
comes back:

  ! MusicBrainz didn't answer for Points after 6 tries (30 s): carrying on with the other sources; MusicBrainz is asked again next run
  ✓ MusicBrainz answering again

How, without changing the copied scripts (liner/): every request goes
through requests' Session, which is watched; their `time` is swapped for
one whose sleep is a countdown when it follows a failed reply (a wait
under PAUSED seconds, their pacing between requests, is never shown);
their retrying functions (RETRIES) are wrapped so a try has its "of N" and
the last failed try its line. What is being looked up comes from ids.py's
two lookup threads, and from the copied stages' own progress lines
(" 12/160 Toro Y Moi").

Track notes runs as a process of its own with its output in a log: its
watcher writes the same line to a status file, and the main window's
spinner shows that and the log's latest count. Written to a file (no
window), each problem is a warning line instead, at most once a minute for
each source.
"""
import atexit
import json
import os
import re
import sys
import threading
import time
from collections import Counter

import requests

from . import show

try:
    import run_log                              # the full log of the run, when there is one
except ImportError:                             # noqa: E722
    run_log = None


def _log(text):
    if run_log:
        run_log.event(text)

SOURCES = (("musicbrainz.org", "MusicBrainz"), ("discogs.com", "Discogs"), ("wikidata.org", "Wikidata"),
           ("wikipedia.org", "Wikipedia"), ("wikimedia.org", "Wikimedia Commons"),
           ("audioscrobbler.com", "Last.fm"), ("last.fm", "Last.fm"), ("deepl.com", "DeepL"),
           ("theaudiodb.com", "TheAudioDB"), ("deezer.com", "Deezer"), ("fanart.tv", "fanart.tv"),
           ("coverartarchive.org", "Cover Art Archive"), ("apple.com", "Apple"))
SLOW = 4            # seconds before an open request shows
PAUSED = 1          # a sleep this long after a failed reply is its retry; shorter is pacing
LONG = 10           # a sleep this long with no failed reply before it (a source's own limit) shows too
RECENT = 5          # a failed reply this recent explains a sleep
QUIET = 60          # the same warning about one source at most once a minute (to a file)
STATUS = "NOTES_WIKI_STATUS"    # the status file's path, for track notes
def _site_tries(site, url, *args, **kw):
    """ids.Site.get's tries: MusicBrainz's own count, 6 for other sites."""
    ab = sys.modules.get("artist_bios")
    mb = getattr(sys.modules.get("ids"), "MB", "https://musicbrainz.org/")
    return ab.MB_TRIES if ab is not None and str(url).startswith(mb) else 6


def _mb_tries(*args, **kw):
    ab = sys.modules.get("artist_bios")
    return ab.MB_TRIES if ab is not None else 6


# (script, function, tries): the copied scripts' retrying requests, and the wiki's
# own; tries is a number, or a function of the call's arguments
RETRIES = (("ids", "Site.get", _site_tries), ("artist_bios", "mb_get", _mb_tries),
           ("artist_bios", "wiki_get", 4), ("wiki.lookups", "sparql", 4))
CLOCKED = ("ids", "artist_bios", "liner_notes", "track_notes", "credits", "translate", "art_fetch",
           "wiki.lookups")
ITEM = re.compile(r"^\s*(\d+)/(\d+)\s+(.+?)\s*$")

_lock = threading.Lock()
_open = {}          # request -> (source, start, thread, ask)
_tries = {}         # (thread, ask) -> (failed tries so far, first failure's time)
_fail = {}          # thread -> (source, why, when, ask): its last failed reply
_retried = {}       # thread -> the failed reply its retry wait was shown for
_limit = {}         # thread -> tries its retrying function makes
_pauses = {}        # thread -> (text before the count, until)
_doing = {}         # thread -> what it's looking up
_item = ["", 0.0]   # the copied stages' latest progress line's item, and when
_busy = {}          # source -> busy replies in a row
_said = {}          # (source, kind) -> when
_down = set()       # sources that gave up on something and haven't answered since
_last = [""]        # the latest problem, for the status file
doing = [""]        # what's being looked up, when a stage says
asked = Counter()   # requests this run, by source, for the line at the end
skipped = []        # (source, item) given up on this run, for the end


def source(url):
    host = (re.match(r"\w+://([^/:]+)", url or "") or [None, url or ""])[1].lower()
    return next((name for end, name in SOURCES if host == end or host.endswith("." + end)), host)


def _warn(src, kind, text):
    """A source's problem: in a window the status line says it as it
    happens, so only a file gets the line."""
    now = time.time()
    with _lock:
        _last[0] = text
        if show.LIVE or now - _said.get((src, kind), 0) < QUIET:
            return
        _said[(src, kind)] = now
    show.warn(text)


def _what(thread=None):
    """What a thread is looking up: ids.py's album, else the copied stage's
    latest progress line (from this stage, in the last two minutes), else a
    stage's own word."""
    th = thread or threading.get_ident()
    if _doing.get(th):
        return _doing[th]
    if _item[0] and time.time() - _item[1] < 120 and _item[1] >= show.stage_start[0]:
        return _item[0]
    return doing[0]


def _try_text(th, ask, ahead=1):
    n = _tries.get((th, ask), (0, 0))[0]
    if not n:
        return ""
    limit = _limit.get(th)
    return f" · try {n + ahead}" + (f" of {limit}" if limit else "")


def waiting():
    """The status text: a pause counting down, else the slowest request open
    SLOW seconds or more, each with what it's for; else ""."""
    now = time.time()
    with _lock:
        pauses = sorted(_pauses.values(), key=lambda p: p[1])
        slow = sorted((start, src, th, ask) for src, start, th, ask in _open.values() if now - start >= SLOW)
    if pauses:
        head, until = pauses[0]
        return f"{head}{max(1, int(until - now + 0.999))} s"
    if not slow:
        return ""
    start, src, th, ask = slow[0]
    what = _what(th)
    return (f"{what} · " if what else "") + f"waiting on {src} {show.clock(now - start)}" + _try_text(th, ask)


def _failed(src, why, ask):
    th, now = threading.get_ident(), time.time()
    with _lock:
        n, first = _tries.get((th, ask), (0, now))
        _tries[(th, ask)] = (n + 1, first)
        _fail[th] = (src, why, now, ask)


def _answered(src, ask):
    th = threading.get_ident()
    with _lock:
        _tries.pop((th, ask), None)
        _fail.pop(th, None)
        back = src in _down
        _down.discard(src)
    if back:
        show.good(f"{src} answering again")


def pause(secs, sleep=time.sleep):
    """A copied script's sleep. After a failed reply it's a retry: counted
    down with why and which try comes next. A long wait asked for without one
    (a source's own limit) is counted down too; a short one is pacing, not
    shown."""
    th, now = threading.get_ident(), time.time()
    fail = _fail.get(th)
    what = _what(th)
    lead = f"{what} · " if what else ""
    if fail and now - fail[2] < RECENT and secs >= PAUSED and _retried.get(th) is not fail:
        _retried[th] = fail                     # one retry wait per failed reply; any more is pacing
        src, why, _, ask = fail
        n, limit = _tries.get((th, ask), (0, 0))[0], _limit.get(th)
        if limit and n >= limit:
            return                              # after the last try a copied script still waits: no point
        else:
            head = f"{lead}{src} {why}{_try_text(th, ask)} in "
    elif secs >= LONG:
        head = f"{lead}a pause the source asks for, "
    else:
        return sleep(secs)
    _log(f"{head}{secs:.0f} s")
    with _lock:
        _pauses[th] = (head, now + secs)
    try:
        end = now + secs
        while True:
            left = end - time.time()
            if left <= 0:
                break
            sleep(min(0.25, left))
    finally:
        with _lock:
            _pauses.pop(th, None)


class _Clock:
    """A copied script's `time`, its sleep going through pause()."""
    def __init__(self, real):
        self._real = real

    def __getattr__(self, name):
        return getattr(self._real, name)

    def sleep(self, secs):
        pause(secs, self._real.sleep)


def _name(what):
    """"Identifying Points (2 of 3)" -> "Points"."""
    what = re.sub(r"\s*\(\d+ of \d+\)$", "", what or "")
    return re.sub(r"^Identifying ", "", what)


def retried(fn, limit):
    """A copied script's retrying request: its tries numbered "of limit",
    and one line, kept for the end of the run, when the last one fails."""
    def wrapped(*args, **kw):
        th = threading.get_ident()
        outer = _limit.get(th)
        tries = limit(*args, **kw) if callable(limit) else limit
        _limit[th] = tries
        try:
            return fn(*args, **kw)
        finally:
            if outer:
                _limit[th] = outer
            else:
                _limit.pop(th, None)
            fail = _fail.get(th)
            got = _tries.get((th, fail[3])) if fail else None
            # given up: all its tries failed, or MusicBrainz was switched off part-way
            sw = getattr(sys.modules.get("artist_bios"), "MB_SWITCH", None)
            off = bool(fail) and fail[0] == "MusicBrainz" and sw is not None and sw.off()
            if got and (got[0] >= tries or off):
                src, item = fail[0], _name(_what(th))
                took = time.time() - got[1]
                about = f"about {max(1, round(took / 60))} min" if took >= 60 else f"{round(took)} s"
                text = (f"{src} didn't answer " + (f"for {item} " if item else "")
                        + f"after {got[0]} {'try' if got[0] == 1 else 'tries'} ({about}): "
                        + (f"carrying on with the other sources; {src} is asked again next run"
                           if item else "carrying on without it"))
                with _lock:
                    _tries.pop((th, fail[3]), None)
                    _fail.pop(th, None)
                    _down.add(src)
                    _last[0] = text
                    if item:
                        skipped.append((src, item))
                show.warn(text)
    wrapped.__wrapped__ = fn
    return wrapped


def _switch_said(text):
    """The MusicBrainz switch's lines, each on a line of its own: show's
    output first clears the status line a plain print would run into."""
    t = text.strip()
    if t.startswith("!"):
        show.warn(t[1:].strip())
    elif t.startswith("✓"):
        show.good(t[1:].strip())
    else:
        show.info(t)


def skipped_line():
    """The end of the run's word on what a source didn't answer, or ""."""
    names = list(dict.fromkeys(f"{item} ({src})" for src, item in skipped))
    if not names:
        return ""
    shown = ", ".join(names[:8]) + (f" and {len(names) - 8} more" if len(names) > 8 else "")
    return f"Done from the other sources this run, asked again next run: {shown}"


class _Lines:
    """stdout, noting the copied stages' progress lines (" 12/160 Toro Y Moi")
    so the status line can say what a wait is for."""
    def __init__(self, out):
        self._out, self._part = out, ""

    def __getattr__(self, name):
        return getattr(self._out, name)

    def write(self, text):
        parts = re.split(r"[\r\n]", self._part + text)
        for line in parts[:-1][-3:]:
            m = ITEM.match(line)
            if m and not m.group(3).endswith(("done", "albums")):
                _item[0], _item[1] = f"{m.group(3)} ({m.group(1)} of {m.group(2)})", time.time()
        self._part = parts[-1][-400:]
        return self._out.write(text)


def _write_status(path, text):
    """Track notes' line for the main window: what it waits on, else its
    latest problem for half a minute."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text or (_last[0] if time.time() - max(_said.values(), default=0) < 30 else ""))
    except OSError:
        pass


def _tick():
    """The status line in a window; the status file in track notes' process."""
    path, drawn, n = os.environ.get(STATUS), False, 0
    while True:
        time.sleep(0.25)
        text = waiting()
        if path:
            _write_status(path, text)
        elif show.LIVE and not show.active[0] and time.time() - show.drawn[0] > 2:
            with show._line:
                if text:
                    show.OUT.write(f"\r\033[K  {show.accent(show.SPIN[n % len(show.SPIN)])} {show.grey(text)}")
                    drawn = True
                elif drawn:
                    show.OUT.write("\r\033[K")
                    drawn = False
                show.OUT.flush()
            n += 1


def status_file(path, log=None):
    """The note for the main window's spinner from track notes' status file,
    with the latest count in its log ("145/388 albums")."""
    def note():
        parts = []
        if log:
            try:
                with open(log, "rb") as f:
                    f.seek(max(0, os.path.getsize(log) - 200))
                    counts = re.findall(r"(\d+/\d+ \w+)", f.read().decode("utf-8", "replace"))
                if counts:
                    parts.append(counts[-1])
            except OSError:
                pass
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read().strip()
            if text:
                parts.append(text)
        except OSError:
            pass
        return " · ".join(parts)
    return note


_count = {"todo": 0, "n": {}}


def guard(fn, name):
    """A lookup in one of ids.py's two threads: named for the status line
    ("Identifying Points (2 of 3)"); an error is reported and the album
    counted as not found, so the other thread never waits for it."""
    def wrapped(self, album, *args, **kw):
        me = threading.get_ident()
        n = _count["n"][name] = _count["n"].get(name, 0) + 1
        total = _count["todo"]
        _doing[me] = f"Identifying {album.get('album') or album.get('key')}" + \
            (f" ({n} of {total})" if total >= n else "")
        try:
            return fn(self, album, *args, **kw)
        except Exception as e:                      # noqa: BLE001
            show.warn(f"{name} lookup failed for {album.get('key')}: {e}")
            return None, [{"rung": "error", "title": album.get("album"), "why": str(e)}]
        finally:
            _doing.pop(me, None)
    wrapped.__wrapped__ = fn
    return wrapped


def counted(identify_all, needs_lookup):
    """ids.identify_all, counting the albums it will look up, for "(2 of 3)"."""
    def wrapped(*args, **kw):
        _count["todo"], _count["n"] = 0, {}
        return identify_all(*args, **kw)

    def needs(*args, **kw):
        yes = needs_lookup(*args, **kw)
        if yes:
            _count["todo"] += 1
        return yes
    wrapped.__wrapped__, needs.__wrapped__ = identify_all, needs_lookup
    return wrapped, needs


def requests_line(*others):
    """"MusicBrainz 36 · Wikipedia 12 · ..." for this run, with the counts
    track notes left in its status file's companion, or "" for none."""
    total = Counter(asked)
    for path in others:
        try:
            with open(path, encoding="utf-8") as f:
                total.update(json.load(f))
        except (OSError, ValueError):
            pass
    return " · ".join(f"{name} {n:,}" for name, n in total.most_common())


def _save_counts():
    path = os.environ.get(STATUS)
    if path:
        try:
            with open(path + ".counts", "w", encoding="utf-8") as f:
                json.dump(dict(asked), f)
        except OSError:
            pass


# MusicBrainz says why it refused in X-RateLimit-Zone
MB_ZONES = {"global": "overloaded for everyone", "search": "its search overloaded",
            "per-ip": "too many requests from this connection"}


def _mb_why(r):
    """": overloaded for everyone" and the like, for a run log line."""
    zone = (r.headers.get("X-RateLimit-Zone") or "").strip()
    if not zone:
        return ": no reason given"
    return f": {MB_ZONES.get(zone, 'zone ' + zone)}"


def _address(url, params):
    """The whole address asked, its parameters included (MusicBrainz's carry no keys)."""
    try:
        return requests.Request("GET", url, params=params).prepare().url
    except Exception:                               # noqa: BLE001
        return url


def _wrap(request):
    def wrapped(self, method, url, *args, **kw):
        src, key = source(url), object()
        ask = (method, url, repr(kw.get("params")), repr(kw.get("data")))
        began = time.time()
        what = _what()
        lead = f"{what} · " if what else ""
        with _lock:
            _open[key] = (src, began, threading.get_ident(), ask)
            asked[src] += 1
        try:
            r = request(self, method, url, *args, **kw)
        except requests.Timeout:
            _log(f"{lead}{src} didn't answer in {kw.get('timeout') or '?'} s")
            _failed(src, f"didn't answer in {kw.get('timeout') or '?'} s", ask)
            _warn(src, "slow", f"{src} is slow: no answer after {kw.get('timeout') or '?'} s")
            raise
        except requests.ConnectionError:
            _log(f"{lead}{src} can't be reached")
            _failed(src, "can't be reached", ask)
            _warn(src, "down", f"Can't reach {src} at the moment")
            raise
        finally:
            with _lock:
                _open.pop(key, None)
        took = time.time() - began
        if took >= SLOW:
            _log(f"{lead}{src} took {took:.0f} s to answer ({r.status_code})")
        if r.status_code in (429, 500, 502, 503, 504):
            after = r.headers.get("Retry-After")
            why = f"{r.status_code}{_mb_why(r)}" if src == "MusicBrainz" else str(r.status_code)
            _log(f"{lead}{src} " + (f"is busy ({why})" if r.status_code != 429
                                    else f"asks for a pause ({why})")
                 + (f", Retry-After {after} s" if after else "")
                 + (f" · asked {_address(url, kw.get('params'))}" if src == "MusicBrainz" else ""))
            _failed(src, f"is busy ({r.status_code})" if r.status_code != 429
                    else "asks for a pause (429)", ask)
            with _lock:
                _busy[src] = n = _busy.get(src, 0) + 1
            if n >= 2:
                wait = r.headers.get("Retry-After")
                _warn(src, "busy", f"{src} is busy ({r.status_code}): waiting for it"
                      + (f", {wait} s at a time" if wait and wait.isdigit() and int(wait) > 1 else ""))
        else:
            _answered(src, ask)
            with _lock:
                _busy[src] = 0
        return r
    wrapped.__wrapped__ = request
    return wrapped


_started = []


def start():
    if _started:
        return
    _started.append(True)
    import importlib
    requests.Session.request = _wrap(requests.Session.request)
    import ids
    ids.MusicBrainz.identify = guard(ids.MusicBrainz.identify, "MusicBrainz")
    ids.Discogs.identify = guard(ids.Discogs.identify, "Discogs")
    ids.identify_all, ids.needs_lookup = counted(ids.identify_all, ids.needs_lookup)
    for name in CLOCKED:
        try:
            mod = importlib.import_module(name)
        except Exception:                           # noqa: BLE001 (a script this run doesn't use)
            continue
        if getattr(mod, "time", None) is time:
            mod.time = _Clock(time)
    for name, attr, limit in RETRIES:
        try:
            mod = importlib.import_module(name)
        except Exception:                           # noqa: BLE001
            continue
        owner, _, fn = attr.rpartition(".")
        holder = getattr(mod, owner) if owner else mod
        setattr(holder, fn, retried(getattr(holder, fn), limit))
    if not isinstance(sys.stdout, _Lines):
        sys.stdout = _Lines(sys.stdout)
    ab = sys.modules.get("artist_bios")
    if ab is not None:
        ab.MB_SWITCH.say = _switch_said
    threading.Thread(target=_tick, daemon=True).start()
    atexit.register(_save_counts)
