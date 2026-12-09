"""The lookups ipod-liner-notes doesn't do, saved beside its own caches in
%APPDATA%\\RockboxArtistArt\\notes wiki\\.

- discographies(): each artist's studio albums, for the Bio page's Studio
  Albums (all of them, not just the library's). Wikidata first, for every
  artist in one query; MusicBrainz for those Wikidata has none for (it marks
  studio albums best, but answers one request a second, and less when busy,
  so it's left for the run after BUSY_MAX failures in a row); Discogs last,
  which doesn't mark studio albums, so its list is filtered by format and
  title (FROM_DISCOGS_NOT).
- people(): key people's bios, many at a time. Wikidata gives each
  MusicBrainz ID's item, English Wikipedia article, dates and picture in one
  query for hundreds of people; Wikipedia gives article openings 20 at a
  time; Last.fm (by MusicBrainz ID) and Discogs (by Discogs ID) only for
  those Wikipedia has nothing on. A person is only ever found by an ID, never
  by name, so no one of the same name can slip in.
- photo(): a key person's picture from Wikimedia Commons, for those who get
  a page.

Each is looked up once and kept; one found nothing is looked for again
after `retry_days`, and a found one after `refresh_days`.
"""
import re
import time

from . import ab
from . import show
import credits as cr
import ids
import liner_notes as ln

SPARQL = "https://query.wikidata.org/sparql"
SPARQL_BATCH = 200

CACHE = ab.CACHE.parent / "notes wiki"
DISCS = CACHE / "discographies"
PEOPLE = CACHE / "people"


def _age_days(meta):
    try:
        return (time.time() - time.mktime(time.strptime(meta.get("fetched") or "", "%Y-%m-%d"))) / 86400
    except (ValueError, OverflowError):
        return float("inf")


def studio_albums(groups):
    """MusicBrainz release groups -> the studio albums, oldest first."""
    out = []
    for rg in groups:
        if rg.get("primary-type") != "Album" or rg.get("secondary-types"):
            continue
        out.append({"id": rg["id"], "title": rg.get("title") or "",
                    "year": ab.year((rg.get("first-release-date") or "")[:4])})
    out.sort(key=lambda r: (r["year"] or "9999", r["title"].casefold()))
    return out


REISSUE = re.compile(r"\b(deluxe|anniversary|expanded|remaster(ed)?|edition|reissue|legacy)\b", re.I)


def _title_key(title):
    return cr.fold(title) or (title or "").casefold().strip()


def clean_albums(albums):
    """A studio-album list with each album once: a release ID or a title
    listed twice in one year keeps the first, and a reissue ("Goo Deluxe
    Edition", "Abbey Road: 50th Anniversary Edition") goes when its album is
    listed. Two albums of one name in different years both stay."""
    out, ids_, seen = [], set(), set()
    for r in sorted(albums or [], key=lambda r: (r.get("year") or "9999", (r.get("title") or "").casefold())):
        key = (_title_key(r.get("title")), r.get("year") or "")
        if (r.get("id") and r["id"] in ids_) or key in seen:
            continue
        ids_.add(r.get("id"))
        seen.add(key)
        out.append(r)
    bases = [(r.get("title") or "").casefold() for r in out if not REISSUE.search(r.get("title") or "")]

    def reissue(r):
        t = (r.get("title") or "").casefold()
        return bool(REISSUE.search(t)) and any(b and t != b and t.startswith(b)
                                               and REISSUE.search(t[len(b):]) for b in bases)
    return [r for r in out if not reissue(r)]


# A Wikidata list of an artist's albums in one country ("The Beatles US albums
# discography"), and the words such a list uses for each country
COUNTRY_LIST = re.compile(r"\b(UK|US|British|American|Canadian|Australian|Japanese|German|French)\b.*\balbums discography\b")
COUNTRY_WORDS = {"United Kingdom": {"UK", "British"}, "United States": {"US", "American"},
                 "United States of America": {"US", "American"}, "Canada": {"Canadian"},
                 "Australia": {"Australian"}, "Japan": {"Japanese"}, "Germany": {"German"}, "France": {"French"}}


