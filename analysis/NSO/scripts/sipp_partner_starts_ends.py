"""US, ages 20-34: share starting and stopping living with a partner from one December to the next, SIPP 2013-2024.

The same people in consecutive yearly interviews of one panel, so later partners count as well as first ones. Changes
that reverse within the year are missed. December 2016 to 2017 can't be linked, because a new panel began. Weighted with
the second year's weight; standard errors from the 240 replicate weights (Fay's method, coefficient 0.5).

Inputs: data/SIPP/people_<year>.csv.gz and replicates_<year>.npz, from sipp_extract.py.
Outputs: analysis/NSO/outputs/sipp_partner_starts_ends.csv and .html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch
from coupling_by_wealth_us import fay, load, replicate_weights

KEY = ["SSUID", "PNUM", "SPANEL"]
PERIODS = {"2013-2016": [2014, 2015, 2016], "2017-2020": [2018, 2019, 2020], "2020-2024": [2021, 2022, 2023, 2024]}


def links():
    out, lost, before = [], [], load(2013)
    for year in range(2014, 2025):
        now = load(year)
        if year != 2017:
            w = replicate_weights(now, year)
            m = before[KEY + ["partner", "TAGE_EHC", "ESEX", "sex", "WPFINWGT"]].merge(
                now[KEY + ["partner", "TAGE_EHC", "ESEX"]].assign(row=np.arange(len(now))), on=KEY, how="left", suffixes=("_0", ""))
            m = m[m.TAGE_EHC_0.between(20, 34)]
            found = m.row.notna() & (m.ESEX == m.ESEX_0) & (m.TAGE_EHC - m.TAGE_EHC_0).between(0, 2)
            lost.append(dict(year=year, **{f"linked_{k}": 100 * np.average(found[m.partner_0 == v], weights=m.WPFINWGT[m.partner_0 == v])
                                          for k, v in [("partner", 1), ("none", 0)]}))
            m = m[found]
            out.append((year, m, w[m.row.astype(int)]))
        before = now
    return out, pd.DataFrame(lost)


def plot(t):
    titles = {"start": "Starting to live with a partner,<br>per 100 people without one", "end": "Stopping living with a partner,<br>per 100 people with one"}
    fig = make_subplots(rows=1, cols=2, subplot_titles=list(titles.values()), horizontal_spacing=0.09)
    for col, kind in enumerate(titles, 1):
        for age in ["20-24", "25-29", "30-34"]:
            g, name = t[(t.kind == kind) & (t.age == age) & (t.sex == "All")], age.replace("-", "–")
            fig.add_trace(go.Scatter(
                x=g.period.str.replace("-", "–"), y=g.rate, name=name, legendgroup=age, showlegend=col == 1, mode="lines+markers",
                line=dict(color=age_color(age), width=2.2), marker=dict(size=7), error_y=dict(array=1.96 * g.se, width=3, thickness=1.2),
                customdata=g.events, hovertemplate=name + ", %{x}: %{y:.1f} (%{customdata} changes)<extra></extra>"), row=1, col=col)
    y_limits_switch(fig, y=1.22)
    fig.update_layout(template="plotly_white", title="US women and men starting and stopping living with a partner within a year",
                      legend=dict(title="Age", orientation="h", x=0, y=-0.1), margin=dict(t=150, b=70, l=50, r=20), title_y=0.97, title_yanchor="top")
    return fig


def main():
    data, lost = links()
    print(lost.round(1).to_string(index=False))
    rows = []
    for period, years in PERIODS.items():
        m = pd.concat([x for y, x, _ in data if y in years])
        w = np.vstack([w for y, _, w in data if y in years])
        for sex in ["All", "Women", "Men"]:
            for age, lo, hi in [("20-34", 20, 34), ("20-24", 20, 24), ("25-29", 25, 29), ("30-34", 30, 34)]:
                for kind, state in [("start", 0), ("end", 1)]:
                    who = ((m.partner_0 == state) & m.TAGE_EHC_0.between(lo, hi) & ((sex == "All") | (m.sex == sex))).to_numpy()
                    changed = (m.partner != m.partner_0).to_numpy()[who]
                    e = (w[who] * changed[:, None]).sum(axis=0) / w[who].sum(axis=0)
                    rows.append(dict(kind=kind, period=period, sex=sex, age=age, rate=round(100 * e[0], 2), se=round(100 * fay(e), 2),
                                     events=int(changed.sum()), n=int(who.sum())))
    t = pd.DataFrame(rows)
    t.to_csv(outputs_dir("NSO") / "sipp_partner_starts_ends.csv", index=False, lineterminator="\n")
    write_html(plot(t), outputs_dir("NSO") / "sipp_partner_starts_ends.html")
    print(t[t.sex == "All"].to_string())


if __name__ == "__main__":
    main()
