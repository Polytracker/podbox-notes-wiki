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
