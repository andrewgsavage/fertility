"""Italy: intending no children in 2016, couples, living with parents and friends in 2013-2024, teenagers' wishes in 2023.

Istat public-use files (mIcro.STAT), CC BY 4.0, tab separated, one row per person, weighted:
- Famiglie, soggetti sociali e ciclo di vita 2016 (SOG): FIGLI3 has children (1 no, 2 yes), FI3AN intends a child within three
  years, FIFUTU intends one in future (asked of those who said no to three years); both 1 certainly no to 4 certainly yes.
  Asked to age 49 of people not expecting a child.
- Aspetti della vita quotidiana 2013-2024 (AVQ): RPNUC2 and TIPNU2, place in the family nucleus; AMICI, seeing friends in spare
  time (1 every day, 2 more than once a week, 3 once a week). Ages 25-34 are one band from 2014.
- Bambini e ragazzi 2023 (INTEG2GEN), ages 11-19 in two bands: F7 would like children when grown up (1 yes, 2 no, 3 never thought
  about it or don't know, 4 already has). F5, expects to marry, is asked only of those who want to live as a couple.
Istat asks users to cite it and to say that it isn't responsible for the analysis.

Inputs: data_dir("SURVEYS")/istat-public-use/SOG_2016_IT.zip AVQ_<year>_IT.zip and INTEG2GEN_2023_IT.zip, from
https://www.istat.it/dati/microdati/ad-uso-pubblico/ .
Outputs: research/data/survey_istat_intend_none.csv, survey_istat_couples_friends.csv,
survey_istat_teenagers.csv and analysis/time_use/outputs/italy_friends_by_partner.html. Its yearly values are joined, not smoothed, as the drop in 2020-2021 is
itself a finding.
"""

import re
import zipfile

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import REPO, data_dir, outputs_dir
from common.plotting import write_html

SRC = data_dir("SURVEYS") / "istat-public-use"


def read(name, cols):
    z = zipfile.ZipFile(SRC / f"{name}.zip")
    (f,) = [n for n in z.namelist() if n.startswith("MICRODATI/") and n.endswith(".txt")]
    d = pd.read_csv(z.open(f), sep="\t", encoding="latin1", dtype=str, usecols=lambda c: c.lower() in cols)
    # floats, as squared weights overflow integers
    return d.rename(columns=str.lower).apply(
        lambda s: pd.to_numeric(s.str.strip().str.replace(",", "."), errors="coerce").astype(float))


def share(g, yes):
    p, n = (g.w * yes).sum() / g.w.sum(), g.w.sum() ** 2 / (g.w**2).sum()
    return dict(value=round(100 * p, 1), se=round(100 * (p * (1 - p) / n) ** 0.5, 2), n=len(g))


