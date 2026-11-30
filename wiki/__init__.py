"""The notes wiki: pages for the PodBox Liner Notes and Biographies viewer,
written from what the lookups in liner/ (copied from ipod-liner-notes) find.

  md        the Markdown the viewer reads: escapes, links, file names
  graph     who is credited where, and the same person across sites
  people    key people, who gets a page, and each page's file
  pages     the pages themselves
  lookups   the lookups ipod-liner-notes doesn't do: discographies, key
            people's bios
  write     /Notes on the iPod: the pages, banners and the marker
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINER = ROOT / "liner"
if str(LINER) not in sys.path:
    sys.path.insert(0, str(LINER))

import artist_bios as ab        # noqa: E402

SETTINGS = ROOT / "Notes Wiki settings.txt"
KEYS = ROOT / "Notes Wiki keys.txt"     # your own keys; git leaves it alone
ab.SETTINGS = SETTINGS          # the copied scripts read their defaults from here
_read_settings = ab.settings


def settings():
    """The settings file, with any value set in the keys file over it. The
    copied scripts call this too, so a key in either reaches them all."""
    conf = _read_settings()
    try:
        ab.SETTINGS = KEYS
        conf.update({k: v for k, v in _read_settings().items() if v})
    finally:
        ab.SETTINGS = SETTINGS
    return conf


ab.settings = settings

import credits as _cr           # noqa: E402
import ids as _ids              # noqa: E402
from . import symbols as _sym   # noqa: E402
from . import tagcache as _tags  # noqa: E402

ab.scan_library = _sym.scan_all(ab.scan_library, ab)
ab.norm = _sym.keyed(ab.norm)
_cr.fold = _sym.keyed(_cr.fold)
_ids.fold = _sym.keyed(_ids.fold)
_tags.install(_ids, lambda: ab.CACHE.parent / "notes wiki")

from . import show as _show     # noqa: E402
from . import watch as _watch   # noqa: E402

_show.waiting = _watch.waiting
_watch.start()
