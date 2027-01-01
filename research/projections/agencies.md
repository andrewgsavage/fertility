# How official agencies project fertility over the next 10 years

Figures are in `agency_tfr.csv`, which marks each value `observed` or `assumed`. TFR is births per woman. "Too high" means above the rate later observed. Checked 1 January 2027.

## United Nations (World Population Prospects)

- **Latest round:** WPP 2024 (July 2024, estimates to 2023). The next is postponed to 11 July 2027 (release note, revision 1).
- **Method:** Bayesian hierarchical time-series model of the period TFR, by country, with no birth order. Low-fertility countries move towards a long-run level of their own, estimated from countries whose fertility has recovered (methodology report, printed pp. 29–32). The medium variant is the mean of 2,000 simulated paths; high and low are ±0.5.
- **Near term:** small rises in most low-fertility countries. South Korea goes from 0.75 in 2025 to 0.88 in 2035, Italy 1.21 to 1.28, Finland 1.30 to 1.36. France and the UK are flat.
- **Reason given:** the experience of many countries in Europe and East Asia. The UN adds that countries with long periods of low fertility and no sign of an increase were projected to stay low in the near future.
- **Past rounds:** WPP 2010, 2012, 2015, 2019 and 2022. Annual values for 2012–2019 are the UN's own interpolation of 5-year periods; 2010 has 5-year periods only.

## Eurostat (EUROPOP)

- **Latest round:** EUROPOP2025 (April 2026), starting from 2025. Covers the EU, Iceland, Norway and Switzerland.
- **Method:** deterministic baseline with age-specific rates. 2025 and 2026 are nowcasts, and 2034 is the mid-term year for the later path (metadata page). The methodology article was unavailable, so how the 2034 level is set was not read.
- **Near term:** TFR rises from 2026 to 2034 in every country here: Germany 1.28 to 1.46, France 1.55 to 1.74, Sweden 1.40 to 1.55. Most dip in 2026 first, and Norway doesn't regain its 2025 rate by 2036. No reason for the rise was found in the metadata.
- **Variant:** lower fertility, 20% below baseline from 2034.
- **Past rounds:** EUROPOP2015, 2018, 2019 and 2023. 2015 and 2018 come from the DBnomics mirror, because Eurostat has withdrawn them.

## Wittgenstein Centre

- **Latest round:** WIC2023 (IIASA working paper 24-003), 5-year periods.
- **Method:** expert targets for 2050 (and 2030 in some countries), joined by straight lines. For 30 low-fertility countries the 2030 target was dropped because fertility fell faster than the 2018 round projected (section 2.4.4).
- **Near term:** TFR is held level to 2020–2025 because of Covid, then rises towards the 2050 target in most countries: Finland 1.45 in 2025–2030 and 1.65 in 2035–2040. Observed rates are already below this path.

## IHME (Global Burden of Disease 2021)

- **Method:** forecasts completed fertility by birth cohort at age 50 from women's education, met need for contraception, under-5 mortality and population density, then converts it to period rates.
- **Near term:** the paper gives only 2021, 2050 and 2100, so there is nothing to compare for 2030 or 2035. South Korea stays at 0.82 and Japan at 1.26 in 2050. The authors say the UN expects a rebound in countries such as South Korea that their model doesn't.

## United Kingdom (ONS)

- **Latest round:** 2024-based. Expert panel sets targets for 5 and 25 years ahead, by age group and country of the UK. No birth order.
- **Near term:** 1.40 in 2024, 1.38 in 2030, 1.39 in 2035, 1.42 in 2049. Rates under 30 fall and rates at 30 and over rise.
- **Reason given:** a rise from the late 2020s and early 2030s, "reflecting an expected recuperation in fertility as women have children at older ages".
- **Cohorts:** the 2012- to 2018-based rounds publish average family size by birth year. The 2018-based round assumed 1.88 children for women born in 1990 and 1.74 for those born in 2000.
- **Past rounds:** 2012-, 2014-, 2016-, 2018- and 2022-based, already in the repo.

## United States

**Social Security Trustees** (2026 report, tables V.A1)

- **Method:** judgement about a long-run rate, reached in 2050, with low-cost and high-cost alternatives. Period rates by age, no birth order.
- **Near term:** 1.59 in 2025, 1.61 in 2030, 1.66 in 2035. The long-run rate was cut from 1.90 to 1.75 in 2026.
- **Reason given:** recent very low birth rates are "partially the result of women waiting to have children until older ages". The Trustees also say rates will not return to historical averages.

**Census Bureau** (2023 projections)

- **Method:** rates by age for six groups by birthplace, race and Hispanic origin, converging in a straight line by 2123 on the 2020 rate of US-born White women (1.52).
- **Near term:** flat to slightly falling, 1.63 in 2025 and 1.62 in 2035. TFR is the sum of the published single-year rates, calculated here.

