"""Coupling by own earnings, and couples with children by housing, UK, from Households Below Average Income.

Reads analysis/DWP/intermediate/hbai_coupling.csv, the disclosure-checked table a person makes with
hbai_coupling_by_earnings.py (research/hbai-run.md). The survey files themselves can't be given to AI tools.
Writes outputs/coupling_by_earnings_uk.html, earnings_groups_share_uk.html, children_by_earnings_uk.html, the same three by birth year (_cohort), couples_child_under_2_by_housing_uk.html,
couples_child_by_housing_uk.html, homes_share_uk.html, coupling_by_home_uk.html and hbai_change.csv (three-year means, 2009-11 and 2022-24, for the docs' tables).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plot_colors import NO_INCOME_LINE, age_color, income_colors
from common.plotting import empty_panel, keep_legend, write_html, y_limits_switch
from common.smooth import mark_change, trend_traces

START = 2000
SKIP = 2020  # DWP doesn't publish 2020/21 because of its sample quality
PHONE = 2021  # the only year charted that was collected by telephone
AGES = ["20-24", "25-29", "30-34", "35-39"]
SEXES = ["Women", "Men"]
THIRDS = income_colors(["Lowest third", "Middle third", "Highest third"])
EARNINGS = {"No earnings": NO_INCOME_LINE["color"]} | THIRDS
SHARES = {"No earnings": NO_INCOME_LINE["color"], "Each third of earners": THIRDS["Middle third"]}
HOUSING = {"Owned": "#1f77b4", "Private rent": "#d95f02"}  # too few couples in social housing to chart
HOMES = {"Someone else's home": "#8c8c8c", "Social rent": "#7b5ea7", "Private rent": HOUSING["Private rent"], "Owned": HOUSING["Owned"]}
HOME_MEASURES = {"others_home": "Someone else's home", "social_rent": "Social rent", "private_rent": "Private rent", "owned": "Owned"}
PERIODS = {"base": [2009, 2010, 2011], "latest": [2022, 2023, 2024]}


def load():
    d = pd.read_csv(intermediate_dir("DWP") / "hbai_coupling.csv")
    return d[(d.year >= START) & (d.year != SKIP)].dropna(subset=["percent"])


def group_shares(d):
    """Percent of everyone in each earnings group. The thirds are equal by definition, so one row stands for all three."""
    a = d[(d.breakdown == "all") & (d.measure == "any_earnings")].assign(breakdown="group_share", measure="share")
    return pd.concat([a.assign(group="No earnings", percent=100 - a.percent),
                      a.assign(group="Each third of earners", percent=a.percent / 3, se=a.se / 3)])


def home_shares(d):
    """Percent of everyone in each kind of home."""
    a = d[(d.breakdown == "all") & d.measure.isin(HOME_MEASURES)]
    return a.assign(group=a.measure.map(HOME_MEASURES), breakdown="home_share", measure="share")


def grid(d, breakdown, measure, groups, title, ages=AGES):
    d = d[(d.breakdown == breakdown) & (d.measure == measure)]
    fig = make_subplots(rows=2, cols=len(ages), subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in ages],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(ages, 1):
            for group, color in groups.items():
                x = d[(d.sex == sex) & (d.age == age) & (d.group == group)]
                for trace in trend_traces(x.year, x.percent, name=group, color=color, showlegend=i == j == 1,
                                          dash=NO_INCOME_LINE["dash"] if group == "No earnings" else None,
                                          hovertemplate=f"{sex} {age}, {group.lower()}, %{{x}}: %{{y:.0f}}%<extra></extra>"):
                    fig.add_trace(trace, row=i, col=j)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[START - 0.5, 2025], dtick=5, tick0=2000)
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"), height=690, margin=dict(t=140, r=20, l=50, b=40),
                      legend=dict(orientation="h", x=0, y=1.05, yanchor="bottom", font=dict(size=11)), hovermode="closest")
    mark_change(fig, 2019.5, "By phone<br>2020–22")  # face to face again for most from April 2022
    y_limits_switch(fig, y=1.1)
    return keep_legend(fig)


def by_cohort(d, breakdown, measure, groups, title):
    """A panel per earnings group and a line per age band, by approximate birth year: the year less the band's middle age."""
    d = d[(d.breakdown == breakdown) & (d.measure == measure)]
    fig = make_subplots(rows=2, cols=len(groups), subplot_titles=[f"{s}, {g.lower()}" for s in SEXES for g in groups],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, group in enumerate(groups, 1):
            for age in AGES:
                x = d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("year")
                middle, name = int(age[:2]) + 2, age.replace("-", "–")
                dots, line = trend_traces(x.year - middle, x.percent, name=name, color=age_color(age), showlegend=i == j == 1,
                                          hovertemplate=f"{sex} {name}, {group.lower()}, born about %{{x}}: %{{y:.0f}}%<extra></extra>")
                dots.marker.symbol = ["circle-open" if born + middle == PHONE else "circle" for born in dots.x]
                fig.add_trace(dots, row=i, col=j)
                fig.add_trace(line, row=i, col=j)
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="Collected by phone, 2021/22",
                             marker=dict(symbol="circle-open", size=6, color="#666666")), row=1, col=1)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[START - 38, 2004], dtick=10, tick0=1970)
    fig.update_xaxes(title_text="Birth year", row=2)
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"), height=690,
                      margin=dict(t=140, r=20, l=50, b=50), hovermode="closest",
                      legend=dict(orientation="h", x=0, y=1.05, yanchor="bottom", font=dict(size=11)))
    y_limits_switch(fig, y=1.1)
    return keep_legend(fig)


