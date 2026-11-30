"""Nordic charts for docs/factors/sexual-inactivity.md, from the extracts built by nordic_extract.py.

Reads research/data/survey_{kouluterveyskysely_ever_sex,finsex_frequency,ungkab_ever_sex,srhr_frequency,
ungdata_ever_sex,seksualvane_age_first_sex,sexus_never_sex}.csv. Run from the repo root:
pixi run python SURVEYS/scripts/nordic_sex_charts.py
"""

import sys

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.plot_colors import PERIOD_COLORSCALE, period_axis, sample_color
from common.plotting import write_html
from sexual_inactivity import COLORS, OUT, finish, line, read

SEXES = list(COLORS)


def finish_panels(fig, title, ytitle):
    return finish(fig, title).update_yaxes(title_text=ytitle, col=1)


def age(d):
    return d.age_low.astype(int).astype(str) + "–" + d.age_high.astype(int).astype(str)


def finland_schools():
    d = read("kouluterveyskysely_ever_sex").assign(x=lambda z: z.year.astype(int))
    groups = {"Grades 8–9": "grades 8 and 9", "General upper secondary": "general upper", "Vocational": "vocational"}
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.03, subplot_titles=list(groups))
    for i, key in enumerate(groups.values(), 1):
        for s in SEXES:
            g = d[d.denominator.str.contains(key) & (d.Sex == s)].sort_values("x")
            tr = line(g, s, legend=i == 1)
            tr.name, tr.marker.size = {"Women": "Girls", "Men": "Boys"}[s], 6
            tr.hovertemplate = tr.name + " %{customdata}: %{y:.0f}%<extra></extra>"
            fig.add_trace(tr, row=1, col=i)
    write_html(finish_panels(fig, "Ever had intercourse, by school, Finland (school health survey)", "% of pupils"), OUT / "nordic_finland_schools.html")
    return d.assign(g=d.denominator.str.slice(0, 40)).pivot_table(index="x", columns=["g", "Sex"], values="value")


def by_period(d, title, ytitle, out, xtitle="Age"):
    """One line per survey year over age (or another x), a panel per sex. d: Sex, year, x, value."""
    axis = period_axis(d.year.astype(int).min(), d.year.astype(int).max())
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=SEXES)
    for col, s in enumerate(SEXES, 1):
        for y, g in d[d.Sex == s].groupby("year"):
            fig.add_trace(go.Scatter(x=g.x, y=g.value, name=y, legendgroup=y, showlegend=col == 1, mode="lines+markers",
                                     line=dict(width=2, color=sample_color(PERIOD_COLORSCALE, int(y), axis)), marker=dict(size=8),
                                     hovertemplate=y + ", %{x}: %{y:.0f}%<extra></extra>"), row=1, col=col)
    fig.update_xaxes(type="category", title_text=xtitle)
    write_html(finish_panels(fig, title, ytitle), OUT / out)


def finland_finsex():
    d = read("finsex_frequency")
    d = d[d.measure == "intercourse at least twice a week"].sort_values("age_low")
    d = d.assign(x=age(d))
    by_period(d, "Intercourse at least twice a week, Finland (FINSEX)", "% of age group", "nordic_finland_finsex.html")
    return d.pivot_table(index=["Sex", "x"], columns="year", values="value")


def bars(d, x, group, title, out, colors):
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=SEXES)
    for col, s in enumerate(SEXES, 1):
        for k, g in d[d.Sex == s].groupby(group):
            fig.add_trace(go.Bar(x=g[x], y=g.value, name=k, legendgroup=k, showlegend=col == 1, marker=dict(color=colors[k], cornerradius=4),
                                 hovertemplate=k + ", %{x}: %{y:.1f}%<extra></extra>"), row=1, col=col)
    fig.update_xaxes(type="category", title_text="Age")
    fig.update_layout(bargap=0.3, bargroupgap=0.08)
    write_html(finish_panels(fig, title, "% of age group"), OUT / out)


def period_colors(years):
    axis = period_axis(min(map(int, years)), max(map(int, years)))
    # the last Plasma colour is too pale for bars
    return {y: sample_color(PERIOD_COLORSCALE, int(axis[0] + 0.75 * (int(y) - axis[0])), axis) for y in years}


def sweden():
    u = read("ungkab_ever_sex")
    u = u[u.Sex.notna()].assign(value=lambda z: 100 - z.value, x="16–29")
    bars(u, "x", "year", "Never had sex, ages 16–29, Sweden (UngKAB)", "nordic_sweden_ungkab.html", period_colors(["2015", "2023"]))
    d = read("srhr_frequency")
    d = d[d.measure.isin(["sex past 12 months: no sex", "physical sex past 12 months: no sex"]) & ~((d.age_low == 16) & (d.age_high == 84))]
    d = d.sort_values("age_low").assign(x=lambda z: age(z))
    bars(d, "x", "year", "No sex in the past year, among those who ever had sex, Sweden (SRHR)", "nordic_sweden_srhr.html", period_colors(["2017", "2024"]))
    return u.pivot_table(index="year", columns="Sex", values="value"), d.pivot_table(index="x", columns=["Sex", "year"], values="value")


def norway():
    d = read("ungdata_ever_sex")
    d = d[d.denominator.str.contains("all years") & d.locator.str.contains("2025")]
    d = d.assign(x=d.year.map(lambda y: sum(map(int, y.split("-"))) / len(y.split("-")))).sort_values("x")
    fig = go.Figure()
    for s in SEXES:
        tr = line(d[d.Sex == s], s)
        tr.name = {"Women": "Girls", "Men": "Boys"}[s]
        tr.hovertemplate = tr.name + " %{customdata}: %{y:.0f}%<extra></extra>"
        fig.add_trace(tr)
    fig.update_xaxes(tickvals=d.x.unique(), ticktext=d.year.unique())
    write_html(finish(fig, "Ever had intercourse, upper secondary pupils, Norway (Ungdata)", "% of pupils"), OUT / "nordic_norway_ungdata.html")
    f = read("seksualvane_age_first_sex")
    f = f[f.measure.str.startswith("first intercourse at or before")]
    f = f.assign(x=f.measure.str.extract(r"(\d+)$")[0])
    by_period(f, "First intercourse by age, Norway (1987–2002 surveys)", "% of adults", "nordic_norway_first_sex.html", "Age at first intercourse, at or before")
    return d.pivot_table(index="year", columns="Sex", values="value"), f.pivot_table(index="x", columns=["Sex", "year"], values="value")


def denmark():
    d = read("sexus_never_sex")
    d = d[d.measure.str.startswith("no sexual experience") & ~((d.age_low == 15) & (d.age_high == 89))].sort_values("age_low")
    d = d.assign(x=age(d).replace("75–89", "75+"))
    fig = go.Figure()
    for s in SEXES:
        g = d[d.Sex == s]
        fig.add_trace(go.Bar(x=g.x, y=g.value, name=s, marker=dict(color=COLORS[s], cornerradius=4),
                             hovertemplate=s + " %{x}: %{y:.1f}%<extra></extra>"))
    fig.update_xaxes(type="category", title_text="Age")
    fig.update_layout(bargap=0.3, bargroupgap=0.08)
    write_html(finish(fig, "No sexual experience with others, Denmark 2017–18 (Project SEXUS)", "% of age group"), OUT / "nordic_denmark_sexus.html")
    return d.pivot_table(index="x", columns="Sex", values="value", sort=False)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for t in (finland_schools(), finland_finsex(), *sweden(), *norway(), denmark()):
        print(t.round(1).to_string(), "\n")
