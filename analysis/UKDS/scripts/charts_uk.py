"""Coupling by own wealth (Great Britain), time with others and first births among childless couples by age (UK), from UK Data Service surveys.

Reads the disclosure-checked tables in analysis/UKDS/intermediate/ that a person makes with run_ukds.py
(research/ukds-run.md). The survey files themselves can't be given to AI tools.
Writes outputs/coupling_by_wealth_gb.html, coupling_by_wealth_gb_cohort.html, children_by_wealth_gb.html, children_by_wealth_gb_cohort.html, first_births_couples_uk.html, property_by_partner_gb.html, expects_child_uk.html, time_with_others_uk.html, time_with_others_by_sex_uk.html and
coupling_by_wealth_change.csv and children_by_wealth_change.csv (averages of the first two and last two rounds, for the docs' table).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plot_colors import age_color, income_colors
from common.plotting import empty_panel, write_html, y_limits_switch
from common.smooth import mark_change

AGES = ["20-24", "25-29", "30-34", "35-39"]
SEXES = ["Women", "Men"]
WEALTH = income_colors(["Lowest third", "Middle third", "Highest third"])
FIRST, LAST = ["2010-2012", "2012-2014"], ["2018-2020", "2020-2022"]
COMPANY = {"known_others": "People they know from<br>outside the household", "household_adults": "Adults they live with", "alone": "Alone"}
UNION = {"No partner": "#f58518", "Partner": "#4c78a8"}
SURVEYS = {"2000-2001": "#8cbfe6", "2014-2015": "#08306b"}


def style(fig, title, height):
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"), height=height, hovermode="closest",
                      margin=dict(t=130, r=20, l=50, b=40),
                      legend=dict(orientation="h", x=0, yanchor="bottom", font=dict(size=11)))


def line(x, y, se, name, color, showlegend, hover):
    return go.Scatter(x=x, y=y, name=name, legendgroup=name, showlegend=showlegend, mode="lines+markers",
                      line=dict(color=color, width=2.2), marker=dict(size=7), hovertemplate=hover + "<extra></extra>",
                      error_y=dict(type="data", array=1.96 * se, color=color, thickness=1, width=0))


def by_wealth(d, title):
    fig = make_subplots(rows=2, cols=len(AGES), subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in AGES],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(AGES, 1):
            for k, (group, color) in enumerate(WEALTH.items()):
                x = d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("period")
                # Rounds run over two years; nudge the groups so their intervals don't overlap.
                middle = x.period.str[:4].astype(int) + 1 + 0.15 * (k - 1)
                hover = f"{sex} {age}, {group.lower()}, %{{customdata}}: %{{y:.0f}}%"
                fig.add_trace(line(middle, x.value, x.se, group, color, i == j == 1, hover).update(
                    customdata=x.period.str.replace("-", "–")), row=i, col=j)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[2010, 2022], dtick=5, tick0=2010)
    style(fig, title, 680)
    fig.update_layout(legend_y=1.06)
    y_limits_switch(fig, y=1.06)
    return fig


def by_wealth_cohort(d, title):
    """A panel per wealth group and a line per age band, by approximate birth year: the middle of the round less that of the band."""
    fig = make_subplots(rows=2, cols=len(WEALTH), subplot_titles=[f"{s}, {g.lower()}" for s in SEXES for g in WEALTH],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, group in enumerate(WEALTH, 1):
            for age in AGES:
                x = d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("period")
                born, name = x.period.str[:4].astype(int) + 1 - (int(age[:2]) + 2), age.replace("-", "–")
                hover = f"{sex} {name}, {group.lower()}, born about %{{x}} (%{{customdata}}): %{{y:.0f}}%"
                fig.add_trace(line(born, x.value, x.se, name, age_color(age), i == j == 1, hover).update(
                    customdata=x.period.str.replace("-", "–")), row=i, col=j)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[1972, 2001], dtick=5, tick0=1975)
    fig.update_xaxes(title_text="Birth year", row=2)
    style(fig, title, 690)
    fig.update_layout(legend_y=1.06, margin_b=50)
    y_limits_switch(fig, y=1.06)
    return fig


def with_others(d, sexes, title, height):
    titles = [f"{'' if s == 'Both' else s + ': '}{c}" for s in sexes for c in COMPANY.values()]
    fig = make_subplots(rows=len(sexes), cols=3, subplot_titles=titles, horizontal_spacing=0.06, vertical_spacing=0.17)
    for i, sex in enumerate(sexes, 1):
        for j, measure in enumerate(COMPANY, 1):
            for survey, color in SURVEYS.items():
                x = d[(d.sex == sex) & (d.measure == measure) & (d.period == survey)].sort_values("age")
                name = survey[:5].replace("-", "–") + survey[-2:]
                hours = x.value / 60
                hover = f"%{{x}}, {name}: %{{y:.1f}} hours a day"
                fig.add_trace(line(x.age.str.replace("-", "–"), hours, x.se / 60, name, color, i == j == 1, hover), row=i, col=j)
    fig.update_yaxes(dtick=1)
    fig.update_yaxes(title_text="Hours a day", col=1)
    fig.update_annotations(font_size=13)
    style(fig, title, height)
    y = 1 + 45 / (height - 170)  # above the two-line panel titles
    fig.update_layout(legend_y=y)
    y_limits_switch(fig, y=y)
    return fig


def change(d):
    rows = []
    for (sex, age, group), x in d.groupby(["sex", "age", "group"]):
        a, b = (x[x.period.isin(p)] for p in (FIRST, LAST))
        if len(a) == len(b) == 2:
            rows.append([sex, age, group, a.value.mean(), b.value.mean(), b.value.mean() - a.value.mean(),
                         1.96 * np.sqrt((a.se**2).sum() + (b.se**2).sum()) / 2])
    return pd.DataFrame(rows, columns=["sex", "age", "group", "first", "last", "change", "ci"]).round(1)


def first_births(d):
    """Yearly chance that a childless couple has a first child. The British Household Panel Survey, a separate sample, is lighter."""
    ages = [a for a in AGES if a != "20-24"]
    fig = make_subplots(rows=1, cols=2, subplot_titles=SEXES, horizontal_spacing=0.07)
    for j, sex in enumerate(SEXES, 1):
        for k, age in enumerate(ages):
            x = d[(d.sex == sex) & (d.age == age)].sort_values("period")
            first, last = x.period.str[:4].astype(int), x.period.str[5:].astype(int)
            x = x.assign(middle=(first + last) / 2 + 0.5 + 0.25 * (k - 1), old=last < 2009)
            for old, part in x.groupby("old"):
                name = age.replace("-", "–")
                hover = f"{sex} {name}, %{{customdata}}: %{{y:.0f}}%"
                fig.add_trace(line(part.middle, part.value, part.se, name, age_color(age), j == 1 and not old, hover).update(
                    customdata=part.period.str.replace("-", "–"), opacity=0.4 if old else 1), row=1, col=j)
    fig.update_yaxes(ticksuffix="%", range=[0, 25])
    fig.update_xaxes(range=[1998, 2026], dtick=5, tick0=2000)
    style(fig, "Childless couples having a first child within a year, by age, United Kingdom", 480)
    fig.update_layout(legend_y=1.08)
    return fig


def property_by_union(d):
    fig = make_subplots(rows=2, cols=3, subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in AGES[1:]],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(AGES[1:], 1):
            for k, (group, color) in enumerate(UNION.items()):
                x = d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("period")
                hover = f"{sex} {age}, {group.lower()}, %{{customdata}}: %{{y:.0f}}%"
                fig.add_trace(line(x.period.str[:4].astype(int) + 1 + 0.15 * k, x.value, x.se, group, color, i == j == 1, hover).update(
                    customdata=x.period.str.replace("-", "–")), row=i, col=j)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[2010, 2022], dtick=5, tick0=2010)
    style(fig, "Owning property by whether living with a partner, Great Britain", 680)
    fig.update_layout(legend_y=1.06)
    y_limits_switch(fig, y=1.06)
    return fig


def expects_child(d):
    """Childless people who expect a child. The British Household Panel Survey, a separate sample, is lighter."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=SEXES, horizontal_spacing=0.07)
    for j, sex in enumerate(SEXES, 1):
        for k, age in enumerate(AGES):
            x = d[(d.sex == sex) & (d.age == age)].sort_values("period")
            first, last = x.period.str[:4].astype(int), x.period.str[5:].astype(int)
            x = x.assign(middle=(first + last) / 2 + 0.5 + 0.25 * (k - 1.5), old=last < 2009)
            for old, part in x.groupby("old"):
                name = age.replace("-", "–")
                hover = f"{sex} {name}, %{{customdata}}: %{{y:.0f}}%"
                fig.add_trace(line(part.middle, part.value, part.se, name, age_color(age), j == 1 and not old, hover).update(
                    customdata=part.period.str.replace("-", "–"), opacity=0.4 if old else 1), row=1, col=j)
    mark_change(fig, 2015, "Mostly online<br>from 2018–20")
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_xaxes(range=[1998, 2026], dtick=5, tick0=2000)
    style(fig, "Childless people who expect to have a child, by age, United Kingdom", 500)
    fig.update_layout(legend_y=1.08)
    return fig


