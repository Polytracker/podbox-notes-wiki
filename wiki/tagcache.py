"""Each track's tags, read once and kept while the file is unchanged.

`ids.scan` reads every track's tags on every run, about two minutes over
USB for a few thousand tracks. Here `ids.read_track` answers from a saved
copy while the file's size and modification time are what they were, and
reads the file only when either differs or it's new. Files no longer in
the library drop out of the saved copy at the end of each scan."""
import copy
import json
import os

FILE = "tags.json"
_where = [None]


def saved():
    """Whether a run has kept the tags yet."""
    return bool(_where[0]) and (_where[0]() / FILE).exists()


def install(ids, where):
    """Wrap `ids.read_track` and `ids.scan`; the saved copy lives in the
    folder `where()` names, asked at each scan."""
    _where[0] = where
    state = {"old": {}, "new": {}, "read": 0}
    read = ids.read_track
    scan = ids.scan

    def read_track(p):
        try:
            st = os.stat(p)
        except OSError:
            return read(p)
        key = os.path.normcase(str(p))
        mark = [st.st_size, st.st_mtime_ns]
        hit = state["old"].get(key) or state["new"].get(key)
        if hit and hit[0] == mark:
            state["new"][key] = hit
            return copy.deepcopy(hit[1])
        state["read"] += 1
        tags = read(p)
        if tags is not None:
            state["new"][key] = [mark, tags]
        return copy.deepcopy(tags)

    def scan_saved(music, only=None, quiet=False):
        folder = where()
        path = folder / FILE
        try:
            state["old"] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            state["old"] = {}
        state["new"], state["read"] = {}, 0
        albums = scan(music, only=only, quiet=quiet)
        if only:                         # one album looked at: keep the rest as they were
            state["new"] = {**state["old"], **state["new"]}
        try:
            folder.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(state["new"], ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            pass
        if not quiet:
            n = len(state["new"])
            print(f"  {state['read']:,} of {n:,} tracks read; the rest unchanged since the last run"
                  if state["read"] < n else f"  {n:,} tracks read")
        return albums

    read_track.__wrapped__ = read
    scan_saved.__wrapped__ = scan
    ids.read_track = read_track
    ids.scan = scan_saved
