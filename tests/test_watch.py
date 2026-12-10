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
    def __init__(self, code, after=None, zone=None):
        self.status_code, self.headers = code, {"Retry-After": after} if after else {}
        if zone:
            self.headers["X-RateLimit-Zone"] = zone

    def json(self):
        return {"ok": True}


class FakeTime:
    """A clock the waits move on, so a 32 s pause takes no time; every
    status line seen while waiting is kept."""
    def __init__(self):
        self.now, self.seen = 1000.0, []

    def time(self):
        return self.now

    def sleep(self, secs):
        text = watch.waiting()
        if text and (not self.seen or self.seen[-1] != text):
            self.seen.append(text)
        self.now += secs


class FakeSession:
    """ids.Site's session, its replies given in turn, through the watched request."""
    def __init__(self, codes):
        self.codes, self.headers = list(codes), {}
        self.request = watch._wrap(lambda me, method, url, **kw: self.reply())

    def reply(self):
        code = self.codes.pop(0)
        return code if isinstance(code, Reply) else Reply(code)

    def get(self, url, params=None, timeout=None):
        return self.request(self, "GET", url, params=params, timeout=timeout)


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
        watch._open[key] = ("Last.fm", time.time(), 0, None)
        self.assertEqual(watch.waiting(), "")
        watch._open[key] = ("Last.fm", time.time() - 42, 0, None)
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