if __name__ == "__main__":
    folder, out = intermediate_dir("UKDS"), outputs_dir("UKDS")
    wealth = pd.read_csv(folder / "was_coupling_by_wealth.csv").dropna(subset=["value"])
    union = wealth[(wealth.breakdown == "union") & (wealth.measure == "owns_property")]
    write_html(property_by_union(union), out / "property_by_partner_gb.html")
    wealth = wealth[wealth.breakdown == "wealth_third"]
    wealth, children = wealth[wealth.measure == "partner"], wealth[wealth.measure == "dependent_child"]
    title = "Living with a partner by own wealth{}, Great Britain"
    write_html(by_wealth(wealth, title.format("")), out / "coupling_by_wealth_gb.html")
    write_html(by_wealth_cohort(wealth, title.format(" and birth year")), out / "coupling_by_wealth_gb_cohort.html")
    change(wealth[wealth.age.isin(AGES)]).to_csv(out / "coupling_by_wealth_change.csv", index=False)
    # Men aged 20-24: most rounds are withheld. The low values go first, so the ones left would look too high.
    children = children[children.age.isin(AGES) & ((children.age != "20-24") | (children.sex == "Women"))]
    title = "Living with a dependent child by own wealth{}, Great Britain"
    write_html(empty_panel(by_wealth(children, title.format("")), 2, 1), out / "children_by_wealth_gb.html")
    write_html(by_wealth_cohort(children, title.format(" and birth year")), out / "children_by_wealth_gb_cohort.html")
    change(children).to_csv(out / "children_by_wealth_change.csv", index=False)
    births = pd.read_csv(folder / "ukhls_transitions.csv").dropna(subset=["value"])
    expects = births[(births.measure == "wants_child") & (births.breakdown == "all") & (births.period >= "1997")]
    write_html(expects_child(expects), out / "expects_child_uk.html")
    births = births[(births.measure == "first_child") & (births.breakdown == "all") & (births.period >= "1997")]
    write_html(first_births(births), out / "first_births_couples_uk.html")
    time = pd.read_csv(folder / "time_use_company.csv").dropna(subset=["value"])
    time = time[time.breakdown == "all"]
    title = "Time by company, without sleep, work and study, United Kingdom"
    write_html(with_others(time, ["Both"], title, 480), out / "time_with_others_uk.html")
    write_html(with_others(time, SEXES, title + ", women and men", 760), out / "time_with_others_by_sex_uk.html")
