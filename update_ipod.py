"""
update_ipod.py -- the first step of Update iPod.bat: what the update needs.

  python update_ipod.py OUTFILE

Checks the Python packages (offering to install any that are missing),
finds the iPod (the drive with PodBox on it, or the settings file's
`ipod drive`). Writes IPOD=..., MUSIC=... and CHECKDISK=... to OUTFILE for the .bat to
read. Exits 1, with a message, when the update can't go ahead.
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_log                         # noqa: E402

PACKAGES = {"requests": "requests", "PIL": "pillow", "mutagen": "mutagen",
            "numpy": "numpy", "cv2": "opencv-python-headless"}
CHECK = "check disk"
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


def music_folder(conf, drive):
    return (conf.get("music folder") or "").strip().rstrip("\\/") or f"{drive}\\Music"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    if __name__ == "__main__":
        run_log.new()                  # this run's log, named by Update iPod.bat
        run_log.start()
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
    music = music_folder(conf, drive)
    check = "yes" if (conf.get(CHECK) or "").strip().lower() == "yes" else "no"
    show.info(f"iPod on {drive}" + (f"{DOT}disk check at the end" if check == "yes" else ""))
    Path(argv[0]).write_text(f"IPOD={drive}\nMUSIC={music}\nCHECKDISK={check}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
