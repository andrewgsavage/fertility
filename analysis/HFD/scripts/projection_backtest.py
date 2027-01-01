"""Backtest of the short-term projection models in common/projections.py from every jump-off year the data allow.

From each jump-off year the models see every country's data up to that year, and project 10 years on; the projection is compared with
what HFD (ONS for first births in England & Wales) now shows. The data are today's revised series, not those available at the time.
Errors are projected minus actual. For all births the UK is England & Wales here, whose series starts in 1938, not 1974.

`lead` is years after the jump-off; for a cohort outcome, when the cohort reaches the exact age, so childless at 40 at lead 5
is the cohort aged 35 at the jump-off. Models are compared on the same country-years within a comparison (COMPARISONS). Models end in
their kind of rate: _all births, _q1 (first births among childless women), _first (first births per woman).

Averages weight countries equally within a jump-off year, then years equally. Countries:
    fixed      only countries scored from every jump-off year of the period (from PANEL_START in the first; in the last, years
               whose outcome falls in PANEL_LAST_ACTUAL or earlier): the main tables
    all        every country available that year, so the mix changes
    ex ESP PRT all but Spain and Portugal, whose HFD first-birth rates and women by parity disagree (childlessness only)

Outputs (analysis/HFD/outputs/):
    projection_coverage.csv                 years and cohorts observed, by country
    projection_backtest_starts.csv          jump-off years scored, by country and outcome
    projection_backtest_periods.csv         errors by period of jump-off; leads 5 and 10
    projection_backtest_by_jump.csv         errors by single jump-off year, leads 5 and 10
    projection_backtest_error.csv           errors 10 years on by jump-off year, the same countries every year
    projection_backtest_by_country.csv      errors by country and period, leads 5 and 10
    projection_backtest_differences.csv     difference in absolute error between models, with block bootstrap intervals
    projection_backtest_ranking.csv         models ranked on all history and since 1990
    projection_benchmark.csv                % error in children per woman at 40, to set against Bohk-Ewald et al. 2018
    projection_by_share_observed.csv        cohort errors against the naive benchmark, by share of the figure already observed
    projection_own_ranges.csv               how often the models' own 50% and 80% ranges held the actual value
    projection_past_miss.csv                10th and 90th percentile of past errors, used by projection_forward.py
    projection_past_miss_coverage.csv       how often such a range, built only from errors known at the time, held the actual value

The past-miss range starts at jump-offs from 1990 because 10 or more countries have childlessness data by about then and it leaves out the baby
boom. That was chosen after seeing the backtest results.

Run: pixi run python analysis/HFD/scripts/projection_backtest.py [--cells FILE.csv] [--from-cells FILE.csv]
Takes about 6 to 8 minutes, nearly all in the projections. --cells also writes every cell (330 MB); --from-cells remakes the tables from that.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "3")  # before numpy: four workers share the machine
os.environ.setdefault("MKL_NUM_THREADS", "3")

import argparse
import itertools
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from common.paths import outputs_dir
from common.projections import COHORT_AGES, Context, load_countries, observed_outcomes, run

OUT = outputs_dir("HFD")
WORKERS = 4
BASIC = ["freeze", "trend", "average", "trendls", "naive"]  # naive: cohort outcomes only
COMPARISONS = {
    "all births": [f"{m}_all" for m in BASIC],
    "all births, with Bayesian": [f"{m}_all" for m in [*BASIC, "schmertmann"]],
    "all births, longest": ["freeze_all", "trend_all", "trendls_all", "naive_all"],
    "first births": [f"{m}_q1" for m in BASIC],
    "first births, with Bayesian": [f"{m}_q1" for m in [*BASIC, "schmertmann"]],
    "first births, two routes": [f"{m}_{k}" for k in ("q1", "first") for m in BASIC[:3]],
}
PERIODS = {"pre-1945": (0, 1944), "1945-59": (1945, 1959), "1960-74": (1960, 1974), "1975-89": (1975, 1989), "1990-99": (1990, 1999),
           "2000-09": (2000, 2009), "2010 on": (2010, 9999)}
PANEL_START = 1930
PANEL_LAST_ACTUAL = 2022
KEY_LEADS = (5, 10)
ERROR_LAST_JUMP = 2012  # its outcome falls in PANEL_LAST_ACTUAL
DOUBTFUL = ["ESP", "PRT"]
TREND_WINDOW = 5
MIN_COUNTRIES = 10  # in a jump-off year, for the windows "10+ countries" and "since 1990": the last years have one or two countries
PAST_MISS_FROM = 1990
PAST_MISS_SPAN = 35  # years of jump-offs from 1990 to the latest data: the same length of history at earlier jump-offs
GROUP = ["comparison", "outcome", "model", "lead"]
KEYS = ["code", "outcome", "jump", "lead"]


# ---- cells ----

_countries = None


def _start(countries):
    global _countries
    _countries = countries


def score(jump):
    """Every model in every country from one jump-off year."""
    past = Context(_countries, jump)
    return pd.concat([run(past, code) for code in _countries])


def project_all(countries, jumps):
    """Every projection from the given jump-off years, longest-running (latest) years first."""
    with ProcessPoolExecutor(WORKERS, initializer=_start, initargs=(countries,)) as pool:
        return pd.concat([f for f in pool.map(score, sorted(jumps, reverse=True)) if len(f)], ignore_index=True)


def add_actual(d, countries):
    d = d.merge(pd.concat([observed_outcomes(c) for c in countries.values()]), on=["code", "outcome", "year"])
    d["error"] = d.value - d.actual
    d["abs_error"] = d.error.abs()
    d["period"] = pd.cut(d.jump, [0, *(hi for _, hi in PERIODS.values())], labels=list(PERIODS)).astype(str)
    for c in ("code", "outcome", "model", "period"):
        d[c] = d[c].astype("category").cat.remove_unused_categories().astype(str)
    return d


def compare(d):
    """The cells of each comparison: those covered by every one of its models that gives the outcome."""
    sets = []
    for name, models in COMPARISONS.items():
        c = d[d.model.isin(models)]
        wanted = c.groupby("outcome").model.nunique()
        sets.append(c[c.groupby(KEYS).model.transform("size") == c.outcome.map(wanted)].assign(comparison=name))
    return pd.concat(sets, ignore_index=True)


def fixed_panel(d):
    """Cells of countries scored from every jump-off year of the period, at that outcome and lead."""
    lo = d.period.map({p: max(a, PANEL_START) for p, (a, _) in PERIODS.items()})
    hi = np.minimum(d.period.map({p: b for p, (_, b) in PERIODS.items()}), PANEL_LAST_ACTUAL - d.lead)
    d = d[d.jump.between(lo, hi)].assign(years=hi - lo + 1)
    return d[d.groupby([*GROUP, "period", "code"]).jump.transform("size") == d.years].drop(columns="years")


# ---- averages ----

def by_jump(d):
    return d.groupby([*GROUP, "jump"]).agg(mean_error=("error", "mean"), mean_abs_error=("abs_error", "mean"), median_abs_error=("abs_error", "median"),
                                           countries=("code", "size"), mean_actual=("actual", "mean"), share_observed=("share_observed", "mean")).reset_index()


def over_years(d, by):
    """Countries equally within a jump-off year, then years equally; the median is over all cells."""
    years = d.groupby([*by, "jump"]).agg(mean_error=("error", "mean"), mean_abs_error=("abs_error", "mean"), mean_actual=("actual", "mean"),
                                         share_observed=("share_observed", "mean"))
    out = years.groupby(by).mean()
    g = d.groupby(by)
    out["median_abs_error"] = g.abs_error.median()
    out["jump_years"], out["first_jump"], out["last_jump"] = g.jump.nunique(), g.jump.min(), g.jump.max()
    out["countries"], out["cells"] = g.code.nunique(), g.size()
    return out.reset_index()


def periods(d):
    d = d[d.lead.isin(KEY_LEADS) & d.outcome.str.match("tfr|child") & ~d.model.str.startswith("trendls") & (d.comparison != "all births, longest")]
    sets = {"fixed": fixed_panel(d), "all": d, "ex ESP PRT": d[d.outcome.str.startswith("childless") & ~d.code.isin(DOUBTFUL)]}
    return pd.concat([over_years(s, [*GROUP, "period"]).assign(countries_used=k) for k, s in sets.items()])


def error_by_year(d, lead=10):
    """Signed error by jump-off year over one set of countries, scored from every year shown. The years start where at least MIN_COUNTRIES are left,
    and end at ERROR_LAST_JUMP."""
    out = []
    d = d[(d.lead == lead) & (d.jump <= ERROR_LAST_JUMP) & ~d.model.str.startswith(("trendls", "naive"))]
    for (comparison, outcome), g in d[d.outcome.isin(["tfr", "children_40", "childless_40"]) & d.comparison.isin(
            ["all births", "first births", "all births, with Bayesian", "first births, with Bayesian"])].groupby(["comparison", "outcome"]):
        seen = g.groupby("jump").code.agg(set)
        common, first = None, None
        for year in range(ERROR_LAST_JUMP, seen.index.min() - 1, -1):
            left = seen.get(year, set()) & (common if common is not None else seen.get(year, set()))
            if len(left) < MIN_COUNTRIES:
                break
            common, first = left, year
        if first is not None:
            t = g[g.code.isin(common) & (g.jump >= first)].groupby(["model", "jump"]).agg(mean_error=("error", "mean"), mean_abs_error=("abs_error", "mean"))
            out.append(t.reset_index().assign(comparison=comparison, outcome=outcome, countries=len(common), codes=" ".join(sorted(common))))
    return pd.concat(out)


# ---- differences between models ----

def circular_blocks(n, length, draws, rng):
    """Row indexes of `draws` resampled series of n years, in blocks of `length` years that wrap round the end."""
    starts = rng.integers(0, n, (draws, -(-n // length)))
    return ((starts[:, :, None] + np.arange(length)) % n).reshape(draws, -1)[:, :n]


def sign_runs(x, shortest=3):
    """How many stretches of at least `shortest` years in a row share a sign."""
    runs = [len(list(g)) for _, g in itertools.groupby(np.sign(x))]
    return sum(r >= shortest for r in runs)


def pairs(models):
    """Each model against freezing and against the trend, and the two routes to childlessness against each other."""
    wanted = [(a, b) for b in models if b.startswith(("freeze_", "trend_")) for a in models if a.split("_")[1] == b.split("_")[1] and a != b]  # includes the naive benchmark
    wanted = [(a, b) for a, b in wanted if not (a.startswith("freeze_") and b.startswith("trend_"))]
    return wanted + [(a, a.replace("_q1", "_first")) for a in models if a.endswith("_q1") and a.replace("_q1", "_first") in models]


def differences(d, draws=4000):
    """Mean absolute error of model a minus model b, by window of jump-off years. Whole jump-off years are resampled, with all
    their countries, in blocks as long as the lead plus the trend's window, since errors closer than that share data.
    `blocks` is how many such blocks the years hold: with fewer than about 5 the interval is too narrow to rely on."""
    rows = []
    d = d[d.outcome.str.match("tfr|child")]
    sets = {"all": d, "ex ESP PRT": d[d.outcome.str.startswith("childless") & ~d.code.isin(DOUBTFUL)]}
    for used, s in sets.items():
        y = by_jump(s[s.lead.isin(KEY_LEADS)])
        for (comparison, outcome, lead), g in y.groupby(["comparison", "outcome", "lead"]):
            models = [m for m in COMPARISONS[comparison] if m in set(g.model)]
            table = g.pivot(index="jump", columns="model", values="mean_abs_error")
            signed = g.pivot(index="jump", columns="model", values="mean_error")
            n = g.groupby("jump").countries.first()
            length = lead + TREND_WINDOW
            for window, years in {"all history": n.index, "10+ countries": n.index[n >= MIN_COUNTRIES], "since 1990": n.index[(n.index >= 1990) & (n >= MIN_COUNTRIES)]}.items():
                if len(years) < 2:
                    continue
                index = circular_blocks(len(years), length, draws, np.random.default_rng(0))
                for a, b in pairs(models):
                    x = (table[a] - table[b]).loc[years].to_numpy()
                    lo, hi = np.quantile(x[index].mean(axis=1), [0.025, 0.975])
                    rows.append({"countries_used": used, "comparison": comparison, "outcome": outcome, "lead": lead, "window": window, "a": a, "b": b,
                                 "difference": x.mean(), "lo95": lo, "hi95": hi, "share_years_a_better": (x < 0).mean(), "first_jump": years.min(),
                                 "last_jump": years.max(), "jump_years": len(years), "blocks": len(years) / length, "block_years": length,
                                 "phases_of_difference": sign_runs(x), "phases_of_error_b": sign_runs(signed[b].loc[years])})
    return pd.DataFrame(rows)


def ranking(d):
    d = d[d.lead.isin(KEY_LEADS)]
    childless = d.outcome.str.startswith("childless")
    wide = d.groupby([*GROUP, "jump"]).code.transform("size") >= MIN_COUNTRIES
    out = []
    for used, s in {"all": d, "ex ESP PRT": d[childless & ~d.code.isin(DOUBTFUL)]}.items():
        for window, keep in {"all history": s.jump > 0, "10+ countries": wide, "since 1990": wide & (s.jump >= 1990)}.items():
            out.append(over_years(s[keep.reindex(s.index)], GROUP).assign(window=window, countries_used=used))
    out = pd.concat(out)
    out["rank"] = out.groupby(["countries_used", "window", "comparison", "outcome", "lead"]).mean_abs_error.rank().astype(int)
    return out


# ---- against the published comparison ----

def benchmark(d):
    """Mean absolute % error in children per woman at 40 by age at the jump-off (30-39 = leads 10 to 1), cells equally weighted as published, and
    only outcomes up to 2013, where the published test's data ended."""
    d = d[(d.comparison == "all births, with Bayesian") & (d.outcome == "children_40") & (d.jump >= 1990)]
    d = d.assign(pct=100 * d.error / d.actual, age=40 - d.lead)
    out = []
    for sample, s in {"outcomes to 2013": d[d.year <= 2013], "all outcomes": d, "jump-offs 2000-09": d[d.jump.between(2000, 2009)],
                      "jump-offs from 2010": d[d.jump >= 2010]}.items():
        for ages, g in [("30-39", s), *((str(a), x) for a, x in s.groupby("age"))]:
            m = g.groupby("model").pct
            out.append(pd.DataFrame({"mean_abs_pct_error": m.apply(lambda e: e.abs().mean()), "median_abs_pct_error": m.apply(lambda e: e.abs().median()),
                                     "rmse_pct": m.apply(lambda e: np.sqrt((e ** 2).mean())), "mean_pct_error": m.mean(), "cells": m.size(),
                                     "countries": g.groupby("model").code.nunique()}).reset_index().assign(sample=sample, age_at_jump=ages))
    return pd.concat(out)[["sample", "age_at_jump", "model", "mean_abs_pct_error", "median_abs_pct_error", "rmse_pct", "mean_pct_error", "cells", "countries"]]


