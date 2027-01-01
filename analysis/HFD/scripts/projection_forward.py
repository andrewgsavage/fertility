"""Projections 10 years on from each country's own latest data, for countries with data to MIN_LAST_YEAR or later. Run projection_backtest.py first.

Childlessness uses the probability of a first birth among childless women (route "q1"); where that isn't available to MIN_LAST_YEAR, first births per
woman (route "first"). Each country is projected from what all countries had observed by its own last year, as in the backtest.

past_miss_lo and past_miss_hi are the projection less the 90th and 10th percentile of the same model's signed errors at that lead, over all
countries and jump-offs from 1990, kept within what is possible (see limits). They show how far past projections missed, and are not
probabilities. The _raw columns are the same before those limits.

Outputs (analysis/HFD/outputs/):
    projection_forward_children.csv, projection_forward_childless.csv
                                    children per woman and share childless by exact age, by cohort: observed from 1960, then each model
    projection_forward_years.csv    TFR and birth rates by age, by year: observed from 2000, then each model
    projection_forward_checks.csv   results that look implausible or impossible; nothing is altered
    projection_notes.txt

Run: pixi run python analysis/HFD/scripts/projection_forward.py
"""

import numpy as np
import pandas as pd

from common.country_names import COUNTRY_NAMES
from common.paths import outputs_dir
from common.projections import LABELS, Context, load_countries, observed_outcomes, run

OUT = outputs_dir("HFD")
MIN_LAST_YEAR = 2022  # an older start misses falls already published: projection_since_published.py
NAMES = COUNTRY_NAMES | {"FRATNP": "France"}
HIDDEN = ["trendls", "naive"]  # sensitivity version and benchmark, left out of the outputs
NOTES = """Past-miss ranges (past_miss_lo, past_miss_hi)
Projected value less the 90th and the 10th percentile of the model's signed errors (projected minus actual) at the same number of years ahead,
all countries pooled, from jump-offs since 1990. The start year was chosen after seeing the backtest results: 10 or more countries have childlessness
data by about 1990, and it leaves out the baby boom. They describe how far these models missed before and are not probabilities.
projection_past_miss_coverage.csv gives how often ranges built the same way, from errors known at the time, held what happened.

Models
Freeze, trend, Bayesian completion, and their equal-weight average. A fourth model, which drew past 10-year changes at random (Hellstrand et al. 2020),
was dropped after the backtest had been seen.
The Bayesian model needs about 35 years of data, so the average has two members in these countries:
{two}

Limits on the past-miss ranges, for display
Children per woman: not below the children the cohort already had at the last observation. Childless: not above the share still childless then, nor below 0.
TFR and birth rates: not below 0. past_miss_lo_raw and past_miss_hi_raw have no limits. Ends moved by a limit:
{clipped}

Countries
Only those whose HFD series reaches {min_year} or later. The rest are in the backtest.

HFD rates are today's revised series, not those available in the jump-off years.
"""


def project(countries, min_last_year=MIN_LAST_YEAR):
    last = {}  # (code, kind) -> jump-off
    for code, c in countries.items():
        recent = [k for k in ("all", "q1", "first") if (c.last_year(k) or 0) >= min_last_year]
        for kind in recent:
            if not (kind == "first" and "q1" in recent):
                last[code, kind] = c.last_year(kind)
    frames = []
    for jump in sorted(set(last.values())):
        past = Context(countries, jump)
        frames += [run(past, code, kinds=(kind,)) for (code, kind), t in last.items() if t == jump]
    return pd.concat([f for f in frames if len(f)], ignore_index=True), last


def limits(d):
    """Keep the past-miss ranges within what is possible; the originals go to _raw columns."""
    d["past_miss_lo_raw"], d["past_miss_hi_raw"] = d.past_miss_lo, d.past_miss_hi
    children, childless = d.outcome.str.startswith("children_"), d.outcome.str.startswith("childless_")
    low = np.where(children, d.had, 0.0)
    high = np.where(childless, d.had, np.inf)
    d["past_miss_lo"], d["past_miss_hi"] = d.past_miss_lo.clip(low, high), d.past_miss_hi.clip(low, high)
    return d


