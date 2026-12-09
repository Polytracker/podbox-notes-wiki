"""Last.fm dropped (8 Dec 2026: its API needs a paid Pro subscription): never
asked, and notes saved from it on earlier runs kept."""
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

import art_fetch as af                # noqa: E402
import artist_bios as ab              # noqa: E402
import ids                            # noqa: E402
import track_notes as tn              # noqa: E402


LASTFM = {"paras": ["Airbag is the opening track on Radiohead's OK Computer. " + "x" * 200, "From Last.fm"],
          "source": "last.fm", "why": "", "article": ""}


class SavedKey(unittest.TestCase):
    def test_a_saved_key_is_never_read(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "creds.json"
            path.write_text(json.dumps({"lastfm_api_key": "abc", "lastfm_api_secret": "s",
                                        "fanart_api_key": "f"}), encoding="utf-8")
            old = af.get_config_path
            af.get_config_path = lambda: path
            try:
                creds = af.load_credentials()
            finally:
                af.get_config_path = old
        self.assertFalse(creds.has_lastfm)
        self.assertEqual(creds.fanart_api_key, "f")


class TrackNotesKept(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = {n: getattr(tn, n) for n in ("CACHE", "album_songs", "song_items", "match_tracks",
                                                   "wiki_summaries", "artist_ids", "HERE")}
        self.ids = (ids.library, ids.CACHE)
        self.page_on, self.creds = ab.ipod_page_on, ab.af.load_credentials
        tn.CACHE, tn.HERE = self.tmp / "tracks", self.tmp
        (tn.CACHE / "albums").mkdir(parents=True)
        ids.CACHE = self.tmp / "ids"
        ids.CACHE.mkdir()
        self.asked = []
        tn.album_songs = lambda q, s: self.asked.append(q) or {}
        tn.song_items = lambda songs, s: {}
        tn.match_tracks = lambda tracks, songs: {}
        tn.wiki_summaries = lambda titles, s: {}
        tn.artist_ids = lambda artist: {}
        ab.ipod_page_on = lambda ipod, page: True
        ab.af.load_credentials = af.load_credentials
        albums = {}
        for key, q in (("Radiohead - OK Computer", "Q1"), ("Radiohead - Airbag", None)):
            albums[key] = {"artist": "Radiohead", "album": key.split(" - ")[1],
                           "tracks": [(1, 1, "Airbag")]}
            (ids.CACHE / f"{ab.safe_name(key)}.json").write_text(
                json.dumps({"key": key, "mb": {"wikidata": q} if q else {}}), encoding="utf-8")
            # saved on an earlier run, with Last.fm, long enough ago to be checked again
            (tn.CACHE / "albums" / f"{ab.safe_name(key)}.json").write_text(json.dumps(
                {"wikidata": q, "version": tn.VERSION, "checked": int(time.time()) - 400 * 86400,
                 "lastfm": True, "translated": False, "tracks": {"0": LASTFM}}), encoding="utf-8")
        ids.library = lambda: {"albums": albums}

    def tearDown(self):
        for n, v in self.saved.items():
            setattr(tn, n, v)
        ids.library, ids.CACHE = self.ids
        ab.ipod_page_on, ab.af.load_credentials = self.page_on, self.creds

    def test_saved_lastfm_notes_stay(self):
        out = self.tmp / "ipod"
        with redirect_stdout(io.StringIO()) as said:
            self.assertEqual(tn.main([str(self.tmp / "Music"), "--ipod", str(out), "--deepl-key", ""]), 0)
        self.assertEqual(self.asked, ["Q1"])                  # the Wikidata album checked again
        self.assertNotIn("Last.fm", said.getvalue().split("\n")[0])
        for key in ("Radiohead - OK Computer", "Radiohead - Airbag"):
            seen = json.loads((tn.CACHE / "albums" / f"{ab.safe_name(key)}.json").read_text(encoding="utf-8"))
            self.assertEqual(seen["tracks"]["0"]["source"], "last.fm", key)
        self.assertIn("1 last.fm", said.getvalue())               # one page, written from one album
        self.assertEqual(len(list((out / "Artwork" / "Tracks").glob("*.txt"))), 1)   # same title, one page


if __name__ == "__main__":
    unittest.main()
