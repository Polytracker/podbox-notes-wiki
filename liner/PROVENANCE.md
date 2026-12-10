# Where these files come from

Copied unchanged from
[Polytracker/ipod-liner-notes-old](https://github.com/Polytracker/ipod-liner-notes-old) (called ipod-liner-notes until 30 Nov 2026)
at commit `ad0967d` (30 Nov 2026): `ids.py`, `artist_bios.py`, `art_fetch.py`,
`artist_fallback.py`, `library_state.py`, `liner_notes.py`, `track_notes.py`,
`credits.py`, `translate.py` and `tests/`. They do the lookups (which release
each album is, the bios, album notes, track notes and credits), the artist
photos and album-cover stand-ins, and the check that lets Update iPod skip the
database and art cache. `wiki/` turns what they find
into the wiki's pages.

Keep them as they are, so a fix in ipod-liner-notes can be copied across
by copying the file again. A change this project needs goes in `wiki/`; a
change that can only be made here is listed below, with its reason.

`python -m pytest -q liner/tests` runs their own tests.

## Changes made here

- `ids.py` and `artist_bios.py`: the `User-Agent` sent to MusicBrainz,
  Wikipedia, Discogs and Last.fm names this project, `podbox-notes-wiki`,
  and its address. Those sites ask every program to name itself; copying
  either file again means making this change again.
- `ids.py` (`Site.get()`) and `artist_bios.py` (`mb_get()`): a busy reply is
  retried, not after 2, 4, 8, 16 and 32 s, but for MusicBrainz up to
  `artist_bios.MB_TRIES` (8) times, `MB_WAITS` (1.1 s each) apart (about 8 s
  in all, before giving up on that item until the next run), and for other
  sites in `Site.get()` after 2, 4, 8, 8 and 8 s; the site's `Retry-After` is used when it asks for
  longer, up to a minute; and there's no wait after the last try. Joe, 8 Dec
  2026: a minute per album was too long to sit through (2, 4, 8, 8, 8 s then
  for both). 9 Dec 2026: MusicBrainz's own timing measured on a Windows PC (272
  requests over 5 minutes, 45% refused in short bursts averaging 1.7 replies):
  2, 3, 4, 4, 4 s got every refused request through, in 4.7 s on average,
  where 2, 4, 8, 8, 8 s got 96% in 8.3 s (2, 3, 4, 4, 4 s used that day).
  10 Dec 2026 (Joe): measured again, 546 requests over 10 minutes, 31%
  refused in bursts of at most 4; with both days' data, 1.1 s waits got every
  refused request through soonest (1.5 s on average, 2, 3, 4, 4, 4 s taking
  3.4 s) and a retry 1 s after a refusal was refused no more often than any
  request, so the retries take the ordinary 1.1 s gap, and 8 tries (7.7 s)
  outlast the longest burst seen (6 replies, about 7 s). `mb_get()` also
  lost its random 0–1 s added to each retry and its pace that grew by 0.8 s
  after every busy reply (to 4 s, for the rest of the run): both only made
  waits longer. Each request is still paced 1.1–1.2 s apart, as since the
  first copy.
- `art_fetch.py` (`load_credentials()`) and `track_notes.py`: Last.fm dropped
  (Joe, 8 Dec 2026). From 1 Dec 2026 its API needs a paid Last.fm Pro
  subscription, and the key in use was refused (403). The saved key is no longer
  read, so every script skips Last.fm (bios, album and track notes, photos).
  `track_notes.py` keeps what Last.fm gave on earlier runs: turning Last.fm
  off no longer sends every album back for a look-up, an album without a
  Wikidata item keeps its saved notes, and a re-check keeps a Last.fm note
  where nothing replaces it.
- 9 Dec 2026 (Joe): fewer MusicBrainz requests, and Discogs artist photos.
  `artist_bios.py` (`mb_artist_record()`) and `credits.py` share one saved
  MusicBrainz record per artist (`ids.ARTIST_INC`: url-rels, artist-rels and
  tags), so an artist is asked about once, not once for the bio and again for
  the credits; a copy saved before without tags is topped up once.
  `liner_notes.py` (`rg_item()`) reads an album's Wikidata link from the
  release ids.py saved (it has the group's links) and asks MusicBrainz only for
  a group found by name. `art_fetch.py` adds Discogs as a photo source for
  library artists (after Last.fm was dropped): by the Discogs artist IDs ids.py
  matched to the artist's albums, never by name, with the token from
  `DISCOGS_TOKEN` or the notes wiki's keys or settings file.
- 9 Dec 2026 (Joe): MusicBrainz switched off for the rest of a run after 8
  busy replies in a row, every try of one request (3 at first, then 6 the
  same day, 8 from 10 Dec: a single short burst of refusals switched it off,
  so it gave up on searches a later try would have got), tried again every 5 minutes (`artist_bios.MBSwitch`,
  used by `artist_bios.mb_get`, `ids.Site.get` and the wiki's own requests).
  What was done without it is marked `mb_skipped` and asked again next run
  (`ids.needs_lookup()`, and the bio and album-notes loops in `artist_bios.py`
  and `liner_notes.py`). Before, every album waited through its retries
  (about 30 s each) however long MusicBrainz stayed busy.
- 9 Dec 2026 (Joe): one write per file. `track_notes.py` (`page_rank()`): a
  song on two albums shares one Track file (`<artist> - <title>`), and each
  album wrote its own version in turn, so 12 files were rewritten every run.
  Each file is now written once, after every album is read, from the album
  released first by its MusicBrainz release group (then a studio album, then
  the shorter album, then by name), read from the saved release, nothing
  asked online. `liner_notes.py` (`one_folder_per_album()`): two folders
  tagged as the same album share one Notes file; it's written from the folder
  with the most tracks.
