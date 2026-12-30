"""Japan, China and Taiwan: share of 25-39s currently married, by education, sex and age, two dates; and Brazil,
share living in a union (marriage or cohabitation), both sexes.

Legal marriage in the three Asian series. University is bachelor's or more. The denominator excludes unknown marital
status and unknown education; in Japan also people still studying (the table gives education of graduates only).

Inputs (not tracked in git), data/NSO/marriage_by_education/:
  jp2010.csv       e-Stat 2010 census, industry etc. basic tabulation, table 10-1 (statInfId=000012989699)
  jp2020_11_1.xlsx e-Stat 2020 census, employment status etc. basic tabulation, table 11-1 (statInfId=000032201216)
  b0503a.html, b7.xls  China census 2010 and 2020, table 5-3 (long form, 10% sample):
                   https://www.stats.gov.cn/sj/pcsj/rkpc/6rp/html/B0503a.htm, .../7rp/zk/html/B0503.xls
  tw2015.csv, tw113.zip  Taiwan Ministry of the Interior household register, data.gov.tw datasets 32944 and 117988
  d3105.json, d10184.json  IBGE SIDRA tables 3105 (2010) and 10184 (2022)
Outputs: analysis/NSO/outputs/marriage_by_education_asia.{csv,html}, marriage_by_education_brazil.{csv,html};
women_by_education_asia.csv, women by low (lower secondary or less), medium (upper secondary) and high (tertiary) education.
"""

import csv
import io
import json
import re
import sys
import zipfile
from collections import defaultdict

import pandas as pd
import plotly.graph_objects as go
from bs4 import BeautifulSoup
from plotly.subplots import make_subplots

from common.plot_colors import EDU_HIGH, EDU_LOW, EDU_LOWER_MID, EDU_UPPER_MID, edu_colors
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

D = data_dir("NSO") / "marriage_by_education"
OUT = outputs_dir("NSO")
EDU = edu_colors(["Upper secondary or less", "Junior college", "University"])
LOW, JC, UNI = EDU
LOWER, UPPER = "Lower secondary or less", "Upper secondary"  # the two parts of LOW
LEVEL = {LOWER: "low", UPPER: "medium", JC: "high", UNI: "high"}
AGES = {"25": "25–29", "30": "30–34", "35": "35–39"}


def japan():
    out = []
    raw = (D / "jp2010.csv").read_bytes().decode("cp932")
    for r in csv.reader(io.StringIO(raw)):
        if len(r) > 18 and r[2] == "00000" and r[4].startswith("hai4.") and r[6] in ("danjo.0001", "danjo.0002"):
            age = re.search(r"(\d\d)～", r[10])
            m = int(r[4][-1])
            if age and age[1] in AGES and m in (1, 2, 3, 4):  # 5 is unknown
                v = [int(x) if x.isdigit() else 0 for x in r[11:20]]
                out += [("Japan", 2010, "MF"[int(r[6][-1]) - 1], age[1], e, m == 2, n) for e, n in
                        [(LOWER, v[2]), (UPPER, v[3]), (JC, v[4]), (UNI, v[5]), ("unknown", v[6])]]
    x = pd.read_excel(D / "jp2020_11_1.xlsx", header=None, dtype=str)
    x = x[(x[1] == "00000_全国") & x[2].isin(["1_男", "2_女"]) & x[3].str[0].isin(list("1234"))]
    for r in x.itertuples(index=False):
        age = re.search(r"_(\d\d)～", r[4])
        if age and age[1] in AGES:
            v = [int(c) if str(c).isdigit() else 0 for c in r[7:14]]  # primary, junior high, high, JC, uni, grad, unknown
            out += [("Japan", 2020, "M" if r[2][0] == "1" else "F", age[1], e, r[3][0] == "2", n) for e, n in
                    [(LOWER, v[0] + v[1]), (UPPER, v[2]), (JC, v[3]), (UNI, v[4] + v[5]), ("unknown", v[6])]]
    return out


CN_EDU = {"未上过学": LOWER, "学前教育": LOWER, "小学": LOWER, "初中": LOWER, "高中": UPPER, "大学专科": JC, "大学本科": UNI,
          "研究生": UNI, "硕士研究生": UNI, "博士研究生": UNI}