def intentions():
    d = read("SOG_2016_IT", ["sesso", "etam", "figli3", "fi3an", "fifutu", "coefin_ind"]).rename(columns={"coefin_ind": "w"})
    d["sex"] = d.sesso.map({1: "male", 2: "female"})
    answered = d[(d.figli3 == 1) & (d.fi3an.isin([3, 4]) | d.fifutu.notna())]
    five = [((lo, lo + 4), (lo // 5 + 4,) * 2) for lo in range(20, 50, 5)]  # code 8 is 20-24, 9 is 25-29 ...
    wide = [((18, 24), (7, 8)), ((25, 34), (9, 10)), ((35, 44), (11, 12))]
    rows = []
    # "all" matches Istat's published 2003 and 2024 tables: parents and people who didn't answer are in the base
    for of, denominator, ages in ((answered, "childless", wide[:2] + five), (d, "all", wide)):
        for sex in ("female", "male"):
            for (lo, hi), codes in ages:
                g = of[(of.sex == sex) & of.etam.between(*codes)]
                rows += [dict(survey="Istat Famiglie, soggetti sociali e ciclo di vita", country="ITA", year=2016, sex=sex,
                              age_low=lo, age_high=hi, measure=f"intends no (more) children, {m}", denominator=denominator,
                              unit="percent", weighted="yes", locator="microdata SOG_2016_IT, FI3AN, FIFUTU",
                              source_url="https://www.istat.it/dati/microdati/ad-uso-pubblico/", **share(g, g.fifutu.isin(k)))
                         for m, k in (("certainly", [1]), ("probably", [2]), ("probably or certainly", [1, 2]))]
    return pd.DataFrame(rows)


def bands(year):
    """Codes of the age variable, {code: (youngest, oldest)}."""
    z = zipfile.ZipFile(SRC / f"AVQ_{year}_IT.zip")
    (f,) = [n for n in z.namelist() if n.endswith(f"AVQ_Classificazione_{year}_var6.html")]
    text = re.sub(r"<[^>]+>", " ", z.read(f).decode("latin1"))
    return {int(c): (int(a), int(b)) for c, a, b in re.findall(r"\b(\d+)\s+da\s*(\d+)\s*a\s*(\d+)", text)}


def daily_life():
    rows = []
    for year in range(2013, 2025):
        d = read(f"AVQ_{year}_IT", ["eta", "etami", "sesso", "tipnu2", "rpnuc2", "ncomp", "amici", "coefin", "coemicro"])
        d = d.rename(columns={"etami": "eta", "coefin": "w", "coemicro": "w"})
        b = bands(year)
        d["lo"], d["hi"] = d.eta.map(lambda c: b.get(c, (0, 0))[0]), d.eta.map(lambda c: b.get(c, (0, 0))[1])
        partner = d.tipnu2.isin([1, 2]) & d.rpnuc2.isin([1, 2])
        d["home"] = "other"
        d.loc[partner, "home"] = "in a couple"
        d.loc[d.rpnuc2 == 3, "home"] = "with parents"
        d.loc[d.ncomp == 1, "home"] = "alone"
        d.loc[d.tipnu2.isin([3, 4]) & (d.rpnuc2 == 1), "home"] = "lone parent"
        d["sex"] = d.sesso.map({1: "male", 2: "female"})
        for sex in ("female", "male", "both"):
            s = d if sex == "both" else d[d.sex == sex]
            for lo, hi in ((18, 24), (20, 24), (25, 34)):
                g = s[(s.lo >= lo) & (s.hi <= hi) & (s.hi > 0)]
                base = dict(year=year, sex=sex, age_low=lo, age_high=hi)
                rows += [base | dict(group="all", measure=h, **share(g, g.home == h))
                         for h in ("in a couple", "with parents", "alone", "lone parent", "other")]
                for who, q in (("all", g), ("in a couple", g[g.home == "in a couple"]), ("not in a couple", g[g.home != "in a couple"]),
                               ("with parents", g[g.home == "with parents"])):
                    q = q[q.amici.notna()]
                    if len(q) > 30:
                        rows += [base | dict(group=who, measure="sees friends every day", **share(q, q.amici == 1)),
                                 base | dict(group=who, measure="sees friends weekly", **share(q, q.amici <= 3))]
    return pd.DataFrame(rows).assign(source_url="https://www.istat.it/microdati/aspetti-della-vita-quotidiana/")


def teenagers():
    d = read("INTEG2GEN_2023_IT", ["sesso", "cleta", "f5", "f7", "coeffin"]).rename(columns={"coeffin": "w"})
    # published: 72.5% of 11-19-year-olds who want to live as a couple want to marry
    m = d[d.f5.notna()]
    assert share(m, m.f5 == 1)["value"] == 72.5
    rows = []
    for (code, sex), g in d.groupby(["cleta", "sesso"]):
        lo, hi = {1: (11, 13), 2: (14, 19)}[code]
        base = dict(year=2023, sex={1: "male", 2: "female"}[sex], age_low=lo, age_high=hi)
        rows += [base | dict(measure=name, denominator="all", **share(g, g.f7 == k))
                 for k, name in ((1, "wants children"), (2, "wants no children"), (3, "never thought about it or doesn't know"))]
    return pd.DataFrame(rows).assign(survey="Istat Bambini e ragazzi", country="ITA", unit="percent",
                                     source_url="https://www.istat.it/dati/microdati/ad-uso-pubblico/")


def friends_chart(t):
    t = t[(t.sex == "both") & (t.age_low == 25) & t.group.isin(["in a couple", "not in a couple"])]
    panels = {"sees friends every day": "Sees friends every day", "sees friends weekly": "Sees friends at least once a week"}
    fig = make_subplots(1, 2, subplot_titles=list(panels.values()), shared_yaxes=True, horizontal_spacing=0.04)
    for col, m in enumerate(panels, 1):
        for group, name, color in (("not in a couple", "No partner at home", "#7b3294"),
                                   ("in a couple", "Living with a partner", "#1b7837")):
            g = t[(t.measure == m) & (t.group == group)].sort_values("year")
            fig.add_trace(go.Scatter(x=g.year, y=g.value, name=name, legendgroup=group, showlegend=col == 1,
                                     mode="lines+markers", line=dict(color=color, width=2.4), marker=dict(size=6),
                                     hovertemplate="%{y:.0f}%", error_y=dict(type="data", array=1.96 * g.se, thickness=1, width=3)),
                          1, col)
    fig.update_yaxes(range=[0, 100], dtick=20)
    fig.update_yaxes(title_text="% of people aged 25–34", col=1)
    fig.update_xaxes(range=[2012.4, 2024.6], dtick=2, tick0=2014)
    fig.update_layout(title="Italy: seeing friends at 25–34, by whether they live with a partner", template="plotly_white",
                      height=480, hovermode="x unified", legend=dict(orientation="h", y=-0.12), margin=dict(l=60, r=20, t=100, b=60))
    write_html(fig, outputs_dir("time_use") / "italy_friends_by_partner.html")


def main():
    a, b = intentions(), daily_life()
    for t, name in ((a, "istat_intend_none"), (b, "istat_couples_friends"), (teenagers(), "istat_teenagers")):
        t.to_csv(REPO / "research" / "data" / f"survey_{name}.csv", index=False, encoding="utf-8", lineterminator="\n")
    print(a[["denominator", "measure", "sex", "age_low", "age_high", "n", "value", "se"]].to_string(index=False))
    friends_chart(b)
    print(b.pivot_table(index=["measure", "group", "sex", "age_low"], columns="year", values="value").to_string())


if __name__ == "__main__":
    main()
