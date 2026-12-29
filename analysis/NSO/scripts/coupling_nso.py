"""Share of women and men living with a spouse or partner (married or cohabiting), by
single-year age, from national statistics offices: the original sources behind the FT's
Western coupling series where they are open (see download.py).

  Netherlands  (married + unmarried partners) / persons in households      CBS 37620
  Denmark      persons in married, registered, consensual-union or cohabiting couples
               (FAM100N) / population (BEFOLK1)
  Finland      (spouses + cohabiting partners) / population                Statistics Finland 12c6
  Canada       (married + common-law) / population                         Statistics Canada 17-10-0060
               - interpolated between censuses; years after 2016 are dropped because they
               hold the 2016 shares almost constant, while the 2021 census shows a fall.
  US           living with spouse + living with partner, % of age group    Census AD-3 (CPS ASEC)
               - only 18-24 and 25-34. Partner measure changes in 1996 and 2007.
  Spain        (married + de facto partners, either sex) / population       INE Encuesta Continua de Hogares,
               table 01003 - five-year ages, 2013 (provisional) and 2014-2020 (definitive).
  Spain (fertility survey)  women living with a partner / women            INE Encuesta de Fecundidad microdata,
               1999, 2018 and 2025 - too few women for single years of age.

Outputs: analysis/NSO/outputs/coupling_nso.csv (single ages and bands) and a chart per sex with an
age dropdown.
"""

import io
import json
import pathlib
import zipfile

import pandas as pd
import plotly.graph_objects as go

from common.plotting import write_html
from common.paths import data_dir

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = data_dir("NSO")
OUTDIR = ROOT / "outputs"

BANDS = {"18-24": (18, 24), "20-24": (20, 24), "25-29": (25, 29), "30-34": (30, 34), "35-39": (35, 39),
         "40-44": (40, 44), "25-34": (25, 34), "15-24": (15, 24), "35-44": (35, 44)}
SINGLE = list(range(18, 46))
COLORS = {"Netherlands": "#ff7f0e", "Denmark": "#d62728", "Finland": "#1f77b4", "US": "#2ca02c", "Canada": "#9467bd",
          "Spain": "#8c564b", "Spain (fertility survey)": "#8c564b"}
POINTS = {"Spain (fertility survey)"}  # a few survey rounds: dashed, with markers
CANADA_LAST = 2016  # last census behind the 17-10-0060 estimates
DEFAULT = "25-29"


def netherlands():
    ages = {r["Key"]: r["Title"] for r in json.loads((DATA / "nl_37620_leeftijd.json").read_text("utf-8"))["value"]}
    rows = []
    for sex, name in [("3000", "Men"), ("4000", "Women")]:
        for r in json.loads((DATA / f"nl_37620_{sex}.json").read_text("utf-8"))["value"]:
            lab = ages[r["Leeftijd"]]
            parts = [r[k] for k in ("PartnerInGehuwdPaarZonderKinderen_7", "PartnerInGehuwdPaarMetKinderen_9",
                                    "PartnerInNietGehuwdPaarZonderKi_6", "PartnerInNietGehuwdPaarMetKinderen_8",
                                    "TotaalPersonenInHuishoudens_1")]
            if not lab.split()[0].isdigit() or "of ouder" in lab or None in parts:
                continue
            married = r["PartnerInGehuwdPaarZonderKinderen_7"] + r["PartnerInGehuwdPaarMetKinderen_9"]
            cohab = r["PartnerInNietGehuwdPaarZonderKi_6"] + r["PartnerInNietGehuwdPaarMetKinderen_8"]
            rows.append({"sex": name, "age": int(lab.split()[0]), "year": int(r["Perioden"][:4]),
                         "couple": married + cohab, "cohab": cohab, "pop": r["TotaalPersonenInHuishoudens_1"]})
    return pd.DataFrame(rows).assign(country="Netherlands")


def denmark():
    f = pd.read_csv(DATA / "dk_fam100n.csv", sep=";", encoding="utf-8-sig")
    f = f[~f.FAMTYP.str.startswith("Single")]
    f["age"] = pd.to_numeric(f.ALDER.str.split().str[0], errors="coerce")
    f["cohab"] = f.FAMTYP.isin(["Couple living in consensual union", "Cohabiting couples"]) * f.INDHOLD
    c = f.dropna(subset=["age"]).groupby(["KØN", "age", "TID"]).agg(couple=("INDHOLD", "sum"),
                                                                     cohab=("cohab", "sum")).reset_index()
    p = pd.read_csv(DATA / "dk_befolk1.csv", sep=";", encoding="utf-8-sig")
    p["age"] = pd.to_numeric(p.ALDER.str.split().str[0], errors="coerce")
    p = p.dropna(subset=["age"]).rename(columns={"INDHOLD": "pop"})[["KØN", "age", "TID", "pop"]]
    d = c.merge(p, on=["KØN", "age", "TID"])
    return d.rename(columns={"KØN": "sex", "TID": "year"}).assign(country="Denmark")