def home_albums(albums, home):
    """Less the albums that are only in another country's list of the
    artist's albums (Capitol's American and Canadian Beatles LPs), when
    Wikidata splits them by country and the artist's own country is known.
    An album also in another kind of list (Magical Mystery Tour, among the
    soundtrack albums) stays."""
    words = set()
    for h in home:
        words |= COUNTRY_WORDS.get(h, set())
    if not words:
        return albums

    def elsewhere(r):
        lists = r.get("lists") or ()
        lands = {m.group(1) for m in (COUNTRY_LIST.search(x) for x in lists) if m}
        other = any("discography" in x and not COUNTRY_LIST.search(x) for x in lists)   # e.g. soundtrack albums
        return bool(lands) and not lands & words and not other
    return [r for r in albums if not elsewhere(r)]


DISC_VERSION = 2            # lists saved by Wikidata before country lists and editions were left out are asked again
BUSY_MAX = 3
WD_ALBUMS_BATCH = 50
DC_PAGES_MAX = 2            # Discogs is trusted only for an artist this small: past it,
                            # its "main" entries are mostly singles it doesn't tell apart
MB_GAP = 1.1
STUDIO_ALBUM = "Q208569"
FROM_DISCOGS_NOT = re.compile(r"\b(live|greatest|best of|hits|collection|anthology|essential|remix(es)?|"
                              r"demos?|sessions|b-sides|rarities|singles|ep|soundtrack|tour)\b", re.I)


def _disc_path(key):
    return DISCS / f"{re.sub(r'[^A-Za-z0-9_-]', '', key)}.json"


def _disc_key(a):
    """Where an artist's list is kept: by MusicBrainz ID, else Wikidata, else
    Discogs (lists saved by MusicBrainz ID before keep being found)."""
    if a.get("mbid"):
        return a["mbid"]
    return f"wd_{a['qid']}" if a.get("qid") else (f"dc_{a['dcid']}" if a.get("dcid") else None)


def _save_disc(a, albums, source):
    DISCS.mkdir(parents=True, exist_ok=True)
    ab.save_json(_disc_path(_disc_key(a)), {**{k: v for k, v in a.items() if v}, "source": source, "v": DISC_VERSION,
                                             "fetched": time.strftime("%Y-%m-%d"), "albums": albums})
    return albums


def _checked(a, field):
    """Notes in an artist's saved list that a source was asked today and had
    nothing better, so a run doesn't ask it again for the same answer."""
    path = _disc_path(_disc_key(a))
    saved = ab.load_json(path)
    if saved:
        saved[field] = time.strftime("%Y-%m-%d")
        ab.save_json(path, saved)


_mb_last = [0.0]


def mb_once(session, url, params, timeout=30, missing=None):
    """One MusicBrainz request, a second apart, not retried: a busy answer is
    None at once, so a busy MusicBrainz costs seconds, not minutes. A 404
    (an ID MusicBrainz no longer has) is `missing`, so a caller can count it
    as an answer."""
    if not ab.MB_SWITCH.allowed():
        return None                         # switched off for now: no answer
    wait = _mb_last[0] + MB_GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    _mb_last[0] = time.time()
    try:
        r = session.get(url, params=params, headers={"User-Agent": ids.UA, "Accept": "application/json"},
                        timeout=timeout)
    except ab.NET_ERRORS:
        ab.MB_SWITCH.busy()
        return None
    if r.status_code in (429,) or r.status_code >= 500:
        ab.MB_SWITCH.busy()
    else:
        ab.MB_SWITCH.answered()
    if r.status_code == 404:
        return missing
    try:
        return r.json() if r.status_code == 200 else None
    except ValueError:
        return None


def mb_albums(mbid, site):
    """The studio albums MusicBrainz has for an artist, or None if it didn't
    answer; none for an artist it no longer has. `site` is a requests session
    (one try a request) or an ids.Site."""
    groups, offset = [], 0
    get = site.get if isinstance(site, ids.Site) else \
        (lambda url, params: mb_once(site, url, params, missing={}))
    while True:
        data = get(f"{ids.MB}release-group", {"artist": mbid, "type": "album", "limit": 100,
                                               "offset": offset, "fmt": "json"})
        if data is None:
            return None
        page = data.get("release-groups") or []
        groups += page
        offset += len(page)
        if not page or offset >= (data.get("release-group-count") or 0):
            return studio_albums(groups)


