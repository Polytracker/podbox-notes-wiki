"""Update iPod.bat's first step: which drive, and what it brings across
from the separate iPod Liner Notes tool."""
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


class BringAcross(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.settings = self.root / "Notes Wiki settings.txt"
        self.settings.write_text("# a comment\nipod drive =\n", encoding="utf-8")
        self.old = self.root / "iPod Liner Notes"
        self.old.mkdir()
        (self.old / up.OLD_BAT).write_text("@echo off\n")
        (self.old / up.STANDINS).write_text('{"Air": "abc"}', encoding="utf-8")
        (self.old / "iPod Liner Notes settings.txt").write_text(
            "ipod drive = G:\ncheck disk before writing = yes\n", encoding="utf-8")
        self.here = self.root / "notes wiki"
        (self.here / "liner").mkdir(parents=True)
        self.patch = mock.patch.object(up, "HERE", self.here)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_record_and_disk_check_come_across_once(self):
        conf = {"ipod drive": ""}
        with mock.patch.object(up, "old_tool", lambda s: self.old):
            up.bring_across(conf, self.settings)
            up.bring_across(conf, self.settings)
        self.assertEqual((self.here / "liner" / up.STANDINS).read_text(encoding="utf-8"), '{"Air": "abc"}')
        text = self.settings.read_text(encoding="utf-8")
        self.assertEqual(text.count("check disk = yes"), 1)
        self.assertEqual(conf["check disk"], "yes")
        self.assertTrue((self.old / up.STANDINS).exists())

    def test_a_record_already_here_is_kept(self):
        (self.here / "liner" / up.STANDINS).write_text("{}", encoding="utf-8")
        with mock.patch.object(up, "old_tool", lambda s: self.old):
            up.bring_across({"check disk": "no"}, self.settings)
        self.assertEqual((self.here / "liner" / up.STANDINS).read_text(encoding="utf-8"), "{}")
        self.assertNotIn("check disk", self.settings.read_text(encoding="utf-8"))

    def test_found_by_the_old_setting_or_beside(self):
        self.assertEqual(up.old_tool(str(self.old)), self.old)
        with mock.patch.object(up, "HERE", self.root / "elsewhere" / "deep" / "x"):
            self.assertIsNone(up.old_tool(""))
            self.assertIsNone(up.old_tool("none"))

    def test_music_folder(self):
        self.assertEqual(up.music_folder({}, "G:"), "G:\\Music")
        self.assertEqual(up.music_folder({"music folder": "E:\\Songs\\"}, "G:"), "E:\\Songs")

if __name__ == "__main__":
    unittest.main()
