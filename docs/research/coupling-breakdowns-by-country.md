# Coupling breakdowns by country

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

[Coupling rates by employment and income](../detail/coupling-by-employment-and-income.md) shows coupling by own earnings, own wealth and employment for the UK and US. The same page now has Mexico, Peru and Argentina by earnings and employment, and both can be repeated for Brazil, Chile and Colombia from open survey files. The breakdown by own wealth can be repeated for the US. For Europe, Australia and Canada they need registered data, or a check of what the open files contain.

| Country | Own earnings | Own wealth | Employment, narrow ages | Source and years | Access |
|---|---|---|---|---|---|
| Mexico | Done | Not in this source | Done | ENIGH, every two years, 2008–2024 | Open |
| Peru | Done | Not in this source | Done | ENAHO, yearly, 2008–2025 | Open |
| Argentina (31 urban areas) | Done | Not in this source | Done | EPH, yearly, 2003–2025 | Open |
| Brazil | Possible | Not in this source | Possible | PNAD 2004–2015, PNAD Continua 2012–2025 | Open |
| Chile | Possible | Not in this source | Possible | CASEN, every two to five years, 2006–2024 | Open |
| Colombia | Possible | Not in this source | Possible | GEIH, yearly, 2010–2024 | Open |
| United States | Done | Possible | Done | SIPP, reference years from 2013 | Open |
| Germany | Possible with registration | Possible with registration | Possible with registration | SOEP; wealth in 2002, 2007, 2012 and 2017 | Contract with a research institution; no AI tools |
| Australia | Possible with registration | Not checked | Possible with registration | HILDA, yearly from 2001 | Approved researchers |
| Netherlands | Not checked | Possible with registration, sample size not checked | Not checked | DNB Household Survey, yearly from 1993 | Registration |
| Other EU countries | Possible with registration | Household only | Possible with registration | EU-SILC, EU-LFS; Household Finance and Consumption Survey for wealth | Recognised research institutions |
| Several high-income countries | Possible with registration | Not checked | Possible with registration | Luxembourg Income Study | Registration; free for students and for researchers in contributing countries, including the UK |
| Italy | Not checked | Not checked | Not checked | Bank of Italy household survey, to 2022 | Open |
| Canada | Not checked | Not checked | Not checked | Canadian Income Survey, public file | Open |
| Japan | Done, married only | Not checked | Not checked | Employment Status Survey, every five years, 2002–2022 | Published tables |
| South Korea | Above or below average only | Not checked | Not checked | Population Dynamics Panel, 2015–2024 | Published tables, not read |
| Finland | Entry to couples only, by income quartile | Not found | Not checked | Hellstrand 2022, 2001–2018 | Published charts |
| Norway, Sweden | Not possible from published tables | Not possible from published tables | Not possible from published tables | StatBank and Statistikdatabasen | Open |
| Denmark | Not checked | Not checked | Not checked | StatBank | Site didn't respond |

```{note}
**Possible** means that own earnings or wealth, employment, age, sex and a partner in the household were each found in the files, their record layout or the producer's variable list. **Possible with registration** rests on documentation, not on the files. **Not checked** means the variables or years weren't confirmed.

Latin America: the partner definitions are those on [Living arrangements](../detail/living-arrangements.md) and include cohabiting couples. PNAD Continua and PNAD identify partners differently, so they can't be joined into one line. ENIGH began a new series in 2016. GEIH and EPH use one quarter of each year.

United States: the Census Bureau's [Survey of Income and Program Participation](https://www.census.gov/programs-surveys/sipp.html) has person-level net worth (`TNETWORTH`) in the [2014 panel](https://www2.census.gov/programs-surveys/sipp/data/datasets/2014/w1/2014SIPP_Metadata_Assets.pdf) and in the [2023 file](https://api.census.gov/data/2023/sipp/variables/TNETWORTH.json), and the person number of an unmarried partner in the files for 2022–2025. The earlier files' partner variable wasn't checked. The [Survey of Consumer Finances](https://www.federalreserve.gov/econres/scfindex.htm) records wealth for the couple together, so it can't be used.

Terms: [SOEP access](https://www.diw.de/en/diw_01.c.601584.en/data_access.html) and [AI policy](https://www.diw.de/en/diw_01.c.1019277.en/soep_ai_and_llm_use_policy.html); [Luxembourg Income Study eligibility](https://www.lisdatacenter.org/data-access/lissy/eligibility/). The rules for HILDA, the DNB survey, Eurostat microdata and the Household Finance and Consumption Survey were read second-hand, in search results. No rule on AI tools was found for these four or for the Luxembourg Income Study. Eurostat's open EU-SILC files are [synthetic](https://ec.europa.eu/eurostat/web/microdata/public-microdata/statistics-on-income-and-living-conditions), so they can't be used for results.
```

## What to build next

1. **United States, by own wealth.** This would test whether the fall in Great Britain among people with little wealth is also seen in the US.
2. **Brazil, Chile and Colombia, by own earnings and employment.** These can use the same method as Mexico, Peru and Argentina. Coupling has fallen less in Brazil and Chile.
3. **Luxembourg Income Study, by own earnings.** One registration would cover several high-income countries. Its terms on AI tools need to be confirmed first, and SOEP's ban on them also covers the German files there.

| Country | Men 25–34 in a couple, first year | Latest | People in the smallest group, latest year |
|---|--:|--:|--:|
| Mexico | 63.6% (2010) | 51.8% (2024) | 9,600 |
| Peru | 51.7% (2010) | 38.2% (2025) | 2,800 |
| Argentina | 54.3% (2010) | 44.9% (2025) | 1,500 |
| Chile | 46.5% (2009) | 43.3% (2024) | 6,800 |
| Brazil | 57.2% (2009) | 53.6% (2025) | 13,100 |

```{note}
Weighted shares from the survey files behind [Living arrangements](../detail/living-arrangements.md). Groups are five-year ages from 20–24 to 35–39 by sex, before splitting by earnings. Brazil's two years come from different surveys. Colombia wasn't counted.
```
