"""Where people aged 25-39 live by education in countries without a national source here, from the Global Living Arrangements Database
(living_arrangements/glad_extract.py, run that first): with parents, alone or with a partner, and the share at each level.

GLAD's levels: censuses have less than primary, primary, secondary and university completed. Lower secondary counts as primary, and college or
technical courses without a degree as secondary. The EU Labour Force Survey has low, medium and high (ISCED 0-2, 3-4, 5-8).
GLAD's type 6x is "with children" and includes lone parents who live with their own parents; the index digits for father and mother find them.

Left out of the lines:
  South Africa        2007 and 2016 are surveys, 2011 a census: married or cohabiting falls from 44% to 32% of men aged 25-39 from 2011 to 2016
  Uruguay, Indonesia  a survey in 2006 and 2005, a census in 2011 and 2010: women with a degree living with parents fall 12 and 14 points in five years
  Cambodia 2013       a small survey between the 2008 and 2019 censuses
  before 2005         the 2000 Labour Force Survey samples are a quarter to an eighth of the later ones, and couples jump 7-17 points by 2005 in Hungary, Romania and Slovakia
  Belgium             neither with a partner, parents, alone: 16% to 23% of men from 2005 to 2010; couples are 13-17 points below the 2021 census at 25-29
  Fiji                the share with a degree goes from 4% to 24% in seven years
  Nigeria             small yearly surveys
  countries with under LINE_N people in any sex and education group at 25-34 in any year from 2005
  Ireland, United Kingdom, France, Spain, Italy and the Americas' countries with a national source are elsewhere on the page.

--check compares GLAD with living_arrangements_by_education.csv. Writes analysis/NSO/outputs/living_arrangements_by_education_glad.csv and
_{parents,alone,partner,share,one_year}.html, and prints the docs' tables.

Not usable for living with parents: US 2020 and Puerto Rico 2015 and 2020. Their sample sizes fit five-year ACS files, and people with a child in
the home almost never have a parent flagged (2-3% of them, 30-34% in the samples before); the parents seem to be counted as other relatives.
"""

import sys

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID
from common.plotting import write_html

OUT, NAME = outputs_dir("NSO"), "living_arrangements_by_education_glad"
EDU = {"1": "low", "2": "low", "3": "medium", "4": "high", "L": "low", "M": "medium", "H": "high"}
LEVELS = {"low": ("Below secondary", EDU_LOW), "medium": ("Secondary", EDU_LOWER_MID), "high": ("University or tertiary", EDU_HIGH)}
WITH = {"1": "alone", "2": "parents", "3": "parents", "4": "partner", "5": "partner"}
MEASURES = {"parents": "Living with parents", "alone": "Living alone", "partner": "Living with a partner", "share": "Share at each level of education"}
GROUPS = [(s, a) for a in ("25-34", "25-29", "30-34", "35-39") for s in ("Women", "Men")]
NAMES = {"Czech Republic": "Czechia", "Kyrgyz Republic": "Kyrgyzstan", "United States": "US"}
ELSEWHERE = ["US", "Puerto Rico", "Canada", "Mexico", "Colombia", "Ecuador", "Peru", "Brazil", "Spain", "France", "Italy", "Ireland", "United Kingdom"]
DROP = ["Belgium", "Fiji", "Nigeria"]
DROP_YEARS = [("South Africa", 2007), ("South Africa", 2016), ("Cambodia", 2013), ("Uruguay", 2006), ("Indonesia", 2005)]
MIN_N, LINE_N = 100, 250
BREAKS = {"Austria": 2014}  # the 2011 education classification counts five-year vocational diplomas as tertiary
dash = lambda a: a.replace("-", "–")


