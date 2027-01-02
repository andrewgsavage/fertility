"""US women 18-34: yearly rates of first living with a male partner, and of that couple separating, NSFG.

Starts per 100 women a year who have never lived with a partner; separations per 100 first couples a year. Rates are
events over years at risk, with half a year counted in the year something starts or ends. Ages are those reached in the
year.

Women leave out more past separations the longer ago they were, so rounds disagree about the same calendar years (the
"recall" rows). Every round is therefore measured over the same window, the WINDOW full calendar years before the
interview, and rounds are not pooled. Standard errors are linearised over each round's strata and clusters.

Outputs: research/data/survey_nsfg_partner_starts_ends.csv, analysis/SURVEYS/outputs/nsfg_partner_starts_ends.html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch
from common.smooth import mark_change
from nsfg_partner_histories import NO_COUPLE, ENDED, load

WINDOW, RECALL = 4, 10
AGES = [(18, 24), (25, 34), (18, 34)]
PANELS = {"start": "First living with a partner,<br>per 100 women who never have", "end": "Separating,<br>per 100 first couples"}


def person_years(d, recall=RECALL):
    d = d.reset_index(names="id")
    d["w"] *= d.groupby("round").w.transform("size") / d.groupby("round").w.transform("sum")
    out = []
    for back in range(1, recall + 1):
        y = d.interview - back
        age = y - d.born
        keep = age.between(18, 34)
        s = d[keep].assign(year=y[keep], age=age[keep], back=back)
        risk = (s.state == NO_COUPLE) | (s["first"] >= s.year)
        event = s["first"] == s.year
        a = s[risk].assign(kind="start", event=event[risk] * 1.0, risk=np.where(event[risk], 0.5, 1.0))
        dated = s[(s.state != NO_COUPLE) & (s["first"] <= s.year) & ~s.bad_end]
        dated = dated[~((dated.state == ENDED) & (dated["last"] < dated.year))]
        ended = (dated.state == ENDED) & (dated["last"] == dated.year)
        started = dated["first"] == dated.year
        b = dated.assign(kind="end", event=ended * 1.0,
                         risk=np.select([started & ended, started | ended], [0.25, 0.5], 1.0),
                         since=dated.year - dated["first"])
        out += [a, b]
    return pd.concat(out, ignore_index=True)


def rate(g, design):
    """Rate per 100 years at risk and its standard error; `design` lists every cluster sampled, including empty ones."""
    r = (g.w * g.event).sum() / (g.w * g.risk).sum()
    z = (g.w * (g.event - r * g.risk) / (g.w * g.risk).sum()).groupby([g["round"], g.stratum, g.cluster]).sum()
    z = z.reindex(design[design.get_level_values(0).isin(g["round"].unique())], fill_value=0)
    by = z.groupby(level=[0, 1])
    n = by.transform("size")
    var = ((z - by.transform("mean")) ** 2 * n / (n - 1)).sum()
    return 100 * r, 100 * np.sqrt(var)


def table(p, design, backs):
    rows = []
    for lo_back, hi_back in backs:
        q = p[p.back.between(lo_back, hi_back)]
        for kind in ("start", "end"):
            for lo, hi in AGES:
                for name, g in q[(q.kind == kind) & q.age.between(lo, hi)].groupby("round"):
                    r, se = rate(g, design)
                    rows.append(dict(kind=kind, ages=f"{lo}-{hi}", round=name, years_before_interview=f"{lo_back}-{hi_back}",
                                     mid_year=round(np.average(g.year, weights=g.w * g.risk), 1), rate=round(r, 2), se=round(se, 2),
                                     events=int(g.event.sum()), women=g.id.nunique()))
    return pd.DataFrame(rows)


def design_of(d):
    keys = ["round", "stratum", "cluster"]
    return pd.MultiIndex.from_frame(d[keys].drop_duplicates().sort_values(keys))


def plot(t):
    fig = make_subplots(rows=1, cols=2, subplot_titles=list(PANELS.values()), horizontal_spacing=0.09)
    for col, kind in enumerate(PANELS, 1):
        for lo, hi in AGES[:2]:
            g, color = t[(t.kind == kind) & (t.ages == f"{lo}-{hi}")], age_color((lo, hi))
            fig.add_trace(go.Scatter(
                x=g.mid_year, y=g.rate, name=f"{lo}–{hi}", legendgroup=f"{lo}", showlegend=col == 1, mode="lines+markers",
                line=dict(color=color, width=2.2), marker=dict(size=7), error_y=dict(array=1.96 * g.se, width=3, thickness=1.2),
                customdata=g[["round", "events"]], hovertemplate=f"{lo}–{hi}, interviewed %{{customdata[0]}}: %{{y:.1f}} "
                "(%{customdata[1]} events)<extra></extra>"), row=1, col=col)
    x = t.groupby("round").mid_year.mean()
    mark_change(fig, (x["2017-2019"] + x["2022-2023"]) / 2, "Online interviews<br>added")
    fig.update_xaxes(range=[2003, 2025])
    y_limits_switch(fig, y=1.22)
    fig.update_layout(template="plotly_white", title="US women starting to live with a first partner, and separating from them",
                      legend=dict(title="Age", orientation="h", x=0, y=-0.1), margin=dict(t=150, b=70, l=50, r=20), title_y=0.97, title_yanchor="top")
    return fig


def main():
    d = load()
    t = table(person_years(d), design_of(d), [(1, WINDOW), (1, 2), (3, 4), (5, 6), (7, 8), (9, 10)])
    t.to_csv(REPO / "research" / "data" / "survey_nsfg_partner_starts_ends.csv", index=False, lineterminator="\n")
    main_rows = t[t.years_before_interview == f"1-{WINDOW}"]
    write_html(plot(main_rows), outputs_dir("SURVEYS") / "nsfg_partner_starts_ends.html")
    print(main_rows.to_string())


if __name__ == "__main__":
    main()
