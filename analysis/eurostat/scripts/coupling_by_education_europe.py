"""Europe: share of 25-39s living with a partner, by education and sex, ESS rounds 1-11.

Lives with a partner: partner (rounds 1-4), icpart1 (5-8), rshpsts 1-6 against 66 no partner in household (9 on).
Degree is tertiary (ISCED 5+), from edulvla in rounds 1-4 and edulvlb from round 5. Post-stratification weights,
rounds pooled within period, then the unweighted mean of the countries present in every period. 95% intervals use
each country's weighted effective sample size. The Eurostat 2021 census check is in docs/factors/partner-matching.md.

Input (not tracked in git): data/eurostat/ess/*.zip (see sources/ess-integrated.yaml)
Outputs: analysis/eurostat/outputs/coupling_by_education_europe.csv, _changes.csv, .html
"""

import sys
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from _common import DATA, OUTDIR
from common.assortative import BLUE, ORANGE
from common.plotting import write_html

PERIODS = {"2002–04": (1, 2), "2006–08": (3, 4), "2010–12": (5, 6), "2014–16": (7, 8), "2018–23": (9, 11)}
MID = {"2002–04": 2003, "2006–08": 2007, "2010–12": 2011, "2014–16": 2015, "2018–23": 2021}
EDU = {"No degree": ORANGE, "Degree": BLUE}
BANDS = {"25–39": (25, 39), "25–34": (25, 34)}
MIN_N = 20  # per country, sex, education and period
COLS = {"essround", "cntry", "gndr", "agea", "pspwght", "edulvla", "edulvlb", "partner", "icpart1", "rshpsts"}


def load():
    frames = []
    for path in sorted((DATA / "ess").glob("*.zip")):
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            d = pd.read_csv(z.open(name), usecols=lambda c: c in COLS, low_memory=False)
        col, cuts = ("edulvlb", [-1, 229, 499, 800]) if "edulvlb" in d else ("edulvla", [0, 2, 4, 5])
        d["edu"] = pd.cut(pd.to_numeric(d[col], errors="coerce"), cuts, labels=["No degree", "No degree", "Degree"], ordered=False).astype(object)
        if "partner" in d or "icpart1" in d:
            d["couple"] = d["partner" if "partner" in d else "icpart1"].map({1: 1.0, 2: 0.0})
        else:
            d["couple"] = d.rshpsts.map({**{v: 1.0 for v in range(1, 7)}, 66: 0.0})
        print(path.name, f"couple {d.couple.mean():.3f} missing {d.couple.isna().mean():.3f}; edu missing {d.edu.isna().mean():.3f}")
        frames.append(d[["essround", "cntry", "gndr", "agea", "pspwght", "edu", "couple"]])
    d = pd.concat(frames, ignore_index=True)
    d = d[d.agea.between(25, 39) & d.gndr.isin([1, 2])].dropna(subset=["edu", "couple", "pspwght"])
    d["sex"] = d.gndr.map({1: "Men", 2: "Women"})
    for p, (lo, hi) in PERIODS.items():
        d.loc[d.essround.between(lo, hi), "period"] = p
    return d


def cells(d):
    def f(g):
        w, p = g.pspwght, np.average(g.couple, weights=g.pspwght)
        return pd.Series(dict(n=len(g), p=p, var=p * (1 - p) * (w ** 2).sum() / w.sum() ** 2))
    return d.groupby(["band", "sex", "edu", "cntry", "period"])[["couple", "pspwght"]].apply(f).reset_index()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    d = pd.concat([d[d.agea.between(*b)].assign(band=k) for k, b in BANDS.items()])
    c = cells(d)
    n = c[c.band == "25–34"].pivot_table(index="cntry", columns=["sex", "edu", "period"], values="n")
    n = n.reindex(columns=pd.MultiIndex.from_product([["Men", "Women"], list(EDU), list(PERIODS)]))
    keep = list(n.index[(n >= MIN_N).all(axis=1)])
    print(len(keep), "countries", keep, "| in every period but too few:", sorted(set(n.index[n.notna().all(axis=1)]) - set(keep)))
    c = c[c.cntry.isin(keep)]
    m = c.groupby(["band", "sex", "edu", "period"]).agg(value=("p", "mean"), var=("var", "sum"), k=("p", "size"),
                                                       n=("n", "sum")).reset_index()
    m["value"] *= 100
    m["se"] = 100 * np.sqrt(m["var"]) / m.k
    m["lo"], m["hi"] = m.value - 1.96 * m.se, m.value + 1.96 * m.se
    m.drop(columns="var").round(2).to_csv(OUTDIR / "coupling_by_education_europe.csv", index=False)
    w = c.pivot_table(index=["band", "sex", "edu", "cntry"], columns="period", values="p")
    ch = (100 * (w["2018–23"] - w["2010–12"])).rename("change").reset_index()
    s = ch.groupby(["band", "sex", "edu"]).change.agg(mean="mean", fell=lambda x: (x < 0).sum(), k="size").reset_index()
    se = m[m.period.isin(["2010–12", "2018–23"])].groupby(["band", "sex", "edu"]).se.apply(lambda x: np.sqrt((x ** 2).sum()))
    s = s.merge(se.rename("se").reset_index())
    s.round(2).to_csv(OUTDIR / "coupling_by_education_europe_changes.csv", index=False)
    print(m.pivot_table(index=["band", "sex", "edu"], columns="period", values="value").round(1).to_string())
    print(m.pivot_table(index=["band", "sex", "edu"], columns="period", values="se").round(1).to_string())
    print(s.round(1).to_string())
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Women", "Men"])
    for j, sex in enumerate(["Women", "Men"]):
        for k, (e, color) in enumerate(EDU.items()):
            g = m[(m.band == "25–39") & (m.sex == sex) & (m.edu == e)]
            fig.add_trace(go.Scatter(x=g.period.map(MID) + (k - 0.5) * 0.4, y=g.value, name=e, legendgroup=e, showlegend=j == 0,
                                     mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8),
                                     error_y=dict(type="data", array=1.96 * g.se, color=color, thickness=1, width=0),
                                     customdata=g[["period", "n"]], hovertemplate=f"{sex}, {e.lower()}, %{{customdata[0]}}: "
                                     "%{y:.1f}%<br>n = %{customdata[1]:,.0f}<extra></extra>"), row=1, col=j + 1)
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_xaxes(tickvals=list(MID.values()), ticktext=list(MID))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_layout(template="plotly_white", title=dict(text=f"Europe, ages 25–39: living with a partner, by education (mean of {len(keep)} countries)", x=0.01),
                      hovermode="closest", margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.12, x=0))
    write_html(fig, OUTDIR / "coupling_by_education_europe.html")


if __name__ == "__main__":
    main()
