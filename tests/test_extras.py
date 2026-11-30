"""Recorded at, and covers' originals (Joe, 30 Nov), from MusicBrainz's shapes."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

from wiki import extras as ex          # noqa: E402

ALBUM = {"artist": "Jimi Hendrix", "album": "Cry of Love",
         "tracks": [(1, 1, "Freedom"), (1, 2, "Drifting"), (1, 3, "Ezy Ryder"), (1, 4, "Night Bird Flying")]}
REC = {"mb": {"id": "rel1", "tracks": {"0": {"recording": "r0"}, "1": {"recording": "r1"},
                                       "2": {"recording": "r2"}, "3": {"recording": "r3"}}}}


def place(name, area, begin="", end="", kind="recorded at"):
    return {"target-type": "place", "type": kind, "begin": begin, "end": end,
            "place": {"name": name, "area": {"name": area}}}


def release(recs, top=()):
    return {"relations": list(top), "media": [{"tracks": [
        {"recording": {"id": f"r{i}", "relations": recs.get(i, [])}} for i in range(4)]}]}


class Recorded(unittest.TestCase):
    def setUp(self):
        self.store, self.saved = {}, ex.saved
        ex.saved = lambda kind, key: self.store.get((kind, key))

    def tearDown(self):
        ex.saved = self.saved

    def test_one_place_for_the_album(self):
        self.store[("mbplace", "rel1")] = release({}, [place("Electric Lady Studios", "New York", "1970-06")])
        self.assertEqual(ex.recorded(ALBUM, REC), "Recorded at Electric Lady Studios, New York, 1970")

    def test_places_by_track(self):
        self.store[("mbplace", "rel1")] = release({
            0: [place("Electric Lady Studios", "New York", "1970-06", "1970-08")],
            1: [place("Electric Lady Studios", "New York", "1970-07")],
            2: [place("Record Plant", "New York", "1969-12", "1970-01")],
            3: [place("Record Plant", "New York", "", ""), place("Olympic Studios", "London", "1969", "",
                                                                 kind="mixed at")]})
        self.assertEqual(ex.recorded(ALBUM, REC), "Recorded at Electric Lady Studios, New York (1–2); "
                                                  "Record Plant, New York (3–4), 1969–70")

    def test_nothing_saved(self):
        self.assertEqual(ex.recorded(ALBUM, REC), "")
        self.store[("mbplace", "rel1")] = release({})
        self.assertEqual(ex.recorded(ALBUM, REC), "")

    def test_an_area_only(self):
        self.store[("mbplace", "rel1")] = release({}, [{"target-type": "area", "type": "recorded in",
                                                        "area": {"name": "London"}, "begin": "1971"}])
        self.assertEqual(ex.recorded(ALBUM, REC), "Recorded in London, 1971")


class AskedWithAlbums(unittest.TestCase):
    def test_places_saved_beside_the_release(self):
        import ids
        inc, save = ids.LOOKUP_INC, ids.save_release
        got = {}
        ids.save_release = lambda kind, rid, data: got.__setitem__((kind, rid), data)
        try:
            ex.ask_with_albums()
            self.assertIn("place-rels", ids.LOOKUP_INC)
            ids.save_release("mbrel", "rel1", release({1: [place("Studio", "Town"), {"target-type": "artist"}]},
                                                      [{"target-type": "url"}]))
            kept = got[("mbplace", "rel1")]
            self.assertEqual(kept["relations"], [])
            self.assertEqual(kept["media"][0]["tracks"][1]["recording"]["relations"][0]["place"]["name"], "Studio")
            self.assertEqual(len(kept["media"][0]["tracks"][1]["recording"]["relations"]), 1)
        finally:
            ids.LOOKUP_INC, ids.save_release = inc, save


class Fetching(unittest.TestCase):
    def test_a_dead_musicbrainz_is_given_up_on(self):
        """Joe, 30 Nov: a MusicBrainz that isn't answering cost minutes a request."""
        import io
        from wiki import lookups, show
        calls = []
        once, saved, out = lookups.mb_once, ex.saved, show.OUT
        lookups.mb_once = lambda session, url, params, timeout=30: calls.append((url, timeout))
        ex.saved = lambda kind, key: None
        show.OUT = io.StringIO()
        try:
            lib = {f"A - {n}": {"artist": "A", "tracks": []} for n in range(10)}
            records = {k: {"mb": {"id": f"rel{n}"}} for n, k in enumerate(lib)}
            ex.fetch(lib, records, {}, None, 3)
            self.assertEqual(len(calls), 3)
            self.assertEqual(calls[0][1], ex.TIMEOUT)
            self.assertIn("MusicBrainz isn't answering", show.OUT.getvalue())
        finally:
            lookups.mb_once, ex.saved, show.OUT = once, saved, out


class Covers(unittest.TestCase):
    WORK = {"id": "w1", "title": "Maggie’s Farm", "relations": [
        {"target-type": "artist", "type": "composer", "artist": {"name": "Bob Dylan"}},
        {"target-type": "artist", "type": "lyricist", "artist": {"name": "Bob Dylan"}}]}

    def setUp(self):
        self.store, self.saved = {}, ex.saved
        ex.saved = lambda kind, key: self.store.get((kind, key))

    def tearDown(self):
        ex.saved = self.saved

    def rel(self):
        return release({2: [{"target-type": "work", "type": "performance", "attributes": ["cover"],
                             "work": self.WORK}]})

    def test_the_original(self):
        def perf(who, date, cover=False):
            return {"target-type": "recording", "type": "performance", "attributes": ["cover"] if cover else [],
                    "recording": {"first-release-date": date, "artist-credit": [{"name": who, "joinphrase": ""}]}}
        self.store[("mbwork", "w1")] = {"relations": [
            perf("Rage Against the Machine", "2000-12-05"), perf("Bob Dylan", "1965-03-22"),
            perf("Solomon Burke", "1964-01-01", cover=True)]}
        self.assertEqual(ex.cover_lines(ALBUM, REC, self.rel()),
                         {2: "A cover of Bob Dylan’s “Maggie’s Farm” (1965)."})

    def test_writers_when_the_song_isnt_saved(self):
        self.assertEqual(ex.cover_lines(ALBUM, REC, self.rel()),
                         {2: "A cover of “Maggie’s Farm”, written by Bob Dylan."})

    def test_traditional(self):
        work = {"id": "w2", "title": "Quisiera yo renegar", "relations": [
            {"target-type": "artist", "type": "composer", "artist": {"name": "[traditional]"}}]}
        self.assertEqual(ex.original(work), "A traditional song, “Quisiera yo renegar”.")

    def test_not_a_cover(self):
        rel = release({2: [{"target-type": "work", "type": "performance", "attributes": [], "work": self.WORK}]})
        self.assertEqual(ex.cover_lines(ALBUM, REC, rel), {})


if __name__ == "__main__":
    unittest.main()