**CBO** (January 2026), from press reports only because cbo.gov blocks scripts: 1.58 in 2026 falling to 1.53 in 2036.

## Japan (IPSS)

- **Latest round:** 2023, base year 2020. Read from copies published by the health ministry, because ipss.go.jp blocks scripts.
- **Method:** cohort model by birth order, built from age at first marriage, the share never marrying, and births within marriage. Women born in 2005 are the reference cohort: 1.29 children each and 33.4% childless in the medium variant.
- **Near term:** 1.27 in 2025, 1.32 in 2030, 1.33 in 2035. The low in 2023 is put down to fewer marriages during Covid, with births recovering afterwards.
- **What happened:** TFR was 1.15 in 2024 and 1.14 in 2025 (preliminary), close to the low variant (1.12 in both years).
- **Past rounds:** 2012 (a few years, from text) and 2017 (2015–2025).

## South Korea (Ministry of Data and Statistics)

- **Latest round:** 2025-based, released 10 December 2026.
- **Method:** two stages. The next few years come from marriage rates and births per marriage by birth order; the long run comes from a time-series forecast of completed fertility for women born in 2010. The two are blended (PDF pp. 34–36).
- **Near term:** 0.80 in 2025, 0.97 in 2030, 0.99 in 2035, 1.02 from about 2047.
- **Reason given:** increases in births and marriages over the last two years. The long-run rate was cut by 0.06 because completed fertility keeps falling.
- **Past rounds:** 2010-, 2015-, 2017-, 2020- and 2022-based. Only five values for the 2020-based round, from a table in the next release.

## France (INSEE)

- **Latest round:** June 2026. Expert consultation (220 asked, 84 answered), with the target chosen by INSEE. Period TFR and mean age at birth, no birth order.
- **Near term:** falls from 1.56 in 2025 to 1.45 in 2028, then constant. High and low are ±0.25 from 2030.
- **Reason given:** the recent decline continues. INSEE also notes that women born in 1990 and 1995 have fewer children by 30, which suggests the catch-up seen in earlier cohorts may not continue (working paper, chapter on fertility).
- **Cohorts:** 1.93 children for women born in 1990 and 1.60 for those born in 2000, down from 2.00 and 1.94 in the 2021 round.
- **Past rounds:** 2010, 2016 and 2021.

## Germany (Destatis)

- **Latest round:** 16th coordinated projection (December 2025), base 2024. Trends, fertility research and discussion with experts. Three assumptions.
- **Near term:** the moderate one (G2) dips in 2025–26, then rises to 1.45 by the end of the 2030s. The low one (G1) stays at 1.29 and the high one (G3) reaches 1.55 by 2030. Values for each year are only charted, so few are in the CSV.
- **Reason given:** in G2, rates at 25–34 return to their 1997–2020 average, and rates at 35 and over return to their 2015–2020 level by the early 2040s. G3 assumes births put off at younger ages are made up after 30.
- **Cohorts:** 1.61 for women born in 1980; 1.47 for those born from the 2000s in G2, with childlessness rising from 20% to about 23%.
- **Past rounds:** 12th (2009), 13th (2015) and 15th (2022). The 14th was not read.

## Italy (Istat)

- **Latest round:** base 1 January 2025, released August 2026. Experts give values for 2050 and 2080; 3,000 simulations give the median and intervals.
- **Near term:** median 1.14 in 2025, 1.16 in 2030 and 1.16 in 2035, against 1.18 observed in 2024. No reason for the small rise was found.
- **Past rounds:** not collected.

## Spain (INE)

- **Latest round:** 2026–2076 (June 2026). Expert survey for 2040 and 2075, by mother's birthplace, joined by straight lines from the last observed value.
- **Near term:** 1.11 in 2026, 1.11 in 2030, 1.13 in 2035. INE describes a slight but steady upward trend and gives no cause.
- **Past rounds:** method for 2022 read; annual figures not collected.

## Netherlands (CBS)

- **Latest round:** December 2026. Built by birth cohort and birth order, separately for women born in the Netherlands and abroad.
- **Near term:** 1.43 in 2026, 1.46 in 2030, 1.52 in 2035, 1.56 in the long run. The 2023 and 2025 rounds reached 1.59 by 2035.
- **Reason given:** part of the postponed births will be made up. CBS also assumes more women stay childless than in the previous round, and says the extent of catch-up is hard to foresee.
- **Cohorts:** 1.65 children for women born in 1990 and 1.51 for those born in 2000, down from 1.69 and 1.70 in the 2020 round.
- **Past rounds:** 2010, 2012, 2014, 2017, 2020, 2023 and 2025.

## Norway (SSB)

