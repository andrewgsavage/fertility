"""Share of 25-35s with a child, by own political views and sex, US.

General Social Survey cumulative file 1972-2024 (NORC): childs, polviews (1-3 liberal, 4 moderate,
5-7 conservative), age, sex, wtssps weight, pooled into windows. Prints the data table and, for
2008-12 to 2021-24, the change split into mix (shares of each view) and within-view parts.

Input (download into GSS/data/ and unzip - not tracked in git):
  https://gss.norc.org/content/dam/gss/get-the-data/documents/stata/GSS_stata.zip
  -> GSS/data/GSS_stata/gss7224_r3a.dta
"""

import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plotting import write_html

warnings.simplefilter("ignore")
DATA = data_dir("GSS") / "GSS_stata" / "gss7224_r3a.dta"
OUTPUT = outputs_dir("GSS") / "parenthood_by_politics_us.html"
WINDOWS = [(1974, 1980), (1982, 1987), (1988, 1991), (1993, 1998), (2000, 2006), (2008, 2012),
           (2014, 2018), (2021, 2024)]
COLORS = {"Conservative": "#d62728", "Moderate": "#7f7f7f", "Liberal": "#1f77b4"}


def label(y):
    for lo, hi in WINDOWS:
        if lo <= y <= hi:
            return f"{lo}–{hi % 100:02d}"


def load():
    d = pd.read_stata(DATA, convert_categoricals=False,
                      columns=["year", "age", "sex", "polviews", "childs", "wtssps"])
    d = d[d.age.between(25, 35)].dropna(subset=["polviews", "childs", "wtssps", "sex"]).copy()
    d["window"] = d.year.map(label)
    d = d.dropna(subset=["window"])
    d["gender"] = d.sex.map({1: "Men", 2: "Women"})
    d["view"] = np.select([d.polviews <= 3, d.polviews >= 5], ["Liberal", "Conservative"], "Moderate")
    d["parent"] = (d.childs > 0) * 100.0
    rows = []
    for (s, w), g in d.groupby(["gender", "window"]):
        for v, h in g.groupby("view"):
            rows.append(dict(gender=s, window=w, view=v, n=len(h), share=h.wtssps.sum() / g.wtssps.sum(),
                             rate=np.average(h.parent, weights=h.wtssps)))
    return pd.DataFrame(rows)


def report(r):
    for c in ("rate", "share", "n"):
        print(c)
        print(r.pivot_table(index=["gender", "window"], columns="view", values=c).round(3).to_string())
    for s, g in r.groupby("gender"):
        a, b = (g[g.window == w].set_index("view") for w in ("2008–12", "2021–24"))
        print(s, "total", round((b.share * b.rate).sum() - (a.share * a.rate).sum(), 1),
              "mix", round(((b.share - a.share) * (a.rate + b.rate) / 2).sum(), 1),
              "within", ((b.rate - a.rate) * (a.share + b.share) / 2).round(1).to_dict())


def plot(r):
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, subplot_titles=("Women", "Men"), horizontal_spacing=0.05)
    for i, s in enumerate(["Women", "Men"], 1):
        for v, c in COLORS.items():
            x = r[(r.gender == s) & (r["view"] == v)]
            fig.add_trace(go.Scatter(x=x.window, y=x.rate, mode="lines+markers", name=v, legendgroup=v,
                                     showlegend=i == 1, line=dict(color=c), customdata=x.n,
                                     hovertemplate=v + " %{x}: %{y:.0f}% (n=%{customdata})<extra></extra>"),
                          row=1, col=i)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_layout(template="plotly_white", title="US: % aged 25–35 with a child, by own political views (GSS)",
                      legend=dict(x=1.02, y=1.0, xanchor="left", yanchor="top"),
                      margin=dict(r=110, t=90), hovermode="closest")
    return fig


if __name__ == "__main__":
    r = load()
    report(r)
    write_html(plot(r), OUTPUT)
