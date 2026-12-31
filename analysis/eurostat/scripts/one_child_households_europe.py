"""Households with dependent children by number of children, European countries, 2006-2025: the cross-country
version of the UK one-child families chart (docs/detail/one-and-done.md).

Eurostat lfst_hhnhtych (EU Labour Force Survey), households with dependent children (phhcomp=DCH), all ages of
youngest child. Downloaded on first run to data/eurostat/lfst_hhnhtych_dch.csv:
https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_hhnhtych/A.TOTAL..DCH.THS_HH.?format=SDMX-CSV
Share = households with one / two / three or more children over their sum. Lines are smoothed, and cut at the breaks
Eurostat flags.

Outputs (analysis/eurostat/outputs/): one_child_households_europe.html, one_child_households_europe.csv.
"""

import urllib.request

import pandas as pd
from plotly.subplots import make_subplots

from common.plotting import write_html
from common.smooth import trend_traces
from analysis.eurostat.scripts._common import DATA, NAMES, OUTDIR, flagged_breaks

URL = "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_hhnhtych/A.TOTAL..DCH.THS_HH.?format=SDMX-CSV"
RAW = DATA / "lfst_hhnhtych_dch.csv"
LINES = {"1": ("One child", "#e07b39"), "2": ("Two children", "#b63679"), "GE3": ("Three or more", "#5c3a8c")}
FIRST = ["EU27_2020"]
COLS, ROW_HEIGHT = 5, 150
FIRST_YEAR = 2006


def fetch():
    if not RAW.exists():
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=300) as r:
            RAW.write_bytes(r.read())
    return pd.read_csv(RAW)


def shares(d):
    d = d[d.n_child.isin(LINES)].pivot_table(index=["geo", "TIME_PERIOD"], columns="n_child", values="OBS_VALUE")
    d = d.dropna().div(d.dropna().sum(axis=1), axis=0)
    d = d.reset_index().rename(columns={"TIME_PERIOD": "year"})
    return d[d.geo.isin(NAMES)]


if __name__ == "__main__":
    raw = fetch()
    breaks = flagged_breaks(raw)
    d = shares(raw)
    d.round(4).to_csv(OUTDIR / "one_child_households_europe.csv", index=False)
    others = sorted((g for g in d.geo.unique() if g not in FIRST), key=NAMES.get)
    geos = FIRST + others
    nrows = -(-len(geos) // COLS)
    fig = make_subplots(rows=nrows, cols=COLS, shared_yaxes=True, horizontal_spacing=0.014, vertical_spacing=0.03,
                        subplot_titles=[NAMES[g] for g in geos])
    fig.update_annotations(font_size=14)
    last = int(d.year.max())
    for i, g in enumerate(geos):
        row, col = i // COLS + 1, i % COLS + 1
        s = d[d.geo == g].set_index("year")
        for code, (label, color) in LINES.items():
            fig.add_traces(trend_traces(s.index, s[code], name=label, color=color, showlegend=i == 0, width=1.8, breaks=breaks.get(g, ()),
                                        hovertemplate=f"{label}: %{{y:.0%}}<extra></extra>"), rows=row, cols=col)
        fig.add_vline(x=2010, line=dict(color="#999", width=1, dash="dot"), row=row, col=col)
        fig.update_xaxes(range=[FIRST_YEAR, last + 1], tickvals=[2010, 2015, 2020, 2025], ticktext=["'10", "'15", "'20", "'25"],
                         showticklabels=i + COLS >= len(geos), unifiedhovertitle=dict(text=f"<b>{NAMES[g]}</b>, %{{x}}"), row=row, col=col)
        fig.update_yaxes(range=[0, 0.7], dtick=0.2, tickformat=".0%", row=row, col=col)
    height = ROW_HEIGHT * nrows + 130
    fig.update_layout(template="plotly_white", height=height, hovermode="x unified", margin=dict(t=110, l=50, r=20, b=40),
                      title=dict(text="Households with dependent children, by number of children", y=1, yref="container", yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=1 - 48 / height, yanchor="top"))
    write_html(fig, OUTDIR / "one_child_households_europe.html", height=f"{height}px")
