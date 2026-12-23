# Writing a country page

For agents adding or updating a page in `docs/country-data/`. The page has two parts:

- **Generated**: ` ```{country-data} ITA ` fills in every chart, table row and note in the docs that covers the country, plus the "National statistics" section from `analysis/NSO/outputs/countries/ITA.{csv,yaml}`. Never copy a chart, table or note onto the page by hand.
- **Written**: the findings between the AI warning and the directive.

Print the generated part with `pixi run python docs/_ext/country_pages.py ITA` (set `PYTHONUTF8=1`). Redirect it to a scratch file and search that: it is long.

## 1. National statistics data

Check the search log first (`pixi run searches-check <ISO3>`), then get the statistics office's own series. Use the office's API or published tables, not Eurostat, the UN, HFD or press reports. Keep raw downloads in `data_dir("NSO") / "country_pages" / "<ISO3>"` (`common/paths.py`).

Write `analysis/NSO/scripts/country_data/<iso3>.py`, which downloads (skipping files it has) and writes `<ISO3>.csv` and `<ISO3>.yaml` to `analysis/NSO/outputs/countries/`. The format is in the docstring of `analysis/NSO/scripts/country_nso.py`; draw the charts with `pixi run python analysis/NSO/scripts/country_nso.py <ISO3>`.

Indicators, in this order, leaving out what the office doesn't publish. Start by 2000 where possible, and include years before 2010. End at the latest year, provisional if marked so in the note.

| key | what | groups | color |
|---|---|---|---|
| `tfr` | total fertility rate (`decimals: 2`, `zero: false`) | "" | |
| `asfr` | births per 1,000 women by age | `15–19` … `40–44` (en dash) | age |
| `mab1` | mean age at first birth (`zero: false`); mean age at birth if that's all there is, saying so in the title | "" | |
| `births_order` | births, or TFR, by birth order | `First births`, `Second births`, `Third and later births` | order |
| `marriages` | first marriages, or marriages, per 1,000 people or women; or mean age at first marriage | | |
| up to 3 more | what the office publishes that helps explain this country's trend and isn't already on the page: births outside marriage, childlessness by age or cohort, cohabitation, births to foreign mothers, monthly births for the latest year | | |

Compute rates only from the office's own births and population, and say so in the note. Check the TFR against HFD (`data_dir("HFD")`, `tfrRR.txt`) or the generated tables; explain a gap over 0.02 in the note. Notes: dataset name linked to its URL, coverage, then caveats, in terse factual sentences; no script names.

Never fill in a number you couldn't download. If a source is blocked, log it and leave the indicator out.

## 2. Findings

150 to 300 words, following "Writing style" in `AGENTS.md`. Answer: how did births here change since 2010, at which ages and birth orders, through fewer couples or fewer births per couple, and what sets this country apart? Use the generated tables and the NSO data. Link to the docs page a finding comes from. No description of charts, no list of what is on the page. Every number and claim must come from the generated part, the NSO files or a cited source; check qualifiers against the data. Don't treat a correlation as a cause.

## 3. Log

Record every place tried in `research/searches/nso-births-<iso3>.yaml` (skill `log-search`), then `pixi run searches-check`.
