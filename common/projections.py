"""Short-term projections of birth rates by single year of age, and the cohort outcomes they imply.

Used by analysis/HFD/scripts/projection_*.py. Three steps:

    countries = load_countries()                     # observed rates and cohort stocks
    past = Context(countries, 2010)                  # every country as observed by the end of 2010, and nothing later
    run(past, "SWE")                                 # every model: TFR, rates by age, children per woman and childless at COHORT_AGES

Kinds of rate ("kind" throughout), by age in completed years, 12-55:
    all    births per woman (HFD asfrRR)
    q1     probability that a childless woman has a first birth in the year of age (HFD pft q1x): the main route to childlessness
    first  first births per woman, childless or not (HFD asfrRRbo ASFR1): the fallback where q1x is missing

Lexis alignment. HFD period rates are squares: year t, age a, covering parts of the cohorts born in
t-a and t-a-1. Cohort c is aged a from its birthday in year c+a to its birthday in c+a+1, so its rate at age a is
approximated by the mean of the squares (c+a, a) and (c+a+1, a). The cohort's total at exact age x takes in
ages a < x, and is fully observed once year c+x is.

England & Wales' first births come from ONS cohort totals at exact ages. ONS puts women aged a in year t in the
cohort t-a, though about half were born in t-a-1, so its cohort c is a run of whole squares (c+a, a) and reaches exact age x at the
end of year c+x-1, a year before an HFD cohort. That is lexis "cohort": no averaging, and cohorts are held here as c-1 so that
cohort + x is again the year age x is reached. Country.cohort_shift restores the ONS label in results.

Cohort stocks are kept by cohort and exact age:
    children   children per woman: HFD cohort rates (asfrVH) summed over ages below x
    childless  share with no birth: 1 - first-birth cohort rates (asfrVHbo) summed the same way. Where births by order start
               too late for that, women by parity (exposRRpa) give it, averaging the share childless at age x-1 and x in year c+x.
               Each cohort uses one source throughout (Country.childless_source).

Models are specified in research/projections/models.md; each fit function below says where it departs from that.
"""

import dataclasses
import functools
from collections.abc import Callable

import numpy as np
import pandas as pd

from common.hfd import age_to_int, read_hfd
from common.ons_table3 import load_table3

ALL_AGES = np.arange(12, 56)  # HFD "12-" to "55+"; TFR sums all of these
AGES = np.arange(15, 50)  # ages a model projects; the rest stay at their last observed rate
EXACT = np.arange(12, 51)  # exact ages in the cohort stocks
AGE_GROUPS = [(a, a + 4) for a in range(15, 45, 5)]
COHORT_AGES = {"children": (25, 30, 35, 40, 45, 50), "childless": (25, 30, 35, 40, 45)}  # exact ages; children at 50 is completed fertility
HORIZON = 10
DRAWS = 1000
SEED = 20270101
QUANTILES = {"p10": 0.1, "p25": 0.25, "p50": 0.5, "p75": 0.75, "p90": 0.9}

# Each population is counted once: national totals, not their parts. The exception is the UK, where births by order run
# long enough only for England & Wales (ONS cohort tables): the UK total is used for all births, England & Wales for first births.
PARTS = {"DEUTE", "DEUTW", "GBR_SCO", "GBR_NIR", "GBRTENW"}
ONS_CODE = "UK_ONS"


class NotEnoughData(Exception):
    """The truncated data can't support the model."""