def change(d):
    rows = []
    for key, x in d.groupby(["breakdown", "measure", "sex", "age", "group"]):
        a, b = (x[x.year.isin(years)] for years in PERIODS.values())
        if len(a) < 3 or len(b) < 3:
            continue
        rows.append([*key, a.percent.mean(), b.percent.mean(), b.percent.mean() - a.percent.mean(),
                     1.96 * np.sqrt((a.se**2).sum() + (b.se**2).sum()) / 3])
    return pd.DataFrame(rows, columns=["breakdown", "measure", "sex", "age", "group", "base", "latest", "change", "ci"]).round(1)


if __name__ == "__main__":
    d, out = load(), outputs_dir("DWP")
    d = pd.concat([d, group_shares(d), home_shares(d)])
    change(d).to_csv(out / "hbai_change.csv", index=False)
    write_html(grid(d, "earnings", "partner", EARNINGS, "Living with a partner by own earnings, United Kingdom"),
               out / "coupling_by_earnings_uk.html")
    write_html(grid(d, "group_share", "share", SHARES, "Share of all people in each earnings group, United Kingdom"),
               out / "earnings_groups_share_uk.html")
    write_html(by_cohort(d, "earnings", "partner", EARNINGS, "Living with a partner by own earnings and birth year, United Kingdom"),
               out / "coupling_by_earnings_uk_cohort.html")
    write_html(by_cohort(d, "group_share", "share", SHARES, "Share of all people in each earnings group by birth year, United Kingdom"),
               out / "earnings_groups_share_uk_cohort.html")
    couples, older = "couples_by_housing", AGES[1:]  # too few couples under 25 own their home
    # At 20-24 too many years are withheld for men, and for women in the top two thirds. The low values go first, so
    # the ones left would look too high.
    children = d[(d.age != "20-24") | ((d.sex == "Women") & d.group.isin(["Lowest third", "No earnings"]))]
    title = "Living with a dependent child by own earnings{}, United Kingdom"
    write_html(empty_panel(grid(children, "earnings", "dependent_child", EARNINGS, title.format("")), 2, 1),
               out / "children_by_earnings_uk.html")
    write_html(by_cohort(children, "earnings", "dependent_child", EARNINGS, title.format(" and birth year")),
               out / "children_by_earnings_uk_cohort.html")
    young = AGES[1:3]
    write_html(grid(d, "home_share", "share", HOMES, "Share of all people in each kind of home, United Kingdom", young), out / "homes_share_uk.html")
    write_html(grid(d, "housing", "partner", HOMES, "Living with a partner by kind of home, United Kingdom", young), out / "coupling_by_home_uk.html")
    write_html(grid(d, couples, "child_under_2", HOUSING, "Couples with a child under 2 by housing, United Kingdom", older),
               out / "couples_child_under_2_by_housing_uk.html")
    write_html(grid(d, couples, "dependent_child", HOUSING, "Couples with a dependent child by housing, United Kingdom", older),
               out / "couples_child_by_housing_uk.html")
