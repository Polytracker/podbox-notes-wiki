# Changelog

What changed in iPod Liner Notes (the notes wiki scraper), newest first. Each
entry says what you'll notice and names the commit, so you can see exactly
what an update brings before you take it. Every update adds an entry here.

To update: `git pull` in this folder (your `Notes Wiki settings.txt` and
`Notes Wiki keys.txt` are kept), then run `Update iPod.bat` as usual.

## 11 December 2026

- **Update iPod rebuilds the iPod's database when it has filled up with old
  entries.** A track whose file changes gets a new entry in PodBox's
  database and the old one is only marked as gone, so the database grows
  with every change (on a Windows PC tested, 7,988 entries for 5,706 tracks).
  Once more than a tenth of the entries are old ones, the database step
  rebuilds the database on the PC instead of updating it, which clears them
  and keeps play counts, ratings and resume points; the summary's Database
  update line says so. The check reads the database's main file, takes a
  moment and writes nothing. (`NEWCOMMIT`)
- **`Install PodBox.bat`: installing a PodBox build is one double-click.**
  It finds the newest build, reads the version to expect from the zip,
  checks the iPod's disk (with `check disk = yes`), unzips the build,
  checks the version, and then runs Update iPod. It was a script pasted
  into PowerShell with the build's name and version edited in each time.
  (`e6865fb`)
- **The iPod is left nothing to do after an install.** With no new music,
  an install now runs Update iPod's database and art cache steps on the PC
  with the new build's tools (`"Update iPod.bat" library`), where it used to
  skip them and leave the iPod to rescan and redraw thumbnails itself after
  it restarted. (`e6865fb`)
- **Update iPod measures new music for the sound analysis** when Playlist
  Engine is on in PodBox, with PodBox's `soundscan`, about a hundred times
  faster than the iPod does it; the summary has a Sound analysis line.
  (`e6865fb`)

## 10 December 2026

- **A busy MusicBrainz is retried sooner, timed from two days of testing on a
  Windows PC.** When MusicBrainz turns a request away, it's now tried again
  every 1.1 seconds, up to 8 times in all (about 8 seconds), where it waited
  2, 3, 4, 4 and 4 seconds between 6 tries (about 17 seconds). MusicBrainz is
  switched off for the run only after 8 refusals in a row (was 6). The gap
  between ordinary requests is unchanged: 1.1 seconds, as it has always
  been. (`8d5e963`)

  What the tests found:
  - **The refusals are MusicBrainz's, not the PC's.** No block on the
    connection, and the program's name made no difference: every refusal
    said MusicBrainz was overloaded for everyone, or its search was.
  - **Refusals come in short bursts.** 9 December: 55% of 272 requests got
    through, the longest run of refusals 6 (about 7 seconds). 10 December:
    69% of 546 got through, the longest run 4.
  - **Waiting longer only takes longer.** A retry 1.1 seconds after a refusal
    was turned away no more often than any other request. A retry about 12
    seconds after one was turned away far more often (69–79% on both days),
    and the old 2, 3, 4, 4, 4 waits land there.
  - **Time for a refused request to get through, on average:** 1.5 seconds
    retrying every 1.1 seconds, 2.0 every 1.5 seconds, 3.4 with 2, 3, 4, 4, 4
    (4.7 on 9 December). 8 tries outlast the longest burst seen on either
    day.
  - **What it saves:** on a busy night building a library of about 400
    albums from scratch, roughly half an hour. On a quiet run you won't
    notice.

  Also:
  - Artist bios no longer add a random extra second to each retry, or slow
    down for the rest of the run after one busy reply (up to 4 seconds
    between requests).
  - The countdown on screen and the log number the tries "of 8".
  - A MusicBrainz that's really down is switched off after about 8 seconds,
    not 17.

- **The run log says why MusicBrainz refused a request, and what was asked.**
  Each "MusicBrainz is busy" line in `Update iPod log.txt` now gives
  MusicBrainz's own reason (overloaded for everyone, its search overloaded,
  or too many requests from this connection) and the full address asked, so
  a run that can't get through shows whether it's MusicBrainz or this PC.
  Nothing changes on screen or in how the run behaves. (`c62f888`)

