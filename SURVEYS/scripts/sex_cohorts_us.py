"""US birth cohorts: do people who start having sex later catch up, and does never starting add to childlessness?

NSFG: share who haven't had vaginal intercourse by each exact age, by five-year birth cohort, from age at
first intercourse (VRY1STAG) and age at interview. Life table, weighted, 95% intervals from a Rao-Wu
bootstrap of the sampling units. Interviews from 2002-2019 were face to face; 2022-23 (three-quarters on the
web) is kept apart. GSS: share with no male or female partner since 18 (NUMMEN and NUMWOMEN both 0), by
ten-year birth cohort and age.

Inputs: data_dir("SURVEYS")/nsfg (see nsfg_measures.py) and data_dir("GSS") (see gss_measures.py).
Run from the repo root: pixi run python SURVEYS/scripts/sex_cohorts_us.py
"""

import sys
import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import COHORT_COLORSCALE, cohort_axis, sample_color
from common.plotting import write_html
from gss_measures import DATA as GSS_DATA
from nsfg_measures import WAVES, read

warnings.simplefilter("ignore")
OUT = outputs_dir("SURVEYS")
CSV = REPO / "research" / "data"
COLORS = {"Women": "#d62728", "Men": "#1f77b4"}
NEW = "2022-2023"
AGES = range(12, 45)
REPS = 200


def load_nsfg():
    out = []
    for period, (fd, fs, md, ms, w) in WAVES.items():
        for sex, dat, dct in (("Women", fd, fs), ("Men", md, ms)):
            if period == NEW:
                st, psu = "vest", "vecl"
            else:
                st, psu = "sest", "secu_r" if (period, sex) == ("2002", "Women") else "secu"
            cols = ["ager", "hadsex", "vry1stag", w, st, psu, "cmintvw"] + (["parity"] if sex == "Women" else [])
            d = read(dat, dct, cols).rename(columns={w: "w", st: "st", psu: "psu"})
            d["iy"] = 1900 + (d.cmintvw - 1) / 12
            out.append(d.assign(period=period, sex=sex))
    d = pd.concat(out, ignore_index=True)
    d["birth"] = np.floor(d.iy - d.ager - 0.5)
    d["cohort"] = (d.birth // 5 * 5).astype(int)
    d["never"] = (d.hadsex == 2).astype(float)
    d["age1"] = d.vry1stag.where((d.hadsex == 1) & (d.vry1stag < 90))
    d["design"] = np.where(d.period == NEW, "new", "old")
    return d[(d.hadsex == 2) | d.age1.notna()].reset_index(drop=True)


def survival(g, w):
    """Share not having had sex before each exact age; each year of age uses only those who completed it."""
    s, out = 1.0, {}
    age, first, never = g.ager.to_numpy(), g.age1.to_numpy(), g.never.to_numpy() == 1
    for x in AGES:
        at_risk = (age > x) & (never | (first >= x))
        if at_risk.sum() < 40:
            break
        s *= 1 - w[at_risk & (first == x)].sum() / w[at_risk].sum()
        out[x + 1] = 100 * s
    return pd.Series(out)


def replicate_weights(d, rng):
    """Rao-Wu rescaled bootstrap: n-1 units drawn with replacement in each stratum of each wave."""
    keys = ["period", "st", "psu"]
    units = d[keys].drop_duplicates().reset_index(drop=True)
    f = np.ones(len(units))
    for idx in units.groupby(["period", "st"]).indices.values():
        n = len(idx)
        if n > 1:
            f[idx] = np.bincount(rng.integers(0, n, n - 1), minlength=n) * n / (n - 1)
    return d[keys].merge(units.assign(f=f), on=keys, how="left").f.to_numpy() * d.w.to_numpy()


def cohort_table(d):
    cells = {}
    for s in COLORS:
        for e in ("old", "new"):
            for c in range(1960, 2005, 5):
                i = np.flatnonzero(((d.sex == s) & (d.design == e) & (d.cohort == c)).to_numpy())
                if len(i) >= 150:
                    cells[s, e, c] = i
    rng = np.random.default_rng(1)
    w0 = d.w.to_numpy()
    est = {k: survival(d.iloc[i], w0[i]) for k, i in cells.items()}
    reps = {k: [] for k in cells}
    for _ in range(REPS):
        w = replicate_weights(d, rng)
        for k, i in cells.items():
            reps[k].append(survival(d.iloc[i], w[i]))
    rows = []
    for (s, e, c), v in est.items():
        se = pd.concat(reps[s, e, c], axis=1).std(axis=1)
        for a, x in v.items():
            rows.append(dict(sex=s, design=e, cohort=c, age=a, value=x, se=se.get(a, np.nan), n=len(cells[s, e, c])))
    t = pd.DataFrame(rows)
    return t.assign(lo=(t.value - 1.96 * t.se).clip(lower=0), hi=t.value + 1.96 * t.se)


def label(c, step=5):
    e = c + step - 1
    return f"{c}–{str(e)[2:]}" if e // 100 == c // 100 else f"{c}–{e}"


def colorer(lo, hi):
    axis = cohort_axis(lo, hi)
    return lambda c: sample_color(COHORT_COLORSCALE, c, axis)


def finish(fig, title, legend=None):
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", margin=dict(t=80, r=150),
                      legend=dict(x=1.02, y=1, xanchor="left", yanchor="top", title_text=legend))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    return fig


