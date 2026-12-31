"""Japan: share married by own annual income, sex and age, 2002-2022; France: share living in a couple by education.

Japan is JILPT's tabulation of the Employment Status Survey, read from the text of three PDFs. Legal marriage; people
in education are left out. Income bands are nominal yen. JILPT prints no sample sizes, so bands where the shares jump
about (MAX_BAND) are kept in the CSV but not charted.

Inputs (not tracked in git), data/NSO/coupling_by_income/:
  jilpt_0144.pdf     https://www.jil.go.jp/institute/siryo/2014/documents/0144.pdf (2012, table 1-5)
  jilpt_0217.pdf     https://www.jil.go.jp/institute/siryo/2019/documents/217.pdf (2017, table 1-5; men 30-34, 2002-17, table A1-1)
  jilpt_0296_01.pdf  https://www.jil.go.jp/institute/siryo/2025/documents/0296_01.pdf (2022, table 1-3-1)
  ip1937.xlsx        https://www.insee.fr/fr/statistiques/6799089, data of figures 3a and 3c
Outputs: analysis/NSO/outputs/marriage_by_income_japan.{csv,html}, marriage_by_income_japan_ages.html,
  marriage_by_income_japan_by_year.html,
  coupling_by_education_france.{csv,html}, coupling_by_education_france_2009.html,
  coupling_by_education_france_by_year.html
"""

import re
import sys

import pandas as pd
import plotly.graph_objects as go
from openpyxl import load_workbook
from plotly.subplots import make_subplots
from pypdf import PdfReader

from common.paths import data_dir, outputs_dir
from common.plot_colors import NO_INCOME_LINE, PERIOD_RECENT_CAXIS, edu_colors, income_colors, period_axis, period_color
from common.plotting import write_html

D = data_dir("NSO") / "coupling_by_income"
OUT = outputs_dir("NSO")

ROWS = {"全体": "All", "無業計": "Not in work", "有業計": "In work", "正社員（役員含む）": "Regular employee",
        "非典型雇用": "Non-regular employee"}
BANDS = {"50万円未満": "Under 0.5", "50-99": "0.5–1", "100-149": "1–1.5", "150-199": "1.5–2", "200-249": "2–2.5",
         "250-299": "2.5–3", "300-399": "3–4", "400-499": "4–5", "500-599": "5–6", "600-699": "6–7", "700-799": "7–8",
         "800-899": "8–9", "900万円以上": "9 or more"}
ORDER = list(BANDS.values())
VALUE = re.compile(r"\d{1,2}\.\d|－")
AGES = ["15–19", "20–24", "25–29", "30–34", "35–39", "40–44", "45–49", "50–54"]
SEXES = ["Women", "Men"]
MAX_BAND = {"Women": "5–6", "Men": "7–8"}
MAX_BAND_AGES = {"Women": "5–6", "Men": "5–6"}


def label(line):
    s = line.strip()
    if "50万円未満" in s:
        return "Under 0.5", s.split("50万円未満", 1)[1]
    for k, v in BANDS.items():
        m = re.match(re.escape(k) + r"(?:万円)?(?:\*1)?\s*", s)
        if m:
            return v, s[m.end():]
    for k, v in ROWS.items():
        if s.startswith(k):
            return v, s[len(k):]
    return None, ""


def page(name, number):
    """Text of one PDF page, numbered from 1."""
    return PdfReader(D / name).pages[number - 1].extract_text()


def table(name, number, heading, year, n_ages):
    """Rows of the marital-status table on one page: n_ages values for men, then for women."""
    text = page(name, number)
    assert heading in text, (name, number)
    out = []
    for line in text.splitlines():
        group, rest = label(line)
        v = VALUE.findall(rest)
        if not group:
            continue
        if len(v) == 2 * n_ages - 1 and group == "9 or more":  # a blank cell in the women's half (2017)
            v = v[:n_ages]
        assert len(v) in (n_ages, 2 * n_ages), (name, line)
        out += [(year, "Men" if i < n_ages else "Women", AGES[i % n_ages], group, float(x)) for i, x in enumerate(v) if x != "－"]
    missing = (set(ROWS.values()) | set(ORDER)) - {r[3] for r in out}
    assert not missing, (name, missing)
    return out


def men_30_34_history():
    text = page("jilpt_0217.pdf", 159)
    assert "付表１－１" in text
    out = []
    for line in text.splitlines():
        group, rest = label(line)
        v = re.findall(r"\d{1,2}\.\d|-(?=\s|$)", rest)
        if group and len(v) == 4:
            out += [(y, "Men", "30–34", group, float(x)) for y, x in zip((2002, 2007), v) if x != "-"]
    return out


