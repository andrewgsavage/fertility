"""Move raw data that has been used from the SSD (data/) to long-term storage on the HDD, and back.

    pixi run archive-data                          # folders by size, when last added to, and where they are
    pixi run archive-data NSO/col statcan/gss2006  # move these to G:/fertility_data/<same path>
    pixi run archive-data --restore NSO/col        # bring one back to the SSD

A directory link (a junction on Windows) is left at data/<path>, so data_dir() and every script, in any worktree
or branch, read the files at the same path as before, only slower. New files saved there also go to the HDD.

Every file is copied and compared by hash before the original is removed. If a file is open, or the folder changes
during the copy, the folder stays where it was. Folders added to in the last 2 days are refused without --force,
because a session may still be working on them. Set FERTILITY_ARCHIVE to archive somewhere other than G:/fertility_data.
"""

import argparse
import datetime
import hashlib
import os
import pathlib
import shutil
import stat as modes
import sys
import time

from common.paths import ARCHIVE_ROOT, DATA_ROOT

DATA = DATA_ROOT / "data"
RECENT_DAYS = 2
SHOW_MB = 100  # the listing leaves out smaller folders
ASIDE = ".archiving"  # the original, between the swap and its deletion
PARTIAL = ".partial"  # a copy that isn't complete and checked yet


class Refused(Exception):
    """Nothing was moved, and the reason why."""


def is_link(path):
    return os.path.islink(path) or os.path.isjunction(path)


def make_link(link, target):
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))  # unlike a symlink, needs no admin rights
    else:
        os.symlink(target, link, target_is_directory=True)


def remove_link(link):
    """Remove the link only, never what it points to."""
    if os.path.isjunction(link):
        os.rmdir(link)
    else:
        os.unlink(link)


def delete(folder):
    """Delete a folder, including read-only files, which Windows refuses to delete as they are."""

    def writable(function, path, error):
        if not isinstance(error, PermissionError):
            raise error
        os.chmod(path, modes.S_IWRITE | modes.S_IREAD)
        function(path)

    shutil.rmtree(folder, onexc=writable)


def delete_moved(old, new):
    """Delete the original once its checked copy is in use. A failure here doesn't undo the move."""
    try:
        delete(old)
    except OSError as error:
        print(f"moved, but couldn't delete all of {old} ({error}). {new} has every file: delete the rest by hand")


def snapshot(folder):
    """{relative path: (size, modified time)} for every file, {relative path: None} for every folder."""
    found = {}

    def fail(error):
        raise error

    for root, dirs, files in os.walk(folder, onerror=fail):
        for name in dirs + files:
            path = pathlib.Path(root, name)
            if is_link(path):
                raise Refused(f"{path} is a link: part of this folder is already archived. Restore that first")
        for name in dirs:
            found[pathlib.Path(root, name).relative_to(folder)] = None
        for name in files:
            path = pathlib.Path(root, name)
            stat = path.stat()
            found[path.relative_to(folder)] = (stat.st_size, stat.st_mtime_ns)
    return found


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "blake2b").digest()


def copy_checked(source, target):
    """Copy source to target, which must not exist, comparing every file. Returns source's snapshot."""
    partial = target.with_name(target.name + PARTIAL)
    for path in (target, partial):
        if os.path.lexists(path):
            raise Refused(f"{path} already exists. Check what it holds and move it away first")
    before = snapshot(source)
    size = sum(s[0] for s in before.values() if s)
    target.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(target.parent).free < size + 2**30:
        raise Refused(f"not enough space for {size / 2**30:.1f} GB at {target.parent}")
    partial.mkdir()
    try:
        for rel, is_file in before.items():
            if not is_file:
                (partial / rel).mkdir(parents=True, exist_ok=True)
        for rel, is_file in before.items():
            if is_file:
                shutil.copy2(source / rel, partial / rel)
                if digest(source / rel) != digest(partial / rel):
                    raise Refused(f"the copy of {source / rel} differs from the original")
        partial.rename(target)
    except BaseException:
        delete(partial)
        raise
    return before


def resolve(name):
    """(path under data/, path in the archive) for a name such as NSO/col or data/NSO/col."""
    rel = pathlib.PurePath(name.replace("\\", "/"))
    if rel.parts[:1] == ("data",):
        rel = rel.relative_to("data")
    if rel.is_absolute() or rel.drive or not rel.parts or ".." in rel.parts:
        raise Refused("give a folder inside data/, such as NSO/col")
    path = DATA / rel
    for parent in path.parents:
        if parent == DATA:
            break
        if is_link(parent):
            raise Refused(f"{parent} is archived as a whole")
    return path, ARCHIVE_ROOT / rel


