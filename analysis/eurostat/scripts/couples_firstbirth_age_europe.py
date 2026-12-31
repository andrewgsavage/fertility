"""Share of adults living in a couple household, next to mean age at first birth, by country.

Left panel: persons aged 25-49 in couple households (married or cohabiting, with or without
children) as a share of all persons aged 25-49, EU Labour Force Survey (lfst_hhindws),
2006-2025, smoothed because it is a sample survey and cut at the breaks Eurostat flags. Right panel: mean age
of mother at first birth (demo_find, AGEMOTH1), from birth registrations, so the yearly values are joined.

Inputs (download into data/eurostat/ - not tracked in git):
  lfst_hhindws_couples.csv        https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_hhindws/A..Y25-49+Y18-24.A_CPL+A1+TOTAL.THS_PER.POP.?format=SDMX-CSV
  demo_find_firstbirth_age.csv    https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/demo_find/A.AGEMOTH1.?format=SDMX-CSV
"""

import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plotting import write_html
from common.smooth import trend_traces
from analysis.eurostat.scripts._common import flagged_breaks

DATA = data_dir("eurostat")
OUTPUT = outputs_dir("eurostat") / "couples_firstbirth_age_europe.html"

NAMES = {
    "AT": "Austria", "BA": "Bosnia & Herzegovina", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus",
    "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "EE": "Estonia", "EL": "Greece", "ES": "Spain",
    "EU27_2020": "EU27", "FI": "Finland", "FR": "France", "HR": "Croatia", "HU": "Hungary",
    "IE": "Ireland", "IT": "Italy", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia",
    "ME": "Montenegro", "MK": "North Macedonia", "MT": "Malta", "NL": "Netherlands", "NO": "Norway",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "RS": "Serbia", "SE": "Sweden",
    "SI": "Slovenia", "SK": "Slovakia", "TR": "Turkey", "UK": "United Kingdom",
}
SHOWN = ["EU27", "Italy", "Spain", "Germany", "France", "Sweden", "Poland", "Finland", "United Kingdom"]


def load(age="Y25-49"):
    h = pd.read_csv(DATA / "lfst_hhindws_couples.csv")
    h = h[(h.sex == "T") & (h.age == age)]
    breaks = {NAMES[g]: y for g, y in flagged_breaks(h).items() if g in NAMES}
    h = h.pivot_table(index=["geo", "TIME_PERIOD"], columns="phhcomp", values="OBS_VALUE").reset_index()
    h["couple"] = 100 * h.A_CPL / h.TOTAL
    h["country"] = h.geo.map(NAMES)
    h = h.dropna(subset=["country", "couple"]).rename(columns={"TIME_PERIOD": "year"})
    b = pd.read_csv(DATA / "demo_find_firstbirth_age.csv")
    b = b.assign(country=b.geo.map(NAMES)).dropna(subset=["country"])
    b = b.rename(columns={"TIME_PERIOD": "year", "OBS_VALUE": "age"})[["country", "year", "age"]]
    return h[["country", "year", "couple"]], b, breaks


def plot(h, b, breaks):
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.08, subplot_titles=(
        "Aged 25-49 living in a couple household", "Mean age at first birth"))
    colors = pc.qualitative.Dark24
    order = SHOWN + sorted((set(h.country) | set(b.country)) - set(SHOWN))
    for i, c in enumerate(order):
        vis = True if c in SHOWN else "legendonly"
        col = colors[i % len(colors)]
        for j, (d, ycol, fmt) in enumerate([(h, "couple", "%{y:.1f}%"), (b, "age", "%{y:.1f}")]):
            x = d[d.country == c].sort_values("year")
            if x.empty:
                continue
            hover = c + " %{x}: " + fmt + "<extra></extra>"
            width = 2.5 if c == "EU27" else 1.5
            if ycol == "couple":
                traces = trend_traces(x.year, x.couple, name=c, color=col, width=width, breaks=breaks.get(c, ()), hovertemplate=hover)
                fig.add_traces([t.update(visible=vis) for t in traces], rows=1, cols=1)
                continue
            fig.add_trace(go.Scatter(
                x=x.year, y=x[ycol], mode="lines", name=c, legendgroup=c, showlegend=c not in set(h.country),
                line=dict(color=col, width=width), visible=vis, hovertemplate=hover,
            ), row=1, col=j + 1)
    fig.update_yaxes(ticksuffix="%", title_text="% of age group", row=1, col=1)
    fig.update_yaxes(title_text="Years", row=1, col=2)
    fig.update_layout(
        template="plotly_white",
        title="Couple households and first-birth age (click names to add countries)",
        legend=dict(x=1.02, y=1.0, xanchor="left", yanchor="top"),
        margin=dict(r=150, t=90), hovermode="closest",
    )
    return fig


if __name__ == "__main__":
    fig = plot(*load())
    write_html(fig, OUTPUT)
