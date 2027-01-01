"""Mexico, Peru, Argentina, Brazil, Chile, Colombia: share of people aged 20-39, by 5-year age band, living with a partner,
by own earnings and by employment, with a shift-share of the change, from open household-survey microdata.

Reads the files coupling_latam_extract.py writes, which says where each variable comes from.

Employment groups as in coupling_by_employment_us.py: full-time is 35 hours or more over all jobs (the main job in Chile).
Workers with no hours (off work that week, or not recorded) are counted as full-time. Earnings groups as in
hbai_coupling_by_earnings.py: no earnings, then weighted thirds of earners within sex, age band and year (and quarter or
month, where a year pools several), with equal amounts kept together.

Standard errors: Taylor linearisation of each ratio, summed within clusters (survey areas, or dwellings in Argentina and
Colombia) and compared within strata. In averages over years, a cluster visited in several years counts once. The
earnings thirds' limits are taken as fixed.

    pixi run python analysis/NSO/scripts/coupling_by_earnings_latam.py [--tables]   --tables prints the docs' tables

Outputs (analysis/NSO/outputs/):
  coupling_by_earnings_latam.csv               by year: share of people and share with a partner in each group
  coupling_by_earnings_latam_change.csv        first and last periods, with 95% intervals
  coupling_by_earnings_latam_shift_share.csv   change split into employment mix and within groups
  for Mexico, Peru and Argentina, and with the ending _brazil_chile_colombia for the others:
  coupling_by_earnings_latam.html, earnings_groups_share_latam.html,
  coupling_by_employment_latam.html, employment_groups_share_latam.html
"""

import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import coupling_latam_extract as extract
from common.paths import outputs_dir
from common.plot_colors import NO_INCOME_LINE, income_colors
from common.plotting import write_html
from common.smooth import noise_ratio, trend_traces

OUT = outputs_dir("NSO")
BANDS = [f"{a}-{a + 4}" for a in range(20, 40, 5)]
SEXES = {1: "Men", 2: "Women"}
EMPLOYMENT = ["Employed full-time", "Employed part-time", "Unemployed",
              "Not in labour force, in education", "Not in labour force, not in education"]
EARNINGS = ["No earnings", "Lowest third", "Middle third", "Highest third"]
COLORS = {**dict(zip(EMPLOYMENT, ["#1f77b4", "#2ca02c", "#d62728", "#9467bd", "#ff7f0e"])),
          **income_colors(EARNINGS[1:]), "No earnings": NO_INCOME_LINE["color"]}
YEARS = {"Mexico": list(range(2008, 2025, 2)), "Peru": list(range(2008, 2026)),
         "Argentina": [y for y in range(2003, 2026) if y != 2015],
         "Brazil, PNAD": [2004, 2006, 2008, 2009, 2011, 2012], "Brazil": [2012, 2014, 2016, 2018, 2019, 2022, 2023, 2024, 2025],
         "Chile": [2006, 2009, 2011, 2013, 2015, 2017, 2022, 2024],
         "Colombia": [y for y in range(2010, 2025) if y != 2021]}
NO_EARNINGS = {("Colombia", 2020)}  # missing for 26% of workers
PERIODS = {"Mexico": ([2010], [2024]), "Peru": ([2009, 2010, 2011], [2023, 2024, 2025]),
           "Argentina": ([2009, 2010, 2011], [2023, 2024, 2025]),
           "Brazil": ([2012], [2025]), "Chile": ([2011], [2024]), "Colombia": ([2010, 2011, 2012], [2022, 2023, 2024])}
# relaunched survey; new series; new area codes and a 2.5-point rise
BREAKS = {"Argentina": (2016,), "Mexico": (2016,), "Peru": (2015,),
          "Brazil": (2012,), "Chile": (2022,), "Colombia": (2022,)}  # other survey; new sample; redesigned survey
SETS = {"": ["Mexico", "Peru", "Argentina"], "_brazil_chile_colombia": ["Brazil", "Chile", "Colombia"]}
SMOOTHED = {""}  # the others have too few years between breaks
PHONE = {"Peru", "Argentina"}  # 2020 interviews wholly or partly by telephone
MIN_N = 50  # people in a group in a year
TABLE_N = 100  # people in a group in each period


