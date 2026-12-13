"""UK: women without a biological child at 25-29, 30-34 and 35-39, graduates and non-graduates,
1993-2023, from Figure 6 of the Resolution Foundation's "Bye Bye Baby", digitised in
data/resolution/{grads,nongrads}.csv (see docs/uk/childlessness-by-education.md).

The digitised points are interpolated to whole years. The last point (2022.8) is taken as 2023.
40-44 is left out: it is above 35-39 for non-graduates, which can't hold within a cohort.

Writes analysis/resolution/outputs/childless_by_education_uk.{csv,html}.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.plot_colors import EDU_HIGH, EDU_LOW
from common.paths import data_dir, outputs_dir
from common.plotting import write_html
from plot_grads_nongrads import load_series

AGES = ["25-29", "30-34", "35-39"]
GROUPS = [("Non-graduates", "nongrads", EDU_LOW), ("Graduates", "grads", EDU_HIGH)]
YEARS = np.arange(1993, 2024)


def table():
    rows = []
    for name, stem, _ in GROUPS:
        series = load_series(data_dir("resolution") / f"{stem}.csv")
        for age in AGES:
            s = series[age].astype(float)
            pct = np.interp(YEARS, s.X.to_numpy(), s.Y.to_numpy()) * 100
            rows += [dict(year=y, age=age, education=name, childless_pct=p) for y, p in zip(YEARS, pct)]
    return pd.DataFrame(rows)


def chart(d):
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[f"Ages {a}" for a in AGES])
    for k, age in enumerate(AGES):
        for name, _, color in GROUPS:
            s = d[(d.age == age) & (d.education == name)]
            fig.add_trace(go.Scatter(
                x=s.year, y=s.childless_pct, name=name, legendgroup=name, showlegend=k == 0, mode="lines",
                line=dict(color=color, width=2), hovertemplate=f"{name}, %{{x}}: %{{y:.0f}}%<extra></extra>",
            ), row=1, col=k + 1)
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    fig.update_layout(template="plotly_white", height=440, title="UK: women without a child, by age and education",
                      title_y=0.98, title_yanchor="top",
                      legend=dict(orientation="h", x=0, y=1.1, xanchor="left", yanchor="bottom"),
                      margin=dict(l=50, r=20, t=110, b=40))
    return fig


def main():
    d = table()
    out = outputs_dir("resolution")
    d.round(1).to_csv(out / "childless_by_education_uk.csv", index=False)
    print(d.pivot_table(index=["age", "education"], columns="year", values="childless_pct")[[2010, 2011, 2019, 2023]].round(0))
    write_html(chart(d), out / "childless_by_education_uk.html")


if __name__ == "__main__":
    main()
