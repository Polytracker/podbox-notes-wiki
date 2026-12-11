"""
database_check.py -- does the iPod's database hold too many old entries?

  python database_check.py G:\\    exit 0 if the database is fine, 1 if it
                                  should be rebuilt, 2 if it can't be read

A track whose file changes gets a new entry in PodBox's database, and the
old one is only marked as gone, so the main file grows with every change.
Update iPod.bat runs this before the database step and rebuilds the database
on this PC, instead of updating it, once more than a tenth of the entries are
old ones. A rebuild keeps play counts, ratings and resume points. Reading
the file takes a moment; nothing is written.
"""
import os
import struct
import sys
from pathlib import Path

MASTER = Path(".rockbox") / "library" / "database" / "database_idx.tcd"
HEADER = 24          # magic, data size, entries, serial, commit, dirty
FLAG_DELETED = 0x0001
REBUILD_ABOVE = 0.10


def count(path):
    """(entries, old entries) in a database_idx.tcd, or None if unreadable."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    if len(data) < HEADER:
        return None
    entries = struct.unpack_from("<i", data, 8)[0]
    if entries <= 0:
        return (0, 0) if entries == 0 else None
    size, extra = divmod(len(data) - HEADER, entries)
    if extra or size < 8 or size % 4:
        return None
    old = sum(1 for i in range(entries)
              if struct.unpack_from("<i", data, HEADER + i * size + size - 4)[0]
              & FLAG_DELETED)
    return entries, old


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    counted = count(os.path.join(argv[0], MASTER))
    if counted is None:
        print("The database's main file couldn't be read: left to the update.")
        return 2
    entries, old = counted
    if entries and old / entries > REBUILD_ABOVE:
        print(f"The database holds {old:,} old entries among {entries:,}: "
              f"rebuilding it clears them.")
        return 1
    print(f"Database: {entries - old:,} tracks, {old:,} old entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
