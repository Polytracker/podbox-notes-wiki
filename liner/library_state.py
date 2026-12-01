"""
library_state.py -- has anything on the iPod changed since the last update?

  python library_state.py check G:\\    exit 0 if nothing has changed, 1 if
                                       something has (or there's no record yet)
  python library_state.py save G:\\     record the iPod as it is now

iPod Liner Notes.bat runs `check` before the database and art cache steps
and skips them when nothing has changed, and runs `save` after both have
succeeded. The record is every file's size and date, outside the folders
those two steps don't read (.rockbox, Notes, and Windows' own), plus the
PodBox version, so new firmware updates them once. Listing them takes a
second or two; it opens no files.
"""
import json
import os
import sys
from pathlib import Path

import artist_bios as ab

RECORD = ab.CACHE.parent / "ipod files.json"
LEFT_OUT_DIRS = {".rockbox", "notes", "system volume information", "$recycle.bin"}
LEFT_OUT_TYPES = (".json", ".txt", ".log", ".md", ".tmp", ".new")


def version(root):
    """The PodBox build on the iPod, from rockbox-info.txt."""
    try:
        for line in (Path(root) / ".rockbox" / "rockbox-info.txt").read_text(errors="replace").splitlines():
            if line.startswith("Version"):
                return line.split(":", 1)[-1].strip()
    except OSError:
        pass
    return ""


def snapshot(root):
    """{"version": ..., "files": {path: [size, modified]}} for the iPod at root."""
    files = {}
    todo = [Path(root)]
    while todo:
        d = todo.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            name = e.name.lower()
            if name.startswith("."):
                continue
            if e.is_dir(follow_symlinks=False):
                if d == Path(root) and (name in LEFT_OUT_DIRS or name.startswith("found.")):
                    continue
                todo.append(Path(e.path))
            elif not name.endswith(LEFT_OUT_TYPES):
                st = e.stat(follow_symlinks=False)
                files[os.path.relpath(e.path, root).replace("\\", "/")] = [st.st_size, st.st_mtime_ns // 1_000_000_000]
    return {"version": version(root), "files": files}


def differences(old, new):
    """What changed between two snapshots, as a few readable lines."""
    if not old:
        return ["no record of the last update yet"]
    out = []
    if old.get("version") != new["version"]:
        out.append(f"PodBox changed ({old.get('version') or 'unknown'} to {new['version'] or 'unknown'})")
    a, b = old.get("files") or {}, new["files"]
    added = [p for p in b if p not in a]
    gone = [p for p in a if p not in b]
    changed = [p for p in b if p in a and a[p] != b[p]]
    for label, paths in (("new", added), ("changed", changed), ("removed", gone)):
        if paths:
            more = f" and {len(paths) - 1:,} more" if len(paths) > 1 else ""
            out.append(f"{len(paths):,} {label}: {sorted(paths)[0]}{more}")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] not in ("check", "save"):
        print(__doc__)
        return 2
    action, root = argv
    now = snapshot(root)
    if action == "save":
        RECORD.parent.mkdir(parents=True, exist_ok=True)
        tmp = RECORD.with_suffix(".tmp")
        tmp.write_text(json.dumps(now), encoding="utf-8")
        os.replace(tmp, RECORD)
        return 0
    try:
        old = json.loads(RECORD.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = None
    diff = differences(old, now)
    if not diff:
        print(f"Nothing on the iPod has changed since the last update ({len(now['files']):,} files checked).")
        return 0
    print("Changed since the last update: " + "; ".join(diff))
    return 1


if __name__ == "__main__":
    sys.exit(main())
