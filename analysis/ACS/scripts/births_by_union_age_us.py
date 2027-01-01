"""US births per 1,000 women in a couple and not in a couple, by single year of age, a line per three pooled years, and the share in a couple.

Reads outputs/acs_births_by_union.csv (acs_births_by_union.py, which defines couples and births). Pooled because single ages are noisy.
Outputs: births_by_union_age_us.html, coupled_by_age_us.html and births_by_union_age_us.csv in analysis/ACS/outputs/.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import period_axis, period_color
from common.plotting import write_html, y_limits_switch

OUT = outputs_dir("ACS")
PERIODS = [(2008, 2010), (2013, 2015), (2017, 2019), (2022, 2024)]
AGES = (20, 45)
PANELS = {"Women in a couple": "in_couple", "Women not in a couple": "not_in_couple"}


def table():
    d = pd.read_csv(OUT / "acs_births_by_union.csv")
    d = d[d.age.between(*AGES)]
    rows = []
    for lo, hi in PERIODS:
        x = d[d.year.between(lo, hi)].groupby("age")[["women", "coupled", "births_coupled", "births_uncoupled"]].sum()
        rows.append(pd.DataFrame({"period": f"{lo}–{hi}", "in_couple": 1000 * x.births_coupled / x.coupled,
                                  "not_in_couple": 1000 * x.births_uncoupled / (x.women - x.coupled),
                                  "share_in_couple": 100 * x.coupled / x.women}).reset_index())
    return pd.concat(rows, ignore_index=True)


def add_lines(fig, d, column, hover, col=None):
    axis = period_axis(PERIODS[0][0], PERIODS[-1][1])
    for period, x in d.groupby("period"):
        fig.add_trace(go.Scatter(x=x.age, y=x[column], name=period, legendgroup=period, showlegend=col in (None, 1), mode="lines",
                                 line=dict(color=period_color(period, axis), width=2.4), hovertemplate=f"{hover}, aged %{{x}}, {period}: %{{y:.0f}}<extra></extra>"),
                      **({"row": 1, "col": col} if col else {}))


def style(fig, title):
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.97, yanchor="top"), height=520, hovermode="closest",
                      margin=dict(t=120, r=20, l=60, b=50), legend=dict(orientation="h", x=0, y=1.08, yanchor="bottom", font=dict(size=11)))
    fig.update_xaxes(title_text="Age", dtick=5, tick0=20)


if __name__ == "__main__":
    d = table()
    d.round(2).to_csv(OUT / "births_by_union_age_us.csv", index=False)
    fig = make_subplots(rows=1, cols=2, subplot_titles=list(PANELS), horizontal_spacing=0.08)
    for col, (label, column) in enumerate(PANELS.items(), 1):
        add_lines(fig, d, column, label, col)
    style(fig, "Births per 1,000 women in and outside couples, by age, US")
    fig.update_yaxes(title_text="Births per 1,000 women a year", col=1)
    y_limits_switch(fig, y=1.08)
    write_html(fig, OUT / "births_by_union_age_us.html")
    share = go.Figure()
    add_lines(share, d, "share_in_couple", "% in a couple")
    style(share, "Women in a couple, % of all women that age, US")
    share.update_yaxes(rangemode="tozero", ticksuffix="%")
    write_html(share, OUT / "coupled_by_age_us.html")
    print(d.pivot(index="age", columns="period", values=["in_couple", "not_in_couple", "share_in_couple"]).round(0).astype(int).to_string())