@dataclasses.dataclass
class Country:
    code: str
    rates: dict  # kind -> DataFrame, year x ALL_AGES, complete years only
    children: pd.DataFrame  # cohort x EXACT
    childless: pd.DataFrame  # cohort x EXACT
    childless_source: pd.Series  # cohort -> "births by order" | "women by parity" | "ONS"
    lexis: dict  # kind -> "period" | "cohort"
    women: pd.DataFrame  # cohort x ALL_AGES, woman-years lived (HFD exposVH)
    cohort_shift: int = 0  # published cohort label minus the index used here

    def truncate(self, year):
        """What was observed by the end of `year`: rates to that year, and cohorts up to the exact age all of
        them had reached. Returns copies, so nothing later can be reached from the result."""
        def seen(s, offset=0):
            return s.where(np.add.outer(s.index.to_numpy(dtype=int), s.columns.to_numpy()) + offset <= year).dropna(how="all")
        childless = seen(self.childless)
        return dataclasses.replace(self, rates={k: r.loc[:year].copy() for k, r in self.rates.items()}, children=seen(self.children),
                                   childless=childless, childless_source=self.childless_source.reindex(childless.index),
                                   lexis=dict(self.lexis), women=seen(self.women, 1))

    def last_year(self, kind):
        return int(self.rates[kind].index.max()) if kind in self.rates and len(self.rates[kind]) else None


@dataclasses.dataclass
class Forecast:
    """Projected rates at AGES for each year after the jump-off: rates (horizon, ages), draws (n, horizon, ages). Row k of the cohort
    versions, if a model works by cohort, is for cohorts completing each age in year k + 1. Without rates, results are medians of the draws."""
    rates: np.ndarray | None = None
    draws: np.ndarray | None = None
    cohort_rates: np.ndarray | None = None
    cohort_draws: np.ndarray | None = None


class Context:
    """Every country as observed by the end of `jump`. Models see only this."""

    def __init__(self, countries, jump):
        self.jump = jump
        self.known = {code: c.truncate(jump) for code, c in countries.items()}

    @functools.cached_property
    def prior(self):
        """kind -> penalty matrix of the Bayesian model, see schmertmann_prior."""
        return functools.cache(lambda kind: schmertmann_prior(self, kind))


# ---- loading ----

def _wide(df, index, value, columns=ALL_AGES):
    return df.pivot(index=index, columns="age", values=value).reindex(columns=columns)


def _table(name):
    df = read_hfd(name)
    df["age"] = age_to_int(df["Age" if "Age" in df else "x"])
    return df


def _cumulate(rates):
    """Cohort rates (cohort x age) -> total by exact age x, over ages below x. NaN from the first missing age
    from 15 up, so cohorts with unobserved early ages drop out; missing ages 12-14 are allowed (see under15_missing)."""
    r = rates.reindex(columns=ALL_AGES).copy()
    r.loc[:, 12:14] = r.loc[:, 12:14].fillna(0)
    total = r.cumsum(axis=1, skipna=False).shift(1, axis=1)
    total[12] = 0.0
    total = total.reindex(columns=EXACT)
    return total[r[15].notna()]


def _parity_childless(e):
    """Share childless at exact ages from women by parity (year x completed age)."""
    parities = ["E0x", "E1x", "E2x", "E3x", "E4px"]
    s0 = (e.set_index(["Year", "age"])["E0x"] / e.set_index(["Year", "age"])[parities].sum(axis=1)).unstack().reindex(columns=ALL_AGES)
    at_exact = (s0 + s0.shift(1, axis=1)) / 2  # year t, exact age x: cohort t - x
    long = at_exact.reindex(columns=EXACT).stack().rename_axis(["year", "x"]).rename("s").reset_index()
    long["cohort"] = long.year - long.x
    return long.pivot(index="cohort", columns="x", values="s").reindex(columns=EXACT)


def _ons_country():
    s = pd.DataFrame({c: {a: 1 - p1 / 100 for a, (p1, _) in ages.items()} for c, ages in load_table3().items()}).T
    s = s.sort_index().reindex(columns=EXACT).astype(float)
    s.index = s.index.astype(int) - 1  # see the module docstring
    after = s.shift(-1, axis=1)
    rates = {}
    for kind, r in {"first": s - after, "q1": 1 - after / s}.items():
        long = r.stack().rename_axis(["cohort", "age"]).rename("r").reset_index()
        long["year"] = long.cohort + long.age + 1
        w = long.pivot(index="year", columns="age", values="r").reindex(columns=ALL_AGES)
        rates[kind] = w[w.loc[:, 20:44].notna().all(axis=1)]
    empty = pd.DataFrame(columns=EXACT, dtype=float)
    return Country(ONS_CODE, rates, empty, s, pd.Series("ONS", index=s.index), {"first": "cohort", "q1": "cohort"}, empty, cohort_shift=1)