def japan():
    d = pd.DataFrame(table("jilpt_0144.pdf", 14, "図表１－５", 2012, 6) + table("jilpt_0217.pdf", 17, "図表１－５", 2017, 7)
                     + table("jilpt_0296_01.pdf", 29, "図表１－３－１", 2022, 8) + men_30_34_history(),
                     columns=["year", "sex", "age", "group", "pct"])
    assert not d.duplicated(["year", "sex", "age", "group"]).any()
    return d.sort_values(["sex", "age", "group", "year"])


def add_lines(fig, d, sex, age, last, colors, row, col, seen):
    bands = ORDER[: ORDER.index(last) + 1]
    for y, color in colors.items():
        x = d[(d.sex == sex) & (d.age == age) & (d.year == y) & d.group.isin(bands)].set_index("group").pct.reindex(bands).dropna()
        if x.empty:
            continue
        fig.add_trace(go.Scatter(x=list(x.index), y=x.values, name=str(y), legendgroup=str(y), showlegend=y not in seen,
                                 legendrank=y, mode="lines+markers", line=dict(color=color, width=2), marker=dict(size=8, color=color),
                                 hovertemplate=f"{sex} {age}, {y}, ¥%{{x}} million: %{{y:.1f}}%<extra></extra>"), row=row, col=col)
        seen.add(y)
    fig.update_xaxes(categoryorder="array", categoryarray=bands, row=row, col=col)


def layout(fig, title, bottom, legend_y):
    fig.update_annotations(font_size=12)
    fig.update_yaxes(ticksuffix="%", range=[0, 100], dtick=20)
    fig.update_layout(template="plotly_white", title=dict(text=title, x=0.01), hovermode="closest",
                      margin=dict(t=80, r=20, l=50, b=bottom), legend=dict(orientation="h", y=legend_y, x=0))


def japan_charts(d):
    years = sorted(d.year.unique())
    colors = {y: period_color(int(y), period_axis(min(years), max(years))) for y in years}
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[f"Japan, {s.lower()} 30–34" for s in SEXES])
    seen = set()
    for j, s in enumerate(SEXES):
        add_lines(fig, d, s, "30–34", MAX_BAND[s], colors, 1, j + 1, seen)
    fig.update_xaxes(title_text="Own annual income, million yen")
    layout(fig, "Married, by own income", 110, -0.28)
    write_html(fig, OUT / "marriage_by_income_japan.html")

    ages = ["25–29", "30–34", "35–39"]
    fig = make_subplots(rows=2, cols=3, shared_yaxes=True, shared_xaxes=True, horizontal_spacing=0.03, vertical_spacing=0.09,
                        subplot_titles=[f"Japan, {s.lower()} {a}" for s in SEXES for a in ages])
    seen = set()
    for i, s in enumerate(SEXES):
        for j, a in enumerate(ages):
            add_lines(fig, d, s, a, MAX_BAND_AGES[s], {y: colors[y] for y in (2012, 2017, 2022)}, i + 1, j + 1, seen)
    fig.update_xaxes(title_text="Own annual income, million yen", row=2)
    layout(fig, "Married, by own income and age", 110, -0.17)
    write_html(fig, OUT / "marriage_by_income_japan_ages.html")
    by_year(d, ages)


