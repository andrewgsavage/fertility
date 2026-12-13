"""Less sex against births + abortions (known pregnancies): the abortion section of docs/background/sex-vs-births.md.

For women in an age group, with `active` the share sexually active:
    births = active x (pregnancies / active) x (share of pregnancies not aborted)
Prints only; the charts, of births, are in sex_vs_births.py.
Pregnancies are live births + induced abortions per 1,000 women.

Sexual activity: research/data/survey_*.csv. Pregnancies: analysis/eurostat/outputs/young_pregnancy_rates.csv and, for the US,
research/data/guttmacher_us_births_abortions.csv (guttmacher_us.py).

Two tests:
  hbsc()      change and two-way fixed-effects panel, girls/boys aged 15 who have had sex against pregnancies under 20
  segments()  steps between successive rounds of the same national survey against pregnancies at the same ages

Run from the repo root: pixi run python analysis/SURVEYS/scripts/sex_vs_pregnancies.py
"""

import sys

import numpy as np
import pandas as pd

from common.paths import REPO
from sexual_inactivity import NSFG_NONE, midpoint, never_series, read

DATA = REPO / "research" / "data"
OUTCOMES = {"preg": "Births + abortions", "birth": "Births", "abort": "Abortions"}
COLORS = {"active": "#d62728", "preg": "#4c72b0", "birth": "#7f7f7f", "kept": "#dd8452", "per_active": "#4c72b0"}
RNG = np.random.default_rng(0)


# --- pregnancies -------------------------------------------------------------

def pregnancies():
    d = pd.read_csv(REPO / "analysis" / "eurostat" / "outputs" / "young_pregnancy_rates.csv")
    return d[d.country != "United States"]


def rate(d, country, ages):
    """Births and abortions per 1,000 women over several age groups, by year."""
    g = d[(d.country == country) & d.age.isin(ages)].groupby("year")
    s = g[["births", "abortions", "women"]].sum()[g.size() == len(ages)]
    b, a = 1000 * s.births / s.women, 1000 * s.abortions / s.women
    return pd.DataFrame(dict(birth=b, abort=a, preg=b + a))


def us_rate(age):
    d = pd.read_csv(DATA / "guttmacher_us_births_abortions.csv")
    d = d[d.age == age].set_index("year")
    return pd.DataFrame(dict(birth=d.birth_rate, abort=d.abortion_rate, preg=d.birth_rate + d.abortion_rate))


def near(r, year, tol=1):
    """Row for the year, or the nearest within tol (the later one on a tie)."""
    for k in sorted(range(-tol, tol + 1), key=lambda k: (abs(k), -k)):
        if int(year) + k in r.index:
            return r.loc[int(year) + k], int(year) + k
    return None, None


# --- statistics --------------------------------------------------------------

def corr(x, y, n=5000):
    """Pearson r, 95% percentile bootstrap interval over observations."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    i = RNG.integers(0, len(x), (n, len(x)))
    a, b = x[i] - x[i].mean(1, keepdims=True), y[i] - y[i].mean(1, keepdims=True)
    with np.errstate(invalid="ignore"):
        r = (a * b).sum(1) / np.sqrt((a ** 2).sum(1) * (b ** 2).sum(1))
    return np.corrcoef(x, y)[0, 1], *np.nanpercentile(r, [2.5, 97.5])


def corr_clustered(x, y, group, n=5000):
    """Pearson r, 95% interval from resampling whole series."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    idx = [np.flatnonzero(np.asarray(group) == g) for g in pd.unique(np.asarray(group))]
    boot = []
    for _ in range(n):
        i = np.concatenate([idx[k] for k in RNG.integers(0, len(idx), len(idx))])
        boot.append(np.corrcoef(x[i], y[i])[0, 1])
    return np.corrcoef(x, y)[0, 1], *np.nanpercentile(boot, [2.5, 97.5])


def fmt(t):
    return "%.2f (%.2f to %.2f)" % t


# --- 1. HBSC -----------------------------------------------------------------