# ---------------------------------------------------------------- groups
def load(country, years):
    """People in the years given, with age band, employment group and earnings third."""
    frames = []
    for y in years:
        d = pd.read_csv(extract.path(country, y), dtype={"pid": str, "stratum": str, "psu": str})
        lo = d.age.astype(int) // 5 * 5
        d["band"] = lo.astype(str) + "-" + (lo + 4).astype(str)
        d["sex"] = d.sex.map(SEXES)
        emp, stu = d.employed.eq(1), d.student.eq(1)
        if "unemployed" in d:
            d["employment"] = np.select([emp & ((d.hours >= 35) | ~(d.hours > 0)), emp, d.unemployed.eq(1), stu],
                                        EMPLOYMENT[:4], EMPLOYMENT[4])
        d["third"] = pd.Series(np.where(d.earnings.isna(), None, "No earnings"), index=d.index, dtype=object)
        for _, e in d[(d.earnings > 0) & (d.w_earnings > 0)].groupby(["sex", "band", "round"]):
            e = e.sort_values("earnings", kind="stable")
            below = (e.w_earnings.cumsum() - e.w_earnings).groupby(e.earnings).transform("min") / e.w_earnings.sum()
            d.loc[e.index, "third"] = np.array(EARNINGS[1:], dtype=object)[(below * 3).astype(int).clip(0, 2)]
        if (country, y) in NO_EARNINGS:
            d["third"] = None
        frames.append(d.drop(columns=["hours", "student", "earnings", "round"]).assign(year=y))
    return pd.concat(frames, ignore_index=True)


# ---------------------------------------------------------------- shares and standard errors
def estimates(d):
    """Mean over the years in d of each group's share of people and share with a partner, with standard errors."""
    psu, names = pd.factorize(d.psu)
    stratum = pd.factorize(d.groupby(psu).stratum.first())[0]
    n = np.bincount(stratum)
    years = d.year.unique()

    def se(score, rows):
        z = np.bincount(psu[rows], weights=score, minlength=len(names))
        centred = z - np.where(n > 1, np.bincount(stratum, weights=z) / n, 0)[stratum]
        return 100 * np.sqrt((centred ** 2 * (n / np.maximum(n - 1, 1))[stratum]).sum())

    out = []
    for (sex, band), a in d.groupby(["sex", "band"]):
        parts = [("all", pd.Series("All", index=a.index), a, "w")]
        if "employment" in a and a.employment.notna().all():
            parts.append(("employment", a.employment, a, "w"))
        k = a[a.third.notna() & (a.w_earnings > 0)]
        if len(k):
            parts.append(("earnings", k.third, k, "w_earnings"))
        for breakdown, group, base, weight in parts:
            w, y = base[weight].to_numpy(), base.year.to_numpy()
            total = pd.Series(w).groupby(y).transform("sum").to_numpy()
            for g in group.unique():
                is_g = group.eq(g).to_numpy()
                in_g = pd.Series(w * is_g).groupby(y).transform("sum").to_numpy()
                partner = base.partner.to_numpy()
                with np.errstate(invalid="ignore", divide="ignore"):
                    rate = pd.Series(w * is_g * partner).groupby(y).transform("sum").to_numpy() / in_g
                    share = in_g / total
                    rate_score = np.nan_to_num(w * is_g * (partner - rate) / in_g) / len(years)
                    share_score = w * (is_g - share) / total / len(years)
                rows = base.index.to_numpy()
                first = pd.DataFrame({"y": y, "r": rate, "s": share}).drop_duplicates("y")
                out.append(dict(sex=sex, age=band, breakdown=breakdown, group=g, couple_rate=100 * first.r.mean(),
                                couple_se=se(rate_score, rows), share=100 * first.s.mean(), share_se=se(share_score, rows),
                                n=base[is_g].groupby("year").pid.nunique().sum()))
    return pd.DataFrame(out)


def by_year():
    frames = []
    for c, years in YEARS.items():
        for y in years:
            d = load(c, [y])
            frames.append(estimates(d).assign(country=c, year=y))
            print(c, y, f"{len(d):,} rows", flush=True)
    t = pd.concat(frames, ignore_index=True)
    return t[["country", "year", *[k for k in t if k not in ("country", "year")]]]


def change():
    keys, frames = ["country", "sex", "age", "breakdown", "group"], []
    for c, pair in PERIODS.items():
        a, b = (estimates(load(c, years)).assign(country=c) for years in pair)
        frames.append(a.merge(b, on=keys, how="outer", suffixes=("_0", "_1")))
    m = pd.concat(frames, ignore_index=True)
    for k, se in (("couple_rate", "couple_se"), ("share", "share_se")):
        m[f"{k}_change"] = m[f"{k}_1"] - m[f"{k}_0"]
        m[f"{k}_ci"] = 1.96 * np.hypot(m[f"{se}_0"], m[f"{se}_1"])
    return m[keys + [k for k in m if k not in keys]]


