"""US birth rates by age group: by race and Hispanic origin (registered, 2000-2024), by birthplace (ACS survey), by how rural
the state is (registered, 2009-2024), and by state against median rent (registered, 2010-2012 to 2022-2024).

Race: table 8 of Births: Final Data for 2015 (bridged race, to 2015) and table 2 of the 2024 report (single race, from 2016),
from the PDFs in data/NCHS/nvsr, read with pdftotext. Every row read must add up to its published total fertility rate.
States: birth_rates_by_state_us.csv, averaged within a group with the women in analysis/ACS/outputs/coupling_by_state_us.csv
as weights. Share of people outside metropolitan areas in 2012-2013 from us_areas.py and us_people.py (data/NSO/living_arrangements/usa).
Rent: median gross rent, ACS table B25064, as returned by
https://data.census.gov/api/access/data/table?id=ACSDT1Y<year>.B25064&g=010XX00US$0400000 (data/NCHS/rents).
Birthplace: rates and women in analysis/NSO/outputs/births_us_{origin,birthplace}.csv (ACS microdata, us_births.py).

Writes analysis/NCHS/outputs/births_by_race_us.{csv,html}, births_by_race_share_us.html, births_by_birthplace_us{,_share}.html,
births_by_rural_state_us{,_share}.html, births_by_rural_state_us.csv, births_vs_rent_by_state_us_{level,change}.html and births_vs_rent_by_state_us.csv,
and prints the docs' tables.
"""

import json
import re
import subprocess
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plotting import write_html, y_limits_switch

OUT = outputs_dir("NCHS")
GROUPS = ["Hispanic", "Black", "White", "Asian"]
COLORS = dict(zip(GROUPS, ["#e45756", "#4c78a8", "#8c8c8c", "#54a24b"]))
AGES = ["10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49"]
BANDS = AGES[1:7]
RURAL = {"Under 15% outside metros": "#b279a2", "15–35%": "#f58518", "Over 35%": "#54a24b"}
RENT_BANDS = AGES[2:6]
EARLY, LATE = (2010, 2011, 2012), (2022, 2023, 2024)


def text(year):
    pdf = data_dir("NCHS") / "nvsr" / f"births_final_{year}.pdf"
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True).stdout.decode("utf8", "replace").splitlines()


def table(lines, start, stop, headings, years):
    """Rows of a birth rate table, keyed by the last of headings (regex: group) seen."""
    i = next(k for k, s in enumerate(lines) if re.match(rf"\s*{start}", s))
    j = next(k for k, s in enumerate(lines) if k > i and re.match(rf"\s*{stop}", s))
    group, rows = None, []
    for s in lines[i:j]:
        row = re.match(r"\s*(20\d\d)\b[ .\d/]*?\s{2,}(?=[\d.,* ]+$)(.*)|\s*(20\d\d)\b(.*)", s)
        if row:
            year, rest = (row[1], row[2]) if row[1] else (row[3], row[4])
            v = [float(x.replace(",", "")) if x != "*" else 0 for x in re.findall(r"\*|\d[\d,]*\.\d", re.sub(r"(?:\. ?){2,}", " ", rest))]
            if group and int(year) in years and len(v) >= 11:
                rows.append((group, int(year), v))
            continue
        name = re.sub(r"[\d\s:.,]+$", "", s).strip()
        for pattern, g in headings.items():
            if re.fullmatch(pattern, name):
                group = g
    return rows


def race():
    skip = None
    old = table(text(2015), r"Table 8\. Birth rates, by age and Hispanic", r"Table 9\.",
                {"White": "White", "Black": "Black", "Hispanic": "Hispanic", "All origins|Mexican|Puerto Rican|Cuban|Non-Hispanic|Other Hispanic|Central and South American|Origin of mother.*": skip}, range(2000, 2016))
    asian = table(text(2015), r"Table 4\. Birth rates, by age of mother", r"Table 5\.",
                  {"Asian or Pacific Islander|Asian or Pacific Islander.*": "Asian", "All races|White|Black|American Indian.*|AIAN.*|API.*": skip}, range(2000, 2016))
    new = table(text(2024), r"Table 2\. Birth rates, by age of mother", r"Table 3\.",
                {"Asian": "Asian", "Black": "Black", "White": "White", "Hispanic": "Hispanic", "American Indian.*|Native Hawaiian.*|All races.*|Islander": skip}, range(2016, 2025))
    out = []
    for g, y, v in old + asian + new:
        for w in (v, [v[0], *v[2:]]):  # the 2015 tables may put the general fertility rate second
            ages = [w[1], w[2], *w[5:11]] if len(w) >= 11 else []
            if len(ages) == 8 and abs(5 * sum(ages) - w[0]) <= 3:
                out.append(dict(group=g, year=y, rate=w[0] / 1000, **dict(zip(AGES, ages))))
                break
        else:
            print("does not add up:", g, y, v)
    return pd.DataFrame(out).drop_duplicates(["group", "year"]).sort_values(["group", "year"])


