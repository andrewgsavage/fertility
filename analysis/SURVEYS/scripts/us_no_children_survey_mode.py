"""US: childless women aged 18-29 who don't intend, want or expect children, by survey and how they answered, to show how
much of the National Survey of Family Growth's 2022 jump appears in surveys whose method didn't change.

Inputs: research/data/survey_nsfg_intend_none_18_29.csv (nsfg_intend_none_18_29.py), research/data/survey_afs_want_none.csv
(afs_want_none.py), analysis/SURVEYS/intermediate/pew_unlikely_children.csv (a person ran pew_unlikely_children.py)
Output: analysis/SURVEYS/outputs/us_no_children_survey_mode.html
"""

import pandas as pd
import plotly.graph_objects as go

from common.paths import ANALYSIS, REPO, outputs_dir
from common.plotting import write_html

PEW_DATES = {2018: 2018.6, 2021: 2021.8, 2023: 2023.6}


def middle(period):
    a, b = map(int, period.split("-"))
    return (a + b + 1) / 2


def series():
    n = pd.read_csv(REPO / "research" / "data" / "survey_nsfg_intend_none_18_29.csv")
    n = n[n.sex == "women"].assign(x=lambda d: d.year.map(middle), label=lambda d: d.year)
    a = pd.read_csv(REPO / "research" / "data" / "survey_afs_want_none.csv")
    a = a[(a.sex == "female") & (a.age_low == 18) & (a.age_high == 29)]
    a = a.assign(percent=a.value, x=a.year.map(middle) + 0.2, label=a.year)  # nudged so its bars don't cover the NSFG's
    p = pd.read_csv(ANALYSIS / "SURVEYS" / "intermediate" / "pew_unlikely_children.csv")
    p = p[(p.sex == "women") & (p.age == "18-29") & (p.measure == "unlikely")]
    p = p.assign(x=p.year.map(PEW_DATES), label=p.year.astype(str))
    return [("NSFG, face to face: don't intend any", n[n["mode"] == "face to face"], "#1f4e9c"),
            ("NSFG, web: don't intend any", n[n["mode"] == "web"], "#c0392b"),
            ("American Family Survey, web: don't want any", a, "#d98200"),
            ("Pew, web: unlikely to have any", p, "#5b8c5a")]


def main():
    fig = go.Figure()
    for name, d, color in series():
        fig.add_trace(go.Scatter(
            x=d.x, y=d.percent, name=name, mode="lines+markers", line=dict(color=color, width=2.4),
            marker=dict(size=7), error_y=dict(type="data", array=1.96 * d.se, color=color, thickness=1, width=3),
            customdata=d.label, hovertemplate=name + ", %{customdata}: %{y:.0f}%<extra></extra>"))
    fig.add_vline(x=2021, line=dict(color="#999999", dash="dot", width=1), annotation_text="NSFG redesign",
                  annotation_position="top left")
    fig.update_yaxes(title_text="% of childless women 18–29", rangemode="tozero")
    fig.update_layout(template="plotly_white", title="US: childless women aged 18–29 who don't intend, want or expect children",
                      hovermode="closest", legend=dict(orientation="h", x=0, y=-0.12), margin=dict(t=70, b=110))
    write_html(fig, outputs_dir("SURVEYS") / "us_no_children_survey_mode.html")


if __name__ == "__main__":
    main()