def load():
    d = pd.read_csv(data_dir("NSO") / "living_arrangements" / "glad" / "glad_25_39.csv", dtype={"lat": str, "lai": str, "edu": str})
    lai = d.lai.fillna("")
    d["where"] = d.lat.str[0].map(WITH).fillna("other")
    d.loc[(d.lat.str[0] == "6") & ((lai.str[2] == "1") | (lai.str[3] == "2")), "where"] = "parents"
    d = d.assign(edu=d.edu.map(EDU).fillna("unknown"), sex=d.sex.map({1: "Men", 2: "Women"}), country=d.country.replace(NAMES))
    d = pd.concat([d, d[d.age != "35-39"].assign(age="25-34")])
    keys = ["country", "source", "sex", "age", "year"]
    unknown = d.w.where(d.edu == "unknown", 0).groupby([d[k] for k in keys]).sum() / d.groupby(keys).w.sum() * 100
    d = d[d.edu != "unknown"]
    w = d.pivot_table(index=keys + ["edu"], columns="where", values="w", aggfunc="sum", fill_value=0)
    total = w.sum(axis=1)
    s = (100 * w.div(total, axis=0))[["partner", "parents", "alone", "other"]]
    s["share"] = 100 * total / total.groupby(keys).transform("sum")
    s["n"] = d.groupby(keys + ["edu"]).n.sum()
    return s.reset_index().merge(unknown.rename("unknown").reset_index(), on=keys)


def pick(s):
    """Countries for the lines (two or more years from 2005, the last in 2010 or later, LINE_N people in every group at 25-34) and for the single year."""
    s = s[~s.country.isin(ELSEWHERE + DROP) & (s.year >= 2005)]
    for c, y in DROP_YEARS:
        s = s[~((s.country == c) & (s.year == y))]
    least = s[s.age == "25-34"].groupby(["country", "source", "year"]).agg(n=("n", "min"), cells=("n", "size"))
    ok = least[(least.n >= MIN_N) & (least.cells == 6)].reset_index()
    print("dropped samples from 2005:", least[((least.n < MIN_N) | (least.cells < 6)) & (least.index.get_level_values("year") >= 2005)].n.to_dict())
    s = s.merge(ok[["country", "source", "year"]])
    years = {k: sorted(set(g.year)) for k, g in s.groupby(["country", "source"])}
    small = set(ok[(ok.year >= 2005) & (ok.n < LINE_N)].set_index(["country", "source"]).index)
    print("too small for lines:", sorted(small))
    lines = [k for k, y in years.items() if sum(v >= 2005 for v in y) >= 2 and y[-1] >= 2010 and k not in small]
    lines = [k for k in lines if k[1] == "IPUMS" and (k[0], "LFS") not in lines] + [k for k in lines if k[1] == "LFS"]
    one = {c: y[-1] for (c, src), y in years.items() if src == "IPUMS" and y[-1] >= 2005 and (c, "LFS") not in years}  # Europe is in the 2021 census charts
    return s, lines, one


