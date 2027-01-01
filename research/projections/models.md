# Models for projecting fertility 5 and 10 years ahead

Outcomes: total fertility rate (TFR), birth rates by 5-year age group 15–44, first-birth rates, and the share childless and children per woman at 40 and 45 for cohorts reaching those ages within 10 years. Data: Human Fertility Database (HFD) rates by single age and birth order. Searched January 2027; the log is `research/searches/fertility-projection-models.yaml`.

Simple extrapolation of each age's rate does as well as or better than complex models for women already in their 30s. In the largest comparison, only four of 20 methods consistently beat holding rates at their latest value ([Bohk-Ewald, Li and Myrskylä 2018](https://doi.org/10.1073/pnas.1722364115)). The best of them carries the last five years' trend forward for five years, then holds rates constant.

That comparison ends with data for 2013, so it doesn't cover most of the 2010s decline. The evidence since then is thin and is set out under "Simple versus complex methods".

## Shortlist

| Model | What it assumes about rates in the 30s | Published accuracy | Intervals | Data needed |
|---|---|---|---|---|
| 1. Freeze rates | They stay at the latest value | Completed fertility, ages 30–39 at forecast, from 1990: mean error 1.13% | None | 1 year |
| 2. Five-year trend, then freeze | They keep changing as in the last 5 years, for 5 years | Same test: 0.60%, ranked 1st of 20 | Yes, too narrow | 5 years |
| 3. Schmertmann Bayesian completion | They follow recent levels and slopes, held to age patterns seen in past cohorts | Same test: 0.83%, ranked 4th | Yes, about right | About 40 years, or pooled cohorts |
| 4. Past changes resampled | They change as they have in any HFD country since 1975, mostly upwards | Not tested in any source found | Yes, calibration not tested | 1 year, plus other countries' history |
| 5. de Beer age–cohort model | Each cohort's departure from the last one carries on to later ages | Same test: 0.76%, ranked 2nd | None | 40 years, at least 1 complete cohort |

