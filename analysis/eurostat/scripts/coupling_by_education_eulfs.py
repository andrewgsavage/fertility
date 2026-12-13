"""Europe: share of 25-49s in a couple household, by education and sex, EU-LFS 2006-2025.

In a couple is Eurostat's household type A_CPL ("adult living in a couple": couples alone or with their children) over
all people in the group; couples sharing a home with parents or other adults count as "another type of household".
25-49 is the narrowest band published. Change is the mean of 2023-25 minus the mean of 2009-11; countries whose
share (either sex, all education) moves more than BREAK points between two years at 2009-25, Denmark and Sweden (breaks
of 15-25 points elsewhere in lfst_hhindws) and any with a missing group are left out.

Input (not tracked in git): data/eurostat/lfst_hhinded.csv, from
https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/lfst_hhinded/A.M+F.Y25-49.ED0-2+ED3_4+ED5-8+TOTAL.A_CPL+TOTAL.THS_PER.?format=SDMX-CSV&startPeriod=2006
Outputs: analysis/eurostat/outputs/coupling_by_education_eulfs.{html,csv}, coupling_by_education_eulfs_changes.csv
"""

import sys

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from _common import DATA, NAMES, OUTDIR
from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID
from common.plotting import write_html

EDU = {"ED0-2": ("Lower secondary or less", EDU_LOW), "ED3_4": ("Upper secondary", EDU_LOWER_MID),
       "ED5-8": ("Tertiary", EDU_HIGH)}
BREAK = 6
BASE, LATEST = (2009, 2011), (2023, 2025)


def load():
    d = pd.read_csv(DATA / "lfst_hhinded.csv", low_memory=False)
    d = d[d.age == "Y25-49"].pivot_table(index=["geo", "sex", "isced11", "TIME_PERIOD"], columns="phhcomp", values="OBS_VALUE").reset_index()
    d["share"] = 100 * d.A_CPL / d.TOTAL
    return d.rename(columns={"TIME_PERIOD": "year", "isced11": "edu"})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = load()
    t = d[(d.edu == "TOTAL") & d.year.between(BASE[0], LATEST[1])].pivot_table(index=["geo", "sex"], columns="year", values="share")
    jump = t.diff(axis=1).abs().max(axis=1).groupby("geo").max()
    c = d[d.edu.isin(EDU)].pivot_table(index=["geo", "sex", "edu"], columns="year", values="share")
    base = c[[y for y in range(BASE[0], BASE[1] + 1)]]
    late = c[[y for y in range(LATEST[0], LATEST[1] + 1)]]
    ch = pd.DataFrame({"base": base.mean(axis=1).where(base.notna().all(axis=1)), "latest": late.mean(axis=1).where(late.notna().all(axis=1))})
    ch["change"] = ch.latest - ch.base
    w = ch.change.unstack(["sex", "edu"])
    full = set(w.index[w.notna().all(axis=1)]) - {"EU27_2020"}
    keep = sorted(g for g in full if jump[g] <= BREAK and g not in ("DK", "SE") and g in NAMES)
    print("jumps", jump.round(1).sort_values().to_dict())
    print(len(keep), "kept:", keep, "| dropped", sorted(full - set(keep)))
    out = ch.loc[keep + ["EU27_2020"]].round(1).reset_index()
    out.to_csv(OUTDIR / "coupling_by_education_eulfs_changes.csv", index=False)
    k = w.loc[keep]
    s = pd.DataFrame({"mean": k.mean(), "fell": (k < 0).sum(), "EU27": w.loc["EU27_2020"]})
    print(s.round(1).to_string())
    for sex in "FM":
        gap = k[sex]["ED5-8"] - k[sex]["ED0-2"]
        gap2 = k[sex]["ED5-8"] - k[sex]["ED3_4"]
        e = w.loc["EU27_2020"][sex]
        print(sex, "gap change tertiary - low", round(gap.mean(), 1), "widened in", (gap > 0).sum(), "EU", round(e["ED5-8"] - e["ED0-2"], 1),
              "| - upper secondary", round(gap2.mean(), 1), (gap2 > 0).sum(), round(e["ED5-8"] - e["ED3_4"], 1))
    m = c.loc[keep].groupby(["sex", "edu"]).mean()
    eu = c.loc["EU27_2020"]
    pd.concat({"EU27": eu, "mean": m}).round(1).to_csv(OUTDIR / "coupling_by_education_eulfs.csv")
    print(eu[[2009, 2010, 2015, 2019, 2021, 2024, 2025]].round(1).to_string())
    pop = d[(d.geo == "EU27_2020") & d.year.isin([2010, 2024])].pivot_table(index=["sex", "edu"], columns="year", values="TOTAL")
    print((100 * pop.div(pop.xs("TOTAL", level="edu"), level="sex")).round(0).to_string())
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04, subplot_titles=["Women", "Men"])
    for j, sex in enumerate("FM"):
        for e, (label, color) in EDU.items():
            g = eu.loc[(sex, e)].dropna()
            fig.add_trace(go.Scatter(x=g.index, y=g, name=label, legendgroup=label, showlegend=j == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=6),
                                     hovertemplate=f"{['Women', 'Men'][j]}, {label.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=1, col=j + 1)
    fig.add_vline(x=2010, line=dict(color="#bbbbbb", width=1, dash="dash"))
    fig.update_xaxes(dtick=5)
    fig.update_yaxes(ticksuffix="%", rangemode="tozero")
    fig.update_layout(template="plotly_white", title=dict(text="EU27, ages 25–49: in a couple household, by education", x=0.01),
                      hovermode="closest", margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.12, x=0))
    write_html(fig, OUTDIR / "coupling_by_education_eulfs.html")


if __name__ == "__main__":
    main()
