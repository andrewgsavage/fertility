This repo researches the general decline in fertility worldwide since 2010. Pay particular attention to ages 20–40. Include teenagers where their trends differ from those at 20–25, or where the topic is of interest in its own right.

Measure changes from 2010, but keep earlier years in charts and tables for context, starting at 2000 where the data goes back further.

Run arrows and other start-to-end trend marks (slopes, dumbbells) from 2010 to the latest year, or from the first year after 2010 if there is no 2010 value. Draw earlier years as a separate, lighter segment with no arrowhead, and leave them out of the trend's fit. `common/trend_arrows.py` does this by default. Charts meant to show a long-term trend can start earlier, such as the marriage age chart on `docs/detail/union-to-first-birth.md`; say so in the title or note.

Before searching the web, a statistics portal or the literature for data or papers, check the search log: `pixi run searches-check <term>` (a factor tag, country code, dataset code or publisher). Don't repeat an attempt it records as `lacks-it` or `unreliable`; retry a `blocked` one only by the route in its `retry`. After searching, record every place tried, including failures, with the `log-search` skill.

When searching for evidence on a factor, split its mechanism into steps and search each one separately, without fertility terms for the early steps. "Screen time displaces in-person socialising, so young adults meet fewer partners" needs a search for phones and time with friends, one for time with friends and partnering, and one for phones and births. Searching only for the factor and births missed Twenge, Spitzberg and Campbell 2019, the best-known paper on the first step. For each step, look at the most cited papers, and follow the citations of the best match both ways (what it cites, what cites it). Before recording "no evidence" or `nothing-found`, try at least two other wordings, including the terms the field itself uses, and list the wordings tried. A failed request or irrelevant results are not evidence of absence.

In replies to the user, link docs pages and charts by their hosted HTML address, never by the `.md` file: `http://127.0.0.1:<port>/detail/in-person-socialising.html#<heading>`, using the port `pixi run docs-host` prints. Start it if it isn't running, and check that the page loads and shows the change before linking it. Files with no hosted page, such as scripts and this one, are named without a link.

Put each docs page in the section whose question it answers:

- `docs/background/`: what happened. The overall argument, drawing on Detail.
- `docs/factors/`: why it might have happened. One page per row of the table in `docs/factors/index.md`: the mechanism, which outcomes it should affect, whether the evidence supports it, and links to Detail. A chart belongs here only if it tests the factor's link to coupling or births.
- `docs/detail/`: the data available on each topic and the trends it shows. Leave what caused a trend, and what it means for births, to Factors: no "What this shows", "Did phones cause it?" or similar sections. Titles and headings name the data ("Teenagers, United States"), not a question or conclusion. Pages sit directly in `docs/detail/`; each topic's `index.md` lists them, and a page can be listed under two or more topics. Studies without data to chart go in Research.
- `docs/research/`: unfinished work. Move a page to Detail once it has findings.

Before adding a Detail page, check whether an existing one covers the same data, and add a section there instead. When moving or renaming a page, add its old name to `docs/_ext/redirects.yaml`.

When an agent writes a new docs page (`docs/**/*.md`), put this warning directly under the page title:

````
```{warning}
This page was written by AI and has not been fully reviewed. Check figures and claims against the linked sources.
```
````

Don't add it to section index pages, and don't remove an existing warning; only the user decides when a page has been reviewed.