def two_panels():
    return make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=list(COLORS))


def plot_cohorts(t):
    t = t[(t.design == "old") & t.age.between(18, 35)]
    color = colorer(t.cohort.min(), t.cohort.max())
    fig = two_panels()
    for col, s in enumerate(COLORS, 1):
        for c, g in t[t.sex == s].groupby("cohort"):
            fig.add_trace(go.Scatter(x=g.age, y=g.value, name=label(c), legendgroup=str(c), showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=color(c), width=2), marker=dict(size=5),
                                     customdata=g[["lo", "hi"]],
                                     hovertemplate="born " + label(c) + ", by %{x}: %{y:.1f}% (%{customdata[0]:.1f}–%{customdata[1]:.1f})<extra></extra>"),
                          row=1, col=col)
    fig.update_xaxes(title_text="Exact age")
    write_html(finish(fig, "Not yet had vaginal intercourse, by birth cohort, US (NSFG 2002–2019)", "Born"), OUT / "sex_cohorts_nsfg.html")


def plot_design(t, age=20):
    t = t[t.age == age]
    fig = two_panels()
    for col, s in enumerate(COLORS, 1):
        for e, name, color in (("old", "Interviewed<br>2002–2019", "#555555"), ("new", "Interviewed<br>2022–23", "#e6862e")):
            g = t[(t.sex == s) & (t.design == e)]
            fig.add_trace(go.Scatter(x=[label(c) for c in g.cohort], y=g.value, name=name, legendgroup=e, showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                                     error_y=dict(type="data", array=1.96 * g.se, thickness=1.2, width=3),
                                     hovertemplate="born %{x}: %{y:.1f}%<extra></extra>"), row=1, col=col)
    fig.update_xaxes(type="category", title_text="Born", categoryorder="array",
                     categoryarray=[label(c) for c in range(1960, 2005, 5)], tickangle=-50)
    write_html(finish(fig, f"Not had vaginal intercourse by {age}, by survey, US (NSFG)"), OUT / "sex_cohorts_nsfg_design.html")


