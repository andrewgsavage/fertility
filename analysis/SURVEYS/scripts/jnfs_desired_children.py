"""Japan: desired number of children of never-married 18-34-year-olds, National Fertility Survey rounds 8-16.

Transcribed from the round 16 report (IPSS 2023, Part I section 3.3), held as data_dir("SURVEYS")/jnfs/r16_report.pdf:
  Figure 3-3-3: share answering "no children" (子どもはいらない), never-married 18-34 who say they will marry some day.
    Read from the page image (report p38) rendered at 400 dpi; the labels are small and rotated.
  Figure 3-3-1: mean desired number (5+ counted as 5, unknown excluded), same base; values from the PDF text.
  Note to Figure 3-3-1: mean for all never-married 18-34, including those who never intend to marry, 2002-2021.
Report: https://www.ipss.go.jp/ps-doukou/j/doukou16/doukou16_gaiyo.asp

Outputs: research/data/survey_jnfs_desired_children.csv, analysis/SURVEYS/outputs/jnfs_want_no_children.html,
analysis/SURVEYS/outputs/jnfs_desired_children.html
"""

import pandas as pd
import plotly.graph_objects as go

from common.paths import REPO, outputs_dir
from common.plot_colors import sex_color
from common.plotting import write_html

YEARS = [1982, 1987, 1992, 1997, 2002, 2005, 2010, 2015, 2021]
URL = "https://www.ipss.go.jp/ps-doukou/j/doukou16/doukou16_gaiyo.asp"
INTEND = "never married, intends to marry"
ALL = "never married"
SERIES = [  # (measure, denominator, sex, unit, values by YEARS, locator)
    ("wants no children", INTEND, "female", "percent",
     [3.8, 3.3, 4.1, 5.1, 6.4, 5.3, 5.3, 6.9, 13.1], "Figure 3-3-3, read from page image"),
    ("wants no children", INTEND, "male", "percent",
     [2.3, 2.5, 2.3, 3.2, 4.9, 4.0, 6.0, 8.5, 11.1], "Figure 3-3-3, read from page image"),
    ("mean desired number of children", INTEND, "female", "children",
     [2.28, 2.23, 2.17, 2.13, 2.03, 2.10, 2.12, 2.02, 1.79], "Figure 3-3-1"),
    ("mean desired number of children", INTEND, "male", "children",
     [2.33, 2.30, 2.23, 2.15, 2.05, 2.07, 2.04, 1.91, 1.82], "Figure 3-3-1"),
    ("mean desired number of children", ALL, "female", "children",
     [None] * 4 + [1.96, 2.01, 2.00, 1.88, 1.55], "note to Figure 3-3-1"),
    ("mean desired number of children", ALL, "male", "children",
     [None] * 4 + [1.96, 1.98, 1.90, 1.74, 1.56], "note to Figure 3-3-1"),
]


def table():
    rows = []
    for measure, denom, sex, unit, vals, loc in SERIES:
        for y, v in zip(YEARS, vals):
            if v is not None:
                rows.append(dict(survey="Japanese National Fertility Survey", country="JPN", year=y, sex=sex,
                                 age_low=18, age_high=34, measure=measure, denominator=denom, value=v, unit=unit,
                                 n="", weighted="no", source_url=URL, locator=loc))
    return pd.DataFrame(rows)


def plot(t, measure, ytitle, title, dashed_all=False):
    fig = go.Figure()
    for denom, dash, suffix in [(INTEND, "solid", ", intends to marry"), (ALL, "dot", ", all never married")]:
        if denom == ALL and not dashed_all:
            continue
        for sex, name in [("female", "Women"), ("male", "Men")]:
            s = t[(t.measure == measure) & (t.denominator == denom) & (t.sex == sex)]
            label = name + (suffix if dashed_all else "")
            fig.add_trace(go.Scatter(x=s.year, y=s.value, name=label, mode="lines+markers",
                                     line=dict(color=sex_color(name), dash=dash, width=2.5),
                                     hovertemplate=label + ", %{x}: %{y}<extra></extra>"))
    fig.update_yaxes(title_text=ytitle, rangemode="tozero")
    fig.update_xaxes(title_text="Survey year")
    fig.update_layout(template="plotly_white", title=title, hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.18), margin=dict(t=70, b=110))
    return fig


def main():
    t = table()
    t.to_csv(REPO / "research" / "data" / "survey_jnfs_desired_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    o = outputs_dir("SURVEYS")
    write_html(plot(t, "wants no children", "% wanting no children",
                    "Japan: never-married 18–34-year-olds who want no children"), o / "jnfs_want_no_children.html")
    write_html(plot(t, "mean desired number of children", "Mean desired number of children",
                    "Japan: desired number of children, never married 18–34", dashed_all=True),
               o / "jnfs_desired_children.html")


if __name__ == "__main__":
    main()
