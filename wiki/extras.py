"""Two lines from MusicBrainz that the saved releases don't carry (Joe, 30 Nov):

  recorded()   "Recorded at Electric Lady Studios, New York, 1970" for the
               Credits page, from the release's and its recordings' place
               and area relationships: one request per release, saved
  original()   'A cover of Bob Dylan's "Maggie's Farm" (1965).' for a track
               the saved release marks as a cover, from its song's other
               recordings: one request per song, saved

Both are settings, off by default since they ask MusicBrainz more
(RECORDED_AT, ORIGINALS). With "recorded at" on, every album looked up from
then on asks for its places in the same request as the rest of it, at no
extra time, and fetch() asks separately only for albums saved before. With
"cover originals" off, a cover's line names the song's writers, from what's
saved. fetch() asks for what isn't saved yet, a bar each, and stops asking
after lookups.BUSY_MAX failures in a row; the page code only reads what's
saved, whatever the settings.
"""
import re
from collections import Counter, defaultdict

from . import ab, md, show          # noqa: F401  (ab sets up liner/ first)
import credits as cr
import ids

RECORDED_AT = "recorded at"
ORIGINALS = "cover originals"
PLACE_INC = "recordings+place-rels+area-rels+recording-level-rels"
WORK_INC = "recording-rels+artist-credits"
RECORDED = {"recorded at", "recorded in"}


def saved(kind, key):
    return ids.saved_release(kind, key, max_days=None) if key else None


# ---------------------------------------------------------------- recorded at
def _where(rel):
    """("Electric Lady Studios, New York", "1970", "1970") from a relation."""
    if rel.get("target-type") == "place":
        place = rel.get("place") or {}
        name = place.get("name") or ""
        area = (place.get("area") or {}).get("name") or ""
        name = f"{name}, {area}" if area and area.lower() not in name.lower() else name
    elif rel.get("target-type") == "area":
        name = (rel.get("area") or {}).get("name") or ""
    else:
        return None
    if not name or rel.get("type") not in RECORDED:
        return None
    return name, (rel.get("begin") or "")[:4], (rel.get("end") or rel.get("begin") or "")[:4]


def recorded(album, rec):
    """The Credits page's line, or "": the places the tracks were recorded at,
    most tracks first, with track numbers when they differ, and the years."""
    rid = ((rec or {}).get("mb") or {}).get("id")
    data = saved("mbplace", rid)
    if not data:
        return ""
    on = (rec.get("mb") or {}).get("tracks") or {}
    mine = {t.get("recording"): int(i) for i, t in on.items() if t.get("recording")}
    whole = set(range(len(album["tracks"])))
    places, years = defaultdict(set), set()
    for r in data.get("relations") or []:
        w = _where(r)
        if w:
            places[w[0]] |= whole
            years.update(y for y in w[1:] if y)
    for m in data.get("media") or []:
        for t in m.get("tracks") or []:
            rcd = t.get("recording") or {}
            i = mine.get(rcd.get("id"))
            for r in rcd.get("relations") or []:
                w = _where(r)
                if w and i is not None:
                    places[w[0]].add(i)
                    years.update(y for y in w[1:] if y)
    if not places:
        return ""
    # a place named at studio level and an area (London) both: the studio says more
    named = {p for p in places if "," in p}
    for p in list(places):
        if p not in named and any(p.lower() in n.lower() for n in named):
            del places[p]
    order = sorted(places, key=lambda p: (-len(places[p]), p))[:3]
    label = cr.track_label(album)
    parts = []
    for p in order:
        tracks = places[p] & whole
        span = "" if len(order) == 1 or tracks >= whole else f" ({cr.track_ranges(tracks, label)})"
        parts.append(p + span)
    more = len(places) - len(order)
    ys = sorted(years)
    when = "" if not ys else ys[0] if ys[0] == ys[-1] else f"{ys[0]}–{ys[-1][-2:]}" \
        if ys[0][:2] == ys[-1][:2] else f"{ys[0]}–{ys[-1]}"
    head = "Recorded at " if any(re.search(r"\b(studio|hall|church|house|room|records)", p, re.I)
                                 or "," in p for p in order) else "Recorded in "
    text = head + "; ".join(parts) + (f" and {more} more" if more else "") + (f", {when}" if when else "")
    return text


def _places_only(data):
    """A release cut down to its place and area relationships, its own and its
    recordings', as fetch() would have saved them."""
    def keep(rels):
        return [r for r in rels or [] if r.get("target-type") in ("place", "area")]
    return {"relations": keep(data.get("relations")),
            "media": [{"tracks": [{"recording": {"id": (t.get("recording") or {}).get("id"),
                                                 "relations": keep((t.get("recording") or {}).get("relations"))}}
                                  for t in m.get("tracks") or []]} for m in data.get("media") or []]}


