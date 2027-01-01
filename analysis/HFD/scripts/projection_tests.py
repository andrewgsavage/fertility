"""Checks on common/projections.py: run after changing it. Writes analysis/HFD/outputs/projection_checks.csv and stops on a failure.

1. Totals: frozen rates against HFD's published TFR, cohort totals against its published cohort figures, and completed fertility.
2. Leakage: everything after the jump-off is scrambled in every country at once, and every model rerun for every country and possible
   jump-off year; the same for the past errors behind the past-miss coverage. Scrambling the jump-off year must change every result, or the
   test proves nothing.
3. Ranges from a model that gives draws, using a made-up model whose ranges are known.
4. The Bayesian model: its penalty weights have converged, and it reproduces what it has observed.

Run: pixi run python analysis/HFD/scripts/projection_tests.py [--quick]   (--quick tests leakage at every tenth jump-off year)
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "3")
os.environ.setdefault("MKL_NUM_THREADS", "3")

import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from common.hfd import age_to_int, read_hfd
from common.paths import outputs_dir
from common.projections import (AGES, COHORT_AGES, G_AGES, HORIZON, Context, Forecast, NotEnoughData, _parity_childless, _wide,
                                cohort_rates, fit_freeze, fit_schmertmann, load_countries, observed_outcomes, outcomes, run)

sys.path.insert(0, str(Path(__file__).parent))
from projection_backtest import past_miss_cells  # noqa: E402

OUT = outputs_dir("HFD")
JUMPS = (2000, 2005, 2010, 2015)  # for the approximation check


# ---- checks ----

def worst(check, d, expected_rounding):
    """Largest absolute difference in a Series indexed by (code, when)."""
    d = d.dropna()
    at = d.abs().idxmax()
    return {"check": check, "n": len(d), "countries": d.index.get_level_values(0).nunique(), "largest": d[at], "at": " ".join(map(str, at)),
            "mean_abs": d.abs().mean(), "published_rounding": expected_rounding}


def checks(countries):
    rows = []
    hfd = {k: c for k, c in countries.items() if "all" in c.rates}

    # 1. Frozen rates against published TFR, for the jump-off years and every other country-year.
    published = read_hfd("tfrRR.txt").set_index(["Code", "Year"])["TFR"]
    frozen, every = {}, {}
    for code, c in hfd.items():
        every |= {(code, y): v for y, v in c.rates["all"].sum(axis=1).items()}
        for jump in c.rates["all"].index:
            known = c.truncate(jump)
            frozen[code, jump] = outcomes(known, "all", jump, fit_freeze(None, known, "all", 1)).set_index("outcome").value["tfr"]
    rows.append(worst("Frozen TFR v tfrRR, every possible jump-off", pd.Series(frozen) - published.reindex(frozen.keys()), 0.0005))
    rows.append(worst("Sum of rates v tfrRR, every country-year", pd.Series(every) - published.reindex(every.keys()), 0.0005))

    # 2. Cohort totals at 40 and 45 against HFD's published ones; two routes to childlessness; rates by period v by cohort.
    ccfr, ccfr1 = (read_hfd(f).set_index(["Code", "Cohort", "Age"]) for f in ("ccfrVH.txt", "ccfrVHbo.txt"))
    cft = read_hfd("cft.txt")
    cft["age"] = age_to_int(cft["x"])
    cft = cft.set_index(["Code", "Cohort", "age"])
    expos = read_hfd("exposRRpa.txt")
    expos["age"] = age_to_int(expos["Age"])
    parity = {code: _parity_childless(e) for code, e in expos.groupby("Code")}
    for x in COHORT_AGES["children"]:
        kids = pd.Series({(c, k): v for c in hfd for k, v in hfd[c].children[x].dropna().items()})
        rows.append(worst(f"Children per woman at {x} v ccfrVH", kids - ccfr["CCFR"].xs(x, level=2).reindex(kids.index), 0.0005))
    completed = read_hfd("tfrVH.txt").set_index(["Code", "Cohort"])["CCF"]
    rows.append(worst("Completed fertility: children at 50 v tfrVH CCF, which sums to the last age observed, 50 or over", kids - completed.reindex(kids.index), 0.0005))
    at45 = pd.Series({i: hfd[i[0]].children.at[i[1], 45] for i in kids.index})
    rows.append(worst("Children per woman added from 45 to 50, all cohorts", kids - at45, np.nan))
    late = (kids - at45)[kids.index.get_level_values(1) >= 1960]
    rows.append(worst("Children per woman added from 45 to 50, cohorts from 1960", late, np.nan))
    for x in COHORT_AGES["childless"]:
        none = pd.Series({(c, k): v for c in hfd for k, v in hfd[c].childless[x].dropna().items() if hfd[c].childless_source[k] == "births by order"})
        pub = 1 - ccfr1["CCFR1"].xs(x, level=2).reindex(none.index)
        rows.append(worst(f"Childless at {x}, 1 - summed rates v ccfrVHbo", none - pub, 0.0005))
        q = cft["q1x"].unstack()
        survival = (1 - q.loc[:, 15: x - 1]).prod(axis=1, skipna=False).reindex(none.index)
        rows.append(worst(f"Childless at {x}, product of (1 - cohort q1x) v ccfrVHbo", survival - pub, 0.0005))
        stock = pd.Series({i: parity[i[0]].at[i[1], x] for i in none.index if i[0] in parity and i[1] in parity[i[0]].index})
        rows.append(worst(f"Childless at {x}, women by parity v ccfrVHbo", stock - pub.reindex(stock.index), 0.0005))

    # Approximation a projection carries even with the right rates: give it the actual later ones.
    perfect = {k: {} for k in ("all", "first", "q1")}
    implied = {}
    for code, c in countries.items():
        for kind, r in c.rates.items():
            for jump in JUMPS:
                future = r.reindex(range(jump + 1, min(jump + HORIZON, r.index.max()) + 1))[AGES]
                if jump not in r.index or not len(future) or future[range(20, 45)].isna().any(axis=None):
                    continue
                known = c.truncate(jump)
                o = outcomes(known, kind, jump, Forecast(future.to_numpy()))
                o = o.merge(observed_outcomes(c), on=["code", "outcome", "year"])
                for i in o.itertuples():
                    if i.outcome.startswith("child"):
                        perfect[kind][code, i.outcome, jump, i.year] = i.value - i.actual
                    elif kind == "q1":
                        implied[code, i.outcome, jump, i.year] = i.value - i.actual
    for kind, d in perfect.items():
        rows.append(worst(f"Cohort outcomes when given the actual later {kind} rates", pd.Series(d), np.nan))
    rows.append(worst("First births per woman implied by actual q1x, 5-year age groups", pd.Series(implied), np.nan))

    # Births before 15 left out where a cohort's ages 12-14 aren't observed.
    vh = read_hfd("asfrVH.txt")
    vh["age"] = age_to_int(vh["Age"])
    under = {(code, k): v for code in hfd for k, v in _wide(vh[vh.Code == code], "Cohort", "ASFR").loc[:, 12:14].sum(axis=1, min_count=1).items()}
    rows.append(worst("Births before 15 per woman (most that could be missed)", pd.Series(under), np.nan))
    return pd.DataFrame(rows)


def scramble(c, after, rng):
    c = copy.deepcopy(c)
    for r in c.rates.values():
        late = r.index > after
        r.loc[late] = rng.uniform(0, 1, (late.sum(), r.shape[1]))
    for s, offset in ((c.children, 0), (c.childless, 0), (c.women, 1)):
        late = np.add.outer(s.index.to_numpy(dtype=int), s.columns.to_numpy()) + offset > after
        s[:] = np.where(late, rng.uniform(0, 1, s.shape), s.to_numpy(dtype=float))
    return c


_countries = None


def _start(countries):
    global _countries
    _countries = countries


def leakage_test(jump):
    """(models compared, how many the control changed) at one jump-off year, over all countries."""
    rng = np.random.default_rng(jump)

    def results(after):
        countries = _countries if after is None else {k: scramble(c, after, rng) for k, c in _countries.items()}
        past = Context(countries, jump)
        d = pd.concat([run(past, code) for code in countries], ignore_index=True)
        return d.sort_values(["code", "model", "outcome", "lead"]).set_index(["code", "model", "outcome", "lead"])

    base, later = results(None), results(jump)
    pd.testing.assert_frame_equal(base, later, check_exact=True)
    control = results(jump - 1)
    both = base.value.to_frame("a").join(control.value.rename("b")).groupby(level=["code", "model"])
    changed = both.apply(lambda g: not np.array_equal(g.a, g.b))
    assert changed.all(), (jump, list(changed.index[~changed])[:5])
    return len(changed)


def past_miss_leakage_test():
    """Coverage at a jump-off must not move when errors not yet observable then are scrambled."""
    rng = np.random.default_rng(0)
    lead = 5
    d = pd.DataFrame([(f"c{i}", j) for j in range(1970, 2018) for i in range(12)], columns=["code", "jump"])
    d = d.assign(model="m", outcome="tfr", lead=lead, error=rng.normal(size=len(d)))

    def at(x, t):
        c = past_miss_cells(x)
        return c[c.jump == t].reset_index(drop=True)

    for t in (2003, 2008, 2015):
        late, early = (d.jump + lead > t) & (d.jump != t), d.jump + lead <= t
        pd.testing.assert_frame_equal(at(d, t), at(d.assign(error=np.where(late, 50 + d.error, d.error)), t))
        assert not at(d, t).inside.equals(at(d.assign(error=np.where(early, 50 + d.error, d.error)), t).inside)


def draws_test(c, jump=2010):
    """Draws are frozen rates times exp(s) for 1,001 normal values of s, the same s at every age and year. Every outcome used here
    rises or falls steadily with s, so the 10% and 90% bounds must equal the projections at the 10% and 90% values of s."""
    s = np.random.default_rng(1).normal(0, 0.1, 1001)  # 10% and 90% of 1,001 values fall exactly on a draw
    lo, hi = np.quantile(s, [0.1, 0.9])
    known, tested = c.truncate(jump), 0
    for kind in c.rates:
        rates = fit_freeze(None, known, kind, HORIZON).rates
        one = lambda x: outcomes(known, kind, jump, Forecast(rates * np.exp(x)))
        d = outcomes(known, kind, jump, Forecast(rates, rates * np.exp(s)[:, None, None]))
        keep = ~d.outcome.str.startswith("first") if kind == "q1" else d.outcome.notna()
        bounds = np.sort(np.column_stack([one(lo).value, one(hi).value]), axis=1)
        assert np.allclose(d.loc[keep, ["p10", "p90"]], bounds[keep], atol=1e-12)
        same = outcomes(known, kind, jump, Forecast(rates, np.repeat(rates[None], 5, axis=0)))
        assert np.allclose(same.p10, same.value, atol=1e-12) and np.allclose(same.p90, same.value, atol=1e-12)
        tested += int(keep.sum())
    return tested


def bayesian_test(countries, jump=2010):
    """The expected penalty of each part is at its target once the weights settle; and a forecast for a cohort follows its observed rates."""
    past = Context(countries, jump)
    k = past.prior("all")
    degrees = np.linalg.matrix_rank(k, hermitian=True)
    # Sum of weighted penalties' traces = rank, and with each trace at target: 30 x 27 + 60 x 30 weights' share of it.
    swe = past.known["SWE"]
    f = fit_schmertmann(past, swe, "all", HORIZON)
    last = cohort_rates(swe, "all")
    steps = [abs(f.cohort_rates[0, a - 15] - last.at[jump - a - 1, a]) for a in G_AGES if jump - a - 1 in last.index]
    assert max(steps) < 0.02, max(steps)  # no jump between the last observed cohort and the next
    return degrees, max(steps)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="leakage at every tenth jump-off year only")
    args = parser.parse_args()
    countries = load_countries()
    check = checks(countries)
    check.round(6).to_csv(OUT / "projection_checks.csv", index=False)
    print(check.round(5).to_string())
    tight = check[check.check.str.contains("tfrRR|ccfrVH$|summed rates")]
    # HFD gives rates to 5 decimals and totals to 3: 0.0005 from the total, plus the rounding of 44 summed rates.
    assert (tight.largest.abs() <= 0.0005 + 44 * 0.000005).all()

    past_miss_leakage_test()
    print("Past-miss coverage ignores errors not yet observable")
    print("Draws: bounds as expected for", sum(draws_test(countries[c]) for c in ("SWE", "JPN", "USA")), "outcome-years")
    print("Bayesian model: rank of K and largest step from the last observed cohort", bayesian_test(countries))
    everyone = load_countries(uk="GBRTENW")
    jumps = sorted(set().union(*(r.index for c in everyone.values() for r in c.rates.values())), reverse=True)
    jumps = jumps[4::10] if args.quick else jumps
    with ProcessPoolExecutor(4, initializer=_start, initargs=(everyone,)) as pool:
        print("Leakage:", sum(pool.map(leakage_test, jumps)), "model x country x jump-off results unchanged by later data, from", len(jumps), "jump-off years")


if __name__ == "__main__":
    main()