def finland():
    j = json.loads((DATA / "fi_12c6.json").read_text("utf-8"))
    dims = j["id"]
    idx = pd.MultiIndex.from_product([list(j["dimension"][k]["category"]["index"]) for k in dims], names=dims)
    s = pd.Series(j["value"], index=idx).reset_index(name="n")
    s.columns = ["year", "area", "status", "sex", "age", "content", "n"]
    s = s[s.age != "SSS"]
    w = s.pivot_table(index=["sex", "age", "year"], columns="status", values="n").reset_index()
    out = pd.DataFrame({"sex": w.sex.map({"1": "Men", "2": "Women"}), "age": w.age.astype(int),
                        "year": w.year.astype(int), "couple": w[["1", "2", "3", "4"]].sum(axis=1),
                        "cohab": w[["3", "4"]].sum(axis=1), "pop": w["SSS"]})
    return out.assign(country="Finland")


def canada():
    cols = ["REF_DATE", "GEO", "Marital status", "Sex", "Age group", "VALUE"]
    with zipfile.ZipFile(DATA / "ca_17100060.zip") as z, z.open("17100060.csv") as fh:
        d = pd.read_csv(fh, usecols=cols)
    d["status"] = d["Marital status"].map({"Total marital status": "pop", "Marital status, living common law": "cohab",
                                           "Marital status, married (and not separated)": "married"})
    d["age"] = pd.to_numeric(d["Age group"].str.extract(r"^(\d+) years$")[0])
    d["sex"] = d.Sex.map({"Females": "Women", "Males": "Men"})
    d = d[(d.GEO == "Canada") & (d.REF_DATE <= CANADA_LAST)].dropna(subset=["status", "age", "sex"])
    w = d.pivot(index=["sex", "age", "REF_DATE"], columns="status", values="VALUE").reset_index()
    # Before 1991 "married" includes common-law couples and there is no separate common-law count.
    w["couple"] = w.married + w.cohab.fillna(0)
    return w.rename(columns={"REF_DATE": "year"})[["sex", "age", "year", "couple", "cohab", "pop"]].assign(
        country="Canada")


def us():
    rows = []
    for t, band in [("ad3-18-24", "18-24"), ("ad3-25-34", "25-34")]:
        x = pd.read_excel(DATA / f"us_{t}.xls", header=None)
        x = x[x[0].astype(str).str.match(r"^\d{4}")]
        x["year"] = x[0].astype(str).str[:4].astype(int)
        x = x.drop_duplicates("year")  # revised ("2021r") rows come first; keep them
        for sex, sp, pa in [("Men", 7, 11), ("Women", 8, 12)]:
            v = x[[sp, pa]].apply(pd.to_numeric, errors="coerce")
            rows += [{"country": "US", "sex": sex, "age": band, "year": y, "share": s + c, "cohab_share": c}
                     for y, s, c in zip(x.year, v[sp], v[pa])]
    return pd.DataFrame(rows)


def spain():
    """Five-year groups, and the bands they add up to."""
    parts = []
    for series, first, last in (("prov", 2013, 2013), ("def", 2014, 2020)):
        d = pd.read_csv(data_dir("SURVEYS") / "spain-2026-12-29" / "ech" / f"{series}_p04_l0_01003.csv_bdsc", sep=";",
                        dtype=str, encoding="utf-8-sig")
        d["year"] = d.periodo.astype(int)
        parts.append(d[d.year.between(first, last)])
    d = pd.concat(parts)
    d = d[d.Nacionalidad.str.startswith("Total") & d.Sexo.isin(["Hombre", "Mujer"])]
    d["age"] = pd.to_numeric(d["Grupo de edad"].str.extract(r"^(\d+)-\d+ años$")[0])
    d["n"] = pd.to_numeric(d.Total.str.replace(".", "").str.replace(",", "."), errors="coerce").fillna(0)  # ".." is tiny
    d["sex"] = d.Sexo.map({"Hombre": "Men", "Mujer": "Women"})
    kind = d["Convivencia en pareja"]
    d["cohab"] = d.n.where(kind.str.contains("pareja de hecho"), 0)
    d["couple"] = d.n.where(kind.str.startswith("Conviviendo"), 0)
    d["pop"] = d.n.where(kind.str.startswith("Total"), 0)
    d = d.dropna(subset=["age"]).groupby(["sex", "age", "year"])[["couple", "cohab", "pop"]].sum().reset_index()
    return bands(d.assign(country="Spain"), [b for b in BANDS if b != "18-24"])