def hbsc_frame(lag=0):
    """One row per country and wave: share of 15-year-olds who have had sex, and pregnancy rates under 20."""
    h = read("hbsc_ever_had_sex")
    h = h[~h.country.str.contains("average")].assign(year=lambda z: z.year.astype(int))
    w = h.pivot_table(index=["country", "year"], columns="sex", values="value")
    ew = 0.945 * w.xs("England") + 0.055 * w.xs("Wales")  # by population
    w = pd.concat([w, pd.concat({"England & Wales": ew.dropna()}, names=["country"])])
    d, rows = pregnancies(), []
    for c in sorted(set(d.country) - {"Poland"}):  # almost no legal abortions
        r = rate(d, c, ["Under 20"])
        if c not in w.index.get_level_values(0):
            continue
        for y, s in w.xs(c).iterrows():
            q, used = near(r, y + lag)
            if y >= 2006 and q is not None:
                rows.append(dict(country=c, year=y, used=used, girls=s.female, boys=s.male, **{k: np.log(q[k]) for k in OUTCOMES}))
    return pd.DataFrame(rows).dropna()


def two_way(p, x, y, n=2000):
    """Slope of y on x with country and wave effects; interval from resampling countries."""
    def fit(q):
        Z = np.hstack([pd.get_dummies(q.id, dtype=float).to_numpy(), pd.get_dummies(q.year, dtype=float).to_numpy()[:, 1:]])
        a, b = (v - Z @ np.linalg.lstsq(Z, v, rcond=None)[0] for v in (q[x].to_numpy(float), q[y].to_numpy(float)))
        return (a @ b) / (a @ a), np.corrcoef(a, b)[0, 1]
    p = p[p.groupby("country").year.transform("size") > 1].assign(id=lambda z: z.country).reset_index(drop=True)
    by = {c: g for c, g in p.groupby("country")}
    names = list(by)
    b = np.array([fit(pd.concat([by[c].assign(id=k) for k, c in enumerate(RNG.choice(names, len(names)))], ignore_index=True))
                  for _ in range(n)])
    s, r = fit(p)
    return dict(n=len(p), countries=len(names), slope=s, slope_ci=np.percentile(b[:, 0], [2.5, 97.5]), r=(r, *np.percentile(b[:, 1], [2.5, 97.5])))


def change(p, y0=2014, y1=2022):
    a, b = (p[p.year == y].set_index("country") for y in (y0, y1))
    c = a.index.intersection(b.index)
    out = (b.loc[c] - a.loc[c])
    for k in ("girls", "boys", "preg", "birth", "used"):
        out[k + "0"], out[k + "1"] = a.loc[c, k], b.loc[c, k]
    return out


def hbsc():
    p = hbsc_frame()
    print("\n== HBSC panel ==")
    print(p.pivot(index="country", columns="year", values="girls").to_string())
    rows = []
    for lag in (0, 2):
        q = hbsc_frame(lag)
        for sex in ("girls", "boys"):
            for k in OUTCOMES:
                t = two_way(q, sex, k)
                rows.append(dict(test="two-way panel 2006-2022", lag=lag, sex=sex, outcome=k, n=t["n"], countries=t["countries"], r=fmt(t["r"]),
                                 slope="%.2f%% per point (%.2f to %.2f)" % (100 * t["slope"], *(100 * t["slope_ci"]))))
                c = change(q)
                rows.append(dict(test="change 2014-2022", lag=lag, sex=sex, outcome=k, n=len(c), countries=len(c), r=fmt(corr(c[sex], c[k])),
                                 slope="%.2f%% per point" % (100 * np.polyfit(c[sex], c[k], 1)[0])))
                m = q.groupby("country")[[sex, k]].mean()
                rows.append(dict(test="levels, country means", lag=lag, sex=sex, outcome=k, n=len(m), countries=len(m), r=fmt(corr(m[sex], m[k])), slope=""))
    print(pd.DataFrame(rows).sort_values(["test", "sex", "lag"]).to_string())
    c = change(p)
    print(c.round(2).to_string())
    for k in OUTCOMES:
        v = 100 * (np.exp(c[k]) - 1)
        print(k, "mean change %.0f%%; girls fell %.0f%% (n %d), flat or rose %.0f%% (n %d)" % (
            v.mean(), v[c.girls < 0].mean(), (c.girls < 0).sum(), v[c.girls >= 0].mean(), (c.girls >= 0).sum()))
    loo = [np.corrcoef(c.girls.drop(i), c.preg.drop(i))[0, 1] for i in c.index]
    print("leave one out, girls v pregnancies: %.2f to %.2f" % (min(loo), max(loo)))
    return c


