"""How a person's roles are written on the Credits and Other Appearances
pages: a note in brackets that only repeats its role is left out, a band's
credit for its own members is just the role, and the roles go after the name
in small, dim brackets (Joe, 29 and 30 Nov)."""

import re
import unicodedata

from . import md

# Words that carry nothing in a note: "Strings (Performed by)" is just "Strings"
FILLER = {"by", "the", "and", "&", "a", "of", "performed", "'s"}
# "Band (Death Cab For Cutie Is)": the band's credit for its own members
BAND_ROLES = {"band", "performer", "musician", "member"}
BAND_VERBS = {"is", "are", "was", "were"}
# "Role (note)", with any track numbers after it
ROLE = re.compile(r"^(?P<role>.*?)\s*\((?P<note>[^()]*)\)(?P<tracks>\s*\\?\[[^\]]*\\?\])?$")


def _words(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [w for w in re.split(r"[\s,/]+", s.replace("-", "")) if w and w not in FILLER]


def _same(w, r):
    return w in r or r in w or (len(w) >= 5 and len(r) >= 5 and w[:5] == r[:5])


def repeats(role, note):
    """Whether a note only says its role again: "Saxophone (Sax)",
    "Drums (drum set)", "Songwriter (Writer)"."""
    rw, nw = _words(role), _words(note)
    if not rw:
        return False
    if note.strip().lower() == "drum set" and any("drum" in r for r in rw):
        return True
    return all(any(_same(w, r) for r in rw) for w in nw)


def names_band(role, note, artist):
    """Whether a note is the band naming itself: "Band (Radiohead Are)" on a
    Radiohead album."""
    if not artist or not set(_words(role)) & BAND_ROLES:
        return False
    said = [w for w in _words(note) if w not in BAND_VERBS]
    band = set(_words(artist)) - {"the"}
    return bool(said) and all(w in band or w == "the" for w in said)


def split(text):
    """A roles text split at its top-level commas, so brackets keep theirs."""
    out, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


DRUM_SET = re.compile(r"\b(drums?) \(drum set\)(?=\s\S)", re.I)


def clean(role, artist=""):
    """One role, its note left out when it only repeats the role or names
    the album's own band; "Songwriter (Writer)" is "Writer". A note that
    stays becomes ", note", so the role's own brackets don't sit inside the
    brackets it's written in."""
    role = DRUM_SET.sub(r"\1", role)          # "Drums (drum set) programming" -> "Drums programming"
    m = ROLE.match(role)
    if not m:
        return role
    base, note, tracks = m.group("role"), m.group("note"), m.group("tracks") or ""
    if repeats(base, note):
        if base.lower().endswith(note.strip().lower()) and base.lower() != note.strip().lower():
            base = note.strip()[:1].upper() + note.strip()[1:]     # Songwriter (Writer) -> Writer
        return base + tracks
    if names_band(base, note, artist):
        return base + tracks
    return f"{base}, {note}{tracks}"


def text(roles, artist=""):
    """A roles text cleaned: "Songwriter (Writer) [1, 6]" -> "Writer [1, 6]"."""
    out = []
    for r in split(roles):
        c = clean(r, artist)
        if c and c not in out:
            out.append(c)
    return ", ".join(out)


def shown(roles, artist=""):
    """Roles as the page writes them after a name or title: small, dim and in
    brackets, track numbers included (Joe, 29 Nov). Empty when there are none."""
    t = text(roles, artist)
    return md.small(md.dim(md.text(f"({t})"))) if t else ""
