"""US couples' educational sorting net of the education distribution, ACS 2008-2024.

(a) Couples with the woman aged 25-39 (as in partner_matching_us.py, whose file reader this uses),
    compared with what their education mix would give with 2008 matching, on two, three and five
    levels. Done with and without couples where either partner's schooling was imputed by the Census
    Bureau (allocation flag FSCHLP): imputing one partner's answer makes matching look more random,
    and the imputed share has risen.
(b) 2008 and 2024, both partners 25-44, singles included: the couples the 2024 population would form
    with the 2008 gains from each pairing (Choo & Siow 2006), against actual. People and couples with
    imputed schooling are dropped and the rest scaled up to the total. Couples with one partner
    outside 25-44 are left out of both sides. Single = in a household, not married and not in an
    unmarried couple with the householder (unmarried couples where neither partner is the householder
    count as single). See common/assortative.py for both methods.

95% ranges are from a multinomial bootstrap at the weighted effective sample size (the replicate
weights aren't used).

Inputs (not tracked in git): 1-year PUMS person files csv_pus.zip from
  https://www2.census.gov/programs-surveys/acs/data/pums/<year>/1-Year/csv_pus.zip
  as data/NSO/acs_pums/csv_pus_<year>.zip (2008, 2013, 2018, 2024) and
  data/ACS/acs_pus_<year>.zip (2010, 2012, 2015, 2017, 2019, 2022).
Outputs: analysis/NSO/outputs/education_sorting_us_acs.csv, _ratio.html, _imputed.html, _shares.html,
  _population.csv, _population.html, _cells.csv, _cells.html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import partner_matching_us as pm
from common.assortative import (AQUA, BLUE, GREY, ORANGE, choo_siow, draw, gains, ratio_lines, same, share_lines,
                                style, summary, table)
from common.paths import data_dir, outputs_dir
from common.plotting import write_html

OUT = outputs_dir("NSO")
SOURCES = {y: data_dir("NSO") / "acs_pums" / f"csv_pus_{y}.zip" for y in (2008, 2013, 2018, 2024)}
SOURCES |= {y: data_dir("ACS") / f"acs_pus_{y}.zip" for y in (2010, 2012, 2015, 2017, 2019, 2022)}
LEVELS = {  # SCHL is the 24-category coding used from 2008
    "Degree or not": (2, lambda s: (s >= 21).astype(int)),
    "Three levels": (3, pm.edu3),
    "Five levels": (5, lambda s: np.select([s <= 15, s <= 17, s <= 20, s == 21], [0, 1, 2, 3], 4)),
}
NAMES3 = ["High school or less", "Some college", "Bachelor's or more"]
COLORS = {"Degree or not": ORANGE, "Three levels": BLUE, "Five levels": AQUA}


class _File:
    """Stands in for partner_matching_us.DATA so its reader opens one given zip."""

    def __init__(self, path):
        self.path = path

    def __truediv__(self, _name):
        return self.path


def read(year):
    """partner_matching_us.read_year, on this year's file."""
    pm.DATA = _File(SOURCES[year])
    return pm.read_year(year)


def couples(d):
    h = d[d.role == "head"].set_index("SERIALNO")
    p = d[d.role.isin(["spouse", "partner"])].drop_duplicates("SERIALNO").set_index("SERIALNO")
    c = h.join(p, how="inner", lsuffix="_h", rsuffix="_p")
    c = c[c.SEX_h != c.SEX_p]
    w = c.SEX_h == 2
    out = pd.DataFrame({"w_age": np.where(w, c.AGEP_h, c.AGEP_p), "m_age": np.where(w, c.AGEP_p, c.AGEP_h),
                        "w_schl": np.where(w, c.SCHL_h, c.SCHL_p), "m_schl": np.where(w, c.SCHL_p, c.SCHL_h),
                        "wt": (c.PWGTP_h.values + c.PWGTP_p.values) / 2,
                        "imputed": ((c.FSCHLP_h == 1) | (c.FSCHLP_p == 1)).values})
    return out.dropna(subset=["w_schl", "m_schl"])


def population(d, c, k, lev):
    """Couple table, its effective n, and single women and men by education, 25-44, imputed dropped."""
    c = c[c.w_age.between(25, 44) & c.m_age.between(25, 44)]
    ok = c[~c.imputed]
    t, neff = table(lev(ok.w_schl), lev(ok.m_schl), ok.wt, k)
    t *= c.wt.sum() / t.sum()
    mates = set(d.SERIALNO[d.role.isin(["spouse", "partner"])])
    q = d[d.AGEP.between(25, 44) & (d.role != "gq")]
    partnered = (q.MAR == 1) | q.role.isin(["spouse", "partner"]) | ((q.role == "head") & q.SERIALNO.isin(mates))
    singles = []
    for sex in (2, 1):
        s = q[~partnered & (q.SEX == sex)]
        o = s[s.FSCHLP == 0]
        singles.append(np.bincount(lev(o.SCHL), o.PWGTP, k) * s.PWGTP.sum() / o.PWGTP.sum())
    return t, neff, *singles


def counterfactual(base, now):
    (t0, _, w0, m0), (t1, _, w1, m1) = base, now
    return choo_siow(gains(t0, w0, m0), w1 + t1.sum(1), m1 + t1.sum(0))