def last_added(folder):
    """When the newest file arrived. Unzipped files keep old modified times, so use the creation time too."""
    newest = 0
    for root, _, files in os.walk(folder):
        for name in files:
            stat = os.stat(os.path.join(root, name))
            newest = max(newest, stat.st_mtime, getattr(stat, "st_birthtime", 0))
    return newest


def archive(name, force=False):
    source, target = resolve(name)
    if is_link(source):
        raise Refused("already archived")
    if not source.is_dir():
        raise Refused(f"{source} is not a folder (single files can't be archived, only folders)")
    if not ARCHIVE_ROOT.is_dir():
        raise Refused(f"{ARCHIVE_ROOT} not found: is the drive connected?")
    if not force and time.time() - last_added(source) < RECENT_DAYS * 86400:
        raise Refused(f"files were added in the last {RECENT_DAYS} days. Use --force if nothing is working on it")
    aside = source.with_name(source.name + ASIDE)
    if os.path.lexists(aside):
        raise Refused(f"{aside} is left from an interrupted run. Check it against {source} first")
    before = copy_checked(source, target)
    try:
        source.rename(aside)  # Windows refuses this while any file inside is open
    except OSError as error:
        delete(target)
        raise Refused(f"a file in it is in use ({error.strerror})") from error
    try:
        if snapshot(aside) != before:
            raise Refused("its files changed during the copy")
        make_link(source, target)
    except BaseException:
        aside.rename(source)
        delete(target)
        raise
    delete_moved(aside, target)
    return sum(s[0] for s in before.values() if s)


def restore(name):
    link, stored = resolve(name)
    if not is_link(link):
        raise Refused("not archived")
    if not stored.is_dir() or not os.path.samefile(link, stored):
        raise Refused(f"{link} doesn't lead to {stored}: is the drive connected?")
    fresh = link.with_name(link.name + ".restored")
    before = copy_checked(stored, fresh)
    if snapshot(stored) != before:
        delete(fresh)
        raise Refused("its files changed during the copy")
    remove_link(link)
    try:
        fresh.rename(link)
    except BaseException:
        make_link(link, stored)
        raise
    delete_moved(stored, link)
    return sum(s[0] for s in before.values() if s)


def listing():
    """Folders directly in data/ and one level down, largest first."""
    sizes, newest = {}, {}
    archived = []
    for root, dirs, files in os.walk(DATA):
        here = pathlib.Path(root)
        for d in [d for d in dirs if is_link(here / d)]:
            archived.append((here / d).relative_to(DATA))
            dirs.remove(d)
        parts = here.relative_to(DATA).parts
        for name in files if parts else ():
            stat = os.stat(here / name)
            added = max(stat.st_mtime, getattr(stat, "st_birthtime", 0))
            for depth in range(1, min(len(parts), 2) + 1):
                key = "/".join(parts[:depth])
                sizes[key] = sizes.get(key, 0) + stat.st_size
                newest[key] = max(newest.get(key, 0), added)
    print(f"On the SSD, {DATA} (folders over {SHOW_MB} MB):\n")
    print(f"{'GB':>6}  {'last added':10}  folder")
    for key, size in sorted(sizes.items(), key=lambda kv: -kv[1]):
        if size >= SHOW_MB * 2**20:
            recent = "  (recent)" if time.time() - newest[key] < RECENT_DAYS * 86400 else ""
            print(f"{size / 2**30:6.1f}  {datetime.date.fromtimestamp(newest[key])}  {key}{recent}")
    print(f"\nArchived in {ARCHIVE_ROOT}:" + ("" if archived else " nothing"))
    for rel in sorted(archived):
        print(f"  {rel.as_posix()}{'' if (DATA / rel).is_dir() else '  (not reachable: is the drive connected?)'}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folders", nargs="*", help="folders inside data/, such as NSO/col")
    parser.add_argument("--restore", action="store_true", help="move them back to the SSD")
    parser.add_argument("--force", action="store_true", help="archive even if files were added recently")
    args = parser.parse_args(argv)
    if not args.folders:
        listing()
        return 0
    status = 0
    for name in args.folders:
        try:
            size = restore(name) if args.restore else archive(name, args.force)
            print(f"{'restored' if args.restore else 'archived'}  {name} ({size / 2**30:.1f} GB)", flush=True)
        except (Refused, OSError) as error:
            status = 1
            print(f"not moved  {name}: {error}", flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main())