Don't write a caption or description for a chart: no sentence restating what it plots ("Abortions per 100 births, by age"), what the marks are ("Each dot is a country"), or how to use its controls ("Drag the slider", "Use the dropdown", "Hover for values"). The chart's title, axes and legend already say this. Prose next to a chart states findings (on Detail pages, only those the chart doesn't show); coverage and comparability caveats go in its `{note}`.

Cite a chart's or table's data sources in a `{note}` block directly below it: dataset or publication name linked to its URL, then coverage and method caveats, in terse factual sentences. Keep body prose for findings, and link a source inline in prose only where the sentence quotes or discusses that source.

````
```{note}
Eurostat [household composition table](https://ec.europa.eu/eurostat/databrowser/view/lfst_hhindws/default/table) (EU Labour Force Survey), 2006–2024. EU-LFS household data has a methodology break in 2021.
```
````

Put a chart, its data table and its `{note}` in one `tab-set`: a tab per chart, then a `Data` tab with the table(s) and a `Notes` tab with the `{note}`. Leave out `Data` when there's no table. If the chart has variants (by age, ratio vs level), give each its own tab and put all their tables in the one `Data` tab, under a bold label per variant. Findings prose goes outside the tab-set, except findings about one variant, which stay in that variant's tab. Coverage caveats go in the `{note}`, not the chart tab. A table with no chart stays in the body with its `{note}` directly below it, except on Detail pages, where it goes in a tab-set of its own with a `Data` and a `Notes` tab.

`````
::::{tab-set}

:::{tab-item} Chart
```{raw} html
<iframe src="../_static/eurostat/abortion_by_age.html" ...></iframe>
```
:::

:::{tab-item} Data
| Country | 2013 | Latest |
|---|--:|--:|
| Spain | 22 | 41 (2024) |
:::

:::{tab-item} Notes
```{note}
Eurostat [demo_fabort](https://ec.europa.eu/eurostat/databrowser/view/demo_fabort/default/table), 2007–2024. ...
```
:::

::::
`````

When a source has a problem that could mislead the reader, put a `{warning}` directly above the tab-set, not inside a tab or only in the `{note}`. This applies when a source:

- was run or paid for by a group with an interest in the result, such as a campaign group or a company selling the product
- leaves out many of the people the finding is about, such as an online panel, an opt-in poll, or only people aged 30 and over
- rests a figure used in the prose or at the end of a line on about 100 people or fewer

Name the source, the problem and which way it probably moves the figures, in one to three sentences, and keep the sample details in the `{note}`. If a better source covers the same country, use it in the main chart and give the weaker one its own tab. Example: the Marriage Foundation poll on `docs/detail/how-couples-meet.md`.

When data covers several years, the default chart (the first tab) should usually have year on the x axis, with a line per group (income band, education, age), so the trend can be read along each line. If the source's own chart, or one already on a page you are editing, has the groups on the x axis and a line per year, add a version by year as the first tab and keep the original in a later one. Use another x axis first only when the shape across it is the finding, such as birth rates by single year of age. If the chart by year has only a few years, say in the `{note}` which years they are and that the timing of changes between them isn't known.

When a chart compares rates or averages between groups of any kind (education, income, employment, partnership, housing, number of children, migrant background, region), also show each group's share of the whole over time where the data allows, in its own tab after the main chart, with its figures in the `Data` tab. The whole is whatever the rate is out of: people, women, couples, mothers or births. This shows whether a trend comes from the groups changing size or from the rates within them. If the groups are equal by definition, such as wealth thirds, say so in the `{note}` instead of adding a flat chart. If a group's share changes noticeably, warn the reader that part of its trend can come from a change in who is in it, with the size of the change: in a `{warning}` above the charts where it could alter the conclusion, otherwise in the `{note}`. Age, sex, year and country don't need it unless the mix is part of the argument.

Weight survey estimates with the weight the provider recommends for that question and period, including the shares in group-size charts. Use unweighted counts for `n` and minimum group sizes. Allow for the weights in confidence intervals. If only unweighted figures exist, say so in the `{note}`. For averages across countries, say whether countries count equally or by population.

Order income, earnings and wealth groups from lowest to highest, with people who have none (no earnings, not in work) before the lowest: left to right in panels, legends, x axes and table columns, and top to bottom in vertical legends and table rows.

On a line chart over time (survey year or birth year), draw a smoothed trend line with the actual values as faint dots in the same colour, instead of joining the points, in either of these cases.

With 20 or more yearly values in at least half the chart's series, smooth whenever the values come from a sample survey, without testing the noise.

With fewer values, smooth when all of these hold:

- The values are noisy estimates: they come from a sample survey, or from counts small enough to jump around by chance.
- The series has at least 8 points, 1 or 2 years apart. With fewer, join the points with markers and show 95% intervals if there are standard errors.
- The zigzag is large next to the trend: the root mean square of the second differences divided by √6 (the typical noise in one value) is at least a tenth of the series' range, in at least half the chart's series. Time-use and socialising surveys mostly score 0.1–0.3; birth rates and ages from registers mostly score under 0.1.
- The noise is visible: the same figure is at least 2% of the height of the panel's y axis, in the same series that pass the zigzag test. A nearly flat line on a wide axis can pass the zigzag test with wiggles too small to see.

This is only for time series. Don't smooth lines across age, income or any other x axis under this rule, however many points they have.

Decide once per chart and treat every series and panel the same way. Don't smooth where the yearly movement is the finding (a policy, a recession, Covid, heaping), or where the values are already smoothed or pooled over years.

Use `trend_traces` in `common/smooth.py` (`log=True` on a log axis), and, for charts with fewer points, `noise_ratio` there for the zigzag test and, with `span` set to the height of the y axis, the visibility test. It is a local linear fit (tricube weights reaching zero 4 survey intervals either side, so 4 years for an annual survey), not a moving average, which flattens the ends. It smooths across missing years, and splits only at a gap longer than that reach. Don't smooth across a large change in the dataset, such as a different survey, a redesigned sample or a new question or definition: pass the first year after it as `breaks`, which fits each side separately and joins the points on a side with fewer than 5. A move from in-person to telephone or internet interviews can be smoothed across for now, but mark it with a labelled dotted line, using `mark_change` in the same file, and give the dates in the `{note}`. Say in the `{note}` that the line is smoothed and how. Take figures in prose and tables from the actual values, or from pooled years, not the line. Don't date a turning point from the line alone, because smoothing moves and rounds off turns: check it against the dots.

When a chart draws x and y on the same scale (`equal=True` in `common/trend_arrows.py`, or `scaleanchor`), give both axes the same gridlines: the same `dtick` and `tick0` on x and y, and on every panel of a grid, so gridlines form squares.

On panels with a log y axis, give every panel the same span of log units (the same ratio from bottom to top) at the same panel height, so the same percentage change has the same gradient everywhere. Plotly's autorange gives each panel its own span, which makes gradients misleading across panels: in the log tab of `births_by_union_young_log.html` on `docs/background/coupling.md`, births per woman in a couple ran over about a doubling and births per woman not in a couple over about a fivefold range, so with each panel autoranged the same percentage fall looked about twice as steep in the first. Centre each panel's range on its data and set the half-span to the largest panel's. Give the panels the same gridline spacing too, such as one line per doubling (`tick0=1, dtick=math.log10(2)`: 10, 20, 40, 80...), not Plotly's default ticks, which fall at different round numbers in each panel and make equal spans look unequal.

On panels with a linear y axis in the same unit, give every panel the same limits by default, starting at 0 for shares and amounts, so the same change has the same gradient everywhere. Add a switch to separate limits for each panel with `y_limits_switch` in `common/plotting.py`, which opens on the shared ones. If one panel's values are too different to share them, open on separate limits (`shared=False`) and say so in the `{note}`.

Label contour lines consistently: the same levels labelled on every panel (all, or every other one), each once, at the same place on each line (such as its end), in the same font and colour, with none missing or clipped. Plotly's `showlabels` places labels differently from line to line and drops or cuts some, so add the labels as annotations instead. To break the line under each label, as `showlabels` does, trace the lines with `contourpy` and draw them as Scatter traces with a gap (`_cut_for_label` in `analysis/NSO/scripts/coupling_mothers_lexis.py`).

Pages in `docs/country-data/` fill themselves: ` ```{country-data} ITA ` pulls in every chart, table row and note in the docs that covers the country, so a new chart needs no edit there. Name countries in full in trace, panel, menu or row labels so `common/country_views.py` can find them. Only the findings and the national statistics files (`analysis/NSO/outputs/countries/`) are written per country, as `research/country-page-brief.md` describes.

Reach raw downloads through `common.paths.data_dir("<folder>")`, never `REPO / "data" / "<folder>"`. It points at the main checkout's `data/<folder>/`, which every worktree shares, so a file downloaded once is there for all of them.

`data/` is on a small SSD. Once a large download has been used and its outputs are made, suggest moving it to the HDD with `pixi run archive-data <folder>` (`pixi run archive-data` lists sizes). It leaves a link, so paths stay the same: never write `G:/fertility_data` in a script, and don't delete a linked folder in `data/`, which can delete the archived files. Don't archive a folder another session is using.

Survey files from the UK Data Service and ICPSR can't be given to AI tools. Never open them, list their folder or run a script on them, including their codebooks. A person runs the script and gives you the finished table: follow `research/restricted-data.md`, and check a new provider's terms there before planning to use its microdata.

Before committing, run `pixi run check` and fix what it reports. It tests the rules above that a script can (chart files exist, every page is in a toctree, AI warning on new pages, charts and notes in tab-sets, warnings above tab-sets, no script names or chart descriptions in notes, `data_dir()`) on pages changed on the branch, so editing an older page means bringing it up to these rules. `pixi run check --all` lists every page that breaks them.

## Writing style

Applies to all text an agent writes or edits in `docs/`, including text already there that was written by AI.

Write findings as an argument, not an inventory of results. Models, written by the user: `docs/hfd/first-vs-second-birth.md`, the intro of `docs/hfd/smaller-families.md`, `docs/background/conditional-birth-rates.md`, `docs/background/explaining-the-2010s-drop.md`, and the tempo, quantum and trends sections of `docs/background/education-age-curves.md`. Reread one before writing. Copy their structure and voice, not typos, comma splices, first-person opinions or unsupported claims.

### Voice

The models read like someone explaining a chart to a colleague. Each paragraph goes: the trend, what it means or why it happens, what follows from it.

> The conditional first birth ASFRs have declined for women below 35 in the countries that have seen large fertility declines since the 2010s. The drop is strongest in younger women and reduces with age. By age 35–39 first birth rates are close to their 2009–11 values in most countries.

- Make the subject the people, rate or trend, and say what it did: "fertility rates have fallen most at lower ages", "women are becoming mothers later". Don't make evidence, links or findings act: "the timing counts against it", "the gain did not hold", "the ratio carries the fall".
- Say "trend", "decline", "rates" and "in percentage terms" plainly, and repeat the same word for the same thing. Don't swap in synonyms or figures of speech ("an obvious suspect", "the weak part", "the chain bends").
- Connect sentences by starting the next with "This" and a verb ("This suggests", "This lowers", "This is seen in"), or with "However", "In contrast", "Consequently", "It follows that". Don't leave the reader to work out how two clipped sentences relate.
- Say what a statistic means in terms of women, couples or births before drawing on it: "gives the probability that a woman will give birth to her next child in a given year".
- State a conclusion directly when the data supports it: "Second birth rates have remained stable, so the factors causing the decline must affect first births". Give one qualifier, not several.
- Don't define a finding by what it isn't. Cut "not X" and "rather than X" tails unless a reader would otherwise believe X. Cut sentences saying what a result doesn't show, unless it changes the conclusion.
- Don't set up a point with a colon, or announce it ("The evidence is mixed", "Two things changed"). Say it.
- Lead with the finding, then name the study if it matters who found it. Don't summarise studies one after another.
- Link another page once, where the reader needs it. Don't end paragraphs with "(see X)".

Before: "The age pattern also counts against infertility as a main cause, although Macron named it as one. Between 2010 and 2024 the birth rate fell by over a third at 20–24 and by about a third at 25–29, but rose slightly at 35–44, where infertility matters most."

After: "Macron named infertility as a main cause of the decline. However, birth rates have fallen by about a third among women in their 20s and risen slightly at 35–44, where infertility is most common. This suggests infertility explains little of the decline."

When revising existing text for style, cut, reorder and reword, but don't add claims, and don't change a figure, qualifier or source without checking it again.

### Content

- Open with the general trend or the question, in one to three sentences. No "Part of X" line, list of related pages, or scope and comparability caveats first.
- Describe patterns across age, education, cohort or groups of countries. Don't go through countries one by one; the chart and Data tab do that.
- Cover exceptions with accurate qualifiers ("almost all", "generally", "mostly"). Name one only if it has its own explanation or changes the conclusion. If several countries differ in the same way, describe them as a second group with its own trend.
- Keep a qualifier to a word or two ("around", "most", "generally"). Don't add which countries or data a claim covers when the chart or note shows it: "around half of couples", not "about half of couples in most countries with data". Spell out the scope only if a reader would otherwise draw the wrong conclusion.
- Use a number only when its size matters to the argument: usually none or one per sentence, rounded. Put intervals, robustness checks and other variants in the Data or Notes tab, but say in the prose if one undermines the finding.
- Follow each trend with why it happens or what it implies, when the data or a cited source supports it. Use plain connectives (because, so, consequently, however). Say "suggests" or "appears" for inference.
- If a reader needs a measure explained, say in a sentence what it means, and why it is used over the usual one. A worked example is fine. Put formulas and construction in the note.
- When discussing a report or expert claim, quote it, test it against the data, and say plainly whether it holds. Check whether the result comes from the choice of measure, age band, axis or base.
- Outside Detail, end a section with what the evidence means for the fertility decline, if it supports a conclusion. One sentence is enough; don't end on a list of what the data can't show or suggested next steps.
- Use plain paragraphs, or a short list of parallel trends. Don't start every paragraph or bullet with a bold claim; keep bold for the main conclusion. Avoid semicolon chains and strings of parenthesised figures.
- Be brief: for a typical chart, two to five sentences or three to five bullets (less on Detail pages, below). Leave out findings that don't change the reader's understanding.
- On Detail pages (`docs/detail/`), write no prose that a reader could get from looking at the chart: no trends, rankings, gaps or figures it already shows. Most sections need only a heading and the tab-set. Add a sentence or two only for something the chart can't show, such as a trend that comes from a change in who is in the group, or a result from a calculation. Leave what it implies about causes or births to Factors. Move method details, secondary figures and robustness checks to the Data or Notes tab. Keep warnings to what the reader must know to avoid being misled. Example: `docs/detail/birth-rates-by-us-group.md`.
- Before writing what a source says, quoted or paraphrased, reread the passage in the source itself (page, PDF or transcript), not your notes, a summary, a search snippet or a subagent's report. Keep its subject and scope: "dating is the most cited reason short men are unhappy with their height" is not "dating apps are the main reason for surgery". If the source gives no evidence for the claim, say so on the page. If you can't open the source, say in the `{note}` that it was read second-hand and where.
- Check every general claim against all the data before writing it. If it fails, change the qualifier instead of adding a list of exceptions.
- When adding a country to a page, update the general statement if needed; don't append a paragraph about that country.
