"""A Track or Notes file shared by two albums is written once a run, always
from the same album (9 Dec 2026: 13 files were rewritten every run)."""
import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import artist_bios as ab              # noqa: E402
import ids                            # noqa: E402
import liner_notes as ln              # noqa: E402
import track_notes as tn              # noqa: E402


NOTES = {"paras": ["Yesterday is a song by the Beatles. " + "x" * 300, "# From Wikipedia"],
         "source": "wikipedia", "why": "", "article": "Yesterday (Beatles song)"}
ALBUMS = (("The Beatles - 1962–1966", "rel-comp", "1973-04-02", ["Compilation"], 26),
          ("The Beatles - Help!", "rel-help", "1965-08-06", ["Soundtrack"], 14))


class TrackFileOnce(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = {n: getattr(tn, n) for n in ("CACHE", "HERE")}
        self.ids = (ids.library, ids.CACHE, ids.RELEASES)
        self.page_on = ab.ipod_page_on
        tn.CACHE, tn.HERE = self.tmp / "tracks", self.tmp
        (tn.CACHE / "albums").mkdir(parents=True)
        ids.CACHE, ids.RELEASES = self.tmp / "ids", self.tmp / "ids" / "releases"
        ids.CACHE.mkdir()
        ab.ipod_page_on = lambda ipod, page: True
        albums = {}
        for n, (key, rid, date, kinds, count) in enumerate(ALBUMS):
            tracks = [(1, i + 1, f"Song {i}") for i in range(count)]
            tracks[n] = (1, n + 1, "Yesterday")
            albums[key] = {"artist": "The Beatles", "album": key.split(" - ")[1], "tracks": tracks}
            (ids.CACHE / f"{ab.safe_name(key)}.json").write_text(
                json.dumps({"key": key, "mb": {"id": rid, "wikidata": f"Q{n}"}}), encoding="utf-8")
            ids.save_release("mbrel", rid, {"release-group": {
                "primary-type": "Album", "secondary-types": kinds, "first-release-date": date}})
            (tn.CACHE / "albums" / f"{ab.safe_name(key)}.json").write_text(json.dumps(
                {"wikidata": f"Q{n}", "version": tn.VERSION, "checked": int(time.time()),
                 "lastfm": False, "translated": False, "tracks": {str(n): NOTES}}), encoding="utf-8")
        ids.library = lambda: {"albums": albums}

    def tearDown(self):
        for n, v in self.saved.items():
            setattr(tn, n, v)
        ids.library, ids.CACHE, ids.RELEASES = self.ids
        ab.ipod_page_on = self.page_on

    def run_once(self, out):
        with redirect_stdout(io.StringIO()) as said:
            self.assertEqual(tn.main([str(self.tmp / "Music"), "--ipod", str(out), "--deepl-key", ""]), 0)
        return said.getvalue()

    def test_written_once_from_the_first_released_album(self):
        out = self.tmp / "ipod"
        said = self.run_once(out)
        self.assertIn("written or updated: 1,", said)
        page = (out / "Artwork" / "Tracks" / "The Beatles - Yesterday.txt").read_text(encoding="utf-8")
        self.assertIn("Track 2 · Help!", page)
        said = self.run_once(out)                       # the next run leaves it alone
        self.assertIn("written or updated: 0, unchanged: 1,", said)


class NotesFileOnce(unittest.TestCase):
    def test_the_folder_with_most_tracks(self):
        key = "Muse - Hullabaloo Soundtrack (Eastwest Release)"
        stray = ("Muse", "2002 - Hullabaloo Soundtrack", {"tracks": 1}, key)
        album = ("Muse", "2002 - Hullabaloo Soundtrack (Eastwest Release)", {"tracks": 20}, key)
        other = ("Muse", "1999 - Showbiz", {"tracks": 12}, "Muse - Showbiz")
        self.assertEqual(ln.one_folder_per_album([stray, album, other]), [album, other])
        self.assertEqual(ln.one_folder_per_album([album, stray]), [album])
        level = ("Muse", "2002 - Copy", {"tracks": 20}, key)
        self.assertEqual(ln.one_folder_per_album([album, level]), [album])


if __name__ == "__main__":
    unittest.main()