def wd_albums(qids, session):
    """{artist's Wikidata item: [studio albums]} for many artists, a query per
    WD_ALBUMS_BATCH; None for a batch Wikidata didn't answer."""
    out = {}
    for n in range(0, len(qids), WD_ALBUMS_BATCH):
        batch = [q for q in qids[n:n + WD_ALBUMS_BATCH] if re.fullmatch(r"Q\d+", q)]
        if not batch:
            continue
        query = ("SELECT ?artist ?album ?albumLabel ?date ?rg ?listLabel ?homeLabel WHERE { "
                 f"VALUES ?artist {{ {' '.join('wd:' + q for q in batch)} }} "
                 f"?album wdt:P175 ?artist . {{ ?album wdt:P31 wd:{STUDIO_ALBUM} }} "
                 f"UNION {{ ?album wdt:P7937 wd:{STUDIO_ALBUM} }} "
                 "FILTER NOT EXISTS { ?album wdt:P629 ?original } "          # one edition of another album
                 "OPTIONAL { ?album wdt:P577 ?date } OPTIONAL { ?album wdt:P436 ?rg } "
                 "OPTIONAL { ?album wdt:P361 ?list . ?list rdfs:label ?listLabel FILTER(lang(?listLabel) = 'en') } "
                 "OPTIONAL { ?artist wdt:P495|wdt:P27 ?home . ?home rdfs:label ?homeLabel FILTER(lang(?homeLabel) = 'en') } "
                 'SERVICE wikibase:label { bd:serviceParam wikibase:language "en,mul". } }')
        r = sparql(session, query)
        if r is None or not r.ok:
            show.warn(f"Wikidata didn't answer for {len(batch)} artists "
                      f"({getattr(r, 'status_code', 'no answer')}): asking MusicBrainz and Discogs instead")
            for q in batch:
                out[q] = None
            continue
        found, home = {q: {} for q in batch}, {q: set() for q in batch}
        for b in (r.json().get("results") or {}).get("bindings") or []:
            v = {k: x.get("value", "") for k, x in b.items()}
            q, item = v["artist"].rsplit("/", 1)[-1], v["album"].rsplit("/", 1)[-1]
            title = v.get("albumLabel") or ""
            if q not in found or not title or re.fullmatch(r"Q\d+", title):
                continue
            rec = found[q].setdefault(item, {"id": v.get("rg") or f"wd:{item}", "title": title, "year": "", "lists": set()})
            if v.get("listLabel"):
                rec["lists"].add(v["listLabel"])
            if v.get("homeLabel"):
                home[q].add(v["homeLabel"])
            y = ab.year((v.get("date") or "")[:4])
            if y and (not rec["year"] or y < rec["year"]):
                rec["year"] = y
            if v.get("rg") and rec["id"].startswith("wd:"):
                rec["id"] = v["rg"]
        for q, albums in found.items():
            kept = home_albums(list(albums.values()), home[q])
            out[q] = sorted(({k: v for k, v in r.items() if k != "lists"} for r in kept),
                            key=lambda r: (r["year"] or "9999", r["title"].casefold()))
    return out


def dc_albums(dcid, site, note=lambda s: None):
    """The artist's own albums on Discogs, as well as they can be told from
    the rest: their main masters, less anything whose title says live,
    best-of, soundtrack and so on. Discogs doesn't mark singles, so for an
    artist with more than DC_PAGES_MAX pages, whose main entries are mostly
    singles, it's [] (no list: the page shows the albums you own). None if
    Discogs didn't answer."""
    out, page = [], 1
    while True:
        data = site.get(f"{ids.DISCOGS}artists/{dcid}/releases",
                        {"sort": "year", "sort_order": "asc", "per_page": 100, "page": page})
        if data is None:
            return None
        for r in data.get("releases") or []:
            if r.get("type") != "master" or r.get("role") != "Main" or FROM_DISCOGS_NOT.search(r.get("title") or ""):
                continue
            out.append({"id": f"dc:{r['id']}", "title": r.get("title") or "", "year": str(r.get("year") or "")})
        pages = (data.get("pagination") or {}).get("pages") or 1
        if pages > DC_PAGES_MAX:
            return []
        if page >= pages:
            return out
        page += 1
        note(f"page {page} of {pages}")


