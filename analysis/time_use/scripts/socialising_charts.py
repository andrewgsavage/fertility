"""Charts for docs/detail/in-person-socialising.md, docs/background/socialising.md, marriage.md and
teenagers-going-out-and-dating.md, from fetch_socialising.py, fetch_adult_socialising.py, digitise_twenge.py, digitise_dating.py and
mtf_yearly_percentages.py. intermediate/twenge_2019_table1.csv holds the means of table 1 of Twenge et al. 2019, typed in
from the article. intermediate/school_surveys.csv holds percentages typed in from the reports of school surveys outside
the US (sources in the page's note), with Scotland read off a chart. intermediate/pisa_school_loneliness.csv holds 100
minus the share disagreeing with "I feel lonely at school" in OECD tables (PISA 2012 III.2.3f, 2015 III.7.5, 2025 I.B1.3.64). intermediate/oecd_2025_friends_by_age.csv holds the values behind figure 4.5,
panel A, of the OECD's 2025 report (https://stat.link/6enya2), and its 2006 figure from the text on p. 139.

Outputs: twenge_lexis.html, twenge_lexis_change.html, twenge_lexis_birth.html,
twenge_lexis_birth_change.html, twenge_lexis_change_relative.html, twenge_lexis_birth_change_relative.html,
twenge_by_birth_year.html, twenge_by_survey_year.html, socialising_by_country.html (and both with _since_2000),
twenge_how_often.html, twenge_how_often_birth.html, mtf_expectations.html, us_alone_gaming.html, europe_daily_friends.html,
europe_daily_friends_arrows.html,
oecd_daily_friends.html, friends_vs_births.html, school_evenings_out.html, school_dating.html, school_loneliness.html,
school_friends_none.html, school_friends_days.html (from pisa_friends.py), school_evenings_since_2000.html, school_dating_since_2000.html,
us_dating_since_2000.html.
"""

import math

import pandas as pd
import plotly.graph_objects as go
from mtf_series import mtf
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plot_colors import age_color, age_on_scale
from common.plotting import write_html, y_limits_switch
from common.smooth import mark_change, trend_traces
from common.trend_arrows import write_trend_arrows

OUT = outputs_dir("time_use")
AGE_AT_GRADE = {8: 14, 10: 16, 12: 18}
GRADE_COLORS = {8: "#1f77b4", 10: "#ff7f0e", 12: "#222222"}
GRADE_NAMES = {8: "8th grade (about 14)", 10: "10th grade (about 16)", 12: "12th grade (about 18)"}
YOUNG, OLDER, TEEN = "#d62728", "#1f77b4", "#2ca02c"
MEASURES = {"friends": "See friends<br>almost every day", "parties": "Go to parties<br>at least monthly",
            "going_out": "Go out at least<br>twice a week", "dating": "Ever go<br>on dates"}

# Groups for the arrow charts of European countries
REGIONS = {
    "Nordic": ("#1f77b4", ["Denmark", "Finland", "Iceland", "Norway", "Sweden"]),
    "Western": ("#2ca02c", ["Austria", "Belgium", "France", "Germany", "Ireland", "Luxembourg", "Netherlands",
                            "Switzerland", "United Kingdom"]),
    "Southern": ("#d62728", ["Cyprus", "Greece", "Italy", "Malta", "Portugal", "Spain"]),
    "Central & Eastern": ("#9467bd", ["Bulgaria", "Croatia", "Czechia", "Estonia", "Hungary", "Latvia", "Lithuania",
                                      "Poland", "Romania", "Slovakia", "Slovenia", "Ukraine"]),
    "Balkans": ("#8c564b", ["Montenegro", "North Macedonia", "Serbia"]),
}


def style(fig, title, height):
    fig.update_layout(title=title, template="plotly_white", height=height, hovermode="x unified",
                      legend=dict(orientation="h", y=-0.12), margin=dict(l=60, r=20, t=100, b=60))
    fig.update_xaxes(gridcolor="#eeeeee")
    fig.update_yaxes(gridcolor="#e5e5e5")
    fig.update_annotations(font_size=12)