def cut(x, y):
    """A gap between 2015 and 2016, when the race groups changed."""
    x, y = list(x), list(y)
    i = x.index(2016)
    return x[:i] + [2015.5] + x[i:], y[:i] + [None] + y[i:]


def style(fig, title, height, **kw):
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01, font_size=16), height=height, hovermode="closest",
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom"), margin=dict(t=90, r=15, l=50, b=35), **kw)


def line(x, y, name, color, unit, show=True):
    return go.Scatter(x=x, y=y, name=name, legendgroup=name, showlegend=show, mode="lines+markers", marker_size=5, line=dict(color=color, width=2),
                      hovertemplate=f"{name}, %{{x}}: %{{y}}{unit}<extra></extra>")


def panels(series, title, file, rows=2, cols=3, bands=BANDS, menu=None, **trace):
    """One panel per age band. series: {name: (color, x, {band: y}, {band: error} or None)}, or a dict of those to choose between."""
    sets = series if menu else {"": series}
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=[b.replace("-", "–") for b in bands], horizontal_spacing=0.07, vertical_spacing=0.12)
    of = []
    for k, (key, s) in enumerate(sets.items()):
        for n, (color, x, y, e) in s.items():
            for i, b in enumerate(bands):
                t = line(x, y[b], n, color, " per 1,000", i == 0).update(visible=k == 0)
                if e:
                    t.update(error_y=dict(array=e[b], thickness=1))
                fig.add_trace(t, row=i // cols + 1, col=i % cols + 1)
                of.append(key)
    y_limits_switch(fig, y=1.08)
    style(fig, title, 620)
    fig.update_layout(margin_t=120, legend_y=1.07)
    if menu:
        fig.update_layout(updatemenus=[*fig.layout.updatemenus, dict(
            x=1, xanchor="right", y=1.155, yanchor="bottom", font_size=11, showactive=True,
            buttons=[dict(label=key, method="restyle", args=[{"visible": [o == key for o in of]}]) for key in sets])])
        fig.update_layout(margin_t=145)
    return fig, file


def charts(d):
    s = {}
    for n in GROUPS:
        g = d[d.group == n]
        s[n] = (COLORS[n], cut(g.year, g.year)[0], {b: cut(g.year, g[b])[1] for b in BANDS}, None)
    fig, file = panels(s, "Births per 1,000 women by age and race, US", "births_by_race_us.html")
    fig.update_xaxes(tickvals=[2000, 2010, 2020], tickangle=0)
    write_html(fig, OUT / file)


def rural():
    usa = data_dir("NSO") / "living_arrangements" / "usa"
    p = pd.concat([pd.read_csv(usa / f"pumas_{y}.csv") for y in (2012, 2013)]).groupby(["state", "puma"]).people.sum().reset_index()
    m = pd.read_csv(usa / "puma_metro.csv")
    p = p.merge(m[m.vintage == 2010], on=["state", "puma"], validate="1:1")
    share = 100 * p[p.metro.isna()].groupby("state").people.sum().reindex(p.state.unique(), fill_value=0) / p.groupby("state").people.sum()
    group = pd.cut(share, [-1, 15, 35, 100], labels=list(RURAL))
    print("\nStates by group:", {g: int((group == g).sum()) for g in RURAL})
    r = pd.read_csv(OUT / "birth_rates_by_state_us.csv").melt(["year", "fips", "state"], BANDS, "band", "rate")
    w = pd.read_csv(outputs_dir("ACS") / "coupling_by_state_us.csv").groupby(["year", "state", "band"]).women.sum().reset_index().rename(columns={"state": "fips"})
    r = r.merge(w, on=["year", "fips", "band"], validate="1:1").assign(group=lambda t: t.fips.map(group).astype(str))
    assert r.rate.notna().all()
    r["b"] = r.rate * r.women
    g = r.groupby(["group", "year", "band"])[["b", "women"]].sum().reset_index().assign(rate=lambda t: t.b / t.women)
    g[["group", "year", "band", "rate", "women"]].round(3).to_csv(OUT / "births_by_rural_state_us.csv", index=False)
    y = g.pivot(index=["group", "year"], columns="band", values="rate")
    s = {n: (c, y.loc[n].index, {b: y.loc[n][b].round(1) for b in BANDS}, None) for n, c in RURAL.items()}
    fig, file = panels(s, "Births per 1,000 women by age and type of state, US", "births_by_rural_state_us.html")
    fig.update_xaxes(tickvals=[2010, 2015, 2020], tickangle=0)
    write_html(fig, OUT / file)
    print("\n| Population outside metros | Age | 2010 | 2017 | 2024 | Change, 2010–24 |\n|---|---|--:|--:|--:|--:|")
    for n in RURAL:
        for b in BANDS:
            v = y.loc[n][b]
            print(f"| {n.split(' outside')[0]} | {b.replace('-', '–')} | {v[2010]:.0f} | {v[2017]:.0f} | {v[2024]:.0f} | {signed(100 * (v[2024] / v[2010] - 1))}% |")
    t = g.groupby(["year", "group"]).women.sum().unstack()[list(RURAL)]
    t = 100 * t.div(t.sum(axis=1), axis=0)
    t = t[t.index != 2020]
    shares(t, RURAL, "births_by_rural_state_us_share.html", "Share of women aged 15–44 by state group, US", "% of women")


def signed(v):
    return f"{v:+.0f}".replace("-", "−")


def shares(s, colors, file, title, ytitle):
    s.loc[2020] = np.nan
    s = s.sort_index()
    fig = go.Figure([line(s.index, s[g].round(1), g, colors.get(g, "#b279a2"), "%") for g in s])
    fig.update_yaxes(title=ytitle, rangemode="tozero")
    style(fig, title, 440)
    write_html(fig, OUT / file)
    print("\n" + title + "\n\n| Group | 2010 | 2019 | 2024 |\n|---|--:|--:|--:|")
    for g in s:
        print(f"| {g} | {s[g][2010]:.0f}% | {s[g][2019]:.0f}% | {s[g][2024]:.0f}% |")


def survey():
    """ACS births per 1,000 women by age and birthplace in three periods, and the groups' shares of women aged 15-44."""
    nso, periods = outputs_dir("NSO"), {"2010–13": (2010, 2013), "2017–19": (2017, 2019), "2021–24": (2021, 2024)}
    b = pd.read_csv(nso / "births_us_birthplace.csv")
    b = b[b.origin.isin(GROUPS)]
    born = {False: ("Born in the US", "#4c78a8"), True: ("Born abroad", "#f58518")}
    sets = {}
    print("\n| Group | Born | Age | " + " | ".join(periods) + " |\n|---|---|---|--:|--:|--:|")
    for g in GROUPS:
        sets[g] = {}
        for abroad, (name, color) in born.items():
            r, e = {}, {}
            for band in BANDS:
                t = b[(b.origin == g) & (b.abroad == abroad) & (b.band == band)]
                v = [t[t.year.between(*p)] for p in periods.values()]
                few = [x.births.sum() for x in v]
                if min(few) < 100:
                    print("few births:", g, name, band, few, file=sys.stderr)
                r[band] = np.array([x.rate.mean() for x in v]).round(1)
                e[band] = np.array([1.96 * np.sqrt(x["var"].sum()) / len(x) for x in v]).round(1)
                print(f"| {g} | {'Abroad' if abroad else 'US'} | {band.replace('-', '–')} | " + " | ".join(f"{x:.0f} ({max(x - y, 0):.0f}–{x + y:.0f})" for x, y in zip(r[band], e[band])) + " |")
            sets[g][name] = (color, list(periods), r, e)
    fig, file = panels(sets, "Births per 1,000 women by age and birthplace, US", "births_by_birthplace_us.html", menu=True)
    fig.update_xaxes(tickangle=0, tickfont_size=10)
    write_html(fig, OUT / file)
    b = b[b.band == "per woman"]
    w = b.pivot_table(index="year", columns=["origin", "abroad"], values="w")
    shares(pd.DataFrame({g: 100 * w[g][True] / w[g].sum(axis=1) for g in GROUPS}), COLORS, "births_by_birthplace_us_share.html", "Share of women aged 15–44 born abroad, US", "% of group")
    o = pd.read_csv(nso / "births_us_origin.csv")
    o = o[o.band == "per woman"].pivot(index="year", columns="origin", values="w")
    shares(100 * o.div(o.sum(axis=1), axis=0)[["White", "Hispanic", "Black", "Asian", "Other"]], COLORS, "births_by_race_share_us.html", "Share of women aged 15–44 by race and Hispanic origin, US", "% of women")


def states():
    """A row per state and age band: birth rates and rent, early and late, and how they changed."""
    r = pd.read_csv(OUT / "birth_rates_by_state_us.csv").melt(["year", "fips", "state"], RENT_BANDS, "band", "rate")
    s = pd.DataFrame({k: r[r.year.isin(ys)].groupby(["fips", "state", "band"]).rate.mean() for k, ys in (("early", EARLY), ("late", LATE))}).reset_index()
    w = pd.read_csv(outputs_dir("ACS") / "coupling_by_state_us.csv")
    w = w[w.year.isin(EARLY)].groupby(["state", "band"]).women.sum().div(3).reset_index().rename(columns={"state": "fips"})
    s = s.merge(w, on=["fips", "band"], validate="1:1")
    rent = []
    for y in EARLY + LATE:
        t = json.loads((data_dir("NCHS") / "rents" / f"state_median_rent_{y}.json").read_text())["response"]["data"]
        t = pd.DataFrame(t[1:], columns=t[0])
        rent.append(pd.DataFrame({"fips": t.GEO_ID.str[-2:].astype(int), "rent": t.B25064_001E.astype(float), "late": y > 2020}))
    r = pd.concat(rent).groupby(["fips", "late"]).rent.mean().unstack()
    s = s.merge(r.rename(columns={False: "rent_early", True: "rent_late"}).reset_index(), on="fips")
    s["births_change"], s["rent_change"] = 100 * (s.late / s.early - 1), 100 * (s.rent_late / s.rent_early - 1)
    return s


def scatter(s, x, y, xt, yt, title, file, tozero):
    fig = make_subplots(rows=2, cols=2, subplot_titles=[b.replace("-", "–") for b in RENT_BANDS], horizontal_spacing=0.1, vertical_spacing=0.13)
    for i, b in enumerate(RENT_BANDS):
        g = s[s.band == b]
        k, c = np.polyfit(g[x], g[y], 1, w=np.sqrt(g.women))
        ends = np.array([g[x].min(), g[x].max()])
        fig.add_trace(go.Scatter(x=g[x].round(1), y=g[y].round(1), text=g.state, mode="markers", showlegend=False,
                                 marker=dict(size=np.sqrt(g.women) / 60 + 4, color="#1c9099", opacity=0.6, line=dict(width=0.5, color="white")),
                                 hovertemplate="%{text}<br>" + xt + ": %{x}<br>" + yt + ": %{y}<extra></extra>"), row=i // 2 + 1, col=i % 2 + 1)
        fig.add_trace(go.Scatter(x=ends, y=k * ends + c, mode="lines", showlegend=False, hoverinfo="skip", line=dict(color="#888888", width=1.5, dash="dash")), row=i // 2 + 1, col=i % 2 + 1)
    lo, hi = (0, 1.05 * s[y].max()) if tozero else (1.08 * s[y].min(), 1.08 * s[y].max())
    fig.update_yaxes(range=[lo, hi])
    fig.update_yaxes(title=yt, col=1)
    fig.update_xaxes(title=xt, row=2)
    style(fig, title, 640)
    fig.update_layout(margin=dict(t=80, b=50, l=60))
    write_html(fig, OUT / f"births_vs_rent_by_state_us_{file}.html")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = race()
    print(d.groupby("group").year.agg(["min", "max", "size"]))
    d.to_csv(OUT / "births_by_race_us.csv", index=False)
    charts(d)
    survey()
    rural()
    s = states()
    s.round(3).to_csv(OUT / "births_vs_rent_by_state_us.csv", index=False)
    scatter(s, "rent_change", "births_change", "Rise in median rent, %", "Change in births, %", "Change in birth rates and rise in rent by state, 2010–12 to 2022–24", "change", False)
    scatter(s, "rent_late", "late", "Median monthly rent, $", "Births per 1,000 women", "Birth rates and rent by state, 2022–24", "level", True)
    print("\n| Group | Age | 2010 | 2015 | Change, 2010–15 | 2016 | 2024 | Change, 2016–24 |\n|---|---|--:|--:|--:|--:|--:|--:|")
    for g in GROUPS:
        t = d[d.group == g].set_index("year")
        for b in BANDS:
            v = t[b]
            print(f"| {g} | {b.replace('-', '–')} | {v[2010]:.0f} | {v[2015]:.0f} | {signed(100 * (v[2015] / v[2010] - 1))}% | {v[2016]:.0f} | {v[2024]:.0f} | {signed(100 * (v[2024] / v[2016] - 1))}% |")
    print("\n| State | Rent, 2010–12 | Rent, 2022–24 | " + " | ".join(b.replace("-", "–") for b in RENT_BANDS) + " |\n|---|--:|--:|" + "--:|" * 4)
    for name, g in s.groupby("state"):
        g = g.set_index("band")
        print(f"| {name} | ${g.rent_early.iloc[0]:,.0f} | ${g.rent_late.iloc[0]:,.0f} | " + " | ".join(f"{g.early[b]:.0f} → {g.late[b]:.0f}" for b in RENT_BANDS) + " |")