def missing(albums, own):
    """How many of the studio albums you own, {rg id: folded title}, a list lacks."""
    ids_, titles_ = {r.get("id") for r in albums or []}, {cr.fold(r.get("title") or "") for r in albums or []}
    return sum(1 for rg, t in own.items() if rg not in ids_ and t not in titles_)


def discographies(artists, session=None, mb=None, dc=None, refresh_days=180, say=show.info, own=None):
    """{album artist: [{id, title, year}]} for {album artist: {mbid, qid, dcid}}.
    With no sites, only what was saved. `own` is {album artist: {rg id: folded
    title}}, the studio albums you own (from the saved releases): a list that
    lacks some of them is short, and MusicBrainz is asked for its own, kept
    when it has more of them (Joe, 29 Nov)."""
    out, due, guessed, short = {}, {}, set(), set()
    own = own or {}
    for tag, a in artists.items():
        key = _disc_key(a)
        if not key:
            continue
        saved = ab.load_json(_disc_path(key))
        if saved:
            out[tag] = saved.get("albums")
        fresh = saved and _age_days(saved) < refresh_days \
            and not (saved.get("source") == "wikidata" and saved.get("v", 1) < DISC_VERSION)
        if session is not None and saved and saved.get("source") != "musicbrainz" and a.get("mbid") \
                and missing(saved.get("albums"), own.get(tag) or {}) \
                and _age_days({"fetched": saved.get("mb_checked")}) >= refresh_days:
            short.add(tag)                      # short: MusicBrainz may have the rest
        elif session is not None and fresh and saved.get("source") == "discogs" \
                and _age_days({"fetched": saved.get("wd_checked")}) >= refresh_days:
            guessed.add(tag)                    # Discogs' list was a guess: Wikidata may have better
            due[tag] = dict(a)
        elif session is not None and not fresh:
            due[tag] = dict(a)
    say(f"{len(out)} already saved, {len(due)} to look up, {len(short)} short")
    busy = 0
    if short and mb is not None:
        bar = show.Bar("Short lists, from MusicBrainz", len(short))
        filled = 0
        for tag in sorted(short):
            bar.update(note=tag)
            if busy >= BUSY_MAX:
                continue
            got = mb_albums(artists[tag]["mbid"], session)
            busy = busy + 1 if got is None else 0
            if got and missing(got, own.get(tag) or {}) < missing(out.get(tag), own.get(tag) or {}):
                out[tag] = _save_disc(dict(artists[tag]), got, "musicbrainz")
                filled += 1
            elif got is not None:
                _checked(artists[tag], "mb_checked")    # no better: not asked again for refresh_days
        bar.close(f"{filled} filled")
        if busy >= BUSY_MAX:
            show.warn("MusicBrainz isn't answering: the short lists are looked at again next run")
    if not due:
        return {t: clean_albums(v) for t, v in out.items()}
    with show.Spinner(f"Asking Wikidata for {len(due)} artists' studio albums"):
        need_qid = sorted({a["mbid"] for a in due.values() if a.get("mbid") and not a.get("qid")})
        if need_qid:
            by_mbid = wikidata_by_mbid(need_qid, session)
            for a in due.values():
                if not a.get("qid") and a.get("mbid") in by_mbid:
                    a["qid"] = by_mbid[a["mbid"]]["wikidata"]
        wd = wd_albums(sorted({a["qid"] for a in due.values() if a.get("qid")}), session)
    rest = []
    for tag, a in due.items():
        albums = wd.get(a.get("qid"))
        if albums:
            out[tag] = _save_disc(a, albums, "wikidata")
        elif tag not in guessed:                # a Discogs list still fresh is kept as it is
            rest.append(tag)
        else:
            _checked(a, "wd_checked")           # Wikidata still has none: not asked again for a while
    say(f"Wikidata had {len(due) - len(rest)}; MusicBrainz and Discogs for {len(rest)}")
    busy = 0
    bar = show.Bar("MusicBrainz and Discogs", len(rest))
    for tag in rest:
        bar.update(note=tag)
        a, albums = due[tag], None
        if mb is not None and a.get("mbid") and busy < BUSY_MAX:
            albums = mb_albums(a["mbid"], session)
            busy = busy + 1 if albums is None else 0
            if busy == BUSY_MAX:
                show.warn("MusicBrainz isn't answering: the rest go to Discogs this run")
            if albums:
                out[tag] = _save_disc(a, albums, "musicbrainz")
                continue
        if dc is not None and a.get("dcid"):
            got = dc_albums(a["dcid"], dc, note=lambda s, t=tag: bar.update(0, f"{t}, Discogs {s}"))
            if got is not None:
                albums = got
                out[tag] = _save_disc(a, albums, "discogs")
                continue
        if albums is not None:                # an answer of none is kept as one
            out[tag] = _save_disc(a, albums, "musicbrainz")
    bar.close(f"{sum(1 for t in rest if out.get(t))} found")
    return {t: clean_albums(v) for t, v in out.items()}


