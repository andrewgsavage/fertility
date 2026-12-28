# Surveys of sex and partnerships by age

Where to look for sexual activity (ever had sex, age at first sex, frequency, number of partners,
sexlessness) and partnership (dating, cohabiting, married, living apart together) by age. A list
for agents starting a data search, not a source list: once a survey is used, add it to `sources/`
with the `add-source` skill and log the search with `log-search`.

Before searching any of these, run `pixi run searches-check <name>`.

**Search-checked** means some details (dates, sample size, ages) were seen in web-search summaries on
2026-11-29; the survey's own pages were not opened. Everything else, including "already in the repo"
(the folder exists; its sex or partnership variables were not checked), is from memory. Confirm waves,
ages and access before relying on them. **Agent-checked** details were corrected by the agents that
gathered data on 2026-11-29; what they tried is in `research/searches/survey-data-*.yaml` and the
extracts are `research/data/survey_*.csv`.

Access codes: **open** = free download or published tables; **reg** = free registration (UK Data
Service, ICPSR, IPUMS); **app** = research application or secure access; **report** = published
report tables only, no microdata found yet.

## United Kingdom

| Survey | Waves | Ages | Covers | Access |
|---|---|---|---|---|
| **Natsal** (National Survey of Sexual Attitudes and Lifestyles). Agent-checked. [natsal.ac.uk](https://www.natsal.ac.uk/) | Natsal-1 1990–91, Natsal-2 1999–2001, Natsal-3 2010–12, Natsal-COVID 2020–21, Natsal-4 Sep 2022–Apr 2024 (6,719 in the probability samples; ~19,000 includes a 12,268 non-probability panel) | Natsal-1 16–59; Natsal-2 16–44; Natsal-3 16–74; Natsal-4 16–59 | First sex, partners, frequency, sexlessness, cohabitation and marriage, contraception, sexual function, reproductive health (Natsal-3: infertility and help-seeking). No fertility-intention questions in Natsal-4 (technical report, table 3.1). Natsal-4 weights are calibrated to APS cohabiting status within sex (Natsal-3: age, sex and region only), so Natsal-4 couple shares are not an independent coupling series | app (all waves are Secure Access; Natsal-4 due early 2027). Natsal-4 results: [Clifton 2026, Lancet](https://doi.org/10.1016/S0140-6736(26)01766-6), four-wave values by age in its appendix. [Natsal-4 data collection overview](https://www.natsal.ac.uk/natsal/wp-content/uploads/2026/01/Natsal4_data_collection_overview.pdf), [access page](https://www.natsal.ac.uk/researchers/access-the-data/) |
| Understanding Society (UKHLS) and the BHPS before it | 1991– annually | 16+ | Partnership histories, cohabitation, marriage, living apart together. No sexual behaviour | reg (UK Data Service) |
| Millennium Cohort Study, age 17 sweep (2018–19); Next Steps (LSYPE) age 25 | single sweeps | 17; 25 | Ever had sex, age at first sex, partners | reg |
| ONS families and households (Labour Force Survey) | annual | 16+ | Living as a couple, by age band (16–29 is one band) | open. Already in the repo (`ONS/`, `ons-living-arrangements`) |

## United States

| Survey | Waves | Ages | Covers | Access |
|---|---|---|---|---|
| **NSFG** (National Survey of Family Growth), CDC/NCHS. [cdc.gov/nchs/nsfg](https://www.cdc.gov/nchs/nsfg/) | 1973, 1976, 1982, 1988, 1995, 2002, 2006–10, 2011–13, 2013–15, 2015–17, 2017–19, 2022–23 | Women 15–44 (men from 2002); 15–49 from 2015 | Age at first sex, ever had sex, partners in the past year and lifetime, cohabitation and marriage histories, pregnancy and birth histories, times had sex in the past 4 weeks (agent-checked) | open (public-use files and Key Statistics tables). Already cited via Bailey 2026 in `motherhood-after-childless-at-30` |
| **GSS** (General Social Survey), NORC | 1972–, sex questions from 1988 | 18+ | Frequency of sex in the past year (`sexfreq`, from 1989), partners (from 1988), marital status, living apart together (`posslqy`, half sample, 2012+). In 2012 people with no partner have no `sexfreq` | open. Already in the repo (`GSS/`) |
| NHSLS (National Health and Social Life Survey, Laumann) | 1992 | 18–59 | Frequency, partners, first sex. Not needed: one wave, before 2010, and GSS, NSFG and NHANES cover the same measures | reg (ICPSR) |
| NSSHB (National Survey of Sexual Health and Behavior), Indiana University | 2009, 2012–2016 rounds, 2018, 2022 (publications listed) | 14–94 | Behaviours in the past month and year | report; microdata on request |
| YRBSS (Youth Risk Behavior Survey), CDC | biennial since 1991 | high-school grades 9–12 | Ever had sex, sex before 13, partners, currently sexually active | open |
| NHANES sexual behaviour module | Public files 1999–2016; later and under-18 files at the NCHS Research Data Center | 20–59, 18+ from 2009 in the extract | Ever had sex, age at first sex, partners | open |
| Add Health | Waves I–V, 1994–2018 | cohort aged 12–18 in 1994 | Relationships, first sex, cohabitation, marriage | open public-use subset; reg/app for the full file |
| NLSY97 | annual or biennial since 1997 | cohort born 1980–84 | First sex, cohabitation and marriage histories | open (NLS Investigator) |
| HCMST (How Couples Meet and Stay Together) | 2009–2017 panel, 2017 new sample | 18+ | How partners met, partnered or single | open. Already in the repo (`HCMST/`) |
| CPS and ACS | annual | all | Living with a spouse or unmarried partner, single-year ages | open (IPUMS reg). Already in the repo (`CPS/`, `ACS/`) |
| NSHAP | 2005–06, 2010–11, 2015–16; a fourth round was planned for 2021–22 | Born 1920–47 (57–85 in 2005); born 1948–65 (50–67 in 2015) added in 2015–16 | Sexual activity of older adults. Not needed: nobody sampled was under 50 | reg (ICPSR) |

## Norway

| Survey | Waves | Ages | Covers | Access |
|---|---|---|---|---|
| **Seksualvaneundersøkelsen** (Norwegian sexual habits survey). Search-checked. 1987–2002 by the public health institute (Folkehelsa, now FHI), mailed to samples of 10,000; 2020 by the University of Oslo psychology department (Bente Træen), web panel, n = 4,160, 36% response. [UiO project page](https://www.sv.uio.no/psi/forskning/prosjekter/seksualvaneundersokelsen/index.html), [1987–2002 report](https://www.fhi.no/publ/eldre/rapport-fra-seksualvane-undersokels/) | 1987, 1992, 1997, 2002, 2020. A 2008 round had too low a response and was never analysed | 1987 and 1992: 18–60; 1997 and 2002: 18–49; 2020: 18–89 | Age at first sex, frequency of intercourse, contraception, partners | report (UiO topic pages such as [sexual activity](https://www.sv.uio.no/psi/forskning/prosjekter/seksualvaneundersokelsen/samleieaktivitet/index.html)); microdata not found yet |
| Ungdata | annual, municipal | 13–19 (school years 8 to upper secondary) | Ever had sex, in some years | report (ungdata.no) |
| Norwegian GGS (Barn og familie / Generations and Gender) | 2007–08, 2011–12, 2020– | 18–79 | Partnership histories, cohabitation, living apart together | reg (GGP). See GGS below |
| NorLAG (Life course, ageing and generation) | 2002–03, 2007–08, 2017 | 40–79 at start | Sexual activity of older adults, partnership | app (Sikt) |
| Statistics Norway (SSB) families and households | annual | all | Cohabiting and married, by age, from registers | open (SSB StatBank) |

A YouGov poll for Nytelse.no (reported April 2026) is commercial and not one of the above.

## Sweden

| Survey | Waves | Ages | Covers | Access |
|---|---|---|---|---|
| **SRHR** (Sexual and reproductive health and rights in Sweden), Folkhälsomyndigheten (Public Health Agency). Search-checked. [SRHR2017 report](https://www.fohm.se/publikationer-och-material/publikationsarkiv/s/sexual-and-reproductive-health-and-rights-in-sweden-2017/?pub=61789), [SRHR 2024 press release (June 2026)](https://via.tt.se/pressmeddelande/4415553/ny-rapport-utmaningar-kvarstar-for-den-sexuella-halsan-i-befolkningen?lang=sv) | 2017 (~14,500), 2024 (sample 60,000, ~16,000 answered, 26%) | 16–84 | Frequency, wanting more sex, satisfaction, partners, paid sex, violence, contraception | report; microdata by application to the agency (unverified) |
| Sex i Sverige (Lewin) | 1996 | 18–74 | Frequency, partners, first sex. Baseline for SRHR2017 comparisons | report |
| Liv & Hälsa ung; Skolbarns hälsovanor (Swedish HBSC) | regular school surveys | 13–18 | Ever had sex (some waves) | report |
| SCB households and families (register) | annual since 2011 | all | Cohabiting (sambo) and married, by age | open (SCB Statistical database) |

## Other countries

| Country | Survey | Waves | Ages | Covers | Access |
|---|---|---|---|---|---|
| France | **CSF** (Contexte des sexualités en France), Inserm and ANRS. Search-checked for 2023. [ANRS first results](https://anrs.fr/en/all-news/first-results-national-survey-contexts-of-sexualities-in-france-2023/), [report PDF](https://anrs.fr/wp-content/uploads/2024/11/rapp-csf-web.pdf) | ACSF 1992, CSF 2006, CSF 2023 (n = 31,518 including overseas, 21,259 mainland) | 15–89 in 2023; 18–69 in 1992 and 2006 (agent-checked) | First sex (median 18.2 women, 17.7 men in 2023), lifetime partners, frequency, contraception | report; earlier waves via Quetelet-Progedo (app, unverified) |
| Finland | FINSEX (Finnish sex surveys, Kontula) | 1971, 1992, 1999, 2007, 2015 | 18–54, 18–74, 18–81, 18–74, 18–79 (agent-checked) | Frequency, partners, first sex | report; 1971 and 1992 microdata by login (FSD1242, FSD1243) |
| Denmark | Project SEXUS (Frisch, Statens Serum Institut) | 2017–18; SEXUS-2 fieldwork 2026, no results | 15–89 | Frequency, sexlessness, partners, linked to registers | report |
| Germany | GeSiD (Gesundheit und Sexualität in Deutschland) | 2018–19 | 18–75 | Frequency, partners, first sex | report |
| Germany | pairfam / FReDA | pairfam 2008–2022, FReDA 2021– | cohorts from 15 | Relationship status and histories, frequency of sex (pairfam) | reg (GESIS) |
| Netherlands | Rutgers: *Seksuele gezondheid in Nederland*; *Seks onder je 25e* | several since 2005 | Monitor 18–80; *Seks onder je 25e* 12–24 to 2017, 13–24 in 2023 | First sex, frequency, partners | report |
| Ireland | ISSHR (Irish Study of Sexual Health and Relationships) | 2004–05 | 18–64 | First sex, partners, frequency | report; data via the Irish Social Science Data Archive (unverified) |
| Spain | Encuesta Nacional de Salud Sexual (CIS) | 2009 | 16+ | First sex, partners | report; microdata by form with personal details |
| Spain | ENSS 2025 (CIS 3515) | 2025 | 16+ (n = 9,009) | Never, frequency, partners, first sex | open microdata |
| Spain | Encuesta de Fecundidad (INE) | 1999, 2018 | 18–55 | Partnership histories, cohabitation | open |
| Australia | ASHR (Australian Study of Health and Relationships) | 2001–02, 2012–13, ASHR3 2023–24 | 16–69 | Frequency, partners, first sex | report; data on application |
| Canada | CCHS sexual health module | several cycles 2003– | 15–49 | First sex, partners, condom use | open PUMF (Statistics Canada) |
| Japan | **Japanese National Fertility Survey** (Shussei Dōkō Kihon Chōsa), IPSS | 1940– every ~5 years; 16th round 2021, 17th June 2025 | never-married 18–34 (18–54 in 2025); married women under 50 | Share of never-married with no sexual experience, having a partner, wanting to marry | open (e-Stat, rounds 11–16); ipss.go.jp refuses scripts |
| Japan | JFPA Survey on Sexual Attitudes (Japan Family Planning Association) | biennial 2002–2016 | 16–49 | Sexless marriages, frequency | report |
| China | Chinese Health and Family Life Survey (Pan Suiming) | 2000, 2006, 2010, 2015 | 18–61 | Frequency, partners | report |
| Hong Kong | Youth Sexuality Study (Family Planning Association of Hong Kong) | every 5 years since 1981 | school and 18–27 | Dating, first sex | report |

## Cross-national

| Survey | Countries | Ages | Covers | Access |
|---|---|---|---|---|
| GGS (Generations and Gender Survey) | ~20 European and other countries, rounds 2004–13 and 2020– | 18–79 (18–59 in GGS-II) | Partnership histories, cohabitation, living apart together | reg plus signed statement (ggp-i.org). `GGS/` holds figures from papers, not microdata |
| DHS and MICS | low and middle-income countries | 15–49 | Age at first sex, recent sexual activity, union status | DHS aggregates: open API; MICS site refuses scripts |
| HBSC (Health Behaviour in School-aged Children) | ~45 countries, every 4 years | 15 | Ever had sex, contraception at last sex | open (portal: 2014, 2018, 2022; earlier waves in WHO reports) |
| ESS (European Social Survey) | ~30 European countries, biennial | 15+ | Partner in household, marital status; family module in rounds 3 and 9 | open |
| ISSP Family and Changing Gender Roles | 1988, 1994, 2002, 2012, 2022 | 18+ | Partnership status, attitudes | open (GESIS) |
| UN World Marriage Data; ILOSTAT marital status | many | 5- or 10-year bands | Union status only | open. Already in the repo; see `coupling-by-narrow-age` for their coding problems |

## Surveys the gathering agents found missing

Reported by agents, not rechecked. Details are in the matching `survey-data-*.yaml` log.

- **UK and Ireland:** Health Survey for England 2010, ICCP 2003 and 2010, Growing Up in Ireland.
- **Nordics:** UngKAB (2009, 2015, 2023), Kouluterveyskysely (Finland), Norwegian couples 2006,
  SSB table 06831, Iceland register table MAN07209.
- **Continental Europe:** BZgA/BIÖG Jugendsexualität (14–25, since 1980), CBS Gezondheidsenquête and
  Leefstijlmonitor, Swiss EFG, Sciensano HIS (Belgium), CZECHSEX.
- **Asia-Pacific and Canada:** KIHASA and the Korean youth risk survey, FPAHK KAP, Taiwan HPA, NZHS
  2014/15, Youth2000, NInJaS (Japan), CSRHS 2024 (Canada).
- **Cross-national:** GSHS (13–17), CDC Reproductive Health Surveys, ECDC's 2025 mapping of 35 surveys.
