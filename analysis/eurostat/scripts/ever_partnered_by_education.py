"""Europe: share who have ever lived with a partner at 20-39, by education and sex, ESS rounds 1-11.

Repeats Sturm and Van Bavel 2024 (ages 35-45) at younger ages; coding in ever_partnered.py.
Estimates: weighted logistic regression of the outcome on education x period, age and country, within sex and age band
(and region), then the mean predicted share if everyone in the sample had that education and period. This holds the
countries and ages fixed, because different countries take part in each round. 95% intervals by the delta method with
robust standard errors. People in education in the last 7 days are left out, except in the `_enrolled` check.

Outputs: analysis/eurostat/outputs/ever_partnered_by_education*.csv and .html
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from _common import OUTDIR
from common.plotting import write_html, y_limits_switch
from ever_partnered import EDU, PARENTS, REGIONS, load

PERIODS = {"2002–04": (1, 2), "2006–08": (3, 4), "2010–12": (5, 6), "2014–16": (7, 8), "2018–24": (9, 11)}
MID = dict(zip(PERIODS, [2003, 2007, 2011, 2015, 2021]))
BANDS = {"20–24": (20, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39), "35–45": (35, 45)}
COLORS = {"Low": "#d1495b", "Medium": "#e0a030", "High": "#2b6ca3"}
LABEL = {"Low": "Lower secondary or less", "Medium": "Upper secondary", "High": "Tertiary"}
MIN_N = 40  # people in an education group and period, below which a point is left out
NAME = "ever_partnered_by_education"


def fit(X, y, w):
    """Weighted logit with a tiny ridge, so a country where everyone gives the same answer doesn't stop it. Robust covariance."""
    b, ridge = np.zeros(X.shape[1]), 1e-4 * np.eye(X.shape[1])
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ b))
        H = (X * (w * p * (1 - p))[:, None]).T @ X + ridge
        step = np.linalg.solve(H, X.T @ (w * (y - p)) - ridge @ b)
        b += step
        if np.abs(step).max() < 1e-8:
            break
    score = X * (w * (y - p))[:, None]
    bread = np.linalg.inv(H)
    return b, bread @ (score.T @ score) @ bread


def controls(q):
    """The paper's controls: belonging to a religion, born outside Europe, and parents' education."""
    return np.column_stack([q.religious, q.outside] + [(q.parents == p).astype(float) for p in PARENTS[1:]])


def shares(q, outcome, controlled=False):
    """Adjusted share for each education and period, with changes since 2010-12 and the change in the High-Low gap."""
    q = q.dropna(subset=["edu", "period", outcome] + (["religious", "outside"] if controlled else []))
    w = (q.pspwght / q.groupby(["cntry", "essround"]).pspwght.transform("mean")).to_numpy()
    cellset = [(e, p) for e in EDU for p in PERIODS]
    cell = np.column_stack([((q.edu == e) & (q.period == p)).to_numpy(float) for e, p in cellset])
    other = np.column_stack([q.agea - q.agea.mean()] + [(q.cntry == c).astype(float) for c in sorted(q.cntry.unique())[1:]]
                            + ([controls(q)] if controlled else []))
    b, V = fit(np.hstack([cell, other]).astype(float), q[outcome].to_numpy(float), w)
    k, est, grad = len(cellset), {}, {}
    for i, key in enumerate(cellset):
        p = 1 / (1 + np.exp(-(b[i] + other @ b[k:])))
        d = w * p * (1 - p) / w.sum()
        g = np.zeros(len(b))
        g[i], g[k:] = d.sum(), d @ other
        est[key], grad[key] = 100 * np.average(p, weights=w), 100 * g
    n = q.groupby(["edu", "period"]).size()

    def row(kind, edu, period, v, g, count):
        se = np.sqrt(g @ V @ g)
        return dict(kind=kind, edu=edu, period=period, value=v, lo=v - 1.96 * se, hi=v + 1.96 * se, n=count)
    rows = [row("share", e, p, est[e, p], grad[e, p], n.get((e, p), 0)) for e, p in cellset]
    first, last = "2010–12", "2018–24"
    ch = {e: (est[e, last] - est[e, first], grad[e, last] - grad[e, first]) for e in EDU}
    rows += [row("change", e, last, *ch[e], min(n.get((e, first), 0), n.get((e, last), 0))) for e in EDU]
    rows += [row("gap", "High − Low", p, est["High", p] - est["Low", p], grad["High", p] - grad["Low", p], 0) for p in PERIODS]
    rows.append(row("gap change", "High − Low", last, ch["High"][0] - ch["Low"][0], ch["High"][1] - ch["Low"][1], 0))
    return pd.DataFrame(rows)


def table(d, outcomes, by_region=False, controlled=False):
    out = []
    for sex in ["Women", "Men"]:
        for band, (lo, hi) in BANDS.items():
            for region in (REGIONS if by_region else ["Europe"]):
                q = d[(d.sex == sex) & d.agea.between(lo, hi) & ((d.region == region) | (region == "Europe"))]
                for o in outcomes:
                    out.append(shares(q, o, controlled).assign(outcome=o, sex=sex, band=band, region=region))
    return pd.concat(out, ignore_index=True)


