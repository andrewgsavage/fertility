"""Women married and women cohabiting by age (Denmark, Finland, Netherlands), and marriage rates by age (Finland,
Norway, England and Wales, Japan, South Korea).

The shares are unweighted means over single years of age, as in analysis/HFD/scripts/family_transition_boxes.py. The
marriage rates have different denominators (see DENOMINATOR), so each panel has its own y axis.

Inputs: analysis/NSO/outputs/coupling_nso.csv (coupling_nso.py), analysis/NSO/outputs/countries/{FIN,NOR,GBR,JPN,KOR}.csv
(country_data/*.py).
Outputs: analysis/NSO/outputs/married_cohabiting.{csv,html}, marriage_rates_by_age.{csv,html}
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html
from common.smooth import noise_ratio

OUT = outputs_dir("NSO")
BANDS = {"18–24": (18, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
COUPLE_COUNTRIES = ["Denmark", "Finland", "Netherlands"]
STATES = {"married": "Married", "cohabiting": "Cohabiting"}
RATE_COUNTRIES = {"FIN": "Finland", "NOR": "Norway", "GBR": "England and Wales", "JPN": "Japan", "KOR": "South Korea"}
DENOMINATOR = {"FIN": "never-married women", "NOR": "never-married women", "GBR": "unmarried women", "JPN": "women",
               "KOR": "women"}
RATE_AGES = ["20–24", "25–29", "30–34", "35–39"]
FIRST_YEAR = {"shares": 1995, "rates": 2000}


def shares():
    d = pd.read_csv(OUT / "coupling_nso.csv")
    d = d[d.country.isin(COUPLE_COUNTRIES) & (d.sex == "Women") & (d.year >= FIRST_YEAR["shares"])].copy()
    d["age"] = pd.to_numeric(d.age, errors="coerce")  # drops the bands
    d["married"] = d.share - d.cohab_share
    parts = []
    for band, (lo, hi) in BANDS.items():
        x = d[d.age.between(lo, hi)]
        if (x.groupby(["country", "year"]).age.nunique() != hi - lo + 1).any():
            raise ValueError(f"{band}: missing single ages")
        m = x.groupby(["country", "year"])[["married", "cohab_share"]].mean()
        parts.append(m.rename(columns={"cohab_share": "cohabiting"}).reset_index().assign(age=band))
    return pd.concat(parts)[["country", "age", "year", "married", "cohabiting"]]


def rates():
    parts = []
    for iso, name in RATE_COUNTRIES.items():
        d = pd.read_csv(OUT / "countries" / f"{iso}.csv")
        d = d[(d.indicator == "marriages") & d.group.isin(RATE_AGES) & (d.year >= FIRST_YEAR["rates"])]
        parts.append(d.assign(country=name, per=DENOMINATOR[iso])[["country", "per", "group", "year", "value"]])
    return pd.concat(parts).rename(columns={"group": "age", "value": "rate"})


def line(x, y, age, first, hover):
    return go.Scatter(x=x, y=y, mode="lines", name=age, legendgroup=age, showlegend=first,
                      line=dict(color=age_color(age), width=2.2), hovertemplate=hover)


def style(fig, title, height):
    fig.update_xaxes(showgrid=False, ticks="outside")
    fig.update_yaxes(gridcolor="#e5e5e5", zeroline=False)
    fig.update_layout(title=dict(text=title, x=0, xref="paper"), template="plotly_white", height=height,
                      margin=dict(l=60, r=15, t=90, b=60),
                      legend=dict(title="Age", orientation="h", x=0.5, xanchor="center", y=-0.08, yanchor="top"))


def shares_chart(d):
    fig = make_subplots(rows=2, cols=3, shared_xaxes=True, shared_yaxes="all", horizontal_spacing=0.03,
                        vertical_spacing=0.09, subplot_titles=[f"{c}: {s.lower()}" for s in STATES.values() for c in COUPLE_COUNTRIES])
    for i, state in enumerate(STATES):
        for j, c in enumerate(COUPLE_COUNTRIES):
            for age in BANDS:
                x = d[(d.country == c) & (d.age == age)].sort_values("year")
                fig.add_trace(line(x.year, x[state], age, i == j == 0,
                                   f"{c}, {age}, %{{x}}: %{{y:.1f}}% {state}<extra></extra>"), row=i + 1, col=j + 1)
        fig.update_yaxes(title_text="% of women", row=i + 1, col=1)
    fig.update_yaxes(rangemode="tozero")
    style(fig, "Women married and women cohabiting, by age", 640)
    write_html(fig, OUT / "married_cohabiting.html", height="640px")


def rates_chart(d):
    names = list(RATE_COUNTRIES.values())
    titles = [f"{n}<br><sup>per 1,000 {DENOMINATOR[i]}</sup>" for i, n in RATE_COUNTRIES.items()]
    fig = make_subplots(rows=2, cols=3, horizontal_spacing=0.07, vertical_spacing=0.16, subplot_titles=titles)
    for k, c in enumerate(names):
        for age in RATE_AGES:
            x = d[(d.country == c) & (d.age == age)].sort_values("year")
            fig.add_trace(line(x.year, x.rate, age, k == 0, f"{c}, {age}, %{{x}}: %{{y:.1f}} per 1,000<extra></extra>"),
                          row=k // 3 + 1, col=k % 3 + 1)
    fig.update_xaxes(range=[1999.5, d.year.max() + 0.5], dtick=5)
    fig.update_yaxes(rangemode="tozero")
    style(fig, "Marriage rates of women, by age", 660)
    write_html(fig, OUT / "marriage_rates_by_age.html", height="660px")


def change(d, value):
    """Mean of 2009-2011 and of the latest three years, and their ratio."""
    out = []
    for (c, a), x in d.groupby(["country", "age"], sort=False):
        x = x.sort_values("year")
        then, now = x[x.year.between(2009, 2011)][value].mean(), x[value].tail(3).mean()
        out.append((c, a, round(then, 1), round(now, 1), round(now / then, 2), int(x.year.max()),
                    round(noise_ratio(x.year, x[value]), 3)))
    return pd.DataFrame(out, columns=["country", "age", "2009-11", "latest 3", "ratio", "last year", "noise"])


def main():
    s, r = shares(), rates()
    s.round(2).to_csv(OUT / "married_cohabiting.csv", index=False, lineterminator="\n")
    r.to_csv(OUT / "marriage_rates_by_age.csv", index=False, lineterminator="\n")
    shares_chart(s)
    rates_chart(r)
    for state in STATES:
        t = change(s, state)
        print(state, t.to_string(), t.groupby("age").ratio.median().to_string(), sep="\n")
    print(change(r, "rate").to_string())


if __name__ == "__main__":
    main()
