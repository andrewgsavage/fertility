"""Spain, Switzerland, Chile and Canada: no partner, a partner living elsewhere, or living with a partner, by age and sex.

Spain: INE Encuesta de Fecundidad 2018 and 2025, individual microdata, SITSENTI, weighted by FACTOR. The women's shares
  match INE's published tables 30199 and 83389.
Switzerland: Federal Statistical Office, Families and Generations Survey, chart labels: 2013 (Familien in der Schweiz 2017,
  G3.1, p. 18), 2018 (asset 10467788, G1) and 2023 (asset 32646267, G1).
Chile: INJUV Encuesta Nacional de Juventud 2012-2025, individual microdata, weighted. The 2015 file has no answer labels;
  its codes are the 2012 ones. Other answers, "separated" and non-response are left out.
Canada: General Social Survey (Family), research/data/survey_canada_living_apart.csv, made by canada_breakups.py.
Intervals are 95%, from the effective sample size under the weights (Kish); they ignore clustering.

Inputs: data_dir("SURVEYS")/ine_ef2025/{2018,2025}, data_dir("SURVEYS")/desire-cross-national/chile
Outputs: analysis/SURVEYS/outputs/no_partner.csv, no_partner_25_34.html, no_partner_20_24.html
"""

import io
import warnings
import zipfile

import pandas as pd
import pandas.io.stata as stata
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("SURVEYS")
SRC = data_dir("SURVEYS")
STATUS = {"none": ("No partner", "#7b3294"), "elsewhere": ("Partner living elsewhere", "#e08214"),
          "together": ("Living with a partner", "#1b7837")}
# (year, sex, age): no partner, partner elsewhere, partner in the household
SWISS = {(2013, "Men", "18–24"): (57.1, 36.9, 6.0), (2013, "Women", "18–24"): (42.1, 38.0, 19.9),
         (2013, "Men", "25–34"): (24.6, 17.7, 57.7), (2013, "Women", "25–34"): (16.5, 13.1, 70.4),
         (2018, "Men", "18–24"): (62.4, 29.5, 8.1), (2018, "Women", "18–24"): (44.0, 39.4, 16.6),
         (2018, "Men", "25–34"): (28.6, 22.6, 48.8), (2018, "Women", "25–34"): (19.9, 16.1, 64.0),
         (2023, "Men", "18–24"): (68.6, 24.3, 7.2), (2023, "Women", "18–24"): (55.7, 32.8, 11.5),
         (2023, "Men", "25–34"): (35.7, 17.6, 46.6), (2023, "Women", "25–34"): (24.5, 13.2, 62.3)}
OLD = {1: "none", 2: "elsewhere", 3: "elsewhere", 4: "elsewhere", 5: "together", 6: "elsewhere"}
NEW = {1: "none", 2: "elsewhere", 3: "elsewhere", 4: "elsewhere", 5: "elsewhere", 6: "together", 7: "together",
       8: "together", 9: "elsewhere"}
CHILE = {2012: ("BBDD J*2012.dta", "EDAD_EXACTA", "SEXO", "Z2", "PONDERADOR", OLD),
         2015: ("BBDD J*2015.dta", "EDAD", "SEXO", "P82", "PESO", OLD),
         2018: ("BBDD J*2018.dta", "EDAD", "SEXO", "P88", "PONDERADOR", NEW),
         2022: ("*Encuesta J*venes.dta", "EDAD", "SEXO", "P53", "PONDERADOR", NEW),
         2025: ("Base Final 2025 2.dta", "edad_sel_fin", "sexo_fct", "m7_p43", "pond", NEW)}
PANELS = {"no_partner_25_34": ("late twenties and early thirties", {"Spain": "25–34", "Switzerland": "25–34", "Chile": "25–29", "Canada": "25–34"}),
          "no_partner_20_24": ("early twenties", {"Spain": "20–24", "Switzerland": "18–24", "Chile": "20–24", "Canada": "20–24"})}


def shares(d, country, year, bands):
    """d has sex, age, w and status; status is missing for answers left out."""
    d = d.dropna(subset=["status", "w"])
    for (lo, hi) in bands:
        for sex in ("Women", "Men"):
            g = d[(d.sex == sex) & d.age.between(lo, hi)]
            w = g.w / g.w.sum()
            for s in STATUS:
                p = w[g.status == s].sum()
                yield country, year, sex, f"{lo}–{hi}", s, 100 * p, 196 * (p * (1 - p) * (w**2).sum()) ** 0.5, len(g)