## 9 December 2026

- **MusicBrainz is given a fairer chance when it's busy.** Tested on a Windows
  PC that evening: MusicBrainz turned away about half of all requests, from
  everyone, in short bursts of a few seconds. The run gave up on it after 3
  refusals in a row, which one burst was enough for, so every recent run
  switched it off on its very first question. Now a busy request is tried up
  to 6 times, 2, 3, 4, 4 and 4 seconds apart (about 17 seconds in all, where
  it was up to 30), and MusicBrainz is switched off only after 6 refusals in a
  row. In the test that got every refused request through, in under 5 seconds
  on average. (`3e7b807`) Replaced on 10 December: the same test already
  showed shorter waits did better.
- **Clearer messages when MusicBrainz is busy.** They no longer read as if
  an album got nothing: an album MusicBrainz didn't answer for says the run
  is carrying on with the other sources for it, the list at the end says
  those albums were done from the other sources this run, and the last line
  says how many were identified from Discogs instead (and how many weren't
  identified at all). The notice that MusicBrainz has been switched off is
  now on a line of its own instead of running into the progress line.
  MusicBrainz is still asked again for them on the next run. (`99fc337`)
- **No more files rewritten on every run.** A song on two of your albums
  (an album and a compilation, say) has one Track file, and each album used
  to write its own version in turn, every run. It's now written once, from
  the album released first (a studio album before a live album or
  compilation). Likewise two folders tagged as the same album share one
  Notes file, now written from the folder with the most tracks. On the test
  library that's 13 files no longer rewritten each run. Nothing changes on
  the iPod except which album a shared song's page names. (`810f88f`)
- **This changelog**, linked from the top of the README; every update from
  now on adds an entry. `Updating this program` in the README covers
  `git pull` too. (`3b20144`)
- **MusicBrainz is switched off for the rest of a run when it's busy.** After
  3 busy replies in a row the run stops waiting on it and carries on with
  Discogs, Wikidata and what earlier runs saved, trying MusicBrainz again
  every 5 minutes. It says so on screen, in the log and at the end of the
  run. Anything done without it (an album's identity, a bio, album notes) is
  asked again on the next run, and credits fill in by themselves. A busy
  spell now costs seconds per album instead of about 30 s. (`fd788ce`)
- **Fewer MusicBrainz requests.** Each new artist is asked about once, not
  twice (the bio and the credits now share one saved record), and an album's
  Wikidata link is read from what's already saved. Artists saved before are
  topped up once on the next run. (`650e263`)
- **Discogs artist photos.** With a Discogs token, artists without a photo
  are looked up on Discogs too, by the Discogs artist your albums were
  matched to, never by name, so a band sharing a name isn't mixed up.
  fanart.tv was already used with a saved key. (`650e263`)
- Checked and kept as it is: credits are still taken from both MusicBrainz
  and Discogs, each group from whichever covers more of your tracks.
  Taking Discogs first would have made a quarter of the Credits pages
  thinner, mostly songwriters.

## 8 December 2026

- **Last.fm is no longer used.** From 1 December 2026 a Last.fm API key only
  works with a paid Last.fm Pro subscription. Nothing asks Last.fm any more,
  and a `lastfm key` setting is ignored. Notes and bios found on Last.fm
  before stay on their pages. (`f6db680`)
- **Keys stay out of the log.** A key or token in an error line is written
  to the log as `…`. (`f6db680`)
- **A full log of every run**, `Update iPod log.txt` beside `Update iPod.bat`,
  with the run before kept as `Update iPod log (previous).txt`. Every line
  the window shows, with its time, plus every busy, slow or unreachable reply
  and every retry: what it was for, which try and how long the wait was.
  PodBox's database and art cache tools and the disk check show their own
  messages only in the window; the log says when each started and how it
  ended. (`a6b64ad`)
- **Shorter waits when MusicBrainz is busy:** a busy reply is tried again
  after 2, 4, 8, 8 and 8 s (about 30 s per album), not 2, 4, 8, 16 and 32 s
  (about a minute). (`9bf1145`)

## 3 December 2026

- Notes for the PodBox developer: forward history and Page Turns in the
  viewer. (`4fa0e5c`)

## 1 December 2026

- **Studio Albums list each album once**: no reissues, no deluxe or
  anniversary editions, and no other countries' LPs (The Beatles' Capitol
  albums). Lists saved before are asked again once. (`4dc67aa`)