def by_year(d, ages):
    """The same shares with a line per income band. A band has the same color in every panel."""
    bands = ORDER[: ORDER.index(MAX_BAND["Men"]) + 1]
    lines = {b: dict(color=c) for b, c in income_colors(bands).items()} | {"Not in work": NO_INCOME_LINE}
    fig = make_subplots(rows=2, cols=3, shared_yaxes=True, horizontal_spacing=0.05, vertical_spacing=0.12,
                        subplot_titles=[f"Japan, {s.lower()} {a}" for s in SEXES for a in ages])
    for i, s in enumerate(SEXES):
        for j, a in enumerate(ages):
            top = (MAX_BAND if a == "30–34" else MAX_BAND_AGES)[s]
            for n, b in enumerate([*reversed(bands), "Not in work"]):
                x = d[(d.sex == s) & (d.age == a) & (d.group == b)].sort_values("year")
                if b in bands and bands.index(b) > bands.index(top):
                    continue
                name = b if b == "Not in work" else f"¥{b} million"
                fig.add_trace(go.Scatter(x=x.year, y=x.pct, name=b, legendgroup=b, legendrank=n, mode="lines+markers",
                                         showlegend=s == "Men" and a == "30–34", line=dict(width=2, **lines[b]), marker=dict(size=6),
                                         hovertemplate=f"{s} {a}, {name}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=i + 1, col=j + 1)
    fig.update_xaxes(tickvals=[2002, 2007, 2012, 2017, 2022], ticktext=["2002", "", "2012", "", "2022"], range=[2001, 2023])
    layout(fig, "Married, by year and own income", 40, 1)
    fig.update_layout(legend=dict(orientation="v", x=1.02, y=1, title="Million yen"))
    write_html(fig, OUT / "marriage_by_income_japan_by_year.html")


FR_EDU = ["No diploma", "Lower secondary", "Vocational", "Baccalauréat", "2 years higher", "3+ years higher"]


def france():
    """Figures 3a (everyone, 1990 and 2019) and 3c (not immigrants, 2009 and 2019): [sex,] year, six education levels."""
    out = []
    wb = load_workbook(D / "ip1937.xlsx", data_only=True)
    for sheet, who in (("Figure 3a", "Everyone"), ("Figure 3c", "Not immigrants")):
        sex = None
        for r in wb[sheet].iter_rows(values_only=True):
            r = [c for c in r if c is not None]
            if r and r[0] in ("Femmes", "Hommes"):
                sex, r = {"Femmes": "Women", "Hommes": "Men"}[r[0]], r[1:]
            if sex and len(r) == 7:
                out += [(who, int(r[0]), sex, e, round(float(v), 1)) for e, v in zip(FR_EDU, r[1:])]
    assert len(out) == 48, len(out)
    return pd.DataFrame(out, columns=["who", "year", "sex", "edu", "pct"])


def france_chart(f, who, title, name):
    f = f[f.who == who]
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[f"France, {s.lower()} 30–39" for s in SEXES])
    for j, s in enumerate(SEXES):
        for y in sorted(f.year.unique()):
            x, color = f[(f.sex == s) & (f.year == y)], period_color(int(y), PERIOD_RECENT_CAXIS)
            fig.add_trace(go.Scatter(x=x.edu, y=x.pct, name=str(y), legendgroup=str(y), showlegend=j == 0, mode="lines+markers",
                                     line=dict(color=color, width=2), marker=dict(size=8),
                                     hovertemplate=f"{s}, {y}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=1, col=j + 1)
    layout(fig, title, 110, -0.28)
    write_html(fig, OUT / name)


def france_by_year(f):
    colors = edu_colors(FR_EDU)
    groups = [(w, s) for w in ("Everyone", "Not immigrants") for s in SEXES]
    fig = make_subplots(rows=2, cols=2, shared_yaxes=True, horizontal_spacing=0.05, vertical_spacing=0.13,
                        subplot_titles=[f"France, {s.lower()} 30–39, {w.lower()}" for w, s in groups])
    for n, (w, s) in enumerate(groups):
        for i, e in enumerate(reversed(FR_EDU)):
            x = f[(f.who == w) & (f.sex == s) & (f.edu == e)].sort_values("year")
            fig.add_trace(go.Scatter(x=x.year, y=x.pct, name=e, legendgroup=e, legendrank=i, showlegend=n == 0, mode="lines+markers",
                                     line=dict(color=colors[e], width=2), marker=dict(size=7),
                                     hovertemplate=f"{s}, {w.lower()}, {e}, %{{x}}: %{{y:.1f}}%<extra></extra>"), row=n // 2 + 1, col=n % 2 + 1)
    fig.update_xaxes(tickvals=[1990, 2009, 2019], range=[1988, 2021])
    layout(fig, "Living with a partner, by year and education", 40, 1)
    fig.update_layout(legend=dict(orientation="v", x=1.02, y=1, title="Highest diploma"))
    write_html(fig, OUT / "coupling_by_education_france_by_year.html")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    d = japan()
    d.to_csv(OUT / "marriage_by_income_japan.csv", index=False)
    japan_charts(d)
    p = d[d.age.isin(["25–29", "30–34", "35–39"])].pivot_table(index=["age", "sex", "group"], columns="year", values="pct")
    p["2012-22"] = p[2022] - p[2012]
    print(p.reindex([*ROWS.values(), *ORDER], level="group").round(1).to_string())
    f = france()
    f.to_csv(OUT / "coupling_by_education_france.csv", index=False)
    france_chart(f, "Everyone", "Living with a partner, by education", "coupling_by_education_france.html")
    france_chart(f, "Not immigrants", "Living with a partner, by education, people who are not immigrants",
                 "coupling_by_education_france_2009.html")
    france_by_year(f)
    print(f.pivot_table(index=["who", "sex", "edu"], columns="year", values="pct", sort=False))


if __name__ == "__main__":
    main()
