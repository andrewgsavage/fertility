"""Does ethnicity or country of birth explain why births fell more in US states where coupling fell more?

Three tests on the change from 2010-2012 to 2017-2019 and to 2022-2024, by age band, weighted by women:
  1. Controls: the coupling slope with each state's starting shares of Hispanic, Black, Asian and foreign-born
     women, and the changes in the Hispanic and foreign-born shares, held constant.
  2. Expected from make-up: the change in births each state would have had if every origin x birthplace group had
     the national birth rate (ACS) in each period, so only its make-up differs. The rest of the change is set
     against the change in coupling, which is itself measured against what the make-up would give.
  3. Within one group: US-born white women, and US-born women of other origins, with coupling from one random half
     of the survey and births from the other, so that shared sampling error can't create a link.
Total births are from birth certificates (birth_rates_by_state_us.csv), except in test 3, where they are ACS.

Output: analysis/ACS/outputs/coupling_vs_births_by_state_origin_us_stats.csv
"""

import coupling_vs_births_by_state_us as base
import numpy as np
import pandas as pd

from common.paths import outputs_dir

OUT = outputs_dir("ACS")
GROUP = ["origin", "born"]
PERIODS = {"early": base.EARLY, "mid": base.MID, "late": base.LATE}
KEY = ["state", "band"]


def load():
    a = pd.read_csv(OUT / "coupling_by_state_origin_us.csv")
    a["births"] = a.births_coupled + a.births_uncoupled
    a["period"] = a.year.map({y: k for k, ys in PERIODS.items() for y in ys})
    return a


def shares(a):
    t = a.groupby(["period", *KEY]).women.sum()
    out = {o: 100 * a[a.origin == o].groupby(["period", *KEY]).women.sum() / t for o in ("Hispanic", "Black", "Asian")}
    out["abroad"] = 100 * a[a.born == "abroad"].groupby(["period", *KEY]).women.sum() / t
    return pd.DataFrame(out).fillna(0)


def expected(a):
    """Coupling (%) and births per 1,000 from each state's make-up and national rates for each group."""
    n = a.groupby(["period", "band", *GROUP])[["women", "coupled", "births"]].sum()
    n = pd.DataFrame({"c": 100 * n.coupled / n.women, "f": 1000 * n.births / n.women})
    w = a.groupby(["period", *KEY, *GROUP]).women.sum().rename("w").reset_index()
    w = w.merge(n.reset_index(), on=["period", "band", *GROUP])
    s = w.assign(c=w.c * w.w, f=w.f * w.w).groupby(["period", *KEY])[["w", "c", "f"]].sum()
    return pd.DataFrame({"couple": s.c / s.w, "births": s.f / s.w})


def within(a, mask, k, band):
    x = a[mask & (a.band == band)]
    g = x.groupby(["period", "state", "half"])[["women", "coupled", "births", "n"]].sum()
    c, f = (100 * g.coupled / g.women).unstack("half"), (1000 * g.births / g.women).unstack("half")
    n = g.n.groupby(["period", "state"]).sum()
    keep = n.unstack("period")[["early", k]].min(axis=1) >= 600  # women in the sample in each period
    keep = keep[keep].index
    dc = (c.loc[k] - c.loc["early"]).loc[keep]
    df = (100 * (f.loc[k] / f.loc["early"] - 1)).loc[keep].replace([np.inf, -np.inf], np.nan).dropna()
    dc = dc.loc[df.index]
    w = g.women.groupby(["period", "state"]).sum().loc["early"].loc[df.index]
    r = np.mean([base.corr(dc[i], df[1 - i], w) for i in (0, 1)])
    rel_c, rel_f = base.corr(dc[0], dc[1], w), base.corr(df[0], df[1], w)
    slope = np.mean([base.ols(df[1 - i].to_numpy(), [dc[i]], w)[0][1] for i in (0, 1)])
    boot, rng = [], np.random.default_rng(1)
    for _ in range(2000):
        s = rng.integers(0, len(w), len(w))
        boot.append(np.mean([base.corr(dc[i].to_numpy()[s], df[1 - i].to_numpy()[s], w.to_numpy()[s])
                             for i in (0, 1)]))
    lo, hi = np.nanpercentile(boot, [2.5, 97.5])
    return {"n": len(w), "r": r, "lo": lo, "hi": hi, "reliability_couple": rel_c, "reliability_births": rel_f,
            "slope": slope}


def main():
    a = load()
    d = pd.read_csv(OUT / "coupling_vs_births_by_state_us.csv").rename(columns={"state": "name", "fips": "state"})
    sh, ex = shares(a), expected(a)
    rows = []
    for band in base.BANDS:
        g = d[d.band == band].set_index("state")
        s = {p: sh.loc[p].xs(band, level="band").loc[g.index] for p in PERIODS}
        e = {p: ex.loc[p].xs(band, level="band").loc[g.index] for p in PERIODS}
        for k in ("mid", "late"):
            for sample in ("all", "without California", "unweighted"):
                m = (g.name != "California") if sample == "without California" else g.name.notna()
                h, w = g[m], g.women_early[m] if sample != "unweighted" else pd.Series(1.0, g.index)
                x, y = h[f"couple_change_{k}"], h[f"asfr_change_{k}"]
                s0, ds = s["early"][m], (s[k] - s["early"])[m]
                base_x = [h[f"degree_change_{k}"], h.asfr_early]
                mix = [s0.Hispanic, s0.Black, s0.Asian, s0.abroad, ds.Hispanic, ds.abroad]
                for name, extra in (("coupling only", []), ("degree and starting births", base_x),
                                    ("ethnicity and birthplace", mix), ("all controls", base_x + mix)):
                    b, se = base.ols(y.to_numpy(), [x, *extra], w)
                    rows.append({"test": name, "to": k, "sample": sample, "band": band, "slope": b[1], "se": se[1]})
                ey = 100 * (e[k].births / e["early"].births - 1)[m]
                ec = (e[k].couple - e["early"].couple)[m]
                rx, ry = x - ec, y - ey
                b, se = base.ols(ry.to_numpy(), [rx], w)
                lo, hi = base.interval(rx, ry, w)
                rows.append({"test": "net of make-up", "to": k, "sample": sample, "band": band, "slope": b[1],
                             "se": se[1], "r": base.corr(rx, ry, w), "lo": lo, "hi": hi,
                             "r_expected_vs_actual_births": base.corr(ey, y, w),
                             "mean_expected_births_change": np.average(ey, weights=w), "sd_expected": ey.std()})
            us = a.born != "abroad"
            for name, mask in (("US-born white", us & (a.origin == "White")),
                               ("US-born, other origins", us & (a.origin != "White")),
                               ("born in the state, white", (a.born == "this state") & (a.origin == "White"))):
                rows.append({"test": f"within {name}", "to": k, "sample": "all", "band": band,
                             **within(a, mask, k, band)})
    out = pd.DataFrame(rows)
    out.round(4).to_csv(OUT / "coupling_vs_births_by_state_origin_us_stats.csv", index=False)
    with pd.option_context("display.width", 220, "display.max_rows", 300, "display.max_columns", 30):
        print(out.sort_values(["band", "to", "sample"], kind="stable").round(2).to_string(index=False))
        n = a.groupby(["period", "band", "origin"])[["women", "coupled", "births"]].sum()
        t = pd.DataFrame({"couple": 100 * n.coupled / n.women, "births": 1000 * n.births / n.women,
                          "share": 100 * n.women / n.women.groupby(["period", "band"]).transform("sum")})
        print(t.unstack("period").round(1))


if __name__ == "__main__":
    main()
