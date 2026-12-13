"""One-off: move raw downloads from the old <SOURCE>/data/ layout to data/<SOURCE>/.

    pixi run python common/move_data.py          # list what would move
    pixi run python common/move_data.py --move   # move it

Run in the main checkout after pulling the commit that moved the source folders under
analysis/ (issue #132). It works on DATA_ROOT (the main checkout, or $FERTILITY_DATA), so
running it from a worktree moves the main checkout's data too. Each folder is renamed in
place, so nothing is copied. A <SOURCE>/ folder left empty (or holding only __pycache__)
afterwards is removed; anything else left in it is listed for you to sort out.
"""

import shutil
import sys

from common.paths import DATA_ROOT

# Top-level folders whose data/ is tracked or isn't a source's raw downloads.
KEEP = {"analysis", "common", "data", "docs", "research", "sources"}


def old_data_dirs():
    return sorted(
        d / "data"
        for d in DATA_ROOT.iterdir()
        if d.is_dir() and not d.name.startswith(".") and d.name not in KEEP and (d / "data").is_dir()
    )


def leftovers(folder):
    return [p for p in folder.iterdir() if p.name != "__pycache__"]


def main(argv):
    move = "--move" in argv
    dirs = old_data_dirs()
    if not dirs:
        print(f"Nothing to move: no <SOURCE>/data/ folders under {DATA_ROOT}")
        return 0
    status = 0
    for old in dirs:
        source = old.parent
        new = DATA_ROOT / "data" / source.name
        if new.exists():
            print(f"skip   {old} -> {new}: target exists; merge by hand")
            status = 1
            continue
        print(f"{'move ' if move else 'would'}  {old} -> {new}")
        if not move:
            continue
        new.parent.mkdir(exist_ok=True)
        old.rename(new)
        rest = leftovers(source)
        if rest:
            print(f"       left in {source}: {', '.join(p.name for p in rest)}")
        else:
            shutil.rmtree(source)
    if not move:
        print("\nRerun with --move to move them.")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
