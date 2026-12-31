"""How couples met, by when the relationship began, outside the US as well as in it.

Input: analysis/SURVEYS/intermediate/how_couples_met.csv, copied once from the publications (downloads in
data/SURVEYS/how-couples-met/ and data/SURVEYS/socialising-dating-2026-12/):
  ggs         Perelli-Harris, Kuang and Berrington 2025, figure 1, read from the PDF's vector lines (exact to 0.1 point)
  finland     Family Barometer 2024, figure 8, read from the vector lines; within rounding of the printed labels
  swiss       Potarca 2020, table S2, years pooled with the unweighted couples as weights
  swiss2023   Federal Statistical Office 2023, chart G3; friends or family includes relatives, the unlabelled remainder
  marriagefoundation  Benson 2021, table of first marriages by decade; work or study is work plus school or university,
              bar or nightlife is "bar/elsewhere"
  natsal3     Lampard 2020, table 1; online is internet dating plus other online, arranged includes agencies and adverts
  cbs         Statistics Netherlands 2014, measured from the chart's pixels (within 0.5 points); friends or family
              is relatives plus friends, acquaintances and neighbours, bar or nightlife is going out, holidays and recreation
  yougov      YouGov Spain 2020, measured from the chart's pixels (within 0.3 points); friends or family and work or
              study are each the sum of two lines
  taya        Turkish Family Structure Survey 2016, table 3.13; friends or family is family, relatives and friends,
              online is "internet and other"
  istat       Arosio 2022, table 1; friends or family is friends' party plus friends' and relatives' house
  singapore   Marriage and Parenthood Survey 2021, annex B chart 10, by survey year; work or study is school plus work
  japan       17th National Fertility Survey, figure 5-3
  oii         Hogan, Dutton and Li 2011, figure 2.5
The regions are calculated from the public data of Kowal et al. 2025 (https://osf.io/download/qrf76/, saved as
data/SURVEYS/how-couples-met/kowal/data.csv). The US is calculated from the How Couples Meet and Stay Together file (see how_couples_meet_us.py for the download).
"""

import warnings

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, intermediate_dir, outputs_dir
from common.plotting import write_html, y_limits_switch

warnings.simplefilter("ignore")
VALUES = intermediate_dir("SURVEYS") / "how_couples_met.csv"
HCMST = data_dir("HCMST") / "hcmst_2017_2022.dta"
KOWAL = data_dir("SURVEYS") / "how-couples-met" / "kowal" / "data.csv"
OUT = outputs_dir("SURVEYS")

WAYS = {"Online": "#d62728", "Friends or family": "#1f77b4", "Work or study": "#2ca02c",
        "Bar or nightlife": "#9467bd", "Arranged or matchmaker": "#e08a00"}
US_WAYS = {"Online": ["w1_q24_met_online"],
           "Friends or family": ["w1_q24_met_through_friend", "w1_q24_met_through_family"],
           "Work or study": ["w1_q24_met_as_through_cowork", "w1_q24_school", "w1_q24_college"],
           "Bar or nightlife": ["w1_q24_bar_restaurant"]}
US_PERIODS = [(1990, 1999), (2000, 2004), (2005, 2009), (2010, 2014), (2015, 2017)]
REGIONS = {
    "Europe": "Bulgaria France Germany Greece Italy Poland Romania Spain UK",
    "United States, Australia, New Zealand": "USA Australia New_Zealand",
    "Latin America": "Argentina Bolivia Brazil Chile Colombia Ecuador Guatemala Honduras Mexico Nicaragua Panama "
                     "Paraguay Peru Venezuela",
    "East and South-East Asia": "China Indonesia Japan Malaysia Philippines Singapore South_Korea Thailand Vietnam",
    "South and Central Asia": "Bangladesh India Kazakhstan Pakistan Sri_Lanka",
    "Africa and Turkey": "Algeria Egypt Ethiopia Ghana Kenya Morocco Nigeria South_Africa Turkey Uganda"}
REGION_PERIODS = [(2000, 2009), (2010, 2014), (2015, 2019), (2020, 2023)]
PANELS = ["United States", "United Kingdom", "Switzerland", "Finland", "Netherlands", "Spain", "Italy", "Turkey",
          "Japan", "Singapore"]


