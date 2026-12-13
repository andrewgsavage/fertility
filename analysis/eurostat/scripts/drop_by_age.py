"""Change in TFR by age of mother since 2010, every country with single-year rates where it fell.

Countries: those of country_timelines (smartphone_milestones.load_asfr). Source per country, the same for
every age: Eurostat demo_frate; HFD asfrRR for its HFD_CODES, with England & Wales in place of the UK. Australia and New Zealand
(Human Fertility Collection) and Uruguay are left out: their rates by single year of age end before 2019 or
cover only some ages.

A country is included if TFR (sum of rates at 15-49) fell by more than 0.1 between 2010 and its
latest year from 2021 on. The same split is made for 2010-2019.

Outputs (analysis/eurostat/outputs/): drop_by_age.csv (country, period, start, end, TFR at each end, change by
age group), drop_by_age.html (one stacked bar per country, share of the fall by age).
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from common.hfd import age_to_int, read_hfd
from common.plot_colors import age_color
from common.paths import data_dir, outputs_dir
from common.plotting import write_html
from smartphone_milestones import COUNTRIES, HFD_CODES, NAMES

OUT = outputs_dir("eurostat")
GROUPS = [("Under 20", 15, 19), ("20–24", 20, 24), ("25–29", 25, 29), ("30–34", 30, 34), ("35+", 35, 49)]
COLORS = {g: age_color(g) for g in ("Under 20", "20–24", "25–29", "30–34", "35+")}
START, MIN_END, MIN_FALL = 2010, 2021, 0.1
LABEL = {"GBR": "England & Wales"}


def rates():
    """iso -> DataFrame year x age (15-49) of ASFR; only years with all ages to 44."""
    e = pd.read_csv(data_dir("eurostat") / "demo_frate.csv", usecols=["age", "geo", "TIME_PERIOD", "OBS_VALUE"])
    iso = {v[0]: k for k, v in COUNTRIES.items()}
    e = e[e.geo.isin(NAMES) & e.age.str.fullmatch(r"Y\d+")]
    e = e.assign(iso=e.geo.map(NAMES).map(iso), a=e.age.str[1:].astype(int))
    h = read_hfd("asfrRR.txt", ["code", "year", "age", "asfr"], na_values=".")
    h["age"] = age_to_int(h["age"])
    out = {}
    for c in COUNTRIES:
        if c in HFD_CODES:
            x = h[h.code == ("GBRTENW" if c == "GBR" else HFD_CODES[c])]
            t = x.pivot(index="year", columns="age", values="asfr")
        else:
            x = e[(e.iso == c) & e.a.between(15, 49)]
            if x.empty:
                continue
            t = x.pivot_table(index="TIME_PERIOD", columns="a", values="OBS_VALUE")
        t = t.reindex(columns=range(15, 50)).astype(float)
        out[c] = t[t.loc[:, 15:44].notna().all(axis=1)].fillna(0)
    return out


def split(t, start, end):
    d = t.loc[end] - t.loc[start]
    return {g: d.loc[lo:hi].sum() for g, lo, hi in GROUPS}


def table():
    rows = []
    for c, t in rates().items():
        if START not in t.index or t.index.max() < MIN_END:
            continue
        for period, end in (("latest", int(t.index.max())), ("2019", 2019)):
            if end not in t.index:
                continue
            s = split(t, START, end)
            rows.append(dict(iso=c, country=LABEL.get(c, COUNTRIES[c][0]), region=COUNTRIES[c][1], period=period, start=START, end=end,
                             tfr_start=t.loc[START].sum(), tfr_end=t.loc[end].sum(), change=sum(s.values()), **s))
    return pd.DataFrame(rows)


def chart(d, file="drop_by_age.html"):
    d = d.assign(young=(d["Under 20"] + d["20–24"]) / d.change).sort_values("young")
    lab = [f"{c} ({s}–{str(e)[2:]}, {x:+.2f})" for c, s, e, x in zip(d.country, d.start, d.end, d.change)]
    fig = go.Figure()
    for g, *_ in GROUPS:
        fig.add_bar(y=lab, x=100 * d[g] / d.change, name=g, orientation="h", marker_color=COLORS[g], customdata=d[g],
                    hovertemplate="%{y}<br>" + g + ": %{x:.0f}% of the fall (%{customdata:+.3f})<extra></extra>")
    fig.update_layout(template="plotly_white", barmode="relative", title="Share of the fall in TFR by age of mother",
                      legend=dict(orientation="h", x=0, y=1.0, yanchor="bottom", traceorder="normal", bgcolor="rgba(0,0,0,0)"),
                      margin=dict(t=90, l=10, r=20, b=50), height=180 + 22 * len(d))
    fig.update_yaxes(automargin=True, tickfont=dict(size=11))
    fig.update_xaxes(title_text="Share of the fall (negative: births at that age rose)", ticksuffix="%", zeroline=True, zerolinecolor="#444")
    write_html(fig, OUT / file, height=f"{fig.layout.height}px")


def main():
    d = table()
    d.round(4).to_csv(OUT / "drop_by_age.csv", index=False)
    names = [g for g, *_ in GROUPS]
    for period, x in d.groupby("period"):
        f = x[x.change < -MIN_FALL]
        print(f"\n{period}: {len(f)} of {len(x)} fell by more than {MIN_FALL}; not: {sorted(set(x.country) - set(f.country))}")
        sh = 100 * f[names].div(f.change, axis=0)
        print(sh.describe(percentiles=[.25, .5, .75]).round(0).to_string())
        under, mid = f["Under 20"] + f["20–24"], f["25–29"] + f["30–34"]
        print("25-34 larger:", (mid < under).sum(), "| under 25 larger:", f.country[under < mid].tolist())
        print("under 25 share >50%:", f.country[100 * under / f.change > 50].tolist(), "median", np.median(100 * under / f.change).round(0), "25-34 median", np.median(100 * mid / f.change).round(0))
        print("35+ rose:", (f["35+"] > 0).sum(), "offset share of under-35 fall median", np.median(-100 * f["35+"] / (under + mid)).round(0), "median 35+ change", f["35+"].median().round(3))
        print(f.assign(u=100 * under / f.change, m=100 * mid / f.change).sort_values("u")[["country", "region", "end", "tfr_start", "tfr_end", "change", "u", "m"]].round(2).to_string())
    chart(d[(d.period == "latest") & (d.change < -MIN_FALL)])


if __name__ == "__main__":
    main()
