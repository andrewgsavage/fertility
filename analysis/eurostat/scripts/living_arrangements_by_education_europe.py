"""Europe: where people aged 25-39 live, by education and sex, ESS rounds 1-11, 28 countries pooled.

Living with a partner, with parents (no partner), alone, and with a child, from ever_partnered.py. The estimates use the same
adjustment for the mix of countries and ages as ever_partnered_by_education.py, but keep people in education, so they match the
other countries in analysis/NSO/scripts/living_arrangements_by_education.py. `_working` is the check without them.
Round 1 doesn't say who else is in the household, so living with parents starts in round 2.
Its change over time is left out of the table because it disagrees with EU-SILC (see `check`).

Outputs: analysis/eurostat/outputs/living_arrangements_by_education_europe*.csv and .html; prints the docs' table and the comparisons
with Eurostat. Inputs for those (not tracked in git): data/eurostat/ilc_lvps08.csv (EU-SILC) and lfst_hhinded_alone.csv (EU-LFS), from
https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_hhinded/A.M+F.Y25-49.ED0-2+ED3_4+ED5-8+TOTAL.A_CPL+A1_NCH+TOTAL.THS_PER.?format=SDMX-CSV&startPeriod=2006
"""

import sys

import pandas as pd

from _common import DATA, OUTDIR
from ever_partnered import EDU, REGIONS, load
from ever_partnered_by_education import LABEL, MID, MIN_N, PERIODS, grid, shares

NAME = "living_arrangements_by_education_europe"
MEASURES = {"with_parents": ("parents", "living with parents"), "alone": ("alone", "living alone"), "couple": ("partner", "living with a partner"),
            "child_home": ("kid", "living with a child")}
