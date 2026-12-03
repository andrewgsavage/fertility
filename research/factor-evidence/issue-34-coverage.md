*AI-generated, not reviewed.*

# Coverage gaps from issue #34, December 2026

Issue #34 listed papers the OpenAlex keyword searches missed, abstracts that came back empty or truncated, and searches lost to HTTP 429/503. This note records what was done about each. The findings themselves are in the `sources/` entries named below; the tables in the other files here are the original abstract-only review and are left as they were, except for the rows this note corrects.

## Named papers

| Paper | Source id | Read from | Result |
|---|---|---|---|
| Dettling & Kearney 2014 | `dettling-2014-house-prices` | full text (NBER) | US metro areas 1990–2006: USD 10,000 higher prices raise births 5% among owners and lower them 2.4% among non-owners, net +0.8%. First, second and higher births respond alike. |
| Lovenheim & Mumford 2013 | `lovenheim-2013-family-wealth` | abstract (RePEc) | US PSID: USD 100,000 more housing wealth raises owners' chance of a birth by 16–18%; no effect for renters. |
| Black, Kolesnikova, Sanders & Taylor 2013 | `black-2013-children-normal` | abstract (PMC) | An income study, not housing wealth: men's income raises completed fertility in the 1990 US Census and the 1970s Appalachian coal boom raised births. No other "Black et al." housing-wealth paper was found; the issue appears to mean this one. |
| Milligan 2005 | `milligan-2005-subsidizing-stork` | full text (NBER) | Quebec's 1988–1997 birth allowance raised fertility 12% on average and 25% for full-benefit families. Third+ births rose most (the benefit was largest there), but first and second births rose too. |
| González 2013 | `gonzalez-2013-universal-child` | abstract (AEA) | Spain's 2007 universal birth payment raised fertility, partly through fewer abortions. Size not read: the paper is paywalled and the UPF working paper did not load. |
| Goldin & Katz 2002 | `goldin-2002-power-pill` | full text (NBER WP 7527) | Pill access for young single women from the late 1960s helped push US college graduates' marriage before 23 from about 50% to 30%. Marriage, not births. |
| Nickerson & Solomon 2024 | `nickerson-2024-car-seats` | abstract (RePEc) | US car-seat mandates lower the annual birth probability of women with two young children by 0.73 points, for third births only: about 8,000 fewer births in 2017 and 145,000 since 1980. |

## Empty or truncated abstracts

| Paper | Status |
|---|---|
| Ananat et al. 2007 | Already re-read from full text in `fulltext-recheck.md`. |
| Bokun 2024 | Already re-read from full text in `fulltext-recheck.md`. |
| Fernández et al. 2023 | Already re-read from full text in `fulltext-recheck.md`. |
| Kornstad & Rønsen 2017 | Abstract read on PMC. Norwegian registers, women born 1955–74: women's wages lower the first-birth hazard over most of the wage range and raise second and third birth hazards. Timing only; the authors do not conclude on completed fertility. |
| Mörk, Sjögren & Svaleryd 2011 | Unreachable: Springer redirects to a login, SSRN returns 403, the IFAU and IZA working-paper links tried were dead or a different paper. Its result is recorded as Pronzato 2017 summarises it: a 10,000 euro cut in future childcare costs raised fertility about 10%. Parity split unread. |

## Searches lost to rate limits

- **Political divide.** Already re-run on 2026-12-01 by web search and Crossref (OpenAlex still returned 429); see `research/searches/political-divide-effect-on-partnership-and-births.yaml` and the factor page. No study tests the male–female political gap against coupling or births.
- **Pensions.** Re-run on Crossref and Semantic Scholar with backoff; see `research/searches/pensions-and-fertility.yaml`. Semantic Scholar still returned 429 on every query; Crossref and OpenAlex (whose 429s had cleared) found Danzer & Zyska 2023 (`danzer-2023-pensions-fertility`): Brazil's rural pension expansion cut childbearing 8% in the short run and completed fertility by 1.3 children, most at higher parities and older ages. Fenge & Scheubel 2017 (`fenge-2017-pensions-fertility`, full text), whose abstract was empty in the first review: Bismarck's 1891 pension lowered marital fertility across Imperial German provinces.
- **Named-paper lookups** are logged in `research/searches/factor-evidence-named-papers.yaml`.

## Verdicts changed

- **Car-seat rules × PPR 1→2:** ✓ → ✗. Nickerson & Solomon find the mandates affect third births only, so they do not deter a second child. The Second+ ✓ is now supported rather than untested, and the graph link from car-seat rules to the cost of raising children is now `supported`. The size is small against the decline: 8,000 births in 2017 is about 0.2% of US births.

No other mark changes:

- **House prices and home ownership:** Dettling & Kearney support the first-birth ✓ where people do not yet own, which is most women under 30; owners respond the other way, and Lovenheim & Mumford find only the owner side. Second and higher births respond like first births in both directions, so PPR 1→2 and Second+ stay `?`.
- **Child benefits and tax credits:** Milligan and González support the ✓ on PPR 1→2 and Second+. Milligan's first births rose too, but no study splits them by age, so the under-25 `?` stays.
- **Income level:** Black et al. and Kornstad & Rønsen find income raising second and later births, against the cost-of-time mechanism, while Kornstad & Rønsen support it for first births. The later-birth cells were already `?`.
- **Childcare costs:** Mörk et al. support the ✓ marks, as the earlier review assumed.
- **Pensions and welfare state:** Danzer & Zyska and Fenge & Scheubel support the ✓ on PPR 1→2 and Second+, as Rossi & Godard did, but all three are in high- or middle-fertility settings, so they say little about the decline since 2010.
- **Contraception:** Goldin & Katz show the pill delayed marriage among US college graduates in the 1970s, which argues against the Single → couple ✗ for that era only; it says nothing about cohabitation or the 2010s, so the ✗ stays.