def relative_education(d):
    """Change per decade since 2010 in the log odds of having lived with a partner from bottom to top of the education
    ranking of people of the same sex, country and five-year birth group."""
    q = d.dropna(subset=["edu", "ever", "yrbrn"]).copy()
    q["level"] = q.edu.map({e: i for i, e in enumerate(EDU)})
    q["rank"] = q.groupby(["cntry", "sex", q.yrbrn // 5])["level"].rank(pct=True, method="average")
    q["t"] = (q.essround.map({r: 2000 + 2 * r for r in range(1, 10)} | {10: 2021, 11: 2023.5}) - 2010) / 10
    rows = []
    for sex in ["Women", "Men"]:
        for band, (lo, hi) in BANDS.items():
            for region in ["Europe", *REGIONS]:
                s = q[(q.sex == sex) & q.agea.between(lo, hi) & (q.t >= 0) & ((q.region == region) | (region == "Europe"))]
                X = np.column_stack([np.ones(len(s)), s["rank"], s.t, s["rank"] * s.t, s.agea - s.agea.mean()]
                                    + [(s.cntry == c).astype(float) for c in sorted(s.cntry.unique())[1:]]).astype(float)
                b, V = fit(X, s.ever.to_numpy(float), np.ones(len(s)))
                se = np.sqrt(V[3, 3])
                rows.append(dict(sex=sex, band=band, region=region, n=len(s), odds_ratio=np.exp(b[3]), lo=np.exp(b[3] - 1.96 * se), hi=np.exp(b[3] + 1.96 * se)))
    return pd.DataFrame(rows)


def replicate(d):
    """The paper's model at ages 35-45, rounds 1-10, born 1960-85, unweighted, with and without its controls: odds
    ratio per birth year of tertiary against lower secondary or less."""
    q = d[d.agea.between(35, 45) & d.yrbrn.between(1960, 1985) & (d.essround <= 10)].dropna(subset=["edu", "ever"])
    rows = []
    for (with_controls, sex, region), s in [((c, *k), g) for c in (False, True) for k, g in q.groupby(["sex", "region"])]:
        if with_controls:
            s = s.dropna(subset=["religious", "outside"])
        med, high, t = s.edu.eq("Medium"), s.edu.eq("High"), s.yrbrn - 1960
        X = np.column_stack([np.ones(len(s)), med, high, t, med * t, high * t, s.agea - 40]
                            + [s.cntry == c for c in sorted(s.cntry.unique())[1:]]
                            + ([controls(s)] if with_controls else [])).astype(float)
        b, V = fit(X, s.ever.to_numpy(float), np.ones(len(s)))
        se = np.sqrt(V[5, 5])
        rows.append(dict(controls=with_controls, sex=sex, region=region, n=len(s), odds_ratio=np.exp(b[5]), lo=np.exp(b[5] - 1.96 * se), hi=np.exp(b[5] + 1.96 * se)))
    return pd.DataFrame(rows)


def by_birth_year(d):
    """Share who had first lived with a partner for three months by 25, 30 and 35, rounds 3 and 9."""
    q = d[d.ever_3m.notna() & d.edu.notna() & d.yrbrn.notna() & ~d.enrolled].copy()
    q = q[~(q.ever_3m.eq(1) & ~q.first_age.between(12, 60))]
    both = set(q[q.essround == 3].cntry) & set(q[q.essround == 9].cntry)
    q = q[q.cntry.isin(both)]
    q["born"] = (q.yrbrn // 5 * 5).astype(int)
    rows = []
    for age in (25, 30, 35):
        s = q[q.agea > age].assign(done=lambda x: x.first_age.le(age).astype(float))
        for (sex, edu, born), g in s.groupby(["sex", "edu", "born"]):
            if born < 1955 or len(g) < MIN_N or (g.agea.max() <= age):
                continue
            p, w = np.average(g.done, weights=g.pspwght), g.pspwght
            se = np.sqrt(p * (1 - p) * (w ** 2).sum()) / w.sum()
            rows.append(dict(age=age, sex=sex, edu=edu, born=born, n=len(g), value=100 * p, lo=100 * (p - 1.96 * se), hi=100 * (p + 1.96 * se)))
    return pd.DataFrame(rows), sorted(both)


def education_mix(d):
    """Share of people in each education group: the mean of the four regions, so it doesn't move with the countries taking part."""
    q = d.dropna(subset=["edu", "period"]).assign(band=lambda x: pd.cut(x.agea, [19, 24, 29, 34, 39], labels=list(BANDS)[:4]))
    s = q.groupby(["sex", "band", "period", "region", "edu"], observed=True).pspwght.sum()
    s = (100 * s / s.groupby(level=[0, 1, 2, 3], observed=True).transform("sum")).groupby(level=[0, 1, 2, 4], observed=True).mean()
    m = s.rename("value").reset_index()
    return m.assign(mid=m.period.map(MID).astype(int), n=MIN_N, lo=m.value, hi=m.value)


def lines(fig, g, row, col, x, hover):
    for k, e in enumerate(EDU):
        s = g[(g.edu == e) & (g.n >= MIN_N)]
        fig.add_trace(go.Scatter(x=s[x] + (k - 1) * 0.35, y=s.value, name=LABEL[e], legendgroup=e, showlegend=False, mode="lines+markers",
                                 line=dict(color=COLORS[e], width=2), marker=dict(size=7),
                                 error_y=dict(type="data", symmetric=False, array=s.hi - s.value, arrayminus=s.value - s.lo,
                                              color=COLORS[e], thickness=1, width=0),
                                 customdata=s[["n", *(["period"] if x == "mid" else ["born"])]],
                                 hovertemplate=f"{hover}, {LABEL[e].lower()}, %{{customdata[1]}}: %{{y:.1f}}%<br>n = %{{customdata[0]:,.0f}}<extra></extra>"),
                      row=row, col=col)


def grid(t, rows, cols, pick, title, path, x="mid", shared=True, height_top=90):
    fig = make_subplots(rows=len(rows), cols=len(cols), horizontal_spacing=0.06, vertical_spacing=0.36 / len(rows),
                        subplot_titles=[f"{r}, {c}" for r in rows for c in cols])
    for e in EDU:  # the legend, as a group can be missing from the first panel
        fig.add_trace(go.Scatter(x=[None], y=[None], name=LABEL[e], legendgroup=e, mode="lines+markers",
                                 line=dict(color=COLORS[e], width=2), marker=dict(size=7)), row=1, col=1)
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            lines(fig, pick(t, r, c), i + 1, j + 1, x, f"{r}, {c}")
    if x == "mid":
        fig.update_xaxes(tickvals=list(MID.values()), ticktext=list(MID), range=[2001, 2023])
        fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_yaxes(ticksuffix="%")
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01), hovermode="closest",
                      margin=dict(t=height_top, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.1, x=0))
    y_limits_switch(fig, shared=shared)
    write_html(fig, OUTDIR / path)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    everyone = load(20, 64)
    for p, (lo, hi) in PERIODS.items():
        everyone.loc[everyone.essround.between(lo, hi), "period"] = p
    full = everyone[everyone.agea.le(45)].copy()
    full["separated"] = (full.ever.eq(1) & full.couple.eq(0)).astype(float).where(full.ever.notna())
    d = full[~full.enrolled]
    eu = table(d, ["ever", "separated"]).assign(mid=lambda t: t.period.map(MID))
    reg = table(d, ["ever"], by_region=True).assign(mid=lambda t: t.period.map(MID))
    enr = table(full, ["ever"])
    ctl = table(d, ["ever"], controlled=True).assign(mid=lambda t: t.period.map(MID))
    ctl_reg = table(d, ["ever"], by_region=True, controlled=True)
    rel = relative_education(d)
    born, both = by_birth_year(everyone)
    mix = education_mix(d)
    for suffix, t in {"": eu, "_regions": reg, "_enrolled": enr, "_controls": ctl, "_controls_regions": ctl_reg, "_relative": rel, "_replication": replicate(d), "_birth_year": born, "_mix": mix}.items():
        t.round(3).to_csv(OUTDIR / f"{NAME}{suffix}.csv", index=False)
    print("birth-year countries", len(both), both)
    young = ["20–24", "25–29", "30–34", "35–39"]
    sexes = ["Women", "Men"]
    at = lambda o: lambda t, r, c: t[(t.kind == "share") & (t.outcome == o) & (t.sex == r) & (t.band == c.removeprefix("ages "))]
    ages = [f"ages {b}" for b in young]
    grid(eu, sexes, ages, at("ever"), "Europe: ever lived with a partner, by education", f"{NAME}.html")
    grid(eu, sexes, ages, at("separated"), "Europe: lived with a partner before but not now, by education", f"{NAME}_separated.html")
    grid(ctl, sexes, ages, at("ever"), "Europe: ever lived with a partner, by education, with controls", f"{NAME}_controls.html")
    for sex in sexes:
        grid(reg, ["Ages 25–29", "Ages 30–34", "Ages 35–39"], list(REGIONS),
             lambda t, r, c, sex=sex: t[(t.kind == "share") & (t.sex == sex) & (t.band == r.removeprefix("Ages ")) & (t.region == c)],
             f"{sex}: ever lived with a partner, by education and region", f"{NAME}_regions_{sex.lower()}.html")
    grid(born, sexes, ["by age 25", "by age 30", "by age 35"], lambda t, r, c: t[(t.sex == r) & (t.age == int(c[-2:]))],
         f"First lived with a partner, by birth year and education ({len(both)} countries)", f"{NAME}_birth_year.html", x="born")
    grid(mix, sexes, ages, lambda t, r, c: t[(t.sex == r) & (t.band == c.removeprefix("ages "))],
         "Europe: share of people in each education group", f"{NAME}_mix.html")


if __name__ == "__main__":
    main()
