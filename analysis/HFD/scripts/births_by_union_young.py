"""Share of women in a couple, and births per 1,000 women in and not in a couple, at ages under
30: US (ACS) 20-24 and 25-29, England and Wales (ONS) 15-29, the only ages under 30 that ONS
publishes living arrangements for. Raw rates as lines over time, on a linear and a log scale (a
log scale shows equal proportional changes as equal slopes), and the change in each age group's
birth rate split into fewer couples, births per coupled woman and births per uncoupled woman, in
births per 1,000 women of that age (the split of couples_vs_births_per_couple.py without dividing
by the TFR).

Inputs: analysis/ACS/outputs/acs_births_by_union.csv (single ages, 2008-2024) and
analysis/ONS/outputs/births_by_union_ew.csv (15-29, 30-34, ..., 2002-2025).

Outputs: analysis/HFD/outputs/births_by_union_young.csv (rates), births_by_union_young_split.csv,
births_by_union_young.html and births_by_union_young_log.html.
"""

import math

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("HFD")
COLS = ["women", "coupled", "births_coupled", "births_uncoupled"]
# Base and end years of the split, as on docs/factors/couples-vs-births-per-couple.md.
SPLIT_YEARS = {"US": (2008, 2024), "England and Wales": (2010, 2024)}
COLORS = {"US, 20-24": "#7570b3", "US, 25-29": "#1b9e77", "England and Wales, 15-29": "#d95f02"}
PANELS = [("c", "% of women in a couple"), ("f", "Births per 1,000 women"),
          ("g", "Births per 1,000 women in a couple"), ("h", "Births per 1,000 women not in a couple")]
# Less reliable years, drawn dotted: the ACS 2020 experimental release (every panel), and
# England and Wales couple shares from the Labour Force Survey from 2020, when its response fell
# (every panel but births per woman, which uses registrations and population estimates).
POOR = {"US": ({2020}, "c f g h"), "England and Wales": (set(range(2020, 2100)), "c g h")}
POOR_NOTE = {"US": "ACS 2020 experimental release", "England and Wales": "LFS couple share, low response"}


def rates():
    us = pd.read_csv(outputs_dir("ACS") / "acs_births_by_union.csv")
    us = us[us.age.between(20, 29)]
    lo = us.age // 5 * 5
    us = us.assign(age=lo.astype(str) + "-" + (lo + 4).astype(str)).groupby(["year", "age"])[COLS].sum()
    us = us.reset_index().assign(country="US")
    ew = pd.read_csv(outputs_dir("ONS") / "births_by_union_ew.csv")
    ew = ew[ew.age == "15-29"].assign(country="England and Wales")
    d = pd.concat([us, ew], ignore_index=True)
    return d.assign(c=100 * d.coupled / d.women, f=1000 * (d.births_coupled + d.births_uncoupled) / d.women,
                    g=1000 * d.births_coupled / d.coupled, h=1000 * d.births_uncoupled / (d.women - d.coupled))


def split(d):
    """Change in births per 1,000 women of each age group, base to end year: fewer couples
    (change in share x gap between coupled and uncoupled rates), births per coupled woman and
    births per uncoupled woman, with shares and rates at the two-year means."""
    rows = []
    for (country, age), g in d.groupby(["country", "age"]):
        base, end = SPLIT_YEARS[country]
        b, e = g.set_index("year").loc[base], g.set_index("year").loc[end]
        cb = (b.c + e.c) / 200
        rows.append({"country": country, "age": age, "base": base, "end": end, "f_base": b.f, "f_end": e.f,
                     "couples": (e.c - b.c) / 100 * ((b.g + e.g) / 2 - (b.h + e.h) / 2),
                     "within": cb * (e.g - b.g), "outside": (1 - cb) * (e.h - b.h)})
    return pd.DataFrame(rows)


def chart(d, log=False):
    fig = make_subplots(rows=2, cols=2, subplot_titles=[t for _, t in PANELS], horizontal_spacing=0.1,
                        vertical_spacing=0.14)
    for (country, age), g in d.groupby(["country", "age"], sort=False):
        g = g.sort_values("year")
        name = f"{country}, {age}"
        poor_years, poor_keys = POOR[country]
        for i, (k, title) in enumerate(PANELS):
            poor = g.year.isin(poor_years) & (k in poor_keys.split())
            note = [f"<br>{POOR_NOTE[country]}" if p else "" for p in poor]
            # Dotted line through every year, under a solid one with gaps at the poor years, so
            # each segment touching a poor year shows dotted.
            fig.add_trace(go.Scatter(
                x=g.year, y=g[k], name=name, legendgroup=name, showlegend=i == 0 and not poor.any(),
                mode="lines+markers", line=dict(color=COLORS[name], dash="dot" if poor.any() else "solid"), customdata=note,
                marker=dict(size=6),
                hovertemplate=f"{name}, %{{x}}<br>{title}: %{{y:.1f}}%{{customdata}}<extra></extra>"),
                row=i // 2 + 1, col=i % 2 + 1)
            if poor.any():
                fig.add_trace(go.Scatter(
                    x=g.year, y=g[k].where(~poor), name=name, legendgroup=name, showlegend=i == 0,
                    mode="lines+markers", line=dict(color=COLORS[name]), marker=dict(size=6), hoverinfo="skip"),
                    row=i // 2 + 1, col=i % 2 + 1)
    fig.update_layout(template="plotly_white", height=680, hovermode="closest",
                      legend=dict(orientation="h", yref="container", y=0.01, yanchor="bottom", bgcolor="rgba(0,0,0,0)"),
                      margin=dict(l=50, r=20, t=40, b=80))
    fig.update_xaxes(range=[2001, 2026])
    if log:
        # Same span of log units on every panel (AGENTS.md), so a given % change has the same
        # gradient in each: each panel's range is centred on its own data.
        spans = {k: (math.log10(d[k].min()), math.log10(d[k].max())) for k, _ in PANELS}
        half = max(hi - lo for lo, hi in spans.values()) / 2 + 0.05
        for i, (k, _) in enumerate(PANELS):
            mid = sum(spans[k]) / 2
            # A gridline at every doubling (10, 20, 40...), so grid spacing is the same in every panel.
            fig.update_yaxes(type="log", range=[mid - half, mid + half], tick0=1, dtick=math.log10(2),
                             row=i // 2 + 1, col=i % 2 + 1)
    else:
        fig.update_yaxes(rangemode="tozero")
    return fig


def main():
    d = rates()
    d[["country", "age", "year", "c", "f", "g", "h"]].round(2).to_csv(OUT / "births_by_union_young.csv", index=False)
    s = split(d)
    s.round(2).to_csv(OUT / "births_by_union_young_split.csv", index=False)
    write_html(chart(d), OUT / "births_by_union_young.html")
    write_html(chart(d, log=True), OUT / "births_by_union_young_log.html")
    print(s.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
