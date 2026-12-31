"""Tertiary attainment among 25-34-year-olds: women minus men, by country, 1992-2025.

Eurostat edat_lfse_03 (population by educational attainment, % of age group,
ISCED 2011 levels 5-8, ages 25-34). Download into data/eurostat/ (not tracked in git):
  edat_lfse_03.csv  https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/edat_lfse_03/A..Y25-34.PC.ED5-8.?format=SDMX-CSV
Lines are smoothed, and cut at the breaks Eurostat flags.
"""

import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go

from _common import DATA, NAMES, OUTDIR, flagged_breaks
from common.plotting import write_html
from common.smooth import trend_traces

SHOWN = ["Spain", "Italy", "France", "Germany", "Poland", "Sweden", "Finland", "Netherlands"]


def load():
    d = pd.read_csv(DATA / "edat_lfse_03.csv")
    d = d[d.sex.isin(["F", "M"]) & d.geo.isin(NAMES)]
    breaks = {NAMES[g]: y for g, y in flagged_breaks(d).items()}
    w = d.pivot_table(index=["geo", "TIME_PERIOD"], columns="sex", values="OBS_VALUE").dropna().reset_index()
    w["gap"] = w.F - w.M
    w["country"] = w.geo.map(NAMES)
    return w.rename(columns={"TIME_PERIOD": "year"}), breaks


def plot(d, breaks):
    fig = go.Figure()
    order = SHOWN + sorted(set(d.country) - set(SHOWN))
    colors = pc.qualitative.Dark24
    for i, c in enumerate(order):
        x = d[d.country == c].sort_values("year")
        dots, line = trend_traces(
            x.year, x.gap, name=c, color=colors[i % len(colors)], width=1.5, breaks=breaks.get(c, ()),
            hovertemplate=c + " %{x}: %{y:+.1f} pp (women %{customdata[0]:.1f}%, men %{customdata[1]:.1f}%)<extra></extra>")
        dots.update(customdata=x[["F", "M"]])
        fig.add_traces([t.update(visible=True if c in SHOWN else "legendonly") for t in (dots, line)])
    fig.add_hline(y=0, line=dict(color="grey", width=1))
    fig.update_yaxes(title_text="Women minus men, percentage points", zeroline=False)
    fig.update_layout(
        template="plotly_white",
        title="Tertiary-educated share of 25-34s: women minus men (click names to add countries)",
        legend=dict(x=1.02, y=1.0, xanchor="left", yanchor="top"),
        margin=dict(r=150, t=60),
        hovermode="closest",
    )
    return fig


if __name__ == "__main__":
    write_html(plot(*load()), OUTDIR / "tertiary_gender_gap_europe.html")