# --- 2. matched national surveys ---------------------------------------------

def matched():
    """{label: (share active by survey year, pregnancy rates by year)}; women."""
    school, older = never_series()
    d = pregnancies()

    def active(v, sex="Women"):
        return 100 - v[v.Sex == sex].set_index("x").value.sort_index()

    y = read("yrbss_sexual_activity")
    y = y[y.age_low.isna() & y.age_high.isna() & (y.sex == "female") & (y.measure == "sexual intercourse in past 3 months")]
    y = y.assign(x=y.year.astype(int)).set_index("x").value.sort_index()
    u = read("nsfg_no_sex_past_year")
    u = u[(u.measure == NSFG_NONE) & (u.Sex == "Women")].assign(x=lambda z: z.year.map(midpoint))
    c = read("csf_bajos2026_by_age")
    c = c[(c.measure == "had_sex_past_12_months") & (c.age_low == 18) & (c.age_high == 29) & (c.Sex == "Women")]
    c = c.assign(x=c.year.astype(int)).set_index("x").value.sort_index()
    fin = pd.concat([active(v) for k, v in school.items() if "general" in k or "vocational" in k], axis=1).dropna().mean(axis=1)
    j = active(older["Japan, never-married, 20–24"])
    m = read("jnfs_partnership_all")
    m = m[(m.Sex == "Women") & (m.age_low == 20) & (m.age_high == 24) & m.measure.isin(["married", "divorced_or_widowed"])]
    ever = m.assign(x=m.year.astype(int)).groupby("x").value.sum()
    japan = (ever + (100 - ever) * j / 100).dropna()  # all women, the ever-married counted as active
    teen, young, mid = ["Under 20"], ["Under 20", "20–24"], ["Under 20", "20–24", "25–29"]
    key = {k.split("<br>")[0]: v for k, v in school.items()}
    out = {
        "US, 15–17 (sex in past 3 months)": (y, us_rate("15–17")),
        "US, 20–24 (partner in past year)": (u[u.age_low.eq(20) & u.age_high.eq(24)].set_index("x").value.rsub(100).sort_index(), us_rate("20–24")),
        "US, 25–29 (partner in past year)": (u[u.age_low.eq(25) & u.age_high.eq(29)].set_index("x").value.rsub(100).sort_index(), us_rate("25–29")),
        "Finland, under 20 (ever)": (fin, rate(d, "Finland", teen)),
        "Norway, under 20 (ever)": (active(key["Norway, upper sec."]), rate(d, "Norway", teen)),
        "Germany, under 20 (ever)": (active(school["Germany, 15–17"]), rate(d, "Germany", teen)),
        "England & Wales, under 25 (ever)": (active(older["Britain, 16–24"]), rate(d, "England & Wales", young)),
        "Japan, 20–24 (ever)": (japan, rate(d, "Japan", ["20–24"])),
        "Sweden, under 30 (ever)": (active(older["Sweden, 16–29"]), rate(d, "Sweden", mid)),
        "France, 20–29 (sex in past year)": (c, rate(d, "France", ["20–24", "25–29"])),
    }
    return {k: (a[a.index < 2026], r) for k, (a, r) in out.items()}