def united_states():
    d = pd.read_stata(HCMST, convert_categoricals=False)
    d = d[d.w1_q21a_year.notna() & d.w1_weight_combo.notna() & d.w1_q24_met_online.notna()]
    online = d["w1_q24_met_online"] == 1
    rows = []
    for a, b in US_PERIODS:
        g = d[d.w1_q21a_year.between(a, b)]
        for way, cols in US_WAYS.items():
            # answers overlap: a couple who met online and then went to a bar counts as online, as in the other surveys
            met = g[cols].fillna(0).max(axis=1) * (1 if way == "Online" else ~online[g.index])
            rows.append(dict(source="hcmst", country="United States", start=a, end=b, way=way,
                             share=round(100 * (met * g.w1_weight_combo).sum() / g.w1_weight_combo.sum(), 1), n=len(g)))
    return pd.DataFrame(rows)


def period(r):
    return f"{r.start}–{str(r.end)[2:]}" if r.end > r.start else str(r.start)


def ways(d):
    d = d[~d.source.isin(["ggs", "oii", "marriagefoundation"])]
    fig = make_subplots(rows=4, cols=3, subplot_titles=PANELS, horizontal_spacing=0.07, vertical_spacing=0.07)
    seen = set()
    for i, c in enumerate(PANELS):
        for way, color in WAYS.items():
            x = d[(d.country == c) & (d.way == way)].sort_values("start")
            if x.empty:
                continue
            fig.add_trace(go.Scatter(
                x=(x.start + x.end) / 2, y=x.share, mode="lines+markers", name=way, legendgroup=way,
                showlegend=way not in seen, line=dict(color=color, width=3 if way == "Online" else 2), marker_size=6,
                customdata=x.apply(period, axis=1),
                hovertemplate=f"{c}, {way}<br>%{{customdata}}: %{{y:.0f}}%<extra></extra>"), row=i // 3 + 1, col=i % 3 + 1)
            seen.add(way)
    fig.update_xaxes(range=[1988.5, 2024.5], dtick=10, tick0=1990, tickangle=0)
    fig.update_yaxes(ticksuffix="%")
    fig.update_yaxes(title_text="% of couples", col=1)
    fig.update_layout(template="plotly_white", title="How couples met, by when they met,<br>moved in together or married", hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.04, yanchor="top"), margin=dict(l=60, r=20, t=100, b=60))
    y_limits_switch(fig, y=1.05)
    return fig


def uk_poll(d):
    d = d[d.source == "marriagefoundation"]
    fig = go.Figure()
    for way, color in WAYS.items():
        x = d[d.way == way].sort_values("start")
        label = "Bar or elsewhere" if way == "Bar or nightlife" else way
        if len(x):
            fig.add_trace(go.Scatter(
                x=(x.start + x.end) / 2, y=x.share, mode="lines+markers", name=label,
                line=dict(color=color, width=3 if way == "Online" else 2), marker_size=7,
                customdata=x.apply(period, axis=1), hovertemplate=f"{label}<br>%{{customdata}}: %{{y:.0f}}%<extra></extra>"))
    fig.update_xaxes(range=[1993, 2020.5], dtick=5, tick0=1995)
    fig.update_yaxes(ticksuffix="%", title_text="% of first marriages", rangemode="tozero")
    fig.update_layout(template="plotly_white", title="United Kingdom: how couples met, by year of first marriage<br>"
                      "<sub>2021 poll for the Marriage Foundation, people aged 30 and over</sub>",
                      legend=dict(orientation="h", x=0, y=-0.12, yanchor="top"), margin=dict(l=60, r=20, t=80, b=60))
    return fig


def online_europe(d):
    d = d[d.source == "ggs"]
    order = d[d.start == 2020].sort_values("share", ascending=False).country.tolist()
    fig = make_subplots(rows=3, cols=4, subplot_titles=[{"UK": "United Kingdom"}.get(c, c) for c in order],
                        horizontal_spacing=0.05, vertical_spacing=0.11)
    for i, c in enumerate(order):
        x = d[d.country == c].sort_values("start")
        x = x.assign(mid=(x.start + x.end) / 2, period=x.apply(period, axis=1))
        for part, color, show in ((x[x.start <= 2010], "#eba3a4", False), (x[x.start >= 2010], "#d62728", True)):
            fig.add_trace(go.Scatter(
                x=part.mid, y=part.share, mode="lines+markers", name=c, showlegend=False,
                line=dict(color=color, width=2.5 if show else 2), marker_size=5, customdata=part.period,
                hovertemplate=f"{c}<br>%{{customdata}}: %{{y:.1f}}%<extra></extra>"), row=i // 4 + 1, col=i % 4 + 1)
    fig.update_xaxes(range=[1990, 2023.5], tickvals=[1995, 2005, 2015], tickangle=0)
    fig.update_yaxes(ticksuffix="%")
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(l=50, r=20, t=100, b=40),
                      title="First live-in partners met through online dating,<br>by year they moved in together")
    y_limits_switch(fig, y=1.07)
    return fig


