"""Living with a partner in the UK by age, sex and degree, from the April-June Labour Force Survey household files.

Reads analysis/ONS/intermediate/lfs_living_arrangements.csv, the disclosure-checked table a person makes with
lfs_household_living_arrangements.py (research/lfs-household-run.md). The survey files themselves can't be given to
AI tools. Writes outputs/coupling_lfs_uk_age.html, coupling_lfs_uk_education.html and coupling_lfs_uk_change.csv
(three-year means, 2009-11 and the latest three years, printed as the rows of the docs' tables).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch

START = 2000
AGES = ["20-24", "25-29", "30-34", "35-39"]
BREAK = 2020  # first contact moved from face to face to telephone, so lines are cut before it
SEXES = ["Women", "Men"]
EDUCATION = {"Degree": "#1f77b4", "No degree": "#d95f02"}
BASE = [2009, 2010, 2011]


def load():
    d = pd.read_csv(intermediate_dir("ONS") / "lfs_living_arrangements.csv")
    return d[(d.measure == "partner") & (d.year >= START) & d.age.isin(AGES)]


def one(d, sex, age, group):
    return d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("year")


def line(x, name, color, showlegend, label):
    """Joined points: the noise is under 2% of the axis height, too small to need smoothing."""
    x = pd.concat([x, pd.DataFrame({"year": [BREAK - 0.5]})]).sort_values("year")
    return go.Scatter(x=x.year, y=x.percent, mode="lines+markers", name=name, legendgroup=name, showlegend=showlegend,
                      line=dict(color=color, width=2), marker=dict(size=4),
                      hovertemplate=label + ", %{x}: %{y:.1f}%<extra></extra>")


def finish(fig, title, height):
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[START - 0.5, 2026.5], dtick=5, tick0=2000)
    fig.update_layout(template="plotly_white", title=title, height=height, margin=dict(t=120, r=20, l=50, b=40),
                      legend=dict(orientation="h", x=0, y=1.06, yanchor="bottom"), hovermode="closest")


def by_age(d):
    fig = make_subplots(rows=1, cols=2, subplot_titles=SEXES, horizontal_spacing=0.07)
    for j, sex in enumerate(SEXES, 1):
        for age in AGES:
            x = one(d, sex, age, "All")
            fig.add_trace(line(x, age.replace("-", "–"), age_color(age), j == 1, f"{sex} {age}"), row=1, col=j)
    finish(fig, "Living with a partner by age, United Kingdom", 520)
    y_limits_switch(fig, y=1.07)
    return fig


def by_education(d):
    ages = [a for a in AGES if a != "20-24"]
    fig = make_subplots(rows=2, cols=3, subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in ages],
                        horizontal_spacing=0.06, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(ages, 1):
            for group, color in EDUCATION.items():
                x = one(d, sex, age, group)
                fig.add_trace(line(x, group, color, i == j == 1, f"{sex} {age}, {group.lower()}"), row=i, col=j)
    finish(fig, "Living with a partner by degree, United Kingdom", 680)
    y_limits_switch(fig, y=1.06)
    return fig


def change(d):
    """Mean of three years, 2009-11 and the latest three, with the change and its 95% interval."""
    last = sorted(d.year.unique())[-3:]
    rows = []
    for (group, sex, age), x in d.groupby(["group", "sex", "age"]):
        a, b = x[x.year.isin(BASE)], x[x.year.isin(last)]
        if len(a.dropna()) < 3 or len(b.dropna()) < 3:
            continue
        se = np.sqrt((a.se**2).sum() + (b.se**2).sum()) / 3
        rows.append(dict(group=group, sex=sex, age=age, base=a.percent.mean(), latest=b.percent.mean(),
                         change=b.percent.mean() - a.percent.mean(), ci=1.96 * se))
    return pd.DataFrame(rows).round(1), last


if __name__ == "__main__":
    d = load()
    t, last = change(d)
    t.to_csv(outputs_dir("ONS") / "coupling_lfs_uk_change.csv", index=False)
    print(last, "\n", t.to_string())
    write_html(by_age(d), outputs_dir("ONS") / "coupling_lfs_uk_age.html")
    write_html(by_education(d), outputs_dir("ONS") / "coupling_lfs_uk_education.html")
