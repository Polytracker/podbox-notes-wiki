"""The run's full log (run_log.py): every finished line, as it last stood,
timestamped; rewritten lines once; the run before kept."""
import io
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_log  # noqa: E402

STAMP = r"\d\d:\d\d:\d\d  "


class RunLog(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.log = self.dir / "Update iPod log.txt"
        self.env = os.environ.pop(run_log.ENV, None)
        run_log._state.update(path=None, tag="")

    def tearDown(self):
        os.environ.pop(run_log.ENV, None)
        if self.env is not None:
            os.environ[run_log.ENV] = self.env
        run_log._state.update(path=None, tag="")

    def lines(self):
        return [re.sub("^" + STAMP, "", l) for l in self.log.read_text(encoding="utf-8").splitlines()[4:]]

    def test_new_keeps_the_one_before(self):
        self.log.write_text("last run\n", encoding="utf-8")
        run_log.new(self.log)
        self.assertEqual(run_log.previous(self.log).read_text(encoding="utf-8"), "last run\n")
        self.assertTrue(self.log.read_text(encoding="utf-8").startswith("Update iPod log, "))
        self.assertEqual(os.environ[run_log.ENV], str(self.log))

    def test_rewritten_lines_once_as_they_last_stood(self):
        run_log.new(self.log)
        run_log._state["path"] = self.log
        screen = io.StringIO()
        tee = run_log.Tee(screen)
        tee.write("\x1b[1;38;2;255;140;40m▸ Identifying the albums\x1b[0m\n")
        for n in range(1, 396):
            tee.write(f"\r  {n}/395 albums")
        tee.write("\n")
        tee.write("\r\x1b[K  ⠋ Points · MusicBrainz is busy (503) · try 2 of 6 in 3 s")
        tee.write("\r\x1b[K  ✓ Done\n")
        tee.write("\n\n")
        self.assertEqual(self.lines(), ["▸ Identifying the albums", "  395/395 albums", "  ✓ Done"])
        self.assertIn("1/395 albums", screen.getvalue())       # the screen gets everything, as before
        self.assertRegex(self.log.read_text(encoding="utf-8").splitlines()[4], "^" + STAMP)

    def test_keys_kept_out(self):
        line = ("Katie Tavini: 403 Client Error: Forbidden for url: https://ws.audioscrobbler.com/2.0/"
                "?method=artist.getinfo&api_key=529ced7cdab982a5&format=json&token=xyz")
        self.assertEqual(run_log.clean(line),
                         "Katie Tavini: 403 Client Error: Forbidden for url: https://ws.audioscrobbler.com/2.0/"
                         "?method=artist.getinfo&api_key=…&format=json&token=…")
        self.assertEqual(run_log.clean("discogs token = set · key people: 2,658"),
                         "discogs token = set · key people: 2,658")

    def test_event_and_tag(self):
        run_log.new(self.log)
        run_log._state.update(path=self.log, tag="track notes")
        run_log.event("Points · MusicBrainz is busy (503), Retry-After 1 s")
        self.assertEqual(self.lines(), ["[track notes] Points · MusicBrainz is busy (503), Retry-After 1 s"])

    def test_no_log_named_writes_nothing(self):
        self.assertIsNone(run_log.start(create=False))
        run_log.event("nothing")
        self.assertFalse(self.log.exists())

    def test_runs_a_script_with_its_exit_code(self):
        run_log.new(self.log)
        script = self.dir / "step.py"
        script.write_text("import sys\nprint('hello', sys.argv[1])\nsys.exit(3)\n", encoding="utf-8")
        out = sys.stdout
        try:
            sys.stdout = io.StringIO()
            code = run_log.main([str(script), "there"])
        finally:
            sys.stdout = out
        self.assertEqual(code, 3)
        got = self.lines()
        self.assertEqual(got[0], "Running step.py there")
        self.assertEqual(got[1], "hello there")
        self.assertRegex(got[2], r"^step\.py stopped with exit code 3 after \d+ s$")


if __name__ == "__main__":
    unittest.main()
