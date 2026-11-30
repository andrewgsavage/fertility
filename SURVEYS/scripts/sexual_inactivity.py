"""Charts for docs/factors/sexual-inactivity.md: never had sex by country and no partner by age.

Reads the extracts in research/data/survey_*.csv (tracked in git) and writes SURVEYS/outputs/*.html.
Only series checked against their raw source are used: Natsal (infographic and Lancet tables 1-2),
Jugendsexualität 2019/2025 (p. 8), NSFG public-use files, JNFS rounds 11-16 (e-Stat counts), CSF
(Bajos et al. 2026, table 3) and the HBSC browser waves (2014, 2018, 2022).

Run from the repo root: pixi run python SURVEYS/scripts/sexual_inactivity.py
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import PERIOD_COLORSCALE, period_axis, sample_color
from common.plotting import write_html

DATA = REPO / "research" / "data"
OUT = outputs_dir("SURVEYS")
WAVE_YEARS = [1992, 2006, 2023]
COLORS = {"Women": "#d62728", "Men": "#1f77b4"}
SEX = {"women": "Women", "female": "Women", "men": "Men", "male": "Men"}


def read(name):
    d = pd.read_csv(DATA / f"survey_{name}.csv", dtype={"year": str})
    return d.assign(Sex=d.sex.map(SEX))


def finish(fig, title, ytitle=""):
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", margin=dict(t=80, r=110),
                      legend=dict(x=1.02, y=1, xanchor="left", yanchor="top"))
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    if ytitle:
        fig.update_yaxes(title_text=ytitle)
    return fig


def line(g, sex, legend=True):
    return go.Scatter(x=g.x, y=g.value, name=sex, legendgroup=sex, showlegend=legend, mode="lines+markers",
                      customdata=g.year, line=dict(color=COLORS[sex], width=2), marker=dict(size=9),
                      hovertemplate=sex + " %{customdata}: %{y:.1f}%<extra></extra>")


def britain():
    d = read("natsal_never_had_sex")
    d = d[(d.measure == "never_had_sex") & (d.age_low == 16) & (d.age_high == 24)]
    d = d.assign(x=d.year.map({"1990-91": 1990.5, "1999-2001": 2000, "2010-12": 2011, "2022-24": 2023})).sort_values("x")
    fig = go.Figure([line(d[d.Sex == s], s) for s in COLORS])
    write_html(finish(fig, "Never had sex, ages 16–24, Britain (Natsal)", "% of age group"), OUT / "never_sex_britain.html")
    return d.pivot_table(index="year", columns="Sex", values="value", sort=False)


def germany():
    d = read("juse_ever_intercourse")
    d = d[(d.sex == "both") & (d.age_low == d.age_high) & d.year.isin(["2019", "2025"])]
    d = d.assign(never=100 - d.value)
    axis = period_axis(2019, 2025)
    fig = go.Figure()
    for y, g in d.groupby("year"):
        g = g.sort_values("age_low")
        fig.add_trace(go.Scatter(x=g.age_low, y=g.never, name=y, mode="lines+markers", marker=dict(size=9),
                                 line=dict(width=2, color=sample_color(PERIOD_COLORSCALE, int(y), axis)),
                                 hovertemplate=y + ", age %{x}: %{y:.0f}%<extra></extra>"))
    fig.update_xaxes(title_text="Age", dtick=1)
    write_html(finish(fig, "Never had heterosexual sex, by age, Germany (Jugendsexualität)", "% of age group"),
               OUT / "never_sex_germany.html")
    return d.pivot_table(index="age_low", columns="year", values="never")


def usa():
    d = read("nsfg_never_had_sex")
    d = d[(d.age_low == 20) & (d.age_high == 24)]
    d = d.assign(x=d.year.map(lambda y: sum(map(int, y.split("-"))) / len(y.split("-")))).sort_values("x")
    fig = go.Figure()
    for s in COLORS:
        g = d[d.Sex == s]
        fig.add_trace(line(g[g.year != "2022-2023"], s))
        e = g.tail(2)
        fig.add_trace(go.Scatter(x=e.x, y=e.value, mode="lines+markers", legendgroup=s, showlegend=False,
                                 customdata=e.year, line=dict(color=COLORS[s], width=2, dash="dot"),
                                 marker=dict(size=9, symbol=["circle", "circle-open"]),
                                 hovertemplate=s + " %{customdata}: %{y:.1f}%<extra></extra>"))
    fig.add_annotation(x=2022.5, y=0, text="new survey design", showarrow=False, yshift=14, xshift=-20, font=dict(size=11))
    write_html(finish(fig, "Never had vaginal intercourse, ages 20–24, US (NSFG)", "% of age group"),
               OUT / "never_sex_us.html")
    return d.pivot_table(index="year", columns="Sex", values="value", sort=False)


def japan():
    d = read("jnfs_sex_experience")
    d = d[(d.measure == "never_sex") & d.year.between("1997", "2021")].assign(x=lambda z: z.year.astype(int))
    bands = [(18, 19), (20, 24), (25, 29), (30, 34)]
    fig = make_subplots(rows=1, cols=4, shared_yaxes=True, horizontal_spacing=0.03,
                        subplot_titles=[f"{a}–{b}" for a, b in bands])
    for i, (a, b) in enumerate(bands, 1):
        for s in COLORS:
            g = d[(d.age_low == a) & (d.age_high == b) & (d.Sex == s)].sort_values("x")
            fig.add_trace(line(g, s, legend=i == 1), row=1, col=i)
    fig.update_xaxes(tickvals=[2000, 2010, 2020])
    write_html(finish(fig, "Never had sex, never-married people, by age, Japan (JNFS)"), OUT / "never_sex_japan.html")
    d = d[[(a, b) in bands for a, b in zip(d.age_low, d.age_high)]]
    return d.pivot_table(index="year", columns=["age_low", "Sex"], values="value")


def hbsc():
    d = read("hbsc_ever_had_sex")
    d = d[d.year.isin(["2014", "2022"]) & d.Sex.notna() & ~d.country.str.contains("average")]
    w = d.pivot_table(index="country", columns=["Sex", "year"], values="value").dropna()
    w = w.loc[w["Women"]["2022"].sort_values().index]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Girls", "Boys"])
    axis = period_axis(2014, 2022)
    for col, s in enumerate(["Women", "Men"], 1):
        xs, ys = [], []
        for c in w.index:
            xs += [w.loc[c, (s, "2014")], w.loc[c, (s, "2022")], None]
            ys += [c, c, None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#cccccc", width=2), showlegend=False,
                                 hoverinfo="skip"), row=1, col=col)
        for y in ("2014", "2022"):
            color = sample_color(PERIOD_COLORSCALE, int(y), axis)
            fig.add_trace(go.Scatter(x=w[(s, y)], y=w.index, mode="markers", name=y, legendgroup=y, showlegend=col == 1,
                                     marker=dict(size=9, color=color, line=dict(width=1, color="#555")),
                                     hovertemplate="%{y} " + y + ": %{x:.0f}%<extra></extra>"), row=1, col=col)
    finish(fig, "15-year-olds who have had sex (HBSC)")
    fig.update_yaxes(ticksuffix="", automargin=True, dtick=1, tickfont=dict(size=10))
    fig.update_xaxes(ticksuffix="%", rangemode="tozero")
    write_html(fig, OUT / "ever_sex_15_hbsc.html")
    return w


def no_partner():
    d = read("natsal4_lancet_by_age")
    d = d[(d.measure == "partners_past_year_0") & ~((d.age_low == 16) & (d.age_high == 59))]
    d = d.assign(age=d.age_low.astype(str) + "–" + d.age_high.astype(str))
    fig = go.Figure()
    for s in COLORS:
        g = d[d.Sex == s]
        fig.add_trace(go.Bar(x=g.age, y=g.value, name=s, marker=dict(color=COLORS[s], cornerradius=4),
                             error_y=dict(type="data", symmetric=False, array=g.ci_high - g.value,
                                          arrayminus=g.value - g.ci_low, thickness=1.2, color="#444"),
                             customdata=g[["ci_low", "ci_high"]],
                             hovertemplate=s + " %{x}: %{y:.1f}% (%{customdata[0]:.1f}–%{customdata[1]:.1f})<extra></extra>"))
    fig.update_xaxes(type="category", title_text="Age")
    fig.update_layout(bargap=0.3, bargroupgap=0.08)
    write_html(finish(fig, "No sexual partner in the past year, by age, Britain 2022–24 (Natsal-4)", "% of age group"),
               OUT / "no_partner_past_year_britain.html")
    return d.pivot_table(index="age", columns="Sex", values="value")


def france():
    d = read("csf_bajos2026_by_age")
    d = d[d.measure == "had_sex_past_12_months"]
    d = d.assign(x=d.year.astype(int), value=100 - d.value, ci_low=100 - d.ci_high, ci_high=100 - d.ci_low,
                 age=d.age_low.astype(str) + "–" + d.age_high.astype(str))
    bands = ["18–29", "30–39", "40–49", "50–59", "60–69"]
    fig = make_subplots(rows=1, cols=5, shared_yaxes=True, horizontal_spacing=0.02, subplot_titles=bands)
    for i, b in enumerate(bands, 1):
        for s in COLORS:
            g = d[(d.age == b) & (d.Sex == s)].sort_values("x")
            tr = line(g, s, legend=i == 1)
            tr.customdata = g[["year", "ci_low", "ci_high"]]
            tr.hovertemplate = s + " %{customdata[0]}: %{y:.1f}% (%{customdata[1]:.0f}–%{customdata[2]:.0f})<extra></extra>"
            tr.error_y = dict(type="data", symmetric=False, array=g.ci_high - g.value, arrayminus=g.value - g.ci_low,
                              thickness=1.2, width=3)
            fig.add_trace(tr, row=1, col=i)
    fig.update_xaxes(tickvals=WAVE_YEARS, range=[1987, 2028], tickangle=-60)
    write_html(finish(fig, "No sex in the past year, by age, France (ACSF/CSF)"), OUT / "no_sex_past_year_france.html")
    return d.pivot_table(index="age", columns=["Sex", "year"], values="value")


if __name__ == "__main__":
    for f in (britain, germany, usa, japan, no_partner, france):
        print(f().round(1).to_string(), "\n")
    w = hbsc()
    print(len(w), w.mean().round(1).to_dict())
    for s in ("Women", "Men"):
        c = w[s]["2022"] - w[s]["2014"]
        print(s, "fell", int((c < 0).sum()), "rose", int((c > 0).sum()), "same", int((c == 0).sum()))
    print(w.astype(int).to_string())