def step(label, a, r, y0, y1):
    (q0, u0), (q1, u1) = near(r, y0), near(r, y1)
    if q0 is None or q1 is None or u0 == u1:
        return None
    a0, a1 = a[y0], a[y1]
    L = dict(active=np.log(a1 / a0), preg=np.log(q1.preg / q0.preg), birth=np.log(q1.birth / q0.birth), abort=np.log(q1.abort / q0.abort))
    L["per_active"] = L["preg"] - L["active"]
    L["kept"] = L["birth"] - L["preg"]
    return dict(label=label, y0=y0, y1=y1, u0=u0, u1=u1, a0=a0, a1=a1, p0=q0.preg, p1=q1.preg, b0=q0.birth, b1=q1.birth,
                s0=100 * q0.abort / q0.preg, s1=100 * q1.abort / q1.preg, **{"l_" + k: v for k, v in L.items()})


SPANS = {
    "US, 15–17 (sex in past 3 months)": [(2007, 2013), (2013, 2019)],
    "US, 20–24 (partner in past year)": [(2008, 2018)],
    "US, 25–29 (partner in past year)": [(2008, 2018)],
    "Finland, under 20 (ever)": [(2010, 2023)],
    "Norway, under 20 (ever)": [(2018, 2024)],
    "Germany, under 20 (ever)": [(2009, 2019), (2019, 2025)],
    "England & Wales, under 25 (ever)": [(2011, 2023)],
    "Japan, 20–24 (ever)": [(2002, 2015)],
    "Sweden, under 30 (ever)": [(2015, 2023)],
    "France, 20–29 (sex in past year)": [(2006, 2023)],
}


def segments():
    m = matched()
    print("\n== Matched surveys ==")
    t = pd.DataFrame([step(k, *m[k], *s) for k, spans in SPANS.items() for s in spans])
    show = t[["label", "y0", "y1", "u0", "u1", "a0", "a1", "p0", "p1", "b0", "b1", "s0", "s1"]].copy()
    for k in ("active", "preg", "birth", "per_active", "kept"):
        show["d_" + k] = 100 * (np.exp(t["l_" + k]) - 1)
    show["active_of_preg"] = 100 * t.l_active / t.l_preg
    show["active_of_birth"] = 100 * t.l_active / t.l_birth
    print(show.round(1).to_string())
    # Non-overlapping steps of at least four years between rounds of each survey, as log % a year; a shorter
    # remainder at the end is joined to the last step. US rounds after 2020 are left out
    # (YRBS 2021 was in autumn, NSFG 2022-23 isn't comparable, pregnancies end in 2020).
    rows = []
    for k, (a, r) in m.items():
        ok = [y for y in a.index if y >= 1999 and near(r, y)[0] is not None and not (k.startswith("US") and y > 2020)]
        cut = ok[:1]
        for y in ok[1:]:
            if y - cut[-1] >= 4:
                cut.append(y)
        if cut[-1] != ok[-1]:
            cut[-1] = ok[-1]
        rows += [step(k, a, r, *p) for p in zip(cut, cut[1:])]
    st = pd.DataFrame(rows)
    for k in ("active", "preg", "birth"):
        st["r_" + k] = 100 * st["l_" + k] / ((st.u1 - st.u0) if k != "active" else (st.y1 - st.y0))
    print(st[["label", "y0", "y1", "u0", "u1", "a0", "a1", "r_active", "r_preg", "r_birth"]].round(1).to_string())
    for k in ("preg", "birth"):
        print("steps", k, len(st), fmt(corr_clustered(st.r_active, st["r_" + k], st.label)), "slope %.2f" % np.polyfit(st.r_active, st["r_" + k], 1)[0])
        w = st.assign(**{c: st[c] - st.groupby("label")[c].transform("mean") for c in ("r_active", "r_" + k)})
        w = w[w.groupby("label").label.transform("size") > 1]
        print("  within series", len(w), w.label.nunique(), fmt(corr_clustered(w.r_active, w["r_" + k], w.label)))
        print("  spans", len(t), fmt(corr(t.l_active / (t.y1 - t.y0), t["l_" + k] / (t.u1 - t.u0))))
        g = st.groupby("label")[["r_active", "r_" + k]].mean()
        print("  one mean per series", len(g), fmt(corr(g.r_active, g["r_" + k])))
    return t, st


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.width", 250)
    hbsc()
    segments()
