# iPod Liner Notes: the notes wiki

A companion program for [PodBox](https://github.com/anthonyfletcher/podbox),
the Rockbox-based firmware for the iPod Classic and iPod Video. It writes a
whole wiki for PodBox's **Liner Notes and Biographies** viewer: a page for
every artist and album in your library, its credits, its tracks' notes and
the key people who made it, all linked to one another. It also finds a
photo for every artist and updates the iPod's database and art cache, so
one download does everything.

> [!NOTE]
> **Experimental, and a work in progress.** The viewer and its Markdown wiki
> format are the work of PodBox's developer; this program writes pages in
> that format, so the viewer shows a full library instead of only the pages
> you write by hand. It needs a PodBox build with a few additions to the
> viewer, on the `notes-wiki` branch of
> [Polytracker/podbox](https://github.com/Polytracker/podbox/tree/notes-wiki),
> a fork of PodBox; they aren't in PodBox's own releases yet. What they add,
> and why, is in
> [docs/notes-for-podbox-developer.md](docs/notes-for-podbox-developer.md).
> This is an independent project, not part of PodBox: please report
> problems here, not to PodBox.

**What's new:** every update is listed in [CHANGELOG.md](CHANGELOG.md),
newest first, with what you'll notice.

## What the pages look like

Each album gets an Album page, a Tracks page for songs with their own
write-up, the artist's Bio and a Credits page, all linked by the strip
under the title. For each album below, the top row is each page as it
opens and the bottom row the same pages scrolled down. Pictures from the
PodBox simulator, with PodBox's Scrim theme, which takes its colours from
the album cover.

**The Beatles, *Sgt. Pepper's Lonely Hearts Club Band*:** Album, Tracks, Bio, Credits

![Sgt. Pepper's Lonely Hearts Club Band: Album, Tracks, Bio and Credits pages, at the top and scrolled down](docs/images/sgt-peppers.png)

**Talk Talk, *The Colour of Spring*:** Album, Tracks, Bio, Credits

![The Colour of Spring: Album, Tracks, Bio and Credits pages, at the top and scrolled down](docs/images/colour-of-spring.png)

**Masayoshi Takanaka, *All Of Me*:** Album, Bio, Credits (none of its songs has a write-up, so there's no Tracks page)

![All Of Me: Album, Bio and Credits pages, at the top and scrolled down](docs/images/all-of-me.png)

**Other Appearances and Mentioned In:** an album's Other Appearances lists
the people on it who are also on your other albums and tracks, each linked;
an artist's Bio ends with the other pages that mention them.

![The Colour of Spring's Other Appearances, and Mentioned In on The Beatles' Bio](docs/images/other-appearances.png)

## Setting it up

Once, on any Windows PC:

1. **Python 3.10 or later**, from [python.org](https://www.python.org/downloads/).
   On the installer's first screen, tick **Add python.exe to PATH**.
2. **This program.** On this page, **Code > Download ZIP**, then extract it
   somewhere to keep, such as `Documents\iPod Liner Notes Wiki`.
3. **Keys** (optional, recommended): free keys for Discogs and DeepL add
   fuller credits, key people's bios and photos, and translation. See
   [Keys](#keys) below.
4. **The iPod** needs the PodBox build from the `notes-wiki` branch, switched
   on at least once since it was installed.

The Python packages it needs are offered on the first run, or install them
yourself: `python -m pip install requests pillow mutagen numpy opencv-python-headless`.

Nothing needs editing to say where the iPod is: it's whichever drive has
PodBox on it. Set `ipod drive` in `Notes Wiki settings.txt` only to choose
between two.

## Updating your iPod

Plug the iPod in and double-click **`Update iPod.bat`** in this folder (for a
desktop shortcut: right-click it, **Send to > Desktop**). In one window it:

1. finds the iPod, offering to install any Python package that's missing;
2. writes the notes wiki onto the iPod (`notes_wiki.py`);
3. finds a photo for each artist that hasn't one, and uses an album cover
   for any artist with no photo anywhere (a cover is replaced as soon as a
   photo turns up);
4. updates the iPod's database and art cache with PodBox's own tools,
   skipped when nothing on the iPod has changed since they last ran (the
   database is rebuilt instead of updated once more than a tenth of its
   entries are old ones left by changed tracks; play counts, ratings and
   resume points are kept), and,
   with Playlist Engine switched on in PodBox, measures new music for the
   sound analysis (`soundscan`), about a hundred times faster than the iPod
   would; done here, the iPod has none of it to do after it's unplugged;
5. with `check disk = yes` in the settings, checks the iPod's disk, read
   only, last of all;
6. shows a summary, one line per step saying whether it was done,
   skipped or failed, and keeps the window open until you press a key.

Then eject the iPod in File Explorer before unplugging it.

**When MusicBrainz is busy,** each request is tried up to 8 times, 1.1
seconds apart, the same gap as between its ordinary requests (about 8 seconds
in all: MusicBrainz turns requests away in bursts of a few seconds, so a quick
retry gets through soonest). After 8 busy replies in a row the run stops asking it
and carries on with Discogs, Wikidata and what earlier runs saved, trying
MusicBrainz again every 5 minutes. It says so on screen and at the end, and
whatever it did without MusicBrainz (an album's identity, a bio, album notes,
fuller credits) is asked again on the next run, so a busy spell costs a run
minutes rather than half an hour and loses nothing for good.

**Everything the run showed is kept in `Update iPod log.txt`** in this
folder, each line with its time, so you can see afterwards what it did and
what it waited for: every busy or slow reply, which source, for which album
or artist, which try and how long the wait was. A refusal from MusicBrainz
also says why (overloaded for everyone, or too many requests from this
connection) and what was asked. Lines the window keeps
rewriting (progress, countdowns) are in it once, as they last stood. The run
before is kept as `Update iPod log (previous).txt`. PodBox's database and art
cache tools and the disk check show their own messages only in the window;
the log says when each started and how it ended.

**The first run can take a few hours**, depending on the size of your
library: every album, artist and person is looked up, and it says so when it
starts. Stop it whenever you like (close the window or press Ctrl+C) and run
it again: it carries on where it left off. After that, a run with nothing new
takes well under a minute (longer with the disk check on); new music takes a
few seconds an album.

### Installing a PodBox build

Double-click **`Install PodBox.bat`** in this folder, or give it the build:
`"Install PodBox.bat" C:\path\to\podbox-....zip`. Left out, it uses the
newest `podbox-*.zip` in Downloads, `Documents\Claude\podbox-artist-bio` or
this folder, and reads the version to expect from the zip itself. With the
iPod plugged in, it:

1. with `check disk = yes`, checks the iPod's disk, read only, and installs
   nothing if it finds damage;
2. unzips the build onto the iPod and checks the iPod now reports its
   version;
3. rebuilds the database on this PC if a save was left half done;
4. runs `Update iPod.bat`: all of it when there's new music, the database
   was rebuilt or `refresh after podbox install = yes`; otherwise only its
   database, art cache and sound analysis steps, with the new build's tools
   (`"Update iPod.bat" library`), so the iPod finds nothing to redo when it
   restarts.

Use a build that comes with its desktop tools (a `-tools` zip); it stops if
the zip has none, as the iPod would keep older ones.

### Artist photos

Photos come from Deezer, TheAudioDB, fanart.tv (with a fanart.tv key saved
by `art_fetch.py`) and Discogs (with your Discogs token, by the artist the
program matched to your own albums, never by name), and are saved as
`folder.jpg` in each artist's folder on the iPod. Artists still without one
are listed in `liner\Artists using album cover.txt` and
`liner\Artists without photos.txt` in this folder. To use your own picture,
save a square JPEG as `folder.jpg` in the artist's folder on the iPod; it's
never replaced.

### The disk check

Off by default; switch it on with `check disk = yes` in the settings. It
finds damage Windows doesn't always warn about, such as files sharing
space, and can take 10 minutes or more on a full iPod. Windows says "Access
is denied" and that the volume is in use: that only means it can't lock the
iPod, and it reads it anyway. If it finds errors, the summary says how to
repair the disk. Repair it before writing anything else to the iPod.

## Settings

The settings are in their own file, **`Notes Wiki settings.txt`**, in this
folder. Open it in Notepad, change the value after the `=` and save; the next
run uses it. Lines starting with `#` are notes and are ignored. Each has a
working default, so change only what you want different.

### General

| Setting | Default | What it does |
| --- | --- | --- |
| `ipod drive` | empty | The iPod's drive letter, such as `G:`. Empty finds the drive with PodBox on it. Set it only if PodBox is on two drives |
| `music folder` | empty | The music folder on the iPod. Empty uses `Music` on the iPod's drive |
| `check disk` | `no` | `yes` checks the iPod's disk, read only, at the end of Update iPod (see [The disk check](#the-disk-check)). Can take 10 minutes or more on a full iPod |
| `banners` | `yes` | `no` leaves out the pictures at the top of the pages and writes the text only |

### What the pages show

| Setting | Default | What it does |
| --- | --- | --- |
| `album pages` | `basic` | How much of each album's Wikipedia article its page has. `basic`: the introduction, the first paragraph of the critical reception and the review scores. `full` adds Background, Recording, Composition, Title and artwork, the whole Critical reception and Legacy, each under its own heading |
| `bio pages` | `basic` | The same for artists' Bio pages. `full` adds Early life, Musical style and Legacy |
| `artists own albums included in other appearances and mentioned in` | `no` | `yes` lists the artist's own albums, and their band's, in a person's Other Appearances and in a Bio's Mentioned In. `no` lists only other artists' albums |
| `recorded at` | `no` | `yes` adds where each album was recorded to its Credits page ("Recorded at Electric Lady Studios, New York, 1970"), from MusicBrainz. **The first run after switching it on takes longer:** every album you already have is looked up once more, about a second each (around 7 minutes for 400 albums). After that, only new albums are, at no extra cost |
| `cover originals` | `no` | `yes` says who first recorded a song a track covers, and when ("A cover of Bob Dylan's "Maggie's Farm" (1965)."). **The first run after switching it on takes longer:** each cover song in your library is looked up once, about a second each, which can add several minutes to a big library's run. After that, only new covers are. With `no`, a cover still says who wrote the song |

### How often to look again

| Setting | Default | What it does |
| --- | --- | --- |
| `recheck missing days` | `30` | Days before artists, albums and people nothing was found for are looked up again. `0` never |
| `bio recheck days` | `365` | Days before an artist's bio is checked again. `0` never. Artists who have died and bands that have split are never rechecked, and a bio is replaced only if it has really changed |
| `notes recheck days` | `365` | Days before an album's notes are checked again. `0` never |

### Keys

Without any keys the program works, using Wikipedia, Wikidata, MusicBrainz,
Deezer, TheAudioDB and your music files' own tags. Each key is free, takes a
few minutes to get, and adds a source that fills many of the gaps those
leave. Discogs is worth adding for almost any library; DeepL if you have
music by artists who don't work in English.

**Last.fm isn't used.** From 1 December 2026 a Last.fm API key works only
with a paid Last.fm Pro subscription, so the program no longer asks Last.fm
for anything, and a `lastfm key` setting is ignored. Notes and bios saved from
Last.fm on earlier runs stay on their pages.

| Setting | What it adds | Where to get one |
| --- | --- | --- |
| `discogs token` | **The biggest difference to Credits pages.** Discogs often lists who played, produced, engineered and wrote an album in more detail than MusicBrainz, and each album's credits come from whichever covers more of it. Also helps identify albums MusicBrainz can't pin down, adds artist photos, and adds bios and photos of the key people (on one 390-album library, half the key people's photos found came from Discogs) | Sign in at [discogs.com](https://www.discogs.com), then **Settings > Developers > Generate new token** |
| `deepl key` | **Translation.** Bios, album notes and track notes for artists who don't work in English come from their own language's Wikipedia, translated, where there's no English article. Only text that isn't English is sent; 500,000 characters a month free, far more than a library needs | [deepl.com/pro-api](https://www.deepl.com/pro-api): the free plan |

A key can go in the settings file, but it's better in a file of its own
beside it, **`Notes Wiki keys.txt`**, written the same way, one a line:

```
discogs token = abcdef123456
deepl key = 12345678-abcd-...:fx
```

That file is never uploaded, an update never replaces it, and a key there
wins over one in the settings file. What was missing before is looked up
again with the new source after `recheck missing days`.

### Updating this program

See [CHANGELOG.md](CHANGELOG.md) for what each update changes. Then download
the ZIP again and extract it over the old folder, or, if you cloned it with
git, run `git pull` in it. Extracting a ZIP replaces `Notes Wiki settings.txt`,
so note any setting you changed first and set it again (`git pull` keeps your
changes to it). Your keys file and everything already looked up are kept.

## Running the notes wiki on its own

`Update iPod.bat` runs this for you. To run only the wiki:

```powershell
python notes_wiki.py
```

While it waits, one line, rewritten in place, says what's being looked
up, why it's waiting, which try comes next and in how long, counting
down: "Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 3 of
6 in 7 s". When a source gives up on something, a line says so and stays,
and the item is asked for again next run; "MusicBrainz answering again"
follows when it does. Written to a file instead of a window, each problem
is a warning line, once a minute at most. The run ends by saying how many requests
went to each source, names anything a source didn't answer, and lists
the pages and banners it wrote, new or
changed, in `Pages changed.txt`; on a run where nothing changed, nothing
is written to the iPod. Run on its own, it keeps its full log in
`Update iPod log.txt` too.

| Option | Does |
| --- | --- |
| `--offline` | Writes the pages from what earlier runs saved, asking nothing online |
| `--dry-run` | Says what it would write, and writes nothing |
| `--out FOLDER` | Writes `Notes` into that folder instead of onto the iPod |
| `--no-banners` | Text only, no pictures |
| `--music FOLDER` | The music folder, if not the one in the settings file |

## What it writes

Everything goes in `/Notes` on the iPod:

| File | Page |
| --- | --- |
| `People/<Artist>.md` and `.jpg` | An artist's Bio: their bio, members, studio albums (yours always among them, linked), other albums you have, albums they're credited on, pages that mention them (not their own albums') |
| `People/<Name>.md` and `.jpg` | A key person: a producer, engineer, session player and so on, with the albums of yours they worked on. Their photo comes from their Wikidata picture, else Discogs, always by their own ID, never by name |
| `Albums/<Artist> - <Album>.md` and `.jpg` | The album: its facts with its highest UK and US chart places and certification, a strip of links to its other pages, its notes, critics' scores, key people and tracks with their play counts |
| `Albums/<Artist> - <Album> - Credits.md` | Everyone credited, by group, each with their roles small and dim in brackets, and where it was recorded (with `recorded at = yes`) |
| `Albums/<Artist> - <Album> - Other Appearances.md` | The people on it who are on other albums of yours: by default other artists' albums only, not their own or their band's |
| `Albums/<Artist> - <Album> - Tracks.md` | Notes on its tracks, one section each; a cover says whose song it is |
| `.notes-wiki` | Tells the player a program wrote the wiki |

An album's pages start with a strip of links in small text, **Bio ·
Album · Tracks · Credits** (only those that exist; the one you're on is
dimmed): below the facts on the album page, at the top of the others.
Credits always go at the foot of a page: the text's source, then the
photo's.

**Track notes** come from each song's Wikipedia article. Where the album's
Wikidata entry doesn't lead to one, the song is looked for by its title and
the album's artist (songs only, never an album of the same name), and its
article must pass the same checks; with a DeepL key, a song with no usable
English article then tries its article in the artist's language, else in ten
others, translated (never in place of an English one). Every
track found that way, and every Last.fm write-up left from earlier runs with
the reason, is
listed in `Tracks by title.txt` after each run. A write-up that turns out
to be the album's own article (a song's title that redirects to its album)
is left out, except on a single.

**Roles** read as the credit gives them, less a note that only repeats the
role: "Drums (drum set)" is Drums, "Songwriter (Writer)" is Writer, and a
band credited as itself is Band.

**Covers**: a track MusicBrainz marks as a cover opens its notes with whose
song it is. With `cover originals = yes`, the song's first recording ("A
cover of Bob Dylan's "Maggie's Farm" (1965).", one request a song, once);
otherwise its writers, from what's saved.

A key person gets a page when they're key on two or more of your albums,
or when a proper bio is found for them; everyone else stays plain text.
Two people of one name are told apart by a code after the name in the
file, `John Smith (a1b2c3d4).md`, which the player doesn't show.

**Banners** are cut around the faces in an artist's or person's photo; an
album cover is cut around a face only when the search is sure of it, else
across its middle.

**Names:** an artist named only in symbols (・・・・・・・・・) gets pages
like any other. A name made only of full stops can't be a file name:
tag it as the artist writes it.

**Pages you edit are kept.** A page or banner is replaced only while it is
still the one this program last wrote. Nothing is ever deleted: a page for
an album you've since taken off, or retagged, stays until you delete it.

**Pages of your own** go beside the music, not in `/Notes`: with
`.notes-wiki` there, the player finds pages in `/Notes` only by the links
this program writes. See the PodBox notes guide.

## Saved data

Everything looked up is saved on your PC in `%APPDATA%\RockboxArtistArt`,
so it's never asked for twice: a later run looks up only what's new, and
things due a recheck. Each track's tags are kept there too (`tags.json`),
so a run reads only the music files that are new or changed since the last
one. Deleting the folder only means the next run looks everything up again.

## Other tools

| File | What it does |
| --- | --- |
| `tools/check_banners.py` | Checks every banner in `G:\Notes` is one the player draws straight from the file (320 x 132, baseline JPEG, the page's exact name). Reads only |
| `tools/why_track.py` | Why tracks' notes came from Last.fm rather than Wikipedia, and what a title search would find. Reads only |
| `tools/why_photo.py` | Why people pages have no photo, by cause, and what each photo source would give. Reads only |
| `tools/sim_wiki.py` | A wiki for the PodBox simulator, from its test disk, made by this program's own page writer |
| `tools/sample_wiki.py` | The hand-written sample wiki the viewer was first tested with |
| `tools/big_wiki.py` | About 10,000 generated pages, for timing the viewer |

`DEVELOPING.md` is for changing the program.