def china(rows, year):
    out, edu = [], None
    for r in rows:
        head = re.sub(r"\s", "", str(r[0])) if r else ""
        if head in CN_EDU or head == "总计":
            edu = CN_EDU.get(head)
        m = re.fullmatch(r"(25|30|35)-\d\d岁", head)
        if m and edu:
            v = [0 if str(c).strip() in ("", "nan") else int(float(c)) for c in r[1:16]]
            # total, M, F | never: t, M, F | married: t, M, F | divorced | widowed
            for s, i in (("M", 1), ("F", 2)):
                assert v[i] == v[i + 3] + v[i + 6] + v[i + 9] + v[i + 12], (year, head, edu, v)
                out += [("China", year, s, m[1], edu, True, v[i + 6]), ("China", year, s, m[1], edu, False, v[i] - v[i + 6])]
    return out


def china_both():
    s = BeautifulSoup((D / "b0503a.html").read_bytes().decode("gb18030", "replace"), "html.parser")
    h = [[c.get_text(strip=True) for c in r.find_all(["td", "th"])] for r in s.find_all("tr")]
    x = pd.read_excel(D / "b7.xls", header=None, dtype=str).values.tolist()
    return china(h, 2010) + china(x, 2020)


def tw_edu(e):
    for k, v in {"博": UNI, "碩": UNI, "大": UNI, "專": JC, "高": UPPER, "國": LOWER, "初": LOWER, "自": LOWER, "不識": LOWER,
                 "小": LOWER}.items():
        if e.startswith(k):
            return v


