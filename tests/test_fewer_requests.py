"""9 Dec 2026: an artist asked about once for the bio and the credits; an album's
Wikidata link read from the release already saved; artist photos from Discogs,
by the Discogs IDs ids.py matched to the albums."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import art_fetch as af                # noqa: E402
import artist_bios as ab              # noqa: E402
import ids                            # noqa: E402
import liner_notes as ln              # noqa: E402


class Temp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = (ids.CACHE, ids.RELEASES, ab.mb_get, ln.ab.mb_get, ln.ab.wiki_get, ln.ab.wd_entities)
        ids.CACHE, ids.RELEASES = self.tmp / "ids", self.tmp / "releases"
        ids.CACHE.mkdir()
        self.asked = []

    def tearDown(self):
        ids.CACHE, ids.RELEASES, ab.mb_get, ln.ab.mb_get, ln.ab.wiki_get, ln.ab.wd_entities = self.old


class ArtistOnce(Temp):
    def fake(self, session, url, params=None):
        self.asked.append((url, (params or {}).get("inc")))
        return {"id": "a1", "name": "Radiohead", "relations": [], "tags": [{"name": "rock", "count": 3}]}

    def test_asked_once_then_shared(self):
        ab.mb_get = self.fake
        first = ab.mb_artist_record(None, "a1")
        again = ab.mb_artist_record(None, "a1")
        self.assertEqual(len(self.asked), 1)
        self.assertEqual(self.asked[0][1], ids.ARTIST_INC)
        self.assertEqual(first, again)
        # credits.py reads the same saved copy
        self.assertEqual(ids.saved_release("mbart", "a1")["tags"][0]["name"], "rock")

    def test_old_copy_without_tags_topped_up_once(self):
        ids.save_release("mbart", "a1", {"id": "a1", "relations": []})     # saved by credits.py before
        ab.mb_get = self.fake
        ab.mb_artist_record(None, "a1")
        ab.mb_artist_record(None, "a1")
        self.assertEqual(len(self.asked), 1)

    def test_no_tags_is_an_answer(self):
        ab.mb_get = lambda s, u, p=None: self.asked.append(u) or {"id": "a2", "relations": []}
        ab.mb_artist_record(None, "a2")
        ab.mb_artist_record(None, "a2")
        self.assertEqual(len(self.asked), 1)


class AlbumLink(Temp):
    class R:
        ok = True
        def json(self):
            return {"query": {"search": []}}              # Wikidata doesn't know the group

    def test_saved_release_group_links_used(self):
        ln.ab.wiki_get = lambda *a, **k: self.R()
        ln.ab.mb_get = lambda *a, **k: self.asked.append(a) or {}
        ln.ab.wd_entities = lambda ids_, *a, **k: self.asked.append(("wd", tuple(ids_))) or {}
        rg = {"id": "g1", "relations": [{"type": "wikidata", "url": {"resource": "https://www.wikidata.org/wiki/Q42"}}]}
        ln.rg_item(rg, None, {"orig_year": "", "tag_year": "", "tracks": 10})
        self.assertEqual(self.asked, [("wd", ("Q42",))])     # MusicBrainz not asked

    def test_group_found_by_name_still_asks(self):
        ln.ab.wiki_get = lambda *a, **k: self.R()
        ln.ab.mb_get = lambda *a, **k: self.asked.append("mb") or {}
        ln.rg_item({"id": "g1"}, None, {"orig_year": "", "tag_year": "", "tracks": 10})
        self.assertEqual(self.asked, ["mb"])


class DiscogsPhotos(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = (af.get_config_path, af.http_get, af._DISCOGS_IDS, os.environ.get("DISCOGS_TOKEN"))
        af.get_config_path = lambda: self.tmp / "creds.json"
        af._DISCOGS_IDS = None
        os.environ["DISCOGS_TOKEN"] = "tok"
        (self.tmp / "ids").mkdir()
        for name, rec in {
            "a": {"key": "Love - Forever Changes", "discogs": {"artists": [{"id": 77, "name": "Love (2)"}]}},
            "b": {"key": "Love - Da Capo", "discogs": {"artists": [{"id": 77, "name": "Love (2)"}]}},
            "c": {"key": "Various - Nuggets", "discogs": {"artists": [{"id": 194, "name": "Various"}]}},
        }.items():
            (self.tmp / "ids" / f"{name}.json").write_text(json.dumps(rec), encoding="utf-8")

    def tearDown(self):
        af.get_config_path, af.http_get, af._DISCOGS_IDS, tok = self.old
        if tok is None:
            os.environ.pop("DISCOGS_TOKEN", None)
        else:
            os.environ["DISCOGS_TOKEN"] = tok

    def test_by_id_from_your_albums(self):
        self.assertEqual(af.discogs_artist_ids("Love"), [77])
        self.assertEqual(af.discogs_artist_ids("Various"), [])

    def test_candidates(self):
        asked = []

        class R:
            status_code = 200
            def raise_for_status(self): pass
            def json(self):
                return {"name": "Love (2)", "images": [
                    {"type": "secondary", "uri": "https://i.discogs.com/b.jpg", "width": 600, "height": 400},
                    {"type": "primary", "uri": "https://i.discogs.com/a.jpg", "width": 600, "height": 600}]}

        af.http_get = lambda s, url, **k: asked.append((url, k.get("headers"))) or R()
        limiter = type("L", (), {"wait": lambda self, s: None})()
        got = af.lookup_discogs_artist_candidates("Love", None, limiter)
        self.assertEqual(asked, [("https://api.discogs.com/artists/77", {"Authorization": "Discogs token=tok"})])
        self.assertEqual([c.source for c in got], ["discogs", "discogs"])
        self.assertEqual(max(got, key=lambda c: c.source_score).image_url, "https://i.discogs.com/a.jpg")

    def test_no_token_asks_nothing(self):
        real = af.discogs_token
        af.discogs_token = lambda: ""
        try:
            self.assertEqual(af.lookup_discogs_artist_candidates("Love", None, None), [])
        finally:
            af.discogs_token = real

if __name__ == "__main__":
    unittest.main()