def load_countries(uk="GBR_NP"):
    """code -> Country. uk: the series for all births in the UK, "GBR_NP" (from 1974) or "GBRTENW" (England & Wales, from 1938).
    Every HFD population that isn't part of another (PARTS), plus England & Wales for first births.
    A country-year is kept when every age is there: 15-49, or 15-44 for q1, which HFD leaves blank at 45+ in some years
    (20-44 for England & Wales, whose table starts at 20)."""
    asfr, asfr1, q1 = _table("asfrRR.txt"), _table("asfrRRbo.txt"), _table("pft.txt")
    vh, vh1, expos = _table("asfrVH.txt"), _table("asfrVHbo.txt"), _table("exposRRpa.txt")
    women = _table("exposVH.txt")
    by = {name: dict(tuple(d.groupby("Code"))) for name, d in
          dict(asfr=asfr, asfr1=asfr1, q1=q1, vh=vh, vh1=vh1, expos=expos, women=women).items()}
    countries = {}
    for code in sorted(set(asfr["Code"]) - PARTS - {"GBR_NP"} | {uk}):
        rates = {}
        for kind, name, value, top in (("all", "asfr", "ASFR", 49), ("first", "asfr1", "ASFR1", 49), ("q1", "q1", "q1x", 44)):
            if code in by[name]:
                w = _wide(by[name][code], "Year", value)
                w = w[w.loc[:, 15:top].notna().all(axis=1)]
                if len(w):
                    rates[kind] = w
        children = _cumulate(_wide(by["vh"][code], "Cohort", "ASFR"))
        childless = pd.DataFrame(columns=EXACT, dtype=float)
        if code in by["vh1"]:
            childless = 1 - _cumulate(_wide(by["vh1"][code], "Cohort", "ASFR1"))
        source = pd.Series("births by order", index=childless.index)
        if code in by["expos"]:
            extra = _parity_childless(by["expos"][code])
            extra = extra[~extra.index.isin(childless.index)]
            source = pd.concat([pd.Series("women by parity", index=extra.index), source])
            childless = pd.concat([extra, childless]) if len(childless) else extra
        countries[code] = Country(code, rates, children, childless.sort_index(), source.sort_index(), {k: "period" for k in rates},
                                  _wide(by["women"][code], "Cohort", "Exposure"))
    countries[ONS_CODE] = _ons_country()
    return countries


# ---- models ----

def recent(country, kind, years):
    """The last `years` years of rates at AGES, as an array (years, ages); NotEnoughData if any year is missing."""
    r = country.rates[kind]
    last = int(r.index.max())
    window = r.reindex(range(last - years + 1, last + 1))[AGES]
    if window[range(20, 45)].isna().any(axis=None):
        raise NotEnoughData(f"{country.code} {kind}: needs {last - years + 1}-{last}")
    return window.to_numpy()


def _bounded(rates, kind):
    return np.clip(rates, 0, 1 if kind == "q1" else None)


def fit_freeze(past, country, kind, horizon):
    """1. The latest rate at each age."""
    return Forecast(np.repeat(recent(country, kind, 1), horizon, axis=0))


def fit_trend(past, country, kind, horizon, window=5, duration=5, regression=False):
    """2. Each age moves from its latest rate by (f(T) - f(T-4)) / 4 a year for 5 years, then stays there; not below 0 (Myrskylä, Goldstein and
    Cheng 2013). regression: least-squares slope over 6 years of rates instead, the sensitivity version."""
    if regression:
        y = recent(country, kind, window + 1)
        t = np.arange(window + 1) - window / 2
        slope = t @ y / (t @ t)
    else:
        y = recent(country, kind, window)
        slope = (y[-1] - y[0]) / (window - 1)
    steps = np.minimum(np.arange(1, horizon + 1), duration)
    return Forecast(_bounded(y[-1] + steps[:, None] * slope, kind))