def person_key(mbid, dcid):
    return f"mb_{mbid}" if mbid else f"dc_{dcid}"


SENTENCE = re.compile(r"[.!?](?:\s|$)")


def enough_bio(meta):
    """The page test (design point 6): an English Wikipedia article, or at
    least three sentences from anywhere else."""
    if not meta or not meta.get("bio") or meta.get("bio_source") in ("", "facts"):
        return False
    if meta.get("bio_source") == "wikipedia" and not meta.get("bio_lang"):
        return True
    return len(SENTENCE.findall(meta["bio"])) >= 3


def saved_person(mbid, dcid):
    key = person_key(mbid, dcid)
    return ab.load_json(PEOPLE / f"{key}.json"), PEOPLE / f"{key}.jpg"


# ---------------------------------------------------------------- many at a time
def _due(meta, retry_days, refresh_days):
    if not meta:
        return True
    return _age_days(meta) >= (refresh_days if enough_bio(meta) else retry_days)


def wikidata_by_mbid(mbids, session):
    """{MusicBrainz ID: {wikidata, article, image, born, died, human}} from
    Wikidata, SPARQL_BATCH IDs a query. An ID Wikidata doesn't know is left out."""
    out = {}
    for n in range(0, len(mbids), SPARQL_BATCH):
        batch = mbids[n:n + SPARQL_BATCH]
        values = " ".join(f'"{m}"' for m in batch if re.fullmatch(r"[0-9a-f-]{36}", m))
        if not values:
            continue
        query = ("SELECT ?mbid ?item ?article ?image ?born ?died ?human WHERE { "
                 f"VALUES ?mbid {{ {values} }} ?item wdt:P434 ?mbid . "
                 "OPTIONAL { ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> . } "
                 "OPTIONAL { ?item wdt:P18 ?image } OPTIONAL { ?item wdt:P569 ?born } "
                 "OPTIONAL { ?item wdt:P570 ?died } "
                 "BIND(EXISTS { ?item wdt:P31 wd:Q5 } AS ?human) }")
        r = sparql(session, query)
        if r is None or not r.ok:
            print(f"     wikidata: {getattr(r, 'status_code', 'no answer')}, {len(batch)} people left for next time")
            continue
        for b in (r.json().get("results") or {}).get("bindings") or []:
            v = {k: x.get("value", "") for k, x in b.items()}
            rec = out.setdefault(v["mbid"], {"wikidata": v["item"].rsplit("/", 1)[-1]})
            if v.get("article") and "article" not in rec:
                rec["article"] = urllib_unquote(v["article"].rsplit("/wiki/", 1)[-1]).replace("_", " ")
            for k in ("image", "born", "died"):
                if v.get(k) and k not in rec:
                    rec[k] = v[k]
            rec["human"] = v.get("human") == "true"
    return out


