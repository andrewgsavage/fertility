"""Whether people want, intend or expect to marry: Japan, the US, Korea and Taiwan.

Computed elsewhere and read from research/data: Japan (survey_jnfs_marriage_intention.csv, jnfs_tables.py) and US adults
(survey_nsfg_expect_marry.csv). US 12th graders come from the finished yearly table
analysis/time_use/intermediate/mtf_yearly_breakdowns.csv (see research/mtf-icpsr-run.md: never open the raw files).

Transcribed here:
  Korea attitude, KIHASA occasional report 2026-01, Table 3-3 (p. 42): "must" plus "better to" marry, all marital
    statuses. https://www.kihasa.re.kr/api/kihasa/file/download?seq=35307
  Korea intention 2018, never-married women, KIHASA report 2018-37, Table 11-10 (p. 321).
    https://www.kihasa.re.kr/api/kihasa/file/download?seq=21989
  Taiwan 2024, women without a spouse, MOHW Women's Living Conditions Survey, Table 3 (p. 3).
    https://www.mohw.gov.tw/dl-96609-c79fe586-f992-49e1-8ab8-add082022198.html

Outputs: research/data/survey_kr_tw_marriage_views.csv and, in analysis/SURVEYS/outputs, marry_japan.html,
marry_us_teens.html, marry_us_adults.html, marry_korea_attitude.html, marry_by_age.html
"""

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, outputs_dir
from common.plot_colors import age_color, sex_color
from common.plotting import write_html

DATA = REPO / "research" / "data"
OUT = outputs_dir("SURVEYS")
KR_URL = "https://www.kihasa.re.kr/api/kihasa/file/download?seq="
KR_YEARS = list(range(2008, 2025, 2))
KR_ATTITUDE = {
    (20, 29): [61.95, 59.25, 57.75, 51.18, 41.93, 33.48, 35.42, 35.06, 39.72],
    (30, 39): [60.78, 54.50, 52.54, 45.74, 40.67, 36.18, 42.25, 40.63, 43.93],
    (40, 49): [65.32, 60.00, 55.27, 50.63, 44.25, 41.85, 44.05, 42.32, 43.32],
    (50, 59): [76.59, 72.05, 70.66, 63.97, 59.81, 55.69, 55.31, 52.76, 52.33],
    (60, 69): [83.12, 81.17, 79.37, 72.57, 70.39, 67.77, 68.92, 66.77, 66.64],
}
KR_WOMEN_2018 = {(20, 24): 44.4, (25, 29): 55.7, (30, 34): 47.4, (35, 39): 31.6, (40, 44): 23.8}
KR_MEN_2018 = {(20, 24): 61.1, (25, 29): 60.1, (30, 34): 65.0, (35, 39): 51.2, (40, 44): 47.7}
KR_BANDS = [(19, 24), (25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]
# Intends to marry, without a spouse, both sexes: year -> (file, table, percent by KR_BANDS, men, women)
KR_NO_SPOUSE = {
    2021: ("20672", "Table 4-22, p. 116", [52.9, 60.0, 56.3, 45.3, 31.7, 19.9], 56.1, 43.4),
    2024: ("29627", "Table 4-19, p. 101", [66.6, 69.3, 69.3, 60.7, 37.8, 31.0], 68.1, 54.5),
}
TW_URL = "https://www.mohw.gov.tw/dl-96609-c79fe586-f992-49e1-8ab8-add082022198.html"
TW_WOMEN_2024 = {(15, 24): 54.3, (25, 34): 48.9, (35, 44): 24.4, (45, 54): 8.3, (55, 64): 2.6}
LEGEND = dict(orientation="h", x=0, y=-0.18)


def transcribed():
    def row(survey, country, year, sex, band, measure, denom, value, url, loc):
        return dict(survey=survey, country=country, year=year, sex=sex, age_low=band[0], age_high=band[1],
                    measure=measure, denominator=denom, value=value, unit="percent", n="", weighted="yes",
                    source_url=url, locator=loc)
    rows = [row("Social Survey (Statistics Korea)", "KOR", y, "both", b, "thinks people must or had better marry",
                "all marital statuses", v, KR_URL + "35307", "Table 3-3, p. 42")
            for b, vals in KR_ATTITUDE.items() for y, v in zip(KR_YEARS, vals)]
    for sex, vals in [("female", KR_WOMEN_2018), ("male", KR_MEN_2018)]:
        rows += [row("KIHASA fertility survey", "KOR", 2018, sex, b, "intends to marry", "never married", v,
                     KR_URL + "21989", "Table 11-10, p. 321") for b, v in vals.items()]
    for y, (seq, loc, vals, men, women) in KR_NO_SPOUSE.items():
        groups = [("both", b, v) for b, v in zip(KR_BANDS, vals)] + [("male", (19, 49), men), ("female", (19, 49), women)]
        rows += [row("KIHASA Family and Fertility Survey", "KOR", y, sex, b, "intends to marry", "without a spouse", v,
                     KR_URL + seq, loc) for sex, b, v in groups]
    rows += [row("Women's Living Conditions Survey", "TWN", 2024, "female", b, "intends to marry",
                 "without a spouse", v, TW_URL, "Table 3, p. 3") for b, v in TW_WOMEN_2024.items()]
    return pd.DataFrame(rows)


def panels(frames, bands, title, ytitle, x):
    """Women and men side by side, one line per age band, on a 0-100 axis."""
    fig = make_subplots(cols=2, subplot_titles=["Women", "Men"], shared_yaxes=True, horizontal_spacing=0.05)
    for col, sex in enumerate(["female", "male"], 1):
        for lo, hi in bands:
            s = frames[(frames.sex == sex) & (frames.age_low == lo) & (frames.age_high == hi)].sort_values("x")
            fig.add_trace(go.Scatter(x=s.x, y=s.value, name=f"{lo}–{hi}", legendgroup=str(lo), showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=age_color((lo, hi)), width=2.5),
                                     customdata=s.year,
                                     hovertemplate=f"{lo}–{hi}, " + "%{customdata}: %{y:.0f}%<extra></extra>"),
                          row=1, col=col)
    fig.update_yaxes(range=[0, 100])
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_xaxes(title_text=x)
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", legend=dict(title="Age", **LEGEND),
                      margin=dict(t=80, b=110))
    return fig


