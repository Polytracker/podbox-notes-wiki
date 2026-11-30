"""The 29 Nov points: roles, own albums, track write-ups, studio albums."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

from wiki import roles as rl          # noqa: E402
from wiki import titles               # noqa: E402
from wiki import lookups              # noqa: E402


class Roles(unittest.TestCase):
    def test_notes_that_repeat_the_role(self):
        """Found in Joe's library, 30 Nov: 18 kinds, 114 credits."""
        for before, after in [("Drums (drum set)", "Drums"), ("Additional drums (drum set)", "Additional drums"),
                              ("Songwriter (Writer)", "Writer"), ("Saxophone (Sax)", "Saxophone"),
                              ("Tape Op (Tape-operator)", "Tape Op"), ("Artwork (Art by)", "Artwork"),
                              ("Strings (Performed by)", "Strings"), ("Mixing (Mixing)", "Mixing"),
                              ("Hihat (Hi-Hats)", "Hihat"), ("Drums (drum set) programming [6]", "Drums programming [6]"), ("Bagpipes (Bag Pipes)", "Bagpipes"),
                              ("Songwriter (Writer) [1, 6]", "Writer [1, 6]")]:
            self.assertEqual(rl.clean(before), after, before)

    def test_notes_that_add_something_stay(self):
        for before, after in [("Engineer (Assistant)", "Engineer, Assistant"),
                              ("Synthesizer (Moog)", "Synthesizer, Moog"),
                              ("Vocals (Uncredited)", "Vocals, Uncredited"),
                              ("Electric Piano (Rhodes) [3]", "Electric Piano, Rhodes [3]")]:
            self.assertEqual(rl.clean(before), after, before)

    def test_a_band_naming_itself(self):
        """Joe, 30 Nov: "Band (Radiohead Are)" on a Radiohead album is just Band."""
        self.assertEqual(rl.clean("Band (Radiohead Are)", "Radiohead"), "Band")
        self.assertEqual(rl.clean("Performer (Death Cab For Cutie Is)", "Death Cab For Cutie"), "Performer")
        self.assertEqual(rl.clean("Band (The Section Quartet)", "Radiohead"), "Band, The Section Quartet")

    def test_shown(self):
        self.assertEqual(rl.shown("Songwriter (Writer) [1, 6]"), "<small>*(Writer \\[1, 6\\])*</small>")
        self.assertEqual(rl.shown(""), "")
        self.assertEqual(rl.text("Guitar, Keyboard, Background vocals"), "Guitar, Keyboard, Background vocals")


class TrackWriteUps(unittest.TestCase):
    ALBUM = ("OK Computer is the third studio album by the English rock band Radiohead, released on "
             "21 May 1997. With their producer, Nigel Godrich, Radiohead recorded most of OK Computer "
             "in their rehearsal space in Oxfordshire.")

    def test_the_albums_article_is_left_out(self):
        """Joe, 29 Nov: "Fitter Happier" redirects to OK Computer's article."""
        runs = titles._runs(self.ALBUM)
        self.assertTrue(titles.albums_own({"paras": [self.ALBUM, "# From Wikipedia"]}, runs))
        self.assertFalse(titles.albums_own({"paras": ["Fitter Happier is a song by Radiohead, a "
                                                       "computer voice reading a list of slogans."]}, runs))
        self.assertFalse(titles.albums_own({"paras": [self.ALBUM]}, set()))      # a single: kept


class StudioAlbums(unittest.TestCase):
    def test_missing(self):
        own = {"rg1": "causers of this", "rg2": "mahal"}
        self.assertEqual(lookups.missing([{"id": "rg2", "title": "MAHAL"}], own), 1)
        self.assertEqual(lookups.missing([{"id": "x", "title": "Causers of This"},
                                          {"id": "rg2", "title": "MAHAL"}], own), 0)


class GoneFromMusicBrainz(unittest.TestCase):
    """An artist ID MusicBrainz no longer has (404) is an answer with no
    albums, so its short list is marked checked, not asked every run."""
    class Session:
        def __init__(self, code):
            self.code = code

        def get(self, url, params=None, headers=None, timeout=None):
            reply = type("Reply", (), {})()
            reply.status_code = self.code
            reply.json = lambda: {"release-groups": [], "release-group-count": 0}
            return reply

    def setUp(self):
        lookups._mb_last[0] = 0.0
        self.gap, lookups.MB_GAP = lookups.MB_GAP, 0

    def tearDown(self):
        lookups.MB_GAP = self.gap

    def test_not_found_is_no_albums(self):
        self.assertEqual(lookups.mb_albums("gone", self.Session(404)), [])

    def test_busy_is_still_no_answer(self):
        self.assertIsNone(lookups.mb_albums("busy", self.Session(503)))


class SymbolNames(unittest.TestCase):
    """Joe, 30 Nov: ・・・・・・・・・ (dotstokyo) was skipped for its name."""
    def test_scanned(self):
        import tempfile
        from wiki import ab
        with tempfile.TemporaryDirectory() as t:
            music = Path(t)
            (music / "・・・・・・・・・" / "Blank").mkdir(parents=True)
            (music / "・・・・・・・・・" / "Blank" / "1. Ne.flac").write_bytes(b"")
            (music / "・・・" / "Empty").mkdir(parents=True)           # no music: still skipped
            names = ab.scan_library(music)
            self.assertEqual(list(names), ["・・・・・・・・・"])

    def test_keys(self):
        from wiki import ab
        import credits as cr
        import ids
        self.assertEqual(cr.fold("・・・・・・・・・"), "・・・・・・・・・")
        self.assertEqual(ids.fold("･･･"), "・・・")               # half-width dots too
        self.assertEqual(ab.norm("・・・・・・・・・"), "・・・・・・・・・")
        self.assertEqual(cr.fold("Radiohead"), "radiohead")
        self.assertEqual(cr.fold(""), "")


if __name__ == "__main__":
    unittest.main()
