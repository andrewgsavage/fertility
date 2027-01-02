# Housing

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Housing can lower fertility through its cost (prices, rents, mortgage payments) and through its size (bedrooms and floor space). There is more evidence for size than for cost, and the effects of cost are clearer within countries than between them.

## House prices across countries

House prices do not explain why fertility fell more in some countries than others. Across 40 OECD and EU countries the change in real house prices since 2013 does not correlate with the change in TFR, and rents and price-to-income ratios correlate only slightly better. The Netherlands is often cited as the case where prices rose and fertility fell, but both changes were close to average.

Some of the largest declines in fertility were in countries where real house prices fell, such as Finland, Italy and South Korea. Hungary and Portugal saw two of the largest price rises and are among the few countries where TFR rose.

::::{tab-set}

:::{tab-item} Price change vs TFR change
```{raw} html
<iframe src="../_static/housing/price_change_vs_tfr_change.html" style="width: 100%; aspect-ratio: 1 / 1; max-height: 720px; height: auto; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Over time, by country
```{raw} html
<iframe src="../_static/housing/country_prices_tfr.html" style="width: 100%; aspect-ratio: 4 / 3; max-height: 760px; height: auto; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
OECD [analytical house price indicators](https://data-explorer.oecd.org/) (real house prices, real rents, price-to-income), 2013–2024. TFR: Eurostat [demo_find](https://ec.europa.eu/eurostat/databrowser/view/demo_find/default/table), World Bank [SP.DYN.TFRT.IN](https://data.worldbank.org/indicator/SP.DYN.TFRT.IN) outside Europe, and ONS [birth registrations](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsummarytables) for England and Wales. OECD and EU countries only.
```
:::

::::

Within the Netherlands the correlation is clearer. After 2010 fertility fell more in regions where house prices rose more, enough to account for a substantial part of the national decline, while before 2010 there was a slight opposite trend (Van Wijk 2024). Higher prices go with fewer births among renters and more among owners. Part of the effect is that fewer young people in expensive regions own their home (Feijten and van Wijk 2025). This difference between renters and owners is also seen in the UK (Washbrook; Buh 2026).

Cross-country comparisons mix owners and renters, so effects in opposite directions can cancel.

## Across countries, 2010–2019

Changes in the price-to-income ratio have a weak relation to changes in the share of women with a child by 30.

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/change_scatter_price_to_income.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Change 2010–2019 by country, price-to-income ratio (OECD [analytical house price indicators](https://data-explorer.oecd.org/)), against the change in the share of women with a child by 30; from the [country comparison](../comparisons/country-comparison.md) matrix, whose Notes tab lists the birth sources and coverage. A correlation across countries, which doesn't show cause.
```
:::

::::

See the [country comparison](../comparisons/country-comparison.md) for all factors side by side.

## Housing conditions and coupling or births, across countries

How overcrowding, housing costs and ownership changed is on [Young people's work and housing](../detail/young-peoples-work.md#overcrowding-and-housing-costs).

Overcrowding rose where the share of women with a child by 30 fell most. However, this is mostly a difference between East and West. Overcrowding fell and births declined less in post-communist countries, and within either group there is little correlation. Cost overburden shows a similar but weaker trend.

Neither correlates with the change in women living in a couple. First-birth rates at 30–34 fell more where cost overburden rose, while at 25–29 there is no correlation. Fertility fell mostly in the 20s, so this suggests housing costs do not explain the main part of the decline, although the number of countries is small.

::::{tab-set}

:::{tab-item} Coupling and first births
```{raw} html
<iframe src="../_static/eurostat/housing_young_change_scatter.html" style="width: 100%; height: 500px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Overcrowding vs child by 30
```{raw} html
<iframe src="../_static/eurostat/change_scatter_overcrowded_25_29.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Overburden vs child by 30
```{raw} html
<iframe src="../_static/eurostat/change_scatter_overburden_25_29.html" style="width: 100%; height: 440px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Housing: Eurostat EU-SILC [ilc_lvho05a](https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho05a/default/table), [ilc_lvho07a](https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07a/default/table) (ages 25–29) and [ilc_lvps05](https://ec.europa.eu/eurostat/databrowser/view/ilc_lvps05/default/table) (ages 25–34). Coupling: Eurostat 2011 and 2021 census rounds ([cens_11fs_r3](https://ec.europa.eu/eurostat/databrowser/view/cens_11fs_r3/default/table), [cens_21fe_r2](https://ec.europa.eu/eurostat/databrowser/view/cens_21fe_r2/default/table)), women 25–34 in a couple of those with a stated status; open markers are census changes no other series confirms. First-birth rates: [Human Fertility Database](https://www.humanfertility.org) conditional rates (mi) pooled with parity exposures (exposRRpa). With a child by 30: synthetic cohort through HFD period fertility tables by birth order, as on the [country comparison](../comparisons/country-comparison.md). Each end year takes the nearest year within one. EU-SILC has series breaks in some countries (Germany 2020). Correlations are Pearson across countries, unweighted.

Child by 30, 2010–2019: overcrowding r = −0.40 (n = 29; −0.11, n = 18, without the 11 post-communist countries, where overcrowding fell 3–35 points and the share with a child by 30 fell by 4.7 points on average, against 11.1 elsewhere); overburden −0.35 (n = 28; −0.24, n = 17), with Greece (+20.1 points) an outlier. Women 25–34 in a couple, 2011–2021 censuses: −0.06 and −0.12 (n = 29); in the 8 countries confirmed by another source −0.64 and +0.34. First-birth rates 2010–2022: overcrowding −0.10 at 25–29 and −0.20 at 30–34 (n = 15); overburden −0.04 and −0.46 (n = 14; −0.57 to −0.37 dropping any one country; Norway, Finland, Bulgaria, Portugal and the Netherlands). Tenure at 25–34, 2015–2022: |r| ≤ 0.17 (n = 15).
```
:::

::::

## The UK since 2022

UK fertility does not follow house prices. TFR rose through the 2000s as prices rose to their 2007 peak, fell from 2013 when real prices were at their post-crisis low, and kept falling as real prices fell after 2022.

Falling real prices since 2022 don't mean housing got cheaper to buy or rent. Interest rates rose, so monthly payments on a new loan rose even as prices fell, and rents rose faster than inflation. House *prices* are therefore not the main cause of the UK decline since 2022, but housing *costs* could be.

In the UK, births to young couples have fallen among those who own as well as those who rent privately ([Couples with children by housing](../detail/couples-vs-births-per-couple.md#couples-with-children-by-housing-united-kingdom)). This suggests that being unable to buy doesn't explain the whole decline. However, fewer young couples own than in the 2000s, and couples may buy because they plan a child, so the gap between owners and renters is not the effect of owning.

## Rents and living with parents, United States

Young adults are more likely to live with their parents in US metropolitan areas where rent is high compared with their income. In the cheapest areas around one in seven people aged 25–34 live with their parents, compared with around three in ten in Los Angeles, Riverside and Miami. This is still seen after allowing for differences in education, ethnicity and birthplace.

However, living with parents rose only slightly more where rents rose faster, and rent growth explains less than a tenth of the differences between areas. Young adults' incomes also rose faster than rents in most areas. This suggests that rent helps explain where young adults live with their parents, but little of the change since 2012. Any effect on births through living with parents is therefore likely to be small.

::::{tab-set}

:::{tab-item} Level
```{raw} html
<iframe src="../_static/nso/living_arrangements_us_rent_level.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Change
```{raw} html
<iframe src="../_static/nso/living_arrangements_us_rent_change.html" style="width: 100%; height: 480px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
| Metropolitan area | Rent, 2012–13 | Rent, 2022–24 | Rent as % of income | With parents, 2012–13 | With parents, 2022–24 |
|---|--:|--:|--:|--:|--:|
| New York-Newark-Jersey City, NY-NJ | $1,223 | $1,767 | 52 → 43 | 26% | 28% |
| Los Angeles-Long Beach-Anaheim, CA | $1,249 | $1,998 | 67 → 59 | 26% | 31% |
| Chicago-Naperville-Elgin, IL-IN | $950 | $1,384 | 43 → 36 | 22% | 23% |
| Dallas-Fort Worth-Arlington, TX | $892 | $1,608 | 42 → 46 | 15% | 19% |
| Houston-Pasadena-The Woodlands, TX | $880 | $1,406 | 42 → 46 | 18% | 21% |
| Philadelphia-Camden-Wilmington, PA-NJ-DE-MD | $982 | $1,460 | 42 → 38 | 25% | 23% |
| Miami-Fort Lauderdale-West Palm Beach, FL | $1,106 | $1,903 | 63 → 64 | 30% | 29% |
| Washington-Arlington-Alexandria, DC-VA-MD-WV | $1,452 | $1,949 | 48 → 42 | 17% | 21% |
| Atlanta-Sandy Springs-Roswell, GA | $938 | $1,673 | 47 → 49 | 17% | 22% |
| Boston-Cambridge-Newton, MA-NH | $1,184 | $1,984 | 40 → 40 | 19% | 20% |
| San Francisco-Oakland-Fremont, CA | $1,417 | $2,377 | 55 → 47 | 19% | 21% |
| Detroit-Warren-Dearborn, MI | $821 | $1,184 | 45 → 36 | 23% | 23% |
| Riverside-San Bernardino-Ontario, CA | $1,110 | $1,854 | 69 → 64 | 27% | 34% |
| Phoenix-Mesa-Chandler, AZ | $936 | $1,732 | 45 → 50 | 16% | 19% |
| Seattle-Tacoma-Bellevue, WA | $1,107 | $1,954 | 44 → 41 | 13% | 13% |
:::

:::{tab-item} Notes
```{note}
US Census Bureau [American Community Survey](https://www2.census.gov/programs-surveys/acs/data/pums/) microdata, people aged 25–34 in 2012–13 and 2022–24, and the survey's [median gross rent](https://data.census.gov/table/ACSDT1Y2024.B25064) by metropolitan area. 265 areas with at least 300 people aged 25–34 in the sample in both periods. Circle sizes show population, and the lines are weighted by it. Rent is for all tenants, including long-standing ones, so it is below the cost of a new let. Income is the median personal income of everyone aged 25–34, including those with none. Neither is adjusted for inflation.

Correlation of living with parents with rent as a share of income, 2022–24: 0.60 (95% interval 0.51 to 0.67), or 0.67 weighted; 0.51 and 0.56 after allowing for sex, age, education, ethnicity and birthplace. Correlation of the change in living with parents with the rise in rent: 0.23 (0.11 to 0.34), or 0.19 weighted; with the change in rent as a share of income, 0.13 (−0.01 to 0.29), or 0.02 weighted. Sampling error in the change for each area, about 2 points, makes these correlations too weak. However, they are no stronger in the 106 areas with at least 1,000 people in the sample. People who move to cheaper areas or to their parents' area affect both figures, so this doesn't show cause.

Changes start in 2012 because the survey's areas were redrawn that year, so the rise between 2010 and 2012 is not included.
```
:::

::::

## Rents and birth rates, United States

Birth rates have fallen most in the US states with the highest rents. At 25–29 they fell by around a fifth between 2010–12 and 2022–24 in the third of states with the highest rents, compared with 7% in the third with the lowest. At 30–34 they fell by 7% in the first group and rose by 6% in the second. This is still seen after allowing for differences in education, ethnicity and birthplace.

However, the link with how much rents rose is weaker. If higher rents were causing the decline, birth rates would be expected to fall most where rents rose most. Rent growth explains less than a sixth of the differences between states at any age, and the link is uncertain after the same allowances. This suggests that rents may contribute to the decline, but that expensive states also differ in other ways that matter for births.

::::{tab-set}

:::{tab-item} Change and rent growth
```{raw} html
<iframe src="../_static/nchs/births_vs_rent_by_state_us_change.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Level
```{raw} html
<iframe src="../_static/nchs/births_vs_rent_by_state_us_level.html" style="width: 100%; height: 640px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Data
Births per 1,000 women by age, 2010–12 → 2022–24.

| State | Rent, 2010–12 | Rent, 2022–24 | 20–24 | 25–29 | 30–34 | 35–39 |
|---|--:|--:|--:|--:|--:|--:|
| Alabama | $681 | $991 | 101 → 80 | 111 → 112 | 77 → 86 | 30 → 40 |
| Alaska | $1,050 | $1,382 | 124 → 83 | 127 → 107 | 104 → 94 | 50 → 54 |
| Arizona | $861 | $1,577 | 100 → 60 | 115 → 95 | 94 → 90 | 45 → 48 |
| Arkansas | $639 | $920 | 120 → 90 | 116 → 114 | 76 → 81 | 29 → 37 |
| California | $1,179 | $1,989 | 76 → 43 | 101 → 73 | 102 → 91 | 58 → 64 |
| Colorado | $899 | $1,746 | 80 → 50 | 101 → 76 | 99 → 90 | 51 → 56 |
| Connecticut | $1,011 | $1,458 | 57 → 31 | 89 → 71 | 108 → 111 | 56 → 67 |
| Delaware | $957 | $1,387 | 82 → 58 | 112 → 94 | 100 → 96 | 47 → 55 |
| District of Columbia | $1,216 | $1,893 | 55 → 33 | 50 → 34 | 84 → 64 | 70 → 67 |
| Florida | $950 | $1,685 | 83 → 55 | 102 → 90 | 89 → 93 | 44 → 55 |
| Georgia | $830 | $1,392 | 100 → 66 | 107 → 96 | 88 → 90 | 41 → 49 |
| Hawaii | $1,326 | $1,898 | 97 → 63 | 111 → 92 | 107 → 92 | 61 → 61 |
| Idaho | $691 | $1,259 | 115 → 75 | 142 → 121 | 101 → 97 | 41 → 47 |
| Illinois | $858 | $1,243 | 76 → 46 | 99 → 79 | 102 → 96 | 50 → 56 |
| Indiana | $702 | $1,040 | 98 → 71 | 123 → 115 | 90 → 97 | 36 → 46 |
| Iowa | $644 | $940 | 86 → 57 | 135 → 124 | 103 → 112 | 40 → 48 |
| Kansas | $701 | $1,030 | 104 → 66 | 131 → 115 | 101 → 105 | 43 → 48 |
| Kentucky | $625 | $939 | 111 → 86 | 117 → 114 | 81 → 88 | 32 → 42 |
| Louisiana | $743 | $1,023 | 109 → 86 | 111 → 114 | 80 → 87 | 33 → 43 |
| Maine | $733 | $1,144 | 79 → 46 | 106 → 84 | 87 → 87 | 35 → 48 |
| Maryland | $1,151 | $1,641 | 72 → 47 | 100 → 84 | 105 → 104 | 56 → 63 |
| Massachusetts | $1,026 | $1,746 | 47 → 26 | 79 → 58 | 113 → 104 | 63 → 69 |
| Michigan | $739 | $1,107 | 81 → 49 | 115 → 95 | 96 → 97 | 40 → 49 |
| Minnesota | $788 | $1,252 | 71 → 43 | 120 → 98 | 116 → 118 | 51 → 60 |
| Mississippi | $676 | $920 | 119 → 90 | 113 → 116 | 70 → 81 | 27 → 36 |
| Missouri | $699 | $1,013 | 97 → 68 | 116 → 106 | 91 → 94 | 37 → 44 |
| Montana | $658 | $1,088 | 95 → 55 | 120 → 99 | 97 → 92 | 42 → 47 |
| Nebraska | $678 | $1,042 | 93 → 59 | 137 → 124 | 111 → 121 | 46 → 55 |
| Nevada | $944 | $1,597 | 95 → 62 | 108 → 87 | 88 → 80 | 45 → 47 |
| New Hampshire | $952 | $1,490 | 60 → 29 | 101 → 76 | 102 → 102 | 44 → 53 |
| New Jersey | $1,132 | $1,674 | 66 → 41 | 98 → 78 | 116 → 118 | 62 → 76 |
| New Mexico | $727 | $1,052 | 113 → 71 | 111 → 95 | 81 → 78 | 39 → 41 |
| New York | $1,052 | $1,565 | 66 → 45 | 91 → 71 | 103 → 95 | 61 → 67 |
| North Carolina | $744 | $1,238 | 95 → 64 | 106 → 97 | 88 → 96 | 40 → 52 |
| North Dakota | $618 | $920 | 81 → 54 | 143 → 123 | 113 → 116 | 44 → 51 |
| Ohio | $692 | $1,018 | 92 → 66 | 114 → 102 | 93 → 95 | 38 → 48 |
| Oklahoma | $673 | $1,000 | 118 → 85 | 122 → 114 | 82 → 86 | 33 → 40 |
| Oregon | $839 | $1,483 | 78 → 46 | 101 → 78 | 90 → 79 | 47 → 49 |
| Pennsylvania | $782 | $1,188 | 72 → 48 | 104 → 88 | 102 → 99 | 46 → 54 |
| Rhode Island | $874 | $1,346 | 55 → 33 | 90 → 70 | 97 → 91 | 48 → 55 |
| South Carolina | $741 | $1,175 | 97 → 67 | 106 → 103 | 83 → 91 | 36 → 47 |
| South Dakota | $618 | $929 | 105 → 69 | 151 → 135 | 110 → 120 | 44 → 52 |
| Tennessee | $714 | $1,198 | 104 → 77 | 109 → 103 | 80 → 89 | 33 → 46 |
| Texas | $815 | $1,393 | 108 → 74 | 115 → 105 | 94 → 98 | 45 → 52 |
| Utah | $823 | $1,505 | 104 → 59 | 165 → 127 | 122 → 106 | 53 → 51 |
| Vermont | $844 | $1,221 | 63 → 30 | 97 → 70 | 96 → 89 | 45 → 54 |
| Virginia | $1,050 | $1,551 | 79 → 51 | 102 → 88 | 102 → 100 | 52 → 59 |
| Washington | $931 | $1,728 | 80 → 51 | 109 → 80 | 101 → 89 | 51 → 56 |
| West Virginia | $592 | $843 | 107 → 81 | 113 → 108 | 71 → 75 | 27 → 34 |
| Wisconsin | $732 | $1,068 | 76 → 45 | 118 → 99 | 105 → 110 | 43 → 51 |
| Wyoming | $731 | $964 | 109 → 74 | 125 → 112 | 87 → 89 | 36 → 41 |
:::

:::{tab-item} Notes
```{note}
Births: National Center for Health Statistics, *Births: Final Data*, yearly reports ([2010](https://www.cdc.gov/nchs/data/nvsr/nvsr61/nvsr61_01.pdf), [2024](https://www.cdc.gov/nchs/data/nvsr/nvsr75/nvsr75-02.pdf)), from birth certificates, averaged over 2010–12 and 2022–24. Rent: American Community Survey [median gross rent](https://data.census.gov/table/ACSDT1Y2024.B25064), averaged over the same years, for all tenants and not adjusted for inflation. 50 states and the District of Columbia. Circle sizes show the number of women, and the lines are weighted by it. Thirds of states by rent in 2022–24 are 17 each, unweighted.

Correlations with the change in birth rates, unweighted, with 95% intervals. The controls are the share of women with degrees and its change, the shares Hispanic, Black, Asian and born abroad, and the change in the share born abroad.

| Age | Rent level | With controls | Rise in rent | With controls |
|---|--:|--:|--:|--:|
| 20–24 | −0.49 (−0.64 to −0.31) | −0.38 (−0.70 to −0.08) | −0.31 (−0.52 to −0.10) | −0.12 (−0.47 to 0.20) |
| 25–29 | −0.71 (−0.81 to −0.57) | −0.64 (−0.79 to −0.46) | −0.39 (−0.58 to −0.17) | −0.23 (−0.54 to 0.02) |
| 30–34 | −0.73 (−0.82 to −0.60) | −0.63 (−0.81 to −0.37) | −0.35 (−0.60 to −0.09) | −0.30 (−0.57 to 0.00) |
| 35–39 | −0.59 (−0.73 to −0.40) | −0.42 (−0.68 to −0.03) | −0.30 (−0.53 to 0.00) | −0.34 (−0.58 to 0.02) |

People who move to cheaper states to have children affect both figures, so this doesn't show cause.
```
:::

::::


## House size

Bedroom count is the housing variable most strongly associated with fertility. Most of the evidence is cross-sectional, so it can't rule out that couples who plan children move to bigger homes first.

- In the US, women in 1- or 2-bedroom homes have a TFR of 1.2–1.35, against 1.9–2.0 in 3-bedroom homes. Bedrooms matter more than building type or density: women in apartments with 3 or more bedrooms have the same fertility as those in houses of that size (Stone 2024).
- New US apartments are shrinking, and few have 3 or more bedrooms (Stone and Fijan 2025).
- Adding large homes yields over three times as many births as adding small ones at the same cost, because it lowers the price of the homes families move into (Couillard 2026, an estimate from a model).
- In Finland birth rates are higher in areas with more family-sized homes (City of Helsinki 2025). Couples in single-family houses have the highest fertility, but much of the gap is couples planning children moving to houses (Kulu and Vikat 2007).

```{note}
Data: OECD, [Analytical house price indicators](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_AN_HOUSE_PRICES%40DF_HOUSE_PRICES&df[ag]=OECD.ECO.MPD) (real house prices; price-to-income; rents, deflated with the real house price index's deflator). TFR: Eurostat [demo_find](https://ec.europa.eu/eurostat/databrowser/view/demo_find/default/table) for European countries; ONS [Births in England and Wales](https://www.ons.gov.uk/peoplepopulationandcommunity/birthsdeathsandmarriages/livebirths/datasets/birthsinenglandandwalesbirthregistrations) for the UK; World Bank [SP.DYN.TFRT.IN](https://data.worldbank.org/indicator/SP.DYN.TFRT.IN) otherwise. UK TFR is for England and Wales. Non-OECD economies in the OECD file (Brazil, China, India, Indonesia, Russia, Saudi Arabia, South Africa) are excluded. See also [Ration Analytics, UK house prices adjusted for inflation](https://rationanalytics.com/uk/house-prices-inflation-adjusted).

van Wijk, D. (2024), [*House prices and fertility: Can the Dutch housing crisis explain the post-2010 fertility decline?*](https://doi.org/10.1002/psp.2787), *Population, Space and Place* 30(7).
Feijten, P. and van Wijk, D. (2025), [*Stijgende woningprijzen, minder geboorten*](https://www.cbs.nl/nl-nl/longread/statistische-trends/2025/stijgende-woningprijzen-minder-geboorten), CBS Statistische Trends.
Stone, L. (2024), [*More Crowding, Fewer Babies: The Effects of Housing Density on Fertility*](https://ifstudies.org/ifs-admin/resources/research/lymanstonefertilityhousingbrief-june.pdf), Institute for Family Studies.
Stone, L. and Fijan, B. (2025), [*Homes for Young Families, Part 2*](https://ifstudies.org/report-brief/homes-for-young-families-part-2), Institute for Family Studies.
Couillard, B.K. (2026), [*Build, Baby, Build: How Housing Shapes Fertility*](https://sites.google.com/view/ben-couillard/home), job market paper, University of Toronto.
City of Helsinki (2025), [*Study: Birth rate higher in areas with more family homes*](https://www.hel.fi/en/news/study-birth-rate-higher-in-areas-with-more-family-homes).
Kulu, H. and Vikat, A. (2007), [*Fertility differences by housing type: The effect of housing conditions or of selective moves?*](https://www.demographic-research.org/volumes/vol17/26/17-26.pdf), *Demographic Research* 17(26).

Cross-country, 2013–2024: Netherlands real house prices +52%, TFR 1.68 to 1.43 (14th for price growth, 21st for the fall in TFR); correlation with the change in TFR r = +0.07 for prices, −0.16 for real rents, −0.10 for price-to-income. Finland prices −17%, TFR −0.50; Italy −16%; South Korea −6%; Hungary +111%; Portugal +91%. Feijten and van Wijk: a €100,000 higher regional price goes with a 3.1 percentage point lower chance of having a child, 2012–2022. UK: real prices 10% below their early-2022 peak by mid-2026, price to income −14%; England and Wales TFR 1.63 (2001), 1.94 (2010), 1.93 (2012), 1.59 (2019), 1.55 (2021), 1.39 (2025); real prices +71% from 2001 to 2007; Bank Rate 0.1% (December 2021) to 5.25% (August 2023); real rents +6% and real prices −9% from 2022 Q3 to 2026 Q2. Stone (2024): about 12 million women, ACS 2006–2022, with controls; TFR 1.7–1.95 in homes over 3 bedrooms, 1.9 single-family and 1.8 apartments, 1.65–1.85 in the densest and 1.85–1.95 in the least dense areas. Stone and Fijan: new multifamily units 1,300 to 1,043 sq ft, 2007–2024; 3+ bedrooms 7–11% of construction in the 1990s–2000s, about 5% now. Couillard: elasticity of births to rents −0.3; large units 3.4 times as many births. Helsinki, Tampere and Turku: fewer than one in five homes have four or more rooms; the authors caution that more family homes may not raise fertility directly.
```

## Findings in the source registry

Each row is one source's verdict on one cell of the [factor table](index.md), against the tick the cell had when it was judged. "Read" says whether the verdict came from the abstract or the full text. Entries live in the [source registry](../sources.md).

```{sources}
:factor: house-prices, rents, home-size
```