def childless(d):
    """Women by age and wave: never had sex and no child, had sex and no child."""
    w = d[d.sex == "Women"].assign(ch=lambda z: (z.parity == 0).astype(float))
    rows = []
    for (p, a), g in w[w.ager.between(20, 44)].assign(a=lambda z: z.ager // 5 * 5).groupby(["period", "a"], sort=False):
        rows.append(dict(period=p, age=f"{int(a)}–{int(a) + 4}", childless=100 * np.average(g.ch, weights=g.w),
                         never=100 * np.average(g.never * g.ch, weights=g.w), n=len(g)))
    t = pd.DataFrame(rows)
    waves = {"2006-2010": "2006–10", "2017-2019": "2017–19"}
    fig = go.Figure()
    for name, color, f in (("Never had sex", "#b5651d", lambda g: g.never), ("Had sex", "#c9ced6", lambda g: g.childless - g.never)):
        x, y = [[], []], []
        for a in sorted(t.age.unique()):
            for p, lab in waves.items():
                x[0].append(a)
                x[1].append(lab)
                y += f(t[(t.age == a) & (t.period == p)]).tolist()
        fig.add_trace(go.Bar(x=x, y=y, name=name, marker=dict(color=color, line=dict(color="white", width=1)),
                             hovertemplate="%{x}: %{y:.1f}%<extra>" + name + "</extra>"))
    fig.update_layout(barmode="stack", bargap=0.2)
    write_html(finish(fig, "Childless women, by whether they have had sex, by age, US (NSFG)"), OUT / "sex_cohorts_childless.html")

    x = w[(w.design == "old") & w.ager.between(35, 44)].copy()
    x["first"] = pd.cut(x.age1, [0, 15, 17, 19, 21, 24, 60], labels=["under 16", "16–17", "18–19", "20–21", "22–24", "25+"]).astype(object)
    x.loc[x.never == 1, "first"] = "never"
    late = x.groupby("first").apply(lambda g: pd.Series(dict(share=100 * g.w.sum() / x.w.sum(), childless=100 * np.average(g.ch, weights=g.w), n=len(g))))
    return t, late


def gss():
    d = pd.read_stata(GSS_DATA, convert_categoricals=False, columns=["year", "age", "sex", "cohort", "numwomen", "nummen", "wtssps"])
    # 990, 992-994 and 996 up are uncodable or refused; 989, 991 and 995 mean one or more
    for c in ("numwomen", "nummen"):
        d[c] = d[c].where(~d[c].isin([990, 992, 993, 994, 996, 997, 998, 999]))
    known = (d.numwomen.notna() & d.nummen.notna()) | (d.numwomen > 0) | (d.nummen > 0)
    d["none"] = ((d.numwomen == 0) & (d.nummen == 0)).astype(float).where(known)
    d["Sex"] = d.sex.map({1: "Men", 2: "Women"})
    d["c"] = d.cohort // 10 * 10
    bands = [(18, 24), (25, 29), (30, 34), (35, 39), (40, 49)]
    d["age_band"] = None
    for lo, hi in bands:
        d.loc[d.age.between(lo, hi), "age_band"] = f"{lo}–{hi}"
    d["era"] = np.where(d.year >= 2021, "2021–24", "to 2018")
    d = d[d.none.notna() & d.wtssps.notna() & d.c.between(1950, 2000) & d.age_band.notna()]

    def cell(g):
        p, w = np.average(g.none, weights=g.wtssps), g.wtssps
        return pd.Series(dict(value=100 * p, n=len(g), se=100 * np.sqrt(p * (1 - p) * (w ** 2).sum()) / w.sum()))

    r = d.groupby(["Sex", "c", "age_band", "era"]).apply(cell).reset_index()
    r = r[r.n >= 40]
    color = colorer(1950, 2000)
    fig = two_panels()
    for col, s in enumerate(COLORS, 1):
        for (c, e), g in r[r.Sex == s].groupby(["c", "era"]):
            new = e != "to 2018"
            fig.add_trace(go.Scatter(x=g.age_band, y=g.value, name=f"{int(c)}s" + (", 2021–24" if new else ""), legendgroup=f"{c}{e}",
                                     showlegend=col == 1, mode="lines+markers", customdata=g[["n"]],
                                     line=dict(color=color(c), width=2, dash="dot" if new else "solid"),
                                     marker=dict(size=8, symbol="circle-open" if new else "circle"),
                                     error_y=dict(type="data", symmetric=False, array=1.96 * g.se,
                                          arrayminus=np.minimum(1.96 * g.se, g.value), thickness=1, width=2),
                                     hovertemplate=f"born {int(c)}s, {e}" + ", age %{x}: %{y:.1f}% (n=%{customdata[0]:.0f})<extra></extra>"), row=1, col=col)
    fig.update_xaxes(type="category", title_text="Age", categoryorder="array", categoryarray=[f"{a}–{b}" for a, b in bands])
    write_html(finish(fig, "No sexual partner since 18, by birth cohort, US (GSS)", "Born"), OUT / "sex_cohorts_gss.html")
    return r


def main():
    d = load_nsfg()
    print(d.groupby(["period", "sex"], sort=False).agg(n=("w", "size"), y0=("iy", "min"), y1=("iy", "max"), st=("st", "nunique")).round(1))
    t = cohort_table(d)
    t.round(3).to_csv(CSV / "sex_cohorts_nsfg.csv", index=False, lineterminator="\n")
    plot_cohorts(t)
    plot_design(t)
    for s in COLORS:
        for e in ("old", "new"):
            x = t[(t.sex == s) & (t.design == e) & t.age.isin([18, 20, 22, 25, 27, 30, 33])]
            x = x.assign(v=x.value.round(1).astype(str) + " ±" + (1.96 * x.se).round(1).astype(str))
            print("\n", s, e, "\n", x.pivot(index="cohort", columns="age", values="v").fillna("").to_string())
    tab, late = childless(d)
    print(tab.round(1).to_string(), "\n", late.round(1).to_string())
    g = gss()
    g.round(2).to_csv(CSV / "sex_cohorts_gss.csv", index=False, lineterminator="\n")
    g = g.assign(v=g.value.round(1).astype(str) + " ±" + (1.96 * g.se).round(1).astype(str) + " n" + g.n.astype(int).astype(str))
    print(g.pivot(index=["Sex", "era", "c"], columns="age_band", values="v").fillna("").to_string())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