def twenge(by_birth, since=None):
    d = mtf()
    d = d[d.year >= (since or 0)].copy()
    d["x"] = d.year - (d.grade.map(AGE_AT_GRADE) if by_birth else 0)
    measures = {m: t for m, t in MEASURES.items() if not (since and m == "dating")}  # us_dating() has it on its own
    cols = 3 if since else 2
    rows = len(measures) // cols
    brk = "<br>" if since else " "
    fig = make_subplots(rows, cols, subplot_titles=[
        t.replace("<br>", brk) + (("<br>(dotted: new answers)" if since else " (dotted:<br>from 2018, answers changed)")
                                  if m == "friends" else "") for m, t in measures.items()],
        horizontal_spacing=0.03 if since else 0.06, vertical_spacing=0.12, shared_yaxes=True, shared_xaxes="all")
    for i, m in enumerate(measures):
        for g in (12, 10, 8):
            for part, dash in ((m, "solid"), (f"{m}_later", "dot")):
                s = d[(d.measure == part) & (d.grade == g)]
                if len(s):
                    fig.add_traces(trend_traces(s.x, s.percent, name=GRADE_NAMES[g], color=GRADE_COLORS[g], dash=dash,
                                                showlegend=i == 0 and part == m, hovertemplate="%{y:.0f}%"),
                                   rows=i // cols + 1, cols=i % cols + 1)
    if not by_birth:  # by birth year the change comes at a different place for each grade
        mark_change(fig, 2020, "Paper to web<br>2019–21")
    style(fig, ("US teenagers seeing friends and going out, by " if since else "US teenagers seeing friends and dating, by ") + ("birth year" if by_birth else "survey year"), 440 if since else 680)
    fig.update_yaxes(range=[0, 90], dtick=10)
    fig.update_yaxes(title_text="% of students", col=1)
    fig.update_xaxes(dtick=10, showticklabels=True)
    fig.update_xaxes(title_text="Birth year" if by_birth else "Survey year", row=rows)
    if since:
        fig.update_layout(legend_y=-0.28, margin_t=130, title_y=0.95)
    write_html(fig, OUT / f"twenge_by_{'birth' if by_birth else 'survey'}_year{f'_since_{since}' if since else ''}.html")


def us_dating(since=2000):
    d = mtf()
    d = d[(d.year >= since) & (d.measure == "dating")]
    fig = go.Figure()
    for g in (12, 10, 8):
        s = d[d.grade == g].sort_values("year")
        fig.add_traces(trend_traces(s.year, s.percent, name=GRADE_NAMES[g], color=GRADE_COLORS[g], hovertemplate="%{y:.0f}%"))
    mark_change(fig, 2020, "Paper to web<br>2019–21")
    style(fig, "US teenagers who ever go on dates", 440)
    fig.update_yaxes(range=[0, 90], dtick=10, title_text="% of students")
    fig.update_xaxes(dtick=5, title_text="Survey year")
    fig.update_layout(legend_y=-0.2, margin_t=60)
    write_html(fig, OUT / f"us_dating_since_{since}.html")


def twenge_lexis(change, by_birth=False, relative=False):
    """Survey year against age, one band per grade, birth years on the diagonals; by_birth: birth
    year against age, survey years on the diagonals. change: points since the same grade's 2010 value, or
    the log of the ratio to it if relative, with the key and hover text in percent. Both axes share one scale, so diagonals run at 45 degrees."""
    d = mtf()
    d = d[d.year >= 1991].assign(age=lambda x: x.grade.map(AGE_AT_GRADE))
    lo, hi, step = (-0.9, 0.9, 0.075) if relative else (-32, 32, 2) if change else (20, 90, 2)
    last = len(MEASURES)
    fig = make_subplots(last + 1, 1, row_heights=[1] * last + [0.12], vertical_spacing=0.09)
    xs = [1972.5, 2010.5] if by_birth else [1990.5, 2025.5]
    for row, m in enumerate(MEASURES, 1):
        g = d[d.measure == m].pivot(index="age", columns="year", values="percent")
        z = g.sub(g[2010], axis=0) if change else g
        if relative:
            z = g.div(g[2010], axis=0).map(math.log)
        assert z.min().min() >= lo - step / 2 and z.max().max() <= hi + step / 2, f"{m} is outside the colour scale"
        if by_birth:  # shift each grade's row from survey year to birth year
            z = z.stack().rename("v").reset_index()
            z = z.assign(born=z.year - z.age).pivot(index="age", columns="born", values="v")
        z = z.round(4 if relative else 1).astype(object).where(z.notna(), None)
        other = [[x + a if by_birth else x - a for x in z.columns] for a in z.index]
        percent = [[None if v is None else f"{100 * (math.exp(v) - 1):+.0f}%" for v in r] for r in z.values.tolist()] if relative else None
        where = "Born about %{x}, age %{y}, in %{customdata}" if by_birth else "%{x}, age %{y}, born about %{customdata}"
        fig.add_trace(go.Heatmap(
            x=list(z.columns), y=list(z.index), z=z.values.tolist(), customdata=other, text=percent, coloraxis="coloraxis",
            hoverongaps=False,
            hovertemplate=where + ": " + ("%{text}" if relative else "%{z:+.0f} points" if change else "%{z:.0f}%") + "<extra></extra>"), row, 1)
        for k in range(1995, 2026, 5) if by_birth else range(1975, 2006, 5):
            a0 = max(13, k - xs[1] if by_birth else xs[0] - k)
            sign = -1 if by_birth else 1
            fig.add_trace(go.Scatter(x=[k + sign * a0, k + sign * 19], y=[a0, 19], mode="lines", showlegend=False,
                                     hoverinfo="skip", line=dict(color="#777777", width=1.4, dash="dot")), row, 1)
            fig.add_annotation(x=k + sign * 19, y=19, text=f"in {k}" if by_birth else f"born {k}", showarrow=False,
                               yanchor="bottom", font=dict(size=10), row=row, col=1)
        n = row if row > 1 else ""
        fig.update_yaxes(scaleanchor=f"x{n}", row=row, col=1)
        fig.add_annotation(xref=f"x{n} domain", yref=f"y{n} domain", x=0, y=1, text=MEASURES[m].replace("<br>", " ") + (" (to 2017)" if m == "friends" else ""),
                           showarrow=False, xanchor="left", yanchor="bottom", yshift=16, font=dict(size=12))
    # The colour key is a heatmap too, not a colorbar: dark-mode browser extensions recolour a
    # colorbar (SVG) but not heatmap cells (an image), so the two would stop matching.
    key = [lo + i * step for i in range(round((hi - lo) / step) + 1)]
    fig.add_trace(go.Heatmap(x=key, y=[0], z=[key], coloraxis="coloraxis", hoverinfo="skip"), last + 1, 1)
    fig.update_xaxes(range=xs, dtick=5, tick0=0, constrain="domain", showgrid=False, tickfont_size=10)
    fig.update_yaxes(range=[13, 19], tickvals=[14, 16, 18], constrain="domain", showgrid=False, title_text="Age")
    fig.update_xaxes(title_text="Birth year" if by_birth else "Survey year", row=last)
    fig.update_xaxes(range=[lo - step / 2, hi + step / 2], dtick=4 if change and not relative else 10, constrain="range", row=last + 1,
                     title_text="Change since 2010 (%, log scale)" if relative else "Change since 2010 (percentage points)" if change else "% of students")
    if relative:
        ticks = [-55, -40, -25, -10, 0, 10, 25, 50, 80, 120]
        fig.update_xaxes(tickvals=[math.log(1 + t / 100) for t in ticks], ticktext=[f"{t:+d}".replace("-", "−") if t else "0" for t in ticks], row=last + 1)
    fig.update_yaxes(range=[-0.5, 0.5], showticklabels=False, title_text="", row=last + 1)
    scale = (dict(colorscale="RdBu", cmin=lo, cmax=hi, showscale=False) if change else
             dict(colorscale="Viridis", cmin=lo, cmax=hi, showscale=False))
    fig.update_layout(template="plotly_white", height=880, coloraxis=scale, hovermode="closest",
                      title=f"US teenagers seeing friends and dating,<br>by age and {'birth ' if by_birth else ''}year" + (": log change since 2010" if relative else ": change since 2010" if change else ""),
                      margin=dict(l=50, r=10, t=125, b=50))
    write_html(fig, OUT / f"twenge_lexis{'_birth' if by_birth else ''}{'_change' if change else ''}{'_relative' if relative else ''}.html")


def expectations():
    """12th graders' expectations of marriage and children, girls and boys."""
    d = pd.read_csv(intermediate_dir("time_use") / "mtf_yearly_breakdowns.csv")
    d = d[(d.breakdown == "sex") & (d.grade == 12)]
    panels = {"expect_to_marry": ("Expect to marry", 100), "very_likely_want_children": ("Very likely to<br>want children", 100),
              "want_0_children": ("Want no children", 25)}
    fig = make_subplots(1, 3, subplot_titles=[t for t, _ in panels.values()], horizontal_spacing=0.07)
    for col, (m, (_, top)) in enumerate(panels.items(), 1):
        for sex, name, color in (("Female", "Girls", YOUNG), ("Male", "Boys", OLDER)):
            s = d[(d.measure == m) & (d.group == sex)].sort_values("year")
            fig.add_traces(trend_traces(s.year, s.percent, name=name, color=color, showlegend=col == 1,
                                        hovertemplate="%{y:.0f}%"), rows=1, cols=col)
        fig.update_yaxes(range=[0, top], dtick=top / 5, row=1, col=col)
    style(fig, "What US 12th graders expect of marriage and children", 460)
    fig.update_yaxes(title_text="% of students", col=1)
    fig.update_xaxes(dtick=5, range=[2009, 2025])
    mark_change(fig, 2020, "Paper to web<br>2019–21")
    write_html(fig, OUT / "mtf_expectations.html")


def how_often(by_birth=False):
    """Mean frequency of each activity (table 1): multi-year averages at the middle of their years
    to 2005-2009, then single years. By survey year, or by birth year (survey year minus age)."""
    d = pd.read_csv(intermediate_dir("time_use") / "twenge_2019_table1.csv")
    d = d.melt(["activity", "unit", "grade"], var_name="period", value_name="value").dropna()
    d["x"] = d.period.str.split("-").map(lambda p: (int(p[0]) + int(p[-1])) / 2)
    # 8th and 10th grades start in 1991, so their first average covers 1991-1994.
    young = d.grade.isin(["8", "10"]) & (d.period == "1990-1994")
    d.loc[young, "x"], d.loc[young, "period"] = 1992.5, "1991-1994"
    if by_birth:
        d["x"] -= d.grade.map({**{str(g): a for g, a in AGE_AT_GRADE.items()}, "College": 18})
    panels = [("Go on dates", "times a week"), ("Get together with friends", "times a year"),
              ("Go to parties", "times a year"), ("Go out", "times a week"),
              ("Ride in a car for fun", "times a year"), ("Go to the movies", "times a year"),
              ("Go to a shopping mall", "times a year"), ("Go to bars", "times a year"),
              ("Socialize with friends", "hours a week"), ("Go to parties", "hours a week")]
    fig = make_subplots(5, 2, subplot_titles=[f"{a}, {u}" for a, u in panels], horizontal_spacing=0.1,
                        vertical_spacing=0.06)
    colors = {**{str(g): c for g, c in GRADE_COLORS.items()}, "College": "#9467bd"}
    names = {**{str(g): n for g, n in GRADE_NAMES.items()}, "College": "Entering college, about their last school year"}
    seen = set()
    for i, (a, u) in enumerate(panels):
        s = d[(d.activity == a) & (d.unit == u)]
        for g in ("12", "10", "8", "College"):
            v = s[s.grade == g].sort_values("x")
            if v.empty:
                continue
            fig.add_trace(go.Scatter(x=v.x, y=v.value, customdata=v.period.str.replace("-", "–"), name=names[g],
                                     legendgroup=g, showlegend=g not in seen, mode="lines+markers",
                                     marker=dict(size=4), line=dict(color=colors[g], width=2.2),
                                     hovertemplate=("Born about %{x:.0f}, in " if by_birth else "") + "%{customdata}: %{y:.2~f}"), i // 2 + 1, i % 2 + 1)
            seen.add(g)
        fig.update_yaxes(range=[0, s.value.max() * 1.1], row=i // 2 + 1, col=i % 2 + 1)
    style(fig, "How often US teenagers go out, date and see friends" + (", by birth year" if by_birth else ""), 1150)
    fig.update_layout(hovermode="closest", legend=dict(y=-0.05))
    fig.update_xaxes(range=[1957, 2005] if by_birth else [1975, 2019], dtick=10)
    write_html(fig, OUT / f"twenge_how_often{'_birth' if by_birth else ''}.html")


def by_country(d, since=None):
    adults = pd.read_csv(OUT / "adult_socialising.csv")
    d = pd.concat([d[d.country != "Canada"], adults[adults.group == "all"]])
    d = d[d.year >= (since or 0)]
    panels = [("Canada", "saw_friends", "Canada: % who saw<br>a friend that day"),
              ("New Zealand", "weekly_friends", "New Zealand: % who see<br>friends weekly"),
              ("Sweden", "weekly_friends", "Sweden: % who see<br>friends weekly"),
              ("Netherlands", "daily_contact", "Netherlands: % in daily<br>contact, any kind"),
              ("Norway", "socialising", "Norway: minutes<br>a day socialising"),
              ("United States", "socialising", "United States: minutes<br>a day socialising"),
              ("Japan", "social_life", "Japan: minutes a day<br>on social life"),
              ("South Korea", "face_to_face", "South Korea: minutes a day<br>socialising face to face")]
    if since:  # two rows; New Zealand has only three surveys, from 2018
        panels = [p for p in panels if p[0] != "New Zealand"]
        panels.insert(3, ("United States", "friends", "United States: minutes<br>a day with friends"))
        atus = pd.read_csv(OUT / "atus_who_by_year.csv").rename(columns={"TUYEAR": "year"})
        atus = atus[(atus.measure == "friends") & (atus.sex == "All") & (atus.living == "All")]
        d = pd.concat([d, atus[["measure", "age", "year", "value"]].assign(country="United States")])
    cols = 4 if since else 3
    fig = make_subplots(-(-len(panels) // cols), cols, subplot_titles=[p[2] for p in panels], horizontal_spacing=0.05 if since else 0.07,
                        vertical_spacing=0.2 if since else 0.12)
    young, twenties, thirties = "15–24, 16–24 or 20–24", "20–29 or 25–29", "30–39 or 35–44"
    names = {"15–24": young, "16–24": young, "20–24": young, "20–29": twenties, "25–29": twenties, "25–34": "25–34",
             "25–44": "25–44", "30–39": thirties, "35–44": thirties}
    colors = {young: YOUNG, twenties: "#ff7f0e", "25–34": OLDER, "25–44": "#17becf", thirties: "#7b3294"}
    if since:  # the age groups of the US time-with-friends panel
        names |= {"15–19": "15–19", "30–34": "25–34", "35–39": thirties}
        colors = {"15–19": TEEN} | colors
    labels = {"25–34": "25–34 or 30–34", thirties: "30–39, 35–39 or 35–44"} if since else {}
    for n, color in colors.items():
        fig.add_trace(go.Scatter(x=[None], y=[None], name=labels.get(n, n), legendgroup=n, mode="lines+markers", line=dict(color=color)), 1, 1)
    for i, (c, m, title) in enumerate(panels):
        s = d[(d.country == c) & (d.measure == m) & d.age.isin(names)]
        for age, g in s.groupby("age"):
            n, g = names[age], g.sort_values("year")
            if m == "friends":  # noisy single years: smoothed, as in atus_who.py
                traces = trend_traces(g.year, g.value, name=age, color=colors[n], showlegend=False, hovertemplate="%{y:.0f}")
                fig.add_traces([t.update(legendgroup=n) for t in traces], rows=i // cols + 1, cols=i % cols + 1)
                continue
            fig.add_trace(go.Scatter(x=g.year, y=g.value.round(1), name=age, legendgroup=n, showlegend=False,
                                     mode="lines+markers", marker=dict(size=5), line=dict(color=colors[n], width=2.2)),
                          i // cols + 1, i % cols + 1)
        top, step = (100, 25) if "%" in title else (160, 40) if c == "Norway" or m == "friends" else (60, 15)
        fig.update_yaxes(range=[0, top], dtick=step, row=i // cols + 1, col=i % cols + 1)
    style(fig, "Time with friends and socialising, by country and age", 620 if since else 900)
    fig.update_layout(legend=dict(y=-0.1 if since else -0.06))
    fig.update_xaxes(range=[since - 1 if since else 1968, 2027], dtick=10 if since else 20)
    write_html(fig, OUT / f"socialising_by_country{f'_since_{since}' if since else ''}.html")


def us(d):
    fig = make_subplots(1, 2, subplot_titles=["Hours a day alone", "Minutes a day playing games"], horizontal_spacing=0.08)
    colors = {"15–19": TEEN, "20–24": YOUNG, "15–24": "#9467bd", "25–34": OLDER}
    seen = set()
    for col, (m, div) in enumerate([("alone", 60), ("gaming", 1)], 1):
        for age, g in d[(d.country == "United States") & (d.measure == m)].groupby("age"):
            full = g.set_index("year").value.reindex(range(g.year.min(), g.year.max() + 1)) / div
            fig.add_trace(go.Scatter(x=full.index, y=full.round(2), name=age, legendgroup=age, showlegend=age not in seen,
                                     mode="lines", line=dict(color=colors[age], width=2.2)), 1, col)
            seen.add(age)
    style(fig, "United States: time alone and playing games, by age", 480)
    fig.update_yaxes(rangemode="tozero")
    write_html(fig, OUT / "us_alone_gaming.html")


def europe(d):
    e = d[d.measure == "daily_friends"]
    p = e.pivot_table(index="country", columns=["age", "year"], values="value")
    order = p.dropna(subset=[("16–24", 2015)])[("16–24", 2015)].sort_values(ascending=False).index
    cols, rows = 6, math.ceil(len(order) / 6)
    fig = make_subplots(rows, cols, subplot_titles=list(order), shared_yaxes=True, shared_xaxes=True,
                        horizontal_spacing=0.02, vertical_spacing=0.045)
    for i, c in enumerate(order):
        for age in ("16–24", "25–34"):
            s = e[(e.country == c) & (e.age == age)].sort_values("year")
            fig.add_trace(go.Scatter(x=s.year, y=s.value, name=age, legendgroup=age, showlegend=i == 0,
                                     mode="lines+markers", marker=dict(size=5), line=dict(color=age_color(age), width=2)),
                          i // cols + 1, i % cols + 1)
    style(fig, "Share meeting friends in person every day (%), by age", 980)
    fig.update_layout(legend=dict(y=-0.05))
    fig.update_yaxes(range=[0, 90], dtick=30)
    fig.update_xaxes(range=[2004, 2024], tickvals=[2006, 2015, 2022])
    write_html(fig, OUT / "europe_daily_friends.html", height="980px", full_page=False)


def oecd():
    d = pd.read_csv(intermediate_dir("time_use") / "oecd_2025_friends_by_age.csv")
    fig = go.Figure()
    for age, g in d[d.age.map(age_on_scale)].groupby("age", sort=False):
        fig.add_trace(go.Scatter(x=g.year, y=g.daily, name=age, mode="lines+markers", line=dict(color=age_color(age), width=2.5),
                                 hovertemplate="%{y:.0f}%"))
    style(fig, "Meeting friends every day, average of 21 European countries", 460)
    fig.update_yaxes(title_text="% every day", range=[0, 60], dtick=10)
    fig.update_xaxes(range=[2004, 2024], tickvals=[2006, 2015, 2022])
    write_html(fig, OUT / "oecd_daily_friends.html")


def arrow_series(values, x, y, min_points):
    """Series for write_trend_arrows from {country: (years, x values, y values)}, coloured by region.
    Countries with fewer than min_points complete years since 2010 are left out."""
    series = []
    for region, (color, countries) in REGIONS.items():
        for c in countries:
            if c not in values:
                continue
            years, xs, ys = values[c]
            if sum(yr >= 2010 and pd.notna(u) and pd.notna(v) for yr, u, v in zip(years, xs, ys)) >= min_points:
                series.append({"name": c, "group": region, "color": color, "years": list(years),
                               "x": {x: list(xs)}, "y": {y: list(ys)}})
    return series


def around(values):
    """Axis range around the values, out to the next 10."""
    v = [u for u in values if pd.notna(u)]
    return [10 * math.floor(min(v) / 10), 10 * math.ceil(max(v) / 10)]


def age_arrows(values, title, ages, path, min_points):
    """Arrow chart of a share at a younger age (x) against an older one (y), by country, on equal scales."""
    series = arrow_series(values, "younger", "older", min_points)
    write_trend_arrows(path, series, {"younger": f"Ages {ages[0]}"}, {"older": f"Ages {ages[1]}"}, title=title,
                       min_points=min_points, x_fmt=".0f", y_fmt=".0f", x_suffix="%", y_suffix="%", equal=True,
                       layout=dict(height=760, legend=dict(orientation="h", y=-0.1),
                                   **{f"{ax}axis_range": around([v for s in series for v in s[ax][k]])
                                      for ax, k in (("x", "younger"), ("y", "older"))}))
    return [s["name"] for s in series]


def europe_arrows(d):
    """Daily meeting at 16–24 against 25–34: arrows from 2015 to 2022, 2006 to 2015 lighter."""
    e = d[(d.measure == "daily_friends") & (d.country != "Estonia")]
    values = {c: (p.index, p["16–24"], p["25–34"])
              for c, g in e.groupby("country") for p in [g.pivot(index="year", columns="age", values="value")]}
    print("daily arrows:", age_arrows(values, "Meeting friends every day, by age, 2015 to 2022 (lighter lines: 2006 to 2015)",
                                      ("16–24", "25–34"), OUT / "europe_daily_friends_arrows.html", 2))


def births():
    """Arrows from 2015, the first survey after 2010, to 2022, with 2006 to 2015 as the lighter line."""
    f = pd.read_csv(OUT / "friends_vs_births.csv", index_col=0).drop("Estonia")  # 2022 share looks like a coding change
    years = [2006, 2015, 2022]
    values = {c: (years, [r[f"friends_16–24_{y}"] for y in years], [100 * r[f"births_{y}"] for y in years])  # sum of ten single-year rates to a mean per 1,000
              for c, r in f.iterrows()}
    series = arrow_series(values, "friends", "births", min_points=2)
    write_trend_arrows(
        OUT / "friends_vs_births.html", series, {"friends": "% of 16–24s meeting friends every day"},
        {"births": "Births per 1,000 women aged 20–29"}, min_points=2, y_fmt=".0f", x_fmt=".0f", x_suffix="%",
        title="Meeting friends daily and birth rates at 20–29, 2015 to 2022 (lighter lines: 2006 to 2015)",
        layout=dict(height=680, legend=dict(orientation="h", y=-0.12)))
    for a, b in ((2006, 2015), (2015, 2022), (2006, 2022)):
        for age in ("16–24", "25–34"):
            x = f[f"friends_{age}_{b}"] - f[f"friends_{age}_{a}"]
            y = f[f"births_{b}"] / f[f"births_{a}"] - 1
            k = x.notna() & y.notna()
            print(a, b, age, "n", k.sum(), "r", round(x[k].corr(y[k]), 2), "both fell", (k & (x < 0) & (y < 0)).sum())


def school_surveys(measure, title, panels, cols, xrange, height, path):
    """Small multiples of school surveys outside the US, boys and girls. panels: (country, group, title)."""
    d = pd.read_csv(intermediate_dir("time_use") / "school_surveys.csv")
    rows = math.ceil(len(panels) / cols)
    fig = make_subplots(rows, cols, subplot_titles=[p[2] for p in panels], shared_yaxes=True,
                        horizontal_spacing=0.04, vertical_spacing=0.36 / rows)
    fig.update_annotations(yshift=6)
    colors, seen = {"Boys": OLDER, "Girls": YOUNG, "All": "#222222"}, set()
    for i, (country, group, _) in enumerate(panels):
        s = d[(d.measure == measure) & (d.country == country) & d.group.isin([group, f"{group} in the 2026 poll"])]
        for (_, who), g in s.groupby(["group", "who"]):
            name = "Boys and girls together" if who == "All" else who
            fig.add_trace(go.Scatter(x=g.year, y=g.percent, customdata=g.period, name=name, legendgroup=who,
                                     showlegend=who not in seen, mode="lines+markers", marker=dict(size=5),
                                     line=dict(color=colors[who], width=2.2), hovertemplate="%{customdata}: %{y:.0f}%"),
                          i // cols + 1, i % cols + 1)
            seen.add(who)
    style(fig, title, height)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(range=xrange, dtick=10, tick0=1980)
    fig.update_yaxes(range=[0, 90 if measure == "dating" else 80], dtick=20)
    fig.update_yaxes(title_text="% of students", col=1)
    write_html(fig, OUT / path)


FRIENDS_COUNTRIES = {"IRL": "Ireland", "ESP": "Spain", "HKG": "Hong Kong", "MEX": "Mexico", "PAN": "Panama", "ARE": "United Arab Emirates"}


def school_friends(stat, title, unit, path):
    """Time with friends right after school in PISA 2018 and 2022, boys and girls, a panel per country with both rounds."""
    d = pd.read_csv(intermediate_dir("time_use") / "pisa_friends.csv")
    fig = make_subplots(2, 3, subplot_titles=list(FRIENDS_COUNTRIES.values()), horizontal_spacing=0.07, vertical_spacing=0.16)
    for i, c in enumerate(FRIENDS_COUNTRIES):
        for who, color in (("Boys", OLDER), ("Girls", YOUNG)):
            g = d[(d.cnt == c) & (d.who == who)]
            fig.add_trace(go.Scatter(x=g.year, y=g[stat], name=who, legendgroup=who, showlegend=i == 0, mode="lines+markers",
                                     error_y=dict(array=1.96 * g[stat + "_se"], thickness=1, width=2), marker=dict(size=6),
                                     line=dict(color=color, width=2.2), hovertemplate=f"{who}, %{{x}}: %{{y:.1f}}<extra></extra>"),
                          i // 3 + 1, i % 3 + 1)
    style(fig, title, 560)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(range=[2017, 2023], tickvals=[2018, 2022])
    fig.update_yaxes(title_text=unit, col=1)
    y_limits_switch(fig, y=1.08)
    write_html(fig, OUT / path)


def school_loneliness():
    """Share of 15-year-olds who feel lonely at school in PISA, a panel per country."""
    d = pd.read_csv(intermediate_dir("time_use") / "pisa_school_loneliness.csv")
    countries = list(dict.fromkeys(d.country))
    fig = make_subplots(3, 3, subplot_titles=countries, horizontal_spacing=0.07, vertical_spacing=0.1)
    for i, c in enumerate(countries):
        g = d[d.country == c]
        fig.add_trace(go.Scatter(x=g.year, y=g.percent, name=c, showlegend=False, mode="lines+markers", marker=dict(size=6),
                                 error_y=dict(array=1.96 * g.se, thickness=1, width=2),
                                 line=dict(color=OLDER, width=2.2), hovertemplate="%{x}: %{y:.0f}%"), i // 3 + 1, i % 3 + 1)
    style(fig, "15-year-olds who feel lonely at school", 720)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(range=[2001, 2027], dtick=5, tick0=2005)
    fig.update_yaxes(title_text="% of students", col=1)
    y_limits_switch(fig, y=1.06)
    write_html(fig, OUT / "school_loneliness.html")


YOUNGER, PUPILS, UNIVERSITY = "Younger pupils (about 12–16)", "Older pupils or all ages", "University students"


def school_since(measure, title, since=2000):
    """Evenings out or dating outside the US: a panel per country and a line per age group, with boys and girls averaged
    where the survey reports them separately."""
    d = pd.read_csv(intermediate_dir("time_use") / "school_surveys.csv")
    d = d[d.year >= since].groupby(["country", "group", "measure", "year", "period"], as_index=False).percent.mean()
    panels = [("evenings", "Ireland", "Ireland: with friends<br>4+ evenings a week", {"ages 15–17": PUPILS}),
              ("evenings", "Iceland", "Iceland: after 10 pm<br>3+ times last week", {"ages 14–16": YOUNGER}),
              ("evenings", "Norway", "Norway: with friends<br>2+ evenings last week", {"lower secondary": YOUNGER, "upper secondary": PUPILS}),
              ("evenings", "Spain", "Spain: out at night<br>2+ times a week", {"ages 14–18": PUPILS}),
              ("dating", "Hong Kong", "Hong Kong:<br>ever dated", {"Forms 1–2": YOUNGER, "Form 3 and above": PUPILS}),
              ("dating", "Japan", "Japan:<br>ever dated", {"high school": PUPILS, "university": UNIVERSITY}),
              ("dating", "South Korea", "South Korea (Seoul):<br>ever dated", {"Seoul high school": PUPILS}),
              ("dating", "Canada", "Canada (British Columbia):<br>dated in the last year", {"British Columbia": PUPILS})]
    panels = [p for p in panels if p[0] == measure]
    fig = make_subplots(1, 4, subplot_titles=[p[2] for p in panels], shared_yaxes=True, horizontal_spacing=0.04)
    colors, seen = {YOUNGER: OLDER, PUPILS: "#222222", UNIVERSITY: "#ff7f0e"}, set()
    for i, (_, country, _, groups) in enumerate(panels):
        for group, name in groups.items():
            g = d[(d.measure == measure) & (d.country == country) & (d.group == group)].sort_values("year")
            fig.add_trace(go.Scatter(x=g.year, y=g.percent, customdata=g.period, name=name, legendgroup=name,
                                     showlegend=name not in seen, mode="lines+markers", marker=dict(size=5),
                                     line=dict(color=colors[name], width=2.2),
                                     hovertemplate=f"{group}, %{{customdata}}: %{{y:.0f}}%<extra></extra>"), 1, i + 1)
            seen.add(name)
    style(fig, title, 400)
    fig.update_layout(hovermode="closest", legend_y=-0.18)
    fig.update_xaxes(range=[since, 2026], dtick=10, tick0=2000, showticklabels=True)
    fig.update_yaxes(range=[0, 90], dtick=20)
    fig.update_yaxes(title_text="% of students", col=1)
    write_html(fig, OUT / f"school_{measure}_since_{since}.html")


def main():
    d = pd.read_csv(OUT / "socialising.csv")
    twenge(True)
    twenge(False)
    twenge(False, since=2000)
    for change in (False, True):
        twenge_lexis(change)
        twenge_lexis(change, by_birth=True)
    for by_birth in (False, True):
        twenge_lexis(True, by_birth, relative=True)
    expectations()
    how_often()
    how_often(by_birth=True)
    by_country(d)
    by_country(d, since=2000)
    us(d)
    europe(d)
    europe_arrows(d)
    oecd()
    births()
    school_surveys("evenings", "Teenagers out in the evening several times a week", [
        ("Ireland", "ages 15–17", "Ireland, 15–17: with friends,<br>4 or more evenings a week"),
        ("Iceland", "ages 14–16", "Iceland, about 14–16: after 10 pm,<br>3 or more times in the last week"),
        ("Norway", "lower secondary", "Norway, about 13–16: with friends,<br>2 or more evenings in the last week"),
        ("Norway", "upper secondary", "Norway, about 16–19: with friends,<br>2 or more evenings in the last week"),
        ("Spain", "ages 14–18", "Spain, 14–18: out at night,<br>2 or more nights a week in the last year"),
        ("Scotland", "ages 13 and 15", "Scotland, 13 and 15: with friends,<br>3 or more evenings a week"),
        ("England", "age 15", "England, 15: with friends,<br>4 or more evenings a week"),
        ("England", "Year 10", "England, 14–15: meets friends out of<br>school a few times a week or more")],
        2, [1996, 2028], 1150, "school_evenings_out.html")
    school_surveys("dating", "Students who have dated", [
        ("Hong Kong", "Form 3 and above", "Hong Kong, about 14 and over:<br>ever dated"),
        ("Hong Kong", "Forms 1–2", "Hong Kong, about 12–14:<br>ever dated"),
        ("Japan", "high school", "Japan, high school:<br>ever dated"),
        ("Japan", "university", "Japan, university:<br>ever dated"),
        ("South Korea", "Seoul high school", "South Korea, Seoul high schools:<br>ever dated"),
        ("Canada", "British Columbia", "Canada, British Columbia, about 12–18:<br>dated in the last year")],
        2, [1972, 2026], 900, "school_dating.html")
    school_friends("none", "No days a week with friends after school, age 15", "% of students", "school_friends_none.html")
    school_friends("days", "Days a week with friends after school, age 15", "Days a week", "school_friends_days.html")
    school_loneliness()
    school_since("evenings", "Teenagers going out in the evening, by country")
    school_since("dating", "Students who have dated, by country")
    us_dating()


if __name__ == "__main__":
    main()
