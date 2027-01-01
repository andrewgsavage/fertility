"""The forward models tested on rates published since: countries whose HFD series ends before 2024, against the TFRs Eurostat has for the years after.

Each country is projected from its own last HFD year, seeing no country's data after that year, as in projection_forward.py but with no minimum last year.
TFRs for the later years are Eurostat's (demo_find), or the national figure in research/projections/agency_tfr.csv where Eurostat has none (UK, Canada).
The two sources differ slightly in level, so error_level_matched also shifts the published series to HFD's value in the last year both have.

Outputs (analysis/HFD/outputs/):
    projection_since_published.csv          one row per country, year and model; error is projected minus published
    projection_since_published_summary.csv  means by model and years ahead, for all countries and for the ones shown or dropped in the forward run

Run: pixi run python analysis/HFD/scripts/projection_since_published.py
"""

import pandas as pd

from common.countries import COUNTRIES
from common.paths import REPO, data_dir, outputs_dir
from common.projections import load_countries
from projection_forward import HIDDEN, MIN_LAST_YEAR, NAMES, project

OUT = outputs_dir("HFD")
LAST = 2024
ISO = {"FRATNP": "FRA", "GBR_NP": "GBR", "DEUTNP": "DEU"}
GEO = {"GBR": "UK", "GRC": "EL"}


def published():
    """TFR by HFD-style ISO3 code and year, with its source."""
    e = pd.read_csv(data_dir("eurostat") / "demo_find.csv", low_memory=False)
    e = e[e.indic_de == "TOTFERRT"]
    iso = {GEO.get(k, two): k for k, (two, _) in COUNTRIES.items()}
    e = pd.DataFrame({"iso": e.geo.map(iso), "year": e.TIME_PERIOD, "published": e.OBS_VALUE, "source": "Eurostat"}).dropna()
    a = pd.read_csv(REPO / "research" / "projections" / "agency_tfr.csv", dtype=str)
    a = a[(a.status == "observed") & (a.measure.isin(["TFR", "TFR (permanent population)"])) & a.agency.isin(["ONS", "Statistics Canada"])]
    a = pd.DataFrame({"iso": a.country, "year": a.year_or_cohort.astype(int), "published": a.value.astype(float), "source": a.agency})
    a = a.drop_duplicates(["iso", "year"], keep="last")
    both = pd.concat([a[a.iso == "GBR"], e[e.iso != "GBR"], a[a.iso != "GBR"]])  # one source for all UK years
    return both.drop_duplicates(["iso", "year"])


def summary(d):
    out = []
    groups = {"all": d.code == d.code, f"last HFD year {MIN_LAST_YEAR} or later": d["last"] >= MIN_LAST_YEAR, f"last HFD year before {MIN_LAST_YEAR}": d["last"] < MIN_LAST_YEAR,
              "last HFD year 2020 or 2021": d["last"].between(2020, 2021)}
    for name, keep in groups.items():
        for lead, g in [("latest year", d[keep & (d.year == d.groupby("code").year.transform("max"))]), *((str(k), x) for k, x in d[keep].groupby("lead"))]:
            m = g.groupby("model")
            out.append(m.agg(mean_error=("error", "mean"), mean_abs_error=("error", lambda e: e.abs().mean()), mean_error_level_matched=("error_level_matched", "mean"),
                             mean_abs_error_level_matched=("error_level_matched", lambda e: e.abs().mean()), too_high=("error", lambda e: (e > 0).sum()),
                             countries=("code", "nunique")).reset_index().assign(group=name, lead=lead))
    return pd.concat(out)[["group", "lead", "model", "mean_error", "mean_abs_error", "mean_error_level_matched", "mean_abs_error_level_matched", "too_high", "countries"]]


def main():
    countries = {k: c for k, c in load_countries().items() if (c.last_year("all") or 9999) < LAST}
    d, last = project(load_countries(), min_last_year=2000)
    d = d[(d.outcome == "tfr") & d.code.isin(countries) & ~d.method.isin(HIDDEN)].copy()
    d["iso"] = d.code.map(lambda c: ISO.get(c, c))
    d["last"] = d.jump
    p = published()
    d = d.merge(p, on=["iso", "year"])
    hfd = pd.Series({(k, t): v for k, c in countries.items() for t, v in c.rates["all"].sum(axis=1).items()}, name="hfd").rename_axis(["code", "last"]).reset_index()
    d = d.merge(hfd, on=["code", "last"]).merge(p.rename(columns={"year": "last", "published": "published_last"}).drop(columns="source"), on=["iso", "last"], how="left")
    d["error"] = d.value - d.published
    d["error_level_matched"] = d.error + d.published_last - d.hfd
    d["country"] = d.code.map(NAMES)
    d = d.drop(columns="model").rename(columns={"method": "model", "value": "projected"}).sort_values(["country", "year", "model"])
    cols = ["country", "code", "last", "year", "lead", "model", "projected", "published", "source", "error", "error_level_matched", "hfd", "published_last"]
    d[cols].round(4).to_csv(OUT / "projection_since_published.csv", index=False)
    s = summary(d)
    s.round(4).to_csv(OUT / "projection_since_published_summary.csv", index=False)
    print("No later TFR:", sorted(NAMES[c] for c in set(countries) - set(d.code)))
    print(s[s.lead.isin(["latest year", "1", "3", "5"])].round(3).to_string(index=False))
    print(d[d.year == d.groupby("code").year.transform("max")].pivot(index=["country", "last", "year", "hfd", "published_last", "published"], columns="model", values="projected").round(2).to_string())


if __name__ == "__main__":
    main()
