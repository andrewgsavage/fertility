"""Canada: minutes a day alone and with friends, by age and whether living with a partner.

General Social Survey (Time Use) 2010 and 2015 (cycles 24, 29) and Time Use Survey 2022 public-use files. The files' own totals
of time alone can't be compared: 2010's leave out sleep and personal care, 2015's and 2022's include them. Minutes are added up
here from the diary episodes, leaving out sleep, rest and personal care in every year. Rest goes too because 2015 codes it with
sleep. Friends are friends from outside the household, during any activity. The friend minutes are checked against the main files.

Inputs: data_dir("statcan")/timeuse<year>/x, from the zips at https://www150.statcan.gc.ca/n1/pub/45-25-0001/index-eng.htm
(episode files cut to the columns before the bootstrap weights)
Outputs: research/data/timeuse_canada_alone.csv, analysis/SURVEYS/outputs/canada_time_alone{,_shares}.html; prints the docs table.
"""

import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

# main file, its layout, episode file, episode columns (1-based), sleep/rest/personal care codes, paid work codes,
# number of samples averaged in each bootstrap weight
FILES = {
    2010: ("C24PUMFM.DAT", "C24_Main File_SPSS_PUMF.SPS", "C24EPISODE_withno_bootstrap.DAT",
           dict(id=(1, 5), act=(21, 25), dur=(42, 45), alone=(48, 48), friends=(57, 57)), lambda a: a.isin([400, 450, 460, 470, 480]), lambda a: a < 90, 25),
    2015: ("GSS29PUMFM.txt", "c29pumf_e.sps", "GSS29PUMFE.txt",
           dict(id=(1, 5), act=(22, 24), dur=(41, 44), alone=(48, 48), friends=(55, 55)), lambda a: a.isin([1, 2]), lambda a: a == 8, 1),
    2022: ("TU_ET_2022_Main-Principal_PUMF.txt", "TU_ET_2022_Main_i.sps", "TU_ET_2022_Episode_PUMF.txt",
           dict(id=(1, 6), act=(52, 55), dur=(25, 28), alone=(60, 60), friends=(67, 67)),
           lambda a: a.between(101, 109) | a.isin([126, 129, 130, 199]), lambda a: a.between(500, 599), 1),
}
AGES = {1: "15–24", 2: "25–34", 3: "35–44"}
GROUPS = {"none": "No partner at home", "partner": "Living with a partner"}


def columns(path, spec):
    lines = open(path, encoding="latin-1").read().splitlines()
    return pd.DataFrame({k: pd.to_numeric(pd.Series([x[a - 1:b] for x in lines]), errors="coerce") for k, (a, b) in spec.items()})


def load(year):
    main, layout, episodes, spec, personal, work, _ = FILES[year]
    src = data_dir("statcan") / f"timeuse{year}" / "x"
    pos = {}
    for line in open(src / layout, encoding="latin-1"):
        for m in re.finditer(r"(?:^|\s)/?(\w+)\s+(\d+)\s*-\s*(\d+)(?=\s|$)", line):
            pos.setdefault(m[1], (int(m[2]), int(m[3])))
    boot = [c for c in pos if c.startswith("WTBS")]
    age, idc = ("AGEGR5" if year == 2010 else "AGEGR10"), ("RECID" if year == 2010 else "PUMFID")
    partner, friend = ("MARSTAT" if year == 2010 else "PHSDFLG"), {2010: "DURSOC10", 2015: "DURS207", 2022: "DURS08"}[year]
    d = columns(src / main, {c: pos[c] for c in [idc, "WGHT_PER", age, partner, friend, *boot]}).set_index(idc)
    d["age"] = d[age].map({1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 3, 7: 3}) if year == 2010 else d[age]
    d["group"] = np.where(d[partner].isin([1, 2]) if year == 2010 else d[partner] == 1, "partner", "none")
    e = columns(src / episodes, spec)
    awake = ~personal(e.act)
    for name, keep in (("alone", awake & (e.alone == 1)), ("alone_not_working", awake & (e.alone == 1) & ~work(e.act)),
                       ("friends", awake & (e.friends == 1)), ("unknown", awake & ~e.alone.isin([1, 2])), ("awake", awake), ("work", work(e.act))):
        d[name] = e.dur[keep].groupby(e.id[keep]).sum().reindex(d.index).fillna(0)
    w = d.WGHT_PER / d.WGHT_PER.sum()
    print(year, len(d), {k: round((d[k] * w).sum()) for k in ("alone", "alone_not_working", "friends", friend, "unknown", "awake", "work")})
    return d, boot


