"""Australia: mean desired number of children by age, HILDA 2005 to 2023; US 12th graders who want no children.

Australia is transcribed from Table 2.5 (p. 26) of the 20th HILDA Statistical Report (2025), read from the page image
because the text layer scrambles the columns. Desired number is children already had plus further children intended.
https://melbourneinstitute.unimelb.edu.au/__data/assets/pdf_file/0010/5387806/2025-HILDA-Statistical-Report.pdf
US 12th graders come from analysis/time_use/intermediate/mtf_yearly_breakdowns.csv (see research/mtf-icpsr-run.md).

Outputs: research/data/survey_hilda_desired_children.csv, analysis/SURVEYS/outputs/hilda_desired_children.html,
analysis/SURVEYS/outputs/mtf_want_no_children.html
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import age_color, sex_color
from common.plotting import write_html

URL = ("https://melbourneinstitute.unimelb.edu.au/__data/assets/pdf_file/0010/5387806/"
       "2025-HILDA-Statistical-Report.pdf")
YEARS = [2005, 2008, 2011, 2015, 2019, 2023]
HILDA = {
    "female": {(18, 24): [2.29, 2.33, 2.37, 2.21, 2.19, 1.95], (25, 29): [2.52, 2.24, 2.27, 2.21, 2.02, 2.13],
               (30, 34): [2.28, 2.39, 2.36, 2.30, 2.17, 2.03], (35, 39): [2.31, 2.35, 2.28, 2.31, 2.23, 2.07],
               (40, 44): [2.38, 2.26, 2.38, 2.35, 2.30, 2.08]},
    "male": {(18, 24): [2.23, 2.11, 2.30, 2.15, 2.01, 2.06], (25, 29): [2.28, 2.23, 2.19, 2.04, 2.11, 1.86],
             (30, 34): [2.30, 2.22, 2.25, 2.11, 2.02, 1.82], (35, 39): [2.08, 2.07, 2.06, 2.28, 2.08, 1.93],
             (40, 44): [2.16, 2.15, 2.17, 2.09, 2.12, 2.16]},
}


def main():
    rows = [dict(survey="HILDA", country="AUS", year=y, sex=sex, age_low=b[0], age_high=b[1],
                 measure="mean desired number of children", denominator="all", value=v, unit="children", n="",
                 weighted="yes", source_url=URL, locator="Table 2.5, p. 26")
            for sex, bands in HILDA.items() for b, vals in bands.items() for y, v in zip(YEARS, vals)]
    pd.DataFrame(rows).to_csv(REPO / "research" / "data" / "survey_hilda_desired_children.csv", index=False,
                              encoding="utf-8", lineterminator="\n")
    out = outputs_dir("SURVEYS")
    fig = make_subplots(cols=2, subplot_titles=["Women", "Men"], shared_yaxes=True, horizontal_spacing=0.05)
    for col, (sex, bands) in enumerate(HILDA.items(), 1):
        for (lo, hi), vals in bands.items():
            fig.add_trace(go.Scatter(x=YEARS, y=vals, name=f"{lo}–{hi}", legendgroup=str(lo), showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=age_color((lo, hi)), width=2.5),
                                     hovertemplate=f"{lo}–{hi}, " + "%{x}: %{y:.2f}<extra></extra>"), row=1, col=col)
    fig.update_yaxes(range=[1.6, 2.7])
    fig.update_yaxes(title_text="Mean desired number of children", col=1)
    fig.update_xaxes(title_text="Survey year")
    fig.update_layout(template="plotly_white", title="Australia: desired number of children, by age",
                      hovermode="closest", legend=dict(title="Age", orientation="h", x=0, y=-0.18),
                      margin=dict(t=80, b=110))
    write_html(fig, out / "hilda_desired_children.html")

    m = pd.read_csv(REPO / "analysis" / "time_use" / "intermediate" / "mtf_yearly_breakdowns.csv")
    m = m[(m.grade == 12) & (m.breakdown == "sex") & (m.measure == "want_0_children")]
    fig = go.Figure()
    for name, group in [("Girls", "Female"), ("Boys", "Male")]:
        s = m[m.group == group]
        fig.add_trace(go.Scatter(x=s.year, y=s.percent, name=name, mode="lines+markers", customdata=s.n,
                                 line=dict(color=sex_color(group), width=2.5),
                                 hovertemplate=name + ", %{x}: %{y:.1f}% (n=%{customdata})<extra></extra>"))
    fig.update_yaxes(title_text="% wanting no children", rangemode="tozero")
    fig.update_xaxes(title_text="Survey year")
    fig.update_layout(template="plotly_white", title="US 12th graders who want no children", hovermode="closest",
                      legend=dict(orientation="h", x=0, y=-0.18), margin=dict(t=70, b=110))
    write_html(fig, out / "mtf_want_no_children.html")
    print(m.pivot(index="year", columns="group", values="percent").to_string())


if __name__ == "__main__":
    main()
