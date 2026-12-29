"""Estonia: women who want no children, by age, 2004-2022.

2004 and 2014: Estonian Women's Health survey, number of children wanted for oneself (2004 table 95, 2014 table 72).
2021-22: Estonian Family and Fertility Survey (GGS round 2), personal ideal number, by birth cohort (TAI table EPSU1506).
2004-05: the same survey's second round, ideal number by birth cohort (standard tables 48 and 148, read from the scan).
Its question was in a posted form that isn't published, so it's in the CSV but not the chart.

Raw files: data_dir("SURVEYS")/census-wanting-children/gaps (est_naised2004.pdf, est14-067.png, est_1506.csv,
est_ffs2004_book.pdf pages 138 and 334).
Outputs: research/data/survey_estonia_wanting_children.csv, analysis/SURVEYS/outputs/est_want_none.html
"""

import pandas as pd
import plotly.graph_objects as go
from census_wanting_children import row

from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import age_color
from common.plotting import write_html

W04 = "https://sisu.ut.ee/wp-content/uploads/sites/4/2004_raport.pdf"
W14 = "https://digar.ee/arhiiv/en/download/227888"
F04 = "https://www.digar.ee/arhiiv/et/raamatud/118104"
F21 = "https://statistika.tai.ee/api/v1/en/Andmebaas/05Uuringud/11EPSU/14Lastearv/EPSU1506.px"
AGES = [(16, 17), (18, 24), (25, 34), (35, 44)]
# year: % none, mean
WHS = {2004: ([1.0, 1.0, 1.0, 1.6], [2.1, 2.2, 2.3, 2.4]), 2014: ([3.4, 3.1, 1.6, 0.4], [2.4, 2.4, 2.5, 2.5])}
# births 1969-73, 1974-78, 1979-83, aged about 31-35, 26-30 and 21-25 at the end of 2004
FFS04 = {"female": [(31, 35, 0.0, 2.47), (26, 30, 0.0, 2.43), (21, 25, 0.2, 2.38)],
         "male": [(31, 35, 0.4, 2.42), (26, 30, 0.7, 2.32), (21, 25, 0.0, 2.27)]}
PAIR = {(18, 24): 19, (25, 34): 26, (35, 44): 36}  # chart: the 2021-22 cohort set against each Women's Health age group


def main():
    rows = []
    for y, (none, mean) in WHS.items():
        for a, n, m in zip(AGES, none, mean):
            u, loc = (W04, "table 95") if y == 2004 else (W14, "table 72")
            for meas, v, unit in (("wants no children", n, "percent"), ("wanted number, mean", m, "children")):
                rows.append(row("Women's Health", "EST", y, "female", a, meas, "all", v, unit, u, loc) | {"weighted": "no"})
    for sex, cells in FFS04.items():
        for lo, hi, n, m in cells:
            for meas, v, unit in (("ideal is no children", n, "percent"), ("ideal number, mean", m, "children")):
                rows.append(row("EPSU round 2", "EST", 2004, sex, (lo, hi), meas, "all", v, unit, F04,
                                "table 48" if sex == "female" else "table 148") | {"weighted": "not stated"})
    d = pd.read_csv(data_dir("SURVEYS") / "census-wanting-children" / "gaps" / "est_1506.csv", encoding="utf-8-sig")
    for r in d[~d["Birth cohort"].str.startswith("All")].to_dict("records"):
        a, b = map(int, r["Birth cohort"].split("-"))
        for meas, v, unit in (("ideal is no children", r["No children"], "percent"),
                              ("ideal number, mean", r["Mean personal ideal number of children"], "children")):
            rows.append(row("EPSU round 3", "EST", 2021, {"Women": "female", "Men": "male"}[r["Sex"]], (2021 - b, 2021 - a),
                            meas, "all", v, unit, F21, "EPSU1506") | {"weighted": "not stated"})
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_estonia_wanting_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")

    w = t[(t.sex == "female") & (t.unit == "percent")]
    fig = go.Figure()
    for band, lo in PAIR.items():
        s = w[(w.survey == "Women's Health") & (w.age_low == band[0])]
        e = w[(w.survey == "EPSU round 3") & (w.age_low == lo)].iloc[0]
        label, c = f"{band[0]}–{band[1]}", age_color(band)
        fig.add_trace(go.Scatter(x=s.year, y=s.value, name=label, legendgroup=label, mode="lines+markers",
                                 line=dict(color=c, width=2.5), hovertemplate=label + ", %{x}: %{y}%<extra></extra>"))
        fig.add_trace(go.Scatter(x=[2014, 2021.8], y=[s.value.iloc[-1], e.value], legendgroup=label, showlegend=False,
                                 mode="lines+markers", line=dict(color=c, width=2, dash="dot"),
                                 marker=dict(size=[0, 9], symbol="diamond"), text=["", f"{e.age_low}–{e.age_high}"],
                                 hovertemplate="%{text}, 2021–22: %{y}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=[None], y=[None], name="Different survey, 2021–22", mode="lines+markers",
                             line=dict(color="#888888", width=2, dash="dot"), marker=dict(size=9, symbol="diamond")))
    fig.update_yaxes(title_text="% of all women", rangemode="tozero")
    fig.update_xaxes(title_text="Survey year", tickvals=[2004, 2014, 2021.8], ticktext=["2004", "2014", "2021–22"])
    fig.update_layout(template="plotly_white", title="Estonia: women who want no children, by age", hovermode="closest",
                      legend=dict(title="Age", orientation="h", x=0, y=-0.18), margin=dict(t=70, b=110))
    write_html(fig, outputs_dir("SURVEYS") / "est_want_none.html")
    print(t.pivot_table(index=["survey", "sex", "age_low", "age_high"], columns=["unit", "year"], values="value").to_string())


if __name__ == "__main__":
    main()
