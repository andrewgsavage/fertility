"""Repo-root-anchored paths, so scripts give the same files whatever the working directory."""

import os
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
# Per-source analysis folders: analysis/<SOURCE>/scripts, outputs, intermediate.
ANALYSIS = REPO / "analysis"


def _main_checkout(repo):
    """The main checkout of a git worktree (repo itself if it isn't a worktree)."""
    git = repo / ".git"
    if not git.is_file():  # main checkout: .git is a folder
        return repo
    gitdir = pathlib.Path(git.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
    common = gitdir / "commondir"  # .git/worktrees/<name>/commondir -> ../..
    common = (gitdir / common.read_text(encoding="utf-8").strip()).resolve() if common.exists() else gitdir.parents[1]
    return common.parent


# Raw downloads live in one place shared by the main checkout and all its worktrees, so they
# are downloaded once and survive worktree cleanup. Set FERTILITY_DATA to keep them elsewhere.
DATA_ROOT = pathlib.Path(os.environ["FERTILITY_DATA"]) if os.environ.get("FERTILITY_DATA") else _main_checkout(REPO)
# Long-term storage on the HDD for data that has been used. common/archive_data.py moves folders there and leaves
# a link in data/, so scripts never need this path.
ARCHIVE_ROOT = pathlib.Path(os.environ.get("FERTILITY_ARCHIVE") or "G:/fertility_data")


def data_dir(folder):
    """<main checkout>/data/<folder> (downloaded inputs, not tracked in git).

    The folder may not exist yet: scripts that download create it. But if its files are still in the
    <folder>/data/ layout from before issue #132, raise, or a new download would split them between the two."""
    new, old = DATA_ROOT / "data" / folder, DATA_ROOT / folder / "data"
    if not new.exists() and (new.is_symlink() or new.is_junction()):
        raise FileNotFoundError(f"{new} is archived in {ARCHIVE_ROOT}, which can't be reached: is the drive connected?")
    if not new.exists() and old.is_dir():
        raise FileNotFoundError(f"{new} doesn't exist, but {old} does: move it with `pixi run python common/move_data.py --move`")
    return new


def outputs_dir(folder):
    """<repo>/analysis/<folder>/outputs (generated charts and tables, tracked in git)."""
    return ANALYSIS / folder / "outputs"


def intermediate_dir(folder):
    """<repo>/analysis/<folder>/intermediate (derived inputs shared between scripts, tracked in git
    but not published into the docs' _static like outputs/)."""
    return ANALYSIS / folder / "intermediate"
