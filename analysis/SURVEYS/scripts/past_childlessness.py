"""Childlessness in earlier fertility declines, from published tables: docs/detail/past-childlessness.md.

Childless women by birth cohort: Sobotka 2017 (10.1007/978-3-319-44667-7_2), appendix 2; United States, cohorts 1870-1915,
  Census Bureau P23-70, table 1-6 (by age 49), and from 1918 HFD ccfrVHbo.txt (1 - first births per woman by 45).
US wives: P23-70, ever-married women with no children, and wives 18-39 expecting none.
US women 40-44 by type of childlessness: Frejka 2017 (10.1007/978-3-319-44667-7_8), table 8.2.

Outputs (analysis/SURVEYS/outputs/): past_childless_by_cohort.html, past_childless_us_wives.html,
past_childless_us_types.html, past_childlessness.csv.
"""

import pandas as pd
import plotly.graph_objects as go

from common.hfd import age_to_int, read_hfd
from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

OUT = outputs_dir("SURVEYS")
COHORTS = [1900, 1910, 1920, 1930, 1940, 1950, 1960, 1965, 1968, 1970, 1972]
N = None
SOBOTKA = {
    "Europe, average": [23.3, 20.7, 17.5, 13.1, 10.5, 10.6, 12.4, 14.1, 14.8, 14.3, 15.2],
    "Austria": [29.1, 22.4, 17.4, 15.0, 12.5, 12.6, 16.3, 17.2, 18.4, 18.5, 19.0],
    "England & Wales": [N, N, 21.0, 13.0, 11.0, 14.0, 19.0, 20.0, 18.0, 18.0, N],
    "Finland": [N, 26.2, 20.2, 16.5, 14.1, 14.9, 17.3, 19.1, 19.7, N, N],
    "France": [24.9, 21.7, 19.2, 13.2, 11.3, 11.7, 13.2, N, 14.3, N, N],
    "Netherlands": [23, 20, 15, 12, 11.9, 14.6, 17.3, 18.1, 17.7, N, N],
    "Spain": [N, 26.7, 23.6, 17.2, 12.6, 12.1, 12.3, 14.5, 16.5, 18.6, 20.7],
    "Sweden": [N, 23.8, 18.7, 14.2, 12.1, 12.6, 15.0, 14.1, 13.8, 14.1, N],
    "Czech Republic": [21.4, 16.8, 10.7, 7.2, 5.5, 5.5, 6.2, 6.6, 7.8, 7.7, 9.4],
}
US_CENSUS = {1870: 20.0, 1875: 21.2, 1880: 21.9, 1885: 21.8, 1890: 20.4, 1895: 18.9, 1900: 20.4, 1905: 20.8, 1910: 21.5,
             1915: 17.1}
US = "United States"
COLORS = {US: "#d62728", "Europe, average": "#111111", "Austria": "#8c564b", "England & Wales": "#1f77b4", "Finland": "#17becf",
          "France": "#9467bd", "Netherlands": "#ff7f0e", "Spain": "#bcbd22", "Sweden": "#2ca02c", "Czech Republic": "#7f7f7f"}

WIVES = {"Childless, 20–24": {1940: 36.6, 1950: 33.3, 1960: 24.2, 1965: 28.0, 1970: 35.9, 1975: 42.8},
         "Childless, 25–29": {1940: 27.7, 1950: 21.1, 1960: 12.6, 1965: 11.7, 1970: 15.8, 1975: 21.1},
         "Expecting none, 18–39": {1960: 4.0, 1967: 3.1, 1971: 4.2, 1976: 5.4}}
TYPE_YEARS = ["1973–76", "1982", "1988", "1995", "2002", "2006–10"]
TYPE_X = [1974.5, 1982, 1988, 1995, 2002, 2008]
TYPES = {"Expecting none, able to have children": ([2, 5, 8, 10, 6, 8], "#d62728"),
         "Unable to have children": ([4, 4, 5, 5, 6, 5], "#1f77b4"),
         "Still expecting children": ([1, 1, 1, 3, 2, 3], "#2ca02c")}


def us_hfd():
    d = read_hfd("ccfrVHbo.txt", ["code", "cohort", "age", "all", "first", "b2", "b3", "b4", "b5"])
    d["age"] = age_to_int(d["age"])
    d = d[(d.code == "USA") & (d.age == 45)].dropna(subset=["first"])
    d = d[d["first"] > 0]
    return {int(c): round(100 * (1 - f), 1) for c, f in zip(d.cohort, d["first"])}


def figure(title, xtitle, ytitle, top, **x):
    fig = go.Figure()
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", margin=dict(t=60, b=110),
                      legend=dict(orientation="h", x=0, y=-0.18))
    fig.update_yaxes(title_text=ytitle, range=[0, top])
    fig.update_xaxes(title_text=xtitle, **x)
    return fig


def line(fig, x, y, name, color, mode="lines+markers", width=2.3, **kw):
    fig.add_trace(go.Scatter(x=list(x), y=list(y), name=name, mode=mode, line=dict(color=color, width=width, **kw),
                             marker=dict(size=6), connectgaps=True, hovertemplate=name + ", %{x}: %{y}%<extra></extra>"))


def main():
    rows = []
    us = US_CENSUS | us_hfd()
    fig = figure("Women who never had a child, by birth year", "Birth year", "% of women", 32)
    for name, vals in {US: us, **{k: dict(zip(COHORTS, v)) for k, v in SOBOTKA.items()}}.items():
        s = pd.Series(vals).dropna()
        line(fig, s.index, s, name, COLORS[name], "lines" if name == US else "lines+markers",
             3.2 if name in (US, "Europe, average") else 1.6)
        rows += [("childless by birth year", name, x, y) for x, y in s.items()]
    write_html(fig, OUT / "past_childless_by_cohort.html")

    fig = figure("United States: married women with no children, and expecting none", "Year", "% of women in the group", 45)
    for (name, vals), color in zip(WIVES.items(), (age_color("20-24"), age_color("25-29"), "#111111")):
        line(fig, vals, vals.values(), name, color, dash="dash" if "Exp" in name else "solid")
        rows += [("US married women", name, x, y) for x, y in vals.items()]
    write_html(fig, OUT / "past_childless_us_wives.html")

    fig = figure("United States: women aged 40–44 with no children, by reason", "Survey year", "% of women aged 40–44", 12,
                 tickvals=TYPE_X, ticktext=TYPE_YEARS)
    for name, (vals, color) in TYPES.items():
        line(fig, TYPE_X, vals, name, color)
        fig.data[-1].update(text=TYPE_YEARS, hovertemplate=name + ", %{text}: %{y}%<extra></extra>")
        rows += [("US women 40-44", name, x, y) for x, y in zip(TYPE_YEARS, vals)]
    write_html(fig, OUT / "past_childless_us_types.html")

    pd.DataFrame(rows, columns=["chart", "series", "x", "percent"]).to_csv(OUT / "past_childlessness.csv", index=False,
                                                                           encoding="utf-8", lineterminator="\n")
    print({k: us[k] for k in us if k % 10 == 0 or k > 1976})


if __name__ == "__main__":
    main()