def spain():
    for year in (2018, 2025):
        for sex, name in (("Women", "Mujeres"), ("Men", "Hombres")):
            z = zipfile.ZipFile(SRC / "ine_ef2025" / str(year) / f"{name}_Individual.zip")
            f = next(n for n in z.namelist() if n.endswith((".csv", ".tab")))
            d = pd.read_csv(io.BytesIO(z.read(f)), sep="\t", dtype=str, encoding="latin1", usecols=["EDAD", "FACTOR", "SITSENTI"])
            d = pd.DataFrame({"sex": sex, "age": d.EDAD.astype(int), "w": d.FACTOR.astype(float),
                              "status": d.SITSENTI.map({"1": "none", "2": "together", "3": "elsewhere"})})
            yield from (r for r in shares(d, "Spain", year, [(20, 24), (25, 34), (35, 44)]) if r[2] == sex)


class Latin1Reader(stata.StataReader):
    """The files say they are UTF-8 but some labels are Latin-1."""

    def _read_header(self):
        super()._read_header()
        self._encoding = "latin-1"


def chile():
    folder = SRC / "desire-cross-national" / "chile"
    for year, (pattern, age, sex, status, weight, codes) in CHILE.items():
        path = next(folder.rglob(pattern))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UnicodeWarning)
            d = Latin1Reader(path, convert_categoricals=False).read(columns=[age, sex, status, weight])
        d = pd.DataFrame({"sex": d[sex].map({1: "Men", 2: "Women"}), "age": pd.to_numeric(d[age], errors="coerce"),
                          "w": d[weight].astype(float), "status": d[status].map(codes)})
        yield from shares(d, "Chile", year, [(20, 24), (25, 29)])


def swiss():
    for (year, sex, age), values in SWISS.items():
        assert abs(sum(values) - 100) < 0.3
        for s, v in zip(STATUS, values, strict=True):
            yield "Switzerland", year, sex, age, s, v, None, None


def canada():
    names = {"no partner": "none", "partner elsewhere": "elsewhere", "living together": "together"}
    for r in pd.read_csv(REPO / "research" / "data" / "survey_canada_living_apart.csv").itertuples():
        if (r.age_low, r.age_high) in ((20, 24), (25, 34)):
            yield "Canada", r.year, {"female": "Women", "male": "Men"}[r.sex], f"{r.age_low}–{r.age_high}", names[r.status], r.value, 1.96 * r.se, r.n


def chart(d, path, when, ages):
    fig = make_subplots(2, 4, shared_yaxes=True, shared_xaxes=True, horizontal_spacing=0.03, vertical_spacing=0.1,
                        subplot_titles=[f"{c}, {sex.lower()} {a}" for sex in ("Women", "Men") for c, a in ages.items()])
    for row, sex in enumerate(("Women", "Men"), 1):
        for col, (country, age) in enumerate(ages.items(), 1):
            for s, (name, color) in STATUS.items():
                g = d[(d.country == country) & (d.sex == sex) & (d.age == age) & (d.status == s)].sort_values("year")
                fig.add_trace(go.Scatter(x=g.year, y=g.percent.round(1), name=name, legendgroup=s,
                                         showlegend=row == col == 1, mode="lines+markers", marker=dict(size=7),
                                         line=dict(color=color, width=2.4), hovertemplate="%{y:.0f}%",
                                         error_y=dict(type="data", array=g.ci95, thickness=1, width=3)), row, col)
    fig.update_layout(title=f"Partners in the {when}, at home and elsewhere", template="plotly_white", height=700,
                      hovermode="x unified", legend=dict(orientation="h", y=-0.08), margin=dict(l=60, r=20, t=90, b=60))
    fig.update_annotations(font_size=12)
    fig.update_yaxes(range=[0, 80], dtick=20)
    fig.update_yaxes(title_text="% of people", col=1)
    fig.update_xaxes(range=[2000, 2026], tickvals=[2001, 2011, 2018, 2025], ticktext=["’01", "’11", "’18", "’25"], showticklabels=True)
    write_html(fig, OUT / f"{path}.html")


def main():
    d = pd.DataFrame([*spain(), *swiss(), *chile(), *canada()], columns=["country", "year", "sex", "age", "status", "percent", "ci95", "n"])
    d.round(1).to_csv(OUT / "no_partner.csv", index=False, lineterminator="\n")
    for path, (when, ages) in PANELS.items():
        chart(d, path, when, ages)
    t = d.assign(v=d.percent.round(0).astype(int).astype(str) + d.ci95.map(lambda c: "" if pd.isna(c) else f" (±{c:.0f})"))
    print(t.pivot(index=["country", "sex", "age", "year"], columns="status", values="v")[list(STATUS)].to_string())
    print(d.dropna(subset=["n"]).groupby(["country", "age", "sex"]).n.agg(["min", "max"]))


if __name__ == "__main__":
    main()