def sparql(session, query):
    """A Wikidata query, sent as a form (a long one is too long for a URL),
    with the User-Agent Wikimedia asks for, waiting when told it's busy."""
    for attempt in range(4):
        try:
            r = session.post(SPARQL, data={"query": query, "format": "json"}, headers=ab.WIKI_UA, timeout=60)
        except ab.NET_ERRORS as e:
            ab.problem("wikidata", e)
            return None
        if r.status_code not in (429, 503):
            return r
        time.sleep(int(r.headers.get("Retry-After", "0") or 0) or 15 * (attempt + 1))
    return r


def urllib_unquote(s):
    import urllib.parse
    return urllib.parse.unquote(s)


def people(wanted, session, args, online=True, retry_days=30, refresh_days=365, say=show.info):
    """{key: record} for [(key, name, MusicBrainz ID, Discogs ID)], looking up
    those due. `args` gives lastfm_key and discogs_token."""
    PEOPLE.mkdir(parents=True, exist_ok=True)
    have, due = {}, []
    for key, name, mbid, dcid in wanted:
        meta, _ = saved_person(mbid, dcid)
        have[key] = meta
        if online and _due(meta, retry_days, refresh_days):
            due.append((key, name, mbid, dcid))
    say(f"{len(wanted) - len(due):,} already saved, {len(due):,} to look up")
    if not due:
        return have
    today = time.strftime("%Y-%m-%d")
    mbids = sorted({m for _, _, m, _ in due if m})
    with show.Spinner(f"Asking Wikidata about {len(mbids):,} people, {SPARQL_BATCH} a query"):
        wd = wikidata_by_mbid(mbids, session)
    say(f"Wikidata knows {len(wd):,} of them")
    titles = sorted({wd[m]["article"] for _, _, m, _ in due if m in wd and wd[m].get("article")})
    intros = {}
    bar = show.Bar("Wikipedia", len(titles))
    for n in range(0, len(titles), 20):
        intros.update(ln.wiki_summaries(titles[n:n + 20], session))
        bar.update(len(titles[n:n + 20]))
    bar.close(f"{len(intros):,} articles read")
    found, rest = [], []
    for item in due:
        w = wd.get(item[2]) or {}
        (found if intros.get(w.get("article") or "") else rest).append(item)
    asked = args.lastfm_key or args.discogs_token
    bar = show.Bar("Last.fm and Discogs" if args.lastfm_key else "Discogs", len(rest) if asked else 0)
    for key, name, mbid, dcid in found + rest:
        w = wd.get(mbid) or {}
        new = {"artist": name, "mbid": mbid, "discogs": dcid, "wikidata": w.get("wikidata"),
               "image": w.get("image", ""), "bio": "", "bio_source": "", "fetched": today,
               "subtitle": ab.life_dates(w.get("human", True), w.get("born"), w.get("died"))}
        text = intros.get(w.get("article") or "")
        if text:
            new.update(bio=ab.trim_bio(text), bio_source="wikipedia", bio_title=w["article"], bio_date=today)
        elif asked:
            bar.update(note=name)
            try:
                if args.lastfm_key and mbid:
                    text = ab.lastfm_bio(name, session, args.lastfm_key, mbid)
                    if text:
                        new.update(bio=ab.trim_bio(text), bio_source="lastfm", bio_date=today)
                if not new["bio"] and args.discogs_token and dcid:
                    d = ab.discogs_artist(name, session, args.discogs_token, dcid)
                    if d and d[1]:
                        new.update(bio=ab.trim_bio(d[1]), bio_source="discogs", bio_date=today)
            except ab.NET_ERRORS as e:
                ab.problem(name, e)
        old = have.get(key)
        for k in ("photo_source", "photo_tried"):          # what the photo ladder found is kept
            if old and old.get(k):
                new[k] = old[k]
        if old and enough_bio(old) and not enough_bio(new):
            new.update({k: old.get(k) for k in ab.BIO_FIELDS})      # a site being down costs nothing
        ab.save_json(PEOPLE / f"{person_key(mbid, dcid)}.json", new)
        have[key] = new
    if asked:
        bar.close(f"{sum(1 for k, *_ in rest if enough_bio(have[k])):,} more bios found")
    return have