- **Latest round:** June 2026. Rates for 16 groups of women by age, country group and time in Norway, set with an expert group.
- **Near term:** 1.48 in 2025, 1.56 in 2030, 1.63 in 2035.
- **Reason given:** the rise in age at first birth will stop, which raises the TFR (report 2026/21, section 2.3). Fewer third births and more childlessness are why it doesn't return to earlier levels.
- **Past rounds:** 2011, 2016, 2018, 2020, 2022 and 2024.

## Sweden (SCB)

- **Latest round:** April 2026. Short term from current trends and monthly births; long term for Swedish-born women from the chance of a first, second, third and fourth birth by age and birth year. Separate assumptions by region of birth.
- **Near term:** 1.44 in 2026 and 2027, 1.51 in 2030, 1.63 in 2035, 1.73 in the long run. SCB says 2025 may be a turning point or a small ripple among Swedish-born women. The reasons for the longer rise are in the 2024 report, which was not read.
- **Past rounds:** 2009, 2012, 2015, 2018, 2019, 2020, 2023, 2024 and 2025.

## Finland (Statistics Finland)

- **Latest round:** 2024. Average rates by age over 2019–2023, held constant at 1.26. It assumes no recovery.
- **Reason given:** the projection extends recent rates and does not try to estimate the effect of other factors.
- **Past rounds:** constant at 1.70 (2015), 1.45 (2018), 1.35 (2019) and 1.45 (2021).

## Denmark (Statistics Denmark)

Not read: dst.dk and its API did not respond. Search results say the 2024 projection cut completed fertility for women of Danish origin from 1.88 to 1.69, using cohort curves from the Human Fertility Database. Nothing from this is in the CSV.

## Canada (Statistics Canada)

- **Latest round:** January 2026. Time-series trend for the first years, joined to the median of an expert survey for 2050.
- **Near term:** 1.24 in 2029/30 and 1.32 in 2049/50, for permanent residents. Non-permanent residents are held at 1.06. The total was 1.25 in 2024.
- **Reason given:** most experts consulted expected fertility to stay low or fall over 25 years without significant intervention.
- **Past rounds:** not collected.

## Comparison

| Agency | Method | Last observed | 2030 | 2035 | Direction |
|---|---|--:|--:|--:|---|
| UN, UK | Bayesian period model | 1.56 (2023) | 1.52 | 1.53 | flat |
| UN, South Korea | Bayesian period model | 0.72 (2023) | 0.81 | 0.88 | rise |
| Eurostat, Germany | Nowcast, then path to 2034 | 1.36 (2024) | 1.37 | 1.46 | dip, then rise |
| Eurostat, France | Nowcast, then path to 2034 | 1.61 (2024) | 1.64 | 1.74 | dip, then rise |
| UK ONS | Expert panel | 1.40 (2024) | 1.38 | 1.39 | flat |
| US SSA | Judgement on long-run rate | 1.60 (2024) | 1.61 | 1.66 | rise |
| US Census | Convergence between groups | | 1.63 | 1.62 | flat |
| US CBO (press) | Not read | | | 1.53 (2036) | fall |
| Japan IPSS | Cohort, birth order, marriage | 1.33 (2020) | 1.32 | 1.33 | dip, then rise |
| South Korea | Marriage, then cohort | 0.80 (2025) | 0.97 | 0.99 | rise |
| France INSEE | Expert consultation | 1.56 (2025) | 1.45 | 1.45 | fall to 2028, then flat |
| Germany Destatis G2 | Trends and experts | 1.35 (2024) | | | dip, then rise to 1.45 by late 2030s |
| Italy Istat | Expert survey, simulated | 1.18 (2024) | 1.16 | 1.16 | flat |
| Spain INE | Expert survey | 1.10 (2024) | 1.11 | 1.13 | slight rise |
| Netherlands CBS | Cohort and birth order | 1.42 (2025) | 1.46 | 1.52 | rise |
| Norway SSB | Expert group, 16 groups | 1.48 (2025) | 1.56 | 1.63 | rise |
| Sweden SCB | Cohort and birth order | 1.44 (2025) | 1.51 | 1.63 | flat to 2027, then rise |
| Finland | Recent rates held constant | 1.26 (2023) | 1.26 | 1.26 | flat |
| Canada (projected: permanent residents only) | Trend, then expert survey | 1.25 (2024) | 1.24 (2029/30) | | flat |

## Patterns

Past projections have mostly been too high, and by more the further ahead they look. The table compares the main variant with the TFR observed 5 and 10 years after the last year the agency had data for.

