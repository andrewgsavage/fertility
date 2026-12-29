"""Ideal number of children at ages 18-34 by country, 2012 and 2022, from the ISSP Family and Changing Gender Roles
cumulation (GESIS ZA8795, data_dir("SURVEYS")/issp/ZA8795_v1-0-0.dta.zip).

95% intervals use the effective sample size implied by the weights (Wilson for shares, Newcombe for their change).
The average gives each high-income country equal weight; its interval comes from the spread between countries.
Outputs: research/data/survey_issp_ideals.csv, analysis/SURVEYS/outputs/issp_ideals_change.html
"""

import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

NAMES = {36: "Australia", 40: "Austria", 100: "Bulgaria", 158: "Taiwan", 191: "Croatia", 203: "Czech Republic",
         208: "Denmark", 246: "Finland", 250: "France", 276: "Germany", 348: "Hungary", 352: "Iceland", 356: "India",
         376: "Israel", 392: "Japan", 440: "Lithuania", 528: "Netherlands", 578: "Norway", 608: "Philippines",
         616: "Poland", 643: "Russia", 703: "Slovakia", 705: "Slovenia", 710: "South Africa", 724: "Spain",
         752: "Sweden", 756: "Switzerland", 840: "United States"}
LOWER = ["India", "Philippines", "South Africa"]
T975 = 2.064  # t, 24 degrees of freedom (25 countries)
AVG = "<b>Average of 25</b>"


def estimate(g, measure):
    w = g.WEIGHT
    ne, z = w.sum() ** 2 / (w ** 2).sum(), 1.96
    if measure == "none":
        p = np.average(g.v29 == 0, weights=w)
        den, mid = 1 + z * z / ne, p + z * z / 2 / ne
        h = z * np.sqrt(p * (1 - p) / ne + z * z / 4 / ne ** 2)
        return 100 * p, 100 * max((mid - h) / den, 0), 100 * (mid + h) / den
    v = g.v29.clip(upper=7)
    m = np.average(v, weights=w)
    h = z * np.sqrt(np.average((v - m) ** 2, weights=w) / ne)
    return m, m - h, m + h


def main():
    with zipfile.ZipFile(data_dir("SURVEYS") / "issp" / "ZA8795_v1-0-0.dta.zip") as f, f.open("ZA8795_v1-0-0.dta") as s:
        d = pd.read_stata(s, convert_categoricals=False, columns=["year", "country", "v29", "SEX", "AGE", "WEIGHT"])
    d = d[d.year.isin([2012, 2022]) & d.AGE.between(18, 34) & (d.v29 >= 0) & d.country.isin(NAMES)]
    rows = [(NAMES[c], y, sex, m, len(g), *estimate(g, m))
            for sex, q in (("both", d), ("female", d[d.SEX == 2]), ("male", d[d.SEX == 1]))
            for (c, y), g in q.groupby(["country", "year"]) for m in ("none", "mean")]
    t = pd.DataFrame(rows, columns=["country", "year", "sex", "measure", "n", "value", "low", "high"])
    t.round(3).to_csv(REPO / "research/data/survey_issp_ideals.csv", index=False, lineterminator="\n")

    ch = {}
    for m in ("none", "mean"):
        p = t[(t.sex == "both") & (t.measure == m)].pivot(index="country", columns="year")
        a, b = (p.xs(y, axis=1, level=1) for y in (2012, 2022))
        c = pd.DataFrame({"d": b.value - a.value})
        c["lo"] = c.d - np.hypot(b.value - b.low, a.high - a.value)
        c["hi"] = c.d + np.hypot(b.high - b.value, a.value - a.low)
        ch[m] = c
        s = c.d.drop(LOWER)
        h = T975 * s.std() / len(s) ** 0.5
        ch[m, "avg"] = (s.mean(), s.mean() - h, s.mean() + h)
        print(m, len(s), np.round(ch[m, "avg"], 2))
    order = LOWER[::-1] + [AVG] + list(ch["none"].drop(LOWER).d.sort_values().index)
    fig = make_subplots(1, 2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=["Ideal is no children (percentage points)", "Mean ideal number of children"])
    for col, m in enumerate(("none", "mean"), 1):
        c = ch[m].reindex([o for o in order if o != AVG])
        avg = pd.DataFrame([ch[m, "avg"]], columns=["d", "lo", "hi"], index=[AVG])
        for q, color, symbol, size in ((c, "#2a78d6", "circle", 8), (avg, "#0b0b0b", "diamond", 12)):
            fig.add_trace(go.Scatter(
                x=q.d, y=q.index, mode="markers", showlegend=False, marker=dict(color=color, symbol=symbol, size=size),
                error_x=dict(type="data", symmetric=False, array=q.hi - q.d, arrayminus=q.d - q.lo, width=0, thickness=2.5),
                customdata=q[["lo", "hi"]],
                hovertemplate="%{y}: %{x:.2f} (%{customdata[0]:.2f} to %{customdata[1]:.2f})<extra></extra>"), 1, col)
        fig.add_vline(x=0, line=dict(color="#52514e", width=1), row=1, col=col)
    fig.update_yaxes(categoryorder="array", categoryarray=order, dtick=1, showgrid=False)
    fig.update_layout(template="plotly_white", title="Change in ideal family size, ages 18–34, 2012 to 2022",
                      margin=dict(t=90, b=40, l=120, r=20))
    write_html(fig, outputs_dir("SURVEYS") / "issp_ideals_change.html")

    v = t.set_index(["country", "sex", "measure", "year"]).value
    lines = ["| Country | None, women 2012 | None, women 2022 | None, all 2012 | None, all 2022 | Mean, all 2012 | Mean, all 2022 |",
             "|---|--:|--:|--:|--:|--:|--:|"]
    for c in sorted(NAMES.values()):
        lines.append(f"| {c} | " + " | ".join(f"{v[c, s, m, y]:.{k}f}" for s, m, k in
                     (("female", "none", 1), ("both", "none", 1), ("both", "mean", 2)) for y in (2012, 2022)) + " |")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