def lines(series, title, ytitle, xtitle):
    """series: (name, x, y, color)"""
    fig = go.Figure()
    for name, x, y, color in series:
        fig.add_trace(go.Scatter(x=x, y=y, name=name, mode="lines+markers", line=dict(color=color, width=2.5),
                                 hovertemplate=name + ", %{x}: %{y:.0f}%<extra></extra>"))
    fig.update_yaxes(title_text=ytitle, range=[0, 100])
    fig.update_xaxes(title_text=xtitle)
    fig.update_layout(template="plotly_white", title=title, hovermode="closest", legend=LEGEND,
                      margin=dict(t=70, b=110))
    return fig


def main():
    tr = transcribed()
    tr.to_csv(DATA / "survey_kr_tw_marriage_views.csv", index=False, encoding="utf-8", lineterminator="\n")

    jp = pd.read_csv(DATA / "survey_jnfs_marriage_intention.csv")
    jp = jp[jp.measure == "intends_to_marry"].assign(x=lambda d: d.year)
    write_html(panels(jp, [(20, 24), (25, 29), (30, 34), (35, 39), (40, 44)],
                      "Japan: never-married people who intend to marry some day, by age", "% intending to marry",
                      "Survey year"), OUT / "marry_japan.html")

    us = pd.read_csv(DATA / "survey_nsfg_expect_marry.csv")
    prob = us[us.measure.str.endswith("probably")]
    prob = prob.assign(x=prob.year.map(lambda p: (int(p[:4]) + int(p[5:]) + 1) / 2))
    fig = panels(prob, [(15, 19), (20, 24), (25, 29), (30, 34), (35, 39)],
                 "US: never-married people who think they will marry, by age", "% definitely or probably",
                 "Survey period")
    fig.update_xaxes(tickvals=[2012.5, 2014.5, 2016.5, 2018.5],
                     ticktext=["2011–13", "2013–15", "2015–17", "2017–19"])
    write_html(fig, OUT / "marry_us_adults.html")

    m = pd.read_csv(REPO / "analysis" / "time_use" / "intermediate" / "mtf_yearly_breakdowns.csv")
    m = m[(m.grade == 12) & (m.breakdown == "sex") & (m.measure == "expect_to_marry")]
    write_html(lines([(n, m.year[m.group == g], m.percent[m.group == g], sex_color(g))
                      for n, g in [("Girls", "Female"), ("Boys", "Male")]],
                     "US 12th graders who expect to marry", "% expecting to marry", "Survey year"),
               OUT / "marry_us_teens.html")

    write_html(lines([(f"{lo}–{hi}", KR_YEARS, v, age_color((lo, hi)) if lo < 50 else c)
                      for ((lo, hi), v), c in zip(KR_ATTITUDE.items(), [None] * 3 + ["#9a9a9a", "#5a5a5a"])],
                     "Korea: adults who think people should marry, by age", "% saying must or better to marry",
                     "Survey year"), OUT / "marry_korea_attitude.html")

    mid = lambda b: (b[0] + b[1] + 1) / 2
    jw = jp[(jp.sex == "female") & (jp.year == 2021) & (jp.age_high < 50) & ~((jp.age_low == 18) & (jp.age_high == 34))]
    uw = prob[(prob.sex == "female") & (prob.year == "2017-2019")]
    fig = go.Figure()
    for name, pts, color in [
            ("US 2017–19, think they will", {(a, b): v for a, b, v in zip(uw.age_low, uw.age_high, uw.value)}, "#1f77b4"),
            ("Japan 2021, intend to", {(a, b): v for a, b, v in zip(jw.age_low, jw.age_high, jw.value)}, "#d62728"),
            ("Taiwan 2024, intend to", TW_WOMEN_2024, "#2ca02c"),
            ("Korea 2018, intend to", KR_WOMEN_2018, "#9467bd")]:
        b = sorted(pts)
        fig.add_trace(go.Scatter(x=[mid(k) for k in b], y=[pts[k] for k in b], name=name, mode="lines+markers",
                                 line=dict(color=color, width=2.5), customdata=[f"{k[0]}–{k[1]}" for k in b],
                                 hovertemplate=name + ", age %{customdata}: %{y:.0f}%<extra></extra>"))
    fig.update_yaxes(title_text="% of unmarried women", range=[0, 100])
    fig.update_xaxes(title_text="Age (middle of band)")
    fig.update_layout(template="plotly_white", title="Unmarried women who intend or expect to marry, by age",
                      hovermode="closest", legend=LEGEND, margin=dict(t=70, b=130))
    write_html(fig, OUT / "marry_by_age.html")


if __name__ == "__main__":
    main()
