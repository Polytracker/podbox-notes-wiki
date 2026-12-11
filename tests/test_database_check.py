"""
Offline checks for database_check.py: when the iPod's database counts as
holding too many old entries, so Update iPod rebuilds it instead of updating.

  python -m pytest -q tests/test_database_check.py
"""
import io, struct, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import database_check as dc  # noqa: E402

SIZE = 96   # 23 tags and the flags, as PodBox writes them


def master(entries, old):
    """A database_idx.tcd with entries records, the first old of them gone."""
    head = struct.pack("<6i", 0x54434810, entries * SIZE, entries, 1, 1, 0)
    rows = b"".join(b"\0" * (SIZE - 4) + struct.pack("<i", 1 if i < old else 0)
                    for i in range(entries))
    return head + rows


class DatabaseCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ipod = Path(self.tmp.name)
        self.file = self.ipod / dc.MASTER
        self.file.parent.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, data=None):
        if data is not None:
            self.file.write_bytes(data)
        with redirect_stdout(io.StringIO()) as out:
            code = dc.main([str(self.ipod)])
        return code, out.getvalue()

    def test_few_old_entries_left_alone(self):
        code, out = self.run_check(master(100, 10))
        self.assertEqual(code, 0)
        self.assertIn("90 tracks, 10 old entries", out)

    def test_many_old_entries_rebuilt(self):
        code, out = self.run_check(master(100, 11))
        self.assertEqual(code, 1)
        self.assertIn("11 old entries among 100", out)

    def test_empty_database_left_alone(self):
        self.assertEqual(self.run_check(master(0, 0))[0], 0)

    def test_missing_or_damaged_left_to_the_update(self):
        self.assertEqual(self.run_check()[0], 2)
        self.assertEqual(self.run_check(master(10, 5)[:-3])[0], 2)
        self.assertEqual(self.run_check(b"short")[0], 2)


if __name__ == "__main__":
    unittest.main()
