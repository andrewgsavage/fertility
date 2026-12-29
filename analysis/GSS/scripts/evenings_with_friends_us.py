"""How often US adults aged 20-39 spend an evening with friends or go to a bar, General Social Survey.

Items socfrend and socbar, asked of part of the sample in most rounds since 1974: 1 almost daily, 2 once or twice a
week, 3 several times a month, 4 once a month, 5 several times a year, 6 once a year, 7 never. Weighted with wtssps;
95% intervals from the design (vstrat, vpsu). From 2021 many interviews are on the web.

Input: data_dir("GSS")/GSS_stata/gss7224_r3a.dta
Outputs, in analysis/GSS/outputs: evenings_with_friends_us.csv, evenings_with_friends_us.html
"""

import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

warnings.simplefilter("ignore")
DATA = data_dir("GSS") / "GSS_stata" / "gss7224_r3a.dta"
OUT = outputs_dir("GSS")
PERIODS = [(1974, 1978), (1982, 1986), (1988, 1991), (1993, 1996), (1998, 2002), (2004, 2008), (2010, 2014),
           (2016, 2018), (2021, 2024)]
BANDS = [(20, 29), (30, 39)]
ITEMS = {"socfrend": "Evening with friends", "socbar": "Evening at a bar"}


def estimate(d, yes):
    """Weighted share and its 95% half-width, in percent; strata with one cluster add no variance."""
    w = d.wtssps
    p = np.average(yes, weights=w)
    u = (w * (yes - p) / w.sum()).groupby([d.year, d.vstrat, d.vpsu]).sum()
    g = u.groupby(level=[0, 1])
    var = (g.var(ddof=1).fillna(0) * g.size()).sum()
    return 100 * p, 196 * var**0.5


def table():
    d = pd.read_stata(DATA, convert_categoricals=False,
                      columns=["year", "age", "wtssps", "vstrat", "vpsu", "mode", *ITEMS])
    rows = []
    for item in ITEMS:
        a = d[d[item].between(1, 7) & d.wtssps.notna()]
        for lo, hi in BANDS:
            b = a[a.age.between(lo, hi)]
            groups = [(y0, y1, "all", b[b.year.between(y0, y1)]) for y0, y1 in PERIODS]
            last = b[b.year.between(*PERIODS[-1])]
            groups += [(*PERIODS[-1], "in person", last[last["mode"] == 1]), (*PERIODS[-1], "web", last[last["mode"] == 4])]
            for y0, y1, mode, g in groups:
                for measure, top in [("weekly or more", 2), ("monthly or more", 4)]:
                    v, ci = estimate(g, (g[item] <= top).astype(float))
                    rows.append(dict(item=item, measure=measure, age_low=lo, age_high=hi, year_from=y0, year_to=y1,
                                     mode=mode, percent=round(v, 1), ci95=round(ci, 1), n=len(g)))
    return pd.DataFrame(rows)


def main():
    t = table()
    t.to_csv(OUT / "evenings_with_friends_us.csv", index=False, lineterminator="\n")
    s = t[(t["mode"] == "all") & (t.measure == "weekly or more")]
    fig = make_subplots(cols=2, subplot_titles=list(ITEMS.values()), shared_yaxes=True, horizontal_spacing=0.05)
    for col, item in enumerate(ITEMS, 1):
        for lo, hi in BANDS:
            g = s[(s["item"] == item) & (s.age_low == lo)]
            fig.add_trace(go.Scatter(
                x=(g.year_from + g.year_to) / 2, y=g.percent, name=f"{lo}–{hi}", legendgroup=str(lo),
                showlegend=col == 1, mode="lines+markers", line=dict(color=age_color((lo, hi)), width=2.5),
                error_y=dict(array=g.ci95, thickness=1, width=3),
                customdata=[f"{a}–{b}" for a, b in zip(g.year_from, g.year_to)],
                hovertemplate=f"{lo}–{hi}, " + "%{customdata}: %{y:.0f}%<extra></extra>"), row=1, col=col)
    fig.update_yaxes(range=[0, 60])
    fig.update_yaxes(title_text="% once a week or more", col=1)
    fig.update_xaxes(title_text="Survey years (middle of period)")
    fig.update_layout(template="plotly_white", title="US: evenings with friends and at bars, by age",
                      hovermode="closest", legend=dict(title="Age", orientation="h", x=0, y=-0.18),
                      margin=dict(t=80, b=110))
    write_html(fig, OUT / "evenings_with_friends_us.html")
    print(t[t.measure == "weekly or more"].to_string())


if __name__ == "__main__":
    main()
