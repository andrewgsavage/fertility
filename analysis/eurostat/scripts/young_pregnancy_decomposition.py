"""Births to young women split into fewer pregnancies and more abortions.

A known pregnancy here is a live birth or an induced abortion (miscarriages and
stillbirths aren't counted). For women in an age group:

    birth rate = pregnancy rate x (1 - abortion share)

where pregnancy rate = (births + abortions) / women and abortion share =
abortions / (births + abortions). The percentage change in the birth rate
between two years is split between the two factors in proportion to the log of
each factor's ratio (end / start), so the two parts add up to the total change.

Births and abortions by age: analysis/eurostat/outputs/abortion_by_age.csv (from
abortion_by_age.py). Women by age:
  England & Wales  ONS mid-year estimates, MYEB1 (data/ONS/mye_components)
  Scotland, Japan  HFD exposures (exposRR.txt)
  United States    HFD births and exposures for the national birth rate; the
                   abortion share comes from CDC's 43 reporting areas and is
                   assumed to hold nationally
  Other countries  Eurostat demo_pjan (women on 1 January), mean of 1 January
                   of the year and the next

Outputs:
  analysis/eurostat/outputs/young_pregnancy_rates.csv       country, year, age, women, births, abortions, rates
  analysis/eurostat/outputs/young_pregnancy_decomposition.csv  country, age, start, end, % split
  analysis/eurostat/outputs/young_pregnancy_decomposition_<age>.html  bars per country
  analysis/eurostat/outputs/young_pregnancy_rates.html      rates over time, country dropdown
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.hfd import age_to_int, read_hfd
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUTDIR = outputs_dir("eurostat")
AGES = ["Under 20", "20–24", "25–29", "30–34"]
LO = {"Under 20": 15, "20–24": 20, "25–29": 25, "30–34": 30}
START = 2011  # first year of ONS's census-consistent mid-year series
MIN_END = 2019
EUROSTAT_GEO = {
    "Bulgaria": "BG", "Croatia": "HR", "Czechia": "CZ", "Estonia": "EE", "Finland": "FI",
    "France": "FR", "Germany": "DE", "Hungary": "HU", "Italy": "IT", "Lithuania": "LT",
    "Norway": "NO", "Portugal": "PT", "Romania": "RO", "Serbia": "RS", "Slovakia": "SK",
    "Slovenia": "SI", "Spain": "ES", "Sweden": "SE", "Switzerland": "CH", "Latvia": "LV",
    "Georgia": "GE", "Poland": "PL", "Iceland": "IS",
}
HFD_CODE = {"Scotland": "GBR_SCO", "Japan": "JPN", "United States (43 areas)": "USA"}


def group(age):
    for g in reversed(AGES):
        if age >= LO[g]:
            return g
    return None


def eurostat_women():
    p = pd.read_csv(data_dir("eurostat") / "demo_pjan_f.csv")
    p = p[p.age.str.fullmatch(r"Y\d+")]
    p["a"] = p.age.str[1:].astype(int)
    p = p[p.a.between(15, 34)]
    p["age"] = p.a.map(group)
    p = p.groupby(["geo", "TIME_PERIOD", "age"]).OBS_VALUE.sum().rename("jan").reset_index()
    nxt = p.assign(TIME_PERIOD=p.TIME_PERIOD - 1).rename(columns={"jan": "jan_next"})
    p = p.merge(nxt, on=["geo", "TIME_PERIOD", "age"], how="left")
    p["women"] = p[["jan", "jan_next"]].mean(axis=1)
    country = {v: k for k, v in EUROSTAT_GEO.items()}
    p["country"] = p.geo.map(country)
    return p.dropna(subset=["country"]).rename(columns={"TIME_PERIOD": "year"})[["country", "year", "age", "women"]]


def ons_women():
    x = pd.read_excel(data_dir("ONS") / "mye_components" / "myebtablesenglandwales20112025.xlsx",
                      sheet_name="MYEB1", header=1)
    x = x[(x.sex == "f") & x.age.between(15, 34)]
    cols = [c for c in x.columns if str(c).startswith("population_")]
    x = x.assign(age=x.age.map(group)).groupby("age")[cols].sum().T
    x.index = x.index.str[-4:].astype(int)
    x = x.stack().rename("women").reset_index().rename(columns={"level_0": "year"})
    return x.assign(country="England & Wales")


def hfd_women(codes):
    e = read_hfd("exposRR.txt", ["code", "year", "age", "women"])
    e["age"] = age_to_int(e.age)
    e = e[e.code.isin(codes) & e.age.between(15, 34)]
    e["age"] = e.age.map(group)
    e = e.groupby(["code", "year", "age"], as_index=False).women.sum()
    return e.assign(country=e.code.map({v: k for k, v in HFD_CODE.items()})).drop(columns="code")


def hfd_us_births():
    b = read_hfd("birthsRR.txt", ["code", "year", "age", "births"])
    b = b[b.code == "USA"]
    b["age"] = age_to_int(b.age)
    b = b[b.age <= 34]
    b["age"] = b.age.map(lambda a: group(max(a, 15)))
    return b.groupby(["year", "age"], as_index=False).births.sum()


def load():
    d = pd.read_csv(OUTDIR / "abortion_by_age.csv")
    d = d[d.age.isin(AGES)].astype({"births": float, "abortions": float})
    women = pd.concat([eurostat_women(), ons_women(),
                       hfd_women(["GBR_SCO", "JPN", "USA"])], ignore_index=True)
    d = d.merge(women, on=["country", "year", "age"])
    d["abortion_share"] = d.abortions / (d.abortions + d.births)
    # US: national birth rate (HFD), with the 43-area abortion share.
    us = d.country == "United States (43 areas)"
    nb = hfd_us_births().set_index(["year", "age"]).births
    d.loc[us, "births"] = [nb.get((y, a), np.nan) for y, a in zip(d.year[us], d.age[us])]
    d.loc[us, "abortions"] = d.births[us] * d.abortion_share[us] / (1 - d.abortion_share[us])
    d.loc[us, "country"] = "United States"
    d = d.dropna(subset=["births"])
    d["birth_rate"] = 1000 * d.births / d.women
    d["abortion_rate"] = 1000 * d.abortions / d.women
    d["pregnancy_rate"] = d.birth_rate + d.abortion_rate
    return d.sort_values(["country", "age", "year"])


def split(births, pregnancies, kept):
    """% change in the birth rate, and the parts from the pregnancy rate and from the share
    of pregnancies not ended by abortion. births = pregnancies x kept (all end/start ratios);
    each part gets the share of the total that its log ratio has of the log total."""
    total = 100 * (births - 1)
    lb = np.log(births)
    if abs(lb) < 1e-9:  # no change: fall back to each factor's own % change
        wp, wk = pregnancies - 1, kept - 1
        return dict(births_change=0.0, from_pregnancies=100 * wp, from_abortion=100 * wk)
    return dict(births_change=total, from_pregnancies=total * np.log(pregnancies) / lb,
                from_abortion=total * np.log(kept) / lb)


def decompose(d, start=START, min_end=MIN_END):
    rows = []
    for (c, a), x in d.groupby(["country", "age"]):
        x = x.set_index("year")
        starts = [y for y in x.index if start <= y <= start + 2]
        if not starts or x.index.max() < min_end:
            continue
        s, e = starts[0], x.index.max()
        p0, p1 = x.loc[s], x.loc[e]
        rows.append(dict(
            period=f"since {start}", country=c, age=a, start=s, end=e,
            birth_rate_start=p0.birth_rate, birth_rate_end=p1.birth_rate,
            pregnancy_rate_start=p0.pregnancy_rate, pregnancy_rate_end=p1.pregnancy_rate,
            abortion_share_start=100 * p0.abortion_share, abortion_share_end=100 * p1.abortion_share,
            **split(p1.birth_rate / p0.birth_rate, p1.pregnancy_rate / p0.pregnancy_rate,
                    (1 - p1.abortion_share) / (1 - p0.abortion_share)),
        ))
    return pd.DataFrame(rows)


PREG, ABORT = "#4c72b0", "#dd8452"


def plot_decomposition(t, age, suffix=""):
    t = t[t.age == age].sort_values("births_change", ascending=False)
    label = [f"{c} ({s}–{str(e)[2:]})" for c, s, e in zip(t.country, t.start, t.end)]
    fig = go.Figure()
    fig.add_bar(y=label, x=t.from_pregnancies, orientation="h", name="Pregnancy rate", marker_color=PREG,
                hovertemplate="%{y}: %{x:+.0f}%<extra>Pregnancy rate</extra>")
    fig.add_bar(y=label, x=t.from_abortion, orientation="h", name="Share not ended by abortion",
                marker_color=ABORT,
                hovertemplate="%{y}: %{x:+.0f}%<extra>Share not ended by abortion</extra>")
    fig.add_scatter(y=label, x=t.births_change, mode="markers", name="Birth rate (total)",
                    marker=dict(color="black", symbol="diamond", size=9),
                    hovertemplate="%{y}: %{x:+.0f}%<extra>Birth rate</extra>")
    fig.update_layout(
        template="plotly_white", barmode="relative",
        title=f"Change in birth rate at {age}, split by source",
        xaxis=dict(title="Change since start year", ticksuffix="%", zeroline=True, zerolinecolor="#444"),
        yaxis=dict(autorange="reversed"), legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom"),
        margin=dict(t=90, l=200, r=20, b=50), height=180 + 26 * len(t))
    write_html(fig, OUTDIR / f"young_pregnancy_decomposition_{LO[age]}{suffix}.html", height=f"{fig.layout.height}px")


def plot_rates(d):
    d = d[d.year >= 2000]
    countries = sorted(d.country.unique())
    first = "England & Wales"
    fig = make_subplots(rows=1, cols=3, shared_yaxes=False, horizontal_spacing=0.07,
                        subplot_titles=("Pregnancies per 1,000 women", "Births per 1,000 women",
                                        "Abortion share of pregnancies"))
    colors = dict(zip(AGES, ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4"]))
    owner = []
    for c in countries:
        x = d[d.country == c]
        for k, (col, fmt, scale) in enumerate([("pregnancy_rate", ".0f", 1), ("birth_rate", ".0f", 1),
                                              ("abortion_share", ".0%", 1)]):
            for a in AGES:
                s = x[x.age == a]
                fig.add_trace(go.Scatter(
                    x=s.year, y=s[col] * scale, mode="lines", name=a, legendgroup=a,
                    showlegend=(k == 0), line=dict(color=colors[a]), visible=(c == first),
                    hovertemplate=f"{c} {a} %{{x}}: %{{y:{fmt}}}<extra></extra>"), row=1, col=k + 1)
                owner.append(c)
    buttons = [dict(label=c, method="update", args=[{"visible": [o == c for o in owner]},
                                                     {"title.text": f"{c}: pregnancies, births and abortion share by age"}])
               for c in countries]
    fig.update_layout(
        template="plotly_white", title=f"{first}: pregnancies, births and abortion share by age",
        updatemenus=[dict(buttons=buttons, active=countries.index(first), x=1.0, xanchor="right",
                          y=1.12, yanchor="bottom")],
        legend=dict(orientation="h", x=0, y=-0.15), margin=dict(t=100, l=50, r=20, b=60))
    fig.update_yaxes(rangemode="tozero")
    fig.update_yaxes(tickformat=".0%", row=1, col=3)
    write_html(fig, OUTDIR / "young_pregnancy_rates.html")


def main():
    d = load()
    cols = ["country", "year", "age", "women", "births", "abortions", "birth_rate", "abortion_rate",
            "pregnancy_rate", "abortion_share"]
    d[cols].round(4).to_csv(OUTDIR / "young_pregnancy_rates.csv", index=False)
    t = decompose(d)
    t2019 = decompose(d, start=2019, min_end=2022)
    pd.concat([t, t2019]).round(2).to_csv(OUTDIR / "young_pregnancy_decomposition.csv", index=False)
    for a in AGES:
        plot_decomposition(t, a)
    plot_decomposition(t2019, "20–24", suffix="_since_2019")
    plot_rates(d)
    with pd.option_context("display.width", 200, "display.max_rows", 200):
        print(t.round(1).to_string())
        print(t2019[t2019.age == "20–24"].round(1).to_string())


if __name__ == "__main__":
    main()
