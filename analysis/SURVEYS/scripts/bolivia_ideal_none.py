"""Bolivia: women whose ideal is no children (question 714) and childless women who would rather have none (question
702), by age, EDSA 2016 and 2023 (INE microdata).

Weighted, all women aged 15-49 and those with no living children who aren't pregnant (INE's definition of childless).
Answers that aren't a number stay in the base. Intervals are linearised over strata and primary sampling units.
The files need an account and a stated purpose at anda.ine.gob.bo (catalogues 28 and 119), and INE's terms forbid
passing them on, so neither they nor the extract may be committed.

`--extract` reads the SPSS files and writes extract.csv.gz beside them. It needs pyreadstat, which isn't in the pixi
environment; the other steps don't.

Inputs: data_dir("SURVEYS")/census-wanting-children/bolivia/2016 and /2023/BasesFinales.
Outputs: research/data/survey_bolivia_ideal_none.csv, analysis/SURVEYS/outputs/bol_ideal_none_all.html,
bol_ideal_none_childless.html
"""

import sys

import pandas as pd

from common.paths import REPO, data_dir, outputs_dir

SRC = data_dir("SURVEYS") / "census-wanting-children" / "bolivia"
KIDS = ["ms02_0203_1", "ms02_0203_2", "ms02_0205_1", "ms02_0205_2"]
DESIGN = ["upm", "estrato", "ponderadorm"]
URL = {2016: "https://anda.ine.gob.bo/index.php/catalog/28", 2023: "https://anda.ine.gob.bo/index.php/catalog/119"}
# published by INE: % with an ideal of none among all women (2016) and childless women, and mean ideal by age
PUBLISHED = {(2016, "all"): 16.5, (2016, "childless"): 21.1, (2023, "childless"): 31.1}
MEANS = {2016: [1.6, 1.8, 2.0, 2.2, 2.3, 2.5, 2.8], 2023: [1.3, 1.5, 1.8, 1.9, 2.2, 2.4, 2.4]}


def extract():
    import pyreadstat

    a, _ = pyreadstat.read_sav(SRC / "2016" / "EDSA16_MUJER_ANTECEDENTES.sav",
                               usecols=[*KIDS, *DESIGN, "ms01_0110", "ms02_0233", "ms07_0714_1", "ms07_0714_1_1", "ms07_0702_1"])
    ideal = a.ms07_0714_1_1.where(a.ms07_0714_1 == 1).mask(a.ms07_0714_1 == 0, 0)
    a = a.assign(year=2016, age=a.ms01_0110, ideal=ideal, pregnant=a.ms02_0233 == 1, wants=a.ms07_0702_1)
    b, _ = pyreadstat.read_sav(SRC / "2023" / "BasesFinales" / "EDSA2023_Mujer.sav",
                               usecols=[*KIDS, *DESIGN, "ms01_0101a", "ms02_0234", "ms07_0714_01", "ms07_0714_02", "ms07_0702_01"])
    ideal = b.ms07_0714_01.fillna(b.ms07_0714_02)
    b = b.assign(year=2023, age=b.ms01_0101a, ideal=ideal.where(ideal < 96), pregnant=b.ms02_0234 == 1, wants=b.ms07_0702_01)
    d = pd.concat([a, b])
    d["living"] = d[KIDS].fillna(0).sum(axis=1)
    d = d[d.age.between(15, 49)]
    d[["year", "age", "ideal", "pregnant", "living", "wants", *DESIGN]].to_csv(SRC / "extract.csv.gz", index=False)


def share(t, group, yes=None):
    """Weighted % of `group` with an ideal of none (or for whom `yes` is true), and its standard error, using the whole sample's design."""
    w, y = t.ponderadorm * group, (t.ideal == 0 if yes is None else yes).astype(float)
    p = (w * y).sum() / w.sum()
    psu = (w * (y - p) / w.sum()).groupby([t.estrato, t.upm]).sum()
    var = sum(len(u) / (len(u) - 1) * ((u - u.mean()) ** 2).sum() for _, u in psu.groupby(level=0) if len(u) > 1)
    return 100 * p, 100 * var**0.5


def main():
    import plotly.graph_objects as go
    from census_wanting_children import row

    from common.plotting import write_html

    d = pd.read_csv(SRC / "extract.csv.gz", dtype={"estrato": str, "upm": str})
    rows = []
    for y, t in d.groupby("year"):
        groups = {"all": t.age > 0, "childless": (t.living == 0) & ~t.pregnant}
        for g, m in groups.items():
            if (y, g) in PUBLISHED:
                got = share(t, m)[0]
                assert abs(got - PUBLISHED[y, g]) < 0.06, (y, g, got)
            for lo in range(15, 50, 5):
                band = m & t.age.between(lo, lo + 4)
                if g == "all":
                    k = t[band & t.ideal.notna()]
                    mean = (k.ideal * k.ponderadorm).sum() / k.ponderadorm.sum()
                    assert abs(mean - MEANS[y][lo // 5 - 3]) < 0.0501, (y, lo, mean)
                p, se = share(t, band)
                rows.append(row("INE EDSA", "BOL", y, "female", (lo, lo + 4), "ideal is no children", g, round(p, 1),
                                "percent", URL[y], "microdata, question 714") | {"n": int(band.sum()), "se": round(se, 2)})
                if g == "childless":
                    p, se = share(t, band, t.wants == 2)
                    rows.append(row("INE EDSA", "BOL", y, "female", (lo, lo + 4), "wants no children", g, round(p, 1),
                                    "percent", URL[y], "microdata, question 702") | {"n": int(band.sum()), "se": round(se, 2)})
    t = pd.DataFrame(rows)
    t.to_csv(REPO / "research" / "data" / "survey_bolivia_ideal_none.csv", index=False, encoding="utf-8",
             lineterminator="\n")

    for g, who, top in (("all", "women", 45), ("childless", "women without children", 35)):
        fig = go.Figure()
        for y, color in ((2016, "#a9b8c6"), (2023, "#1f5f8b")):
            s = t[(t.denominator == g) & (t.year == y) & (t.age_low < top) & (t.measure == "ideal is no children")]
            fig.add_trace(go.Bar(x=[f"{a}–{b}" for a, b in zip(s.age_low, s.age_high)], y=s.value, name=str(y),
                                 marker_color=color, hovertemplate=f"{y}, %{{x}}: %{{y}}%<extra></extra>",
                                 error_y=dict(type="data", array=(1.96 * s.se).round(1), color="#444", thickness=1.2, width=4)))
        fig.update_yaxes(title_text=f"% of {who}", range=[0, 45])
        fig.update_xaxes(title_text="Age")
        fig.update_layout(template="plotly_white", barmode="group", margin=dict(t=70, b=110),
                          title=f"Bolivia: {who} whose ideal is no children, by age",
                          legend=dict(orientation="h", x=0, y=-0.18))
        write_html(fig, outputs_dir("SURVEYS") / f"bol_ideal_none_{g}.html")
    t["ci"] = (1.96 * t.se).round(1)
    print(t[["measure", "denominator", "year", "age_low", "n", "value", "ci"]].to_string(index=False))


if __name__ == "__main__":
    extract() if "--extract" in sys.argv else main()
