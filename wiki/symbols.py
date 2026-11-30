"""Artists named only in symbols, such as ・・・・・・・・・ (dotstokyo).

The copied scripts skip an artist folder whose name has no letter or digit,
and their name keys (`norm`, `fold`) make such a name empty, so it would
match any other. Here a folder of music is kept whatever its name, and a
name that would fold to nothing keys as itself."""
import re
import unicodedata


def keyed(fold):
    """`fold`, but a name it empties keys as itself, lower case."""
    def wrapped(s):
        out = fold(s)
        if out or not (s or "").strip():
            return out
        return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s).casefold()).strip()
    wrapped.__wrapped__ = fold
    return wrapped


def scan_all(scan, ab):
    """`ab.scan_library`, plus the music folders it skips for their name."""
    def wrapped(lib):
        names = scan(lib)
        for d in lib.iterdir():
            if not d.is_dir() or re.search(r"\w", d.name) or d.name.startswith((".", "_")):
                continue
            try:
                subdirs = [x for x in d.iterdir() if x.is_dir()]
                music = any(x.suffix.lower() in ab.AUDIO for x in d.rglob("*") if x.is_file())
            except OSError:
                continue
            if music:
                name = d.name.strip()
                names.setdefault(name, []).extend(subdirs or [d])
        return names
    wrapped.__wrapped__ = scan
    return wrapped
