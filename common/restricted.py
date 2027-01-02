"""Shared rules for scripts a person runs on survey files whose licence keeps them from AI tools
(UK Data Service, ICPSR). research/restricted-data.md has the method and each provider's terms.

    folder = check_folder(args.folder)     # refuses an agent, the repo and synced folders
    table = suppress(rows, ADDITIVE)       # blanks small cells, and what would reveal them
    write_checked(table, folder, "x.csv")  # <folder>/checked/x.csv, for the person to look at and copy
"""

import os
import re
import sys
from pathlib import Path

import pandas as pd

from common.paths import ARCHIVE_ROOT, DATA_ROOT, REPO

MIN_CELL = 10  # people behind a published figure, and behind its complement (UK Data Service advises 10, minimum 3)
MIN_N = 100  # people in the group a percentage is taken of
AGENT_VARIABLES = ("CLAUDECODE", "AI_AGENT")  # set in the shells of coding agents
SYNCED = ("onedrive", "dropbox", "google drive", "googledrive", "icloud")


def check_folder(folder):
    """The resolved folder, or exit if an agent is running this or the files are somewhere they shouldn't be."""
    if any(os.environ.get(v) for v in AGENT_VARIABLES):
        sys.exit("The licence keeps these files from AI tools: a person has to run this, in their own terminal "
                 "(research/restricted-data.md). Agents: don't work around this.")
    folder = Path(folder).resolve()
    if not folder.is_dir():
        sys.exit(f"{folder} is not a folder.")
    if any(folder.is_relative_to(root.resolve()) for root in (REPO, DATA_ROOT, ARCHIVE_ROOT)):
        sys.exit("Keep the files outside the repo and its data archive: they can't be redistributed, and agents read the repo.")
    if any(s in part.lower() for part in folder.parts for s in SYNCED):
        sys.exit("Keep the files out of folders that sync to a cloud service.")
    return folder


def codes_labelled(path, variable, wanted, unwanted=None):
    """Codes of a Stata variable whose value label matches the pattern wanted and not unwanted, ignoring case.

    For a code that no public guide gives. The labels stay in the person's own session: print only whether any was found."""
    with pd.io.stata.StataReader(path) as reader:
        every = reader.value_labels()  # also opens the file, which fills in the two lists below
        labels = every.get(dict(zip(reader._varlist, reader._lbllist)).get(variable), {})
    return [code for code, text in labels.items()
            if re.search(wanted, str(text), re.I) and not (unwanted and re.search(unwanted, str(text), re.I))]


def suppress(table, additive, keys, columns=("percent", "se"), parts=()):
    """Blank the columns of rows resting on too few people, and enough others that they can't be worked out.

    table: one row per keys + measure, with count (people counted) and n (people in the group), unweighted.
    additive: sets of measures where any one follows from the others, such as shares that add up to 100.
    parts: lists of (breakdown, group) that add up to another published group. If one is blank because it rests on fewer than
    MIN_CELL people, the next smallest is blanked too. Needs breakdown and group in keys.
    Returns the table with count dropped, n rounded to 10 and a suppressed column."""
    t = table.reset_index(drop=True).copy()
    small = t[["count"]].assign(rest=t.n - t["count"]).min(axis=1)
    hide = (small < MIN_CELL) | (t.n < MIN_N)
    sums = []  # rows where any one follows from the others
    for _, group in t.groupby(list(keys), dropna=False):
        for measures in additive:
            members = group.index[group.measure.isin(measures)]
            if len(members) == len(measures):
                sums.append(members)
    wholes = []  # rows for the parts of one published group
    if parts:
        label = pd.Series(list(zip(t.breakdown, t.group)), index=t.index)
        rest = [k for k in keys if k not in ("breakdown", "group")] + ["measure"]
        wholes = [g.index for p in parts for _, g in t[label.isin(p)].groupby(rest, dropna=False) if len(g) > 1]
    changed = True
    while changed:  # blanking a row for one reason can leave a single gap somewhere else
        changed = False
        for members, limit in [*((m, float("inf")) for m in sums), *((m, MIN_CELL) for m in wholes)]:
            hidden = hide[members]
            if hidden.sum() == 1 and small[members][hidden].iloc[0] < limit:
                hide[small[members][~hidden].idxmin()] = True
                changed = True
    t.loc[hide, list(columns)] = float("nan")
    t["n"] = (t.n / 10).round().astype(int) * 10
    t["suppressed"] = hide
    return t.drop(columns="count")


def write_checked(table, folder, name):
    """Write a disclosure-checked table to <folder>/checked/, the only files to copy into the repo."""
    out = folder / "checked" / name
    try:
        out.parent.mkdir(exist_ok=True)
        table.to_csv(out, index=False)
    except OSError as e:
        sys.exit(f"Couldn't write {out} ({type(e).__name__}). Close it if it's open, and run this again.")
    return out
