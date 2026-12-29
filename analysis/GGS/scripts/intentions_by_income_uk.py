"""Intention to have a child among childless people in the UK, by household income and by expected
finances, Generations and Gender Survey 2022-23.

Values are measured off the published charts (no microdata; the paper prints no table of them):
  A Berrington, B Kuang & B Perelli-Harris (2024), "Economic uncertainty and intentions to remain
    childless", CPC Working Paper 109, Figures 3 and 4 -
    https://www.cpc.ac.uk/res/docs/WP_109_Economic_uncertainty_and_intentions_to_remain_childless.pdf
Pixel positions were read against the axis ticks at 220 dpi, so they are good to about 1 point.

Outputs: analysis/GGS/outputs/intentions_by_income_uk.html, intentions_by_finances_uk.html,
intentions_by_income_uk.csv
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import outputs_dir
from common.plotting import write_html

OUT = outputs_dir("GGS")

ANSWERS = {"Intend a child": "#1f77b4", "Unsure": "#999999", "Don't intend a child": "#d95f02"}
INCOME = ["<£20k", "£20–39k", "£40–59k", "£60k+"]
FINANCES = ["Better", "The same", "Worse"]
# Per cent: (estimate, 95% interval low, high), in the order of INCOME or FINANCES
FIG3 = {
    "Ages 18–29": {
        "Intend a child": [(46, 36, 56), (57, 49, 65), (57, 49, 64), (73, 67, 80)],
        "Unsure": [(26, 16, 35), (22, 16, 29), (20, 14, 26), (11, 7, 16)],
        "Don't intend a child": [(28, 19, 37), (21, 14, 27), (23, 17, 30), (16, 11, 21)],
    },
    "Ages 30–44": {
        "Intend a child": [(19, 11, 28), (31, 24, 37), (30, 23, 37), (33, 27, 39)],
        "Unsure": [(28, 21, 38), (23, 17, 28), (19, 14, 25), (24, 18, 29)],
        "Don't intend a child": [(53, 42, 64), (47, 40, 53), (51, 44, 59), (44, 37, 51)],
    },
}
FIG4 = {
    "Ages 18–44": {
        "Intend a child": [(58, 54, 62), (36, 31, 41), (34, 27, 41)],
        "Unsure": [(19, 16, 22), (23, 19, 28), (25, 19, 30)],
        "Don't intend a child": [(23, 20, 26), (40, 35, 45), (41, 34, 48)],
    },
}


def tidy():
    rows = []
    for by, groups, fig in (("household income", INCOME, FIG3), ("finances in 3 years", FINANCES, FIG4)):
        for ages, answers in fig.items():
            for answer, values in answers.items():
                for group, (est, low, high) in zip(groups, values):
                    rows.append(dict(by=by, ages=ages, group=group, answer=answer, pct=est, low=low, high=high))
    return pd.DataFrame(rows)


def chart(d, title, xtitle, name, mode):
    ages = list(d.ages.unique())
    fig = make_subplots(cols=len(ages), shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=ages if len(ages) > 1 else None)
    for col, age in enumerate(ages, 1):
        for answer, color in ANSWERS.items():
            s = d[(d.ages == age) & (d.answer == answer)]
            fig.add_trace(go.Scatter(
                x=s.group, y=s.pct, mode=mode, name=answer, legendgroup=answer, showlegend=col == 1,
                line=dict(color=color, width=2), marker=dict(size=9),
                error_y=dict(type="data", symmetric=False, array=s.high - s.pct, arrayminus=s.pct - s.low,
                             thickness=1.2, width=4),
                hovertemplate="%{x}: %{y}%<extra>" + answer + "</extra>"), row=1, col=col)
    fig.update_yaxes(range=[0, 82], dtick=20, ticksuffix="%")
    fig.update_xaxes(title_text=xtitle, showgrid=False)
    fig.update_layout(title=title, template="plotly_white", margin=dict(l=50, r=20, t=110, b=60),
                      legend=dict(orientation="h", y=1.1, yanchor="bottom", x=0))
    write_html(fig, OUT / name)


def main():
    d = tidy()
    d.to_csv(OUT / "intentions_by_income_uk.csv", index=False)
    chart(d[d.by == "household income"], "Childless people in the UK: intention to have a child, 2022–23",
          "Household income", "intentions_by_income_uk.html", "lines+markers")
    chart(d[d.by == "finances in 3 years"], "Childless people aged 18–44 in the UK: intention to have a child, 2022–23",
          "Expected finances in three years", "intentions_by_finances_uk.html", "markers")


if __name__ == "__main__":
    main()