def shift_share(m):
    out = []
    for (c, sex, age), x in m[m.breakdown == "employment"].groupby(["country", "sex", "age"]):
        mix = ((x.share_1 - x.share_0) * (x.couple_rate_0 + x.couple_rate_1)).sum() / 200
        within = (x.share_0 + x.share_1) / 200 * (x.couple_rate_1 - x.couple_rate_0)
        full = within[x.group == "Employed full-time"].sum()
        out.append(dict(country=c, sex=sex, age=age, change=mix + within.sum(), employment_mix=mix,
                        within_groups=within.sum(), full_time=full))
    return pd.DataFrame(out)


# ---------------------------------------------------------------- charts
def plot(t, countries, breakdown, order, y, title, ytitle, top, phone_y=0, smooth=True):
    fig = make_subplots(rows=3, cols=4, shared_yaxes=True, shared_xaxes=True, vertical_spacing=0.07,
                        horizontal_spacing=0.025,
                        subplot_titles=[f"{c}, {b.replace('-', '–')}" for c in countries for b in BANDS])
    sexes = []
    t = t[t.breakdown == breakdown]
    for sex in SEXES.values():
        for i, c in enumerate(countries):
            for j, b in enumerate(BANDS):
                for g in order:
                    x = t[(t.sex == sex) & (t.country == c) & (t.age == b) & (t.group == g)]
                    if y == "couple_rate":
                        x = x[x.n >= MIN_N]
                    dash = NO_INCOME_LINE["dash"] if g == "No earnings" else None
                    hover = f"{c}, {sex.lower()} {b}, {g.lower()}, %{{x}}: %{{y:.1f}}%<extra></extra>"
                    if y == "couple_rate" and smooth:  # noisy enough to smooth, by noise(); the shares of people aren't
                        traces = trend_traces(x.year, x[y], name=g, color=COLORS[g], showlegend=i == j == 0,
                                              breaks=BREAKS[c], hovertemplate=hover, dash=dash)
                    else:
                        x = x.set_index("year")[[y, "couple_se"]]
                        for b0 in BREAKS[c]:
                            x.loc[b0 - 0.5] = np.nan  # cuts the line
                        x = x.sort_index()
                        bars = dict(array=1.96 * x.couple_se, thickness=0.8, width=0) if y == "couple_rate" else None
                        traces = [go.Scatter(x=x.index, y=x[y], error_y=bars, name=g, legendgroup=g, showlegend=i == j == 0,
                                             mode="lines+markers", marker_size=4, line=dict(color=COLORS[g], width=1.8, dash=dash),
                                             hovertemplate=hover)]
                    for tr in traces:
                        tr.visible = sex == "Men"
                        fig.add_trace(tr, row=i + 1, col=j + 1)
                        sexes.append(sex)
    for i, c in enumerate(countries):
        for j in range(4 if c in PHONE else 0):
            fig.add_vline(x=2019.5, line=dict(color="#666666", width=1, dash="dot"), row=i + 1, col=j + 1,
                          **(dict(annotation_text="By phone", annotation_position="bottom left",
                                  annotation_yshift=phone_y, annotation_font=dict(size=10, color="#666666")) if j == 3 else {}))
    fig.update_yaxes(ticksuffix="%", range=[0, top])
    fig.update_yaxes(title_text=ytitle, col=1)
    fig.update_xaxes(dtick=10, tick0=2010, range=[2002, 2026], showticklabels=True)
    fig.update_layout(template="plotly_white", title=title, height=880, hovermode="closest", margin=dict(t=100),
                      legend=dict(orientation="h", y=-0.06),
                      updatemenus=[dict(type="buttons", direction="right", x=1, xanchor="right", y=1.05, yanchor="bottom",
                                        buttons=[dict(label=s, method="update", args=[{"visible": [k == s for k in sexes]}])
                                                 for s in SEXES.values()])])
    return fig