# ---- is projecting a cohort worth it? ----

SHARES = [0, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0001]


def by_share_observed(d):
    """Errors in cohort outcomes by how much of the final figure the cohort already had at the jump-off (share of what it in fact ended with, so every
    model is scored on the same cohorts), against the naive benchmark. Jump-offs from 1990; `ratio` is the model's mean absolute
    error over the benchmark's, and `years_better` the share of jump-off years in which it is lower. Countries equally within a year, then years."""
    d = d[d.comparison.isin(["all births", "first births"]) & d.outcome.str.startswith("child") & (d.jump >= 1990)].copy()
    final = np.where(d.outcome.str.startswith("childless"), 1 - d.actual, d.actual)
    had = np.where(d.outcome.str.startswith("childless"), 1 - d.had, d.had)
    d["share"] = pd.cut((had / final).clip(0, 1), SHARES, right=False, labels=[f"{a:.0%}-{min(b, 1):.0%}" for a, b in zip(SHARES, SHARES[1:])]).astype(str)
    d["method"] = d.model.str.split("_").str[0]
    d["measure"] = d.outcome.str.split("_").str[0]
    out = []
    for ages, g in [("all", d), *((o.split("_")[1], x) for o, x in d.groupby("outcome"))]:
        by = ["measure", "share"]
        years = g.groupby([*by, "jump", "method"]).agg(e=("abs_error", "mean"), signed=("error", "mean"))
        wide, signed = years.e.unstack(), years.signed.unstack()
        cells = g[g.method == "naive"].groupby(by).agg(cells=("code", "size"), countries=("code", "nunique"), jump_years=("jump", "nunique"))
        for m in wide.columns:
            t = pd.DataFrame({"mean_abs_error": wide[m].groupby(by).mean(), "mean_error": signed[m].groupby(by).mean(), "naive_mean_abs_error": wide["naive"].groupby(by).mean(),
                              "years_better": (wide[m] < wide["naive"]).groupby(by).mean()})
            t["ratio"] = t.mean_abs_error / t.naive_mean_abs_error
            out.append(t.join(cells).reset_index().assign(age=ages, method=m))
    return pd.concat(out)


