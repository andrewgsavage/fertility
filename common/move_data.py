"""Move raw downloads from the old <SOURCE>/data/ layout to data/<SOURCE>/ (issues #132, #191).

    pixi run python common/move_data.py          # list what would move
    pixi run python common/move_data.py --move   # move it

It works on DATA_ROOT (the main checkout, or $FERTILITY_DATA), so running it from a worktree moves the main
checkout's data too. A folder with no data/<SOURCE>/ yet is renamed in place. Otherwise its files are merged into
data/<SOURCE>/, and any that already exist there are left where they are and listed, as identical or different.
Nothing is overwritten or deleted, except folders left empty. Branches from before #132 read <SOURCE>/data/, so
their scripts stop finding the files.
"""

import filecmp
import shutil
import sys

from common.paths import DATA_ROOT

# Top-level folders whose data/ is tracked or isn't a source's raw downloads.
KEEP = {"analysis", "common", "data", "docs", "research", "sources"}
SHOW = 10  # clashes listed per folder


def old_data_dirs():
    return sorted(
        d / "data"
        for d in DATA_ROOT.iterdir()
        if d.is_dir() and not d.name.startswith(".") and d.name not in KEEP and (d / "data").is_dir()
    )


def leftovers(folder):
    return [p for p in folder.iterdir() if p.name != "__pycache__"]


def merge(old, new, move):
    """Move old's files that new doesn't have. Returns (number moved, identical clashes, different clashes)."""
    moved, same, different = 0, [], []
    for path in sorted(p for p in old.rglob("*") if not p.is_dir()):
        rel = path.relative_to(old)
        target = new / rel
        if target.exists():
            identical = target.is_file() and filecmp.cmp(path, target, shallow=False)
            (same if identical else different).append(rel)
            continue
        if any((new / parent).is_file() for parent in rel.parents):
            different.append(rel)  # a file in new has the name of a folder in old
            continue
        moved += 1
        if move:
            target.parent.mkdir(parents=True, exist_ok=True)
            path.rename(target)
    if move:
        for folder in sorted((p for p in old.rglob("*") if p.is_dir()), reverse=True):
            if not any(folder.iterdir()):
                folder.rmdir()
        if not any(old.iterdir()):
            old.rmdir()
    return moved, same, different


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
            moved, same, different = merge(old, new, move)
            print(f"{'merged' if move else 'would merge'}  {old} -> {new}: {moved} files")
            for clashes, what in ((same, "identical, so the old copy can go"), (different, "different; sort out by hand")):
                if clashes:
                    status = 1
                    print(f"       {len(clashes)} already there, {what}:")
                    print("".join(f"         {p}\n" for p in clashes[:SHOW]), end="")
                    if len(clashes) > SHOW:
                        print(f"         ... and {len(clashes) - SHOW} more")
        else:
            print(f"{'moved' if move else 'would move'}  {old} -> {new}")
            if move:
                new.parent.mkdir(exist_ok=True)
                old.rename(new)
        if move and not old.exists():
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