def before_apps(d):
    d = d[d.source == "oii"].sort_values("share")
    fig = go.Figure(go.Bar(x=d.share, y=d.country, orientation="h", marker_color="#d62728",
                           hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.update_xaxes(ticksuffix="%", title_text="% of couples who met since 1997", rangemode="tozero")
    fig.update_yaxes(dtick=1)
    fig.update_layout(template="plotly_white", title="Couples with home internet who met online (2010 survey)",
                      margin=dict(l=100, r=20, t=60, b=50))
    return fig


def regions():
    d = pd.read_csv(KOWAL, sep=";", encoding="utf-8-sig")
    region = {c.replace("_", " "): r for r, cs in REGIONS.items() for c in cs.split()}
    d["region"] = d.Country_live_HK_factor.map(region)
    assert d.region.notna().all() and d.Country_live_HK_factor.nunique() == len(region) == 50
    d["year"] = 2024 - d.Relationship_length_1yearto1  # as in the paper
    rows = []
    for r in REGIONS:
        for a, b in REGION_PERIODS:
            met = d[(d.region == r) & d.year.between(a, b)].Relationship_met_recoded == "Online"
            p, n, z = met.mean(), len(met), 1.96
            mid, half = (p + z**2 / 2 / n), z * np.sqrt(p * (1 - p) / n + z**2 / 4 / n**2)  # Wilson interval
            rows.append(dict(region=r, start=a, end=b, share=100 * p, low=100 * (mid - half) / (1 + z**2 / n),
                             high=100 * (mid + half) / (1 + z**2 / n), n=n))
    return pd.DataFrame(rows).round(1)


def online_regions(d):
    fig = make_subplots(rows=2, cols=3, subplot_titles=[r.replace(", Australia, ", ",<br>Australia, ") for r in REGIONS],
                        horizontal_spacing=0.07, vertical_spacing=0.17)
    for i, r in enumerate(REGIONS):
        x = d[d.region == r]
        fig.add_trace(go.Scatter(
            x=(x.start + x.end) / 2, y=x.share, mode="lines+markers", name=r, showlegend=False,
            line=dict(color="#d62728", width=2.5), marker_size=6,
            error_y=dict(type="data", array=x.high - x.share, arrayminus=x.share - x.low, thickness=1, width=3),
            customdata=np.column_stack([x.apply(period, axis=1), x.n]),
            hovertemplate=f"{r}<br>%{{customdata[0]}}: %{{y:.0f}}% (n=%{{customdata[1]}})<extra></extra>"),
            row=i // 3 + 1, col=i % 3 + 1)
    fig.update_xaxes(range=[2002, 2024], tickvals=[2005, 2010, 2015, 2020], tickangle=0)
    fig.update_yaxes(ticksuffix="%")
    fig.update_yaxes(title_text="% of couples", col=1)
    fig.update_layout(template="plotly_white", hovermode="closest", margin=dict(l=60, r=20, t=120, b=40),
                      title="Current couples who met online,<br>by year the relationship began")
    y_limits_switch(fig, y=1.13)
    return fig


if __name__ == "__main__":
    data = pd.concat([united_states(), pd.read_csv(VALUES)], ignore_index=True)
    data.to_csv(OUT / "how_couples_met.csv", index=False, lineterminator="\n")
    write_html(ways(data), OUT / "how_couples_met_by_country.html")
    write_html(uk_poll(data), OUT / "how_couples_met_uk_poll.html")
    write_html(online_europe(data), OUT / "met_online_europe.html")
    write_html(before_apps(data), OUT / "met_online_18_countries_2010.html")
    by_region = regions()
    by_region.to_csv(OUT / "met_online_regions.csv", index=False, lineterminator="\n")
    write_html(online_regions(by_region), OUT / "met_online_regions.html")
