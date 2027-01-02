"""Germany: share of people aged 25-49 in a couple, living alone and in a couple with children, by education and sex, EU-LFS 2006-2025.

Couple A_CPL, alone A1_NCH (one adult without resident children), couple with children A_CPL_CH, over TOTAL. 25-49 is the narrowest band published.
Eurostat flags a break in 2006, 2010, 2012, 2014, 2020 and 2021. Lines are cut at 2020 (Microcensus redesign, then the 2021 EU-LFS one).
The 2011 and 2022 censuses (ergebnisse.zensus2022.de) aren't used: Destatis says their education variables can't be compared.

Input (not tracked in git), downloaded on first run: data/eurostat/lfst_hhinded_germany.json
Outputs: analysis/eurostat/outputs/living_arrangements_by_education_germany.csv, _{couple,alone,couple_child,share}.html; prints the docs' table.
"""

import itertools
import json
import sys

import pandas as pd
import requests
from plotly.subplots import make_subplots

from _common import DATA, OUTDIR
from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID
from common.plotting import write_html
from common.smooth import trend_traces

NAME = "living_arrangements_by_education_germany"
URL = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfst_hhinded?format=JSON&lang=EN&geo=DE&age=Y25-49&sex=F&sex=M"
       "&phhcomp=TOTAL&phhcomp=A_CPL&phhcomp=A1_NCH&phhcomp=A_CPL_CH&phhcomp=A1_CH")
EDU = {"ED0-2": ("Below upper secondary", EDU_LOW), "ED3_4": ("Upper secondary", EDU_LOWER_MID), "ED5-8": ("Tertiary", EDU_HIGH)}
SEX = {"F": "Women", "M": "Men"}
MEASURES = {"couple": ("A_CPL", "Living in a couple"), "alone": ("A1_NCH", "Living alone"), "couple_child": ("A_CPL_CH", "Living in a couple with children")}
BREAKS = [2020]
BASE, LATEST = (2009, 2011), (2023, 2025)


def load():
    path = DATA / "lfst_hhinded_germany.json"
    if not path.exists():
        r = requests.get(URL, timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
    j = json.loads(path.read_text("utf-8"))
    x = pd.DataFrame(itertools.product(*[list(j["dimension"][d]["category"]["index"]) for d in j["id"]]), columns=j["id"])
    x["v"] = [j["value"].get(str(i)) for i in range(len(x))]
    p = x.assign(year=x.time.astype(int)).pivot_table(index=["sex", "isced11", "year"], columns="phhcomp", values="v")
    d = pd.DataFrame({m: 100 * p[c] / p.TOTAL for m, (c, _) in MEASURES.items()}).assign(people=p.TOTAL)
    known = d.people[d.index.get_level_values(1).isin(EDU)].groupby(["sex", "year"]).sum()
    d["share"] = [100 * n / known[(s, y)] for (s, _, y), n in d.people.items()]
    print("education known:", (known / d.people.xs("TOTAL", level="isced11")).min().round(4), "| lone parents, women:",
          (100 * p.A1_CH / p.TOTAL).loc["F"].unstack("year")[[2010, 2025]].round(0).to_dict("index"))
    return d.reset_index()


def chart(d, m, title):
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=list(SEX.values()))
    for c, (s, x) in enumerate(SEX.items(), 1):
        for e, (label, color) in EDU.items():
            g = d[(d.sex == s) & (d.isced11 == e)]
            for t in trend_traces(g.year, g[m], name=label, color=color, showlegend=c == 1, breaks=BREAKS,
                                  hovertemplate=f"{x}, {label.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"):
                fig.add_trace(t, row=1, col=c)
    fig.update_xaxes(dtick=5, tick0=2010, range=[2005, 2026])
    fig.update_yaxes(range=[0, 1.1 * d[d.isced11.isin(EDU)][m].max()], ticksuffix="%")
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01), height=440, margin=dict(t=80, l=50, r=15, b=70),
                      legend=dict(orientation="h", x=0, y=-0.12), hovermode="closest")
    write_html(fig, OUTDIR / f"{NAME}_{m}.html")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    d.round(2).to_csv(OUTDIR / f"{NAME}.csv", index=False)
    for m, (_, title) in MEASURES.items():
        chart(d, m, f"{title}, Germany, ages 25–49")
    chart(d, "share", "Share at each level of education, Germany, ages 25–49")
    i = d.set_index(["sex", "isced11", "year"])
    mean = lambda m, s, e, p: i.loc[(s, e)].loc[p[0]:p[1], m].mean()
    print("| Group | Education | " + " | ".join(f"{t.removeprefix('Living ').capitalize()}, 2009–11 | 2023–25" for _, t in MEASURES.values())
          + " | Share of group, 2009–11 | 2023–25 |\n|---|---|" + "--:|" * 8)
    for s, e in itertools.product(SEX, EDU):
        print(f"| {SEX[s]} | {EDU[e][0]} | " + " | ".join(f"{mean(m, s, e, p):.0f}%" for m in [*MEASURES, "share"] for p in (BASE, LATEST)) + " |")
    for s, e, m in itertools.product(SEX, [*EDU, "TOTAL"], MEASURES):
        v = i.loc[(s, e)][m]
        print(s, e, m, f"2009-11 to 2023-25 {mean(m, s, e, LATEST) - mean(m, s, e, BASE):+.1f}; to 2017-19 {mean(m, s, e, (2017, 2019)) - mean(m, s, e, BASE):+.1f};"
              f" 2019-20 {v[2020] - v[2019]:+.1f}; 2020-21 {v[2021] - v[2020]:+.1f}")


if __name__ == "__main__":
    main()
