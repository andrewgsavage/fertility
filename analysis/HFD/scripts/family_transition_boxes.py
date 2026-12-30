"""Block diagrams with a box per age on docs/steps/, drawn as SVG.

Each box is a value for people of an age now ÷ the value for people of that age around 2010.

couple            % of women in a couple, latest three years ÷ 2009-2011 (Denmark, Finland, Netherlands)
marriage_rates    marriage rate of women, latest three years ÷ 2009-2011; no median, as each country's rate is defined differently
first_birth       % with a child ÷ % in a couple, latest three years common to both sources ÷ 2009-2011
couple_births     births per woman in a couple, 2022-2024 ÷ 2009-2011 (US, England and Wales)
birth_rates       first- and second-birth rates, latest three years ÷ 2009-2011, standardised within the age band
                  to the 2009-2011 age distribution of women at risk; median across countries
us_education      US birth rate by education, 2022 and 2024 ÷ 2008-2012
socialising       adults' time with friends or socialising, latest survey ÷ about 2010, by survey age band
education         % of women with medium or high, and with high, education, latest years ÷ about 2010; coloured neutrally, as the effect on coupling differs
                  between countries
school_to_couple  desire to marry, dating and socialising at school age, by age in NOW
school_to_birth   desire for children, and wanting none, at school age, by age in NOW
childless_desires childless women who want no children (US, Austria, Mexico; all women in Peru), the rest, and the first-birth
                  rate over the same years where HFD has it

For the last two, people aged a in NOW were asked at school age in the year NOW - a + school age. They are compared
with people aged a in 2010, asked 14 years earlier; survey years in between are interpolated. Desires in the US
and Hong Kong have no earlier surveys, so they are compared with pupils in 2010-12 (US) and 2011 (Hong Kong, and Mexico for
wanting no children, interpolated).

Hovering over a box shows the figures it was calculated from. Diagrams with several rows open on one row, the overview
(a median, all women or the United States), and a checkbox shows the rest (docs/_static/diagram-rows.css).

Inputs: data_dir("HFD")/HFD (mi.txt, exposRRpa.txt); analysis/NSO/outputs/coupling_nso.csv and marriage_rates_by_age.csv;
analysis/ACS/outputs/birth_rate_ratio_by_education_us.csv and acs_births_by_union.csv;
analysis/ONS/outputs/births_by_union_ew.csv; analysis/time_use/intermediate (school_surveys.csv,
mtf_yearly_breakdowns.csv and the files mtf_series.py joins); analysis/time_use/outputs/socialising.csv,
adult_socialising.csv and atus_who_by_year.csv; coupling_by_education_age_us.csv (ACS), women_by_education_asia.csv (NSO),
fertility_by_education_nordic_women.csv and fertility_by_education_europe_women.csv (eurostat);
research/data (survey_jnfs_marriage_intention.csv, survey_enadid_ideal_none.csv, survey_nsfg_intend_none.csv,
survey_census_wanting_children.csv, survey_peru_ideal_children.csv).
Outputs: analysis/HFD/outputs/family_transitions_birth_rates.svg, family_transitions_couple_births.svg,
family_transitions_marriage_rates.svg,
family_transitions_childless_desires.svg and family_transitions_<name>.html for the others, which the pages include, and family_transitions_boxes.csv.
"""

import sys
from typing import NamedTuple

import numpy as np
import pandas as pd

from common.hfd import age_to_int, read_hfd
from common.paths import ANALYSIS, REPO, intermediate_dir, outputs_dir

sys.path.insert(0, str(ANALYSIS / "time_use" / "scripts"))
from mtf_series import mtf  # noqa: E402