G_AGES = np.arange(15, 45)  # the Bayesian model's ages
G_COMPLETE, G_OPEN = 5, 30  # cohorts in its grid: T-49 to T-45 complete, T-44 to T-15 not
SHAPES, HISTORY = 3, 50  # age shapes kept; complete cohorts looked back on, as many as the paper's 1900-49
MIN_SCHEDULES, MIN_COUNTRIES = 100, 5


def cohort_rates(country, kind):
    """Observed cohort rates at G_AGES from the cohort stocks; for q1 only cohorts from births by order."""
    if kind == "q1":
        s = country.childless[country.childless_source == "births by order"].reindex(columns=EXACT).astype(float)
        r = 1 - s.shift(-1, axis=1) / s
    elif kind == "all":
        s = country.children.reindex(columns=EXACT).astype(float)
        r = s.shift(-1, axis=1) - s
    else:
        raise NotEnoughData(f"no cohort model for {kind}")
    return r[G_AGES]


def _freeze_residuals():
    """Rows giving, for each open cohort, its rate minus the last cohort's, and minus the last cohort's plus the least-squares slope through it over
    the four before. Columns are the grid's cohorts."""
    n = G_COMPLETE + G_OPEN
    level, slope = np.zeros((2, G_OPEN, n))
    for i in range(G_OPEN):
        c = G_COMPLETE + i
        level[i, [c, c - 1]] = 1, -1
        slope[i, c - 5: c + 1] = np.array([4, 3, 2, 1, -40, 30]) / 30
    return level, slope


def schmertmann_prior(past, kind):
    """Penalty matrix K over the grid (cohort by cohort, ages within), from cohorts complete by the jump-off in every country: the last
    HISTORY such cohorts, where the paper used 1900-49. The paper's first 5 complete cohorts enter no penalty, so leaving them
    out of the grid changes nothing and needs 35 years of data instead of 40."""
    last = past.jump - 45
    tables = []
    for country in past.known.values():
        try:
            tables.append(cohort_rates(country, kind).loc[last - HISTORY + 1: last].dropna())
        except NotEnoughData:
            pass
    tables = [t for t in tables if len(t)]
    if len(tables) < MIN_COUNTRIES or sum(map(len, tables)) < MIN_SCHEDULES:
        raise NotEnoughData(f"{past.jump} {kind}: too few complete cohorts")
    y = np.concatenate([t.to_numpy() for t in tables]).T
    x = np.linalg.svd(y, full_matrices=False)[0][:, :SHAPES]
    m = np.eye(len(G_AGES)) - x @ x.T
    e = m @ y
    shape = m @ np.linalg.pinv(e @ e.T / e.shape[1], rcond=1e-10, hermitian=True) @ m
    level, slope = _freeze_residuals()
    runs = [t.reindex(range(t.index.min(), t.index.max() + 1)) for t in tables]  # gaps stay missing
    d1 = pd.concat([t.diff() for t in runs]).dropna()
    d5 = pd.concat([t - (40 * t.shift(1) - t.shift(2) - 2 * t.shift(3) - 3 * t.shift(4) - 4 * t.shift(5)) / 30 for t in runs]).dropna()
    by_age = [(f.T @ f)[None] / (d.to_numpy() ** 2).mean(axis=0)[:, None, None] for f, d in ((level, d1), (slope, d5))]

    n, a = G_COMPLETE + G_OPEN, len(G_AGES)
    w_shape, w_age = np.ones(G_OPEN), np.ones((2, a))
    open_, ages = np.arange(G_COMPLETE, n), np.arange(a)

    def combine():
        k = np.zeros((n, a, n, a))
        k[open_, :, open_, :] = w_shape[:, None, None] * shape
        k[:, ages, :, ages] += sum(w[:, None, None] * b for w, b in zip(w_age, by_age))
        return k.reshape(n * a, n * a)

    for _ in range(30):
        k = combine()
        # A tiny ridge stands in for the pseudo-inverse: each penalty is zero wherever K is, so its trace is the same in the limit.
        inverse = np.linalg.inv(k + np.eye(len(k)) * 1e-9 * np.trace(k) / len(k)).reshape(n, a, n, a)
        w_shape *= np.einsum("cij,ij->c", inverse[open_, :, open_, :], shape) / (a - SHAPES)
        w_age *= np.stack([np.einsum("aij,aij->a", inverse[:, ages, :, ages], b) for b in by_age]) / G_OPEN
    return combine()


