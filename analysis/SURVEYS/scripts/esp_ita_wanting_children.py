"""Spain and Italy: women who want or intend no children, by age.

Spain: INE Encuesta de Fecundidad 2018 and 2025, women's individual microdata. DESEOHIJOS (would you like, or have
  liked, to have children) is asked of women with no children who aren't pregnant; weights in FACTOR. Many who answer no
  also say they intend to have children, so the charts count only those who want none and intend none.
  1999 is a fixed-width file with the same question (positions in its record design). The intention question was about any
  time in the future in 1999, and within three years or later in 2018 (yes/no) and 2025 (four answers, 1-2 are yes).
Italy: Istat, Famiglie e soggetti sociali 2003 and 2024, workbook tables 1.2 and 2.2 (thousands): women and men who
  don't intend a child within three years and probably or certainly not later, over everyone in the age group. The chart adds
  2016 from the public-use microdata, on the same measure (istat_public_use.py, run first).

Inputs: data_dir("SURVEYS")/ine_ef2025/{2018,2025}/Mujeres_Individual.zip,
data_dir("SURVEYS")/spain-2026-12-29/ine1999/datos/ffecuano.txt (from datos_fecun_99.zip), and
data_dir("SURVEYS")/marriage-children-desire-europe/istat_tavole_intfec.xlsx.
Outputs: research/data/survey_esp_ita_wanting_children.csv, analysis/SURVEYS/outputs/esp_childless_want_none.html,
esp_all_want_none.html, ita_intend_none.html
"""

import io
import zipfile

import openpyxl
import pandas as pd
import plotly.graph_objects as go
from census_wanting_children import lines, row

from common.paths import REPO, data_dir, outputs_dir
from common.plot_colors import sex_color
from common.plotting import write_html

ES = "https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736177006&menu=resultados&idp=1254735573002"
IT = "https://www.istat.it/comunicato-stampa/intenzioni-di-fecondita/"
ES99 = "https://www.ine.es/ftp/microdatos/fecun/datos_fecun_99.zip"
STRICT = "wants no children and doesn't intend any"
BANDS = [(18, 24), (25, 29), (30, 34), (35, 39), (40, 44)]
PUBLISHED = {2018: 12.3, 2025: 15.5}  # INE press release: women 18-55 whose desired number is zero


def stated(d, year):
    """Rows on childless women's wishes and intentions: d has age, w (weight), asked, no and intends."""
    rows, strict = [], d.no & ~d.intends
    url, loc = (ES99, "microdata ffecuano.txt, DESEOHIJ, HIJOSFUT") if year == 1999 else (
        ES, "microdata, DESEOHIJOS, INTENHIJOS, INTENHIJOSDESP")
    for band in BANDS + ([(23, 27), (28, 32)] if year == 2018 else []):
        m = d.age.between(*band)
        for measure, denom, of, x in (
                (STRICT, "childless women", m & d.asked, strict),
                ("childless, wants none and doesn't intend any", "all", m, strict),
                ("intends children", "childless women who want none", m & d.no, d.intends)):
            r = row("INE Encuesta de Fecundidad", "ESP", year, "female", band, measure, denom,
                    round(100 * d.w[of & x].sum() / d.w[of].sum(), 1), "percent", url, loc)
            rows.append(r | {"n": int(of.sum())})
        if year == 1999:
            for measure, denom, of, x in (("wants no children", "childless women", m & d.asked, d.no),
                                          ("childless and wants none", "all", m, d.no)):
                r = row("INE Encuesta de Fecundidad", "ESP", year, "female", band, measure, denom,
                        round(100 * d.w[of & x].sum() / d.w[of].sum(), 1), "percent", url, loc)
                rows.append(r | {"n": int(of.sum())})
    return rows


def spain_1999():
    f = data_dir("SURVEYS") / "spain-2026-12-29" / "ine1999" / "datos" / "ffecuano.txt"
    d = pd.read_fwf(f, colspecs=[(24, 27), (892, 893), (917, 918), (925, 936)], names=["age", "want", "future", "w"],
                    encoding="latin1", dtype=str, header=None)
    want = d.want.fillna("")
    return stated(pd.DataFrame(dict(age=d.age.astype(int), w=d.w.astype(float) / 1e6, asked=want.isin(["1", "2"]),
                                    no=want == "2", intends=d.future == "1")), 1999)


