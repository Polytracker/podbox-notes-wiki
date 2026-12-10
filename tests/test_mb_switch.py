"""MusicBrainz switched off after repeated busy replies (9 Dec 2026): the run
carries on without it, tries again every 5 minutes, and marks what it did
without it to be asked again next run."""
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import artist_bios as ab              # noqa: E402
import ids                            # noqa: E402


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


class Switch(unittest.TestCase):
    def setUp(self):
        self.said, self.clock = [], Clock()
        self.old = ab.MB_SWITCH
        ab.MB_SWITCH = self.sw = ab.MBSwitch(say=self.said.append, clock=self.clock)

    def tearDown(self):
        ab.MB_SWITCH = self.old


class Logic(Switch):
    def test_off_after_eight_in_a_row(self):
        self.assertEqual(ab.MBSwitch.OFF_AFTER, 8)
        self.assertEqual(ab.MB_TRIES, ab.MBSwitch.OFF_AFTER)   # a busy request gets every try first
        for _ in range(7):
            self.assertFalse(self.sw.busy())
        self.sw.answered()                        # an answer in between starts the count again
        for _ in range(7):
            self.assertFalse(self.sw.busy())
        self.assertTrue(self.sw.busy())
        self.assertEqual(len(self.said), 1)
        self.assertIn("asked again next run", self.said[0])
        self.assertFalse(self.sw.allowed())
        self.assertFalse(self.sw.allowed())
        self.assertEqual(self.sw.refused, 2)

    def test_tries_again_every_five_minutes(self):
        for _ in range(ab.MBSwitch.OFF_AFTER):
            self.sw.busy()
        self.clock.t += 299
        self.assertFalse(self.sw.allowed())
        self.clock.t += 1
        self.assertTrue(self.sw.allowed())        # one try...
        self.assertFalse(self.sw.allowed())       # ...and the rest wait for its answer
        self.sw.busy()                            # still busy: another five minutes
        self.clock.t += 200
        self.assertFalse(self.sw.allowed())
        self.clock.t += 100
        self.assertTrue(self.sw.allowed())
        self.sw.answered()
        self.assertTrue(self.sw.allowed())
        self.assertFalse(self.sw.off())
        self.assertIn("answering again", self.said[-1])
        self.assertEqual(self.sw.times_off, 1)


class Reply:
    def __init__(self, code):
        self.status_code, self.headers, self.text = code, {}, ""

    def json(self):
        return {"ok": True}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(str(self.status_code))


class SiteGet(Switch):
    def site(self, codes):
        s = ids.Site(0)
        self.calls = []
        it = iter(codes)
        s.session.get = lambda url, **k: self.calls.append(url) or Reply(next(it))
        return s

    @mock.patch("time.sleep", lambda s: None)
    def test_stops_waiting_once_switched_off(self):
        s = self.site([503] * 10)
        self.assertIsNone(s.get(ids.MB + "release/x"))
        self.assertEqual(len(self.calls), 8)      # eight busy replies: every try, then off
        self.assertTrue(self.sw.off())
        self.assertIsNone(s.get(ids.MB + "release/y"))
        self.assertEqual(len(self.calls), 8)      # not asked at all
        self.assertEqual(self.sw.refused, 1)

    @mock.patch("time.sleep", lambda s: None)
    def test_discogs_not_affected(self):
        for _ in range(ab.MBSwitch.OFF_AFTER):
            self.sw.busy()
        s = self.site([200])
        self.assertEqual(s.get(ids.DISCOGS + "releases/1"), {"ok": True})

    @mock.patch("time.sleep", lambda s: None)
    def test_waits_between_musicbrainz_tries(self):
        waits = []
        with mock.patch("time.sleep", waits.append):
            s = self.site([503] * 7 + [200])
            self.assertEqual(s.get(ids.MB + "release/x"), {"ok": True})
        self.assertEqual([w for w in waits if w >= 1], [1.1] * 7)
        self.assertFalse(self.sw.off())

    @mock.patch("time.sleep", lambda s: None)
    def test_answer_after_two_busy_carries_on(self):
        s = self.site([503, 503, 200])
        self.assertEqual(s.get(ids.MB + "release/x"), {"ok": True})
        self.assertFalse(self.sw.off())
        self.assertEqual(self.sw.busy_run, 0)

    def test_skipped_album_asked_again(self):
        album = {"mb_album": "", "barcode": "", "catno": "", "discid": "", "discogs": "", "links": [],
                 "tracks": [{"isrc": ""}]}
        rec = {"format": ids.FORMAT, "sig": ids.signature(album), "mb": None, "discogs": {"id": 1},
               "discogs_tried": True, "checked": 10 ** 12}
        self.assertFalse(ids.needs_lookup(album, rec))
        self.assertTrue(ids.needs_lookup(album, dict(rec, mb_skipped=True)))


class MbGet(Switch):
    def test_refused_while_off(self):
        for _ in range(ab.MBSwitch.OFF_AFTER):
            self.sw.busy()
        session = mock.Mock()
        with self.assertRaises(ab.MBSkipped):
            ab.mb_get(session, "https://musicbrainz.org/ws/2/artist/x")
        session.get.assert_not_called()

    @mock.patch("time.sleep", lambda s: None)
    def test_busy_counts_towards_switch(self):
        session = mock.Mock()
        session.get.return_value = Reply(503)
        with self.assertRaises(Exception):
            ab.mb_get(session, "https://musicbrainz.org/ws/2/artist/x")
        self.assertEqual(session.get.call_count, 8)
        self.assertTrue(self.sw.off())


if __name__ == "__main__":
    unittest.main()
