"""Living with a partner, with parents, alone and with a child in the UK by age, sex and degree, from the April-June Labour Force Survey household files.

Reads analysis/ONS/intermediate/lfs_living_arrangements.csv, the disclosure-checked table a person makes with
lfs_household_living_arrangements.py (research/lfs-household-run.md). The survey files themselves can't be given to
AI tools. Writes outputs/coupling_lfs_uk_age.html, coupling_lfs_uk_education.html, one chart by degree for each of MEASURES,
one by highest qualification for those and living with a partner (*_lfs_uk_level.html), degree_share_lfs_uk.html and coupling_lfs_uk_change.csv (three-year means, 2009-11 and the latest three years, printed as the rows of the docs' tables).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plot_colors import EDU3_COLORS, age_color
from common.plotting import write_html, y_limits_switch
from common.smooth import mark_change, trend_traces

START = 2000
AGES = ["20-24", "25-29", "30-34", "35-39"]
BREAK = 2020  # first contact moved from face to face to telephone
SEXES = ["Women", "Men"]
EDUCATION = {"Degree": "#1f77b4", "No degree": "#d95f02"}
# Too few people have other or no qualifications to chart, so they are only in the chart of shares.
LEVELS = dict(zip(["GCSE A*-C", "Higher education or A level", "Degree"], EDU3_COLORS.values()))
SHARES = {"share_none": ("None", "#8c8c8c"), "share_other": ("Other", "#c9a0dc"), "share_gcse": ("GCSE A*-C", LEVELS["GCSE A*-C"]),
          "share_a_level": ("Higher education or A level", LEVELS["Higher education or A level"]), "share_degree": ("Degree", LEVELS["Degree"])}
BASE = [2009, 2010, 2011]
MEASURES = {"parents": ("Living with parents", "parents_lfs_uk_education.html"), "alone": ("Living alone", "alone_lfs_uk_education.html"),
            "dependent_child": ("Living with a dependent child", "children_lfs_uk_education.html")}


def load(measure="partner"):
    d = pd.read_csv(intermediate_dir("ONS") / "lfs_living_arrangements.csv")
    # The breakdowns by country of birth reuse the names Degree and No degree.
    d = d[~d.breakdown.str.contains("born") & (d.breakdown != "student")]
    return d[(d.measure == measure) & (d.year >= START) & d.age.isin(AGES)]


def one(d, sex, age, group):
    return d[(d.sex == sex) & (d.age == age) & (d.group == group)].sort_values("year")


def trend(x, name, color, showlegend, label):
    """Trend line with yearly dots."""
    return trend_traces(x.year, x.percent, name=name, color=color, showlegend=showlegend,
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
            for t in trend(x, age.replace("-", "–"), age_color(age), j == 1, f"{sex} {age}"):
                fig.add_trace(t, row=1, col=j)
    mark_change(fig, BREAK - 0.5, "By telephone")
    finish(fig, "Living with a partner by age, United Kingdom", 520)
    y_limits_switch(fig, y=1.07)
    return fig


def education_ages(d, groups):
    """The age groups with figures by education: 20-24 only once the table has it (people who aren't full-time students)."""
    return [a for a in AGES if a != "20-24" or d[(d.age == a) & d.group.isin(groups)].percent.notna().any()]


def by_education(d, title="Living with a partner", groups=EDUCATION, by="degree"):
    ages = education_ages(d, groups)
    fig = make_subplots(rows=2, cols=len(ages), subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in ages],
                        horizontal_spacing=0.06, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(ages, 1):
            for group, color in groups.items():
                x = one(d, sex, age, group)
                if x.percent.notna().mean() < 0.5:  # blanked in most years because too few people are counted
                    continue
                for t in trend(x, group, color, (i, j) == (1, len(ages)), f"{sex} {age}, {group.lower()}"):
                    fig.add_trace(t, row=i, col=j)
    mark_change(fig, BREAK - 0.5, "By telephone")
    finish(fig, f"{title} by {by}, {'UK' if by == 'highest qualification' else 'United Kingdom'}", 680)  # long titles run under the buttons
    if len(ages) > 3:
        fig.update_xaxes(dtick=10, tickangle=0)
    y_limits_switch(fig, y=1.06 if len(groups) < 5 else 1.13)  # above the longer legend
    return fig


def level_shares():
    d = pd.read_csv(intermediate_dir("ONS") / "lfs_living_arrangements.csv")
    d = d[(d.breakdown == "level_share") & (d.year >= START)].dropna(subset=["percent"])
    return d.assign(group=d.measure.map({m: name for m, (name, _) in SHARES.items()}))


def degree_share(d):
    """Share with a degree of the people behind the chart by degree. Counts of people interviewed, rounded to 10, not weighted."""
    n = d[d.group.isin(EDUCATION)].pivot_table(index=["sex", "age", "year"], columns="group", values="n")
    s = (100 * n["Degree"] / n.sum(axis=1)).rename("percent").reset_index()
    fig = make_subplots(rows=1, cols=2, subplot_titles=SEXES, horizontal_spacing=0.07)
    for j, sex in enumerate(SEXES, 1):
        for age in education_ages(d, EDUCATION):
            x = s[(s.sex == sex) & (s.age == age)].sort_values("year")
            for t in trend(x, age.replace("-", "–"), age_color(age), j == 1, f"{sex} {age}"):
                fig.add_trace(t, row=1, col=j)
    mark_change(fig, BREAK - 0.5, "By telephone")
    finish(fig, "Share with a degree by age, United Kingdom", 480)
    fig.update_yaxes(range=[0, 70])
    return fig, s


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
    fig, share = degree_share(d)
    write_html(fig, outputs_dir("ONS") / "degree_share_lfs_uk.html")
    print(share[share.year.isin([2000, 2010, d.year.max()])].round(0).to_string())
    for measure, title, name in (("partner", "Living with a partner", "partner_lfs_uk_level.html"),
                                 *((m, title, name.replace("_education", "_level")) for m, (title, name) in MEASURES.items())):
        m = load(measure)
        m = m[m.breakdown.isin(["level", "education"])]
        print(measure, "\n", change(m)[0].query("group in @LEVELS").to_string())
        write_html(by_education(m, title.replace("dependent ", ""), groups=LEVELS, by="highest qualification"), outputs_dir("ONS") / name)
    write_html(by_education(level_shares(), "Highest qualification", groups=dict(SHARES.values()), by="age"),
               outputs_dir("ONS") / "level_share_lfs_uk.html")
    for measure, (title, name) in MEASURES.items():
        m = load(measure)
        print(measure, "\n", change(m)[0].query("group != 'All'").to_string())
        write_html(by_education(m, title), outputs_dir("ONS") / name)