def clip_counts(d):
    """Ranges whose lower or upper end a limit moved, for the models shown."""
    d = d[~d.method.isin(HIDDEN) & d.past_miss_lo_raw.notna()]
    d = d.assign(measure=d.outcome.str.replace(r"^(children|childless)_(\d+)$", r"\1 by \2", regex=True).str.replace(r"^rate_.*", "birth rates by age", regex=True),
                 lo=(d.past_miss_lo - d.past_miss_lo_raw).abs() > 1e-9, hi=(d.past_miss_hi - d.past_miss_hi_raw).abs() > 1e-9)
    d = d[~d.measure.str.startswith("first")]
    out = d.groupby("measure").agg(ranges=("lo", "size"), lower_end=("lo", "sum"), upper_end=("hi", "sum"))
    a = d[d.method == "average"].groupby("measure").agg(average_ranges=("lo", "size"), average_lower=("lo", "sum"), average_upper=("hi", "sum"))
    return out.join(a)


def two_members(d):
    """Countries whose average leaves out the Bayesian model, by kind of rate."""
    d = d[d.outcome.isin(["tfr", "childless_40"])]
    has = d[d.method == "schmertmann"].groupby("outcome").code.agg(set)
    return {label: sorted(NAMES[c] for c in set(d[d.outcome == o].code) - has[o]) for o, label in (("tfr", "all births"), ("childless_40", "childlessness"))}


def checks(d, latest):
    """Implausible or impossible results, one row each: what, where, and the numbers."""
    found = []

    def add(problem, rows, **extra):
        found.append(rows.assign(problem=problem, **extra)[["problem", "code", "method", "kind", "outcome", "year", "lead", "value", "reference", "past_miss_lo", "past_miss_hi"]])

    d = d[d.method != "naive"].merge(latest, on=["code", "outcome"], how="left").rename(columns={"actual": "reference"})
    tfr = d[d.outcome == "tfr"]
    add("TFR below 0.7", tfr[tfr.value < 0.7])
    add("TFR changes by over 20% from the latest", tfr[(tfr.value / tfr.reference - 1).abs() > 0.2])
    rate = d[d.outcome.str.startswith("rate") & (d.outcome != "rate_15_19")]
    add("Birth rate under 2 per 1,000 or under a third of the latest", rate[(rate.value < 0.002) | (rate.value < rate.reference / 3)])
    c = d[d.outcome.str.startswith("childless_4")]
    add("Childlessness 7+ points from the last observed cohort", c[(c.value - c.reference).abs() > 0.07])
    c = d[d.outcome.str.startswith("children_")]
    add("Past-miss range below children the cohort already has", c.assign(reference=c.had)[c.past_miss_lo_raw < c.had - 1e-9])
    c = d[d.outcome.str.startswith("childless_")]
    add("Past-miss range above the share still childless at the jump-off", c.assign(reference=c.had)[c.past_miss_hi_raw > c.had + 1e-9])
    wide = d[d.outcome.str.startswith("child")].assign(age=d.outcome.str.split("_").str[1], measure=d.outcome.str.split("_").str[0])
    both = wide[wide.measure == "children"].merge(wide[wide.measure == "childless"][["code", "method", "age", "year", "value"]], on=["code", "method", "age", "year"], suffixes=("", "_none"))
    add("Fewer children per woman than women with a child", both.assign(reference=1 - both.value_none)[both.value < 1 - both.value_none])
    return pd.concat(found)


