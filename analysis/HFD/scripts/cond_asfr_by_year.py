"""Conditional ASFRs for first and second births by 5-year age group against year, one pair of panels
per country: docs/background/conditional-birth-rates.md. Same countries as cond_asfr_facet.py, which has
the same rates by single year of age.

First births per childless woman (m1x) and second births per woman with one child (m2x), HFD mi.txt,
pooled over each age group with HFD women by parity (exposRRpa.txt, E0x and E1x) as weights. A group is
drawn only for years with a rate and women at every age in it.
England & Wales: ONS cohort Table 3 (common.ons_table3), hazards at exact ages 21-45 weighted by the share
of the cohort childless or with one child a year earlier. No group under 25, as its ages start at 21.
Second births start at 20-24: few women under 20 have one child.

Outputs (analysis/HFD/outputs/): cond_asfr_by_year.html, cond_asfr_by_year_change.html (first births only, from 2010,
over the mean of 2009-2011, log axis), cond_asfr_by_year.csv.
"""

import math

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.country_names import COUNTRY_REGIONS, country_title
from common.hfd import age_to_int, read_hfd
from common.ons_table3 import load_period_rates, load_table3
from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

OUT = outputs_dir("HFD")
FIRST_YEAR = 1990
BASELINE = (2009, 2011)
GROUPS = {g: (lo, hi, age_color((lo, hi))) for g, lo, hi in
          (("15–19", 15, 19), ("20–24", 20, 24), ("25–29", 25, 29), ("30–34", 30, 34), ("35–39", 35, 39))}
ORDERS = {1: "First birth", 2: "Second birth"}
MIN_AGE = {1: 15, 2: 20}
PAIRS_PER_ROW, ROW_HEIGHT = 3, 150
WITHIN_PAIR_GAP, BETWEEN_PAIR_GAP = 0.012, 0.028
RATE_RANGE = (0, 0.28)
CHANGE_FIRST_YEAR, CHANGE_PER_ROW = 2010, 5
CHANGE_RANGE, CHANGE_TICKS = (0.15, 2.5), [0.25, 0.5, 1, 2]
FONT = '"Open Sans", verdana, arial, sans-serif'
LABEL_FONT = dict(size=14, family=FONT, color="#2a3f5f")


def single_ages():
    """code, year, age, and for each birth order the rate (m) and the women at risk (w)."""
    m = read_hfd("mi.txt", ["code", "year", "age", "m1x", "m2x", "m3x", "m4x", "m5px"])
    e = read_hfd("exposRRpa.txt", ["code", "year", "age", "E0x", "E1x", "E2x", "E3x", "E4px"])
    for d in (m, e):
        d["age"] = age_to_int(d["age"])
    d = m.merge(e, on=["code", "year", "age"]).rename(columns={"m1x": "m1", "m2x": "m2", "E0x": "w1", "E1x": "w2"})
    cohorts = load_table3()
    uk = []
    for year, ages in load_period_rates().items():
        for age, (c1, c2) in ages.items():
            p1, p2 = cohorts[year - age][age - 1]
            uk.append(dict(code="UK_ONS", year=year, age=age, m1=c1, m2=c2, w1=100 - p1, w2=p1 - p2))
    return pd.concat([d[["code", "year", "age", "m1", "m2", "w1", "w2"]], pd.DataFrame(uk)], ignore_index=True)


def pooled():
    d = single_ages()
    out = []
    for order in ORDERS:
        x = d.assign(b=d[f"m{order}"] * d[f"w{order}"], w=d[f"w{order}"]).dropna(subset=["b"])
        for group, (lo, hi, _) in GROUPS.items():
            if lo < MIN_AGE[order]:
                continue
            g = x[x.age.between(lo, hi)].groupby(["code", "year"]).agg(b=("b", "sum"), w=("w", "sum"), n=("age", "size"))
            g = g[(g.n == hi - lo + 1) & (g.w > 0)]
            out.append((g.b / g.w).rename("rate").reset_index().assign(order=order, group=group))
    p = pd.concat(out, ignore_index=True)
    key = ["code", "order", "group"]
    base = p[p.year.between(*BASELINE)].groupby(key).rate.agg(["mean", "count"])
    base = base["mean"].where(base["count"] == BASELINE[1] - BASELINE[0] + 1).rename("base")
    p = p.join(base, on=key)
    return p.assign(ratio=p.rate / p.base)


