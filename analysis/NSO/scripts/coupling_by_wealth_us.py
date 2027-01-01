"""US: share of people aged 20-39 living with a partner, by own wealth, from the Survey of Income and Program Participation
(SIPP), December 2013 to December 2024. The counterpart of coupling_by_wealth_gb.html.

Partner: a spouse or unmarried partner living in the same household in December (EPNSPOUS_EHC, EPNCOHAB_EHC).
Wealth: the person's own net worth on 31 December (TNETWORTH). Spouses are each given half of joint accounts, property and debts,
unmarried partners report their own share, and a home's or vehicle's value and debt are divided equally among its owners.
Thirds: weighted, within each year, sex and five-year age band. Many have exactly no wealth, and are split between the thirds in
proportion, so that each holds a third of people.

Standard errors are from the 240 replicate weights (Fay's method, coefficient 0.5), with the thirds drawn again for each.

Inputs: data/SIPP/people_<year>.csv.gz and replicates_<year>.npz, from sipp_extract.py.
Outputs (analysis/NSO/outputs/):
  coupling_by_wealth_us.csv          share with a partner by year, sex, age band, third and definition of wealth
  coupling_by_wealth_us_change.csv   averages of the first and last three years, for the docs' table
  coupling_by_wealth_us_groups.csv   student debt, home ownership, degrees and wealth in each third
  coupling_by_wealth_us_check.csv    share with a partner against the American Community Survey and Current Population Survey
  coupling_by_wealth_us.html
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import income_colors
from common.plotting import write_html, y_limits_switch
from common.smooth import mark_change, noise_ratio, trend_traces

DATA, OUT = data_dir("SIPP"), outputs_dir("NSO")
YEARS = list(range(2013, 2025))
BREAKS = [2017]  # a new sample, and changes to the wealth questions and how gaps in them are filled
FIRST, LAST = [2013, 2014, 2015], [2022, 2023, 2024]
AGES = [f"{a}-{a + 4}" for a in range(20, 40, 5)]
SEXES = ["Women", "Men"]
WEALTH = income_colors(["Lowest third", "Middle third", "Highest third"])
THIRDS = list(WEALTH)
# Definitions of wealth: the one charted, and tests of how far the result depends on it.
DEFINITIONS = ["own", "no_home", "no_student_debt", "no_home_or_student_debt", "couple_average", "ties_together"]


def load(year):
    d = pd.read_csv(DATA / f"people_{year}.csv.gz", dtype={"SSUID": str})
    d["spouse"] = d.EPNSPOUS_EHC.notna()
    d["partner"] = (d.spouse | d.EPNCOHAB_EHC.notna()).astype(float)
    wealth = d.set_index(["SSUID", "PNUM"]).TNETWORTH
    pointer = d.EPNSPOUS_EHC.fillna(d.EPNCOHAB_EHC)
    other = wealth.reindex(pd.MultiIndex.from_arrays([d.SSUID, pointer])).to_numpy()
    d = d.assign(own=d.TNETWORTH, no_home=d.TNETWORTH - d.TEQ_HOME, no_student_debt=d.TNETWORTH + d.TDEBT_ED,
                 no_home_or_student_debt=d.TNETWORTH - d.TEQ_HOME + d.TDEBT_ED,
                 couple_average=d.TNETWORTH.where(np.isnan(other), (d.TNETWORTH + np.nan_to_num(other)) / 2))
    d = d[d.TAGE_EHC.between(20, 39) & (d.WPFINWGT > 0)].reset_index(drop=True)
    low = d.TAGE_EHC.astype(int) // 5 * 5
    d["age"], d["sex"] = low.astype(str) + "-" + (low + 4).astype(str), d.ESEX.map({1: "Men", 2: "Women"})
    d["year"] = year
    return d


def thirds(values, weights):
    """How much of each person is in each third (people x columns of weights x 3). Up to a fifth of a group has exactly no
    wealth, so people with equal wealth are split in proportion: the average of every random order of them."""
    order = np.argsort(values, kind="stable")
    v, w = values[order], weights[order]
    above = np.vstack([np.zeros((1, w.shape[1])), np.cumsum(w, axis=0)]) * 3 / w.sum(axis=0)
    low, high = above[np.searchsorted(v, v, side="left")], above[np.searchsorted(v, v, side="right")]
    width = np.maximum(high - low, 1e-12)
    out = np.empty((*w.shape, 3))
    for k in range(3):
        out[order, :, k] = np.clip(np.minimum(high, k + 1) - np.maximum(low, k), 0, None) / width
    return out


def whole_thirds(values, weights):
    """The same with equal values kept in one third, as in the Great Britain table, so the thirds can be very unequal."""
    order = np.argsort(values, kind="stable")
    v, w = values[order], weights[order]
    below = (np.cumsum(w, axis=0) - w)[np.searchsorted(v, v, side="left")]
    out = np.empty(w.shape, int)
    out[order] = np.minimum((3 * below / w.sum(axis=0) + 1e-9).astype(int), 2)
    return np.eye(3)[out]


def replicate_weights(d, year):
    """Full weight then 240 replicates."""
    z = np.load(DATA / f"replicates_{year}.npz")
    at = pd.Series(range(len(z["pnum"])), index=pd.MultiIndex.from_arrays([z["ssuid"], z["pnum"]]))
    rows = at.reindex(pd.MultiIndex.from_arrays([d.SSUID, d.PNUM]))
    if rows.isna().any():
        raise ValueError(f"{year}: {rows.isna().sum()} people have no replicate weights")
    w = z["weights"][rows.astype(int)].astype("float64")
    if (np.abs(w[:, 0] - d.WPFINWGT) > 1).any():  # missing from some files
        raise ValueError(f"{year}: the replicate file's full weight differs from WPFINWGT")
    w[:, 0] = d.WPFINWGT
    return w


def fay(x):
    """Standard errors across replicates: x has the full-sample estimate in column 0."""
    return np.sqrt(((x[..., 1:] - x[..., :1]) ** 2).sum(axis=-1) / ((x.shape[-1] - 1) * 0.25))


def estimate(d, year, definitions):
    """Rows for the table, and the full-sample and replicate estimates by sex, age, definition and third."""
    reps, rows, kept = replicate_weights(d, year), [], {}
    for (sex, age), g in d.groupby(["sex", "age"]):
        w, y = reps[g.index], g.partner.to_numpy()
        for definition in ["all", *definitions]:
            if definition == "all":
                parts = np.ones((*w.shape, 1))
            elif definition == "ties_together":
                parts = whole_thirds(g.own.to_numpy(), w)
            else:
                parts = thirds(g[definition].to_numpy(), w)
            for k in range(parts.shape[2]):
                part = parts[:, :, k] * w
                e = (part * y[:, None]).sum(axis=0) / part.sum(axis=0)
                kept[sex, age, definition, k] = e
                rows.append(dict(year=year, sex=sex, age=age, wealth=definition, group="All" if definition == "all" else THIRDS[k],
                                 value=100 * e[0], se=100 * fay(e), n=round(parts[:, 0, k].sum()), share=100 * part[:, 0].sum() / w[:, 0].sum()))
    return rows, kept


def groups(d):
    """Who is in each third, averaged over the first and last three years."""
    d = d.assign(period=np.select([d.year.isin(FIRST), d.year.isin(LAST)], ["2013-2015", "2022-2024"], default=""), debt=d.TDEBT_ED > 0,
                 degree=d.EEDUC >= 43, owner=d.TVAL_HOME > 0, zero=d.own == 0, negative=d.own < 0)
    rows = []
    for (period, sex, age), cell in d[d.period != ""].groupby(["period", "sex", "age"]):
        part = {y: thirds(g.own.to_numpy(), g.WPFINWGT.to_numpy()[:, None])[:, 0] * g.WPFINWGT.to_numpy()[:, None] for y, g in cell.groupby("year")}
        cell, part = cell.sort_values("year", kind="stable"), np.vstack([part[y] for y in sorted(part)])
        for k in range(3):
            def pct(flag, where=True):
                w = part[:, k] * where
                return 100 * (w * flag).sum() / w.sum()
            rows.append(dict(period=period, sex=sex, age=age, group=THIRDS[k], **{c: pct(cell[c]) for c in ["zero", "negative", "debt", "degree", "owner"]},
                             partner_debt=pct(cell.partner, cell.debt), partner_no_debt=pct(cell.partner, ~cell.debt),
                             partner_degree=pct(cell.partner, cell.degree), partner_no_degree=pct(cell.partner, ~cell.degree),
                             n_debt=round((cell.debt * (part[:, k] / cell.WPFINWGT)).sum())))
    return pd.DataFrame(rows)


def change(kept, definition, before=FIRST):
    """Average of the last three years less that of the first, with replicate errors. Each period's years share people, so
    they are averaged replicate by replicate. The two periods have different samples and are treated as independent."""
    rows = []
    for sex in SEXES:
        for age in AGES:
            gaps = []
            for k in range(3) if definition != "all" else [0]:
                first, last = (100 * np.mean([kept[y][sex, age, definition, k] for y in years], axis=0) for years in (before, LAST))
                gaps.append((first, last))
                rows.append(dict(sex=sex, age=age, wealth=definition, group=THIRDS[k] if definition != "all" else "All", first=first[0], last=last[0],
                                 change=last[0] - first[0], margin=1.96 * np.hypot(fay(first), fay(last))))
            if definition != "all":  # how much more the lowest third fell than the highest
                first, last = (gaps[0][i] - gaps[2][i] for i in (0, 1))
                rows.append(dict(sex=sex, age=age, wealth=definition, group="Lowest less highest", first=first[0], last=last[0],
                                 change=last[0] - first[0], margin=1.96 * np.hypot(fay(first), fay(last))))
    return pd.DataFrame(rows)


def widening(kept, definition, before=FIRST, ages=("30-34", "35-39")):
    """Change in the gap between the lowest and highest thirds, averaged over both sexes and these ages."""
    first, last = (100 * np.mean([kept[y][sex, age, definition, 0] - kept[y][sex, age, definition, 2] for y in years for sex in SEXES for age in ages], axis=0)
                   for years in (before, LAST))
    return dict(sex="Both", age=f"{ages[0][:2]}-{ages[-1][-2:]}", wealth=definition, group="Lowest less highest", first=first[0], last=last[0],
                change=last[0] - first[0], margin=1.96 * np.hypot(fay(first), fay(last)))


def check(t):
    """Share with a partner, all wealth groups, against the American Community Survey."""
    c = pd.read_csv(OUT / "coupling_by_employment_us_cells.csv").groupby(["year", "sex", "band"])[["persons", "couples"]].sum()
    acs = (100 * c.couples / c.persons).rename("acs").rename_axis(["year", "sex", "age"]).reset_index()
    m = t[t.wealth == "all"][["year", "sex", "age", "value"]].rename(columns={"value": "sipp"}).merge(acs, how="left")
    return m.assign(gap=m.sipp - m.acs)


def check_cps(d):
    """Share with a partner at 25-34 against the Current Population Survey (Table AD-3), taken the March after."""
    w = d[d.age.isin(["25-29", "30-34"])].assign(c=lambda x: x.partner * x.WPFINWGT).groupby(["sex", "year"])[["c", "WPFINWGT"]].sum()
    c = pd.read_csv(OUT / "coupling_nso.csv")
    c = c[(c.country == "US") & (c.age == "25-34")].assign(year=lambda x: x.year - 1).set_index(["sex", "year"]).share
    m = pd.DataFrame({"sipp": 100 * w.c / w.WPFINWGT, "cps": c}).dropna()
    return m.assign(gap=m.sipp - m.cps).reset_index()


def plot(t, definition, title):
    x = t[t.wealth == definition]
    fig = make_subplots(rows=2, cols=len(AGES), subplot_titles=[f"{s} {a.replace('-', '–')}" for s in SEXES for a in AGES],
                        horizontal_spacing=0.05, vertical_spacing=0.12)
    for i, sex in enumerate(SEXES, 1):
        for j, age in enumerate(AGES, 1):
            for group, color in WEALTH.items():
                g = x[(x.sex == sex) & (x.age == age) & (x.group == group)]
                hover = f"{sex} {age.replace('-', '–')}, {group.lower()}, December %{{x}}: %{{y:.0f}}%<extra></extra>"
                fig.add_traces(trend_traces(g.year, g.value, name=group, color=color, showlegend=i == j == 1, hovertemplate=hover,
                                            breaks=BREAKS), rows=i, cols=j)
    fig.update_yaxes(ticksuffix="%")
    fig.update_xaxes(range=[2012.5, 2024.5], dtick=5, tick0=2010)
    mark_change(fig, 2018.5, "Mostly telephone<br>from 2019")
    for a in fig.layout.annotations:  # the lines at 20-24 run along the bottom of the panel
        if "telephone" in a.text and a.xref in ("x", "x5"):
            a.update(y=1, yanchor="top")
    fig.update_layout(template="plotly_white", title=dict(text=title, font=dict(size=15), y=0.98, yanchor="top"), height=680,
                      hovermode="closest", margin=dict(t=130, r=20, l=50, b=40),
                      legend=dict(orientation="h", x=0, y=1.06, yanchor="bottom", font=dict(size=11)))
    y_limits_switch(fig, y=1.06)
    return fig


if __name__ == "__main__":
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 500)
    rows, kept, new, people = [], {}, {}, []
    for year in YEARS:
        d = load(year)
        r, kept[year] = estimate(d, year, DEFINITIONS)
        rows += r
        if year == 2013 or year in LAST:  # people at their first yearly interview, before the sample loses those who move
            _, new[year] = estimate(d[d.SWAVE == 1].reset_index(drop=True), year, ["own"])
        people.append(d[["year", "sex", "age", "EEDUC", "WPFINWGT", "partner", "own", "TDEBT_ED", "TVAL_HOME"]])
        print(year, d.SWAVE.value_counts().sort_index().to_dict(), "interview mode", d.EINTMODE.value_counts().to_dict() if "EINTMODE" in d else "not given",
              f"| same partner status by relationship: {100 * (d.partner == d.partner_rrel).mean():.1f}%",
              f"| at the interview: {100 * (d.partner == (d.EPNSPOUSE.notna() | d.EPNCOHAB.notna())).mean():.1f}%", flush=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "coupling_by_wealth_us.csv", index=False, float_format="%.3f")
    d = pd.concat(people, ignore_index=True)
    g = groups(d)
    g.round(1).to_csv(OUT / "coupling_by_wealth_us_groups.csv", index=False)
    print(g.round(0).to_string())
    print("people in the smallest group", t[t.wealth == "own"].n.min())
    print(t.groupby("wealth").share.agg(["min", "max"]).round(1))

    c = pd.concat([change(kept, k) for k in ["all", *DEFINITIONS]] + [change(new, "own", [2013]).assign(wealth="first_interview")])
    for ages in (("30-34", "35-39"), ("20-24", "25-29")):
        c = pd.concat([c, pd.DataFrame([widening(kept, k, ages=ages) for k in DEFINITIONS]
                                       + [widening(new, "own", [2013], ages) | {"wealth": "first_interview"}])], ignore_index=True)
    print(c[c.sex == "Both"].round(1).to_string())
    c.round(2).to_csv(OUT / "coupling_by_wealth_us_change.csv", index=False)
    print(c[c.wealth.isin(["all", "own", "first_interview"])].round(1).to_string())
    print(c[c.wealth != "all"].pivot_table(index=["sex", "age", "group"], columns="wealth", values="change").round(1))
    m, cps = check(t), check_cps(d)
    pd.concat([m.rename(columns={"acs": "other"}).assign(source="ACS"), cps.rename(columns={"cps": "other"}).assign(source="CPS", age="25-34")]).round(2).to_csv(
        OUT / "coupling_by_wealth_us_check.csv", index=False)
    print(m.pivot_table(index=["sex", "age"], columns="year", values="gap").round(1), cps.round(1).to_string())
    x = t[t.wealth == "own"]
    series = [v for _, v in x.groupby(["sex", "age", "group"])]
    for what, span in (("zigzag", None), ("visible", 1.05 * x.value.max())):
        print(what, sorted(round(noise_ratio(v.year, v.value, BREAKS, span=span), 3) for v in series))
    write_html(plot(t, "own", "Living with a partner by own wealth, United States"), OUT / "coupling_by_wealth_us.html")
