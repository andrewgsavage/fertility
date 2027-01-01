"""Canada and Spain: share of people aged 20-39, by 5-year age band, living with a partner, by employment and, in Canada,
by own hourly wage, with a shift-share of the change, from open Labour Force Survey files.

Canada: Statistics Canada, Labour Force Survey public use microdata 71M0001X, every month of 2006-2025.
  Partner: MARSTAT 1 (married) or 2 (living in common-law). Employment: LFSSTAT; usual hours at all jobs (UTOTHRS, tenths);
  SCHOOLN (full- or part-time student). Wage: HRLYEARN, usual hourly wage in cents at the main job, employees only.
  https://www150.statcan.gc.ca/n1/pub/71m0001x/2021001/hist/<year>-CSV.zip (30 MB a year, no registration)
Spain: INE, Encuesta de Poblacion Activa microdata, second and fourth quarters of 2005-2025, as in
  living_arrangements/south_east_europe.py, whose totals these match. Partner: NCONY (the partner's person number in the
  home) filled in. Employment: AOI; usual hours in the main job (HORASH), or the person's own answer (PARCO1) where hours
  are unknown or vary; CURSR (formal education in the last four weeks, or a student on holiday). The files have no pay.

Groups as in coupling_by_employment_us.py: full-time is 35 hours or more. Wage groups: no job, self-employed (and unpaid
family workers), then weighted thirds of employees within sex, age band and month, with equal wages kept together.

Standard errors: weighted, for one person per record. The files don't link a person's interviews, so the variance is
multiplied by the most times a person can appear in a year: 6 in Canada (six months running) and 2 in Spain. They don't
allow for clustering by area, which the files don't identify.

    pixi run python analysis/NSO/scripts/coupling_by_employment_canada_spain.py [--charts | --tables]   --charts redraws from the csv file,
    --tables prints the docs' tables

Outputs (analysis/NSO/outputs/):
  coupling_by_employment_canada_spain.csv               by year: share of people and share with a partner in each group
  coupling_by_employment_canada_spain_change.csv        averages of 2009-11 and 2023-25, with 95% intervals
  coupling_by_employment_canada_spain_shift_share.csv   change split into employment mix and within groups
  coupling_by_employment_<country>.html, employment_groups_share_<country>.html   for canada and spain
  coupling_by_wage_canada.html, wage_groups_share_canada.html
"""

import re
import sys
import urllib.request
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from common.paths import data_dir, outputs_dir
from common.plot_colors import NO_INCOME_LINE, income_colors
from common.plotting import write_html
from common.smooth import trend_traces

OUT = outputs_dir("NSO")
LFS = data_dir("NSO") / "lfs_canada"
EPA = data_dir("NSO") / "living_arrangements" / "esp"
BANDS = [f"{a}-{a + 4}" for a in range(20, 40, 5)]
SEXES = ["Men", "Women"]
EMPLOYMENT = ["Employed full-time", "Employed part-time", "Unemployed",
              "Not in labour force, in education", "Not in labour force, not in education"]
