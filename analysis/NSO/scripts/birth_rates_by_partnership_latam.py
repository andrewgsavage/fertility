"""Births per 1,000 women with and without a partner at home, by age, Mexico and Colombia, and the change split into
fewer couples, births per woman in a couple and births per woman with no partner.

births = all births by age (births_by_order_download.py), with births to mothers of unstated age spread over the ages
  (under 1% in Mexico in 2010, over 8% in 2024) and Mexico's raised for late registration (completion() in
  births_by_order_rates.py), times the share with each status at that age (births_by_partnership_latam.py).
women  = UN WPP 2024 women by age x survey share by status (women_by_partnership_latam.csv).
The split is that of analysis/HFD/scripts/couples_vs_births_per_couple.py, on 5-year age groups.

    pixi run python analysis/NSO/scripts/birth_rates_by_partnership_latam.py

Writes to analysis/NSO/outputs/: birth_rates_by_partnership_latam.{csv,html}, women_no_partner_share_latam.html and
birth_rates_by_partnership_latam_split.csv.
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).parent))
from births_by_order_rates import completion, women, wpp_tfr  # noqa: E402
from common.paths import intermediate_dir, outputs_dir  # noqa: E402
from common.plot_colors import age_color  # noqa: E402
from common.plotting import write_html, y_limits_switch  # noqa: E402
from common.smooth import mark_change, trend_traces  # noqa: E402

OUT = outputs_dir("NSO")
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44"]
COUNTRIES = {"Mexico": "MEX", "Colombia": "COL"}
BREAKS = {"Mexico": (), "Colombia": (2022,)}  # Colombia's survey was redesigned in 2021-22
MISRECORDED = {"Mexico": (2009,), "Colombia": ()}  # a spike in births to single mothers and in status not stated
BASE, END = 2010, 2024


def births():
    """All births by 5-year age group: births with no age stated spread over the ages, and Mexico's raised for
    births still to be registered."""
    out = []
    for c, iso in COUNTRIES.items():
        b = pd.read_csv(intermediate_dir("NSO") / f"births_by_order_{iso.lower()}.csv")
        b = b.groupby(["year", "age"], as_index=False).births.sum()
        total = b.groupby("year").births.sum() * completion(iso.lower())
        b = b[b.age >= 0]
        b["births"] = b.births / b.groupby("year").births.transform("sum") * b.year.map(total)
        b["age"] = b.age.map({a: band for band in AGES for a in range(int(band[:2]), int(band[3:]) + 1)})
        out.append(b.dropna().groupby(["year", "age"], as_index=False).births.sum().assign(country=c))
    return pd.concat(out)


def rates():
    b = pd.read_csv(OUT / "births_by_partnership_latam.csv").pivot_table(
        index=["country", "year", "age"], columns="status", values="births", aggfunc="sum").fillna(0)
    none = (b["no partner"] / b[["no partner", "cohabiting", "married"]].sum(axis=1)).rename("none").reset_index()
    b = none.merge(births(), on=["country", "year", "age"])
    w = pd.read_csv(OUT / "women_by_partnership_latam.csv")
    w = w[w.status == "no partner"][["country", "year", "age", "share"]]
    d = b.merge(w, on=["country", "year", "age"])
    pop = []
    for c, iso in COUNTRIES.items():
        p = women(iso).reset_index()
        p["age"] = p.AgeGrpStart.map({a: band for band in AGES for a in range(int(band[:2]), int(band[3:]) + 1)})
        pop.append(p.dropna().groupby(["Time", "age"]).PopFemale.sum().rename("women").reset_index()
                   .rename(columns={"Time": "year"}).assign(country=c))
    d = d.merge(pd.concat(pop), on=["country", "year", "age"])
    d["rate"] = 1000 * d.births / d.women
    d["couple"] = 1000 * d.births * (1 - d.none) / (d.women * (1 - d.share))
    d["single"] = 1000 * d.births * d.none / (d.women * d.share)
    return d


def split(d):
    rows = []
    for (c, a), g in d.groupby(["country", "age"]):
        b, e = (g.set_index("year").loc[y] for y in (BASE, END))
        k = ((1 - b.share) + (1 - e.share)) / 2
        rows.append({"country": c, "age": a, "base": b.rate, "end": e.rate,
                     "fewer couples": (b.share - e.share) * ((b.couple + e.couple) - (b.single + e.single)) / 2,
                     "per woman in a couple": k * (e.couple - b.couple),
                     "per woman with no partner": (1 - k) * (e.single - b.single)})
    s = pd.DataFrame(rows)
    parts = list(s.columns[4:])
    if (s[parts].sum(axis=1) - (s.end - s.base)).abs().max() > 1e-6:
        raise ValueError("parts don't add up")
    t = s.groupby("country")[["base", "end", *parts]].sum().reset_index().assign(age="15–44")
    s = pd.concat([s, t], ignore_index=True)
    for p in parts:  # % of the base-year rate: of the age group, or for 15-44 of the sum over ages (the TFR)
        s[p + ", %"] = 100 * s[p] / s.base
    return s


def style(fig, title, height):
    mark_change(fig, 2019.5, "Phone<br>interviews")
    fig.update_xaxes(showgrid=False, ticks="outside", range=[2004.5, 2024.8], dtick=5, tick0=2005)
    fig.update_yaxes(gridcolor="#e5e5e5", zeroline=False, rangemode="tozero")
    fig.update_layout(title=dict(text=title, x=0, xref="paper", y=0.975, yref="container", yanchor="top", font_size=16),
                      template="plotly_white", height=height, margin=dict(l=60, r=15, t=130, b=70),
                      legend=dict(title="Age", orientation="h", x=0.5, xanchor="center", y=-0.07, yanchor="top"))


def add(fig, d, col, row, unit, first):
    for j, c in enumerate(COUNTRIES):
        for a in AGES:
            x = d[(d.country == c) & (d.age == a)]
            hover = f"{c}, {a}, %{{x}}: %{{y:.1f}}{unit}<extra></extra>"
            odd = x.year.isin(MISRECORDED[c]) & (col == "single")  # shown as dots, left out of the fit
            fig.add_traces(trend_traces(x.year[~odd], x[col][~odd], name=a, color=age_color(a),
                                        showlegend=first and j == 0, breaks=BREAKS[c], hovertemplate=hover),
                           rows=row, cols=j + 1)
            if odd.any():
                fig.add_trace(go.Scatter(x=x.year[odd], y=x[col][odd], mode="markers", name=a, legendgroup=a,
                                         showlegend=False, marker=dict(size=5, color=age_color(a), opacity=0.4),
                                         hovertemplate=hover), row=row, col=j + 1)


def rate_chart(d):
    fig = make_subplots(rows=2, cols=2, vertical_spacing=0.1, horizontal_spacing=0.08,
                        subplot_titles=[f"{c}: {s}" for s in ("living with a partner", "no partner at home") for c in COUNTRIES])
    for r, col in enumerate(("couple", "single")):
        add(fig, d, col, r + 1, " per 1,000", r == 0)
    style(fig, "Births per 1,000 women, by age", 780)
    # The lines run along the bottom of these panels, so the label goes at the top.
    fig.for_each_annotation(lambda a: a.update(y=1, yanchor="top"), selector=dict(text="Phone<br>interviews"))
    fig.update_layout(margin_t=90)
    for r, col in enumerate(("couple", "single")):
        fig.update_yaxes(range=[0, 1.05 * d[col].max()], row=r + 1)
    fig.update_yaxes(title_text="Births per 1,000 women", col=1)
    write_html(fig, OUT / "birth_rates_by_partnership_latam.html", height="780px")


def women_chart(d):
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.08, subplot_titles=list(COUNTRIES))
    add(fig, d.assign(pct=100 * d.share), "pct", 1, "%", True)
    style(fig, "Women with no partner at home, by age", 540)
    fig.update_layout(legend_y=-0.1)
    fig.update_yaxes(title_text="% of women", col=1)
    y_limits_switch(fig, y=1.08)
    write_html(fig, OUT / "women_no_partner_share_latam.html", height="540px")


def main():
    d = rates().sort_values(["country", "age", "year"])
    d.round(4).to_csv(OUT / "birth_rates_by_partnership_latam.csv", index=False)
    rate_chart(d)
    women_chart(d)
    s = split(d)
    s.round(2).to_csv(OUT / "birth_rates_by_partnership_latam_split.csv", index=False)
    for v in ("share", "couple", "single"):
        x = d.pivot_table(index=["country", "age"], columns="year", values=v)
        print(v, "\n", (x * (100 if v == "share" else 1)).round(1).to_string())
    print(s.round(1).to_string())
    for c, iso in COUNTRIES.items():
        t = d[d.country == c].groupby("year").rate.sum() * 5 / 1000
        print(c, "TFR 15-44 / UN:", (t / wpp_tfr(iso).reindex(t.index)).round(2).to_dict(), "| 2010, 2024:", t[BASE].round(2), t[END].round(2))


if __name__ == "__main__":
    main()
