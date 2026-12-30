"""Ecuador: women without children who don't want any, by age, ENSANUT 2012 and 2018 (INEC open microdata).

Weighted; women aged 15-49 with no living children who aren't pregnant. The question is "Quisiera tener un (otro)
hijo/hija o preferiria no tener (mas) hijos/hijas?" (501 in 2012, 701 in 2018). Undecided, menopausal, medical and
other answers stay in the base. Intervals are linearised over primary sampling units, within strata in 2018 (the 2012
file has no stratum).

Inputs: data_dir("SURVEYS")/census-wanting-children/ecuador/ensanut2012_csv.zip and ensanut2018_csv.zip, from the pages in URL.
Outputs: research/data/survey_ecuador_want_none.csv, analysis/SURVEYS/outputs/ecu_want_none_childless.html
"""

import zipfile

import pandas as pd

from common.paths import REPO, data_dir, outputs_dir

SRC = data_dir("SURVEYS") / "census-wanting-children" / "ecuador"
URL = {2012: "https://www.ecuadorencifras.gob.ec/encuesta-nacional-de-salud-salud-reproductiva-y-nutricion-ensanut-2012/",
       2018: "https://www.ecuadorencifras.gob.ec/salud-salud-reproductiva-y-nutricion/"}
FILES = {
    2012: ("latin1", {"f2101": "age", "pw": "w", "idsector": "psu", "f2501": "q", "f2200": "pregnant", "f2700": "union",
                      "f2206c": "home", "f2207c": "away"}),
    2018: ("utf-8", {"f2_s1_101": "age", "fexp": "w", "upm": "psu", "estrato": "stratum", "f2_s7_701": "q",
                     "f2_s2_200": "pregnant", "f2_s9_900": "union", "f2_s2_208_3": "home", "f2_s2_209_3": "away"}),
}
PUBLISHED = (39.0, 57.2, 3.8)  # partnered women 2012: want, don't want, undecided (ENSANUT 2012 volume 2, 6.3.7)
CHILDLESS = "no living children, not pregnant"


def load(year):
    enc, cols = FILES[year]
    z = zipfile.ZipFile(SRC / f"ensanut{year}_csv.zip")
    (name,) = [n for n in z.namelist() if n.endswith("f2_mef.csv")]
    with z.open(name) as f:
        d = pd.read_csv(f, encoding=enc, usecols=list(cols), dtype={"idsector": str, "upm": str}).rename(columns=cols)
    d = d[d.age.between(15, 49)].copy()
    if "stratum" not in d:
        d["stratum"] = 0
    q = d.q.fillna("sterilised")
    d["a"] = "other"
    d.loc[q.str.startswith(("quiere", "si quiere")), "a"] = "want"
    d.loc[q.str.startswith("no quiere"), "a"] = "none"
    d.loc[q.str.startswith(("indecisa", "no sabe")), "a"] = "undecided"
    d["asked"] = d.a != "other"
    d["childless"] = (d.home.fillna(0) + d.away.fillna(0) == 0) & (d.pregnant != "si")
    d["living0"] = d.home.fillna(0) + d.away.fillna(0) == 0
    d["partnered"] = d.union.str.contains("casad|unida|unión", na=False)
    return d


def share(d, m, a="none"):
    """Weighted % giving answer `a` in group `m`, and its standard error, using the whole sample's design."""
    w, y = d.w * m, (d.a == a).astype(float)
    p = (w * y).sum() / w.sum()
    psu = (w * (y - p) / w.sum()).groupby([d.stratum, d.psu]).sum()
    var = sum(len(u) / (len(u) - 1) * ((u - u.mean()) ** 2).sum() for _, u in psu.groupby(level=0) if len(u) > 1)
    return 100 * p, 100 * var**0.5


def main():
    import plotly.graph_objects as go
    from census_wanting_children import row

    from common.plotting import write_html

    rows = []
    for year in FILES:
        d = load(year)
        if year == 2012:
            got = [share(d, d.partnered & d.asked, a)[0] for a in ("want", "none", "undecided")]
            assert all(abs(g - p) < 0.3 for g, p in zip(got, PUBLISHED)), got
        groups = [(CHILDLESS, d.childless & d.age.between(lo, hi), (lo, hi))
                  for lo, hi in [(a, a + 4) for a in range(15, 50, 5)] + [(15, 29), (15, 49)]]
        groups += [("in a couple, no living children, able to have them", d.partnered & d.asked & d.living0, (15, 49)),
                   ("in a couple, able to have children", d.partnered & d.asked, (15, 49))]
        for who, m, ages in groups:
            for a, label in (("none", "wants no (more) children"), ("undecided", "undecided"), ("want", "wants a child"),
                             ("other", "other answer, or can't have children")):
                p, se = share(d, m, a)
                rows.append(row("INEC ENSANUT", "ECU", year, "female", ages, label, who, round(p, 1), "percent", URL[year],
                                "microdata, question " + ("501" if year == 2012 else "701"))
                            | {"n": int(m.sum()), "se": round(se, 2)})
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_ecuador_want_none.csv", index=False, encoding="utf-8",
             lineterminator="\n")

    fig = go.Figure()
    for y, color in ((2012, "#a9b8c6"), (2018, "#1f5f8b")):
        s = t[(t.denominator == CHILDLESS) & (t.measure == "wants no (more) children") & (t.year == y)
              & (t.age_high - t.age_low == 4) & (t.age_low < 35)]
        fig.add_trace(go.Bar(x=[f"{a}–{b}" for a, b in zip(s.age_low, s.age_high)], y=s.value, name=str(y),
                             marker_color=color, hovertemplate=f"{y}, %{{x}}: %{{y}}%<extra></extra>",
                             error_y=dict(type="data", array=(1.96 * s.se).round(1), color="#444", thickness=1.2, width=4)))
    fig.update_yaxes(title_text="% of women without children", rangemode="tozero")
    fig.update_xaxes(title_text="Age")
    fig.update_layout(template="plotly_white", barmode="group", margin=dict(t=70, b=110),
                      title="Ecuador: women without children who don't want any, by age",
                      legend=dict(orientation="h", x=0, y=-0.18))
    write_html(fig, outputs_dir("SURVEYS") / "ecu_want_none_childless.html")
    t["ci"] = (1.96 * t.se).round(1)
    t["who"] = t.denominator.str[:28]
    print(t[["who", "measure", "year", "age_low", "age_high", "n", "value", "ci"]].to_string(index=False))


if __name__ == "__main__":
    main()
