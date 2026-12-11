# Developing the notes wiki

For someone changing the program. `README.md` is for someone running it.

**Every change that a user could notice gets an entry in `CHANGELOG.md`, in
the same commit:** under today's date at the top, newest first, in plain
words (what someone running it will see, not how it's done), ending with
the commit number in brackets. A commit can't name itself, so its number is
added in a small follow-up commit, or with the next entry. Docs-only changes
can share one line. `CLAUDE.md` says the same for Claude.

## The parts

| Part | What it is |
| --- | --- |
| `notes_wiki.py` | The run: the lookups, then the pages |
| `Update iPod.bat` | The one-click update: `update_ipod.py`, then `notes_wiki.py`, then `liner\art_fetch.py artist --quiet-skips` (photos), `liner\artist_fallback.py` (an album cover where no photo was found), PodBox's `database_pb.exe` and `artcache_pb.exe` from the iPod's `.rockbox\tools` (skipped when `liner\library_state.py check` finds nothing changed since both last succeeded; `save` after them; `database_pb.exe --rebuild` instead when `database_check.py` exits 1), and, with `check disk = yes`, a read-only `echo N| chkdsk` last. With `PODBOX_IPOD` set to the drive found, so every step uses it, and a summary line for each part; exits 1 when the disk check finds errors. Trap: after chkdsk, Windows reads the iPod's folders afresh, so a step after it is slower (the photos' folder check goes from instant to about 14 s on 166 artists). No paths of its own: it runs from its folder |
| MusicBrainz switch | `artist_bios.MBSwitch` (`ab.MB_SWITCH`), one per process: 8 busy or failed MusicBrainz replies in a row (`OFF_AFTER`, equal to `ab.MB_TRIES`) switch it off; a busy MusicBrainz request gets `ab.MB_TRIES` tries, `ab.MB_WAITS` (1.1 s each) apart, in `ids.Site.get` and `artist_bios.mb_get` alike, and `wiki/watch.py` numbers them "of 8" (`RETRIES` takes a function of the call for `Site.get`, MusicBrainz's count or 6); `allowed()` then refuses requests at once (counting them in `refused`) and lets one through every 5 minutes; an answer switches it back on. `ids.Site.get` (MusicBrainz addresses only), `artist_bios.mb_get` (raises `MBSkipped`) and `wiki/lookups.mb_once` go through it. Whatever was done while it refused anything is marked `mb_skipped` (the ids.py record, a bio's or album notes' saved record) and asked again next run; ids.py collects such albums in `ids.MB_MISSED` for the end-of-run line. `wiki/watch.py` treats a request it ended as given up. `art_fetch.py` runs in its own process and keeps its own retries |
| `run_log.py` | The full log of a run, `Update iPod log.txt` (the one before kept as `(previous)`), named in `PODBOX_RUN_LOG` by the `.bat` and started afresh by `update_ipod.py`; `notes_wiki.py` starts its own when run alone. Each Python process's stdout and stderr go through `Tee`: the screen gets everything as before, the log each finished line as it last stood after its last `\r`, without colour, timestamped. Transient waits are logged by `wiki/watch.py` with `run_log.event()`: busy and slow replies (a MusicBrainz one with its `X-RateLimit-Zone` in words, `watch.MB_ZONES`, and the whole address asked), timeouts, and each retry pause with its try and length. Start it before `wiki.show` is imported, which keeps its own copy of `sys.stdout`. The `.bat` runs the copied Python steps through it (`python run_log.py liner\art_fetch.py ...`), adds its headings and summary with `:log`, and logs only the start and result of the `.exe` tools and chkdsk: piped, their output could arrive only at the end. Track notes' process logs into the same file, its lines tagged `[track notes]` |
| `database_check.py` | Whether the iPod's `database_idx.tcd` is more than a tenth old entries (`FLAG_DELETED`, bit 0 of each record's last int32; the record size is the file's length after the 24-byte header over the header's entry count, so a change to PodBox's tag count needs no change here). Exits 0 (fine), 1 (rebuild) or 2 (unreadable, left to the update). Reads the file only |
| `update_ipod.py` | Update iPod's first step: the Python packages (offered with pip), the banner and the iPod's drive (`wiki/ipod.py`; asked when PodBox is on two drives). Writes `IPOD=`, `MUSIC=` and `CHECKDISK=` to a file the `.bat` reads, since a prompt can't run inside `for /f` |
| `wiki/ipod.py` | The iPod's drive: `PODBOX_IPOD`, else `ipod drive` when PodBox is there, else the only drive with `.rockbox\rockbox-info.txt` |
| `liner/` | ipod-liner-notes' lookups and its photo and database scripts (`art_fetch.py`, `artist_fallback.py`, `library_state.py`), copied unchanged (`liner/PROVENANCE.md` says from which commit). `artist_fallback.py` keeps `album-cover-fallbacks.json` and its two lists beside itself, git-ignored |
| `wiki/md.py` | The Markdown the viewer reads, and its file names |
| `wiki/graph.py` | Who is credited where: the middle of `credits.py`'s `main()`, kept as data |
| `wiki/people.py` | Key people, who gets a page, and each page's file |
| `wiki/lookups.py` | Studio albums (Wikidata for everyone in one query, then MusicBrainz, then Discogs; each album once, with `clean_albums()` dropping a repeated release or title and a reissue whose album is listed, and `home_albums()` dropping an album Wikidata lists only in another country's discography, such as Capitol's US Beatles LPs; Wikidata lists saved before `DISC_VERSION` are asked again), and key people's bios many at a time: Wikidata by MusicBrainz ID (a query for hundreds), Wikipedia's openings 20 at a time, Discogs by ID for the rest; key people's photos, by ID, from Wikimedia Commons, then Discogs (`photo()`, its source kept for the credit) |
| `wiki/titles.py` | Track write-ups found by title (and an album's Wikidata item by title) where `track_notes.py`'s album entry missed them; saved apart and merged into the pages, never into the copied scripts' saved data |
| `wiki/full.py` | The articles behind the album and Bio pages, saved whole: the Full sections (`album pages`, `bio pages`), the page trimmed to fit, and the chart line read from `{{Album chart}}` and `{{Certification Table Entry}}` |
| `wiki/pages.py` | The pages, the strip of an album's pages, and the credits at each page's foot |
| `wiki/write.py` | Banners, and writing `/Notes` |
| `wiki/roles.py` | A credit's role as the pages show it: notes that only repeat the role left out, a band credited as itself, the small dim brackets |
| `wiki/extras.py` | Where an album was recorded and whose song a cover is: the settings `recorded at` and `cover originals`, the requests they make (once each, given up after three failures) and the lines they give |
| `wiki/tagcache.py` | Each track's tags kept in `notes wiki\tags.json` by path, size and date, patched into `ids.read_track` and `ids.scan` at import: a run reads only the files that are new or changed |
| `wiki/symbols.py` | Artist folders named only in symbols, and names the copied keys would fold to nothing, patched into the copied scan and keys at import |
| `wiki/watch.py` | What the run waits on: every request through `requests.Session` watched; the copied scripts' `time` swapped for one whose sleep after a failed reply is a countdown (pacing under 2 s never shows); their retrying requests (`RETRIES`) wrapped for "try 3 of 6" and a line when the last fails; what's looked up from `ids.py`'s threads and the copied stages' progress lines; track notes' status file; the requests count and the skipped items at the end. Any new script or retry loop: add it to `CLOCKED` and `RETRIES`, and read working rule 20 |
| `wiki/show.py` | How the run looks: the banner ("ipod liner notes" beside a boxed note, in `SUNSET` colours, drawn from its own pixel glyphs two rows to a character; ipod-liner-notes' `banner.py` draws the same, so change both), orange stage headings, progress bars and spinner, green ticks, grey notes, amber warnings (plain lines when the output goes to a file; `NO_COLOR=1` turns colour off). Under Update iPod (`PODBOX_IPOD` set) `notes_wiki.py` shows a heading instead of the banner, which `update_ipod.py` has shown |

The copied scripts stay as they are, so a fix made in ipod-liner-notes is
taken by copying the file again. Anything this project needs goes in
`wiki/`. A change that can only be made in `liner/` is listed in
`PROVENANCE.md` with its reason.

## The run

1. `ids.py`, then the other copied scripts as ipod-liner-notes runs them:
   `artist_bios.py`, `liner_notes.py`, `credits.py` one after another (they
   ask MusicBrainz, one request a second in all), with `track_notes.py`
   alongside as a process of its own (Wikidata and Wikipedia only; its
   output in `Track notes log.txt`). `ids.py` reads the tags only of files
   that are new or changed since the last run (`wiki/tagcache.py`). Their own files go into
   `%APPDATA%\RockboxArtistArt\notes wiki\liner files`, never onto the iPod;
   what matters is what they save.
2. In a background thread, Wikidata and Wikipedia only, one request at a time:
   `titles.run()` (track write-ups found by title: all the artists' songs in a
   Wikidata query per 50 artists) and `full.fetch()` (the albums' articles,
   and the artists' when `bio pages = full`).
3. Meanwhile: `graph.build()` reads the saved releases and works out each
   album's credits and who is who; key people (`people.key_people()`) and
   `lookups.people()` for them all; `people.assign()`, who has a page and where;
   `lookups.discographies()`, studio albums; and `lookups.photo()` for each key
   person who gets a page (Wikimedia Commons, then Discogs), before the pages,
   so a page can credit its photo.
4. The background thread is waited for, then `pages.all_pages()`, and `Writer`
   puts each page and banner. A banner is cut again only when the picture it
   comes from changed (judged by its files' names, sizes and dates, kept in
   `written.json`) or the banner is gone; raise `BANNER_VERSION` when
   `write.banner()` changes. `titles.report()` writes `Tracks by title.txt`,
   and the run writes `Pages changed.txt`.

Between 3 and 4, with `recorded at` or `cover originals` on, `extras.fetch()`
asks for the places and covers not saved yet. With `recorded at` on, places
are also asked for in each album's own lookup (`extras.ask_with_albums()`
adds them to `ids.LOOKUP_INC` before step 1), so only albums saved before
need a request of their own.

**Pages must come out the same on every run**, or every run rewrites them:
nothing that reaches a page may come from iterating a set. `graph.Ordered`
keeps each person's roles in the order they were credited; check with two
offline runs under different `PYTHONHASHSEED`s and `diff -r`. `notes_wiki.py`
also runs itself with `PYTHONHASHSEED=0`, so the copied scripts' own files,
which do list sets, come out the same while the library is unchanged; a
changed library can still reorder them, so the rule for pages stands.

`--offline` skips steps 1 and 2 and every request in step 3.

## The contract with the viewer

The pages are the viewer's input, as its guide
(`docs/podbox/notes-guide.md` on the podbox `notes-wiki` branch) describes.
These are the rules a change here can break:

- **File names** follow scraper mode's rule (`md.file_name()`): each of
  `\ / : * ? " < > |` becomes `_`, dots and spaces at the end go. An
  album's page is `<album artist> - <album>`, each part by the rule on its
  own, from the tags exactly, since that is how the viewer finds it.
- **Every link names its page's place** (`md.link()`), as
  `[label](<People/Name>)`, and goes only to a page this run writes. The
  viewer doesn't check a link until it's followed, so a link to a page
  that isn't written leads nowhere. A place over 128 bytes, or with an
  unmatched bracket, is written as plain text.
- **Words from the lookups are escaped** (`md.text()`): `*`, `_`, `[`, `]`,
  backslash, backtick and `{{`, and `#`, `>`, `-`, `+` or `1.` at a line's
  start.
- **A page stays under 30 KB**: the viewer reads 32 KB of one. Tracks
  pages split into `Tracks 1` to `Tracks 3`; Other Appearances stops at
  the last person who fits.
- **Track headings** are `## <number>. <title>`, the title as tagged, or
  the viewer won't land on them. `{{tracks|notes=...}}` gives track
  numbers, the same on every disc.
- **Banners** are 320 x 132 baseline JPEGs, drawn straight from the file.
  The page's name is set over their lower 40 pixels, so faces are kept
  above that.

## Tests

```
for %f in (tests\test_*.py liner\tests) do python -m pytest -q %f
```

One file at a time: `tests/fixture.py` points the saved data at a temporary
folder before `wiki` is first imported, so a file that imports `wiki` earlier
in the same run sends `test_wiki.py`'s data elsewhere and it fails.

`tests/fixture.py` writes a small saved library in a temporary folder;
`tests/test_wiki.py` writes the wiki from it and checks the pages;
`tests/test_titles.py` and `tests/test_photos.py` stand in for Wikidata,
Wikipedia and the photo sites. No network. Add a test for any change to
what's written onto the iPod.

Run the tests in a copy of the repository without `Notes Wiki keys.txt`:
nothing in them should touch it, and on 26 Nov one did (now fixed).

To see the pages on the simulator: `tools/sim_wiki.py <simdisk> <out>`,
then copy `<out>/Notes` onto the simulator's disk.

## Being a good client

The copied scripts' rules hold for the lookups here too: MusicBrainz and
Discogs through `ids.Site` (1.1 s apart, retried when busy), and the
`User-Agent` naming the project.

Commits are authored as `Polytracker <Polytracker@users.noreply.github.com>`.