def taiwan():
    res = defaultdict(int)
    with open(D / "tw2015.csv", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        cols = []
        for i, c in enumerate(next(r)):
            p = c.split("_")
            if len(p) == 4 and p[3] == "人數":
                cols.append((i, p[0] == "有偶", tw_edu(p[1]), "M" if p[2] == "男" else "F"))
        for row in r:
            if row[3][:2] in AGES:
                for i, m, e, s in cols:
                    res[("Taiwan", 2015, s, row[3][:2], e, m)] += int(row[i] or 0) if row[i].strip().isdigit() else 0
    z = zipfile.ZipFile(D / "tw113.zip")
    with io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            a = row[5][:2]
            if a in AGES:
                res[("Taiwan", 2024, "M" if row[4] == "男" else "F", a, tw_edu(row[7]), row[6].startswith("有偶"))] += int(row[8] or 0)
    return [(*k, v) for k, v in res.items()]


def brazil():
    rows = []
    for name, year in (("d3105", 2010), ("d10184", 2022)):
        for res in json.loads((D / f"{name}.json").read_text(encoding="utf-8"))[0]["resultados"]:
            c = {k["id"]: next(iter(k["categoria"].items())) for k in res["classificacoes"]}
            if year == 2022 and c["2"][0] != "6794":  # both sexes
                continue
            v = next(iter(res["series"][0]["serie"].values()))
            rows.append(dict(year=year, union=c["464"][1], edu=c["1568"][1], age=c["58"][1], n=float(v) if v.replace(".", "").isdigit() else 0))
    d = pd.DataFrame(rows).pivot_table(index=["age", "edu", "year"], columns="union", values="n", aggfunc="sum").reset_index()
    d.columns = [str(c) for c in d.columns]

    u = next(c for c in d.columns if "iviam em uni" in c and "Não" not in c)
    d["pct"] = 100 * d[u] / d["Total"]
    return d


BR_EDU = {"Sem instrução e fundamental incompleto": ("Primary incomplete or less", EDU_LOW),
          "Fundamental completo e médio incompleto": ("Primary complete", EDU_LOWER_MID),
          "Médio completo e superior incompleto": ("Secondary complete", EDU_UPPER_MID),
          "Superior completo": ("Degree", EDU_HIGH)}


def brazil_chart(b):
    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.03, subplot_titles=[f"Ages {a}" for a in AGES.values()])
    for j, a in enumerate(AGES):
        for e, (label, color) in BR_EDU.items():
            x = b[b.age.str.startswith(a) & (b.edu == e)].sort_values("year")
            fig.add_trace(go.Scatter(x=x.year, y=x.pct, name=label, legendgroup=label, showlegend=j == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=8),
                                     hovertemplate=f"{label}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=1, col=j + 1)
    fig.update_xaxes(tickvals=[2010, 2022], range=[2008, 2024])
    fig.update_annotations(font_size=12)
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_layout(template="plotly_white", title=dict(text="Brazil: married or cohabiting, by education", x=0.01), hovermode="closest",
                      margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.12, x=0))
    write_html(fig, OUT / "marriage_by_education_brazil.html")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = pd.DataFrame(japan() + china_both() + taiwan(), columns=["country", "year", "sex", "age", "edu", "married", "n"])
    k = ["country", "year", "sex", "age"]
    unk = d.assign(u=d.edu.eq("unknown") * d.n).groupby(k)[["u", "n"]].sum()
    print("Japan unknown education, % of graduates\n", (100 * unk.u / unk.n).loc["Japan"].unstack("year").round(1).to_string())
    uu = d[(d.country == "Japan") & (d.edu == "unknown")].groupby(["year", "sex", "age"])[["married", "n"]].apply(lambda g: 100 * g.n[g.married].sum() / g.n.sum())
    print("married among unknown\n", uu.unstack("year").round(1).to_string())
    d = d[d.edu != "unknown"]
    w = d[d.sex == "F"].assign(level=d.edu.map(LEVEL)).groupby(["country", "year", "age", "level"], as_index=False).n.sum()
    w["share"] = (100 * w.n / w.groupby(["country", "year", "age"]).n.transform("sum")).round(2)
    w.assign(age=w.age.map(AGES)).to_csv(OUT / "women_by_education_asia.csv", index=False)
    d = d.assign(edu=d.edu.replace({LOWER: LOW, UPPER: LOW}))
    g = d.assign(m=d.married * d.n).groupby([*k, "edu"])[["m", "n"]].sum()
    g["pct"] = 100 * g.m / g.n
    g["share_of_group"] = 100 * g.n / g.groupby(level=k).n.transform("sum")
    g = g.round(1).reset_index()
    g["age"] = g.age.map(AGES)
    g.drop(columns="m").to_csv(OUT / "marriage_by_education_asia.csv", index=False)
    print(g.pivot_table(index=["country", "sex", "age", "edu"], columns="year", values="pct").to_string())
    print(g[g.age == "30–34"].pivot_table(index=["country", "sex", "edu"], columns="year", values="share_of_group").to_string())
    b = brazil()
    b[["age", "edu", "year", "pct"]].round(1).to_csv(OUT / "marriage_by_education_brazil.csv", index=False)
    print(b.pivot_table(index=["age", "edu"], columns="year", values="pct").round(1).to_string())

    brazil_chart(b)
    cs = ["Japan", "China", "Taiwan"]
    fig = make_subplots(rows=2, cols=3, shared_yaxes=True, horizontal_spacing=0.03, vertical_spacing=0.1,
                        subplot_titles=[f"{c}, {s}" for s in ("women", "men") for c in cs])
    for i, s in enumerate("FM"):
        for j, c in enumerate(cs):
            for e, color in EDU.items():
                x = g[(g.country == c) & (g.sex == s) & (g.age == "30–34") & (g.edu == e)].sort_values("year")
                fig.add_trace(go.Scatter(x=x.year, y=x.pct, name=e, legendgroup=e, showlegend=i == j == 0, mode="lines+markers",
                                         line=dict(color=color, width=2), marker=dict(size=8),
                                         hovertemplate=f"{c}, {e.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=i + 1, col=j + 1)
            years = sorted(g[g.country == c].year.unique())
            fig.update_xaxes(tickvals=years, range=[years[0] - 2, years[-1] + 2], row=i + 1, col=j + 1)
    fig.update_annotations(font_size=12)
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    fig.update_layout(template="plotly_white", title=dict(text="Ages 30–34: married, by education", x=0.01), hovermode="closest",
                      margin=dict(t=80, r=20, l=50, b=60), legend=dict(orientation="h", y=-0.08, x=0))
    write_html(fig, OUT / "marriage_by_education_asia.html")


if __name__ == "__main__":
    main()
