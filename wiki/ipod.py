"""Which drive the iPod is: the settings file's `ipod drive` when PodBox is
there, else the one drive with PodBox on it. `PODBOX_IPOD`, set by
Update iPod.bat, wins over both, so every step of an update uses the drive
it settled on."""
import os
import string
from pathlib import Path


def has_podbox(drive):
    return bool(drive) and (Path(drive + "\\") / ".rockbox" / "rockbox-info.txt").exists()


def podbox_drives():
    """Every drive with PodBox on it, as "E:"."""
    if os.name != "nt":
        return []
    return [f"{c}:" for c in string.ascii_uppercase if c not in "AB" and has_podbox(f"{c}:")]


def clean(drive):
    drive = (drive or "").strip().rstrip("\\/").upper()
    return drive + ":" if len(drive) == 1 else drive


def find(setting):
    """The iPod's drive: PODBOX_IPOD, else the setting when PodBox is there,
    else the only drive with PodBox, else the setting (or G:) as it was."""
    forced = clean(os.environ.get("PODBOX_IPOD"))
    if forced:
        return forced
    setting = clean(setting)
    if has_podbox(setting):
        return setting
    found = podbox_drives()
    if len(found) == 1:
        return found[0]
    return setting or "G:"