# ---- ranges ----

def own_ranges(d):
    """How often the ranges that come with the Bayesian model held the actual value."""
    d = d[d.p10.notna() & d.lead.isin(KEY_LEADS) & (d.comparison != "first births, two routes")]
    d = d.assign(inside_50=d.actual.between(d.p25, d.p75), inside_80=d.actual.between(d.p10, d.p90), below_80=d.actual < d.p10, above_80=d.actual > d.p90,
                 width_80=d.p90 - d.p10)
    cols = ["inside_50", "inside_80", "below_80", "above_80", "width_80"]
    out = []
    for used, s in {"fixed": fixed_panel(d), "all": d}.items():
        by = [*GROUP, "period"]
        t = s.groupby([*by, "jump"])[cols].mean().groupby(by).mean()
        t["countries"], t["jump_years"] = s.groupby(by).code.nunique(), s.groupby(by).jump.nunique()
        out.append(t.reset_index().assign(countries_used=used))
    return pd.concat(out)


def past_miss(d):
    """10th and 90th percentile of the signed errors of jump-offs since PAST_MISS_FROM, every country-year counting the same."""
    g = d[d.jump >= PAST_MISS_FROM].groupby(["model", "outcome", "lead"])
    return g.agg(error_p10=("error", lambda e: e.quantile(0.1)), error_p90=("error", lambda e: e.quantile(0.9)), mean_error=("error", "mean"), cells=("error", "size"),
                 countries=("code", "nunique"), first_jump=("jump", "min"), last_jump=("jump", "max")).reset_index()