def spain_fertility():
    ine = data_dir("SURVEYS")
    d = pd.read_fwf(ine / "spain-2026-12-29" / "ine1999" / "datos" / "ffecuano.txt", names=["age", "status", "w"],
                    colspecs=[(24, 27), (184, 185), (925, 936)], encoding="latin1", dtype=str, header=None)
    d["couple"] = d.status.isin(["1", "2"])  # with husband; with a steady partner in the household
    d["w"] = d.w.astype(float) / 1e6
    parts = [d.assign(year=1999)]
    for year in (2018, 2025):
        z = zipfile.ZipFile(ine / "ine_ef2025" / str(year) / "Mujeres_Individual.zip")
        f = next(n for n in z.namelist() if n.endswith((".csv", ".tab")))
        d = pd.read_csv(io.BytesIO(z.read(f)), sep="\t", dtype=str, encoding="latin1", usecols=["FACTOR", "EDAD", "SITSENTI"])
        parts.append(pd.DataFrame({"year": year, "age": d.EDAD, "w": d.FACTOR.astype(float), "couple": d.SITSENTI == "2"}))
    d = pd.concat(parts)
    d = pd.DataFrame({"country": "Spain (fertility survey)", "sex": "Women", "age": d.age.astype(int), "year": d.year,
                      "couple": d.couple * d.w, "cohab": float("nan"), "pop": d.w})
    return bands(d, [b for b in BANDS if b != "15-24"])  # 2018 and 2025 start at 18


def bands(d, names):
    out = []
    for name in names:
        g = d[d.age.between(*BANDS[name])].groupby(["country", "sex", "year"])[["couple", "cohab", "pop"]].sum(min_count=1)
        g = g.assign(share=100 * g.couple / g["pop"], cohab_share=100 * g.cohab / g["pop"], age=name)
        out.append(g.reset_index())
    return pd.concat(out)[["country", "sex", "age", "year", "share", "cohab_share"]]


def to_shares(d):
    """Single ages -> shares, plus pooled bands."""
    singles = d.assign(share=100 * d.couple / d["pop"], cohab_share=100 * d.cohab / d["pop"])
    out = [singles.assign(age=singles.age.astype(int).astype(str)), bands(d, BANDS)]
    return pd.concat(out)[["country", "sex", "age", "year", "share", "cohab_share"]]


def load():
    d = pd.concat([netherlands(), denmark(), finland(), canada()], ignore_index=True)
    return pd.concat([to_shares(d), us(), spain(), spain_fertility()], ignore_index=True)


def plot(d, sex):
    d = d[d.sex == sex]
    ages = list(BANDS) + [str(a) for a in SINGLE]
    fig = go.Figure()
    ys = {a: [] for a in ages}
    for c, col in COLORS.items():
        x = d[d.country == c]
        if x.empty:
            continue
        years = sorted(x.year.unique())
        for a in ages:
            v = x[x.age == a].set_index("year").share
            ys[a].append([None if pd.isna(v.get(y)) else float(v.get(y)) for y in years])
        fig.add_trace(go.Scatter(x=years, y=ys[DEFAULT][-1], mode="lines+markers" if c in POINTS else "lines", name=c,
                                 line=dict(color=col, width=2, dash="dot" if c in POINTS else "solid"),
                                 hovertemplate=c + " %{x}: %{y:.1f}%<extra></extra>"))
    labels = {a: (f"Aged {a}" if "-" in a else f"Age {a}") for a in ages}
    buttons = [dict(label=labels[a], method="update",
                    args=[{"y": ys[a]}, {"yaxis.title.text": f"% of {sex.lower()} aged {a} living with a spouse or partner"}])
               for a in ages]
    fig.update_layout(
        template="plotly_white", title=dict(text=f"{sex} living with a spouse or partner, national statistics", x=0.01),
        updatemenus=[dict(buttons=buttons, active=ages.index(DEFAULT), x=0.0, xanchor="left", y=1.01,
                          yanchor="bottom")],
        legend=dict(x=1.02, y=1.0, xanchor="left", yanchor="top"), margin=dict(t=110, r=190), hovermode="closest")
    fig.update_yaxes(title_text=f"% of {sex.lower()} aged {DEFAULT} living with a spouse or partner", ticksuffix="%",
                     range=[0, 100])
    return fig


if __name__ == "__main__":
    OUTDIR.mkdir(exist_ok=True)
    d = load()
    d.round(3).to_csv(OUTDIR / "coupling_nso.csv", index=False)
    for sex in ["Women", "Men"]:
        write_html(plot(d, sex), OUTDIR / f"coupling_nso_{sex.lower()}.html")
    print(d[(d.age == "25-29") & d.year.isin([1995, 2010, 2023])].pivot_table(
        index="country", columns=["sex", "year"], values="share").round(1).to_string())
