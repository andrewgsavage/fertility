"""UK: share of 25-29s cohabiting or married, graduates and non-graduates, by sex, 1998-99 to 2023-24, from
Figure 7 of the Resolution Foundation's "Bye bye baby" (values from extract_figure7.py).

Input: analysis/resolution/intermediate/figure7_coupling.csv
Output: analysis/resolution/outputs/coupling_by_education_uk.html, coupling_by_education_uk_changes.csv
"""

import sys

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.assortative import BLUE, ORANGE
from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("resolution")
EDU = {"Non-graduate": ORANGE, "Graduate": BLUE}
PERIODS = {"1998-2000": (1998, 2000), "2009-11": (2009, 2011), "2016-18": (2016, 2018), "2021-23": (2021, 2023)}


def changes(d):
    rows = []
    for (sex, edu), g in d.groupby(["sex", "education"]):
        s = g.set_index("year").pct
        rows.append(dict(sex=sex, education=edu, **{f"y{y}": s[y] for y in (1998, 2010, 2019, 2023)},
                         **{k: s.loc[lo:hi].mean() for k, (lo, hi) in PERIODS.items()}, change_2010_23=s[2023] - s[2010],
                         change_3yr=s.loc[2021:2023].mean() - s.loc[2009:2011].mean()))
    return pd.DataFrame(rows)


def chart(d):
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Women", "Men"])
    for j, sex in enumerate(["Women", "Men"]):
        for e, color in EDU.items():
            g = d[(d.sex == sex) & (d.education == e)]
            fy = [f"{y}–{(y + 1) % 100:02d}" for y in g.year]
            fig.add_trace(go.Scatter(x=g.year, y=g.pct, name=e, legendgroup=e, showlegend=j == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=6), customdata=fy,
                                     hovertemplate=f"{sex}, {e.lower()}, %{{customdata}}: %{{y:.1f}}%<extra></extra>"), row=1, col=j + 1)
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    ticks = [1998, 2004, 2010, 2016, 2022]
    fig.update_xaxes(tickvals=ticks, ticktext=[f"{y}–{(y + 1) % 100:02d}" for y in ticks])
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_layout(template="plotly_white", title=dict(text="UK, ages 25–29: cohabiting or married, by education", x=0.01),
                      hovermode="closest", margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.12, x=0))
    return fig


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.read_csv(intermediate_dir("resolution") / "figure7_coupling.csv")
    c = changes(d).round(1)
    c.to_csv(OUT / "coupling_by_education_uk_changes.csv", index=False)
    print(c.to_string())
    write_html(chart(d), OUT / "coupling_by_education_uk.html")


if __name__ == "__main__":
    main()