def main():
    rows, data = [], {}
    for year in FILES:
        d, boot = load(year)
        data[year] = d[["WGHT_PER", "age", "group"]]
        for a, band in AGES.items():
            for group in ("all", *GROUPS):
                g = d[(d.age == a) & ((d.group == group) | (group == "all"))]
                if len(g) < 200:
                    continue
                w = g[["WGHT_PER", *boot]].to_numpy()
                for m in ("alone", "alone_not_working", "friends", "unknown"):
                    v = (g[m].to_numpy() @ w) / w.sum(axis=0)
                    rows.append(dict(survey="GSS Time Use", country="CAN", year=year, age=band, group=group, measure=m, unit="minutes a day",
                                     value=round(v[0], 1), se=round((FILES[year][6] * ((v[1:] - v[0]) ** 2).mean()) ** 0.5, 1), n=len(g)))
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "timeuse_canada_alone.csv", index=False, encoding="utf-8", lineterminator="\n")

    share = pd.DataFrame([dict(year=y, age=b, value=round(100 * g.WGHT_PER[g.group == "none"].sum() / g.WGHT_PER.sum(), 1))
                          for y, d in data.items() for a, b in AGES.items() for g in [d[d.age == a]]])
    fig = go.Figure([go.Scatter(x=g.year, y=g.value, name=b, mode="lines+markers", line=dict(color=c, width=2.5), marker=dict(size=7),
                                hovertemplate=b + ", %{x}: %{y:.0f}%<extra></extra>")
                     for (b, g), c in zip(share.groupby("age"), ("#7b3294", "#2a78d6", "#1b7837"))])
    fig.update_xaxes(range=[2008.5, 2023.5], tickvals=list(FILES))
    fig.update_yaxes(range=[0, 100], dtick=20, ticksuffix="%")
    fig.update_layout(template="plotly_white", title="Canada: people with no partner at home, by age", hovermode="closest", margin=dict(t=70, b=40, l=60, r=20))
    write_html(fig, outputs_dir("SURVEYS") / "canada_time_alone_shares.html")
    print(share.pivot(index="age", columns="year", values="value").to_string())

    panels = {"alone": "Alone", "alone_not_working": "Alone, not working", "friends": "With friends"}
    fig = make_subplots(3, 3, shared_yaxes=True, horizontal_spacing=0.04, vertical_spacing=0.09,
                        subplot_titles=[f"{m}, {b}" for m in panels.values() for b in AGES.values()])
    for i, m in enumerate(panels):
        for j, band in enumerate(AGES.values()):
            for group, color in (("none", "#2a78d6"), ("partner", "#eb6834")):
                g = t[(t.measure == m) & (t.age == band) & (t.group == group)]
                if len(g):
                    fig.add_trace(go.Scatter(x=g.year, y=g.value / 60, name=GROUPS[group], legendgroup=group, showlegend=i == 0 and j == 1,
                                             mode="lines+markers", line=dict(color=color, width=2.5), marker=dict(size=7),
                                             error_y=dict(type="data", array=1.96 * g.se / 60, width=0, thickness=1),
                                             hovertemplate=f"{GROUPS[group]}, {band}, " + "%{x}: %{y:.1f} hours<extra></extra>"), i + 1, j + 1)
        fig.update_yaxes(title_text="Hours a day", row=i + 1, col=1)
    fig.update_xaxes(range=[2008.5, 2023.5], tickvals=list(FILES))
    fig.update_yaxes(range=[0, 9], dtick=2)
    fig.update_layout(template="plotly_white", title="Canada: waking time alone and with friends", hovermode="closest",
                      margin=dict(t=90, b=70, l=60, r=20), legend=dict(orientation="h", x=0, y=-0.06, yanchor="top"))
    write_html(fig, outputs_dir("SURVEYS") / "canada_time_alone.html")

    print(t.assign(v=t.value.astype(str) + "±" + (1.96 * t.se).round().astype(int).astype(str)).pivot(index=["measure", "age", "group"], columns="year", values="v").to_string())
    print(t.pivot(index=["age", "group", "measure"], columns="year", values="n").to_string())


if __name__ == "__main__":
    main()