def fit_schmertmann(past, country, kind, horizon):
    """3. Bayesian completion of a grid of 30 ages by cohorts (Schmertmann et al. 2014). The grid stops at the cohort aged 15 at the jump-off; for later
    cohorts, needed for rates at ages under 25, each age keeps that cohort's rate. Ages 45+ keep their latest rate.
    The paper treats all births; for first births the same is done with q1, whose sampling variance q(1-q)/childless women is exact."""
    jump = past.jump
    cohorts = np.arange(jump - 44 - G_COMPLETE, jump - 14)
    y = cohort_rates(country, kind).reindex(cohorts).to_numpy()
    seen = np.add.outer(cohorts, G_AGES) + 1 <= jump
    women = country.women.reindex(index=cohorts, columns=G_AGES).to_numpy(float)
    if kind == "q1":
        women = women * country.childless.reindex(index=cohorts, columns=G_AGES).to_numpy(float)
    if np.isnan(y[seen]).any() or np.isnan(women[seen]).any():
        raise NotEnoughData(f"{country.code} {kind}: needs cohorts from {cohorts[0]} observed from age 15")
    level = np.clip(y, 1e-5, 1)  # so a rate of 0 doesn't claim to be known exactly
    precision = np.where(seen, women / (level * (1 - level)), 0).ravel()
    lower = np.linalg.cholesky(past.prior(kind) + np.diag(precision))
    z = np.random.default_rng(SEED).standard_normal((len(lower), DRAWS))
    # A = L L': mean = A^-1 b, draws add L'^-1 z.
    b = np.linalg.solve(lower, precision * np.where(seen, y, 0).ravel())
    theta = np.linalg.solve(lower.T, np.column_stack([b, b[:, None] + z])).T.reshape(1 + DRAWS, len(cohorts), len(G_AGES))

    ages = np.arange(len(G_AGES))
    ahead = np.arange(1, horizon + 1)[:, None]
    completing = np.minimum(jump + ahead - G_AGES - 1, cohorts[-1]) - cohorts[0]  # cohort completing age a in that year
    turning = np.minimum(jump + ahead - G_AGES, cohorts[-1]) - cohorts[0]
    base = np.broadcast_to(recent(country, kind, 1), (1 + DRAWS, horizon, len(AGES)))

    def widen(x):
        out = base.copy()
        out[..., : len(G_AGES)] = _bounded(x, kind)
        return out

    by_cohort = widen(theta[:, completing, ages])
    by_year = widen((theta[:, completing, ages] + theta[:, turning, ages]) / 2)
    return Forecast(by_year[0], by_year[1:], by_cohort[0], by_cohort[1:])


FITS = {"freeze": fit_freeze, "trend": fit_trend, "schmertmann": fit_schmertmann,
        "trendls": functools.partial(fit_trend, regression=True)}
AVERAGED = ["freeze", "trend", "schmertmann"]  # equal weights; the Bayesian model only where it can be fitted
LABELS = {"freeze": "Freeze", "trend": "5-year trend, then freeze", "schmertmann": "Bayesian completion",
          "average": "Average of the models", "trendls": "5-year trend by regression",
          "naive": "Last cohort observed, unchanged"}


# ---- outcomes ----

def _step(kind, stock, rate):
    """Cohort total one age on."""
    return stock + rate if kind == "all" else stock - rate if kind == "first" else stock * (1 - rate)


def latest_stock(country, kind, jump):
    """The stock at each of EXACT for the last cohort to have reached that age by the end of `jump`."""
    stock = country.children if kind == "all" else country.childless
    return stock.reindex(jump - EXACT).to_numpy(float)[np.arange(len(EXACT)), np.arange(len(EXACT))]


