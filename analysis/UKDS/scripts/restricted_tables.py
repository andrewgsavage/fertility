"""Reading and tabulating shared by the scripts here, which a person runs on UK Data Service files that AI tools may
not open (research/restricted-data.md). Messages name variables from public code, never files or values."""

import numpy as np
import pandas as pd

from common.paths import intermediate_dir
from common.restricted import MIN_CELL, suppress

BANDS = [(16, 19), (20, 24), (25, 29), (30, 34), (35, 39), (40, 44)]
LABELS = [f"{a}-{b}" for a, b in BANDS]
SEXES = {1: "Men", 2: "Women"}
THIRDS = ["Lowest third", "Middle third", "Highest third"]
KEYS = ["period", "sex", "age", "breakdown", "group"]
CHUNK = 20_000  # rows; the files are wide


class Problem(Exception):
    """Something the person can pass on; its message never quotes data."""


def variables(path):
    """The file's variables, as {lower-case name: name}."""
    with pd.io.stata.StataReader(path) as reader:
        return {n.lower(): n for n in reader.variable_labels()}


def read(path, wanted, required=(), prefix=""):
    """Columns of a file under our own names. wanted: {our name: [possible names, best first]}.

    prefix is added to every name except those the file has without it, such as pidp."""
    names = variables(path)
    used = {k: next((names[n] for o in options for n in (prefix + o, o) if n in names), None) for k, options in wanted.items()}
    missing = [" or ".join(wanted[k]) for k in required if used[k] is None]
    if missing:
        raise Problem(f"no {', '.join(missing)}")
    used = {k: v for k, v in used.items() if v}
    with pd.read_stata(path, columns=list(dict.fromkeys(used.values())), convert_categoricals=False,
                       convert_dates=False, chunksize=CHUNK) as reader:
        d = pd.concat(list(reader), ignore_index=True)
    return pd.DataFrame({k: d[v] for k, v in used.items()})


def band(age):
    """Age band labels, blank outside them."""
    cut = pd.cut(age, [a - 1 for a, _ in BANDS] + [BANDS[-1][1]], labels=LABELS)
    return cut.astype(object).where(cut.notna())


def thirds(values, weight, by):
    """Each value's weighted third within the groups of by. Equal values stay together."""
    out = pd.Series(None, index=values.index, dtype=object)
    for _, v in values.dropna().groupby([b[values.notna()] for b in by]):
        v = v.sort_values(kind="stable")
        w = weight[v.index]
        below = (w.cumsum() - w).groupby(v).transform("min") / w.sum()
        out[v.index] = np.array(THIRDS, dtype=object)[(below * 3).astype(int).clip(0, 2)]
    return out


def quantile(y, w, p):
    """The value below which a weighted share p of y lies."""
    order = np.argsort(y.to_numpy(), kind="stable")
    below = np.cumsum(w.to_numpy()[order])
    return float(y.to_numpy()[order][min(np.searchsorted(below, p * below[-1]), len(y) - 1)])


def median(y, weight, person):
    """Weighted median, rounded to 100 so that it isn't one person's answer, with a standard error from the quantiles 1.96
    standard errors of a share either side (Woodruff's method)."""
    y, w = y.astype(float), weight / weight.sum()
    half = 1.96 * float(np.sqrt((w.groupby(person).sum() ** 2).sum())) * 0.5
    low, high = quantile(y, w, 0.5 - half), quantile(y, w, 0.5 + half)
    n = int(person.nunique())
    return dict(unit="median pounds", value=round(quantile(y, w, 0.5), -2), se=round((high - low) / 3.92, -1),
                count=n // 2, n=n)


def estimate(y, weight, person, unit):
    """Weighted mean of y with a standard error that allows for weights and for a person counted more than once.

    n and count are people, not rows, so that suppression counts people. An average over a large group reveals nobody
    even if nearly all of them have some, so for averages the count stays clear of the rule on people left out."""
    if unit == "median pounds":
        return median(y, weight, person)
    y, w = y.astype(float), weight / weight.sum()
    mean = float((w * y).sum())
    se = float(np.sqrt(((w * (y - mean)).groupby(person).sum() ** 2).sum()))
    scale = 100 if unit == "percent" else 1
    n, count = int(person.nunique()), int(person[y > 0].nunique())
    if unit != "percent":
        count = min(count, n - MIN_CELL)
    return dict(unit=unit, value=round(scale * mean, 1), se=round(scale * se, 1), count=count, n=n)


def rows(d, measures, breakdown, unit="percent"):
    """One row per period, sex, age band, group and measure. d needs period, sex, band, weight and person."""
    out = []
    keys = ["period", "sex", "band"] + ([breakdown] if breakdown != "all" else [])
    for key, g in d.dropna(subset=keys).groupby(keys):
        for m in measures:
            known = g[g[m].notna()]
            if len(known):
                out.append(dict(period=key[0], sex=key[1], age=key[2], breakdown=breakdown,
                                group=key[3] if breakdown != "all" else "All", measure=m,
                                **estimate(known[m], known.weight, known.person, unit)))
    return out


def finish(table):
    """The disclosure-checked table: small cells blank, and the smallest other group if only one is."""
    t = suppress(pd.DataFrame(table), [], KEYS, columns=("value", "se"))
    for _, g in t[t.breakdown != "all"].groupby(["period", "sex", "age", "breakdown", "measure"]):
        if g.suppressed.sum() == 1 and len(g) > 1:
            i = g[~g.suppressed].n.idxmin()
            t.loc[i, ["value", "se"]] = np.nan
            t.loc[i, "suppressed"] = True
    # Likewise for both sexes together, if only one sex is blank.
    for _, g in t.groupby(["period", "age", "breakdown", "group", "measure", "unit"]):
        both = g.index[g.sex == "Both"]
        if len(both) and g[g.sex != "Both"].suppressed.sum() == 1:
            t.loc[both, ["value", "se"]] = np.nan
            t.loc[both, "suppressed"] = True
    print(f"  {len(t)} figures, {int(t.suppressed.sum())} blanked because they rest on too few people")
    return t


def compare(table):
    """Print how far coupling and having children are from the Labour Force Survey table in the repo."""
    path = intermediate_dir("ONS") / "lfs_living_arrangements.csv"
    if not path.exists():
        return
    lfs = pd.read_csv(path)
    lfs = lfs[(lfs.breakdown == "all") & lfs.percent.notna()]
    t = table[(table.breakdown == "all") & table.value.notna() & table.age.isin(["20-24", "25-29", "30-34", "35-39"])]
    print("  Points above or below the Labour Force Survey, average of ages 20-39:")
    for measure in ("partner", "dependent_child"):
        gaps = {}
        for r in t[t.measure == measure].itertuples():
            years = lfs.year.between(*map(int, r.period.split("-")))
            same = lfs[years & (lfs.sex == r.sex) & (lfs.age == r.age) & (lfs.measure == measure)]
            if len(same):
                gaps.setdefault(r.period, []).append(r.value - same.percent.mean())
        if gaps:
            print(f"    {measure}: " + ", ".join(f"{p} {np.mean(g):+.1f}" for p, g in sorted(gaps.items())))


def stata_files(folder):
    """Every Stata file under a study's folder."""
    if not folder.is_dir():
        raise Problem(f"no folder called {folder.name}")
    found = sorted(p for p in folder.rglob("*") if p.suffix.lower() == ".dta" and "checked" not in p.parts)
    if not found:
        raise Problem("no Stata files. Unzip the download first")
    return found