def main():
    countries = load_countries()
    d, last = project(countries)
    miss = pd.read_csv(OUT / "projection_past_miss.csv")
    d = d.merge(miss[["model", "outcome", "lead", "error_p10", "error_p90"]], on=["model", "outcome", "lead"], how="left")
    d["past_miss_lo"], d["past_miss_hi"] = d.value - d.error_p90, d.value - d.error_p10
    d = limits(d)
    shown = d[~d.method.isin(HIDDEN)]
    seen = pd.concat([observed_outcomes(c).assign(shift=c.cohort_shift) for c in countries.values()])
    used = {(code, "children" if kind == "all" else "childless") for code, kind in last}
    route = {(code, "children" if kind == "all" else "childless"): kind for code, kind in last}

    past = seen.assign(measure=seen.outcome.str.split("_").str[0], value=seen.actual)
    cohorts = past[past.measure.str.startswith("child")].copy()
    cohorts["age"] = cohorts.outcome.str.split("_").str[1].astype(int)
    cohorts["cohort"] = cohorts.year - cohorts.age + cohorts["shift"]
    cohorts = cohorts[(cohorts.cohort >= 1960) & np.array([k in used for k in zip(cohorts.code, cohorts.measure)])].assign(method="observed", share_observed=1.0)
    ahead = shown[shown.outcome.str.startswith("child")].copy()
    ahead["measure"], ahead["age"] = ahead.outcome.str.split("_").str[0], ahead.outcome.str.split("_").str[1].astype(int)
    cohorts = pd.concat([cohorts, ahead], ignore_index=True)
    cohorts["route"] = [route[k] for k in zip(cohorts.code, cohorts.measure)]
    cohorts["country"] = cohorts.code.map(NAMES)
    cohorts["year_reached"], cohorts["cohort"] = cohorts.year, cohorts.cohort.astype(int)
    cols = ["country", "code", "cohort", "age", "measure", "method", "value", "share_observed", "past_miss_lo", "past_miss_hi", "past_miss_lo_raw", "past_miss_hi_raw", "year_reached", "lead", "route"]
    for measure, t in cohorts[cols].rename(columns={"method": "model"}).sort_values(["country", "age", "cohort", "model"]).astype({"lead": "Int64"}).groupby("measure"):
        t.round(4).to_csv(OUT / f"projection_forward_{measure}.csv", index=False)

    years = pd.concat([past[(past.year >= 2000) & past.outcome.str.match("tfr|rate") & past.code.isin({c for c, _ in last})].assign(method="observed"),
                       shown[shown.outcome.str.match("tfr|rate")]], ignore_index=True)
    years["country"] = years.code.map(NAMES)
    cols = ["country", "code", "year", "outcome", "method", "value", "past_miss_lo", "past_miss_hi", "past_miss_lo_raw", "past_miss_hi_raw", "lead"]
    years[cols].rename(columns={"method": "model", "outcome": "measure"}).sort_values(["country", "measure", "year", "model"]).astype({"lead": "Int64"}).round(4).to_csv(
        OUT / "projection_forward_years.csv", index=False)

    latest = seen.sort_values("year").groupby(["code", "outcome"]).tail(1)[["code", "outcome", "actual"]]
    c = checks(d, latest)
    c[c.method != "trendls"].round(4).to_csv(OUT / "projection_forward_checks.csv", index=False)
    clipped, two = clip_counts(d), two_members(d)
    notes = NOTES.format(two="\n".join(f"{k}: {', '.join(v)}" for k, v in two.items()), clipped=clipped.to_string(), min_year=MIN_LAST_YEAR)
    print(clipped.to_string(), two, sep="\n")
    (OUT / "projection_notes.txt").write_text(notes + "\n" + "\n".join(f"{k}: {v}" for k, v in LABELS.items()) + "\n", encoding="utf-8", newline="\n")
    print(len(cohorts), "cohort rows,", len(years), "year rows")
    print(c.groupby("problem").agg(rows=("code", "size"), countries=("code", "nunique"), models=("method", lambda m: sorted(set(m)))).to_string())


if __name__ == "__main__":
    main()