class Retries(unittest.TestCase):
    """The handover of 30 Nov: what's happening, why, how long, which try,
    what next, and never still for more than a second."""
    def setUp(self):
        import ids
        import threading
        self.ids, self.me = ids, threading.get_ident()
        self.out, show.OUT = show.OUT, io.StringIO()
        self.clock, self.real = FakeTime(), watch.time
        watch.time = self.clock
        self.ids_time, ids.time = ids.time, watch._Clock(self.clock)
        watch._doing[self.me] = "Identifying Points (2 of 3)"
        watch.skipped.clear()
        watch._down.clear()
        import artist_bios
        self.ab, self.switch = artist_bios, artist_bios.MB_SWITCH
        artist_bios.MB_SWITCH = artist_bios.MBSwitch(say=watch._switch_said, clock=self.clock.time)

    def tearDown(self):
        show.OUT, watch.time, self.ids.time = self.out, self.real, self.ids_time
        watch._doing.pop(self.me, None)
        self.ab.MB_SWITCH = self.switch

    def site(self, codes):
        site = self.ids.Site(1.1)
        site.session = FakeSession(codes)
        return site

    def test_busy_twice_then_answered(self):
        self.assertEqual(self.site([503, 503, 200]).get("https://musicbrainz.org/ws/2/release"), {"ok": True})
        seen = self.clock.seen
        self.assertEqual(seen[0], "Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 2 of 6 in 2 s")
        self.assertIn("Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 3 of 6 in 3 s", seen)
        self.assertIn("Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 3 of 6 in 1 s", seen)
        self.assertEqual(len([t for t in seen if "in 3 s" in t or "in 2 s" in t]), 3)
        self.assertEqual(watch.waiting(), "")
        self.assertNotIn("didn't answer", show.OUT.getvalue())

    def test_waits_go_in_the_run_log(self):
        import re
        import run_log
        with tempfile.TemporaryDirectory() as t:
            log = Path(t) / "log.txt"
            log.write_text("", encoding="utf-8")
            run_log._state.update(path=log, tag="")
            try:
                self.site([Reply(503, "1", "global"), Reply(503, zone="per-ip"), 200]).get(
                    "https://musicbrainz.org/ws/2/release/", {"query": "barcode:(1 OR 2)", "fmt": "json"})
            finally:
                run_log._state.update(path=None, tag="")
            got = [re.sub(r"^\d\d:\d\d:\d\d  ", "", l) for l in log.read_text(encoding="utf-8").splitlines()]
        asked = "https://musicbrainz.org/ws/2/release/?query=barcode%3A%281+OR+2%29&fmt=json"
        self.assertEqual(got, [
            "Identifying Points (2 of 3) · MusicBrainz is busy (503: overloaded for everyone), "
            "Retry-After 1 s · asked " + asked,
            "Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 2 of 6 in 2 s",
            "Identifying Points (2 of 3) · MusicBrainz is busy (503: too many requests from this connection)"
            " · asked " + asked,
            "Identifying Points (2 of 3) · MusicBrainz is busy (503) · try 3 of 6 in 3 s"])

    def test_refusal_reasons(self):
        self.assertEqual(watch._mb_why(Reply(503)), ": no reason given")
        self.assertEqual(watch._mb_why(Reply(503, zone="search")), ": its search overloaded")
        self.assertEqual(watch._mb_why(Reply(503, zone="ua")), ": zone ua")

    def test_busy_every_time(self):
        # six busy replies in a row switch MusicBrainz off (artist_bios.MBSwitch):
        # this album gets all its tries (2, 3, 4, 4, 4 s apart), and the run says why
        self.assertIsNone(self.site([503] * 6).get("https://musicbrainz.org/ws/2/release"))
        said = show.OUT.getvalue()
        self.assertEqual(said.count("didn't answer"), 1)
        self.assertIn("MusicBrainz is busy (6 busy replies in a row): carrying on with", said)
        self.assertIn("MusicBrainz didn't answer for Points after 6 tries (17 s): carrying on "
                      "with the other sources; MusicBrainz is asked again next run", said)
        # the switch's own line is a line of its own, not run into the status line
        self.assertRegex(said, r"(^|\n)  ! MusicBrainz is busy \(6 busy replies in a row\)")
        self.assertIn("try 6 of 6 in 4 s", self.clock.seen[-4])
        self.assertIn("try 6 of 6 in 1 s", self.clock.seen[-1])       # and no wait after the last
        self.assertEqual(watch.skipped, [("MusicBrainz", "Points")])
        self.assertIn("Points (MusicBrainz)", watch.skipped_line())
        # while it's off, nothing is asked
        site = self.site([200])
        self.assertIsNone(site.get("https://musicbrainz.org/ws/2/artist"))
        # five minutes on, it's tried again, and answers
        self.clock.now += 300
        self.assertEqual(site.get("https://musicbrainz.org/ws/2/artist"), {"ok": True})
        self.assertIn("MusicBrainz is answering again", show.OUT.getvalue())

    def test_no_answer_counts_down_too(self):
        site = self.site([])

        def dead(me, method, url, **kw):
            raise requests.Timeout()
        site.session.request = watch._wrap(dead)
        self.assertIsNone(site.get("https://musicbrainz.org/ws/2/release"))
        self.assertEqual(self.clock.seen[0],
                         "Identifying Points (2 of 3) · MusicBrainz didn't answer in 30 s · try 2 of 6 in 3 s")

    def test_pacing_shows_nothing(self):
        watch.pause(1.1, self.clock.sleep)
        watch.pause(0.25, self.clock.sleep)
        self.site([200, 200]).get("https://musicbrainz.org/ws/2/release")
        self.assertEqual(self.clock.seen, [])

    def test_track_notes_status_file_carries_the_count(self):
        with tempfile.TemporaryDirectory() as t:
            path = str(Path(t) / "status")
            watch._pauses[self.me] = ("Last.fm is busy (503) · try 2 of 4 in ", self.clock.now + 7)
            try:
                watch._write_status(path, watch.waiting())
            finally:
                watch._pauses.pop(self.me, None)
            self.assertEqual(Path(path).read_text(encoding="utf-8"), "Last.fm is busy (503) · try 2 of 4 in 7 s")

    def test_the_item_from_a_copied_stage(self):
        watch._doing.pop(self.me, None)
        out = watch._Lines(io.StringIO())
        show.stage_start[0] = 0
        out.write("\r 12/160 Toro Y Moi\n")
        self.assertEqual(watch._what(), "Toro Y Moi (12 of 160)")
        out.write("\r  2/3 albums done")
        self.assertEqual(watch._what(), "Toro Y Moi (12 of 160)")


if __name__ == "__main__":
    unittest.main()