IMAGE_HEADS = (b"\xff\xd8\xff", b"\x89PN")
PHOTO_RETRY_DAYS = 30
PHOTO_SOURCES = ("Wikimedia Commons", "Discogs")


def _image(data):
    """The bytes when they're a picture Pillow can read: JPEG, PNG or WebP
    (Commons now sends some pictures as WebP)."""
    if not data:
        return None
    if data[:3] in IMAGE_HEADS or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
        return data
    return None


def _get(session, url, params=None, headers=None):
    try:
        r = session.get(url, params=params, headers={**ab.UA, **(headers or {})}, timeout=30)
    except ab.NET_ERRORS:
        return None
    return r if r.ok else None


def _commons(meta, session, keys):
    url = meta.get("image") or ""
    if not url.startswith("http"):
        return None
    try:
        r = ab.wiki_get(session, url.replace("http://", "https://"), {"width": 640})
    except ab.NET_ERRORS as e:
        ab.problem(meta.get("artist", ""), e)
        return None
    return _image(r.content) if r.ok else None


def _discogs(meta, session, keys):
    if not meta.get("discogs") or not keys.get("discogs token"):
        return None
    time.sleep(1.1)                                     # Discogs: 60 a minute with a token
    r = _get(session, f"{ids.DISCOGS}artists/{meta['discogs']}",
             headers={"Authorization": f"Discogs token={keys['discogs token']}"})
    imgs = (r.json().get("images") or []) if r else []
    pick = next((i for i in imgs if i.get("type") == "primary"), imgs[0] if imgs else None)
    url = (pick or {}).get("uri")
    got = _get(session, url, headers={"Authorization": f"Discogs token={keys['discogs token']}"}) if url else None
    return _image(got.content) if got else None


# The quickest sources only (Joe, 26 Nov): TheAudioDB (30 requests a minute)
# and fanart.tv would add about 20 people for a quarter of an hour more
LADDER = (("Wikimedia Commons", _commons), ("Discogs", _discogs))


def photo_keys(conf):
    """The keys the ladder uses: the Discogs token from the settings or keys file."""
    return {"discogs token": (conf.get("discogs token") or "").strip()}


def photo(meta, session, keys=None):
    """A key person's picture, saved beside their record; its path, or None.
    Asked of each source in turn, always by the person's own ID and never by
    name (point 5, Joe 26 Nov): their Wikidata item's picture on Wikimedia
    Commons, then Discogs by Discogs ID. Which gave it is kept in the record (for the page's credit line); a
    person none had a picture for is asked again after PHOTO_RETRY_DAYS."""
    mbid, dcid = meta.get("mbid"), meta.get("discogs")
    rec_path = PEOPLE / f"{person_key(mbid, dcid)}.json"
    _, jpg = saved_person(mbid, dcid)
    if jpg.exists():
        return jpg
    if session is None:
        return None
    tried = meta.get("photo_tried")
    if tried and _age_days({"fetched": tried}) < PHOTO_RETRY_DAYS:
        return None
    keys = keys or {}
    for name, ask in LADDER:
        data = ask(meta, session, keys)
        if data:
            ab.atomic_write(jpg, data)
            meta["photo_source"] = name
            meta.pop("photo_tried", None)
            ab.save_json(rec_path, meta)
            return jpg
    meta["photo_tried"] = time.strftime("%Y-%m-%d")
    ab.save_json(rec_path, meta)
    return None


def photo_credit(meta):
    """The page's photo credit line, or ''."""
    meta = meta or {}
    src = meta.get("photo_source") or ""
    if not src and "discogs" in meta and (meta.get("image") or "").startswith("http") \
            and saved_person(meta.get("mbid"), meta.get("discogs"))[1].exists():
        src = "Wikimedia Commons"               # a key person's photo saved before the ladder kept its source
    if src in PHOTO_SOURCES:
        return f"Photo from {src}"
    low = src.lower()
    for name in ("Last.fm", "fanart.tv", "TheAudioDB", "Deezer", "MusicBrainz", "Discogs"):
        if name.lower().replace(".", "") in low.replace(".", ""):
            return f"Photo from {name}"
    return ""
