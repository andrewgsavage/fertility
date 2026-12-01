# Educational sorting of couples

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

More people now have degrees, so more couples would both have degrees even if nobody changed who they pair with. Beyond this, people are mostly not pairing more with their own education level. Who forms a couple has changed more than who pairs with whom: in the US there are fewer couples without degrees than expected, and same-level couples have not replaced mixed ones.

The measure is the number of mixed-education couples divided by the number there would be if people still paired the way they used to. For example, 0.91 means 9% fewer mixed couples than expected. Related pages are [Partner matching by education](../factors/partner-matching.md) and the [assortative mating literature](assortative-mating-and-fertility.md).

| Couples | Education levels | Latest | Change |
|---|---|--:|---|
| US married, since 1972–78 | Four | 0.91 | Down about 2 points a decade, nearly all since the 1990s |
| US married, since 1972–78 | Degree or not | 1.14 (range includes 1) | Up to 1.20 in the 1990s, no clear trend since |
| US, since 2008 | Three | 1.01 | Up about 1 point a decade; up 3 points since 2015 |
| 17 European countries, since 2002–04 | Three | 0.95 | Down about 3 points a decade, mostly since 2014–16 |
| 17 European countries, since 2002–04 | Degree or not | 1.02 (range includes 1) | Flat |

```{note}
[General Social Survey](https://gss.norc.org/) to 2021–24, [American Community Survey PUMS](https://www.census.gov/programs-surveys/acs/microdata.html) to 2024 without imputed answers, [European Social Survey](https://ess.sikt.no/en/series/321b06ad-1b98-4b7d-93ad-ca8a24e8788a) to 2018–23. Ages and definitions differ; see each section's Notes.

1.00 means no change in pairing. US, singles included, 2008–2024: about 6% fewer couples of both kinds than expected.
```

Any extra pairing within the same level is a few percent, and depends on where the line between levels is drawn. In the US, married couples saw a rise in same-level pairs mainly among people with 12 or 13–15 years of school, and little among graduates.

## Method

The share of couples at the same level changes when education changes, even if nobody matches differently. Two comparisons remove that:

1. Couples only: apply the base period's matching pattern to the later period's women and men in couples. It cannot see couples that never formed.
2. Singles included: take everyone by education, in a couple or not, and apply the base period's gain from each pairing ([Choo & Siow 2006](https://doi.org/10.1086/498585)). This gives the couples the later population would form.

More sorting at one level can offset less at another, and the number of levels matters, so each is given on more than one.

## US married couples, 1972–2024

On four levels mixed couples have become slightly less common than expected, nearly all since the 1990s. On the degree line they have not.

The rise in same-level couples is mostly among people who finished high school or have some college. Couples where both are graduates are only slightly above expected, so this is not graduates increasingly marrying each other.

::::{tab-set}

:::{tab-item} Actual ÷ expected
```{raw} html
<iframe src="../_static/gss/education_sorting_us_gss_ratio.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Same-level share
```{raw} html
<iframe src="../_static/gss/education_sorting_us_gss_shares.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Mixed couples, actual ÷ expected with 1972–78 matching (95% range)**

| Period | Couples | Four levels | Degree or not |
|---|--:|--:|--:|
| 1972–78 | 3,207 | 1 | 1 |
| 1980–89 | 3,776 | 0.97 (0.92–1.02) | 1.08 (0.97–1.21) |
| 1990–98 | 3,213 | 0.99 (0.94–1.05) | 1.20 (1.08–1.32) |
| 2000–08 | 2,677 | 0.94 (0.88–1.00) | 1.17 (1.03–1.33) |
| 2010–18 | 1,923 | 0.93 (0.87–0.99) | 1.10 (0.97–1.23) |
| 2021–24 | 1,462 | 0.91 (0.84–0.99) | 1.14 (0.96–1.31) |

**Same-level couples (%)**

| Period | Four levels: actual | Expected | Random | Degree or not: actual | Expected | Random |
|---|--:|--:|--:|--:|--:|--:|
| 1972–78 | 49.5 | 49.5 | 27.5 | 84.3 | 84.3 | 70.1 |
| 1980–89 | 50.3 | 48.7 | 27.2 | 81.4 | 82.8 | 63.3 |
| 1990–98 | 49.3 | 48.8 | 27.0 | 78.3 | 81.9 | 58.8 |
| 2000–08 | 52.6 | 49.5 | 27.3 | 78.1 | 81.3 | 55.8 |
| 2010–18 | 54.8 | 51.4 | 28.2 | 77.7 | 79.7 | 52.3 |
| 2021–24 | 57.4 | 53.1 | 31.6 | 76.1 | 79.0 | 50.3 |
:::

