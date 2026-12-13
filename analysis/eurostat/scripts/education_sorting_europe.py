"""Couples' educational sorting net of the education distribution, Europe, ESS rounds 1-11.

Respondents aged 25-44 living with a partner, opposite-sex assumed (the man is whichever of
respondent and partner isn't the woman), own and partner's highest education, post-stratification
weights, rounds pooled. Three levels (ISCED 0-2, 3-4, 5+) and tertiary or not. Each period is
compared with what its education mix would give with the base period's matching; see
common/assortative.py. Countries present in every period with at least MIN_N couples in the two
bases and the last period. 95% ranges are from a multinomial bootstrap at the weighted effective
sample size.

Education is edulvla / edulvlpa in rounds 1-4 and the detailed edulvlb / edulvlpb from round 5, so
2010-12 is also used as a base to avoid the coding change.

Input (not tracked in git): the ESS integrated files in data/eurostat/ess/ (see sources/ess-integrated.yaml)
Outputs: analysis/eurostat/outputs/education_sorting_europe.csv, _mean.csv,
  _three.html, _tertiary.html, _three_2010.html, _trend.html
"""

import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from _common import DATA, NAMES, OUTDIR
from common.assortative import BLUE, GREY, ORANGE, style, summary, table
from common.plotting import write_html

PERIODS = {"2002–04": (1, 2), "2006–08": (3, 4), "2010–12": (5, 6), "2014–16": (7, 8), "2018–23": (9, 11)}
LAST = list(PERIODS)[-1]
BASES = ["2002–04", "2010–12"]
LEVELS = {"Three levels": 3, "Tertiary or not": 2}
MIN_N = 300
COLS = {"essround", "cntry", "gndr", "agea", "pspwght", "edulvla", "edulvlpa", "edulvlb", "edulvlpb"}


def load():
    frames = []
    for path in sorted((DATA / "ess").glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            d = pd.read_csv(z.open(name), usecols=lambda c: c in COLS, low_memory=False)
        own, partner, cuts = (("edulvlb", "edulvlpb", [-1, 229, 499, 800]) if "edulvlb" in d
                              else ("edulvla", "edulvlpa", [0, 2, 4, 5]))
        for new, col in (("own", own), ("partner", partner)):
            d[new] = pd.cut(pd.to_numeric(d[col], errors="coerce"), cuts, labels=False)
        frames.append(d[["essround", "cntry", "gndr", "agea", "pspwght", "own", "partner"]])
    d = pd.concat(frames, ignore_index=True)
    d = d[d.agea.between(25, 44) & d.gndr.isin([1, 2])].dropna(subset=["own", "partner", "pspwght"])
    woman = d.gndr == 2
    d["w"], d["m"] = np.where(woman, d.own, d.partner), np.where(woman, d.partner, d.own)
    d["period"] = None
    for p, (lo, hi) in PERIODS.items():
        d.loc[d.essround.between(lo, hi), "period"] = p
    return d[d.period.notna()]


def plot_countries(r, title):
    r = r.sort_values("ratio", ascending=False)
    clear = (r.lo > 1) | (r.hi < 1)
    fig = go.Figure()
    for mask, label, color in [(clear, "95% range excludes 1", BLUE), (~clear, "95% range includes 1", GREY)]:
        g = r[mask]
        fig.add_trace(go.Scatter(
            x=g.ratio, y=g.country, mode="markers", name=label, marker=dict(size=10, color=color),
            customdata=g[["lo", "hi", "same", "expected_same", "n"]],
            error_x=dict(type="data", symmetric=False, array=g.hi - g.ratio, arrayminus=g.ratio - g.lo,
                         color=color, thickness=2, width=0),
            hovertemplate="%{y}: %{x:.2f} (%{customdata[0]:.2f} to %{customdata[1]:.2f})<br>same level "
            "%{customdata[2]:.0f}%, expected %{customdata[3]:.0f}%<br>%{customdata[4]} couples<extra></extra>"))
    fig.add_vline(x=1, line=dict(color="grey", dash="dot"))
    fig.update_yaxes(categoryorder="array", categoryarray=list(r.country), automargin=True)
    fig.update_xaxes(title="Mixed couples, actual ÷ expected")
    return style(fig, title)


def plot_trend(m):
    fig = go.Figure()
    for name, color in zip(LEVELS, [BLUE, ORANGE]):
        g = m[(m.base == "2002–04") & (m.series == name)]
        fig.add_trace(go.Scatter(x=["2002–04", *g.period], y=[1, *g.ratio], name=name, mode="lines+markers",
                                 line=dict(color=color, width=2), marker=dict(size=8),
                                 error_y=dict(type="data", array=[0, *(1.96 * g.se)], color=color, thickness=1, width=3),
                                 hovertemplate=name + " %{x}: %{y:.3f}<extra></extra>"))
    fig.add_hline(y=1, line=dict(color="grey", dash="dot"))
    return style(fig, "Europe, 25–44: mixed couples against 2002–04 matching, country mean",
                 yaxis_title="Mixed couples, actual ÷ expected")


def main():
    d = load()
    n = d.groupby(["cntry", "period"]).size().unstack()
    every = n.index[n.notna().all(axis=1)]
    keep = [c for c in every if (n.loc[c, [*BASES, LAST]] >= MIN_N).all()]
    print(len(keep), keep, "dropped", [c for c in every if c not in keep])
    rows, order = [], list(PERIODS)
    for name, k in LEVELS.items():
        for cc in keep:
            tabs = {}
            for p in PERIODS:
                g = d[(d.cntry == cc) & (d.period == p)]
                w, m = (g.w, g.m) if k == 3 else (g.w == 2, g.m == 2)
                tabs[p] = table(w, m, g.pspwght, k, smooth=0.25)
            for b in BASES:
                for p in order[order.index(b) + 1:]:
                    rows.append(dict(country=NAMES["UK" if cc == "GB" else cc], series=name, base=b, period=p,
                                     n=int(n.loc[cc, p]), **summary(tabs[b], tabs[p], 400)))
    r = pd.DataFrame(rows)
    r.round(4).to_csv(OUTDIR / "education_sorting_europe.csv", index=False)
    m = r.groupby(["series", "base", "period"], sort=False).agg(
        ratio=("ratio", "mean"), median=("ratio", "median"), se=("sd", lambda s: np.sqrt((s ** 2).sum()) / len(s)),
        same=("same", "mean"), expected_same=("expected_same", "mean"), random_same=("random_same", "mean"),
        below=("ratio", lambda s: (s < 1).sum()), countries=("ratio", "size")).reset_index()
    m.round(4).to_csv(OUTDIR / "education_sorting_europe_mean.csv", index=False)

    def pick(s, b):
        return r[(r.series == s) & (r.base == b) & (r.period == LAST)]

    for s, b, f in [("Three levels", "2002–04", "three"), ("Tertiary or not", "2002–04", "tertiary"),
                    ("Three levels", "2010–12", "three_2010")]:
        title = f"Mixed couples 25–44, {LAST}, against {b} matching ({s.lower()})"
        write_html(plot_countries(pick(s, b), title), OUTDIR / f"education_sorting_europe_{f}.html")
    write_html(plot_trend(m), OUTDIR / "education_sorting_europe_trend.html")
    print(m.round(3).to_string())
    for s in LEVELS:
        for b in BASES:
            print(s, b)
            cols = ["country", "n", "same", "expected_same", "ratio", "lo", "hi"]
            print(pick(s, b)[cols].sort_values("ratio").round(2).to_string())


if __name__ == "__main__":
    main()
