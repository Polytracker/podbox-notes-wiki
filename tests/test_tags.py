"""The saved tags: a file is read again only when its size or date changes."""
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wiki import tagcache  # noqa: E402


def fake_ids(music):
    """`ids` as tagcache sees it: read_track opens a file, scan reads them all."""
    ids = types.SimpleNamespace(opened=[])

    def read_track(p):
        ids.opened.append(Path(p).name)
        return {"path": Path(p).name, "TITLE": Path(p).read_text(), "credits": [("A", "Drums", "m")]}

    def scan(root, only=None, quiet=False):
        return [ids.read_track(p) for p in sorted(Path(root).iterdir())]

    ids.read_track, ids.scan = read_track, scan
    return ids


class Tags(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.music, self.saved = root / "Music", root / "saved"
        self.music.mkdir()
        for n in ("1.flac", "2.flac", "3.flac"):
            (self.music / n).write_text(n)
        self.ids = fake_ids(self.music)
        tagcache.install(self.ids, lambda: self.saved)

    def tearDown(self):
        self.tmp.cleanup()

    def scan(self):
        self.ids.opened.clear()
        return self.ids.scan(self.music, quiet=True)

    def test_unchanged_files_are_not_read_again(self):
        first = self.scan()
        self.assertEqual(self.ids.opened, ["1.flac", "2.flac", "3.flac"])
        again = self.scan()
        self.assertEqual(self.ids.opened, [])
        self.assertEqual([t["TITLE"] for t in again], [t["TITLE"] for t in first])
        self.assertEqual(again[0]["credits"], [["A", "Drums", "m"]])

    def test_a_changed_file_is_read_again(self):
        self.scan()
        f = self.music / "2.flac"
        f.write_text("2.flac, retagged")
        st = f.stat()
        os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns + 2_000_000_000))
        out = self.scan()
        self.assertEqual(self.ids.opened, ["2.flac"])
        self.assertEqual(out[1]["TITLE"], "2.flac, retagged")

    def test_new_and_removed_files(self):
        self.scan()
        (self.music / "4.flac").write_text("4.flac")
        (self.music / "1.flac").unlink()
        self.scan()
        self.assertEqual(self.ids.opened, ["4.flac"])
        saved = (self.saved / tagcache.FILE).read_text(encoding="utf-8")
        self.assertNotIn("1.flac", saved)

    def test_a_scan_can_change_what_it_was_given(self):
        first = self.scan()
        first[0]["TITLE"] = "changed by the caller"
        self.assertEqual(self.scan()[0]["TITLE"], "1.flac")


if __name__ == "__main__":
    unittest.main()