def _project(country, kind, jump, rates, cohort=None):
    """rates (..., horizon, AGES) -> (rates at ALL_AGES for jump..jump+horizon, stocks at EXACT along each year's diagonal).

    The second array's [..., k, x] is the cohort reaching exact age x in year jump + k: row 0 is observed, and
    each later row moves one age on by the cohort rate at age x - 1: `cohort` if given, otherwise the mean of two years' rates."""
    base = country.rates[kind].loc[jump].to_numpy()
    lead, horizon = rates.shape[:-2], rates.shape[-2]
    inner = slice(AGES[0] - 12, AGES[-1] - 11)
    full = np.broadcast_to(base, (*lead, horizon + 1, len(ALL_AGES))).copy()
    full[..., 1:, inner] = rates
    steps = full[..., 1:, :].copy() if country.lexis[kind] == "cohort" else (full[..., :-1, :] + full[..., 1:, :]) / 2
    if cohort is not None:
        steps[..., inner] = cohort
    start = latest_stock(country, kind, jump)
    diagonals = np.full((*lead, horizon + 1, len(EXACT)), np.nan)
    diagonals[..., 0, :] = start
    for k in range(1, horizon + 1):
        diagonals[..., k, 1:] = _step(kind, diagonals[..., k - 1, :-1], steps[..., k - 1, : len(EXACT) - 1])
        diagonals[..., k, :4] = start[:4]  # exact ages 12-15: as the latest cohorts observed
    return full, diagonals


def first_rates_from_q1(q1, diagonal, lexis="period"):
    """First births per woman, childless or not, from probabilities for childless women, as a rate m = -log(1-q). In a period square the cohort
    turning a has lived on average 1/3 year since (share childless S(a) exp(-m/3)), the cohort turning a + 1 has 1/3 year to go.
    Cohort rates are the fall in the share childless as the cohort turning a + 1 that year goes from a to a + 1."""
    m = -np.log1p(-np.minimum(q1[..., : len(EXACT) - 1], 0.999))
    before, after = diagonal[..., :-1], diagonal[..., 1:]
    if lexis == "cohort":
        return after * np.expm1(m)
    return m * (before * np.exp(-m / 3) + after * np.exp(m / 3)) / 2


def _period_outcomes(kind, rates):
    """{outcome: value} from rates whose last axis is ages 12, 13...: TFR over every age, and the mean rate in each age group."""
    out = {"tfr": rates.sum(axis=-1)} if kind == "all" else {}
    prefix = "rate" if kind == "all" else "first"
    return out | {f"{prefix}_{lo}_{hi}": rates[..., lo - 12: hi - 11].mean(axis=-1) for lo, hi in AGE_GROUPS}


def _derive(country, kind, jump, rates, cohort=None):
    full, diagonals = _project(country, kind, jump, rates, cohort)
    period = first_rates_from_q1(full, diagonals, country.lexis[kind]) if kind == "q1" else full
    out = _period_outcomes(kind, period)
    name = "children" if kind == "all" else "childless"
    return out | {f"{name}_{x}": diagonals[..., x - 12] for x in COHORT_AGES[name]}


def share_observed(d, final):
    """Share of the cohort's final children, or of its final share with a first birth, that it already had at the jump-off."""
    return np.where(d.outcome.str.startswith("childless"), (1 - d.had) / (1 - final), d.had / final)


def _table_of(country, kind, jump, names, value):
    """The outcomes table for values in the order of names x leads."""
    horizon = len(value) // len(names)
    leads = np.arange(1, horizon + 1)
    exact = np.repeat([int(n.split("_")[1]) if n.startswith("child") else -1 for n in names], horizon)
    lead = np.tile(leads, len(names))
    cohort = np.where(exact > 0, jump + lead - exact + country.cohort_shift, np.nan)
    had = np.where(exact > 0, latest_stock(country, kind, jump)[np.maximum(exact - lead - EXACT[0], 0)], np.nan)
    d = pd.DataFrame({"code": country.code, "jump": jump, "outcome": np.repeat(names, horizon), "lead": lead, "year": jump + lead, "value": value,
                      "cohort": cohort, "had": had})
    d["share_observed"] = share_observed(d, d.value)
    return d