def spain():
    name, loc, rows = "INE Encuesta de Fecundidad", "microdata, DESEOHIJOS, NHBIOADOP, NDESEOHIJO", []
    for year in PUBLISHED:
        z = zipfile.ZipFile(data_dir("SURVEYS") / "ine_ef2025" / str(year) / "Mujeres_Individual.zip")
        f = next(n for n in z.namelist() if n.endswith((".csv", ".tab")))
        d = pd.read_csv(io.BytesIO(z.read(f)), sep="\t", dtype=str, encoding="latin1",
                        usecols=["FACTOR", "EDAD", "NHBIOADOP", "DESEOHIJOS", "NDESEOHIJO", "INTENHIJOS", "INTENHIJOSDESP"])
        w, age = d.FACTOR.astype(float), d.EDAD.astype(int)
        asked, none = d.DESEOHIJOS.isin(["1", "6"]), d.DESEOHIJOS == "6"
        yes = ["1"] if year == 2018 else ["1", "2"]
        rows += stated(pd.DataFrame(dict(age=age, w=w, asked=asked, no=none, intends=d.INTENHIJOS.isin(yes)
                                         | d.INTENHIJOSDESP.isin(yes))), year)
        childless, desired = d.NHBIOADOP.astype(float) == 0, d.NDESEOHIJO.astype(float)
        assert round(100 * w[desired == 0].sum() / w.sum(), 1) == PUBLISHED[year]
        for band in BANDS + ([(23, 27), (28, 32)] if year == 2018 else []):  # 30-34 and 35-39 seven years earlier
            m = age.between(*band)
            tot = w[m].sum()
            for measure, denom, x, unit, n in (
                ("wants no children", "childless women", 100 * w[m & none].sum() / w[m & asked].sum(), "percent",
                 (m & asked).sum()),
                ("childless and wants none", "all", 100 * w[m & none].sum() / tot, "percent", m.sum()),
                ("childless and wants children", "all", 100 * w[m & (d.DESEOHIJOS == "1")].sum() / tot, "percent", m.sum()),
                ("childless", "all", 100 * w[m & childless].sum() / tot, "percent", m.sum()),
                ("desired number of children", "all", (w * desired)[m].sum() / tot, "children", m.sum())):
                r = row(name, "ESP", year, "female", band, measure, denom, round(x, 2 if unit == "children" else 1), unit, ES, loc)
                rows.append(r | {"n": int(n)})
    return rows


def italy():
    wb = openpyxl.load_workbook(data_dir("SURVEYS") / "marriage-children-desire-europe" / "istat_tavole_intfec.xlsx",
                                data_only=True)
    now, later = (list(wb[s].iter_rows(values_only=True)) for s in ("1.2", "2.2"))
    rows = []
    for sex, start in (("male", 6), ("female", 12)):
        for i in range(start, start + 3):
            assert now[i][1] == later[i][1]
            band = tuple(map(int, now[i][1].split("-")))
            for year, c in ((2024, 2), (2003, 8)):
                # columns from c: no answer, certainly not, probably not, probably, certainly, total
                assert abs(now[i][c + 1] + now[i][c + 2] - later[i][c + 5]) <= 2
                for measure, k in (("certainly", (1,)), ("probably", (2,)), ("probably or certainly", (1, 2))):
                    x = 100 * sum(later[i][c + j] for j in k) / now[i][c + 5]
                    rows.append(row("Istat Famiglie e soggetti sociali", "ITA", year, sex, band,
                                    f"intends no (more) children, {measure}", "all", round(x, 1), "percent", IT, "tables 1.2, 2.2"))
    return rows


def main():
    t = pd.DataFrame(spain_1999() + spain() + italy())
    t.to_csv(REPO / "research" / "data" / "survey_esp_ita_wanting_children.csv", index=False, encoding="utf-8",
             lineterminator="\n")
    o, es = outputs_dir("SURVEYS"), t[(t.country == "ESP") & ~t.age_low.isin([23, 28])]
    years = [1999, 2018, 2025]
    write_html(lines(es[es.measure == STRICT], "Spain: childless women who want and intend no children, by age",
                     "% of childless women", years, unit="%"), o / "esp_childless_want_none.html")
    write_html(lines(es[es.measure == "childless, wants none and doesn't intend any"],
                     "Spain: women who have no children and want and intend none, by age", "% of all women", years, unit="%"),
               o / "esp_all_want_none.html")

    t16 = pd.read_csv(REPO / "research" / "data" / "survey_istat_intend_none.csv").query("denominator == 'all'")
    s = pd.concat([t[t.country == "ITA"], t16])
    s = s[(s.sex == "female") & s.measure.str.endswith("probably or certainly")]
    fig = go.Figure()
    for year, color in ((2003, "#c4c4c4"), (2016, "#8a8a8a"), (2024, sex_color("Women"))):
        g = s[s.year == year]
        fig.add_trace(go.Bar(x=[f"{a}–{b}" for a, b in zip(g.age_low, g.age_high)], y=g.value, name=str(year),
                             marker_color=color, hovertemplate=f"{year}, " + "%{x}: %{y}%<extra></extra>"))
    fig.update_yaxes(title_text="% of all women", range=[0, 100])
    fig.update_xaxes(title_text="Age")
    fig.update_layout(template="plotly_white", barmode="group", margin=dict(t=70, b=110),
                      title="Italy: women who intend no children, or no more, by age, 2003, 2016 and 2024",
                      legend=dict(orientation="h", x=0, y=-0.18))
    write_html(fig, o / "ita_intend_none.html")
    print(t.pivot_table(index=["country", "sex", "measure", "denominator", "age_low"], columns="year", values="value").to_string())
    print(es.groupby(["denominator", "year"]).n.agg(["min", "max"]))


if __name__ == "__main__":
    main()
