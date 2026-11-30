"""
update_ipod.py -- the first step of Update iPod.bat: what the update needs.

  python update_ipod.py OUTFILE

Checks the Python packages (offering to install any that are missing),
finds the iPod (the drive with PodBox on it, or the settings file's
`ipod drive`), and finds iPod Liner Notes (the settings file's `ipod liner
notes folder`, else beside this folder, else asked for once and saved).
Writes IPOD=... and LINER=... to OUTFILE for the .bat to read. Exits 1,
with a message, when the update can't go ahead.
"""
import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

PACKAGES = {"requests": "requests", "PIL": "pillow", "mutagen": "mutagen",
            "numpy": "numpy", "cv2": "opencv-python-headless"}
SETTING = "ipod liner notes folder"
LINER_BAT = "iPod Liner Notes.bat"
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


def liner_candidates():
    """Folders beside this one, or beside its folder, the usual names first."""
    names = ("iPod Liner Notes", "ipod-liner-notes-old", "ipod-liner-notes-old-main", "ipod-liner-notes")
    for base in (HERE.parent, HERE.parent.parent):
        for name in names:
            yield base / name
        try:
            yield from sorted(d for d in base.iterdir() if d.is_dir() and d.name not in names)
        except OSError:
            pass


def save_setting(path, value):
    """Sets `ipod liner notes folder` in the settings file, adding the line if it's missing."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        text = ""
    line = f"{SETTING} = {value}"
    pattern = re.compile(rf"(?m)^[ \t]*{re.escape(SETTING)}[ \t]*=.*$")
    text = pattern.sub(lambda m: line, text) if pattern.search(text) else text.rstrip("\n") + f"\n\n{line}\n"
    path.write_text(text, encoding="utf-8")


def find_liner(setting, settings_file):
    if setting.lower() == "none":
        return ""
    if setting:
        if (Path(setting) / LINER_BAT).exists():
            return setting
        show.warn(f"The settings file says iPod Liner Notes is in {setting}, but {LINER_BAT} isn't there.")
    else:
        for folder in liner_candidates():
            if (folder / LINER_BAT).exists():
                return str(folder)
    show.info("Update iPod also runs iPod Liner Notes, for artist photos and the iPod's database and art cache.")
    show.info(f"Where is it? Paste the folder that has {LINER_BAT} in it and press Enter.")
    show.info("Or type none if you don't use it, or just press Enter to leave it out this time.")
    while True:
        answer = ask("  > ")
        if not answer:
            return ""
        if answer.lower() == "none":
            save_setting(settings_file, "none")
            show.good("Saved: Update iPod won't ask again. To change it, edit " + settings_file.name)
            return ""
        if (Path(answer) / LINER_BAT).exists():
            save_setting(settings_file, answer)
            show.good(f"Saved in {settings_file.name}: it won't ask again.")
            return answer
        show.warn(f"{LINER_BAT} isn't in that folder. Try again, or press Enter to leave it out.")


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
    show.banner("  iPod Liner Notes: the notes wiki, then artist photos and the iPod's database and art cache")
    conf = wiki.settings()
    drive = find_ipod(conf.get("ipod drive"))
    if not drive:
        return 1
    liner = find_liner((conf.get(SETTING) or "").strip(), wiki.SETTINGS)
    show.info(f"iPod on {drive}" + (f"{DOT}iPod Liner Notes in {liner}" if liner else f"{DOT}iPod Liner Notes left out"))
    Path(argv[0]).write_text(f"IPOD={drive}\nLINER={liner}\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
