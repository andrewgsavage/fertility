"""South Korea, Taiwan and Austria: planned and wanted children by age, from official surveys and the census.

South Korea, transcribed from the sample-form releases:
  2015, 2020: 2020 release, table 6 (ever-married women by five-year age) and table 7 (by children born).
  2025: 2025 release, annex tables 4 (any plan or intention, by sex, age and marital status), 5 (children born) and
    6 (further children planned); shares and means calculated from the counts, 3 or more planned counted as 3.
  Childless women planning none, by age: KOSIS tables DT_1PF1509, DT_1PF2009 and DT_1PF2509, counts copied to
    browser/kosis_ever_married_childless_no_plan.csv.
Taiwan: Ministry of Health and Welfare survey of women aged 15-64, transcribed from the 2019 report, table 7, and the
  2024 report, table 9.
Austria: Statistik Austria Kinderwunsch tables (.ods) for 2012, 2016 and 2021, table 1 (women) and 3 (men, 2021).

Inputs: data_dir("SURVEYS")/census-wanting-children (at2012.ods, at2016.ods, at2021.ods; the kr*.pdf and
tw*_mohw.pdf files are the releases the numbers below were copied from).
Outputs: research/data/survey_census_wanting_children.csv, analysis/SURVEYS/outputs/kor_census_no_plan.html,
kor_census_expected_children.html, kor_census_childless_no_plan.html, twn_survey_want_none.html, aut_microcensus_want_none.html
"""

import re
import xml.etree.ElementTree as ET
import zipfile

import pandas as pd
import plotly.graph_objects as go

from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import age_color, age_on_scale, sex_color
from common.plotting import write_html

SRC = data_dir("SURVEYS") / "census-wanting-children"
KR20 = "https://kiri.or.kr/PDF/weeklytrend/20211206/trend20211206_8.pdf"
KR25 = "https://mods.go.kr/boardDownload.es?bid=203&list_no=448072&seq=8"
KOSIS = "https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId={}"
AT = "https://www.statistik.at/fileadmin/pages/438/Kinderwunsch_{}.ods"
TW = {2019: "https://www.mohw.gov.tw/dl-70424-2b1fccec-cca9-4201-817a-f4cbee2f6078.html",
      2024: "https://www.mohw.gov.tw/dl-96609-c79fe586-f992-49e1-8ab8-add082022198.html"}
BANDS = [(25, 29), (30, 34), (35, 39), (40, 44), (45, 49)]
# ever-married women: born, planned, expected, in BANDS order
KR_OLD = {
    2015: [(0.82, 0.90, 1.72), (1.21, 0.55, 1.76), (1.64, 0.18, 1.82), (1.79, 0.03, 1.83), (1.89, 0.00, 1.89)],
    2020: [(0.72, 0.73, 1.46), (1.03, 0.47, 1.51), (1.47, 0.17, 1.64), (1.70, 0.05, 1.74), (1.77, 0.01, 1.77)],
}
# women, children born to them, women planning 1, 2, 3 or more further children
KR_2025 = [(195768, 100837, 74402, 45621, 4330), (735588, 604553, 277538, 104074, 7380),
           (1049445, 1324052, 205150, 62716, 6516), (1447492, 2216223, 48442, 7499, 740),
           (1624552, 2742177, 38677, 6681, 740)]
# never married: people, of whom no plan or intention
KR_NEVER = {"female": [(2701883, 1253609), (1364138, 737649), (587908, 565079)],
            "male": [(2803773, 990582), (2088141, 834019), (1038109, 902242)]}
KR_CHILDLESS = {2015: 37.2, 2020: 52.8, 2025: 55.9}

# Taiwan, all women: % not wanting children, by ten-year age
TW_NONE = {(15, 24): (31.28, 45.90), (25, 34): (27.32, 37.40), (35, 44): (18.11, 25.95), (45, 54): (14.64, 21.19),
           (55, 64): (8.64, 11.97)}


def row(survey, country, year, sex, ages, measure, denom, value, unit, url, loc):
    return dict(survey=survey, country=country, year=year, sex=sex, age_low=ages[0], age_high=ages[1], measure=measure,
                denominator=denom, value=value, unit=unit, n="", weighted="yes", source_url=url, locator=loc)


def korea():
    name, ever = "Population and Housing Census, sample form", "ever-married women"
    rows = []
    for i, band in enumerate(BANDS):
        n, born, one, two, three = KR_2025[i]
        planned = (one + 2 * two + 3 * three) / n
        vals = {y: v[i] for y, v in KR_OLD.items()} | {2025: (born / n, planned, born / n + planned)}
        for y, v in vals.items():
            for m, x in zip(("children born", "further children planned", "expected children"), v):
                rows.append(row(name, "KOR", y, "female", band, m, ever, round(x, 2), "children",
                                KR25 if y == 2025 else KR20, "annex tables 5, 6" if y == 2025 else "table 6"))
    for sex, vals in KR_NEVER.items():
        for band, (n, none) in zip([(19, 29), (30, 39), (40, 49)], vals):
            rows.append(row(name, "KOR", 2025, sex, band, "no plan or intention to have children", "never married",
                            round(100 * none / n, 1), "percent", KR25, "annex table 4"))
    for y, x in KR_CHILDLESS.items():
        rows.append(row(name, "KOR", y, "female", (19 if y == 2025 else 15, 49), "plans no children",
                        "childless ever-married women", x, "percent", KR25 if y == 2025 else KR20,
                        "table 11" if y == 2025 else "table 7"))
    k = pd.read_csv(SRC / "browser" / "kosis_ever_married_childless_no_plan.csv")
    for x in k.itertuples():
        rows.append(row(name, "KOR", x.year, "female", tuple(map(int, x.age.split("-"))), "plans no children",
                        "childless ever-married women", round(100 * x.plan_no_children / x.childless_ever_married_women, 1),
                        "percent", KOSIS.format(x.table), x.table))
    return rows