WAGE = ["No job", "Self-employed", "Lowest-paid third", "Middle third", "Highest-paid third"]
COLORS = {**dict(zip(EMPLOYMENT, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"])),
          **income_colors(WAGE[2:]), "No job": NO_INCOME_LINE["color"], "Self-employed": "#e08214"}
YEARS = {"Canada": range(2006, 2026), "Spain": range(2005, 2026)}
REPEATS = {"Canada": 6, "Spain": 2}
PERIODS = ([2009, 2010, 2011], [2023, 2024, 2025])
MIN_N, TABLE_N = 50, 100  # people in a group in a year, and in each period
KEYS = ["sex", "age", "breakdown", "group"]


def employment_group(employed, unemployed, student, full_time):
    return np.select([employed & full_time, employed, unemployed, student], EMPLOYMENT[:4], EMPLOYMENT[4])


def canada(year):
    path = LFS / f"{year}-CSV.zip"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(f"https://www150.statcan.gc.ca/n1/pub/71m0001x/2021001/hist/{path.name}", part)
        part.replace(path)
    z, out = zipfile.ZipFile(path), []
    use = {"SURVMNTH", "LFSSTAT", "AGE_12", "SEX", "GENDER", "MARSTAT", "COWMAIN", "UTOTHRS", "HRLYEARN", "SCHOOLN", "FINALWT"}
    for m in sorted(n for n in z.namelist() if re.fullmatch(r"(.*/)?pub\d{4}\.csv", n.lower())):
        t = pd.read_csv(z.open(m), usecols=lambda c: c.upper() in use).rename(columns=str.upper)
        t = t[t.AGE_12.between(2, 5)].rename(columns={"GENDER": "SEX"})
        employed = t.LFSSTAT.isin([1, 2])
        d = pd.DataFrame({"sex": t.SEX.map({1: "Men", 2: "Women"}), "age": t.AGE_12.map(lambda a: BANDS[a - 2]), "w": t.FINALWT,
                          "partner": t.MARSTAT.isin([1, 2]),
                          "employment": employment_group(employed, t.LFSSTAT.eq(3), t.SCHOOLN.isin([2, 3]), t.UTOTHRS >= 350)})
        assert t.UTOTHRS[employed].notna().all() and t.SCHOOLN.notna().all()
        d["wage"] = np.where(employed, "Self-employed", "No job").astype(object)
        paid = employed & t.COWMAIN.isin([1, 2])
        assert t.HRLYEARN[paid].gt(0).all()
        d["pay"] = t.HRLYEARN.where(paid)
        for _, e in d[paid].groupby(["sex", "age"]):
            e = e.sort_values("pay", kind="stable")
            below = (e.w.cumsum() - e.w).groupby(e.pay).transform("min") / e.w.sum()
            d.loc[e.index, "wage"] = np.array(WAGE[2:], dtype=object)[(below * 3).astype(int).clip(0, 2)]
        out.append(d)
    assert len(out) == 12
    return pd.concat(out, ignore_index=True)


def spain(year):
    out = []
    for q in (2, 4):
        z = zipfile.ZipFile(EPA / f"datos_{q}t{year % 100:02d}.zip")
        f = next(n for n in z.namelist() if re.search(r"CSV/EPA.*\.(csv|tab)$", n))
        t = pd.read_csv(z.open(f), sep="\t", dtype=str, usecols=lambda c: c in {
            "EDAD5", "EDAD1", "SEXO1", "NCONY", "AOI", "HORASH", "PARCO1", "CURSR", "FACTOREL"})
        age = t["EDAD5" if "EDAD5" in t else "EDAD1"].astype(int)
        t, age = t[age.isin(range(20, 40, 5))], age[age.isin(range(20, 40, 5))]
        num = lambda c: pd.to_numeric(t[c].str.strip(), errors="coerce")
        hours = num("HORASH") // 100
        full = (hours >= 35).where(hours.between(1, 98), num("PARCO1").eq(1))
        aoi = num("AOI")
        assert aoi.between(3, 9).all()
        out.append(pd.DataFrame({"sex": t.SEXO1.map({"1": "Men", "6": "Women"}), "age": age.map(lambda a: f"{a}-{a + 4}"),
                                 "w": t.FACTOREL.str.replace(",", ".").astype(float), "partner": num("NCONY") > 0,
                                 "employment": employment_group(aoi.isin([3, 4]), aoi.isin([5, 6]), num("CURSR").isin([1, 2]), full)}))
    return pd.concat(out, ignore_index=True)


def estimates(d, repeats):
    """Each group's share of people and share with a partner, with standard errors."""
    out = []
    for (sex, age), a in d.groupby(["sex", "age"]):
        parts = [("all", pd.Series("All", index=a.index))] + [(k, a[k]) for k in ("employment", "wage") if k in a]
        for breakdown, group in parts:
            for g in group.unique():
                x, other = a[group == g], a.w[group != g]
                r, s = np.average(x.partner, weights=x.w), x.w.sum() / a.w.sum()
                se = lambda score2: 100 * np.sqrt(repeats * score2)
                out.append((sex, age, breakdown, g, 100 * r, se((x.w ** 2 * (x.partner - r) ** 2).sum()) / x.w.sum(), 100 * s,
                            se((x.w ** 2).sum() * (1 - s) ** 2 + (other ** 2).sum() * s ** 2) / a.w.sum(), len(x) // repeats))
    return pd.DataFrame(out, columns=[*KEYS, "couple_rate", "couple_se", "share", "share_se", "n"])


def period(t, years):
    rms = lambda s: np.sqrt((s ** 2).sum()) / len(s)
    return t[t.year.isin(years)].groupby(["country", *KEYS]).agg(
        couple_rate=("couple_rate", "mean"), couple_se=("couple_se", rms), share=("share", "mean"), share_se=("share_se", rms),
        n=("n", "sum"))


def change(t):
    m = period(t, PERIODS[0]).join(period(t, PERIODS[1]), lsuffix="_0", rsuffix="_1").reset_index()
    for k, se in (("couple_rate", "couple_se"), ("share", "share_se")):
        m[f"{k}_change"] = m[f"{k}_1"] - m[f"{k}_0"]
        m[f"{k}_ci"] = 1.96 * np.hypot(m[f"{se}_0"], m[f"{se}_1"])
    return m


def shift_share(m):
    out = []
    for breakdown in ("employment", "wage"):
        for (c, sex, age), x in m[m.breakdown == breakdown].groupby(["country", "sex", "age"]):
            mix = ((x.share_1 - x.share_0) * (x.couple_rate_0 + x.couple_rate_1)).sum() / 200
            within = (x.share_0 + x.share_1) / 200 * (x.couple_rate_1 - x.couple_rate_0)
            out.append(dict(country=c, breakdown=breakdown, sex=sex, age=age, change=mix + within.sum(), mix=mix, within_groups=within.sum(),
                            full_time=within[x.group == "Employed full-time"].sum() if breakdown == "employment" else np.nan))
    return pd.DataFrame(out)


def plot(t, country, breakdown, order, y, title, ytitle, top):
    fig = make_subplots(rows=2, cols=4, shared_yaxes=True, vertical_spacing=0.12, horizontal_spacing=0.03,
                        subplot_titles=[f"{s} {b.replace('-', '–')}" for s in SEXES for b in BANDS])
    t = t[(t.country == country) & (t.breakdown == breakdown) & (t.n >= MIN_N)]
    for i, sex in enumerate(SEXES):
        for j, age in enumerate(BANDS):
            for g in order:
                x = t[(t.sex == sex) & (t.age == age) & (t.group == g)]
                for tr in trend_traces(x.year, x[y], name=g, color=COLORS[g], showlegend=i == j == 0,
                                       dash=NO_INCOME_LINE["dash"] if g == "No job" else None,
                                       hovertemplate=f"{sex} {age.replace('-', '–')}, {g.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"):
                    fig.add_trace(tr, row=i + 1, col=j + 1)
    if country == "Spain":
        for i in (1, 2):
            for j in range(1, 5):
                fig.add_vline(x=2020.5, line=dict(color="#666666", width=1, dash="dot"), row=i, col=j,
                              **(dict(annotation_text="Survey changes", annotation_position="bottom left",
                                      annotation_font=dict(size=10, color="#666666")) if j == 4 and y == "couple_rate" else {}))
    fig.update_yaxes(ticksuffix="%", range=[0, top])
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_xaxes(dtick=10, tick0=2010, range=[2004, 2026])
    fig.update_layout(template="plotly_white", title=f"{country}: {title}", height=720, legend=dict(orientation="h", y=-0.1),
                      margin=dict(t=90), hovermode="closest")
    return fig


def tables(m, shift, country):
    minus = lambda s: s.replace("-", "−")

    def cell(x, k):
        if x is None or min(x.n_0, x.n_1) < TABLE_N:
            return "–"
        c = round(x[f"{k}_change"])
        return minus(f"{x[f'{k}_0']:.0f} → {x[f'{k}_1']:.0f}% ({'+' if c > 0 else ''}{c} ± {max(1, round(x[f'{k}_ci']))})")

    head = " | ".join(b.replace("-", "–") for b in BANDS)
    wage = [("couple_rate", "wage", [*WAGE, "All"], "Living with a partner, by own hourly wage"),
            ("share", "wage", WAGE, "Share of all people in each wage group")]
    for k, breakdown, order, title in (wage if country == "Canada" else []) + [
            ("couple_rate", "employment", [*EMPLOYMENT, "All"], "Living with a partner, by employment"),
            ("share", "employment", EMPLOYMENT, "Share of all people in each employment group")]:
        print(f"**{title}**\n")
        for sex in SEXES:
            print(f"| {sex} | {head} |\n|---|--:|--:|--:|--:|")
            for g in order:
                x = m[(m.country == country) & (m.sex == sex) & (m.breakdown == ("all" if g == "All" else breakdown)) & (m.group == g)].set_index("age")
                print(f"| {g} | {' | '.join(cell(x.loc[b] if b in x.index else None, k) for b in BANDS)} |")
            print()
    print("**Change in the share with a partner, points**\n\n| | Change | Employment mix | Within groups | of which full-time employed |\n|---|--:|--:|--:|--:|")
    for r in shift[(shift.country == country) & (shift.breakdown == "employment")].itertuples():
        print(minus(f"| {r.sex} {r.age.replace('-', '–')} | " + " | ".join(
            f"{v:+.1f}" for v in (r.change, r.mix, r.within_groups, r.full_time)) + " |"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    stem = "coupling_by_employment_canada_spain"
    if "--tables" in sys.argv:
        m, shift = (pd.read_csv(OUT / f"{stem}_{k}.csv") for k in ("change", "shift_share"))
        for c in YEARS:
            print(f"<<<{c}>>>")
            tables(m, shift, c)
        sys.exit()
    if "--charts" in sys.argv:
        t = pd.read_csv(OUT / f"{stem}.csv")
    else:
        frames = []
        for c, read in (("Canada", canada), ("Spain", spain)):
            for y in YEARS[c]:
                frames.append(estimates(read(y), REPEATS[c]).assign(country=c, year=y))
                print(c, y, flush=True)
        t = pd.concat(frames, ignore_index=True)
        t[["country", "year", *KEYS, "couple_rate", "couple_se", "share", "share_se", "n"]].round(3).to_csv(OUT / f"{stem}.csv", index=False)
    m = change(t)
    m.round(2).to_csv(OUT / f"{stem}_change.csv", index=False)
    shift_share(m).round(2).to_csv(OUT / f"{stem}_shift_share.csv", index=False)
    for c in YEARS:
        for breakdown, order, k, name, title, ytitle in (
                ("employment", EMPLOYMENT, "couple_rate", "coupling_by_employment", "living with a partner, by employment", "% with a partner"),
                ("employment", EMPLOYMENT, "share", "employment_groups_share", "share of all people in each employment group", "% of age group"),
                ("wage", WAGE, "couple_rate", "coupling_by_wage", "living with a partner, by own hourly wage", "% with a partner"),
                ("wage", WAGE, "share", "wage_groups_share", "share of all people in each wage group", "% of age group")):
            if breakdown == "wage" and c != "Canada":
                continue
            top = 50 if (breakdown, k) == ("wage", "share") else 100
            write_html(plot(t, c, breakdown, order, k, title, ytitle, top), OUT / f"{name}_{c.lower()}.html")
