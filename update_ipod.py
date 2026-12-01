"""
update_ipod.py -- the first step of Update iPod.bat: what the update needs.

  python update_ipod.py OUTFILE

Checks the Python packages (offering to install any that are missing),
finds the iPod (the drive with PodBox on it, or the settings file's
`ipod drive`), and brings across, once, what the separate iPod Liner Notes
tool kept: which artists show an album cover, and its disk check setting.
Writes IPOD=..., MUSIC=... and CHECKDISK=... to OUTFILE for the .bat to
read. Exits 1, with a message, when the update can't go ahead.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PACKAGES = {"requests": "requests", "PIL": "pillow", "mutagen": "mutagen",
            "numpy": "numpy", "cv2": "opencv-python-headless"}
OLD_SETTING = "ipod liner notes folder"   # where the separate tool was, in older settings files
OLD_BAT = "iPod Liner Notes.bat"
CHECK = "check disk"
STANDINS = "album-cover-fallbacks.json"   # artists showing an album cover, kept by artist_fallback.py
DOT = "  \u00b7  "
show = None            # wiki.show, once the packages it needs are known to be there


def ask(question):
    """A question on screen, answered at the keyboard; empty if none can be."""
    try:
        return input(question).strip().strip('"')
    except EOFError:
        return ""


def check_packages():
    missing = [pip for mod, pip in PACKAGES.items() if importlib.util.find_spec(mod) is None]
    if not missing:
        return True
    print("Some Python packages this needs aren't installed: " + ", ".join(missing))
    if ask("Install them now? Type Y and press Enter (anything else stops here): ").lower() != "y":
        print(f"To install them yourself:  python -m pip install {' '.join(missing)}")
        return False
    if subprocess.call([sys.executable, "-m", "pip", "install", *missing]):
        print(f"Installing them didn't work. Try:  python -m pip install {' '.join(missing)}")
        return False
    return True


def find_ipod(setting):
    from wiki import ipod
    drive = ipod.find(setting)
    if ipod.has_podbox(drive):
        if ipod.clean(setting) and ipod.clean(setting) != drive:
            show.warn(f"The iPod is on {drive}, not {ipod.clean(setting)} as the settings file says: using {drive}.")
        return drive
    found = ipod.podbox_drives()
    if len(found) > 1:
        show.warn("PodBox is on more than one drive: " + ", ".join(found))
        answer = ipod.clean(ask("Which is the iPod to update? Type its letter and press Enter: "))
        if answer in found:
            return answer
        show.error("That isn't one of them.")
        return None
    show.error("Can't find the iPod: no drive has PodBox on it. Is it plugged in and showing in File Explorer?")
    return None


def old_tool(setting):
    """The separate iPod Liner Notes folder, if there is one: the older
    settings file's `ipod liner notes folder`, else one beside this folder."""
    if setting and setting.lower() != "none" and (Path(setting) / OLD_BAT).exists():
        return Path(setting)
    names = ("iPod Liner Notes", "ipod-liner-notes-old", "ipod-liner-notes-old-main", "ipod-liner-notes")
    for base in (HERE.parent, HERE.parent.parent):
        for name in names:
            if (base / name / OLD_BAT).exists():
                return base / name
    return None


def add_setting(path, key, value, note):
    """Adds `key = value` to the settings file, with its note, if the key isn't there."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        text = ""
    if re.search(rf"(?m)^[ \t]*{re.escape(key)}[ \t]*=", text):
        return
    path.write_text(text.rstrip("\n") + f"\n\n{note}\n{key} = {value}\n", encoding="utf-8")


def bring_across(conf, settings_file):
    """Once: the separate tool's album-cover record, and its disk check
    setting. Nothing in its folder is changed."""
    old = old_tool((conf.get(OLD_SETTING) or "").strip())
    if not old:
        return
    standins = HERE / "liner" / STANDINS
    if not standins.exists() and (old / STANDINS).exists():
        shutil.copy2(old / STANDINS, standins)
        show.info(f"Brought across from {old}: which artists show an album cover")
    if CHECK not in conf:
        try:
            text = (old / "iPod Liner Notes settings.txt").read_text(encoding="utf-8-sig")
        except OSError:
            text = ""
        m = re.search(r"(?mi)^[ \t]*check disk before writing[ \t]*=[ \t]*(\w+)", text)
        if m and m.group(1).lower() == "yes":
            add_setting(settings_file, CHECK, "yes", CHECK_NOTE)
            conf[CHECK] = "yes"
            show.info(f"Brought across from {old}: check disk = yes")


CHECK_NOTE = """# yes or no: at the end of Update iPod, check the iPod's disk, read only, for
# damage Windows doesn't always warn about (such as files sharing space). On
# a full iPod it can take 10 minutes or more. Any question it asks is
# answered for you."""


def music_folder(conf, drive):
    return (conf.get("music folder") or "").strip().rstrip("\\/") or f"{drive}\\Music"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    if not check_packages():
        return 1
    import wiki
    global show
    from wiki import show
    show.banner("  iPod Liner Notes: the notes wiki, artist photos, and the iPod's database and art cache")
    conf = wiki.settings()
    drive = find_ipod(conf.get("ipod drive"))
    if not drive:
        return 1
    bring_across(conf, wiki.SETTINGS)
    music = music_folder(conf, drive)
    check = "yes" if (conf.get(CHECK) or "").strip().lower() == "yes" else "no"
    show.info(f"iPod on {drive}" + (f"{DOT}disk check at the end" if check == "yes" else ""))
    Path(argv[0]).write_text(f"IPOD={drive}\nMUSIC={music}\nCHECKDISK={check}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