Accuracy is the mean absolute percentage error in children per woman by age 40, from [Table S34, p. 80 of the paper's appendix](https://pmc.ncbi.nlm.nih.gov/articles/PMC6140540/). Women aged 30–39 at the forecast are 1 to 10 years from age 40, so this matches the 5- and 10-year horizons here.

Models 1, 2 and 4 are enough to start with. They use the same inputs, run for every country and give a flat, a falling and a recovering path. Add 3 where the series is long enough. Model 5 is optional, because it has no intervals and its released code differs from its published equation.

### Notation

`f(a, t)` is the birth rate at single age `a` in year `t`, and `T` is the last observed year. `h` is years ahead. Cohort `c` is aged about `t − c` in year `t`. HFD period rates at age `a` in year `t` cover two birth cohorts, so turning period projections into cohort totals needs the averaging already described in `common/projections.py`.

### 1. Freeze rates

`f(a, T+h) = f(a, T)` for every age.

- **Inputs:** period rates by single age, one year. No fixed constants.
- **Source:** appendix of Bohk-Ewald et al., p. 3. The test used HFD `asfrRR`.
- **Accuracy:** over all ages at forecast (20–39) the mean error was 3.3%, the median 1.6% and the root mean square error 5.5% (Table 1). For ages 30–39 from 1990 they were 1.13%, 0.49% and 1.86%.
- **Period rates:** a random walk, whose central forecast is the same as freezing, had a mean absolute error of 0.0059 births per woman at 5 years and 0.0107 at 10 years, averaged over single ages 15–49 in 17 countries ([Shang and Booth 2020](https://doi.org/10.1186/s41118-020-00099-y), Table 2, p. 9).
- **Code:** [validate-forecast-methods](https://github.com/fertility-forecasting/validate-forecast-methods), GPL-3.

### 2. Five-year trend, then freeze

- **Level:** `f(a, T)`, the last observed rate.
- **Slope:** `b(a) = (f(a, T) − f(a, T−4)) / 4`, from the last five annual rates.
- **Forecast:** `f(a, T+h) = f(a, T) + b(a) · min(h, 5)`. Negative rates are set to 0.

Constants are a 5-year window and a 5-year extrapolation. [Myrskylä, Goldstein and Cheng 2013](https://doi.org/10.1111/j.1728-4457.2013.00572.x) report that a 3- or 10-year window gives the same results (working paper p. 9). They forecast only ages 30 and over. Using it at younger ages, or for the TFR, goes beyond what they proposed, although Bohk-Ewald et al. tested it from age 20.

Intervals in the released code:

1. For each country and year, `k(t) = Σ_a (f(a,t) − f(a,T)) · b(a) / Σ_a b(a)²`.
2. `e(t) = k(t) − k(t−1) − 1`, with variance `s²` pooled over all countries.
3. Drift variance `d² = s² / 4`.
4. `var(a, h) = b(a)² · (min(h,5) · d² + h · s²)`. Multiply the standard deviation by 1.2816 for 80% and 1.9600 for 95%.

Here `min(h,5)` is what the code uses. The comparison's appendix gives the variance of completed fertility with a `min(i·j, r²)` term for forecast steps `i` and `j`, where `r` is the number of years the trend runs. For a single year that is `min(h,5)²`, which gives wider intervals. The published coverage was presumably computed with the code's version.

- **Accuracy:** mean 2.9% and median 0.8% at ages 20–39; 0.60% and 0.20% at 30–39 from 1990. In the authors' own test on the 1950–65 cohorts, root mean square error was under 2% of completed fertility from age 30 and under 1% from age 33 (working paper p. 21).
- **Bias:** −0.03 children from age 30 in that test, when rates in the 30s were mostly rising. The model forecast that the decline in completed fertility had ended for the 1970s cohorts. Later Nordic cohorts are forecast to fall ([Hellstrand et al. 2021](https://doi.org/10.1215/00703370-9373618)), so the direction of its error can reverse when the trend does.
- **Intervals:** too narrow in Bohk-Ewald et al. Use errors from a backtest instead (see "Intervals").
- **Code:** same repository.

### 3. Schmertmann Bayesian completion

[Schmertmann et al. 2014](https://doi.org/10.1080/01621459.2014.881738), read as MPIDR working paper 2012-003 (revised 2013). It fills in a grid of 30 ages (15–44) by 40 cohorts, 10 complete and 30 incomplete. The answer has a closed form, so numpy is enough.

Let `θ` be the 1,200 true rates, `y` the observed ones, `V` the matrix picking observed cells, and `Ψ = diag(y(1−y)/W)` with `W` the number of women.

- Posterior covariance: `C = (V'Ψ⁻¹V + K)⁻¹`
- Posterior mean: `C · V'Ψ⁻¹y`

`K = Σ w_j K_j` adds 90 penalties on implausible surfaces:

1. **Shape (30, one per incomplete cohort).** Take complete schedules for the 1900–49 cohorts in all countries (a 30 × 469 matrix). `X` is its first three left singular vectors and `M = I − X(X'X)⁻¹X'`. With `Ω` the mean of `εε'` over historical residuals `ε = Mθ`, the penalty is `θ_c' M'Ω⁺M θ_c`. Target value 27.
2. **Freeze rate (30, one per age).** Residual `θ(a,c) − θ(a,c−1)` over the 30 incomplete cohorts, squared and divided by its historical mean square at that age. Target 30.
3. **Freeze slope (30, one per age).** Residual `θ(a,c+1) − [40θ(a,c) − θ(a,c−1) − 2θ(a,c−2) − 3θ(a,c−3) − 4θ(a,c−4)] / 30`, scaled the same way. The bracket extends a least-squares slope over five cohorts by one. Target 30.

Weights start at 1. Repeat 30 times: `K = Σ w_j K_j`, `E_j = trace(K_j K⁺)`, `w_j ← w_j · E_j / target_j` (pp. 7–18).

Completed fertility for a cohort is normal, with mean and variance from summing `θ` over ages.

- **Accuracy:** 2.7% mean error at ages 20–39, 0.83% at 30–39 from 1990. In the authors' test from 1985 in 15 countries, mean absolute error was 0.15 children at age 20, 0.09 at 25, 0.03 at 30 and 0.01 at 35 (Table 3, p. 22).
- **Intervals:** 90% intervals covered 92% of outcomes in that test, but 81–85% at ages 20 and 25. Bohk-Ewald et al. also found its coverage about right.
- **Data:** 10 complete cohorts, about 40 years. Shorter series, such as first births in the UK from 2013, would need the earlier cohorts borrowed from elsewhere, which the authors don't test.
- **Code:** not in the public repository.

### 4. Past changes resampled

[Hellstrand, Nisén and Myrskylä 2020](https://doi.org/10.1080/00324728.2020.1750677), read as MPIDR working paper 2019-006, pp. 7–8. It asks what would happen if rates at older ages changed as they have changed somewhere before.

1. Take a cohort last observed at age `x` in year `T`. It needs rates at ages `x+1 … 44`.
2. For each HFD country and each past starting year `s` from 1975, compute the vector `Δ(j) = f(x+j, s+j) − f(x+j, s)` for `j = 1 … 44−x`.
3. Add one whole vector to the latest rates: `f(x+j, T+j) = f(x+j, T) + Δ(j)`.
4. Draw 10,000 vectors with replacement. Use the median and the quantiles of completed fertility.

Keep each vector whole, so that changes at neighbouring ages stay linked. The authors had 910 vectors for a cohort needing ages 31–44 and 1,342 for the oldest cohort. They also ran it with Nordic vectors only.

- **Assumption:** most of the history has rates at older ages rising, so this gives the highest forecasts. For Finland the authors say its chance of a recovery is likely to be an upper bound, because fertility had kept falling.
- **Accuracy:** not published. Interval coverage isn't tested either, so a backtest here would be new evidence.
- **Backtests:** use only vectors that end by the forecast year. Otherwise the test sees the future.
- **Code:** none found.

The older way to model recuperation is [Sobotka et al. 2011](https://doi.org/10.12765/cpos-2011-10). By birth order `i`, `CF(c) = CF(b) + P(c) · (1 − RI(c))`. `b` is the cohort where first births started to be postponed, `P` the largest shortfall against it in births so far, and `RI` the share of that shortfall made up later, usually held at its latest value. It gives completed fertility only, needs a cohort past the age of largest shortfall, and the authors say it doesn't work for countries without a long postponement. Bohk-Ewald et al. coded it but left it out of their main comparison, so no accuracy figure was found.

### 5. de Beer age–cohort model

Read from Bohk-Ewald et al.'s appendix (p. 8) and code. The original papers (de Beer 1985, 1989) weren't read.

With `u(c, a) = f(c, a) − f(c−1, a)`, the change from one cohort to the next at the same age, the published equation for the best variant is:

`u(c,a) = φ·u(c,a−1) + θ1·u(c−1,a) + θ2·u(c−2,a) − φθ1·u(c−1,a−1) − φθ2·u(c−2,a−1) + error`

The released code adds the last two terms instead of subtracting them, and the accuracy figures come from that code. Test both signs.

Fit `φ, θ1, θ2` by nonlinear least squares, starting at 0.1, with no constant, on 40 years of rates at ages 15–44. Forecast one cell at a time, add back to the previous cohort, and floor rates at 0.00001.

- **Accuracy:** 2.9% mean error at ages 20–39, 0.76% at 30–39 from 1990.
- **Intervals:** none.

## First births and childlessness

No published test of projected first-birth rates or childlessness against what happened later was found for recent cohorts. The accuracy figures above are for all births.

The best precedent is [Hellstrand et al. 2025](https://www.demogr.mpg.de/papers/working/wp-2025-029.pdf) (pp. 4–5). It applies models 1, 2 and 4 to `q(a)`, the probability that a childless woman aged `a` has a first birth that year:

`share childless at 45 = Π (1 − q(a))`, ages 15–44

HFD's period fertility tables (`pft.txt`) give this probability directly as `q1x`. Use observed `q` for ages already reached and projected `q` after that. For age 40, stop at 39. This is better than projecting first births per woman, because it takes into account how many women are still childless. In the Nordic countries the three models differ by at most around 1 percentage point for women born in 1987/88, who were already about 35 (p. 6). Differences will be larger for women now aged 30.

## Intervals

Most published intervals are too narrow. In Bohk-Ewald et al. only two methods avoided severely understating uncertainty.

[Duerst et al. 2024](https://doi.org/10.4054/mpidr-wp-2024-016) set intervals from the errors a model made in the past, `log(observed / forecast)` at each horizon, pooled over Finland, Sweden and Norway. Nominal 95% intervals for the TFR then covered 87% of outcomes 1–5 years ahead, against 40% for the uncalibrated freeze model. At 6–15 years the figures were 77% and 60% (Table 5, p. 22). Coverage was still below 95%, so check it country by country.

The same approach works for every model here: run it from each past year, pool the errors across countries by horizon, and use their quantiles. Use only errors known by the forecast year when testing coverage.

## Models using education

It isn't worth building an education model for 5–10 year projections of these countries. No study found shows that education improves forecasts where fertility is already low, and HFD has no education split.

### 1. Education as a covariate

**IHME** models completed cohort fertility at age 50 from women's average years of schooling at 25.

- [Vollset et al. 2020](https://doi.org/10.1016/S0140-6736(20)30677-2): `CCF50(l,c) = β0 + βmn·metneed(l,c) + ns(edu(l,c)) + η(l,c)`, where `ns` is a natural cubic spline and `η` a random walk in logit space bounded between 1 and 10. Education and met need for contraception explain 80.5% of the variation across all countries.
- [GBD 2021](https://doi.org/10.1016/S0140-6736(24)00550-6): `logit(0.7,10)(CCF50) = β0 + spline(edu)·β1 + metneed·β2 + under-5 mortality·β3 + population density·β4 + ε`, averaged with two smaller models at equal weight, plus a first-order autoregressive residual. Birth rates by age are then derived from CCF50.

GBD 2021 beat holding 2007 rates constant over 2007–21, with error 15% lower at ages 30–34 and 46% lower at 45–49, the worst and best age groups. This pools 204 countries and doesn't compare the model with and without education, so it doesn't show that education helped. The authors say more research is needed on what drives fertility in low-fertility places. Knot positions and fitted coefficients are in appendices that weren't read.

**[Liu and Raftery 2024](https://doi.org/10.1214/23-AOAS1793)** ran the one direct test found. They add covariates to the UN's TFR model:

`ΔTFR = −g(TFR | θ) + βE·ΔLowSec + βF·ΔCP + βG·ΔGDP + (the same three × sub-Saharan Africa) + ε`

`g` is the UN's double-logistic decline, `ΔLowSec` the change in the share of women aged 20–39 with at least lower secondary education, beyond what was expected, and `ΔCP` the same for modern contraceptive use.

| Model, 2015–20 left out | RMSE, births per woman |
|---|--:|
| UN model, no covariates | 0.1215 |
| With covariates, themselves forecast | 0.1234 |
| With covariates, actual values known | 0.1197 |

Education, contraception and GDP together made the forecast slightly worse once they had to be forecast too, and barely better when they were known (Table 6). The test covers 97 countries and the model is fitted only where the TFR is above 2.5. The authors use the version without covariates for countries below 2.1, because the relationship may be different there.

### 2. Separate rates by education group

Here `rate(a, t) = Σ_e share(e, a, t) · rate(e, a, t)`, with the shares and the rates projected separately.

- **Wittgenstein Centre** ([Lutz et al. 2018](https://pure.iiasa.ac.at/id/eprint/15226/)): the overall TFR is set by expert assumption. Differences between groups converge to TFR ratios of 1.42 for up to primary, 1.35 for lower secondary and 1.14 for upper secondary, against 1 for post-secondary. No accuracy test was found in the parts read.
- **[Potančoková and Marois 2020](https://doi.org/10.1553/populationyearbook2020.res02)**, 28 EU countries: start from those rates, then scale the odds of a birth by 0.168 for women in full-time education and 1.365 for the rest. This lowers the projected EU TFR for 2040–59 to 1.71, from 1.85 in 2050 without it. This is a scenario and has no accuracy test.
- **[Adhikari, Lutz and Kebede 2024](https://doi.org/10.1073/pnas.2320247121)**, Africa: each group's completed fertility falls in proportion to the rise in average schooling. The out-of-sample fit is shown only as a chart, for high-fertility countries, with no version without education.

[Beck, Hellstrand and Myrskylä 2024](https://www.demogr.mpg.de/papers/working/wp-2024-009.pdf) give the strongest reason to expect little gain. In Norway, the fall in the TFR in the 2010s came entirely from lower birth rates within education groups. Projecting the mix correctly would have missed it.

### 3. Time since leaving education

First-birth rates are modelled by years since leaving education instead of age. [Ní Bhrolcháin and Beaujouan 2012](https://doi.org/10.1080/00324728.2012.697569) found these rates changed less than rates by age. In Britain, the mean age at first birth rose 1.4 years between 1980–84 and 1995–99, but the gap after education rose 0.6 years. They suggest enrolment could help forecasting but don't test it.

[Neels, Marynissen and Wood 2024](https://doi.org/10.1007/s10680-024-09695-6) fit a discrete-time hazard for Belgium, 1960–2010, with age, a dummy for enrolment, education level, and time since leaving education and its square. Adding education cut the average error in the mean age at first birth from over 1.3 years to around half a year. This is fit to the same years used for estimation. The education terms also missed the speeding up and slowing down of postponement, which is what a 5-year forecast needs.

This model needs individual histories of births and schooling, which HFD doesn't have.

### Education data

| Source | Coverage | Age detail | Access |
|---|---|---|---|
| [Eurostat edat_lfse_03](https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_03/default/table) | 38 areas, mostly Europe, 1992–2025, yearly | 5-year groups for 15–34, wider above | Free API, no account |
| [Wittgenstein Centre explorer 3.0](https://github.com/guyabel/wcde) | About 200 countries, population by education 1950–2020 and projections, every 5 years | 5-year groups | Free through the `wcde` package, no account |
| [Barro–Lee](https://barrolee.github.io/BarroLeeDataSet/BLv3.html) | 146 countries, 1950–2015 | 10-year groups | Free CSV, no account |
| [IHME attainment](https://ghdx.healthdata.org/record/ihme-data/global-educational-attainment-distributions-1970-2030) | 195 countries, yearly 1970–2018, projected to 2030 | 25–29 only | CSV listed under a non-commercial agreement; whether it asks for an account wasn't checked |
| OECD | Attainment tables listed in its API | Not checked | Free API |

Only coverage was checked. Nothing was downloaded.

One cheap test is possible. Take the errors of model 2 and see whether the change in the tertiary share at 25–34 (Eurostat) predicts them in countries left out of the fit. If it doesn't, education adds nothing at this horizon.

## Rejected candidates

| Candidate | Why rejected |
|---|---|
| [Ellison, Bijak and Dodd 2026](https://doi.org/10.1215/00703370-12530362), Bayesian model by number of children | Needs Stan and births by order from about 1961. The preprint has the lowest errors in completed fertility (1.3% against 1.8% for model 2 and 2.6% for freezing), but models 1 and 2 did better on some measures from 2005 or 2010 onwards. Published version, covering 16 countries, not read |
| [Ellison, Dodd and Forster 2020](https://doi.org/10.1111/rssa.12566), hierarchical Bayesian cohorts | Needs Hamiltonian Monte Carlo. Abstract says accuracy is comparable with the best existing models. Abstract only |
| Ševčíková et al., UN age pattern with Bayesian TFR | Best in the comparison below age 25 and little or no gain over freezing above 35. Needs Markov chain Monte Carlo and the UN's TFR model |
| [Alkema et al. 2011](https://doi.org/10.1007/s13524-011-0040-5), UN Bayesian TFR | TFR only, in 5-year steps. Low fertility recovers towards 2.1 in this version: `f(t+1) = 2.1 + 0.906·(f(t) − 2.1) + e`, standard deviation 0.09. Later versions use a level for each country |
| [Ciganda et al. 2026](https://arxiv.org/abs/2605.23858), neural network and pooled spline for the TFR | TFR only, preprint. The spline is as accurate as the network over 15 years (median error 8.3%, against 9.0% for the UN model and 12.6% for a drift) and could be coded as a check on the TFR |
| [Shang and Booth 2020](https://doi.org/10.1186/s41118-020-00099-y), functional time series and averaging | Its best single model had errors 19% below a random walk at 5 years and 10% below at 10, but it needs long series and smoothing. Averaging several models is worth copying |
| Lee 1993; Hyndman and Ullah 2007 | Ranked 7th and 3rd for ages 30–39 from 1990, with no gain over model 2. Need about 40 years |
| [Kohler and Ortega 2002](https://doi.org/10.4054/demres.2002.6.6), tempo-adjusted rates by number of children | Mean error about 7.3% in Bohk-Ewald et al.'s test of variants (appendix Table S28), against 3.9–4.3% for Hyndman and Ullah in the same table. Left out of the main comparison. Original not read |
| Curve fitting (Hadwiger, Coale–McNeil, Coale–Trussell, Peristera–Kostaki) | Well behind freezing in every version of the comparison |
| Microsimulation ([Finland, 2023](https://doi.org/10.4054/mpidr-wp-2023-010)) | Needs individual data. The authors say it differs little from extrapolation in the short run |
| [Morgan and Chen 1992](https://doi.org/10.1016/0169-2070(92)90059-i), childlessness in the United States | Directly relevant but paywalled, with no abstract. Not read |

## Simple versus complex methods

**Simple extrapolation wins for women in their 30s.** For women aged 30–39 at the forecast, from 1990, the five-year trend had a mean error of 0.60%, against 1.13% for freezing. The other two leading simple or Bayesian models in the shortlist were in between. Errors rise quickly at younger ages: the same two models had mean errors of 1.78% and 2.42% when ages 20–29 were included (Table S33, p. 72).

**Below age 25 the trend is no better than freezing, and often worse.** The UN's Bayesian model did best there. This matters for the TFR and for rates at 15–24, which depend on women whose rates are changing fast.

**How the trend is measured matters.** Shang and Booth found that a random walk with drift over the whole series was the least accurate of their six models, and worse than one without drift at 5 and 10 years. A trend over the last five years that then stops did better than freezing for cohorts. No published test of the five-year trend for the TFR or for birth rates by 5-year age group was found.

**Assuming a recovery has led to forecasts that are too high.** The UN model was 0.08 births per woman too high on average where the TFR started below 1.5, and 0.12 in the last five years of the test (Ciganda et al., p. 12). Norway's official projections were consistently too high after 2009 because they kept fertility near its latest level ([Statistics Norway's projections evaluated, 2022](https://journal.fi/fypr/article/view/109057)). This suggests freezing was also too high in the 2010s, and that model 4 would be higher still.

**Evidence for the 2010s is thin.** Ellison et al.'s preprint is the only comparison found with forecasts from 2010 and 2015. In four countries, models 1 and 2 did better than the parity model on some measures from 2005 or 2010 onwards (p. 15). No method handles a break in trend well: Bohk-Ewald et al. conclude that none "has found an effective remedy".

Consequently, the backtest here should report results separately for forecasts made before and after 2010, and by age at forecast. A single average over all years would mostly describe a period when rates in the 30s were rising.