def taiwan():
    return [row("Survey of the living conditions of women aged 15-64", "TWN", y, "female", band, "does not want children",
                "all", x, "percent", TW[y], "table 7" if y == 2019 else "table 9")
            for band, vals in TW_NONE.items() for y, x in zip(TW, vals)]


def ods_rows(year, sheet):
    t = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
    root = ET.fromstring(zipfile.ZipFile(SRC / f"at{year}.ods").read("content.xml"))
    tab = next(s for s in root.iter(t + "table") if s.get(t + "name") == sheet)
    for r in tab.iter(t + "table-row"):
        yield ["".join(c.itertext()).strip() for c in r if c.tag == t + "table-cell"]


def austria():
    rows = []
    for year, sheet, sex in [(2012, "1", "female"), (2016, "1", "female"), (2021, "1", "female"), (2021, "3", "male")]:
        for c in ods_rows(year, sheet):
            if not c or not re.fullmatch(r"\d\d-\d\d", c[0]):
                continue
            band = tuple(map(int, c[0].split("-")))
            num = [float(c[i].strip("()").replace(",", ".")) for i in (2, 7, 8)]
            for m, x, u in zip(("childless and wants none", "children born plus wanted", "children born"), num,
                               ("percent", "children", "children")):
                rows.append(row("Mikrozensus, questions on wanting children", "AUT", year, sex, band, m, "all", x, u,
                                AT.format(year), f"table {sheet}"))
    return rows


def lines(t, title, ytitle, years, zero=True, unit=""):
    fig = go.Figure()
    for band in filter(age_on_scale, sorted(set(zip(t.age_low, t.age_high)))):
        s, label = t[t.age_low == band[0]], f"{band[0]}–{band[1]}"
        fig.add_trace(go.Scatter(x=s.year, y=s.value, name=label, mode="lines+markers",
                                 line=dict(color=age_color(band), width=2.5),
                                 hovertemplate=label + ", %{x}: %{y}" + unit + "<extra></extra>"))
    fig.update_yaxes(title_text=ytitle, rangemode="tozero" if zero else "normal")
    fig.update_xaxes(title_text="Survey year", tickvals=years)
    fig.update_layout(template="plotly_white", title=title, hovermode="closest",
                      legend=dict(title="Age", orientation="h", x=0, y=-0.18), margin=dict(t=70, b=110))
    return fig


def main():
    t = pd.DataFrame(korea() + taiwan() + austria())
    t.to_csv(REPO / "research" / "data" / "survey_census_wanting_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    o = outputs_dir("SURVEYS")

    s = t[t.denominator == "never married"]
    fig = go.Figure()
    for sex, name in [("female", "Women"), ("male", "Men")]:
        g = s[s.sex == sex]
        fig.add_trace(go.Bar(x=[f"{a}–{b}" for a, b in zip(g.age_low, g.age_high)], y=g.value, name=name,
                             marker_color=sex_color(name), hovertemplate=name + ", %{x}: %{y}%<extra></extra>"))
    fig.update_yaxes(title_text="% with no plan or intention", range=[0, 100])
    fig.update_xaxes(title_text="Age")
    fig.update_layout(template="plotly_white", barmode="group", margin=dict(t=70, b=110),
                      title="South Korea: never-married people with no plan to have children, 2025",
                      legend=dict(orientation="h", x=0, y=-0.18))
    write_html(fig, o / "kor_census_no_plan.html")

    write_html(lines(t[t.measure == "expected children"], "South Korea: children born plus planned, ever-married women",
                     "Children per ever-married woman", [2015, 2020, 2025], zero=False),
               o / "kor_census_expected_children.html")
    k = t[(t.measure == "plans no children") & t.age_low.isin([25, 30, 35]) & (t.age_high < 49)]
    write_html(lines(k, "South Korea: childless married women who plan no children, by age", "% planning no children",
                     [2015, 2020, 2025], unit="%"), o / "kor_census_childless_no_plan.html")
    write_html(lines(t[t.country == "TWN"], "Taiwan: women who don't want children, by age", "% not wanting children",
                     [2019, 2024], unit="%"), o / "twn_survey_want_none.html")
    a = t[(t.country == "AUT") & (t.sex == "female") & (t.measure == "childless and wants none")]
    write_html(lines(a, "Austria: women who have no children and want none, by age", "% childless and wanting none",
                     [2012, 2016, 2021], unit="%"), o / "aut_microcensus_want_none.html")
    print(t[t.measure != "children born"].pivot_table(index=["country", "sex", "measure", "age_low"], columns="year",
                                                      values="value").to_string())


if __name__ == "__main__":
    main()
