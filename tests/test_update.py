"""Update iPod.bat's first step: which drive, and the music folder."""
import os
import sys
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


class MusicFolder(unittest.TestCase):
    def test_music_folder(self):
        self.assertEqual(up.music_folder({}, "G:"), "G:\\Music")
        self.assertEqual(up.music_folder({"music folder": "E:\\Songs\\"}, "G:"), "E:\\Songs")

if __name__ == "__main__":
    unittest.main()
