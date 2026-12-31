"""Time online, leisure screen time and life satisfaction at age 15 in PISA, 2012-2025, for
docs/detail/young-peoples-internet-use.md.

Inputs, both in intermediate/: pisa_online_tables.csv holds figures from OECD tables (2012 and 2015 typed in from the page
images of PISA 2015 volume III, 2022 and 2025 from the PISA 2025 volume I workbooks); pisa_online_microdata.csv is written
by pisa_online.py.

Outputs, in outputs/: pisa_time_online.html, pisa_leisure_screens.html, pisa_online_activities.html,
pisa_life_satisfaction.html. Prints the tables for the page, and averages over the countries with every round.
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import intermediate_dir, outputs_dir
from common.plotting import write_html, y_limits_switch

CODES = dict(IRL="Ireland", GBR="United Kingdom", ESP="Spain", ITA="Italy", FIN="Finland", ISL="Iceland", POL="Poland", HUN="Hungary",
             CHL="Chile", JPN="Japan", KOR="Korea", HKG="Hong Kong", AUS="Australia", AUT="Austria", BEL="Belgium", CZE="Czechia",
             DNK="Denmark", EST="Estonia", FRA="France", DEU="Germany", GRC="Greece", ISR="Israel", LVA="Latvia", MEX="Mexico",
             NLD="Netherlands", NZL="New Zealand", PRT="Portugal", SVK="Slovak Republic", SVN="Slovenia", SWE="Sweden",
             CHE="Switzerland", TUR="Türkiye")
PANELS = list(CODES.values())[:12]
BLUE, RED, GREEN = "#1f77b4", "#d62728", "#2ca02c"


def load():
    tables = pd.read_csv(intermediate_dir("time_use") / "pisa_online_tables.csv")
    micro = pd.read_csv(intermediate_dir("time_use") / "pisa_online_microdata.csv")
    micro["country"] = micro.cnt.map(CODES)
    d = pd.concat([tables, micro.dropna(subset="country")]).sort_values("year")
    return d.assign(country=d.country.replace("Korea", "South Korea"))


def panels(d, lines, title, unit, path, years, shared=True, rng=None, decimals=0):
    """A panel per country; lines is [(name, measure, who, colour)]."""
    names = [c.replace("Korea", "South Korea") for c in PANELS]
    fig = make_subplots(3, 4, subplot_titles=names, horizontal_spacing=0.055, vertical_spacing=0.1)
    for i, c in enumerate(names):
        for name, measure, who, color in lines:
            g = d[(d.country == c) & (d.measure == measure) & (d.who == who)]
            error = dict(array=1.96 * g.se, thickness=1, width=2) if g.se.notna().any() else None
            fig.add_trace(go.Scatter(x=g.year, y=g.value, name=name, legendgroup=name, showlegend=i == 0, mode="lines+markers",
                                     marker=dict(size=6), line=dict(color=color, width=2.2), error_y=error,
                                     hovertemplate=f"{name}, %{{x}}: %{{y:.{decimals}f}}<extra></extra>"), i // 4 + 1, i % 4 + 1)
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01, font=dict(size=16)), height=760, hovermode="closest",
                      margin=dict(l=60, r=20, t=90, b=70), legend=dict(orientation="h", y=-0.07))
    fig.update_xaxes(range=[years[0] - 1.2, years[-1] + 1.2], tickvals=years)
    fig.update_yaxes(title_text=unit, col=1)
    y_limits_switch(fig, y=1.08, shared=shared, **(rng or {}))
    write_html(fig, outputs_dir("time_use") / path)


def table(d, columns, fmt):
    """Markdown table; columns is [(label, measure, who, year)]."""
    print("| Country | " + " | ".join(c[0] for c in columns) + " |\n|---|" + "--:|" * len(columns))
    for c in PANELS:
        c = c.replace("Korea", "South Korea")
        cells = []
        for _, m, w, y in columns:
            v = d[(d.country == c) & (d.measure == m) & (d.who == w) & (d.year == y)].value
            cells.append(format(v.iloc[0], fmt) if len(v) else "–")
        print(f"| {c} | " + " | ".join(cells) + " |")


def average(d, measure, who="All"):
    """Mean over the countries with every round, and how many rose or fell between rounds."""
    p = d[(d.measure == measure) & (d.who == who) & (d.country != "OECD average")].pivot(index="country", columns="year", values="value").dropna()
    print(measure, who, len(p), "countries", p.mean().round(2).to_dict(), "rose:", (p.diff(axis=1) > 0).sum().iloc[1:].to_dict())


def main():
    d = load()
    panels(d, [("School day", "weekday_minutes", "All", BLUE), ("Weekend day", "weekend_minutes", "All", RED)],
           "Time online outside school, age 15", "Minutes a day", "pisa_time_online.html", [2012, 2015, 2018])
    panels(d, [("School day, before and after school", "weekday_leisure_over_3h", "All", BLUE), ("Weekend day", "weekend_leisure_over_3h", "All", RED)],
           "Over 3 hours a day of leisure on devices, age 15", "% of students", "pisa_leisure_screens.html", [2022, 2025])
    panels(d, [("Social networks", "social_networks_over_1h", "All", RED), ("Other browsing for fun", "browsing_over_1h", "All", GREEN),
               ("Video games", "games_over_1h", "All", BLUE)],
           "Over an hour on each activity on a school day, age 15", "% of students", "pisa_online_activities.html", [2022, 2025])
    panels(d, [("Boys", "life_satisfaction", "Boys", BLUE), ("Girls", "life_satisfaction", "Girls", RED)],
           "Life satisfaction from 0 to 10, age 15", "Average", "pisa_life_satisfaction.html", [2015, 2018, 2022, 2025], decimals=1)
    table(d, [(f"{n} {y}", m, "All", y) for n, m in (("School day", "weekday_minutes"), ("Weekend day", "weekend_minutes")) for y in (2012, 2015, 2018)], ".0f")
    table(d, [(f"{n} {y}", m, "All", y) for n, m in (("School day", "weekday_leisure_over_3h"), ("Weekend day", "weekend_leisure_over_3h")) for y in (2022, 2025)], ".0f")
    table(d, [(f"{n} {y}", m, "All", y) for n, m in (("Social networks", "social_networks_over_1h"), ("Other browsing", "browsing_over_1h"), ("Video games", "games_over_1h")) for y in (2022, 2025)], ".0f")
    table(d, [(f"{w} {y}", "life_satisfaction", w, y) for w in ("Boys", "Girls") for y in (2015, 2018, 2022, 2025)], ".1f")
    for m in d.measure.unique():
        average(d, m)
    average(d, "life_satisfaction", "Boys")
    average(d, "life_satisfaction", "Girls")


if __name__ == "__main__":
    main()