| Agency | Rounds | Countries | 5 years on: too high | 5 years on: mean error | 10 years on: too high | 10 years on: mean error |
|---|--:|--:|--:|--:|--:|--:|
| UN | 3 | 13 | 34 of 37 | +0.19 | 25 of 26 | +0.33 |
| Eurostat | 3 | 10 | 28 of 29 | +0.16 | 10 of 10 | +0.35 |
| UK ONS | 4 | 1 | 4 of 4 | +0.23 | 2 of 2 | +0.44 |
| US Census | 3 | 1 | 3 of 3 | +0.16 | 2 of 2 | +0.29 |
| Japan IPSS | 2 | 1 | 2 of 2 | +0.12 | 1 of 1 | +0.28 |
| South Korea | 4 | 1 | 3 of 4 | +0.12 | 2 of 2 | +0.50 |
| France INSEE | 2 | 1 | 2 of 2 | +0.18 | | |
| Netherlands CBS | 5 | 1 | 5 of 5 | +0.09 | 3 of 3 | +0.21 |
| Norway SSB | 4 | 1 | 4 of 4 | +0.20 | 2 of 2 | +0.38 |
| Sweden SCB | 6 | 1 | 5 of 6 | +0.21 | 3 of 3 | +0.29 |
| Finland | 3 | 1 | 3 of 3 | +0.19 | 1 of 1 | +0.45 |

Counts are country and round pairs, and "rounds" is the number tested at 5 years. They overlap in time and cover the same decline, so they are not independent tests. Eurostat's 10-year result is one round (2015). The number of rounds at 10 years is two for the UN, UK, US Census, South Korea and Norway, three for the Netherlands and Sweden, and one for Japan and Finland. WPP 2010 (5-year periods), WPP 2022, EUROPOP2023, the Social Security reports and Destatis are left out.

- **Social Security** publishes every fifth year, so it doesn't fit the table. Its 2010 and 2015 reports were also too high: they assumed 2.05 and 2.04 for 2020, against 1.64. The 2020 report assumed 1.87 for 2025, and the 2026 report now puts that year at 1.59.
- **Germany is the main exception.** The 12th and 13th projections held the rate at 1.4, and it was 1.53 in 2020. The UN was also too low there 5 years on in two rounds.
- **South Korea's last two rounds were too low.** For 2025 the 2020-based round assumed 0.74 and the 2022-based round 0.65, against 0.80.
- **Holding rates constant also failed.** Finland assumes no recovery, and its projections were still too high while rates kept falling.

**Most agencies still assume a rise by 2035.** Eurostat, the UN for most low-fertility countries, Social Security, Japan, South Korea, Germany's moderate assumption, the Netherlands, Norway and Sweden do. France and the CBO assume a fall. The UK, the US Census Bureau, Italy, Spain and Finland are close to flat. Canada gives no value for 2035.

**The most common reason is that births have been put off and will be made up at older ages.** ONS, Social Security, CBS and Destatis (in its high assumption) say this. SSB says the rise in age at first birth will stop. South Korea points to recent marriages and births, and the UN to recoveries in other countries.

**Agencies have cut their long-run rates.** Social Security went from 1.95 (2020 report) to 1.75, CBS from 1.65 to 1.56, and INSEE from 1.95 (2016) to 1.80 to 1.45.

**Completed fertility has been cut most for women born from the 1990s.** INSEE, CBS and ONS changed their assumptions for women born in 1980 little between rounds, but lowered them by 0.15 to 0.35 for women born in 2000 (ONS 2012- to 2018-based, CBS 2020 to 2026, INSEE 2021 to 2026).

## Cohort figures

| Agency | What is published | Counted as complete |
|---|---|---|
| ONS | Average family size by birth year, 2012- to 2018-based | Not stated in the chart files |
| INSEE | Completed fertility and rates by age and birth year | Age 50 |
| CBS | Children per woman and share childless by birth year | End of childbearing; age not checked |
| IPSS | Children per woman and share childless, women born in 2005 | Age 50 |
| Destatis | A few values in text | Not checked |
| South Korea | Completed fertility to women born in 1976; the assumed 2010 value is only charted | Not checked |

`children_by_30`, `_35` and `_40` for France are sums of INSEE's published rates, calculated here. Only CBS and IPSS give childlessness by birth year in the CSV. The other agencies had no cohort figures in the files read.

## Limits

- **Blocked to scripts:** cbo.gov, ssa.gov, ipss.go.jp, www150.statcan.gc.ca. Social Security, IPSS and Statistics Canada were read from other official sites.
- **Second-hand:** CBO (press), EUROPOP2015 and 2018 (DBnomics mirror).
- **Calculated here:** Census TFRs, and INSEE children by 30, 35 and 40.
- **Observed rates** come from Eurostat, ONS, Social Security, Japan's health ministry and South Korea's statistics ministry. UK figures use population estimates revised since the early rounds, which accounts for a small part of the ONS errors.
