# Coupling rates by local authority

```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```

Areas where more women live in a couple generally have higher birth rates, but coupling explains only about a quarter to a third of the difference between areas. Most of the rest is in how many births coupled women have.

- At 25–29 the link is mostly inner London, which has few couples and few births per couple. Outside London it is weak.
- At 30–34 the link holds outside London too.
- The share of women in a couple fell in almost all areas between 2011 and 2021, more at 25–29 than at 30–34. Areas where it fell more did not see bigger falls in birth rates.

This suggests coupling helps explain why areas differ in level, but not which areas saw the largest falls in fertility. In the US, [states that lost more couples](../detail/coupling-by-us-state.md) did see larger falls at 25–29, though more than half of that link reflects ethnicity and country of birth. National trends are on [Coupling rates over time](../detail/coupling-trends.md) and [Coupling and motherhood](../background/coupling.md#couples-and-mothers).

## Coupling vs ASFR, 2021

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ons/coupling_vs_asfr_lad_ew.html" style="width: 100%; height: 560px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Coupling: ONS [Census 2021 create-a-custom-dataset API](https://developer.ons.gov.uk/createyourowndataset/), usual residents, living arrangements (11 categories) × age (12 categories) × sex, by lower-tier local authority. In a couple = every "living in a couple" category, including separated people living with a new partner. Household residents only (communal establishments excluded, to match 2011). Census 2021 counts are perturbed for disclosure control; Isles of Scilly is withheld. LADs merged since 2021 (Cumberland, Westmorland and Furness, North Yorkshire, Somerset) are summed to April 2023 boundaries.

Fertility: ONS [births and fertility rates by local authority](https://www.nomisweb.co.uk/datasets/lebirthrates) (Nomis), 2021, births per 1,000 women using mid-year population estimates. Unweighted: each LAD counts once.

317 LADs. Correlation of coupling with ASFR: r = 0.51 at 25–29 (26% of the variation; 0.23 without the 33 London boroughs, rank correlation 0.16, n = 284) and 0.58 at 30–34 (34%; 0.56 without London). Each point of coupling goes with about 1.5 more births per 1,000 women at both ages. Outliers are more than 2.5 standard deviations from the fitted line: at 25–29 City of London (ASFR 8.7, 556 women in the age group in households), Wandsworth, Warwick (51 at 57% coupled) and Cambridge (40% coupled) below and Oldham above (Oxford, 38% coupled, is at −1.8); at 30–34 Tandridge, Epping Forest, Brentwood, Hertsmere, Elmbridge and Sevenoaks above. Dropping them changes r by less than 0.02.
```
:::

::::

University towns such as Oxford and Cambridge have low coupling and low birth rates at 25–29. They do not drive the link, and are no longer outliers at 30–34. At 30–34 the outliers are all in the commuter belt around London, where birth rates are higher than coupling would suggest.

## Births per coupled woman

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ons/births_per_coupled_lad_ew.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
Same sources as above. Births per coupled woman = 2021 ASFR ÷ Census 2021 share of women in a couple; it assumes all births are to women in a couple, so it overstates within-couple fertility where births outside co-residential couples are common.

Coefficient of variation across LADs: births per coupled woman 0.217 and ASFR 0.222 at 25–29, 0.123 and 0.151 at 30–34. In logs, coupling share accounts for 20% of the variance in ASFR at 25–29 and 38% at 30–34, births per coupled woman for 70% and 65%, and the rest is their covariance. Births per coupled woman at 25–29 range from 55 per 1,000 (Wandsworth) and 68 (Cambridge) to 266 (Barking and Dagenham) and 267 (Oldham), 10th–90th percentile 127–209.
```
:::

::::

## Change, 2011 to 2021

::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/ons/coupling_change_lad_ew.html" style="width: 100%; height: 520px; display: block; border: 1px solid var(--color-background-border);" loading="lazy"></iframe>
```
:::

:::{tab-item} Notes
```{note}
2011: ONS Census 2011 [DC1108EW living arrangements by sex by age](https://www.nomisweb.co.uk/census/2011/dc1108ew) (Nomis), women in households, local authorities before April 2015, summed to April 2023 boundaries. In a couple = married, civil partnership or cohabiting. 2021: as above. LAD ASFRs start in 2013, so the fertility change compared is 2013–2021, not 2011–2021.

The share in a couple fell in 297 of 317 LADs at 25–29 (pooled 53.9% to 49.6%) and in 282 at 30–34 (66.4% to 64.3%). Largest falls at 25–29: Slough −14.0 points, Sandwell −11.5, Broxbourne and Thurrock −11.4. Correlation of the change in coupling with the change in ASFR: 0.09 at 25–29, 0.04 at 30–34. Correlation of the 2011 and 2021 shares: 0.90 at 25–29, 0.94 at 30–34.
```
:::

::::

Areas mostly kept their place relative to each other, as coupling fell nearly everywhere.