def noise(t):
    """Share of series passing the two tests in AGENTS.md for smoothing."""
    for b, y, top in (("earnings", "couple_rate", 90), ("employment", "couple_rate", 90), ("earnings", "share", 80),
                      ("employment", "share", 100)):
        r = [(noise_ratio(x.year, x[y], BREAKS[k[0]]), noise_ratio(x.year, x[y], BREAKS[k[0]], span=top))
             for k, x in t[t.breakdown == b].groupby(["country", "sex", "age", "group"])]
        print(b, y, f"zigzag {np.mean([a >= 0.1 for a, _ in r]):.0%}, both {np.mean([a >= 0.1 and v >= 0.02 for a, v in r]):.0%}")


# ---------------------------------------------------------------- tables for the docs
def tables(m, shift, countries):
    minus = lambda s: s.replace("-", "−")

    def cell(x, k):
        if x is None or min(x.n_0, x.n_1) < TABLE_N or pd.isna(x[f"{k}_change"]):
            return "–"
        c = round(x[f"{k}_change"])
        return minus(f"{x[f'{k}_0']:.0f} → {x[f'{k}_1']:.0f}% ({'+' if c > 0 else ''}{c} ± {x[f'{k}_ci']:.0f})")

    head = " | ".join(b.replace("-", "–") for b in BANDS)
    for k, breakdown, order, title in (("couple_rate", "earnings", [*EARNINGS, "All"], "Living with a partner, by own earnings"),
                                       ("share", "earnings", EARNINGS, "Share of all people in each earnings group"),
                                       ("couple_rate", "employment", [*EMPLOYMENT, "All"], "Living with a partner, by employment"),
                                       ("share", "employment", EMPLOYMENT, "Share of all people in each employment group")):
        print(f"**{title}**\n")
        for sex in SEXES.values():
            print(f"| {sex} | | {head} |\n|---|---|--:|--:|--:|--:|")
            for c in countries:
                for g in order:
                    x = m[(m.country == c) & (m.sex == sex) & (m.breakdown == ("all" if g == "All" else breakdown)) & (m.group == g)].set_index("age")
                    row = [cell(x.loc[b] if b in x.index else None, k) for b in BANDS]
                    print(f"| {c} | {g} | {' | '.join(row)} |")
            print()
    print("**Change in the share with a partner, points**\n\n| Shift-share | | Change | Employment mix | Within groups | of which full-time employed |\n|---|---|--:|--:|--:|--:|")
    for r in shift.itertuples():
        if r.country in countries:
            print(minus(f"| {r.country} | {r.sex} {r.age.replace('-', '–')} | " + " | ".join(
                f"{v:+.1f}" for v in (r.change, r.employment_mix, r.within_groups, r.full_time)) + " |"))


if __name__ == "__main__":
    if "--tables" in sys.argv:
        sys.stdout.reconfigure(encoding="utf-8")
        m, shift = (pd.read_csv(OUT / f"coupling_by_earnings_latam_{k}.csv") for k in ("change", "shift_share"))
        for name, countries in SETS.items():
            print(f"<<<{name}>>>")
            tables(m, shift, countries)
        sys.exit()
    t = by_year()
    t.round(3).to_csv(OUT / "coupling_by_earnings_latam.csv", index=False)
    m = change()
    m.round(2).to_csv(OUT / "coupling_by_earnings_latam_change.csv", index=False)
    shift_share(m).round(2).to_csv(OUT / "coupling_by_earnings_latam_shift_share.csv", index=False)
    for end, countries in SETS.items():
        noise(t[t.country.isin(countries)])
        # Brazil's older survey up to 2011, then the newer one
        shown = t[~((t.country == "Brazil, PNAD") & (t.year == 2012))].replace({"country": {"Brazil, PNAD": "Brazil"}})
        for breakdown, order, k, name, title, ytitle, top in (
                ("earnings", EARNINGS, "couple_rate", "coupling_by_earnings", "Living with a partner, by own earnings", "% with a partner", 100),
                ("earnings", EARNINGS, "share", "earnings_groups_share", "Share of all people in each earnings group", "% of age group", 80),
                ("employment", EMPLOYMENT, "couple_rate", "coupling_by_employment", "Living with a partner, by employment", "% with a partner", 100),
                ("employment", EMPLOYMENT, "share", "employment_groups_share", "Share of all people in each employment group", "% of age group", 100)):
            fig = plot(shown, countries, breakdown, order, k, title, ytitle, top, {("share", 80): 105, ("share", 100): 103}.get((k, top), 0),
                       end in SMOOTHED)
            write_html(fig, OUT / f"{name}_latam{end}.html")
