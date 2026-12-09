"""The end-of-run line when MusicBrainz was switched off says what was done
instead (Joe, 9 Dec 2026: it read as if those albums got nothing)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import artist_bios as ab              # noqa: E402
import ids                            # noqa: E402
import notes_wiki                     # noqa: E402


class SwitchLine(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = (ids.CACHE, set(ids.MB_MISSED))
        ids.CACHE = self.tmp
        ids.MB_MISSED.clear()
        self.sw = ab.MBSwitch(say=lambda t: None, clock=lambda: 0)
        self.sw.times_off, self.sw.refused = 1, 19
        self.lib = {}
        for key, discogs in (("Soundgarden - Badmotorfinger", {"id": 1}), ("Soundgarden - Superunknown", {"id": 2}),
                             ("Nobody - Nothing", None)):
            self.lib[key] = {"artist": key.split(" - ")[0], "album": key.split(" - ")[1]}
            (self.tmp / f"{ab.safe_name(key)}.json").write_text(json.dumps({"key": key, "discogs": discogs}))

    def tearDown(self):
        ids.CACHE = self.old[0]
        ids.MB_MISSED.clear()
        ids.MB_MISSED.update(self.old[1])

    def test_all_from_discogs(self):
        ids.MB_MISSED.update({"Soundgarden - Badmotorfinger", "Soundgarden - Superunknown"})
        line = notes_wiki.mb_switch_line(self.sw, self.lib)
        self.assertIn("switched off 1 time (19 requests not made)", line)
        self.assertIn("2 albums identified from Discogs instead", line)
        self.assertIn("checked with MusicBrainz again next run", line)

    def test_some_not_identified(self):
        ids.MB_MISSED.update({"Soundgarden - Badmotorfinger", "Nobody - Nothing"})
        line = notes_wiki.mb_switch_line(self.sw, self.lib)
        self.assertIn("2 albums done without it: 1 identified from Discogs instead, 1 not identified this run", line)


if __name__ == "__main__":
    unittest.main()