:::{tab-item} Notes
```{note}
[General Social Survey](https://gss.norc.org/), cumulative file 1972–2024 (NORC). Married respondents aged 25–44, their own and their spouse's years of school; cohabiting couples not included. Four levels: under 12 years, 12, 13–15, 16 or more. Degree = 16 or more years. Weight wtssps. 95% ranges from a bootstrap that ignores the survey's clustering, so a little too narrow; they include the sampling error of the 1972–78 base. From 2021 the survey was partly online instead of in person. Existing marriages, so divorce affects the mix.

Four levels: 1.00 in 1972–78, 0.99 in 1990–98, 0.91 in 2021–24, about 2 points a decade. Degree line: 1.20 in the 1990s, 1.14 in 2021–24 (95% range includes 1). Actual ÷ expected in 2021–24: both 16+ years of school +3%, both 12 years +14%, both 13–15 years +38%, both under 12 years −24% (3% of couples).
```
:::

::::

## US couples, 2008–2024

Mixed couples are at or slightly above expected since 2008, so sorting has not risen. This depends on leaving out imputed answers, which became far more common over the period and make mixed couples look more common than they are. The size of the change is a few percent either way.

::::{tab-set}

:::{tab-item} Actual ÷ expected
```{raw} html
<iframe src="../_static/nso/education_sorting_us_acs_ratio.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Same-level share
```{raw} html
<iframe src="../_static/nso/education_sorting_us_acs_shares.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Imputed answers
```{raw} html
<iframe src="../_static/nso/education_sorting_us_acs_imputed.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Mixed couples, actual ÷ expected with 2008 matching (95% range), imputed excluded**

| Year | Degree or not | Three levels | Five levels |
|---|--:|--:|--:|
| 2010 | 0.99 (0.98–1.01) | 0.99 (0.98–1.00) | 0.99 (0.99–1.00) |
| 2012 | 1.00 (0.99–1.02) | 1.00 (0.99–1.01) | 1.00 (0.99–1.01) |
| 2013 | 0.99 (0.97–1.00) | 0.99 (0.98–1.00) | 1.00 (0.99–1.01) |
| 2015 | 0.99 (0.97–1.00) | 0.98 (0.97–0.99) | 0.99 (0.99–1.00) |
| 2017 | 1.00 (0.98–1.01) | 0.99 (0.98–1.00) | 1.00 (0.99–1.00) |
| 2018 | 1.00 (0.99–1.02) | 0.99 (0.98–1.00) | 1.00 (0.99–1.01) |
| 2019 | 1.00 (0.99–1.02) | 1.00 (0.99–1.01) | 1.00 (0.99–1.00) |
| 2022 | 1.02 (1.01–1.04) | 1.01 (1.00–1.02) | 1.00 (1.00–1.01) |
| 2024 | 1.03 (1.01–1.04) | 1.01 (1.00–1.02) | 1.00 (0.99–1.01) |

**Imputed answers, three levels**

| Year | Couples with an imputed answer (%) | Same level (%), excluded | Same level (%), included | Actual ÷ expected, excluded | Included |
|---|--:|--:|--:|--:|--:|
| 2008 | 3.7 | 60.8 | 60.4 | 1.000 | 1.000 |
| 2010 | 4.2 | 61.2 | 60.7 | 0.991 | 0.992 |
| 2012 | 4.3 | 60.9 | 60.4 | 0.997 | 0.999 |
| 2013 | 7.4 | 61.2 | 60.3 | 0.989 | 1.005 |
| 2015 | 8.5 | 61.7 | 60.5 | 0.985 | 1.005 |
| 2017 | 8.2 | 61.9 | 60.9 | 0.987 | 1.005 |
| 2018 | 8.8 | 61.8 | 60.7 | 0.993 | 1.012 |
| 2019 | 9.4 | 61.9 | 60.7 | 0.996 | 1.018 |
| 2022 | 12.7 | 62.0 | 60.3 | 1.007 | 1.042 |
| 2024 | 12.9 | 62.4 | 60.6 | 1.014 | 1.052 |
:::

:::{tab-item} Notes
```{note}
US Census Bureau [American Community Survey PUMS](https://www.census.gov/programs-surveys/acs/microdata.html), 1-year person files. Opposite-sex couples of a householder and spouse or unmarried partner, woman aged 25–39, about 147,000–167,000 a year without imputed answers; the weight is the mean of the partners' person weights. Couples where neither partner is the householder are missed. Three levels: high school or less; some college or associate degree; bachelor's or more. Five levels: below high school, high school, some college or associate, bachelor's, above bachelor's. Excluding imputed answers drops people who skipped the question, who may differ from the rest. 95% ranges from a bootstrap that doesn't use the survey's replicate weights.

Without imputed answers, 2024: mixed couples +1.5% on three levels (0.3–2.4%), +3% on the degree line (1.5–4.4%), at expectation on five. Three levels: 0.985 in 2015, up 3 points since. Couples with an imputed answer: 3.7% to 12.9%; with them mixed couples appear 5% above expected and the same-level share goes from 60.4% to 60.6%. Without them it goes from 60.8% to 62.4%, against 62.9% implied by education change.
```
:::

::::

## Including singles: US, 2008 and 2024

Counting people who stay single, there are fewer couples of both kinds than the 2008 pattern would give. The shortfall is largest where neither partner has a degree, while graduate couples are as expected. The fall in coupling is therefore among people without degrees.

Graduate women pairing with men with high school or less are more common than expected, and graduate men pairing with women with some college are less common.

::::{tab-set}

:::{tab-item} Couples
```{raw} html
<iframe src="../_static/nso/education_sorting_us_acs_population.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} By pairing
```{raw} html
<iframe src="../_static/nso/education_sorting_us_acs_cells.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Couples, million**

| Levels | | Same level | Mixed | Mixed (%) |
|---|---|--:|--:|--:|
| Degree or not | 2008 | 15.83 | 4.30 | 21.4 |
| | 2024 expected | 18.01 | 5.31 | 22.8 |
| | 2024 actual | 16.59 | 5.31 | 24.2 |
| Three levels | 2008 | 12.30 | 7.83 | 38.9 |
| | 2024 expected | 14.75 | 8.58 | 36.8 |
| | 2024 actual | 13.80 | 8.10 | 37.0 |
| Five levels | 2008 | 9.40 | 10.73 | 53.3 |
| | 2024 expected | 10.81 | 12.53 | 53.7 |
| | 2024 actual | 10.02 | 11.89 | 54.3 |

**By pairing, 2024 actual ÷ expected, three levels**

| Woman | Man: high school or less | Man: some college | Man: bachelor's or more |
|---|--:|--:|--:|
| High school or less | 0.82 | 0.78 | 0.98 |
| Some college | 0.91 | 0.90 | 0.84 |
| Bachelor's or more | 1.15 | 1.03 | 1.00 |
:::

:::{tab-item} Notes
```{note}
US Census Bureau [American Community Survey PUMS](https://www.census.gov/programs-surveys/acs/microdata.html), 2008 and 2024. Both partners aged 25–44; couples with one partner outside that range are left out. Single = in a household, not married and not in an unmarried couple with the householder, so unmarried couples in which neither is the householder count as single; group quarters excluded. Married people whose spouse isn't listed, or who aren't the householder or spouse, are in neither count. People with imputed schooling are dropped and the rest scaled up. Expected couples from the [Choo & Siow (2006)](https://doi.org/10.1086/498585) matching function, which assumes matches depend only on the gain from each pairing and the numbers of singles of those two types. 95% ranges cover sampling error in the couples, not in the singles.

Three levels, 2024: expected 14.8 million same-level and 8.6 million mixed couples, actual 13.8 and 8.1 million (−6.4%, 95% range 6.0–7.1%, and −5.5%, 4.4–6.4%); mixed 37.0% of couples against 36.8% expected. Both high school or less −18%, both some college −10%, both bachelor's or more at expectation. Graduate woman and man with high school or less +15%; graduate man and woman with some college −16%. Women 25–44 in a couple: high school or less 54% to 47%, some college 57% to 53%, bachelor's or more 65% to 64%. Degree line: mixed as expected (−2% to +1%), same-level −8%.
```
:::

::::

## Europe, 2002–04 to 2018–23

Mixed couples in Europe became slightly less common than expected on three levels, mostly after 2014–16, but not on the tertiary line. Part of this may come from a change in how education was coded, as the change since 2010–12 is smaller. Few countries differ clearly from no change.

::::{tab-set}

:::{tab-item} Mean
```{raw} html
<iframe src="../_static/eurostat/education_sorting_europe_trend.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Three levels
```{raw} html
<iframe src="../_static/eurostat/education_sorting_europe_three.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Three levels, from 2010–12
```{raw} html
<iframe src="../_static/eurostat/education_sorting_europe_three_2010.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Tertiary or not
```{raw} html
<iframe src="../_static/eurostat/education_sorting_europe_tertiary.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
**Mean of 17 countries, mixed couples actual ÷ expected (95% range)**

| Period | Three levels | Tertiary or not | Three levels, from 2010–12 | Tertiary or not, from 2010–12 |
|---|--:|--:|--:|--:|
| 2006–08 | 0.99 (0.96–1.02) | 1.02 (0.97–1.06) |  |  |
| 2010–12 | 0.98 (0.95–1.01) | 1.00 (0.96–1.05) |  |  |
| 2014–16 | 0.99 (0.95–1.02) | 1.02 (0.97–1.07) | 1.01 (0.98–1.04) | 1.02 (0.97–1.07) |
| 2018–23 | 0.95 (0.92–0.98) | 1.02 (0.97–1.06) | 0.97 (0.94–1.00) | 1.03 (0.98–1.07) |

**By country, 2018–23, mixed couples actual ÷ expected (95% range)**

| Country | Couples | Three levels | Tertiary or not | Three levels, from 2010–12 |
|---|--:|--:|--:|--:|
| Ireland | 1,055 | 0.71 (0.62–0.82) | 0.74 (0.61–0.87) | 0.91 (0.80–1.04) |
| Hungary | 1,048 | 0.76 (0.64–0.92) | 0.92 (0.70–1.18) | 0.80 (0.69–0.94) |
| United Kingdom | 768 | 0.86 (0.75–0.97) | 0.94 (0.81–1.10) | 0.91 (0.80–1.02) |
| Switzerland | 921 | 0.89 (0.78–1.01) | 0.86 (0.74–1.00) | 0.99 (0.86–1.15) |
| Czechia | 891 | 0.90 (0.73–1.08) | 0.88 (0.71–1.08) | 1.06 (0.91–1.25) |
| Finland | 884 | 0.91 (0.80–1.03) | 0.93 (0.83–1.07) | 1.06 (0.93–1.21) |
| Norway | 865 | 0.93 (0.83–1.04) | 0.97 (0.85–1.10) | 0.95 (0.85–1.07) |
| France | 1,021 | 0.96 (0.84–1.08) | 1.17 (0.99–1.36) | 1.01 (0.88–1.15) |
| Germany | 848 | 0.97 (0.83–1.10) | 1.01 (0.85–1.19) | 0.91 (0.79–1.04) |
| Estonia | 952 | 0.97 (0.86–1.08) | 0.96 (0.83–1.11) | 1.00 (0.90–1.11) |
| Slovenia | 726 | 0.97 (0.87–1.09) | 1.02 (0.87–1.14) | 0.98 (0.86–1.12) |
| Netherlands | 978 | 0.98 (0.89–1.08) | 1.06 (0.92–1.23) | 0.91 (0.82–1.01) |
| Belgium | 924 | 1.02 (0.92–1.13) | 1.13 (0.97–1.29) | 0.93 (0.83–1.04) |
| Portugal | 694 | 1.04 (0.89–1.24) | 1.30 (1.01–1.67) | 1.09 (0.92–1.26) |
| Spain | 605 | 1.07 (0.95–1.21) | 1.17 (0.97–1.37) | 0.97 (0.86–1.10) |
| Poland | 620 | 1.13 (1.01–1.26) | 1.18 (0.98–1.38) | 0.99 (0.90–1.11) |
| Denmark | 306 | 1.15 (0.99–1.34) | 1.10 (0.90–1.32) | 1.06 (0.92–1.22) |
:::

:::{tab-item} Notes
```{note}
[European Social Survey](https://ess.sikt.no/en/series/321b06ad-1b98-4b7d-93ad-ca8a24e8788a) rounds 1–11, 2002–2024. Respondents aged 25–44 and the partner they live with, married or not, post-stratification weights; same-sex couples are not separated out. Three levels: ISCED 0–2, 3–4, 5 and above; tertiary = ISCED 5 and above. 17 countries with data in every period and at least 300 couples in 2002–04, 2010–12 and 2018–23; Israel is dropped. Last period 306–1,055 couples a country (Denmark fewest). Education is coded in five groups up to round 4 and from detailed codes from round 5 (2010), so comparisons from 2002–04 cross a coding change. Unweighted country mean; 95% ranges from a bootstrap that ignores survey clustering.

Mean of 17 countries, three levels: 0.99 in 2014–16, 0.95 in 2018–23 (0.92–0.98), about 3 points a decade; from 2010–12 0.97 (0.94–1.00). Tertiary line 1.00–1.02. Three levels: Ireland 0.71, Hungary 0.76, UK 0.86, Poland 1.13; from 2010–12 Hungary 0.80, UK 0.91 (0.80–1.02). Tertiary line: Ireland 0.74, Portugal 1.30. With 17 countries, about one would be expected to miss 1 by chance.
```
:::

::::

## What this does and does not show

These couples exist at the survey date, so separation by education affects the mix as well as who partners with whom. Levels are broad: two graduates of very different universities count as the same. Whether a change came from preferences, where people meet or who separates is not shown. Whether the mix matters for births is in the [literature review](assortative-mating-and-fertility.md) (sections 3 and 4).
