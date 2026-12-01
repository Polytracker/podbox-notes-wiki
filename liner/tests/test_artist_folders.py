"""
Offline checks for art_fetch.py's artist folders: the quick check that
stops at the first music file finds the same folders as reading them all.

  python -m unittest discover tests
"""
import os, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.setdefault("XDG_CONFIG_HOME", tempfile.mkdtemp())

import art_fetch as af  # noqa: E402


class ArtistFolders(unittest.TestCase):
    def test_same_folders_as_reading_every_file(self):
        with tempfile.TemporaryDirectory() as d:
            music = Path(d)
            files = ["Air/Moon Safari/01.FLAC", "Air/folder.jpg", "Bonobo/CD1/Disc/01.mp3",
                     "Covers Only/cover.jpg", "Hidden/.cache/01.mp3", "Loose/01.m4a",
                     ".rockbox/x.mp3", "Empty/Album/notes.txt"]
            for f in files:
                (music / f).parent.mkdir(parents=True, exist_ok=True)
                (music / f).write_bytes(b"x")
            old = [c for c in sorted((p for p in music.iterdir() if p.is_dir()), key=lambda p: p.name.casefold())
                   if next(af.iter_audio_files(c), None) is not None]
            self.assertEqual(af.get_artist_folders(music), old)
            self.assertEqual([p.name for p in old], ["Air", "Bonobo", "Loose"])


class SearchRecord(unittest.TestCase):
    """The photo step's search record is on the iPod: a run that finds
    nothing new leaves it untouched."""
    def run_step(self, music):
        args = af.build_parser().parse_args(["artist", str(music), "--quiet-skips"])
        af.run_artist(music, args, af.Credentials(), None, af.RateLimiter(args))

    def test_unchanged_record_is_not_rewritten(self):
        with tempfile.TemporaryDirectory() as d:
            music = Path(d)
            (music / "Air/Moon Safari").mkdir(parents=True)
            (music / "Air/Moon Safari/01.flac").write_bytes(b"x")
            (music / "Air/folder.jpg").write_bytes(b"x")
            record = music / af.ARTIST_CACHE_FILENAME
            record.write_text('{"artists": {"air": {"status": "found"}}}', encoding="utf-8")
            os.utime(record, (1, 1))
            self.run_step(music)
            self.assertEqual(record.stat().st_mtime, 1)

    def test_missing_record_is_not_written_when_nothing_was_searched(self):
        with tempfile.TemporaryDirectory() as d:
            music = Path(d)
            (music / "Air/Moon Safari").mkdir(parents=True)
            (music / "Air/Moon Safari/01.flac").write_bytes(b"x")
            (music / "Air/folder.jpg").write_bytes(b"x")
            self.run_step(music)
            self.assertFalse((music / af.ARTIST_CACHE_FILENAME).exists())


if __name__ == "__main__":
    unittest.main()
