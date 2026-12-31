"""Britain: whether women with no live birth want children, by age, 2010-12 and 2022-24 (Natsal-3 and Natsal-4).

Values are the printed labels of figure 2 in Pathak et al. 2026 (Lancet, 10.1016/S0140-6736(26)01551-5).
Outputs: research/data/survey_natsal_wanting_children.csv, analysis/SURVEYS/outputs/natsal_wanting_children.html
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html, y_limits_switch

URL = "https://doi.org/10.1016/S0140-6736(26)01551-5"
ANSWERS = ["Definitely don't want children", "Not sure", "Definitely want children"]
WAVES = [("2010–12", 2011), ("2022–24", 2023)]
# age: per wave, (% definitely not, % don't know, % definitely want, unweighted n). The 2022-24 n are as printed, but 304
# at both 16-24 and 35-44 doesn't add up to 843, so one of them is probably a misprint.
VALUES = {
    (16, 24): [(3.0, 32.3, 64.7, 718), (7.3, 38.6, 54.2, 304)],
    (25, 34): [(4.4, 24.0, 71.6, 526), (16.6, 35.6, 47.8, 379)],
    (35, 44): [(30.5, 29.7, 39.8, 223), (34.3, 29.7, 36.0, 304)],
    (16, 44): [(7.7, 28.9, 63.4, 1467), (16.6, 35.5, 47.8, 843)],
}


def main():
    rows = [dict(survey=f"Natsal {wave}", country="GBR", year=year, sex="female", age_low=lo, age_high=hi, measure=answer,
                 denominator="no live birth, ever had vaginal sex, not pregnant", value=v[i], unit="percent", n=v[3],
                 weighted="yes", source_url=URL, locator="figure 2")
            for (lo, hi), waves in VALUES.items() for (wave, year), v in zip(WAVES, waves) for i, answer in enumerate(ANSWERS)]
    t = pd.DataFrame(rows)
    assert t.groupby(["year", "age_low", "age_high"]).value.sum().sub(100).abs().max() < 0.15
    t.to_csv(REPO / "research" / "data" / "survey_natsal_wanting_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")

    fig = make_subplots(cols=3, subplot_titles=ANSWERS, horizontal_spacing=0.07)
    for band in [a for a in VALUES if a != (16, 44)]:
        label = f"{band[0]}–{band[1]}"
        for col, answer in enumerate(ANSWERS, 1):
            s = t[(t.age_low == band[0]) & (t.age_high == band[1]) & (t.measure == answer)]
            fig.add_trace(go.Scatter(x=s.year, y=s.value, name=label, legendgroup=label, showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=age_color(band), width=2.5), marker_size=8,
                                     text=[w for w, _ in WAVES],
                                     hovertemplate=label + ", %{text}: %{y}%<extra></extra>"), 1, col)
    fig.update_xaxes(range=[2009.5, 2024.5], tickvals=[y for _, y in WAVES], ticktext=[w for w, _ in WAVES])
    fig.update_yaxes(ticksuffix="%", nticks=6)
    fig.update_layout(template="plotly_white", title="Britain: whether women without children want any, by age",
                      hovermode="closest", legend=dict(title="Age", orientation="h", x=0, y=-0.14),
                      margin=dict(t=125, b=80, l=50, r=20))
    y_limits_switch(fig, y=1.13)
    write_html(fig, outputs_dir("SURVEYS") / "natsal_wanting_children.html")


if __name__ == "__main__":
    main()