OUT = outputs_dir("HFD")
BASE = [2009, 2010, 2011]
NOW, THEN = 2024, 2010
PARITIES = ["E0x", "E1x", "E2x", "E3x", "E4px"]
REGISTERS = {"Denmark": "DNK", "Finland": "FIN", "Netherlands": "NLD"}
ADULT = {"18–24": (18, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
RATE = {"<25": (15, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
SCHOOL = {"20–24": (20, 24), "25–29": (25, 29), "30–34": (30, 34), "35–39": (35, 39)}
EDUCATION = {f"{a}–{a + 4}": f"{a}-{a + 4}" for a in range(20, 45, 5)}
CHILDLESS = {"20–24": (20, 24), "25–29": (25, 29), "30–34": (30, 34)}
MARRIAGE = "Marriage rate of women"
FRIENDS = "Time with friends or socialising"
LEVELS = {"Medium or high education": ["medium", "high"], "High education": ["high"]}  # ISCED 3-8 and 5-8
NEUTRAL = set(LEVELS)  # measures whose effect on births is unclear
NONE, OPEN, FIRST = "Want no children", "Do not rule them out", "First-birth rate"
LAST_FIRST_YEAR = 2018  # a country's rates must run to at least this year
# Hong Kong girls, Form 3 and above, % planning to marry (with or without children), % planning to marry and have
# children, and % planning to marry without children or to do neither: Family Planning Association, Youth Sexuality Study 2016 report and 2021 briefing.
HK_YEARS = [2006, 2011, 2016, 2021]
HK_MARRY = [74, 94, 92, 80]
HK_CHILDREN = [61, 79, 74, 54]
HK_NONE = [13 + 4, 15 + 5, 18 + 6, 26 + 18]


class Box(NamedTuple):
    ratio: float
    detail: str  # the calculation, shown on hover


# ---------- values ----------

def span(years):
    lo, hi = min(years), max(years)
    return f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"


def exposures():
    e = read_hfd("exposRRpa.txt", ["code", "year", "age", *PARITIES])
    e["age"] = age_to_int(e.age)
    return e


def band_mean(table, ages, years):
    """Mean over years, then unweighted over single ages, of an age x year table."""
    return table.loc[ages[0]:ages[1], years].mean(axis=1).mean()


def register_ratios(e):
    """(couple, mothers per woman in a couple): {country: [Box per ADULT band]}."""
    c = pd.read_csv(outputs_dir("NSO") / "coupling_nso.csv")
    c = c[(c.sex == "Women") & c.country.isin(list(REGISTERS))]
    c = c.assign(age=pd.to_numeric(c.age, errors="coerce")).dropna(subset=["age"])  # single ages, not pooled bands
    e = e.assign(mother=100 - 100 * e.E0x / e[PARITIES].sum(axis=1))
    couple, ratio = {}, {}
    for country, code in REGISTERS.items():
        k = c[c.country == country].pivot(index="age", columns="year", values="share")
        m = e[e.code == code].pivot(index="age", columns="year", values="mother")
        late = sorted(k.columns)[-3:]
        both = sorted(set(k.columns) & set(m.columns))[-3:]
        couple[country], ratio[country] = [], []
        for name, b in ADULT.items():
            new, old = band_mean(k, b, late), band_mean(k, b, BASE)
            couple[country].append(Box(new / old, f"{country}, women aged {name}, % in a couple\n{span(late)}: "
                                                  f"{new:.1f}%\n{span(BASE)}: {old:.1f}%\n"
                                                  f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
            lines, per = [f"{country}, women aged {name}, % with a child ÷ % in a couple"], []
            for ys in (both, BASE):
                mothers, partnered = band_mean(m, b, ys), band_mean(k, b, ys)
                per.append(mothers / partnered)
                lines.append(f"{span(ys)}: {mothers:.1f}% ÷ {partnered:.1f}% = {per[-1]:.3f}")
            lines.append(f"{per[0]:.3f} ÷ {per[1]:.3f} = {per[0] / per[1]:.2f}")
            ratio[country].append(Box(per[0] / per[1], "\n".join(lines)))
    return couple, ratio


def marriage_rate_ratios():
    """{country: [Box per SCHOOL band]}."""
    d = pd.read_csv(outputs_dir("NSO") / "marriage_rates_by_age.csv")
    out = {}
    for (country, per), g in d.groupby(["country", "per"], sort=False):
        t = g.pivot(index="year", columns="age", values="rate")
        late = sorted(t.index)[-3:]
        out[country] = []
        for name in SCHOOL:
            new, old = t.loc[late, name].mean(), t.loc[BASE, name].mean()
            out[country].append(Box(new / old, f"{country}, marriages a year per 1,000 {per} aged {name}\n{span(late)}: "
                                               f"{new:.1f}\n{span(BASE)}: {old:.1f}\n{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
    return out


def adult_socialising():
    """{row label: {FRIENDS: [Box per SCHOOL band]}}, both sexes. A survey band covering several SCHOOL bands gives the same Box to
    each, drawn as one wide box. 35-44 stands for 35-39, and 15-24 or 16-24 for 20-24."""
    us = pd.read_csv(outputs_dir("time_use") / "atus_who_by_year.csv").rename(columns={"TUYEAR": "year"})
    us = us[(us.measure == "friends") & (us.sex == "All")]
    adult = pd.read_csv(outputs_dir("time_use") / "adult_socialising.csv")
    soc = pd.read_csv(outputs_dir("time_use") / "socialising.csv")

    def ratio(g, row, age, what, unit, late, base):
        v = g.set_index("year").value
        new, old = v.loc[late].mean(), v.loc[base].mean()
        return Box(new / old, f"{row}, ages {age}, {what}\n{span(late)}: {new:.1f}{unit}\n{span(base)}: {old:.1f}{unit}\n"
                              f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}")

    def row(d, label, bands, *args):
        """bands: {age band in the file: number of SCHOOL bands it covers}."""
        out = []
        for age, n in bands.items():
            out += [ratio(d[d.age == age], label, age, *args)] * n
        return {FRIENDS: out + [None] * (len(SCHOOL) - len(out))}

    def pick(d, country, measure, group="all"):
        d = d[(d.country == country) & (d.measure == measure)]
        return d[d.group == group] if "group" in d else d

    def europe(ages):
        """Median of the countries with all three surveys. The 2010 value is on a straight line from 2006 to 2015. Estonia is
        left out, as on the Socialising page: its jump in 2022 is probably a change of method."""
        d = soc[(soc.measure == "daily_friends") & (soc.age == ages) & (soc.country != "Estonia")]
        t = d.pivot(index="country", columns="year", values="value").dropna()
        v = t[2022] / (t[2006] + (t[2015] - t[2006]) * 4 / 9)
        return Box(v.median(), f"Europe, ages {ages}, meet friends every day\nEach country: 2022 ÷ 2010, interpolated between 2006 "
                               f"and 2015\n{len(v)} countries: lowest {v.min():.2f}, highest {v.max():.2f}\n"
                               f"Below 1 in {(v < 1).sum()} countries\nMedian = {v.median():.2f}"), len(v)

    single = dict.fromkeys(SCHOOL, 1)
    tens = {"15–24": 1, "25–34": 2, "35–44": 1}
    minutes = ("minutes a day with friends", " min", [2023, 2024, 2025], BASE)
    saw = ("saw a friend that day", "%", [2022], [2010])
    (young, n), (older, _) = europe("16–24"), europe("25–34")
    return {
        "United States": row(us[us.living == "All"], "United States", single, *minutes),
        "United States, no partner": row(us[us.living == "Without a partner"], "United States, no partner at home", single, *minutes),
        "Canada": row(pick(adult, "Canada", "saw_friends"), "Canada", tens, *saw),
        "Canada, no partner": row(pick(adult, "Canada", "saw_friends", "no partner"), "Canada, no partner at home", tens, *saw),
        "Japan": row(pick(adult, "Japan", "social_life"), "Japan", {"20–24": 1, "25–29": 1, "30–39": 2},
                     "minutes a day of social life", " min", [2021], [2011]),
        "South Korea": row(pick(adult, "South Korea", "face_to_face"), "South Korea", {"20–29": 2, "30–39": 2},
                           "minutes a day socialising face to face", " min", [2024], [2009]),
        "Italy": row(pick(adult, "Italy", "daily_friends"), "Italy", {"20–24": 1, "25–34": 2, "35–44": 1},
                     "see friends every day", "%", [2023, 2024, 2025], BASE),
        "Norway": row(pick(soc, "Norway", "socialising"), "Norway", {"16–24": 1, "25–44": 3},
                      "minutes a day socialising", " min", [2022], [2010]),
        "Sweden": row(pick(soc, "Sweden", "weekly_friends"), "Sweden", {"16–24": 1, "25–34": 2},
                      "see friends every week", "%", [2020], [2009, 2011]),
        f"Europe, median of {n} countries": {FRIENDS: [young, older, older, None]},
    }


def education_level_ratios():
    """{row label: {level: [Box per SCHOOL band]}}: % of women whose highest level is in each of LEVELS, latest ÷ about 2010."""

    def box(label, age, level, share, late, base):
        new, old = share.loc[late].mean(), share.loc[base].mean()
        return Box(new / old, f"{label}, women aged {age}, % with {level.lower()}\n{span(late)}: {new:.1f}%\n{span(base)}: {old:.1f}%\n"
                              f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}")

    def shares(file):
        d = pd.read_csv(outputs_dir("eurostat") / f"fertility_by_education_{file}_women.csv")
        t = d.pivot_table(index=["geo", "age", "year"], columns="ed", values="women").dropna()
        t = t.rename(columns={"tertiary": "high"})
        return pd.DataFrame({k: 100 * t[v].sum(axis=1) / t.sum(axis=1) for k, v in LEVELS.items()})

    us = pd.read_csv(outputs_dir("ACS") / "coupling_by_education_age_us.csv")
    us["level"] = us.education.map({"Less than high school": "low", "High school": "medium", "Some college": "medium",
                                    "Bachelor's or more": "high"})
    asia = pd.read_csv(outputs_dir("NSO") / "women_by_education_asia.csv")
    nordic, europe = shares("nordic"), shares("europe")
    n = europe.index.get_level_values("geo")[europe.index.get_level_values("year") == BASE[-1]].nunique()
    out = {c: {} for c in ("United States", "Denmark", "Finland", "Norway", "China", "Japan", "Europe (median)")}
    for level, parts in LEVELS.items():
        boxes = []
        for age, (lo, hi) in SCHOOL.items():
            g = us[us.age.between(lo, hi)]
            share = 100 * g[g.level.isin(parts)].groupby("year").women.sum() / g.groupby("year").women.sum()
            boxes.append(box("United States", age, level, share, [2022, 2024], [2010]))
        out["United States"][level] = boxes

        for country, geo, bands in (("Denmark", "DK", dict.fromkeys(SCHOOL, 1)), ("Finland", "FI", dict.fromkeys(SCHOOL, 1)),
                                    ("Norway", "NO", {"20–24": 1, "25–29": 1, "30–39": 2})):
            boxes = []
            for age, wide in bands.items():
                s = nordic[level].loc[geo, age.replace("–", "-")]
                boxes += [box(country, age, level, s, sorted(s.index)[-3:], [y for y in BASE if y in s.index])] * wide
            out[country][level] = boxes

        for country in ("China", "Japan"):
            g = asia[(asia.country == country) & asia.level.isin(parts)].groupby(["age", "year"], as_index=False).share.sum()
            out[country][level] = [None, *[box(country, a, level, g[g.age == a].set_index("year").share, [2020], [2010])
                                           for a in list(SCHOOL)[1:]]]

        boxes = []
        for age in SCHOOL:
            t = europe[level].xs(age.replace("–", "-"), level="age").unstack("year")
            v = (t[[2023, 2024, 2025]].mean(axis=1) / t[BASE].mean(axis=1)).dropna()
            assert len(v) == n, (level, age, len(v), n)
            boxes.append(Box(v.median(), f"Europe, women aged {age}, % with {level.lower()}\nEach country: 2023–2025 ÷ 2009–2011\n{n} countries: "
                                         f"lowest {v.min():.2f}, highest {v.max():.2f}\nAbove 1 in {(v > 1).sum()} countries\n"
                                         f"Median = {v.median():.2f}"))
        out["Europe (median)"][level] = boxes
    return out


def birth_rate_ratios(e):
    """({First-birth rate, Second-birth rate: [Box per RATE band]}, number of countries)."""
    m = read_hfd("mi.txt", ["code", "year", "age", "m1x", "m2x", "m3x", "m4x", "m5px"])
    m["age"] = age_to_int(m.age)
    d = m.merge(e, on=["code", "year", "age"])
    rows, ends = [], []
    for _, g in d[d.age.between(15, 39)].groupby("code"):
        years = sorted(g.year.unique())
        if not set(BASE) <= set(years) or years[-1] < LAST_FIRST_YEAR:
            continue
        base, late = (g[g.year.isin(ys)].groupby("age").mean(numeric_only=True)
                      for ys in (BASE, range(years[-1] - 2, years[-1] + 1)))
        row = []
        for rate, at_risk in (("m1x", "E0x"), ("m2x", "E1x")):
            for lo, hi in RATE.values():
                w = base.loc[lo:hi, at_risk]
                row.append((late.loc[lo:hi, rate] * w).sum() / (base.loc[lo:hi, rate] * w).sum())
        rows.append(row)
        ends.append(years[-1])
    out, col = {}, iter(np.array(rows).T)
    for title, at_risk in (("First-birth rate", "childless woman"), ("Second-birth rate", "mother of one")):
        out[title] = []
        for name in RATE:
            v = next(col)
            q1, med, q3 = np.quantile(v, [.25, .5, .75])
            out[title].append(Box(med, f"{title} per {at_risk}, ages {'15–24' if name == '<25' else name}\nEach country: "
                                       f"latest three years (ending {span(ends)}) ÷ {span(BASE)}\n{len(v)} countries: lowest "
                                       f"{v.min():.2f}, quartiles {q1:.2f} and {q3:.2f}, highest {v.max():.2f}\n"
                                       f"Below 1 in {(v < 1).sum()} countries\nMedian = {med:.2f}"))
    return out, len(rows)


def couple_birth_ratios():
    """Births per woman in a couple: {country: [Box per SCHOOL band]}. ONS has one group under 30, so the first Box for
    England and Wales covers the first two bands. 2025 is left out: its youngest ONS group is 18-29, not 16-29."""
    us = pd.read_csv(outputs_dir("ACS") / "acs_births_by_union.csv")
    ew = pd.read_csv(outputs_dir("ONS") / "births_by_union_ew.csv")
    bands = ew.age.str.split("-", expand=True).astype(int)
    out = {}
    for country, d, ages in (("United States", us.assign(lo=us.age, hi=us.age), list(SCHOOL.values())),
                             ("England and Wales", ew.assign(lo=bands[0], hi=bands[1]), [(15, 29), (30, 34), (35, 39)])):
        out[country] = []
        for lo, hi in ages:
            g = d[(d.lo >= lo) & (d.hi <= hi)].groupby("year")[["births_coupled", "coupled"]].sum()
            rate = 1000 * g.births_coupled / g.coupled
            late = [2022, 2023, 2024]
            new, old = rate.loc[late].mean(), rate.loc[BASE].mean()
            out[country].append(Box(new / old, f"{country}, births a year per 1,000 women in a couple, ages {lo}–{hi}\n"
                                               f"{span(late)}: {new:.1f}\n{span(BASE)}: {old:.1f}\n"
                                               f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
    return out


def education_ratios():
    d = pd.read_csv(outputs_dir("ACS") / "birth_rate_ratio_by_education_us.csv")
    t = d.set_index(["education", "age"])
    order = ["Less than high school", "High school", "Some college", "Bachelor's or more", "All women"]
    out = {}
    for ed in order:
        out[ed] = []
        for name, key in EDUCATION.items():
            b = t.loc[(ed, key)]
            new, old = 1000 * b.latest, 1000 * b.base
            out[ed].append(Box(b.ratio, f"{ed}, ages {name}, births a year per 1,000 women not in school\n2022 and 2024: "
                                        f"{new:.1f}\n2008, 2010 and 2012: {old:.1f}\n{new:.1f} ÷ {old:.1f} = {b.ratio:.2f}"))
    return out


def surveys(years, values, asked, unit):
    """The survey results that the mean over the years asked is interpolated from: "2016 47%, 2021 32%"."""
    lo = max([y for y in years if y <= min(asked)], default=min(years))
    hi = min([y for y in years if y >= max(asked)], default=max(years))
    return ", ".join(f"{y:g}: {v:g}{unit}" for y, v in zip(years, values) if lo <= y <= hi)


def at_school(years, values, band, now, age):
    """(mean value when people now in the age band were asked at `age`, years asked)."""
    asked = now - np.arange(band[0], band[1] + 1) + age
    return np.interp(asked, years, values).mean(), asked


def cohort_boxes(years, values, age, what, unit="%"):
    """A Box per SCHOOL band; None where the surveys start over 1.5 years too late or end over 4 years too early."""
    years, values = np.asarray(years, float), np.asarray(values, float)
    out = []
    for name, band in SCHOOL.items():
        new, late = at_school(years, values, band, NOW, age)
        old, early = at_school(years, values, band, THEN, age)
        if early.min() < years[0] - 1.5 or late.max() > years[-1] + 4:
            out.append(None)
            continue
        lines = [what]
        for y, mean, asked in ((NOW, new, late), (THEN, old, early)):
            lines.append(f"Aged {name} in {y}, asked at about {age:g} in {span(asked)}: {mean:.1f}{unit}\n"
                         f"   from surveys {surveys(years, values, asked, unit)}")
        out.append(Box(new / old, "\n".join([*lines, f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}"])))
    return out


def us_desires(measure, what):
    """US 12th-grade girls: the two youngest SCHOOL bands (asked 2018-22 and 2013-17) ÷ pupils in 2010-12."""
    b = pd.read_csv(intermediate_dir("time_use") / "mtf_yearly_breakdowns.csv")
    b = b[(b.measure == measure) & (b.grade == 12) & (b.breakdown == "sex") & (b.group == "Female")]

    def pool(lo, hi):
        g = b[b.year.between(lo, hi)]
        return np.average(g.percent, weights=g.n), g.n.sum()

    old, n_old = pool(2010, 2012)
    out = []
    for name, (lo, hi) in (("20–24", (2018, 2022)), ("25–29", (2013, 2017))):
        new, n = pool(lo, hi)
        out.append(Box(new / old, f"{what}\nAged {name} in {NOW}, asked at about 18 in {lo}–{hi}: {new:.1f}% of {n:,.0f} girls\n"
                                  f"Pupils in 2010–2012: {old:.1f}% of {n_old:,.0f} girls\n{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
    return [*out, None, None]


def hk_desires(values, what):
    """Hong Kong girls, the two youngest SCHOOL bands ÷ 2011."""
    old = values[HK_YEARS.index(2011)]
    out = []
    for name in ("20–24", "25–29"):
        new, asked = at_school(HK_YEARS, values, SCHOOL[name], NOW, 16.5)
        out.append(Box(new / old, f"{what}\nAged {name} in {NOW}, asked at about 16.5 in {span(asked)}: {new:.1f}%\n"
                                  f"   from surveys {surveys(HK_YEARS, values, asked, '%')}\nPupils in 2011: {old}%\n"
                                  f"{new:.1f} ÷ {old} = {new / old:.2f}"))
    return [*out, None, None]


def mexico_none():
    """Mexican women aged 15-19 with no children, ideal number zero: the two youngest SCHOOL bands ÷ 2011."""
    d = pd.read_csv(REPO / "research" / "data" / "survey_enadid_ideal_none.csv").sort_values("year")
    d = d[(d.age_low == 15) & (d.age_high == 19)]
    years, values = d.year.to_numpy(float), d.value.to_numpy(float)
    old = np.interp(2011, years, values)
    out = []
    for name in ("20–24", "25–29"):
        new, asked = at_school(years, values, SCHOOL[name], NOW, 17)
        out.append(Box(new / old, f"Mexico, women aged 15–19 with no children, ideal number is zero\nAged {name} in {NOW}, asked at "
                                  f"about 17 in {span(asked)}: {new:.1f}%\n   from surveys {surveys(years, values, asked, '%')}\n"
                                  f"2011: {old:.1f}%\n   from surveys {surveys(years, values, [2011], '%')}\n"
                                  f"{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
    return [*out, None, None]


def peru_none():
    """Peruvian women aged 15-19, ideal number zero: the two youngest SCHOOL bands ÷ the mean of 2010-12. 2020 (partly by
    telephone) and 2021 (many without an answer) are left out and interpolated."""
    d = pd.read_csv(REPO / "research" / "data" / "survey_peru_ideal_children.csv").sort_values("year")
    d = d[(d.age_low == 15) & (d.denominator == "all") & (d.measure == "ideal is no children") & ~d.year.isin([2020, 2021])]
    years, values = d.year.to_numpy(float), d.value.to_numpy(float)
    old = d[d.year.between(2010, 2012)].value.mean()
    out = []
    for name in ("20–24", "25–29"):
        new, asked = at_school(years, values, SCHOOL[name], NOW, 17)
        out.append(Box(new / old, f"Peru, women aged 15–19, ideal number is zero\nAged {name} in {NOW}, asked at about 17 in "
                                  f"{span(asked)}: {new:.1f}%\n   from surveys {surveys(years, values, asked, '%')}\n"
                                  f"2010–2012: {old:.1f}%\n{new:.1f} ÷ {old:.1f} = {new / old:.2f}"))
    return [*out, None, None]


def childless_desires(e):
    """{row label: {measure: [Box per CHILDLESS band]}}.

    The US stops at 2017-19 because the survey was redesigned in 2022. Austria publishes childless women wanting none as a
    share of all women, so it is divided by the HFD share of women who are childless. Peru's files held have no number of
    children born, so its row covers all women."""
    m = read_hfd("mi.txt", ["code", "year", "age", "m1x", "m2x", "m3x", "m4x", "m5px"])
    m["age"] = age_to_int(m.age)
    r = m.merge(e, on=["code", "year", "age"])

    def first_births(country, code, lo, hi, old_years, new_years):
        g = r[(r.code == code) & r.age.between(lo, hi)]
        old, new = (g[g.year.between(*ys)].groupby("age").mean(numeric_only=True) for ys in (old_years, new_years))
        x, y = (1000 * (d.m1x * old.E0x).sum() / old.E0x.sum() for d in (new, old))
        return Box(x / y, f"{country}, first births a year per 1,000 childless women aged {lo}–{hi}\n{span(new_years)}: {x:.1f}\n"
                          f"{span(old_years)}: {y:.1f}\n{x:.1f} ÷ {y:.1f} = {x / y:.2f}")

    def childless_share(code, year, lo, hi):
        g = e[(e.code == code) & (e.year == year) & e.age.between(lo, hi)]
        return g.E0x.sum() / g[PARITIES].sum().sum()

    out = {}
    for row, file, iso, measure, denominator, who, says, code, old_years, new_years in (
            ("United States", "nsfg_intend_none", "USA", "does not intend to have any (more) children", "childless",
             "childless women", "intend to have none", "USA", (2006, 2010), (2017, 2019)),
            ("Austria", "census_wanting_children", "AUT", "childless and wants none", "all",
             "childless women", "want none", "AUT", (2012, 2012), (2021, 2021)),
            ("Mexico", "enadid_ideal_none", "MEX", "ideal number of children is zero", "women with no children",
             "childless women", "ideal number is zero", None, (2009, 2009), (2023, 2023)),
            ("Peru, all women", "peru_ideal_children", "PER", "ideal is no children", "all",
             "all women", "ideal number is zero", None, (2010, 2010), (2024, 2024))):
        d = pd.read_csv(REPO / "research" / "data" / f"survey_{file}.csv", dtype={"year": str})
        t = d[(d.country == iso) & (d.sex == "female") & (d.denominator == denominator) & (d.measure == measure)]
        t = t.set_index(["age_low", "age_high", "year"]).value
        country = row.split(",")[0]
        by = {NONE: [], OPEN: [], FIRST: []}
        for name, (lo, hi) in CHILDLESS.items():
            new, old = (t.loc[(lo, hi, span(ys).replace("–", "-"))] for ys in (new_years, old_years))
            if iso == "AUT":
                new, old = (v / childless_share("AUT", ys[0], lo, hi) for v, ys in ((new, new_years), (old, old_years)))
            for key, x, y, text in ((NONE, new, old, says), (OPEN, 100 - new, 100 - old, f"all except “{says}”")):
                by[key].append(Box(x / y, f"{country}, {who} aged {name}, {text}\n{span(new_years)}: {x:.1f}%\n"
                                          f"{span(old_years)}: {y:.1f}%\n{x:.1f} ÷ {y:.1f} = {x / y:.2f}"))
            if code:
                by[FIRST].append(first_births(country, code, lo, hi, old_years, new_years))
        out[row] = {k: v for k, v in by.items() if v}
    return out


def median_boxes(by_country, ages, what):
    """The median Box of the countries at each age."""
    out = []
    for i, age in enumerate(ages):
        v = {c: boxes[i].ratio for c, boxes in by_country.items()}
        med = np.median(list(v.values()))
        out.append(Box(med, f"{what}, women aged {age}\n" + "\n".join(f"{c}: {x:.2f}" for c, x in v.items())
                       + f"\nMedian = {med:.2f}"))
    return out


def school_rows():
    """{row label: {measure: [Box per SCHOOL band]}}."""
    s = pd.read_csv(intermediate_dir("time_use") / "school_surveys.csv")
    s = s[(s.who == "Girls")].sort_values("year")
    soc = pd.read_csv(outputs_dir("time_use") / "socialising.csv").sort_values("year")
    j = pd.read_csv(REPO / "research" / "data" / "survey_jnfs_marriage_intention.csv").sort_values("year")
    j = j[(j.sex == "female") & (j.measure == "intends_to_marry") & (j.age_low == 18) & (j.age_high == 19)]
    m = mtf()

    def us(measure, what):
        g = m[(m.measure == measure) & (m.grade == 12)]
        return cohort_boxes(g.year, g.percent, 18, f"United States, 12th grade, {what}")

    def school(country, group, measure, what, age=16.5):
        g = s[(s.country == country) & (s.group == group) & (s.measure == measure)]
        return cohort_boxes(g.year, g.percent, age, f"{country}, girls, {what}")

    def adults(country, measure, ages, age, what, unit):
        g = soc[(soc.country == country) & (soc.measure == measure) & (soc.age == ages)]
        return cohort_boxes(g.year, g.value, age, f"{country}, ages {ages}, {what}", unit)

    marry, date, social = "Desire to marry", "Dating", "Socialising"
    return {
        "United States": {marry: us_desires("expect_to_marry", "United States, 12th-grade girls, expect to marry"),
                          date: us("dating", "go out with a date at all"),
                          social: us("going_out", "two or more evenings out a week")},
        "US, parties": {social: us("parties", "parties monthly or more")},
        "US, seeing friends": {social: us("friends", "see friends almost daily")},
        "Hong Kong": {marry: hk_desires(HK_MARRY, "Hong Kong, girls, plan to marry"),
                      date: school("Hong Kong", "Form 3 and above", "dating", "ever dated")},
        "Japan": {marry: cohort_boxes(j.year, j.value.round(1), 19, "Japan, never-married women aged 18–19, intend to marry"),
                  date: school("Japan", "high school", "dating", "ever dated")},
        "South Korea, Seoul": {date: school("South Korea", "Seoul high school", "dating", "ever dated")},
        "Ireland": {social: school("Ireland", "ages 15–17", "evenings", "four or more evenings a week out with friends")},
        "Iceland": {social: school("Iceland", "ages 14–16", "evenings", "out after 10 pm three or more times a week", 15)},
        # Surveys of an age band, taken at its middle.
        "Canada, ages 15–24": {social: adults("Canada", "saw_friends", "15–24", 19.5, "saw friends that day", "%")},
        "Norway, ages 16–24": {social: adults("Norway", "socialising", "16–24", 20, "socialising a day", " min")},
    }


# ---------- drawing ----------

def color(v, more_is_fewer=False):
    """Box colour of a ratio as printed: orange if the change acts to reduce births, blue if it acts to raise them, grey
    within 5%. more_is_fewer: a rise in the measure reduces births (wanting no children)."""
    if more_is_fewer and not .94 < v <= 1.05:
        v = min(1 / v, .94) if v > 1 else max(1 / v, 1.06)
    for limit, c in ((.60, "#e08a5b"), (.80, "#efb595"), (.90, "#f8dfd0"), (.94, "#fbece3"), (1.05, "#ececec"),
                     (1.24, "#b5d2ea")):
        if v <= limit:
            return c
    return "#7fb0db"


def texts(items, y, **kw):
    attrs = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in kw.items())
    return "".join(f'<text x="{x:g}" y="{y}"{attrs}>{esc(t)}</text>' for x, t in items)


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;")


def spoken(ages, boxes):
    say = lambda a: a.replace("<", "under ").replace("–", " to ")
    return ", ".join(f"{say(a)} {b.ratio:.2f}" for a, b in zip(ages, boxes) if b)


def node(x, lines, small=False):
    """A 140 px box at the top with one or two lines of text; small: the second line is smaller."""
    ys = [45] if len(lines) == 1 else [36, 54]
    out = f'<rect x="{x}" y="10" width="140" height="60" rx="6" fill="none" stroke="currentColor" stroke-width="1.5"/>\n'
    return out + "".join(f'<text x="{x + 70}" y="{y}" fill="currentColor" font-size="{12 if small and i else 14}" '
                         f'text-anchor="middle">{esc(t)}</text>\n' for i, (y, t) in enumerate(zip(ys, lines)))


def arrow(name, x0, x1):
    return (f'<line x1="{x0}" y1="40" x2="{x1}" y2="40" stroke="currentColor" stroke-width="2" '
            f'marker-end="url(#ft-arrow-{name})"/>\n')


def dashes(*lines):
    return ('<g stroke="currentColor" stroke-width="1" stroke-dasharray="3 3">\n'
            + "".join(f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}"/>\n' for a, b, c, d in lines) + "</g>\n")


def cells(x, y, w, h, boxes, size=13, more_is_fewer=False, neutral=False):
    """A row of boxes; None is an age with no early enough survey (dashed outline). A Box repeated for several ages is drawn once,
    across them."""
    out, one = "", w
    for i, b in enumerate(boxes):
        if b is not None and i and b is boxes[i - 1]:
            continue
        w = one * (1 if b is None else sum(c is b for c in boxes))
        xx, mid = x + one * i, x + one * i + w / 2
        if b is None:
            rect = (f'<rect x="{xx + 1}" y="{y + 1}" width="{w - 2}" height="{h - 2}" fill="none" stroke="currentColor" '
                    'stroke-opacity="0.35" stroke-dasharray="3 3"/>')
            tip, text, ink = "", "–", "currentColor"
        else:
            v = round(b.ratio, 2)
            fill = color(v, more_is_fewer) if not neutral or .94 < v <= 1.05 else "#d5d0f2"
            rect = f'<rect x="{xx}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="#ffffff" stroke-width="1.5"/>'
            tip, text, ink = f"<title>{esc(b.detail)}</title>", f"{v:.2f}", "#1a1a1a"
        out += (f'<g>{tip}{rect}<text x="{mid:g}" y="{y + h / 2 + 5:g}" font-size="{size}" text-anchor="middle" '
                f'fill="{ink}">{text}</text></g>\n')
    return out


def svg(name, height, label, body):
    return (f'<svg viewBox="0 0 760 {height}" role="img" aria-label="{label.replace(chr(34), "&quot;").replace("<", "&lt;")}" '
            'style="width: 100%; max-width: 760px; display: block; margin: 1em auto; '
            'color: var(--color-foreground-primary);">\n'
            f'<defs>\n<marker id="ft-arrow-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker>\n</defs>\n' + body + "</svg>\n")


HEAD = dict(fill="currentColor", font_size=13, font_weight="bold", text_anchor="middle")
SMALL = dict(fill="currentColor", font_size=12, text_anchor="middle")
LABEL = dict(fill="currentColor", font_size=12, text_anchor="end")


def rows_diagram(name, start, end, groups, ages, rows, captions, label, *, left, width, label_x, mid=380, small=False):
    """start -> end, with a block of boxes for each group (x in left), a row for each of rows:
    {row label: {group: [values]}}."""
    centres = [x + width * len(ages) / 2 for x in left]
    body = node(mid - 250, start, small) + node(mid + 110, end) + arrow(name, mid - 108, mid + 108)
    if len(left) == 1:
        body += dashes((mid, 44, mid, 114))
    else:
        body += dashes((mid, 44, mid, 92), (f"{centres[0]:g}", 92, f"{centres[-1]:g}", 92),
                       *[(f"{c:g}", 92, f"{c:g}", 114) for c in centres])
    body += texts(zip(centres, groups), 131, **HEAD) + "\n"
    for x in left:
        body += texts([(x + width * (i + .5), a) for i, a in enumerate(ages)], 154, **SMALL) + "\n"
    said = []
    for r, (row, by_group) in enumerate(rows.items()):
        y = 162 + 30 * r
        body += texts([(label_x, row)], y + 20, **LABEL) + "\n"
        for x, g in zip(left, groups):
            if g in by_group:
                body += cells(x, y, width, 30, by_group[g], more_is_fewer=g == NONE, neutral=g in NEUTRAL)
                said.append(f"{row}{', ' + g.lower() if len(groups) > 1 else ''}: {spoken(ages, by_group[g])}")
    y = 166 + 30 * len(rows) + 20
    for i, c in enumerate(captions):
        body += texts([(380, c)], y + 18 * i, **SMALL) + "\n"
    return svg(name, y + 18 * len(captions) + 4, f"{label} {'; '.join(said)}.", body)


def legend(y, items):
    out = ""
    for x, c, t in items:
        out += (f'<rect x="{x}" y="{y}" width="16" height="16" fill="{c}"/>'
                + texts([(x + 22, t)], y + 13, fill="currentColor", font_size=12) + "\n")
    return out


def rates_diagram(name, rates, n):
    body = node(5, ["Childless", "single or in a couple"], small=True) + node(310, ["First birth"]) + node(615, ["Second birth"])
    body += arrow(name, 147, 308) + arrow(name, 452, 613)
    body += dashes((228, 44, 228, 108), (533, 44, 533, 108))
    for (title, values), x in zip(rates.items(), (108, 413)):
        body += texts([(x + 120, title)], 126, **HEAD) + "\n"
        body += texts([(x + 60 * i + 30, a) for i, a in enumerate(RATE)], 150, **SMALL) + "\n"
        body += cells(x, 158, 60, 46, values, 14)
    body += legend(240, [(205, "#e08a5b", "reduces births"), (335, "#ececec", "within 5%"), (435, "#b5d2ea", "raises births")])
    body += texts([(380, f"Median across {n} countries; 1.00 = 2009–11 rate at that age")], 282, **SMALL) + "\n"
    said = ". ".join(f"{t}: {spoken(RATE, v)}" for t, v in rates.items())
    return svg(name, 300, "Block diagram from childless women to first birth to second birth. Under each arrow, the "
               f"median conditional birth rate relative to 2009 to 2011 by age. {said}.", body)


def couple_births_diagram(name, rates):
    x, w = 290, 64
    body = node(130, ["Couple,", "cohabiting"]) + node(490, ["Birth"]) + arrow(name, 272, 488) + dashes((380, 44, 380, 108))
    body += texts([(x + 2 * w, "Births per woman in a couple")], 126, **HEAD) + "\n"
    body += texts([(x + w * (i + .5), a) for i, a in enumerate(SCHOOL)], 150, **SMALL) + "\n"
    said = []
    for r, (country, values) in enumerate(rates.items()):
        y = 158 + 34 * r
        body += texts([(x - 8, country)], y + 22, **LABEL) + "\n"
        wide = len(values) < len(SCHOOL)  # the first box covers the first two ages
        ages = ["15–29", *list(SCHOOL)[2:]] if wide else list(SCHOOL)
        body += cells(x, y, w * (1 + wide), 34, values[:1], 14) + cells(x + w * (1 + wide), y, w, 34, values[1:], 14)
        said.append(f"{country}: {spoken(ages, values)}")
    y = 158 + 34 * len(rates) + 26
    body += texts([(380, "1.00 = 2009–11 rate at that age; England and Wales has one group for 15–29")], y, **SMALL) + "\n"
    return svg(name, y + 22, "Block diagram from couple to a birth. Under the arrow, births per woman in a couple relative "
               f"to 2009 to 2011, by age. {'; '.join(said)}.", body)


def with_overview(name, overview, full, label):
    """HTML with a checkbox that switches from the one-row overview to the full diagram."""
    return (f'<div class="diagram-rows">\n<input type="checkbox" id="rows-{name}"><label for="rows-{name}">{label}</label>\n'
            f'<div class="rows-overview">\n{overview}</div>\n<div class="rows-all">\n{full}</div>\n</div>\n')


def education_overview(name, values):
    body = node(130, ["Women", "not in school"]) + node(490, ["Birth"]) + arrow(name, 272, 488) + dashes((380, 44, 380, 108))
    body += texts([(380, "Birth rate, US")], 126, **HEAD) + "\n"
    body += texts([(322 + 64 * i, a) for i, a in enumerate(EDUCATION)], 150, **SMALL) + "\n"
    body += texts([(282, "All women")], 180, **LABEL) + "\n" + cells(290, 158, 64, 34, values, 14)
    body += texts([(380, "American Community Survey, 2022 and 2024 ÷ 2008–12; 1.00 = 2008–12 rate at that age")], 218,
                  **SMALL) + "\n"
    return svg(name, 240, "Block diagram from women not in school to a birth. Under the arrow, the US birth rate in "
               f"2022 and 2024 relative to 2008 to 2012, by age. {spoken(EDUCATION, values)}.", body)


def education_diagram(name, rates):
    body = node(130, ["Women", "not in school"]) + node(490, ["Birth"]) + arrow(name, 272, 488) + dashes((380, 44, 380, 108))
    body += texts([(380, "Birth rate, US, by education")], 126, **HEAD) + "\n"
    body += texts([(322 + 64 * i, a) for i, a in enumerate(EDUCATION)], 150, **SMALL) + "\n"
    for r, (ed, values) in enumerate(rates.items()):
        total = ed == "All women"
        y = 158 + 34 * r + 6 * total
        body += texts([(282, ed.replace("'", "’"))], y + 22, **LABEL, **({"font_weight": "bold"} if total else {})) + "\n"
        body += cells(290, y, 64, 34, values, 14)
    body += legend(358, [(150, "#e08a5b", "reduces births"), (285, "#ececec", "within 5%"), (385, "#b5d2ea", "raises"),
                         (460, "#7fb0db", "raises by 25% or more")])
    body += texts([(380, "American Community Survey, 2022 and 2024 ÷ 2008–12; 1.00 = 2008–12 rate at that age")], 400,
                  **SMALL) + "\n"
    said = "; ".join(f"{ed}: {spoken(EDUCATION, v)}" for ed, v in rates.items())
    return svg(name, 420, "Block diagram from women not in school to a birth. Under the arrow, the US birth rate in "
               f"2022 and 2024 relative to 2008 to 2012, by education and age. {said}.", body)


def main():
    e = exposures()
    couple, ratio = register_ratios(e)
    marriages = {c: {MARRIAGE: v} for c, v in marriage_rate_ratios().items()}
    rates, n = birth_rate_ratios(e)
    couple_births = couple_birth_ratios()
    education = education_ratios()
    school = school_rows()
    social = adult_socialising()
    levels = education_level_ratios()
    in_couple, per_couple = "Share of women in a couple", "% with a child ÷ % in a couple"
    desire, none = "Desire for children", "Want no children"
    births = {
        "United States": {
            desire: us_desires("very_likely_want_children", "United States, 12th-grade girls, very likely to want children"),
            none: us_desires("want_0_children", "United States, 12th-grade girls, want no children")},
        "Hong Kong": {desire: hk_desires(HK_CHILDREN, "Hong Kong, girls, plan to marry and have children"),
                      none: hk_desires(HK_NONE, "Hong Kong, girls, plan to marry without children or to do neither")},
        "Mexico": {none: mexico_none()},
        "Peru": {none: peru_none()},
    }
    median_couple = {"Median": {in_couple: median_boxes(couple, ADULT, "% in a couple, relative to 2009–11")}}
    median_ratio = {"Median": {per_couple: median_boxes(ratio, ADULT, "% with a child ÷ % in a couple, relative to 2009–11")}}

    adult = dict(left=[260], width=60, label_x=250)
    us = "United States"
    registers = "Median of Denmark, Finland and the Netherlands; "

    def couple_diagram(name, rows, base):
        return rows_diagram(
            name, ["Single"], ["Couple,", "cohabiting"], [in_couple], list(ADULT), rows, [f"{base}1.00 = 2009–11 share at that age"],
            "Block diagram from single to in a couple, with the share of women in a couple relative to 2009 to 2011 by age.",
            **adult)

    def first_birth_diagram(name, rows, base):
        return rows_diagram(
            name, ["Couple,", "cohabiting"], ["First birth"], [per_couple], list(ADULT), rows,
            [f"{base}1.00 = 2009–11 ratio at that age"],
            "Block diagram from couple to first birth, with the ratio of mothers to women in a couple relative to 2009 "
            "to 2011 by age.", **adult)

    def school_to_couple(name, rows, captions):
        return rows_diagram(
            name, ["Childless student", "at school"], ["Couple"], ["Desire to marry", "Dating", "Socialising"],
            list(SCHOOL), rows, captions,
            f"Block diagram from childless student to couple, with boxes by age in {NOW} for desire to marry, dating and "
            "socialising at school age or as young adults, relative to an earlier generation.",
            left=[128, 346, 564], width=47, label_x=120, mid=440, small=True)

    def school_to_birth(name, rows, asked):
        return rows_diagram(
            name, ["Childless student", "at school"], ["First birth"], [desire, none], list(SCHOOL), rows,
            [f"Girls, by age in {NOW}, from answers given {asked}",
             "1.00 = girls asked in 2010–12, now aged about 28–32; orange acts to reduce births, blue to raise them"],
            f"Block diagram from childless student to first birth, with boxes by age in {NOW} for desire for children and "
            "wanting no children at school age, relative to girls in 2010 to 2012.",
            left=[190, 460], width=60, label_x=180, mid=445, small=True)

    def socialising_diagram(name, rows, captions):
        return rows_diagram(
            name, ["Single"], ["Couple,", "cohabiting"], [FRIENDS], list(SCHOOL), rows, captions,
            "Block diagram from single to in a couple, with time with friends or socialising relative to about 2010 by age.", **adult)

    childless = childless_desires(e)
    diagrams = {
        "education": rows_diagram(
            "education", ["Single"], ["Couple,", "cohabiting"], list(LEVELS), list(SCHOOL), levels,
            ["Share of women with each level: latest years ÷ about 2010; 1.00 = earlier share at that age",
             "Medium: upper secondary. High: tertiary",
             "Purple: changed by more than 5%, with an effect on coupling that differs between countries"],
            "Block diagram from single to in a couple, with the shares of women with medium or high, and "
            "with high, education relative to about 2010 by age.", left=[190, 460], width=60, label_x=180, mid=445),
        "socialising": with_overview(
            "socialising",
            socialising_diagram("socialising_overview", {k: v for k, v in social.items() if k.startswith(us)},
                                ["Minutes a day with friends, 2023–25; 1.00 = 2009–11 at that age"]),
            socialising_diagram("socialising", social, ["Latest survey ÷ about 2010; 1.00 = earlier value at that age",
                                                        "A wide box is one survey age group"]), "Show all countries"),
        "childless_desires": rows_diagram(
            "childless_desires", ["Childless", "woman"], ["First birth"], [NONE, OPEN, FIRST], list(CHILDLESS), childless,
            ["United States: 2017–19 ÷ 2006–10. Austria: 2021 ÷ 2012. Mexico: 2023 ÷ 2009. Peru: 2024 ÷ 2010",
             "1.00 = earlier value at that age; orange acts to reduce births, blue to raise them"],
            "Block diagram from childless woman to first birth, with the shares of childless women who want no children and who do "
            "not rule them out, and the first-birth rate, relative to about 2009, by age.",
            left=[128, 346, 564], width=60, label_x=120, mid=436),
        "couple": with_overview(
            "couple", couple_diagram("couple_overview", median_couple, registers),
            couple_diagram("couple", {c: {in_couple: v} for c, v in couple.items()}, ""), "Show all countries"),
        "marriage_rates": rows_diagram(
            "marriage_rates", ["Unmarried", "single or cohabiting"], ["Married"], [MARRIAGE], list(SCHOOL), marriages,
            ["1.00 = 2009–11 rate at that age; orange acts to reduce births, blue to raise them"],
            "Block diagram from unmarried to married, with the marriage rate of women relative to 2009 to 2011 by age.",
            small=True, **adult),
        "first_birth": with_overview(
            "first_birth", first_birth_diagram("first_birth_overview", median_ratio, registers),
            first_birth_diagram("first_birth", {c: {per_couple: v} for c, v in ratio.items()}, ""), "Show all countries"),
        "couple_births": couple_births_diagram("couple_births", couple_births),
        "birth_rates": rates_diagram("birth_rates", rates, n),
        "us_education": with_overview(
            "us_education", education_overview("us_education_overview", education["All women"]),
            education_diagram("us_education", education), "Show education levels"),
        "school_to_couple": with_overview(
            "school_to_couple",
            school_to_couple("school_to_couple_overview", {us: school[us]},
                             [f"By age in {NOW}, from answers given in the last year of school, at about 18",
                              f"1.00 = people who were that age in {THEN}, when they were asked at the same age",
                              "Desire to marry: 1.00 = pupils in 2010–12. Socialising is evenings out"]),
            school_to_couple("school_to_couple", school,
                             [f"By age in {NOW}, from answers given at about 15–19, or at the ages labelled",
                              f"1.00 = people who were that age in {THEN}, when they were asked at the same ages",
                              "Desire to marry in the United States and Hong Kong: 1.00 = pupils in 2010–12",
                              "Socialising is evenings out unless labelled; for Canada seeing friends that day, for Norway "
                              "minutes socialising"]), "Show all countries and measures"),
        "school_to_birth": with_overview(
            "school_to_birth",
            school_to_birth("school_to_birth_overview", {us: births[us]}, "in the last year of school, at about 18"),
            school_to_birth("school_to_birth", births, "at about 15–19"), "Show all countries"),
    }
    for name, text in diagrams.items():
        ext = "svg" if text.startswith("<svg") else "html"
        (OUT / f"family_transitions_{name}.{ext}").write_text(text, encoding="utf-8", newline="\n")

    rows = [("couple_births", c, "Births per woman in a couple", a, round(b.ratio, 3), b.detail.replace("\n", "; "))
            for c, v in couple_births.items() for a, b in zip(SCHOOL if len(v) == len(SCHOOL) else ["15–29", "30–34", "35–39"], v)]
    for name, ages, table in (
            ("couple", ADULT, {**{c: {in_couple: v} for c, v in couple.items()}, **median_couple}),
            ("socialising", SCHOOL, social),
            ("education", SCHOOL, levels),
            ("marriage_rates", SCHOOL, marriages),
            ("first_birth", ADULT, {**{c: {per_couple: v} for c, v in ratio.items()}, **median_ratio}),
            ("birth_rates", RATE, {f"Median, {n} countries": rates}),
            ("us_education", EDUCATION, {ed: {"Birth rate": v} for ed, v in education.items()}),
            ("school_to_couple", SCHOOL, school),
            ("school_to_birth", SCHOOL, births),
            ("childless_desires", CHILDLESS, childless)):
        rows += [(name, row, measure, a, round(b.ratio, 3), b.detail.replace("\n   ", ", ").replace("\n", "; ")) for row, by in table.items() for measure, values in by.items()
                 for a, b in zip(ages, values) if b]
    d = pd.DataFrame(rows, columns=["diagram", "row", "measure", "age", "ratio", "calculation"])
    d.to_csv(OUT / "family_transitions_boxes.csv", index=False, lineterminator="\n")
    print(d.pivot_table(index=["diagram", "row", "measure"], columns="age", values="ratio", sort=False).round(2).to_string())


if __name__ == "__main__":
    main()
