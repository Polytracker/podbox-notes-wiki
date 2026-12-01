# iPod Liner Notes: the notes wiki

Writes a whole wiki of Markdown pages for the PodBox **Liner Notes and
Biographies** viewer: a page for every artist and album in your library,
its credits, its tracks' notes and the key people who made it, linked to
one another. Without it the viewer shows only the pages you write by hand.

It also finds a photo for every artist and updates the iPod's database and
art cache, so one download does everything. Its lookups and the photo
scripts are copied from
[ipod-liner-notes-old](https://github.com/Polytracker/ipod-liner-notes-old)
(`liner/`), which you don't need.

The viewer side is on the `notes-wiki` branch of
[Polytracker/podbox](https://github.com/Polytracker/podbox/tree/notes-wiki):
the wiki needs that build. What that build adds to the PodBox developer's viewer, and why, is in
[docs/notes-for-podbox-developer.md](docs/notes-for-podbox-developer.md).

## Setting it up

Once, on any Windows PC:

1. **Python 3.10 or later**, from [python.org](https://www.python.org/downloads/).
   On the installer's first screen, tick **Add python.exe to PATH**.
2. **This program.** On this page, **Code > Download ZIP**, then extract it
   somewhere to keep, such as `Documents\iPod Liner Notes Wiki`.
3. **Keys** (optional): each adds a source. See **Settings** below.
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
   skipped when nothing on the iPod has changed since they last ran;
5. with `check disk = yes` in the settings, checks the iPod's disk, read
   only, last of all (see below);
6. ends with a line for each part, and waits for a key.

Artists without a photo are listed in `liner\Artists using album cover.txt`
and `liner\Artists without photos.txt`. To use your own picture for an
artist, save a square JPEG as `folder.jpg` in the artist's folder on the
iPod; it's never replaced.

The disk check finds damage Windows doesn't always warn about, such as
files sharing space. It's off by default: on a full iPod it can take 10
minutes or more. Windows says "Access is denied" and that the volume is in
use: that only means it can't lock the iPod, and it reads it anyway. If it
finds errors, the summary says how to repair the disk; repair it before
writing anything else to the iPod.

If you used the separate iPod Liner Notes tool before, the first run
brings across which artists show an album cover and its disk check
setting, from a folder beside this one. Nothing in that folder is
changed, and it isn't needed after that.

Then eject the iPod in File Explorer before unplugging it.

**The first run can take a few hours**, depending on the size of your
library: every album, artist and person is looked up, and it says so when it
starts. Stop it whenever you like (close the window or press Ctrl+C) and run
it again: it carries on where it left off. After that, a run with nothing new
takes well under a minute (longer with the disk check on); new music takes a few
seconds an album.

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
is written to the iPod.

| Option | Does |
| --- | --- |
| `--offline` | Writes the pages from what earlier runs saved, asking nothing online |
| `--dry-run` | Says what it would write, and writes nothing |
| `--out FOLDER` | Writes `Notes` into that folder instead of onto the iPod |
| `--no-banners` | Text only, no pictures |
| `--music FOLDER` | The music folder, if not the one in the settings file |

## Settings

Settings -- the iPod's drive (empty: found by itself), the disk check
(`check disk`: `no`, or `yes`), the music folder, how often to look again,
how much of each article the album and Bio pages take (`album pages` and
`bio pages`: `basic`, or `full` for the article's Background, Recording,
Composition, artwork, whole reception and Legacy sections; Early life,
Musical style and Legacy for a Bio), whether a person's Other Appearances
and a Bio's Mentioned In list the artist's own albums (`artists own albums
included in other appearances and mentioned in`: `no`, or `yes`), where
each album was recorded and who first recorded the songs it covers
(`recorded at` and `cover originals`: `no`, or `yes` for about a second
more per album and per cover song, once), and the
Last.fm, Discogs
and DeepL keys -- are in `Notes Wiki settings.txt`.
Each key adds a source; without them the program still runs, with
Wikipedia, MusicBrainz and your files' own tags. Put keys in a file of
their own beside it, `Notes Wiki keys.txt`, one a line as in the settings
file (`discogs token = ...`): git never uploads it and an update never
overwrites it.

**Updating this program:** download the ZIP again and extract it over the
old folder. That replaces `Notes Wiki settings.txt`, so note any setting
you changed first and set it again; the keys file and everything saved
(below) are kept.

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
others, translated (never in place of an English one); Last.fm is only asked
after that. Every
track found that way, and every Last.fm write-up left with the reason, is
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

The lookups save what they find in `%APPDATA%\RockboxArtistArt`, the same
folder ipod-liner-notes-old used, so anything it already looked up is not
asked for again. The Last.fm key in the settings finds photos too, and is
saved there for them. This project's own lookups are in its `notes wiki`
folder there. Each track's tags are kept there too (`tags.json`), so a run
reads only the files that are new or changed since the last one.

## Other tools

| File | What it does |
| --- | --- |
| `tools/check_banners.py` | Checks every banner in `G:\Notes` is one the player draws straight from the file (320 x 132, baseline JPEG, the page's exact name). Reads only |
| `tools/why_track.py` | Why tracks' notes came from Last.fm rather than Wikipedia, and what a title search would find. Reads only |
| `tools/why_photo.py` | Why people pages have no photo, by cause, and what each photo source would give. Reads only |
| `tools/wiki_count.py` | Counts how many pages your library would get, from what ipod-liner-notes has saved. Runs from the ipod-liner-notes folder |
| `tools/sim_wiki.py` | A wiki for the PodBox simulator, from its test disk, made by this program's own page writer |
| `tools/sample_wiki.py` | The hand-written sample wiki the viewer was first tested with |
| `tools/big_wiki.py` | About 10,000 generated pages, for timing the viewer |

`DEVELOPING.md` is for changing the program.