def past_miss_cells(d):
    """For each jump-off from 2000, whether a past-miss range would have held the actual value, built from errors observable by the jump-off: those of jump-offs at
    least `lead` years before. History "since 1990" is the range as published, which at 2000 had almost nothing to go on; "same length" looks
    back as many years as the published one does now. At least 3 past jump-off years."""
    key = ["model", "outcome", "lead"]
    rows = []
    for k, g in d[(d.jump >= 2000 - PAST_MISS_SPAN) & d.outcome.str.match("tfr|child|rate")].groupby(key):
        jump, error = g.jump.to_numpy(), g.error.to_numpy()
        for t in np.unique(jump[jump >= 2000]):
            now = jump == t
            for history, first in {"since 1990": PAST_MISS_FROM, "same length": t - PAST_MISS_SPAN}.items():
                then = (jump >= first) & (jump + k[2] <= t)
                if len(np.unique(jump[then])) < 3:
                    continue
                lo, hi = np.quantile(error[then], [0.1, 0.9])
                e = error[now]
                rows.append(pd.DataFrame({"code": g.code.to_numpy()[now], "inside": (e >= lo) & (e <= hi), "actual_below": e > hi, "actual_above": e < lo,
                                          "width": hi - lo}).assign(**dict(zip(key, k)), jump=t, history=history))
    return pd.concat(rows, ignore_index=True)