def naive(country, kind, jump, horizon):
    """The benchmark for cohort outcomes: each later cohort ends up as the last one observed at that exact age did."""
    name = "children" if kind == "all" else "childless"
    ages = np.array(COHORT_AGES[name])
    value = np.repeat(latest_stock(country, kind, jump)[ages - EXACT[0]], horizon)
    return _table_of(country, kind, jump, [f"{name}_{x}" for x in ages], value).dropna(subset=["value", "had"])


def outcomes(country, kind, jump, forecast):
    """Tidy table of what a forecast implies, one row per outcome x lead (years after the jump-off). For cohort outcomes `year` is when the whole cohort
    has reached that exact age, `cohort` its birth year, and `had` the stock at the jump-off, `share_observed` the share of the
    projected children (or of the projected share with a first birth) it had by then. p10 to p90 are the model's own spread, if it has one."""
    spread = {}
    if forecast.draws is not None:
        d = _derive(country, kind, jump, forecast.draws, forecast.cohort_draws)
        q = np.quantile(np.stack(list(d.values())), list(QUANTILES.values()), axis=1)  # quantile, outcome, year
        spread = dict(zip(QUANTILES, q[:, :, 1:].reshape(len(QUANTILES), -1)))
    if forecast.rates is not None:
        point = _derive(country, kind, jump, forecast.rates, forecast.cohort_rates)
        names, horizon = list(point), len(forecast.rates)
        value = np.stack([v[1:] for v in point.values()]).ravel()
    else:
        names, horizon, value = list(d), forecast.draws.shape[1], spread["p50"]
    out = _table_of(country, kind, jump, names, value)
    for name, v in spread.items():
        out[name] = v
    return out.dropna(subset="value")


def add_average(d):
    """Append the equal-weight average of AVERAGED, outcome by outcome, where at least freeze and trend exist."""
    parts = d[d.method.isin(AVERAGED)]
    if not set(AVERAGED[:2]) <= set(parts.method):
        return d
    keys = ["code", "jump", "outcome", "lead", "year", "cohort"]
    mean = parts.groupby(keys, dropna=False, sort=False).agg(value=("value", "mean"), had=("had", "mean"),
                                                             averaged=("value", "size")).reset_index()
    mean = mean[mean.averaged >= 2]
    mean["share_observed"] = share_observed(mean, mean.value)
    return pd.concat([d, mean.assign(method="average")], ignore_index=True)


def run(past, code, kinds=("all", "q1", "first"), horizon=HORIZON, methods=FITS):
    """Every model for one country from the context's jump-off year: the outcomes table, with `method`, `kind` and `model` (the two joined). Empty if the
    country has no rates in that year. A model that the data can't support is left out."""
    country = past.known[code]
    out = []
    for kind in kinds:
        if country.last_year(kind) != past.jump:
            continue
        frames = []
        for method in methods:
            try:
                frames.append(outcomes(country, kind, past.jump, FITS[method](past, country, kind, horizon)).assign(method=method))
            except NotEnoughData:
                continue
        if frames:
            frames.append(naive(country, kind, past.jump, horizon).assign(method="naive"))
            d = add_average(pd.concat([f for f in frames if len(f)], ignore_index=True))
            out.append(d.assign(kind=kind, model=d.method + "_" + kind))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def observed_outcomes(country):
    """The same outcomes from the observed data: code, outcome, year, actual."""
    frames = []
    for kind in ("all", "first"):
        if kind in country.rates:
            r = country.rates[kind]
            frames += [pd.DataFrame({"outcome": k, "year": r.index, "actual": v}) for k, v in _period_outcomes(kind, r.to_numpy()).items()]
    for name, stock in (("children", country.children), ("childless", country.childless)):
        frames += [pd.DataFrame({"outcome": f"{name}_{x}", "year": stock.index + x, "actual": stock[x].to_numpy(float)}) for x in COHORT_AGES[name]]
    out = pd.concat(frames, ignore_index=True).dropna(subset="actual")
    out.insert(0, "code", country.code)
    return out.astype({"year": int})
