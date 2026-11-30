"""What the run is waiting on (Joe, 30 Nov): a status line and warnings."""
import io
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import requests                       # noqa: E402
from wiki import show, watch          # noqa: E402


class Reply:
    def __init__(self, code, after=None):
        self.status_code, self.headers = code, {"Retry-After": after} if after else {}


class Watch(unittest.TestCase):
    def setUp(self):
        self.out, show.OUT = show.OUT, io.StringIO()
        watch._said.clear()
        watch._busy.clear()

    def tearDown(self):
        show.OUT = self.out

    def said(self):
        return show.OUT.getvalue()

    def test_sources(self):
        self.assertEqual(watch.source("https://musicbrainz.org/ws/2/release"), "MusicBrainz")
        self.assertEqual(watch.source("https://en.wikipedia.org/w/api.php"), "Wikipedia")
        self.assertEqual(watch.source("https://api.discogs.com/x"), "Discogs")
        self.assertEqual(watch.source("https://example.com/x"), "example.com")

    def test_timeout_warns_once_a_minute(self):
        def slow(self, method, url, **kw):
            raise requests.Timeout()
        get = watch._wrap(slow)
        for _ in range(3):
            with self.assertRaises(requests.Timeout):
                get(None, "GET", "https://musicbrainz.org/ws/2/x", timeout=20)
        self.assertEqual(self.said().count("MusicBrainz is slow: no answer after 20 s"), 1)

    def test_one_busy_reply_is_quiet(self):
        replies = iter([Reply(503), Reply(200), Reply(503), Reply(503, "8")])
        get = watch._wrap(lambda self, method, url, **kw: next(replies))
        get(None, "GET", "https://musicbrainz.org/a")
        get(None, "GET", "https://musicbrainz.org/a")
        self.assertEqual(self.said(), "")
        get(None, "GET", "https://musicbrainz.org/a")
        get(None, "GET", "https://musicbrainz.org/a")
        self.assertIn("MusicBrainz is busy (503): waiting for it, 8 s at a time", self.said())

    def test_waiting_shows_only_slow_requests(self):
        key = object()
        watch._open[key] = ("Last.fm", time.time())
        self.assertEqual(watch.waiting(), "")
        watch._open[key] = ("Last.fm", time.time() - 42)
        watch.doing[0] = "Identifying Points"
        try:
            self.assertEqual(watch.waiting(), "Identifying Points · waiting on Last.fm 0:42")
        finally:
            watch._open.pop(key)
            watch.doing[0] = ""

    def test_a_failed_lookup_lets_the_run_carry_on(self):
        def broken(self, album):
            raise ValueError("bad reply")
        r, failed = watch.guard(broken, "MusicBrainz")(None, {"key": "A - B", "album": "B"})
        self.assertIsNone(r)
        self.assertEqual(failed[0]["why"], "bad reply")
        self.assertIn("MusicBrainz lookup failed for A - B: bad reply", self.said())

    def test_track_notes_status(self):
        with tempfile.TemporaryDirectory() as t:
            log, status = Path(t) / "log.txt", Path(t) / "status.txt"
            log.write_text(" 144/388 albums  145/388 albums", encoding="utf-8")
            status.write_text("waiting on Last.fm 0:12", encoding="utf-8")
            self.assertEqual(watch.status_file(status, log)(), "145/388 albums · waiting on Last.fm 0:12")
            status.write_text("", encoding="utf-8")
            self.assertEqual(watch.status_file(status, log)(), "145/388 albums")

    def test_requests_counted(self):
        watch.asked.clear()
        get = watch._wrap(lambda self, method, url, **kw: Reply(200))
        get(None, "GET", "https://musicbrainz.org/a")
        get(None, "GET", "https://musicbrainz.org/b")
        get(None, "GET", "https://en.wikipedia.org/c")
        with tempfile.TemporaryDirectory() as t:
            other = Path(t) / "counts"
            other.write_text('{"Last.fm": 5, "Wikipedia": 1}', encoding="utf-8")
            self.assertEqual(watch.requests_line(str(other)), "Last.fm 5 · MusicBrainz 2 · Wikipedia 2")
        watch.asked.clear()
        self.assertEqual(watch.requests_line(), "")


if __name__ == "__main__":
    unittest.main()