def past_miss_coverage(d):
    """past_miss_cells by decade of jump-off, countries equally within a year, then years."""
    key = ["model", "outcome", "lead"]
    r = past_miss_cells(d)
    r["decade"] = np.where(r.jump < 2010, "2000s", "2010s")
    r = r[(r.jump <= PANEL_LAST_ACTUAL - r.lead) & (r.jump < 2020)]
    by = [*key, "history", "decade"]
    out = []
    years = r.groupby(by).jump.transform("nunique")
    for used, s in {"fixed": r[r.groupby([*by, "code"]).jump.transform("size") == years], "all": r}.items():
        t = s.groupby([*by, "jump"])[["inside", "actual_below", "actual_above", "width"]].mean().groupby(by).mean()
        g = s.groupby(by)
        t["countries"], t["jump_years"], t["first_jump"], t["last_jump"] = g.code.nunique(), g.jump.nunique(), g.jump.min(), g.jump.max()
        out.append(t.reset_index().assign(countries_used=used))
    return pd.concat(out)


# ---- coverage of the data ----

def coverage(countries):
    rows = []
    for code, c in countries.items():
        row = {"code": code}
        for kind, r in c.rates.items():
            row |= {f"{kind}_first_year": r.index.min(), f"{kind}_last_year": r.index.max(), f"{kind}_years": len(r)}
        for name, s in (("children", c.children), ("childless", c.childless)):
            for x in COHORT_AGES[name]:
                seen = s.index[s[x].notna()]
                if len(seen):
                    row |= {f"{name}_{x}_first_cohort": seen.min() + c.cohort_shift, f"{name}_{x}_last_cohort": seen.max() + c.cohort_shift}
        row["childless_source_1980_cohort"] = c.childless_source.get(1980)
        rows.append(row)
    return pd.DataFrame(rows).convert_dtypes()


