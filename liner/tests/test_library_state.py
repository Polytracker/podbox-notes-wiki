"""
Offline checks for library_state.py: what counts as a change on the iPod,
so the database and art cache steps are skipped only when nothing they
read has changed.

  python -m unittest discover tests
"""
import io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp())

import library_state as ls  # noqa: E402


class LibraryState(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ipod = Path(self.tmp.name) / "ipod"
        self.album = self.ipod / "Music" / "Artist" / "Album"
        self.album.mkdir(parents=True)
        (self.album / "01.flac").write_bytes(b"x" * 10)
        (self.album / "cover.jpg").write_bytes(b"j")
        rb = self.ipod / ".rockbox"
        rb.mkdir()
        (rb / "rockbox-info.txt").write_text("Version: abc-261130\n")
        self.record, ls.RECORD = ls.RECORD, Path(self.tmp.name) / "record.json"

    def tearDown(self):
        ls.RECORD = self.record
        self.tmp.cleanup()

    def check(self):
        with redirect_stdout(io.StringIO()) as out:
            code = ls.main(["check", str(self.ipod)])
        return code, out.getvalue()

    def save(self):
        self.assertEqual(ls.main(["save", str(self.ipod)]), 0)

    def touch(self, path, seconds=10):
        st = path.stat()
        os.utime(path, (st.st_atime, st.st_mtime + seconds))

    def test_no_record_yet_counts_as_changed(self):
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("no record", out)

    def test_nothing_changed(self):
        self.save()
        code, out = self.check()
        self.assertEqual(code, 0)
        self.assertIn("Nothing on the iPod has changed", out)

    def test_retagged_new_and_removed_files_count(self):
        self.save()
        self.touch(self.album / "01.flac")
        self.assertEqual(self.check()[0], 1)
        self.save()
        (self.album / "02.flac").write_bytes(b"y")
        self.assertEqual(self.check()[0], 1)
        self.save()
        (self.album / "cover.jpg").unlink()
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("removed", out)

    def test_new_firmware_counts(self):
        self.save()
        (self.ipod / ".rockbox" / "rockbox-info.txt").write_text("Version: def-261201\n")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("PodBox changed", out)

    def test_what_the_two_steps_dont_read_is_left_out(self):
        self.save()
        (self.ipod / ".rockbox" / "library").mkdir()
        (self.ipod / ".rockbox" / "library" / "database_idx.tcd").write_bytes(b"d")
        (self.ipod / "Notes").mkdir()
        (self.ipod / "Notes" / "Album.md").write_text("page")
        (self.ipod / "Music" / "artist-art-cache.json").write_text("{}")
        (self.ipod / "Music" / ".liner-notes-last-run").write_text("")
        (self.ipod / "FOUND.000").mkdir()
        (self.ipod / "FOUND.000" / "FILE0000.CHK").write_bytes(b"c")
        self.assertEqual(self.check()[0], 0)


if __name__ == "__main__":
    unittest.main()
