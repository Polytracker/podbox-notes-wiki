"""What the run is waiting on.

Every request the run makes, the copied scripts' included, goes through
requests' Session. Watching it gives one line, rewritten in place, while a
request takes a while ("Identifying Points · waiting on MusicBrainz 0:42"),
and a warning when a source is slow or busy, at most once a minute for each
source. A quick busy reply that clears at once shows nothing.

Track notes runs as a process of its own with its output in a log: its
watcher writes what it's waiting on to a status file, and the main window's
spinner shows that and the log's latest count.
"""
import atexit
import json
import os
import re
import threading
import time
from collections import Counter

import requests

from . import show

SOURCES = (("musicbrainz.org", "MusicBrainz"), ("discogs.com", "Discogs"), ("wikidata.org", "Wikidata"),
           ("wikipedia.org", "Wikipedia"), ("wikimedia.org", "Wikimedia Commons"),
           ("audioscrobbler.com", "Last.fm"), ("last.fm", "Last.fm"), ("deepl.com", "DeepL"),
           ("theaudiodb.com", "TheAudioDB"), ("deezer.com", "Deezer"), ("fanart.tv", "fanart.tv"),
           ("coverartarchive.org", "Cover Art Archive"), ("apple.com", "Apple"))
SLOW = 4            # seconds before a request shows on the status line
QUIET = 60          # the same warning about one source at most once a minute
STATUS = "NOTES_WIKI_STATUS"    # the status file's path, for track notes

_lock = threading.Lock()
_open = {}          # request -> (source, start)
_busy = {}          # source -> busy replies in a row
_said = {}          # (source, kind) -> when
_last = [""]        # the latest warning, for the status file
doing = [""]        # what's being looked up, when a stage says ("Identifying Points")
asked = Counter()   # requests this run, by source, for the line at the end


def source(url):
    host = (re.match(r"\w+://([^/:]+)", url or "") or [None, url or ""])[1].lower()
    return next((name for end, name in SOURCES if host == end or host.endswith("." + end)), host)


def _warn(src, kind, text):
    now = time.time()
    with _lock:
        if now - _said.get((src, kind), 0) < QUIET:
            return
        _said[(src, kind)] = now
        _last[0] = text
    show.warn(text)


def waiting():
    """The status text: what's being looked up and the slowest request open
    for SLOW seconds or more, else ""."""
    now = time.time()
    with _lock:
        slow = [(start, src) for src, start in _open.values() if now - start >= SLOW]
    if not slow:
        return ""
    start, src = min(slow)
    what = f"{doing[0]} · " if doing[0] else ""
    return f"{what}waiting on {src} {show.clock(now - start)}"


def _wrap(request):
    def wrapped(self, method, url, *args, **kw):
        src, key = source(url), object()
        with _lock:
            _open[key] = (src, time.time())
            asked[src] += 1
        try:
            r = request(self, method, url, *args, **kw)
        except requests.Timeout:
            _warn(src, "slow", f"{src} is slow: no answer after {kw.get('timeout') or '?'} s")
            raise
        except requests.ConnectionError:
            _warn(src, "down", f"Can't reach {src} at the moment")
            raise
        finally:
            with _lock:
                _open.pop(key, None)
        if r.status_code in (429, 500, 502, 503, 504):
            with _lock:
                _busy[src] = n = _busy.get(src, 0) + 1
            if n >= 2:
                wait = r.headers.get("Retry-After")
                _warn(src, "busy", f"{src} is busy ({r.status_code}): waiting for it"
                      + (f", {wait} s at a time" if wait and wait.isdigit() and int(wait) > 1 else ""))
        else:
            with _lock:
                _busy[src] = 0
        return r
    wrapped.__wrapped__ = request
    return wrapped


def _tick():
    """The status line in a window; the status file in track notes' process."""
    path, drawn, n = os.environ.get(STATUS), False, 0
    while True:
        time.sleep(0.25)
        text = waiting()
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text or (_last[0] if time.time() - max(_said.values(), default=0) < 30 else ""))
            except OSError:
                pass
        elif show.LIVE and not show.active[0] and time.time() - show.drawn[0] > 2:
            with show._line:
                if text:
                    show.OUT.write(f"\r\033[K  {show.cyan(show.SPIN[n % len(show.SPIN)])} {show.grey(text)}")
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


def guard(fn, name):
    """A lookup in one of ids.py's two threads: an error is reported and the
    album counted as not found, so the other thread never waits for it."""
    def wrapped(self, album, *args, **kw):
        doing[0] = f"Identifying {album.get('album') or album.get('key')}"
        try:
            return fn(self, album, *args, **kw)
        except Exception as e:                      # noqa: BLE001
            show.warn(f"{name} lookup failed for {album.get('key')}: {e}")
            return None, [{"rung": "error", "title": album.get("album"), "why": str(e)}]
        finally:
            doing[0] = ""
    wrapped.__wrapped__ = fn
    return wrapped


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


_started = []


def start():
    if _started:
        return
    _started.append(True)
    requests.Session.request = _wrap(requests.Session.request)
    import ids
    ids.MusicBrainz.identify = guard(ids.MusicBrainz.identify, "MusicBrainz")
    ids.Discogs.identify = guard(ids.Discogs.identify, "Discogs")
    threading.Thread(target=_tick, daemon=True).start()
    atexit.register(_save_counts)
