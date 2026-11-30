"""Update iPod.bat's first step: which drive, and where iPod Liner Notes is."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(HERE), str(HERE / "liner")]

import update_ipod as up        # noqa: E402
from wiki import ipod, show     # noqa: E402

up.show = show


class Drive(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("PODBOX_IPOD", None)

    def tearDown(self):
        self.env.stop()

    def test_the_setting_when_podbox_is_there(self):
        with mock.patch.object(ipod, "has_podbox", lambda d: d == "G:"):
            self.assertEqual(ipod.find("g"), "G:")

    def test_the_only_podbox_drive_when_the_setting_is_wrong_or_empty(self):
        with mock.patch.object(ipod, "has_podbox", lambda d: d == "E:"), \
                mock.patch.object(ipod, "podbox_drives", lambda: ["E:"]):
            self.assertEqual(ipod.find("G:"), "E:")
            self.assertEqual(ipod.find(""), "E:")

    def test_update_ipods_drive_wins(self):
        os.environ["PODBOX_IPOD"] = "f:"
        self.assertEqual(ipod.find("G:"), "F:")

    def test_nothing_found_keeps_the_setting(self):
        with mock.patch.object(ipod, "has_podbox", lambda d: False), \
                mock.patch.object(ipod, "podbox_drives", lambda: []):
            self.assertEqual(ipod.find("H:"), "H:")
            self.assertEqual(ipod.find(""), "G:")


class LinerFolder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.settings = self.root / "Notes Wiki settings.txt"
        self.settings.write_text("# a comment\nipod drive =\n\nipod liner notes folder =\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def liner(self, name="iPod Liner Notes"):
        folder = self.root / name
        folder.mkdir()
        (folder / up.LINER_BAT).write_text("@echo off\n")
        return folder

    def test_found_beside_this_folder(self):
        folder = self.liner()
        with mock.patch.object(up, "liner_candidates", lambda: iter([folder])):
            self.assertEqual(up.find_liner("", self.settings), str(folder))

    def test_asked_for_once_and_saved(self):
        folder = self.liner("C:\\odd place" if os.name == "nt" else "odd place")
        with mock.patch.object(up, "liner_candidates", lambda: iter([])), \
                mock.patch.object(up, "ask", side_effect=["/nowhere", str(folder)]):
            self.assertEqual(up.find_liner("", self.settings), str(folder))
        text = self.settings.read_text(encoding="utf-8")
        self.assertIn(f"ipod liner notes folder = {folder}\n", text)
        self.assertEqual(text.count("ipod liner notes folder"), 1)

    def test_none_is_remembered_and_enter_is_not(self):
        with mock.patch.object(up, "liner_candidates", lambda: iter([])), \
                mock.patch.object(up, "ask", return_value=""):
            self.assertEqual(up.find_liner("", self.settings), "")
        self.assertIn("ipod liner notes folder =\n", self.settings.read_text(encoding="utf-8"))
        with mock.patch.object(up, "liner_candidates", lambda: iter([])), \
                mock.patch.object(up, "ask", return_value="none"):
            self.assertEqual(up.find_liner("", self.settings), "")
        self.assertIn("ipod liner notes folder = none\n", self.settings.read_text(encoding="utf-8"))
        self.assertEqual(up.find_liner("none", self.settings), "")

    def test_a_missing_setting_line_is_added(self):
        self.settings.write_text("ipod drive =\n", encoding="utf-8")
        up.save_setting(self.settings, "D:\\Tools\\Liner")
        self.assertTrue(self.settings.read_text(encoding="utf-8").endswith(
            "\n\nipod liner notes folder = D:\\Tools\\Liner\n"))


if __name__ == "__main__":
    unittest.main()