def lines_chart(s, where, m):
    cols, rows = 4, -(-len(where) // 4)
    fig = make_subplots(rows=rows, cols=cols, subplot_titles=[c for c, _ in where], horizontal_spacing=0.045, vertical_spacing=55 / (230 * rows + 10))
    x = s.set_index(["country", "source", "edu", "sex", "age"]).sort_values("year")
    data = {g: [] for g in GROUPS}
    for g in GROUPS:
        for c, src in where:
            for e in LEVELS:
                v = x.loc[[(c, src, e, *g)]]
                v = v[v.n >= MIN_N]
                x_, y_ = v.year.tolist(), v[m].round(1).tolist()
                cut = BREAKS.get(c) and next((i for i, y in enumerate(x_) if y >= BREAKS[c]), None)
                if cut:
                    x_.insert(cut, BREAKS[c]), y_.insert(cut, None)
                data[g].append((x_, y_))
    i = 0
    for k, (c, _) in enumerate(where):
        for label, color in LEVELS.values():
            fig.add_trace(go.Scatter(x=data[GROUPS[0]][i][0], y=data[GROUPS[0]][i][1], name=label, legendgroup=label, showlegend=k == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=5),
                                     hovertemplate=f"{c}, {label.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=k // cols + 1, col=k % cols + 1)
            i += 1
    title = lambda sex, age: f"{MEASURES[m]}, {sex.lower()} aged {dash(age)}"
    top = 1.05 * max(v for g in GROUPS for _, y in data[g] for v in y if v is not None)
    axes = sorted({"yaxis" + t.yaxis[1:] for t in fig.data})
    buttons = [dict(label=f"{a} {dash(b)}", method="update", args=[{"x": [x for x, _ in data[(a, b)]], "y": [y for _, y in data[(a, b)]]},
                                                                   {"title.text": title(a, b)}]) for a, b in GROUPS]
    limits = [dict(label="Same y limits", method="relayout", args=[{f"{k}.range": [0, top] for k in axes}]),
              dict(label="Separate y limits", method="relayout", args=[{f"{k}.autorange": True for k in axes}])]
    height = 230 * rows + 150
    fig.update_yaxes(ticksuffix="%", range=[0, top], rangemode="tozero")
    fig.update_xaxes(range=[2003.5, 2020.5], tickvals=[2005, 2010, 2015], tickangle=0)
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title=dict(text=title(*GROUPS[0]), x=0.01, y=1 - 18 / height, yanchor="top"), height=height,
                      margin=dict(t=110, r=15, l=45, b=30), hovermode="closest", legend=dict(orientation="h", x=0.2, y=1 + 34 / (height - 140), yanchor="bottom"),
                      updatemenus=[dict(buttons=buttons, active=0, x=0, xanchor="left", y=1 + 30 / (height - 140), yanchor="bottom"),
                                   dict(type="buttons", direction="right", buttons=limits, active=0, x=1, xanchor="right", font_size=11,
                                        y=1 + 72 / (height - 140), yanchor="bottom")])
    write_html(fig, OUT / f"{NAME}_{m}.html")
    return height


def one_year_chart(s, one):
    x = s[(s.source == "IPUMS") & (s.age == "25-34")]
    x = x[x.year == x.country.map(one)].assign(label=lambda t: t.country + " " + t.year.astype(str))
    fig = make_subplots(cols=2, shared_yaxes=True, subplot_titles=["Women", "Men"], horizontal_spacing=0.03)
    order = {m: x[(x.sex == "Women") & (x.edu == "high")].sort_values(m).label.tolist() for m in MEASURES}
    for m in MEASURES:
        for j, sex in enumerate(("Women", "Men")):
            g = x[x.sex == sex]
            seg = g.groupby("label")[m].agg(["min", "max"])
            fig.add_trace(go.Scatter(x=[a for lo, hi in seg.to_numpy() for a in (lo, hi, None)], y=[c for c in seg.index for _ in range(3)], mode="lines",
                                     line=dict(color="#cccccc", width=2), hoverinfo="skip", showlegend=False, visible=m == "parents"), row=1, col=j + 1)
            for e, (label, color) in LEVELS.items():
                y = g[g.edu == e]
                fig.add_trace(go.Scatter(x=y[m].round(1), y=y.label, mode="markers", name=label, legendgroup=label, showlegend=j == 0, visible=m == "parents",
                                         marker=dict(color=color, size=8), hovertemplate=f"%{{y}}, {sex.lower()}, {label.lower()}: %{{x:.1f}}%<extra></extra>"),
                              row=1, col=j + 1)
    per, rows = 2 * (1 + len(LEVELS)), len(one)
    top = {m: min(100, x[m].max() * 1.05) for m in MEASURES}
    buttons = [dict(label=MEASURES[m], method="update", args=[{"visible": [i // per == k for i in range(per * len(MEASURES))]},
                                                              {"yaxis.categoryarray": order[m], "yaxis2.categoryarray": order[m], "xaxis.range": [0, top[m]],
                                                               "xaxis2.range": [0, top[m]], "title.text": f"{MEASURES[m]}, ages 25–34, latest year"}])
               for k, m in enumerate(MEASURES)]
    height = 23 * rows + 190
    fig.update_xaxes(ticksuffix="%", range=[0, top["parents"]])
    fig.update_yaxes(categoryorder="array", categoryarray=order["parents"], dtick=1, range=[-0.7, rows - 0.3])
    fig.update_annotations(font_size=13)
    fig.update_layout(template="plotly_white", title=dict(text=f"{MEASURES['parents']}, ages 25–34, latest year", x=0.01, y=1 - 18 / height, yanchor="top"),
                      height=height, margin=dict(t=150, l=150, r=15, b=40), hovermode="closest",
                      legend=dict(orientation="h", x=-0.3, y=1 + 30 / (height - 190), yanchor="bottom"),
                      updatemenus=[dict(buttons=buttons, active=0, x=-0.3, xanchor="left", y=1 + 62 / (height - 190), yanchor="bottom")])
    write_html(fig, OUT / f"{NAME}_one_year.html")
    return height


def tables(s, where, one):
    join = lambda g, m: " / ".join(f"{g.loc[e, m]:.0f}" for e in LEVELS)
    for sex in ("Women", "Men"):
        x = s[(s.sex == sex) & (s.age == "25-34")]
        print(f"\n**{sex} aged 25–34, by year**\n\n| Country | Year | With parents | Alone | With a partner | Share at each level |\n|---|--:|--:|--:|--:|--:|")
        for c, src in where:
            for y, g in x[(x.country == c) & (x.source == src) & (x.year >= 2005)].groupby("year"):
                g = g.set_index("edu")
                print(f"| {c} | {y} | " + " | ".join(join(g, m) for m in MEASURES) + " |")
        print(f"\n**{sex} aged 25–34, one year only**\n\n| Country | Year | With parents | Alone | With a partner | Share at each level |\n|---|--:|--:|--:|--:|--:|")
        for c in sorted(set(one) - {c for c, _ in where}):
            g = x[(x.country == c) & (x.source == "IPUMS") & (x.year == one[c])].set_index("edu")
            print(f"| {c} | {one[c]} | " + " | ".join(join(g, m) for m in MEASURES) + " |")


def check(s):
    o = pd.read_csv(OUT / "living_arrangements_by_education.csv")
    m = s.merge(o, on=["country", "sex", "age", "edu"], suffixes=("", "_own"))
    m = m[(m.age == "25-34") & ((m.year - m.year_own).abs() <= 1)]
    m = m.loc[(m.year - m.year_own).abs().groupby([m[k] for k in ("country", "source", "year", "sex", "edu")]).idxmin()]
    for v in ("partner", "parents", "alone", "share"):
        m["d_" + v] = m[v] - m[v + "_own"]
    print(m.groupby(["country", "source", "year"])[["d_partner", "d_parents", "d_alone", "d_share"]].agg(["min", "max"]).round(0).astype(int).to_string())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s = load()
    if "--check" in sys.argv:
        return check(s)
    s, where, one = pick(s)
    used = s[[(c, src) in where or one.get(c) == y and src == "IPUMS" for c, src, y in zip(s.country, s.source, s.year)]]
    used.round(2).to_csv(OUT / f"{NAME}.csv", index=False)
    print(len(where), where, "\n", len(one), one)
    print("heights", {m: lines_chart(s, where, m) for m in MEASURES}, one_year_chart(s, one))
    print("unknown education over 3%:", used[(used.unknown > 3) & (used.age == "25-34")].groupby(["country", "year"]).unknown.max().round(0).to_dict())
    tables(s, where, one)
    x = s[(s.age == "25-34") & (s.source == "IPUMS")]
    x = x[x.year == x.country.map(one)].pivot(index=["country", "sex"], columns="edu", values=["parents", "alone", "partner"])
    for m in ("parents", "alone", "partner"):
        gap = (x[m]["high"] - x[m]["low"]).unstack()
        print(m, "university minus below secondary: above 0 in", (gap > 0).sum().to_dict(), "of", len(gap), "median", gap.median().round(1).to_dict(), "\n", gap.round(0).T.to_string())


if __name__ == "__main__":
    main()