def ask_with_albums():
    """Places asked for in each album's own request from now on: the saved
    release keeps them, and a copy of just them is saved as fetch()'s would be."""
    if "place-rels" in ids.LOOKUP_INC:
        return
    ids.LOOKUP_INC += "+place-rels+area-rels"
    save = ids.save_release

    def wrapped(kind, rid, data):
        save(kind, rid, data)
        if kind == "mbrel" and data and rid:
            save("mbplace", rid, _places_only(data))
    ids.save_release = wrapped


# ---------------------------------------------------------------- covers
def covers(rel):
    """{recording id: work} for the release's tracks that MusicBrainz marks as a
    cover of a song (a work performance with the cover attribute)."""
    out = {}
    for m in (rel or {}).get("media") or []:
        for t in m.get("tracks") or []:
            rcd = t.get("recording") or {}
            for r in rcd.get("relations") or []:
                if r.get("target-type") == "work" and "cover" in (r.get("attributes") or []) \
                        and (r.get("work") or {}).get("id"):
                    out[rcd.get("id")] = r["work"]
    return out


def _credit(rcd):
    return "".join(a.get("name", "") + a.get("joinphrase", "") for a in rcd.get("artist-credit") or []).strip()


def original(work, own_artist=""):
    """The line for a cover, or "". The original is the song's earliest
    recording that isn't itself a cover, by someone other than the album's
    artist; without its saved recordings, the song's writers."""
    title = work.get("title") or ""
    data = saved("mbwork", work.get("id"))
    best = None
    for r in (data or {}).get("relations") or []:
        if r.get("target-type") != "recording" or r.get("type") != "performance":
            continue
        rcd = r.get("recording") or {}
        who, date = _credit(rcd), rcd.get("first-release-date") or ""
        if not who or who.startswith("[") or not date or "cover" in (r.get("attributes") or []) \
                or cr.fold(who) == cr.fold(own_artist):
            continue
        if best is None or date < best[1]:
            best = (who, date)
    if best:
        return f"A cover of {best[0]}’s “{title}” ({best[1][:4]})."
    writers = [x["artist"]["name"] for x in (work.get("relations") or [])
               if x.get("target-type") == "artist" and x.get("type") in ("writer", "composer", "lyricist")
               and (x.get("artist") or {}).get("name")]
    writers = list(dict.fromkeys(writers))
    if any(w.lower() == "[traditional]" for w in writers):
        return f"A traditional song, \u201c{title}\u201d."
    writers = [w for w in writers if not w.startswith("[")][:3]     # [unknown] and the like
    if writers:
        return f"A cover of “{title}”, written by {_join(writers)}."
    return ""


def _join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def cover_lines(album, rec, rel):
    """{track place: line} for an album's covers."""
    on = ((rec or {}).get("mb") or {}).get("tracks") or {}
    mine = {t.get("recording"): int(i) for i, t in on.items() if t.get("recording")}
    out = {}
    for rid, work in covers(rel).items():
        if rid in mine:
            line = original(work, album.get("artist", ""))
            if line:
                out[mine[rid]] = line
    return out


# ---------------------------------------------------------------- asking
TIMEOUT = 15        # these are extras: a slow MusicBrainz isn't waited for long


def fetch(lib, records, mbrel, session, busy_max, places=True, originals=True):
    """Asks MusicBrainz for what isn't saved: the places of releases saved
    before "recorded at" was on, then the songs they mark as covers. Each
    request is tried once (lookups.mb_once), so a MusicBrainz that isn't
    answering costs under a minute: after busy_max failures in a row the
    rest wait for the next run. Nothing is asked twice."""
    from . import lookups
    want = sorted({((records.get(k) or {}).get("mb") or {}).get("id") for k in lib} - {None}) if places else []
    want = [r for r in want if not saved("mbplace", r)]
    works = sorted({w["id"] for k, rel in mbrel.items() for w in covers(rel).values()}) if originals else []
    works = [w for w in works if not saved("mbwork", w)]
    busy = 0
    for label, kind, todo, url, inc in (
            ("Where albums were recorded", "mbplace", want, "release", PLACE_INC),
            ("Songs covered, their originals", "mbwork", works, "work", WORK_INC)):
        if not todo:
            continue
        bar, got = show.Bar(label, len(todo)), 0
        for key in todo:
            bar.update()
            if busy >= busy_max:
                continue
            data = lookups.mb_once(session, f"{ids.MB}{url}/{key}", {"inc": inc, "fmt": "json"}, TIMEOUT)
            if data is None:
                busy += 1
                continue
            busy = 0
            ids.save_release(kind, key, data)
            got += 1
        bar.close(f"{got} of {len(todo)}")
    if busy >= busy_max:
        show.warn("MusicBrainz isn't answering: the rest are asked for next run")


def counts(lib, records, mbrel):
    """How many albums have a Recorded line and tracks a cover line, from
    what's saved."""
    rec_n = sum(1 for k in lib if recorded(lib[k], records.get(k)))
    cov = Counter()
    for k in lib:
        for line in cover_lines(lib[k], records.get(k), mbrel.get(k)).values():
            cov["original" if "’s “" in line else "writers"] += 1
    return rec_n, cov