def starts(d):
    d = d[d.outcome.str.match("tfr|child") & d.lead.isin(KEY_LEADS)]
    return d.groupby(["comparison", "outcome", "lead", "code"]).jump.agg(first_jump="min", last_jump="max", jump_years="nunique").reset_index()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cells", help="also write every cell to this CSV")
    parser.add_argument("--from-cells", help="use the cells in this CSV instead of projecting again")
    args = parser.parse_args()

    countries = load_countries(uk="GBRTENW")
    coverage(load_countries() | countries).to_csv(OUT / "projection_coverage.csv", index=False)
    if args.from_cells:
        cells = pd.read_csv(args.from_cells, low_memory=False)
    else:
        jumps = sorted(set().union(*(r.index for c in countries.values() for r in c.rates.values())))
        cells = add_actual(project_all(countries, jumps), countries)
    if args.cells:
        cells.round(5).to_csv(args.cells, index=False)
    d = compare(cells)
    key = d[d.lead.isin(KEY_LEADS)]
    headline = key[key.comparison.isin(["all births", "first births"]) & key.outcome.str.match("tfr|child.*_(40|50)") & ~key.model.str.startswith("trendls")]
    coverage_shown = past_miss_coverage(cells[cells.lead.isin(KEY_LEADS) & ~cells.method.isin(["trendls"])])
    tables = {
        "backtest_starts": starts(d),
        "backtest_periods": periods(d),
        "backtest_by_jump": by_jump(headline),
        "backtest_error": error_by_year(d),
        "backtest_by_country": over_years(headline, [*GROUP, "period", "code"]).drop(columns=["countries", "cells"]),
        "backtest_differences": differences(d),
        "backtest_ranking": ranking(d),
        "benchmark": benchmark(d),
        "by_share_observed": by_share_observed(d),
        "own_ranges": own_ranges(d),
        "past_miss": past_miss(cells),
        "past_miss_coverage": coverage_shown,
    }
    for name, t in tables.items():
        t.round(5 if name == "past_miss" else 4).to_csv(OUT / f"projection_{name}.csv", index=False)
    print(len(cells), "cells;", {k: len(t) for k, t in tables.items()})


if __name__ == "__main__":
    main()