def facet(p, countries):
    nrows, ncols = -(-len(countries) // PAIRS_PER_ROW), 2 * PAIRS_PER_ROW
    fig = make_subplots(rows=nrows, cols=ncols, horizontal_spacing=0.001, vertical_spacing=0.012,
                        subplot_titles=[o for _ in range(PAIRS_PER_ROW) for o in ORDERS.values()])
    fig.update_annotations(font=LABEL_FONT)
    width = (1 - PAIRS_PER_ROW * WITHIN_PAIR_GAP - (PAIRS_PER_ROW - 1) * BETWEEN_PAIR_GAP) / ncols
    x0 = 0.0
    for col in range(1, ncols + 1):
        fig.update_xaxes(domain=[x0, x0 + width], col=col)
        # Column titles keep their original centres unless moved with the axes.
        fig.layout.annotations[col - 1].x = x0 + width / 2
        x0 += width + (WITHIN_PAIR_GAP if col % 2 else BETWEEN_PAIR_GAP)
    last = int(p.year.max())
    for i, code in enumerate(countries):
        row, pair = i // PAIRS_PER_ROW + 1, i % PAIRS_PER_ROW
        name = country_title(code)
        fig.add_annotation(text=f"<b>{name}</b>", x=0.04, y=0.94, xref="x domain", yref="y domain", xanchor="left", yanchor="top",
                           showarrow=False, font=LABEL_FONT, bgcolor="rgba(255,255,255,0.7)", row=row, col=2 * pair + 1)
        for order, label in ORDERS.items():
            col = 2 * pair + order
            for group, (lo, _, color) in GROUPS.items():
                s = p[(p.code == code) & (p.order == order) & (p.group == group)].sort_values("year")
                if lo < MIN_AGE[order]:
                    continue
                s = s.set_index("year").reindex(range(FIRST_YEAR, last + 1))
                fig.add_scatter(x=s.index, y=s.rate, mode="lines", line=dict(width=1.6, color=color), name=group, legendgroup=group,
                                showlegend=False, hovertemplate=f"{group}: %{{y:.1%}}<extra></extra>", row=row, col=col)
            fig.add_vline(x=2010, line=dict(color="#999", width=1, dash="dot"), row=row, col=col)
            lowest = i + PAIRS_PER_ROW >= len(countries)
            fig.update_xaxes(range=[FIRST_YEAR, last + 1], tickvals=[1990, 2000, 2010, 2020], ticktext=["'90", "'00", "'10", "'20"],
                             tickfont=dict(size=10), showticklabels=lowest, unifiedhovertitle=dict(text=f"<b>{name}</b>, {label}, %{{x}}"),
                             row=row, col=col)
            fig.update_yaxes(range=list(RATE_RANGE), dtick=0.1, tickformat=".0%", showticklabels=col == 1, row=row, col=col)
    for i in range(len(countries), nrows * PAIRS_PER_ROW):
        for col in (2 * (i % PAIRS_PER_ROW) + 1, 2 * (i % PAIRS_PER_ROW) + 2):
            fig.update_xaxes(visible=False, row=nrows, col=col)
            fig.update_yaxes(visible=False, row=nrows, col=col)
    for group, (_, _, color) in GROUPS.items():
        fig.add_scatter(x=[None], y=[None], mode="lines", line=dict(width=3, color=color), name=group, legendgroup=group, row=1, col=1)
    height = ROW_HEIGHT * nrows + 140
    fig.update_layout(template="plotly_white", height=height, hovermode="x unified", margin=dict(t=110, l=50, r=20, b=40),
                      title=dict(text="First and second birth conditional ASFRs by age group", y=1, yref="container", yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=1 - 48 / height, yanchor="top"))
    return fig


def change_facet(p, countries):
    """First births only, one panel per country, from 2010, as a ratio to the 2009-2011 mean on a log axis."""
    nrows = -(-len(countries) // CHANGE_PER_ROW)
    fig = make_subplots(rows=nrows, cols=CHANGE_PER_ROW, horizontal_spacing=0.02, vertical_spacing=0.035,
                        subplot_titles=[f"<b>{country_title(c)}</b>" for c in countries])
    fig.update_annotations(font=LABEL_FONT)
    last = int(p.year.max())
    ticks = list(range(2010, last + 1, 5))
    for i, code in enumerate(countries):
        row, col = i // CHANGE_PER_ROW + 1, i % CHANGE_PER_ROW + 1
        name = country_title(code)
        for group, (_, _, color) in GROUPS.items():
            s = p[(p.code == code) & (p.order == 1) & (p.group == group)].set_index("year").reindex(range(CHANGE_FIRST_YEAR, last + 1))
            fig.add_scatter(x=s.index, y=s.ratio, customdata=s.ratio - 1, mode="lines", line=dict(width=1.6, color=color),
                            name=group, legendgroup=group, showlegend=False, hovertemplate=f"{group}: %{{customdata:+.0%}}<extra></extra>",
                            row=row, col=col)
        fig.update_xaxes(range=[CHANGE_FIRST_YEAR, last + 1], tickvals=ticks, ticktext=[f"'{t % 100:02d}" for t in ticks],
                         tickfont=dict(size=10), showticklabels=i + CHANGE_PER_ROW >= len(countries),
                         unifiedhovertitle=dict(text=f"<b>{name}</b>, %{{x}}"), row=row, col=col)
        fig.update_yaxes(type="log", range=[math.log10(v) for v in CHANGE_RANGE], tickvals=CHANGE_TICKS,
                         ticktext=[f"{v - 1:+.0%}" if v != 1 else "0%" for v in CHANGE_TICKS], showticklabels=col == 1, row=row, col=col)
    for i in range(len(countries), nrows * CHANGE_PER_ROW):
        fig.update_xaxes(visible=False, row=nrows, col=i % CHANGE_PER_ROW + 1)
        fig.update_yaxes(visible=False, row=nrows, col=i % CHANGE_PER_ROW + 1)
    for group, (_, _, color) in GROUPS.items():
        fig.add_scatter(x=[None], y=[None], mode="lines", line=dict(width=3, color=color), name=group, legendgroup=group, row=1, col=1)
    height = 170 * nrows + 130
    fig.update_layout(template="plotly_white", height=height, hovermode="x unified", margin=dict(t=110, l=50, r=20, b=40),
                      title=dict(text=f"Change in first-birth conditional ASFR since {BASELINE[0]}–{BASELINE[1]} by age group (log scale)",
                                 y=1, yref="container", yanchor="top", pad=dict(t=14)),
                      legend=dict(orientation="h", x=0, xanchor="left", yref="container", y=1 - 48 / height, yanchor="top"))
    return fig


if __name__ == "__main__":
    countries = [c for codes in COUNTRY_REGIONS.values() for c in codes]
    p = pooled()
    p = p[p.code.isin(countries) & (p.year >= FIRST_YEAR)]
    p.round(5).sort_values(["code", "order", "group", "year"]).to_csv(OUT / "cond_asfr_by_year.csv", index=False)
    for fig, name in ((facet(p, countries), "cond_asfr_by_year"), (change_facet(p, countries), "cond_asfr_by_year_change")):
        write_html(fig, OUT / f"{name}.html", height=f"{fig.layout.height}px")
