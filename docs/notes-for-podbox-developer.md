# Notes wiki: what I've built on your Liner Notes viewer

From Polytracker (Joe). This is a write-up of the work I've done on your Liner Notes and Biographies viewer: what it adds, why I added each part, and which parts I think are worth taking into PodBox.

## Summary

Your viewer is very good for browsing hand-written pages. I wanted a **whole wiki generated from the web** for my library: a page for every artist and album, credits, notes on every track, and pages for the key people who made the records, all linked to each other. To get there I built two things:

1. **A PC scraper**, [Polytracker/podbox-notes-wiki](https://github.com/Polytracker/podbox-notes-wiki) (this repository). On my library of 389 albums it writes about 2,600 pages and 1,380 banners.
2. **Changes to your viewer**, on the [`notes-wiki`](https://github.com/Polytracker/podbox/tree/notes-wiki) branch of my fork (`99e52cd8`). They're things a generated wiki needs that the viewer couldn't yet do, plus what came out of two rounds of testing on my 6G.

Where I could, a change is a **setting that defaults to your current behaviour**, or **only takes effect when a page uses the new mark**. The changes that alter the viewer for everyone are marked **Yes** in the tables below, so you can judge each one.

**Status:** the branch is built on your `master` of 22 Nov (`17aa7e9be5`) and has been running on my iPod since 23 Nov, with the latest build made on 3 Dec. Before opening anything I'll move it onto your latest `master` as a fresh branch. That drops my versions of the things you've since done yourself (section 4), and I'll open the rest as separate pull requests in the order suggested at the end.

### The buttons, as I use them

This is how the viewer works on my iPod, with the settings in 3b set the way I use them. Where a button depends on a setting, the last column says which, and your behaviour stays that setting's default.

| Button | What it does on my iPod | Setting behind it (default: yours) |
| --- | --- | --- |
| **Wheel** | Moves between the links and track rows on the page, scrolling as it goes | None |
| **Select** | Plays the selected track; on a link, opens its page | None |
| **Long press Select** | The context menu for the selected link or track: play it, or go to it in the library | None |
| **Right** | Forward again to a page I went Back from, where I left it, like a browser's Forward. Nothing when there's none | None: a change from yours, where Right opens the selected link (3d) |
| **Left** | Back to the page before | None |
| **Right / Left held** | A screen of text on or back, like an e-reader's page turn | Page Turns: Hold Left-Right (default Off). Press Left-Right swaps them: a press turns the page, a hold goes back and forward |
| **Play** | Down to the next section heading | Play Button: Headings (default Play/Pause) |
| **Menu** | Up to the section heading before; at the top of the page, leaves the viewer | Play Button: Headings (default: Menu leaves) |
| **Long press Play** | Back to Now Playing | Long Press Play: Now Playing (default Nothing) |
| **Long press Menu** | The page's own menu: play it, go to it in the library, move its banner, or the viewer's settings | None |
| **Hold Play (shutdown)** | Holding Play on switches the iPod off, as everywhere in PodBox | None: unchanged |

And when I play a track from a page, the music starts and I stay where I was on the page (When Playing: Stay on Page; default Go to Now Playing).

---

## 1. Two ways of building a wiki

| | Your approach | My approach |
| --- | --- | --- |
| **Who does the work** | The PC tool writes short pages; the player fills in the rest from its indexes | The scraper writes everything; the player only reads files |
| **Links** | `[Name]`, matched to a page through the names index | `[Steve Gadd](<People/Steve Gadd>)`: every link names its file |
| **Lists** (tracks, mentions, guest appearances) | Worked out on the iPod: `{{tracks}}`, `{{mentions}}`, `{{albums\|guest=true}}` | Worked out on the PC and written into the page |
| **Finding pages** | The page index and the names index, which walk `/Notes` | **Pre-linked pages:** an empty `/Notes/.notes-wiki` marker means `/Notes` isn't walked or indexed, and a link's file is only opened when the link is followed |
| **What the pages can hold** | What the indexes can work out | Also what an index can't: who played what on which track, studio discographies, roles per album, where it was recorded |
| **Load on the iPod** | Grows with the wiki (index RAM, the walk after each sync, name lookups) | None for the wiki's pages, however big it gets |
| **Mixing in hand-written pages** | Yes, anywhere | Yes. Without the marker your viewer behaves exactly as now, and with it, hand-written pages go beside the music |

The two can live in one viewer. Pre-linked pages only change anything when the marker file is there.

---

## 2. The PC tools: `fetch_pb notes` and podbox-notes-wiki

| | `fetch_pb notes` | podbox-notes-wiki |
| --- | --- | --- |
| **Sources** | MusicBrainz, Wikidata, Wikipedia (any language) | Those, plus Discogs, Last.fm, DeepL translation, TheAudioDB and Wikimedia Commons |
| **Album page** | The article's opening and one section, plus personnel. The player fills in tracks, mentions and albums | The opening, or a Full setting with Background, Recording, Composition, artwork, the whole reception with critics' scores, and Legacy. A facts line with chart peaks and certification. Key People. A strip linking Bio · Album · Tracks · Credits |
| **Credits** | Personnel on the album page | Its own page, grouped into Musicians, Producers, Engineers and Songwriters, with roles and track numbers, and optionally where it was recorded |
| **Other Appearances** | Left to the player (`{{albums\|guest=true}}`) | A page for each album listing who on it appears elsewhere in the library, and on what. The artist's own and band albums are left out by default |
| **Tracks** | With `--tracks`, a track's own article (roughly doubles the run time) | A write-up for each track: from the album's Wikidata, then by song title, in English or translated, then Last.fm. Cover songs say whose song it is. Long pages are split into Tracks 1–3 |
| **Artists** | Facts, the opening, members | The opening or Full sections, members with their years, studio albums with the ones you own linked, Also in Your Library, Mentioned In |
| **Key people** | With `--depth 1`, by role and how often they're credited | Pages for people credited as key on two albums or with a bio of their own. Worked On, with roles per album |
| **Banners** | None | 320×132 for every album, artist and key person, cropped around faces |
| **Pages you edit** | Never changed, and `--undo` removes its own | Never changed. No undo yet |
| **Later runs** | | About 15 seconds with nothing new: tags are read only from new or changed files, only what's new or due is looked up, unchanged pages aren't rewritten, and a list of what changed is written. While it waits on a source, one line counts down what it's waiting for and why |
| **Packaging** | One program for Windows and macOS, in your Tools release | Python, downloaded as a ZIP, Windows in practice. **Update iPod.bat** does a whole update in one window: it finds the iPod by itself (the drive with PodBox on it), writes the wiki, finds artist photos, then runs your `database_pb` and `artcache_pb`, which it skips when nothing on the iPod has changed. I can package it the same way as yours if you'd like to offer it |

---

## 3. Firmware changes

Grouped in the order I'd suggest opening them. "Default" says whether your viewer behaves differently out of the box. "Cost" is measured on, or estimated for, a 6G.

### 3a. Bug fixes in your code (no wiki needed)

| Change | What it does | Why I added it | Why it's worth taking | Default | Cost |
| --- | --- | --- | --- | --- | --- |
| **JPEG: four Huffman table slots** (`5a6b53f8`) | The decoder keeps four DC/AC table slots, as the JPEG standard allows, instead of two | Some covers and banners showed nothing at all. They were progressive JPEGs using tables 2 and 3 | It fixes any image of that kind anywhere in PodBox, not just in the wiki. Your latest `master` still has two slots | Yes, for the images that failed | Two more table slots in the decoder's work area. `jpeg_load.c`, +30 −22 |

### 3b. Viewer settings: your behaviour stays the default

| Setting | What it does | Why I added it | Why it's worth taking | Default | Cost |
| --- | --- | --- | --- | --- | --- |
| **Subheadings: Underlined / Bold** | Shows `##` headings bold at body size, without the underline | I wasn't a fan of the underlined subheadings, which come every few lines on long, sectioned pages (Full album pages, Tracks) | It's a lighter look for dense pages, and the reader chooses | Underlined (yours) | None |
| **Scroll Bar: Off / On** | A 3 px handle in the accent colour, with no track behind it, styled like Scrim's selection marker | On a long Tracks or Credits page there's no sense of how far down you are | It helps orientation on long pages, at almost no cost | Off (yours) | One rectangle per redraw |
| **Open From Now Playing At: Playing Track / Album Page** | Chooses where Liner Notes opens from Now Playing | From Now Playing I usually want the album's page from its top, not the playing track's place in it | It's a simple choice for the reader | Playing Track (yours) | None |
| **When Playing: Go to Now Playing / Stay on Page** | With Stay on Page, playing a track from a page starts it and keeps you where you were on the page | I'd play a track and keep reading its write-up, and Go to Now Playing pulled me out every time | Reading while listening is the main way the wiki gets used | Go to Now Playing (yours) | The page is rebuilt after each play (a few tenths of a second) |
| **Play Button: Play/Pause / Now Playing / Headings** | Now Playing: Play jumps to Now Playing from anywhere in the wiki, and Menu goes to the top of the page. Headings (what I use): Play moves to the next `##` heading and Menu back to the previous one, leaving the viewer from the top of the page | Everywhere else in PodBox, Play from a menu goes to Now Playing, and the wiki should behave the same. Headings came later: long pages needed a quicker way around than the wheel | It makes long pages (Tracks, Full album pages) usable on a click wheel | Play/Pause (yours) | None. A jump is one walk of the laid-out lines |
| **Long Press Play: Nothing / Pause / Now Playing** | What a long press of Play does on a page. Named like Now Playing's Long Press Play Action | A long press of Play was unused in the viewer. I use it to get back to Now Playing | It gives a spare button a use without taking anything away | Nothing (yours) | None. Hold Play (shutdown), holding on, still switches the iPod off |
| **Page Turns: Off / Hold Left-Right / Press Left-Right** | Left and Right turn a screen of text at a time. Each screen starts with the line the last one cut off, so no line is repeated or cut at the top, and the last screen may run past the text's end to start with a whole line. With Press Left-Right a press turns the page and a hold goes back and forward | Long pages read better a screen at a time than scrolled with the wheel, as on an e-reader | It makes long write-ups comfortable to read on a click wheel, using buttons the viewer left free when held | Off (yours) | One redraw per turn |
| **Background: Plain / Blurred / Blurred Darker** | The page's cover, blurred behind white text | It's the look from my own Liner Notes build, and matches Scrim's blurred backgrounds elsewhere on the player | It makes the wiki look part of Scrim rather than a plain text viewer | Plain (yours) | A 77 KB buffer, only while the viewer is open and the setting is on. One small blur per new picture |

All new settings are in all five places, and `check-settings-docs.sh` is silent. Their strings are in English only so far, so the other eleven languages fall back to English.

### 3c. Page format: what a generated wiki needs

| Change | What it does | Why I added it | Why it's worth taking | Default | Cost |
| --- | --- | --- | --- | --- | --- |
| **Labelled links** `[label](place)` | Shows the label and links to the page at that place under `/Notes`. Reads `<…>` and `%20` too, and a missing page falls back to `[Name]` matching | Credits spell names as printed, and two people can share a name. A link has to say which file it means while showing only the name | Any wiki, hand-written or generated, can link precisely. The `<…>` form also works in desktop Markdown readers. **The scraper's pages depend on it** | No: only pages that use it | None. A link to an exact place needs no search |
| **Small text** `<small>…</small>` and a theme `font small` | Draws text in a smaller theme font. Scrim's is 14 px Noto Sans | Sources, facts lines, track numbers and photo credits are lines a page needs but shouldn't shout. Wikipedia's licence needs the sources line on every page | It gives secondary text a proper place, and a theme without the font just draws it at normal size | No: only text in the tag | The font loads with the theme (within the 60 KB font buffer) |
| **Banners from the page's own `.jpg`** | A banner that's exactly 320×132 is decoded when the page opens, and the art cache's sweep skips it | Prepared banners take 84 KB each in the art cache, only 256 are kept, and a new one only shows from the second visit. With 1,370 banners most never showed | Banners show on the first visit with no art-cache copy, and the scraper already crops them to size around faces | Yes, but only for exact 320×132 JPEGs | One JPEG decode per page opened. It saves up to about 21 MB of art cache |
| **Notes icon** `{{tracks\|notes=2,5,7}}` | Puts ¶ after the named rows' titles, and the icon opens that track's write-up | Select on a track row plays it, as it should. The reader needs another way from the list to the notes | It makes the track list a way into the write-ups without changing what Select does | No: only lists that use `notes=` | None |
| **An album's other pages titled with its name** | A page whose front matter names its album (Tracks, Credits, Other Appearances) takes the album's name from the library for its title, plus the part from its file name | A file name can't hold every character an album's can: Axis: Bold as Love is saved as "Axis_ Bold As Love", and its Tracks page was titled that way | Titles read as the album does everywhere else on the player, whatever its file is called | Yes, only where the file name differs from the album's name | None: one copy when the page opens. `notes_source.c`, +11 |

### 3d. Reading the wiki: these change behaviour, each needs your yes

| Change | What it does | Why I added it | Why it's worth taking | Default | Cost |
| --- | --- | --- | --- | --- | --- |
| **Forward history** | Right goes forward again through the pages gone Back from, each where it was left, up to 8. Opening a link starts a new way forward, and Right then does nothing. Select alone opens links | Right opened the selected link, so after Back it looked like Forward, but only for one step, and only if the wheel hadn't moved | Left and Right become a true Back and Forward, as in a browser | **Yes**: Right no longer opens the selected link | About 2 KB of memory for the list |
| **Back history kept** | Leaving the viewer and coming back keeps the way back | Going to Now Playing and back lost my place in the wiki every time | It turns the wiki into something you can dip in and out of while listening | **Yes** | None |
| **Tracks landing** | A track with no section on its album page opens at its section on the album's other pages (e.g. Tracks) | The scraper keeps album pages short and puts write-ups on a Tracks page. Liner Notes from Now Playing should still land on the playing track | It works for any wiki that splits an album across pages | **Yes**, only where the album page has no section for the track | Reads the headings of the album's other pages when needed |
| **Tracks page opens at the playing track** | An album's other page, if its album is playing, opens at the playing track's heading. Back still returns to where you left it | Opening a long Tracks page at the top meant scrolling to find the song I was listening to | It puts the reader where they almost always want to be | **Yes** | One look-up of the playing file when the page is made |
| **A track opened lands at the top of the screen** | The track's heading becomes the first line, rather than appearing part way down | It's easier to see you've arrived, and more of the write-up shows | It tidies up the existing behaviour | **Yes** | None |
| **Playable track headings** | On an album's pages, a heading that names one of its tracks is a wheel stop, and Select plays the album from that track | On a Tracks page, the tracks with write-ups appeared as headings that couldn't be played. Every track should be playable from the page | Read-then-play becomes one action | **Yes**, on album pages | Nothing while reading. One pass over the album's tracks per heading when the page is made |
| **Now-playing note** | A small note beside the playing track, in the track list and at its heading | On a long Tracks page I wanted to see where the playing track was | It links the page to the music, like Now Playing's own marker | **Yes** | A path check twice a second, and a redraw only when the track changes |
| **Icon rows** | An album (◉) or track (♪) row's icon sits at the margin, every title starts in one column, and the playing ♪ takes the accent colour | Wrapped titles and icons were ragged in long lists | Lists read cleanly | **Yes**, for rows that start with an icon | None |
| **Wrapped track rows hang under the title** | A long title's second line starts where the title starts, past the number | Wrapped titles ran under the track number | It's the standard typographic fix for numbered lists | **Yes**, only `{{tracks}}` rows | None |
| **A tighter title gap** | 4 px between a page's title and its first line, down from 10 | The gap between title and facts line was too big | More text shows on a small screen | **Yes** | None |

### 3e. Pre-linked pages: a question first

| Change | What it does | Why I added it | Why it's worth taking | Default | Cost |
| --- | --- | --- | --- | --- | --- |
| **Pre-linked pages** (`/Notes/.notes-wiki`) | When the scraper's marker is there, `/Notes` isn't walked after a sync and its pages aren't indexed. Each page is opened from its file: a link by its address, an artist's or album's page by the file name made from the library's names, and an album's other pages as the files beside it. Back, the history and the page menu all work with these file pages | The scraper already writes every link to its file and names every file from the library. An index adds nothing for these pages, but costs RAM held from boot, a walk of every file after each sync, the names index reading every page, and a lookup per link | Your new index removes the old 2,048-page limit, which was my original reason. This is still zero cost for the wiki at any size, and pages can hold lists no index could build. Before you decide I'll measure your new index on my iPod with the full wiki (build time, RAM, page-open delay) so you have real numbers | No: only with the marker file | About 420 lines. It saves the index's RAM and walk for the whole wiki |

Does a second, file-based way of finding pages belong in your viewer? It's the largest change and the one I'd most like your view on. If you'd rather not, I'll keep it in my fork, and everything else here works with your index.

### 3f. Page layout written by the scraper (no firmware change)

These are visual changes made entirely in the pages the scraper writes, using marks your viewer already reads plus labelled links and small text from 3c. They need nothing more from the firmware, but they're a big part of what the wiki looks like, so they're listed here.

| Change | What it does | Why I added it | Why it's worth taking | Cost |
| --- | --- | --- | --- | --- |
| **The strip** | A line of links, **BIO · ALBUM · TRACKS · CREDITS**, in small capitals. It's the first line on an album's Tracks, Credits and Other Appearances pages, and sits just below the facts line on the album page. The page you're on shows in plain white, not as a link. Only pages that exist are listed, and it scrolls away with the page. Bio pages have none, because a Bio belongs to all of an artist's albums | A Tracks page had no way back to its album, and the album page had no way to its Credits. My own Liner Notes build had a strip like this, and it's the quickest way between an album's pages | One click between any of an album's pages, without the page menu. It's ordinary labelled links, so any tool could write it | Up to three more wheel stops at the top of a page, about 200 bytes a page |
| **Facts line** | Under the album title, in small text: the year, UK and US chart peaks, and the highest certification, e.g. `Released 1977 · No. 1 UK · No. 1 US · 14× Platinum US` | The key facts about an album at a glance, before the article starts | It's information people look for first, and it takes one small line | None |
| **Credits page** | People grouped under Musicians, Producers, Engineers and Songwriters. Roles are small and dim in brackets, with the tracks they played on. Notes that only repeat the role are left out ("Drums (drum set)"), and a band credited as itself is shown as Band. A line at the top says "N people appear elsewhere" and leads to Other Appearances | Raw credits are long and repetitive. Grouping them and dimming the roles makes the names stand out | It reads like a record's printed credits, not a database dump | None |
| **Other Appearances page** | For each person on the album who appears elsewhere in the library: their role there, and the albums, linked. The artist's own and their bands' albums are left out by default | It's the "who played on what" view a wiki should have, and the reason for working the lists out on the PC | It shows connections across the library that no single page shows | None on the iPod |
| **Tracks page** | One `##` heading per track (`## 4. Lovesong`) with its write-up. No contents line at the top, and no blank line under headings. Cover songs say whose song it is. Long pages split into Tracks 1–3 | The contents line listed only the tracks with write-ups, all on one line, so it read as a cut-short track list. The headings also give the playable headings and Play Button: Headings (3b, 3d) something to stop on | Clean, scannable pages that work with the wheel | None |
| **Album page track list** | `{{tracks\|show=plays}}`, so each row shows your own "6 plays", plus the ¶ notes icon on tracks with write-ups (3c) | Play counts make the list personal to the owner's library | It uses your viewer's own wording and options | None |
| **Album and artist icons** | ◉ before album rows and ♪ before track rows in the scraper's album and track lists. The firmware's icon rows (3d) line them up | It's easy to tell albums from tracks in mixed lists | Lists are easier to scan | None |
| **Artist and person pages** | Members with their years, Studio Albums with the ones you own linked, Also in Your Library, Mentioned In, and for key people Worked On with their roles per album | It ties the library together around people, not just albums | Most of the wiki's value is in these links | None |
| **Banners** | 320×132 for every album, artist and key person, cropped around a face when the face search is at least 80% sure, otherwise the middle band | A wide 320×132 banner cut from a square photo can easily lose the face. Cropping around it keeps people in frame | Pages look designed rather than auto-cropped | One JPEG decode per page opened (3c) |
| **Credits at the foot of the page** | Sources and photo credits, in small text, always as the last lines of a page | Wikipedia's licence and the photo sources need crediting, but the reader shouldn't have to read past them | Licences are met without cluttering the top of the page | None |

---

## 4. Things you've already done

| Mine | Yours | Outcome |
| --- | --- | --- |
| Page index sized to the pages, with no fixed limit | `d5bab21d64`: indexes sized to the library, up to 65,535 pages | Yours replaces mine |
| An album's other pages found by their names | Probably covered by the same rewrite | I'll check, and drop mine if so |
| One transfer at a time through the FAT bounce buffer | `1aaf6a5f33`, the same fix, per volume | Yours replaces mine |
| — | The 6G drive's 2 s transfer timeouts (upstream `7c05f36b9f`, `58fc3a45f4`), errors no longer passing as success with the sector cache following them (`cb45ec44cf`), and a FAT seek stopping at a link outside the volume (`aa7b6e08a5`) | Taken into my branch as they are, so they merge cleanly |

Those four disk fixes are worth a note from a real player. My 6G has an iFlash adapter with a 1 TB card (512-byte physical sectors). On your 22 Nov `master`, chkdsk found art-cache thumbnails (`.aat`) cross-linked or with invalid first clusters, and half-written `.new` thumbnails, after almost every session, with every eject done properly and no hard resets. The cut-off writes match the 0.1 s end-of-transfer wait running out under the art cache's steady writing, and the overflowing error code then made the filesystem take the failed write as done. With the four fixes, the checks after the art cache's next passes are clean; I'm checking after every sync for a couple of weeks to be sure.

---

## 5. Separate from the wiki

These are on my branch because I use them, but they'd be their own pull requests if you want them:

| Change | What it does | Default | Cost |
| --- | --- | --- | --- |
| **Blurred album art at boot** | With Dynamic Colours on, Scrim's blurred background appears from boot, made from the resume album's cached thumbnail, instead of a flat fill until something plays | Yes, with Dynamic Colours on | 32 KB until the first real cover loads, plus one blur at first paint |
| **Carousel: Blurred Art background and Smooth Edges** | The playing album's cover blurred behind the carousel, and the angled covers' top and bottom edges anti-aliased | Blurred Art: no (a setting). Smooth Edges: on at 2 px, with an upgrade-notes bullet | About 130 KB while open with Blurred Art. A few blended pixels per angled column. To be reworked onto your carousel clean-up (`d77a9b36a5`) |

---

## 6. Found in your code along the way

None of these is caused by my changes. Each could be an issue or a small pull request:

- **Simulator build:** `BUTTON_RC_RIGHT`, `BUTTON_RC_SELECT` and `BUTTON_RC_LEFT` are undefined there (`apps-ipod/games/arcade/shell_table.c`).
- **Desktop tools with mingw-w64 11:** its `time.h` defines `mktime` inline, which clashes with the tools' own stubs.
- **`artcache_pb`:** says "The database could not be read to the end" when it actually failed to write a thumbnail.
- **Capital J in Scrim's Noto Sans fonts** sits a pixel right of the other capitals. Its hook overhangs the left edge, and `convttf` shifts the whole glyph right to compensate.
- **A name made only of full stops** becomes an empty file name (`People/.md`) under the viewer's file-naming rules.
- **`font small`** only reaches a player when the theme is applied again, so an existing install draws small text at full size until then. Worth an upgrade note if you take it.

---

## 7. Suggested order of pull requests

1. **JPEG: four Huffman tables.** A bug fix that stands alone and applies cleanly.
2. **Viewer settings** (3b). Nothing changes unless a user turns them on.
3. **Page format** (3c): labelled links, small text, banners from the file.
4. **Reading the wiki** (3d). Each changes your default, so take or leave them one by one.
5. **Pre-linked pages** (3e), if you want it after seeing the numbers.
6. The scraper: as a second writer alongside `fetch_pb notes` that you can mention in the notes guide, or however you'd prefer.

Each pull request will build for both players, pass `check-settings-docs.sh`, have been checked in the 6G simulator, and have run on my 6G with the full wiki before I open it.