- **One tool.** Update iPod does the artist photos, album-cover stand-ins,
  the iPod's database and art cache (skipped when nothing changed) and, with
  `check disk = yes`, a read-only disk check at the end. Nothing is needed
  from the older iPod Liner Notes. (`56ebbe4`, `e5fdfdc`)
- README: settings as tables by topic, pictures of each album's pages from
  the PodBox simulator, and a credit to PodBox; developer notes brought up to
  date. (`bafa5ab`, `f890042`, `9c1f685`, `66a7162`)

## 30 November 2026

- **Every wait says what it's waiting for, why, how long (counting down),
  which try and what happens next**, and a line that stays when a source
  gives up on an item ("asked again next run") or answers again. (`f1ef2e8`,
  `f99fd7d`)
- **An unchanged library does no work:** tags are read only from new or
  changed files, and pages that haven't changed aren't written again.
  `Pages changed.txt` lists what a run wrote, and the end of a run says how
  many requests went to each source. (`aca70d7`, `2599412`)
- **Update iPod.bat works on any Windows PC:** it finds the iPod by itself,
  offers missing Python packages, and warns that a first run can take hours.
  New look: a smaller banner, orange headings, green ticks. Renamed iPod
  Liner Notes. (`fabe2a4`, `54d8eb5`, `64d8e38`, `c722db1`)
- **Recorded at** (on Credits pages) and **cover originals** (whose song a
  cover is, on track write-ups), both settings, off by default. They give up
  quickly when MusicBrainz isn't answering. (`2599412`, `69280d5`,
  `3f8a07d`)
- **Cleaner credits:** a role's note that only repeats the role is left out
  ("Drums (drum set)"), "Songwriter (Writer)" is Writer, a band credited as
  itself is Band, and roles show small and dim in brackets. (`75d441a`)
- **Other Appearances and Mentioned In leave out an artist's own albums**,
  unless the setting brings them back; a track write-up that's really its
  album's article is left out; owned studio albums always appear under Studio
  Albums; album covers are cut around a face only when the search is sure.
  (`75d441a`)
- **Artists named only in symbols** (・・・・・・・・・) are found, and names in
  Japanese, Chinese or Hebrew script no longer all link to one page.
  (`188f2b0`)
- README and DEVELOPING brought up to date. (`da0641b`, `fa71e89`)

## 27 November 2026

- Credits pages: the small lines sit straight under the page strip.
  (`e1db6ff`)

## 26 November 2026

- **From the first iPod test:** the page strip (BIO · ALBUM · TRACKS ·
  CREDITS) under each album page's title; Full album and bio pages (setting);
  chart peaks and certification on the facts line; play counts on the track
  list; track write-ups found by song title, translated with a DeepL key;
  photos for key people from Wikimedia Commons and Discogs; read-only check
  tools. (`cfb46b0`, `77c11bf`)
- **Quicker writes:** a page or banner that hasn't changed isn't read back
  from the iPod. (`77c11bf`)

## 23 November 2026

- **First version:** every library artist and album gets a page, with its
  Credits, Tracks and Other Appearances, plus pages for the key people who
  made them, every link naming its page's file for PodBox's scraper mode.
  (`771ba94`, `d736de6`, `5331805`)
- Key people's bios looked up hundreds at a time (minutes, not hours); each
  person's IDs worked out once. (`1a0a876`, `aedd3c8`)
- Studio album lists from Wikidata first, then MusicBrainz, then Discogs.
  (`cb06a47`, `70ea7c9`)
- The run shows what it's doing: banner, stages, progress bars, colour.
  (`3473c01`)
- One page per person and per artist, even when the sites spell a name two
  ways; a warning when two artists differing only in capitals share a page.
  (`798839e`, `c56de4f`)