BANDS = {"25–34": (25, 34), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
SEXES = ["Women", "Men"]
YEAR = {r: 2000 + 2 * r for r in range(1, 10)} | {10: 2021, 11: 2023}


def estimates(d):
    return pd.concat([shares(d[(d.sex == s) & d.agea.between(lo, hi)], m).assign(outcome=m, sex=s, band=b)
                      for s in SEXES for b, (lo, hi) in BANDS.items() for m in MEASURES], ignore_index=True).assign(mid=lambda t: t.period.map(MID))


def by_region(d):
    """The same at 25-34 within each region, and the share at each level (pooled survey weights)."""
    q = d[d.agea.between(25, 34)]
    t = pd.concat([shares(q[(q.sex == s) & (q.region == g)], m).assign(outcome=m, sex=s, region=g) for s in SEXES for g in REGIONS for m in MEASURES],
                  ignore_index=True).assign(mid=lambda x: x.period.map(MID))
    w = q.dropna(subset=["edu", "period"]).groupby(["sex", "region", "period", "edu"]).pspwght.sum()
    m = (100 * w / w.groupby(level=[0, 1, 2]).transform("sum")).rename("value").reset_index()
    return t, m.assign(mid=m.period.map(MID), n=1000, lo=m.value, hi=m.value)


def mix(d):
    """Share at each level: the mean of the four regions, so it doesn't move with the countries taking part."""
    out = []
    for b, (lo, hi) in BANDS.items():
        q = d[d.agea.between(lo, hi)].dropna(subset=["edu", "period"])
        w = q.groupby(["sex", "period", "region", "edu"]).pspwght.sum()
        m = (100 * w / w.groupby(level=[0, 1, 2]).transform("sum")).groupby(level=[0, 1, 3]).mean().rename("value").reset_index()
        out.append(m.assign(band=b))
    m = pd.concat(out, ignore_index=True)
    return m.assign(mid=m.period.map(MID), n=1000, lo=m.value, hi=m.value)


def compare(e, published, first, last):
    """Mean level gap by round and mean change between two sets of rounds, ESS and a published series, same countries."""
    e["pub"] = [published.get((c.replace("GR", "EL").replace("GB", "UK"), YEAR[r]), float("nan")) for c, r in zip(e.cntry, e.essround)]
    e = e.dropna()
    a, b = [e[e.essround.isin(x)].groupby("cntry")[["ess", "pub"]].mean() for x in (first, last)]
    c = (b - a).dropna()
    gap = (e.ess - e["pub"]).groupby(e.essround).mean().round(1).to_dict()
    return f"change ESS {c.ess.mean():+.1f}, published {c['pub'].mean():+.1f} ({len(c)} countries, s.e. of difference {(c.ess - c['pub']).std() / len(c) ** 0.5:.1f}); gap by round {gap}"


def by_country(q, m):
    return q.dropna(subset=[m]).groupby(["cntry", "essround"]).apply(lambda g: 100 * (g[m] * g.pspwght).sum() / g.pspwght.sum(), include_groups=False).rename("ess").reset_index()


def check():
    """A parent at home at 25-34 against EU-SILC, and living alone at 25-49 by education against the EU-LFS."""
    d = load(25, 49)
    s = pd.read_csv(DATA / "ilc_lvps08.csv")
    s = s[(s.age == "Y25-34") & (s.sex == "T")].set_index(["geo", "TIME_PERIOD"]).OBS_VALUE
    print("With parents 25-34:", compare(by_country(d[d.agea.le(34)], "parent_home"), s, (5, 6), (9, 10, 11)))
    for g, countries in REGIONS.items():
        print(f"With parents 25-34, {g}:", compare(by_country(d[d.agea.le(34) & d.cntry.isin(countries)], "parent_home"), s, (5, 6), (9, 10, 11)))
    f = pd.read_csv(DATA / "lfst_hhinded_alone.csv").pivot_table(index=["sex", "isced11", "geo", "TIME_PERIOD"], columns="phhcomp", values="OBS_VALUE")
    for m, c in {"alone": "A1_NCH", "couple": "A_CPL"}.items():
        share = 100 * f[c] / f.TOTAL
        for g, countries in REGIONS.items():
            q = d[d.cntry.isin(countries) & ~d.cntry.isin(["DK", "SE"])]
            print(f"{m} 25-49, {g}:", compare(by_country(q, m), 100 * f[c].groupby(level=[1, 2, 3]).sum().loc["TOTAL"] / f.TOTAL.groupby(level=[1, 2, 3]).sum().loc["TOTAL"], (5, 6), (9, 10, 11)))
        for sex in SEXES:
            for e, code in {"Low": "ED0-2", "Medium": "ED3_4", "High": "ED5-8"}.items():
                q = d[(d.sex == sex) & (d.edu == e) & ~d.cntry.isin(["DK", "SE"])]
                print(f"{m} 25-49, {sex}, {e}:", compare(by_country(q, m), share.loc[("F" if sex == "Women" else "M", code)], (5, 6), (9, 10, 11)))


def table(groups, first, last):
    """Markdown rows of the first and last period, with the change and its 95% interval."""
    print("| | Education | With parents | Alone | With a partner | With a child | Share of group |\n|---|---|--:|--:|--:|--:|--:|")
    for label, t, m in groups:
        for e in EDU:
            cells = []
            for o in MEASURES:
                y = t[(t.edu == e) & (t.outcome == o)]
                v = y[y.kind == "share"].set_index("period").value
                if y[y.period.isin([first, last]) & (y.kind == "share")].n.min() < MIN_N:
                    cells.append("–")
                    continue
                c = y[y.kind == "change"].iloc[0]
                change = "" if o == "with_parents" else f" ({round(c.value) or 0:+d} ± {(c.hi - c.lo) / 2:.0f})"
                cells.append(f"{v[first]:.0f} → {v[last]:.0f}{change}")
            v = m[m.edu == e].set_index("period").value
            print(f"| {label} | {LABEL[e]} | {' | '.join(cells)} | {v[first]:.0f} → {v[last]:.0f} ({round(v[last] - v[first]) or 0:+d}) |".replace("-", "−").replace("+0", "0"))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = load(25, 39)
    for p, (lo, hi) in PERIODS.items():
        d.loc[d.essround.between(lo, hi), "period"] = p
    t, m = estimates(d), mix(d)
    t.round(3).to_csv(OUTDIR / f"{NAME}.csv", index=False)
    estimates(d[~d.enrolled]).round(3).to_csv(OUTDIR / f"{NAME}_working.csv", index=False)
    m.round(3).to_csv(OUTDIR / f"{NAME}_mix.csv", index=False)
    check()
    ages = [f"ages {b}" for b in list(BANDS)[1:]]
    band = lambda c: c.removeprefix("ages ")
    for o, (name, title) in MEASURES.items():
        grid(t, SEXES, ages, lambda t, r, c, o=o: t[(t.kind == "share") & (t.outcome == o) & (t.sex == r) & (t.band == band(c))],
             f"Europe: {title}, by education", f"{NAME}_{name}.html")
    grid(m, SEXES, ages, lambda t, r, c: t[(t.sex == r) & (t.band == band(c))], "Europe: share of people at each level of education", f"{NAME}_share.html")
    rt, rm = by_region(d)
    rt.round(3).to_csv(OUTDIR / f"{NAME}_regions.csv", index=False)
    rm.round(3).to_csv(OUTDIR / f"{NAME}_regions_mix.csv", index=False)
    for o, (name, title) in MEASURES.items():
        grid(rt, SEXES, list(REGIONS), lambda t, r, c, o=o: t[(t.kind == "share") & (t.outcome == o) & (t.sex == r) & (t.region == c)],
             f"Europe, ages 25–34: {title}", f"{NAME}_regions_{name}.html")
    grid(rm, SEXES, list(REGIONS), lambda t, r, c: t[(t.sex == r) & (t.region == c)],
         "Europe, ages 25–34: share at each level", f"{NAME}_regions_share.html")
    first, last = "2010–12", "2018–24"
    table([(f"{s} {b}", t[(t.sex == s) & (t.band == b)], m[(m.sex == s) & (m.band == b)]) for s in SEXES for b in list(BANDS)[1:]], first, last)
    table([(f"{s} {g}", rt[(rt.sex == s) & (rt.region == g)], rm[(rm.sex == s) & (rm.region == g)]) for s in SEXES for g in REGIONS], first, last)


if __name__ == "__main__":
    main()
