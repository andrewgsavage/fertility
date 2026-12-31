"""Charts for docs/detail/in-person-socialising.md from outputs/adult_socialising.csv (fetch_adult_socialising.py).

canada_friends_by_partner.html: share who saw a friend that day, with and without a partner at home.
italy_friends.html: Italians who see friends daily and weekly, and who went to a disco, every year.
The yearly Italian values are joined, not smoothed: their year-to-year noise is under 2% of the axis (common/smooth.py), and
the drop in 2020-2021 is itself a finding.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

OUT = outputs_dir("time_use")
AGES = {a: age_color(a) for a in ("20–24", "25–34", "35–44")}
GROUPS = {"no partner": ("No partner at home", "#7b3294"), "partner": ("Living with a partner", "#1b7837")}


def style(fig, title, height):
    fig.update_layout(title=title, template="plotly_white", height=height, hovermode="x unified",
                      legend=dict(orientation="h", y=-0.12), margin=dict(l=60, r=20, t=100, b=60))
    fig.update_annotations(font_size=13)


def canada(d):
    d = d[(d.country == "Canada") & d.group.isin(GROUPS)]
    ages = ["25–34", "35–44"]
    fig = make_subplots(1, 2, subplot_titles=[f"Ages {a}" for a in ages], shared_yaxes=True, horizontal_spacing=0.05)
    for col, age in enumerate(ages, 1):
        for group, (name, color) in GROUPS.items():
            g = d[(d.age == age) & (d.group == group)].sort_values("year")
            fig.add_trace(go.Scatter(
                x=g.year, y=g.value, name=name, legendgroup=group, showlegend=col == 1, mode="lines+markers",
                line=dict(color=color, width=2.4), marker=dict(size=7), hovertemplate="%{y:.0f}%",
                error_y=dict(type="data", symmetric=False, array=g.hi - g.value, arrayminus=g.value - g.lo, thickness=1,
                             width=3)), 1, col)
    style(fig, "Canada: share who saw a friend that day, by whether they live with a partner", 480)
    fig.update_yaxes(range=[0, 70], dtick=10)
    fig.update_yaxes(title_text="% on the diary day", col=1)
    fig.update_xaxes(range=[1984, 2024], dtick=10, tick0=1990)
    write_html(fig, OUT / "canada_friends_by_partner.html")


def italy(d):
    panels = {"daily_friends": "Sees friends every day", "weekly_friends": "Sees friends at least once a week",
              "disco": "Went to a disco in the last year"}
    fig = make_subplots(1, 3, subplot_titles=list(panels.values()), shared_yaxes=True, horizontal_spacing=0.03)
    for col, measure in enumerate(panels, 1):
        for age, color in AGES.items():
            g = d[(d.country == "Italy") & (d.measure == measure) & (d.age == age)].set_index("year").value
            g = g.reindex(range(g.index.min(), g.index.max() + 1))  # no survey in 2004: leave a gap
            fig.add_trace(go.Scatter(x=g.index, y=g, name=age, legendgroup=age, showlegend=col == 1, mode="lines+markers",
                                     marker=dict(size=4), line=dict(color=color, width=2), hovertemplate="%{y:.0f}%"), 1, col)
    style(fig, "Italy: seeing friends and going to discos, by age", 480)
    fig.update_yaxes(range=[0, 100], dtick=20)
    fig.update_yaxes(title_text="% of people", col=1)
    fig.update_xaxes(range=[2000, 2026], dtick=10, tick0=2000)
    write_html(fig, OUT / "italy_friends.html")


def main():
    d = pd.read_csv(OUT / "adult_socialising.csv")
    canada(d)
    italy(d)


if __name__ == "__main__":
    main()