def plot_population(rows):
    fig = go.Figure()
    for r, color in zip(rows, [GREY, ORANGE, BLUE]):
        y = [r["same_m"], r["mixed_m"]]
        fig.add_trace(go.Bar(x=["Same level", "Mixed"], y=y, name=r["case"], marker_color=color,
                             text=[f"{v:.1f}" for v in y], textposition="outside",
                             hovertemplate=r["case"] + ", %{x}: %{y:.2f} million<extra></extra>"))
    return style(fig, "US couples, both aged 25–44, three education levels", barmode="group", bargap=0.3,
                 bargroupgap=0.05, yaxis_title="Couples (million)")


def plot_cells(r):
    z = 100 * (r - 1)
    fig = go.Figure(go.Heatmap(
        z=z, x=NAMES3, y=NAMES3, zmid=0, zmin=-25, zmax=25,
        colorscale=[[0, ORANGE], [0.5, "#f0efec"], [1, BLUE]], xgap=2, ygap=2,
        text=[[f"{v:+.0f}%" for v in row] for row in z], texttemplate="%{text}",
        textfont=dict(color="#0b0b0b", size=16), colorbar=dict(title="%"),
        hovertemplate="Woman: %{y}<br>Man: %{x}<br>%{z:+.1f}%<extra></extra>"))
    fig.update_xaxes(title="Man's education")
    fig.update_yaxes(title="Woman's education", autorange="reversed")
    return style(fig, "US couples 25–44 in 2024, actual against expected with 2008 pairing gains")


def main():
    rows, tabs, pop = [], {}, {}
    for year in sorted(SOURCES):
        d = read(year)
        c = couples(d)
        if year in (2008, 2024):
            pop[year] = {n: population(d, c, *LEVELS[n]) for n in LEVELS}
        del d
        c = c[c.w_age.between(25, 39)]
        for name, (k, lev) in LEVELS.items():
            for imputed, g in [("Imputed excluded", c[~c.imputed]), ("Imputed included", c)]:
                t = table(lev(g.w_schl), lev(g.m_schl), g.wt, k)
                base = tabs.setdefault((name, imputed), t)
                rows.append(dict(year=year, series=name, imputed=imputed, n=len(g),
                                 imputed_pct=100 * c.wt[c.imputed].sum() / c.wt.sum(), **summary(base, t, 200)))
        print(year, "done", flush=True)
    r = pd.DataFrame(rows)
    r.round(4).to_csv(OUT / "education_sorting_us_acs.csv", index=False)
    clean = r[r.imputed == "Imputed excluded"]
    title = "US couples, woman 25–39: mixed couples against 2008 matching"
    write_html(ratio_lines(clean, "year", "series", list(COLORS.values()), title),
               OUT / "education_sorting_us_acs_ratio.html")
    three = r[r.series == "Three levels"]
    write_html(ratio_lines(three, "year", "imputed", [BLUE, GREY], title + ", three levels"),
               OUT / "education_sorting_us_acs_imputed.html")
    write_html(share_lines(clean, "year", "US couples, woman 25–39, at the same education level"),
               OUT / "education_sorting_us_acs_shares.html")

    out = []
    rng = np.random.default_rng(0)
    for name in LEVELS:
        p0, p1 = pop[2008][name], pop[2024][name]
        e = counterfactual(p0, p1)
        block = [dict(levels=name, case=case, same_m=np.trace(t) / 1e6, mixed_m=(t.sum() - np.trace(t)) / 1e6,
                      mixed_pct=100 * (1 - same(t)))
                 for case, t in [("2008", p0[0]), ("2024 expected", e), ("2024 actual", p1[0])]]
        out += block
        # Sampling error in the couple tables only; the singles are held fixed.
        b = []
        for _ in range(60):
            s0, s1 = draw(p0[0], p0[1], rng), draw(p1[0], p1[1], rng)
            q0 = (s0 * p0[0].sum() / s0.sum(), 0, *p0[2:])
            q1 = (s1 * p1[0].sum() / s1.sum(), 0, *p1[2:])
            x = counterfactual(q0, q1)
            b.append([np.trace(q1[0]) / np.trace(x), (q1[0].sum() - np.trace(q1[0])) / (x.sum() - np.trace(x))])
        print(name, "actual/expected same, mixed 95%:", np.percentile(b, [2.5, 97.5], axis=0).round(3).T.tolist())
        if name == "Three levels":
            write_html(plot_population(block), OUT / "education_sorting_us_acs_population.html")
            cell = p1[0] / e
            write_html(plot_cells(cell), OUT / "education_sorting_us_acs_cells.html")
            pd.DataFrame([dict(woman=NAMES3[i], man=NAMES3[j], actual_m=p1[0][i, j] / 1e6, expected_m=e[i, j] / 1e6,
                               ratio=cell[i, j]) for i in range(3) for j in range(3)]
                         ).round(3).to_csv(OUT / "education_sorting_us_acs_cells.csv", index=False)
            for lab, axis, pos in (("women", 1, 2), ("men", 0, 3)):
                for y, q in (("2008", p0), ("2024", p1)):
                    n = q[0].sum(axis)
                    print(" partnered", lab, y, (n / (n + q[pos])).round(3))
            print(cell.round(2))
    out = pd.DataFrame(out)
    out.round(3).to_csv(OUT / "education_sorting_us_acs_population.csv", index=False)
    print(r.drop(columns=["sd"]).round(3).to_string(), out.round(2), sep="\n")


if __name__ == "__main__":
    main()
