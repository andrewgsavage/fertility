# Tables from Understanding Society, Wealth and Assets, and the Time Use Surveys

Steps for a person to run, following [restricted-data.md](restricted-data.md). **Agents: don't open the files, run the
scripts on them or read their folder.** Work only from the finished tables once a person has put them in the repo.

One command makes three tables, by sex and five-year age band from 16 to 44. The breakdowns of yearly chances use ten-year bands
(20–29 and 30–39), because few people in a five-year band have any given change.

| Survey | Study | Table | What it adds |
|---|---|---|---|
| Understanding Society, with the British Household Panel Survey | [6614](https://datacatalogue.ukdataservice.ac.uk/studies/study/6614) | `ukhls_transitions.csv` | Yearly chance of moving in with a partner, separating, and a childless couple having a first child, by own earnings and housing. Share of childless people who expect a child, and who are unsure, by whether they answered online |
| Wealth and Assets Survey | [7215](https://datacatalogue.ukdataservice.ac.uk/studies/study/7215) | `was_coupling_by_wealth.csv` | Share with a partner and with a dependent child, by own wealth. Property, savings and debts by whether living with a partner |
| Time Use Surveys, 2000–01 and 2014–15 | [4504](https://datacatalogue.ukdataservice.ac.uk/studies/study/4504), [8128](https://datacatalogue.ukdataservice.ac.uk/studies/study/8128) | `time_use_company.csv` | Time alone, with people from outside the household and with a partner |

**Not processed: the General Household Survey, 2000–2006** (4518, 4646, 4981, 5150, 5346, 5640, 5804). It ends before
2010, the Labour Force Survey already covers coupling for those years, and no openly published code or guide naming its
variables was found.

## 1. Run

In an ordinary PowerShell window, not Claude's terminal panel, from the repo:

```powershell
pixi run python analysis/UKDS/scripts/run_ukds.py C:/Users/<you>/restricted/ukds
```

Each study should be unzipped in a folder named by its number. A study that fails doesn't stop the others. The output has no
file names or rows of data, so it can be pasted to an agent.

## 2. Check

- **Lines with FAILED, SKIPPED, MISSING, CHECK or NO WEIGHT:** paste the output to the agent.
- **The tables in `checked/`** have averages, percentages and rounded group sizes only, with small cells blank.

Then copy the three files to `analysis/UKDS/intermediate/` and tell the agent.

## 3. Before using the numbers

- **Second run, 2026-12-31:** added the parts below. Every earlier figure came out the same.
  - **Expecting a child by interview mode:** `breakdown` is `mode` (Online, With an interviewer). `unsure_child` is the share who didn't know or
    refused. `asked_next` follows the same people: `wants_child` when asked by an interviewer, and `wants_child_next` the next time, for those
    who had moved online and those who hadn't. If the fall comes from the move online, it is much larger among those who moved.
    INDMODE's codes are found by the words in their labels, because no public guide gives them. The survey says some telephone
    interviews in 2020–21 are marked as face to face, so the two are one group. People chose or were given their mode, so
    the groups differ in more than how they were asked. Result: in their 20s the share fell 12 to 15 points more among those who moved online. By
    2021–2025 over 90% answered online, so there is no interviewer figure to compare.
  - **Time with a partner:** only for couples with nobody else aged 15 or over at home (`Partner, no other adults`). The 2000 diary has one column for
    all household members of that age, so it can't tell a partner from another adult. `has_partner` is the share living with a partner.
    Relationship codes are from [public code](https://github.com/emilyfu1/thesis) that uses both surveys.
  - **Property, savings and debts:** `owns_property` is having any net property wealth, which includes second homes. `savings` and `debts` are medians in
    the pounds of each round, so adjust them for prices. Debts leave out mortgages and include student loans. Each person's own share is used.
    Property and savings net of debts start in 2010–2012.
- **First run on the real files, 2026-12-31:** Understanding Society was read for every year from 1991 to 2024. Round 6 of Wealth and
  Assets and the 2014–15 time use survey were missed, and half the Understanding Society figures were blank. The scripts were changed
  for all three, so tables from that run shouldn't be used.
- **Second run, 2026-12-31:** everything was read, but two measures were wrong and have since been changed. The share expecting a child was
  97–99% because "no" is code 3, not 2, and the share with a partner in Wealth and Assets fell and rose by over 10 points between
  rounds because it rested on the partner's person number. It now uses DVMrDF.
- **Third run, 2026-12-31:** the corrected tables, now in `analysis/UKDS/intermediate/`. The share with a partner in Wealth and Assets no longer
  jumps between rounds, but drifts from level with the Labour Force Survey in 2010–2012 to about 5 points below it from 2018, so compare
  wealth groups with each other, not the level over time.
- **Expecting a child** falls steeply among childless people, such as from 87% to 61% of women aged 25–29 between 2009–2011 and 2021–2025,
  with nearly all of the fall after 2012–2014. Don't treat this as a trend yet. Understanding Society moved from face-to-face interviews to mostly online
  answers in between, people who don't know are left out, and in Next Steps only about 12% of childless 32-year-olds in England said they
  don't intend to have children ([Resolution Foundation](https://www.resolutionfoundation.org/app/uploads/2026/03/Bye-bye-baby.pdf), figure 11).
  Splitting the answers by interview mode would test it.
- **Coupling falls far too much in Understanding Society.** The share with a partner matches the Labour Force Survey in 2009–2011, but is
  10 to 18 points lower for most ages from 25 to 39 by 2021–2025. The yearly chances of moving in and separating in 2021–2025 would
  leave about 34% of women coupled at 27, against 58% in the Labour Force Survey. The cause isn't known, though people who move in with a
  partner may be more likely to leave the panel. Don't use its trend in coupling, moving in or separating.
- **Having a child** in Wealth and Assets follows the Labour Force Survey within a few points, apart from ages 30–34.
- **Personal wealth** is missing in rounds 1 and 2 (2006–2010), so that breakdown starts in 2010–2012.
- **Variables and codes** come from public code that uses the data:
  [CPF-Code](https://github.com/cpfdata/CPF-Code), [SimPaths](https://github.com/simpaths/SimPaths),
  [relationship-life-course](https://github.com/kimmcerlean/relationship-life-course),
  [was-pension-wealth](https://github.com/laurenceob/was-pension-wealth), and the Centre for Time Use Research's
  [readme for the 2000 survey](https://www.timeuse.org/sites/default/files/mtus/study/2990/readme_uk2000.doc).
- **Assumed, not confirmed in a source:** in Understanding Society, that tenure codes 3–4 are social and 5–7 private renting (the code
  read only groups 3–7 as rented). The codes for expecting a child are from its Innovation Panel (1 yes, 2 pregnant, 3 no), seen in a
  search result for its [variable page](https://www.understandingsociety.ac.uk/?p=216542). In Wealth and Assets, that 1 and 2 are yes
  and no to having a dependent child.
- **Yearly chances** cover people interviewed in both years. People who separate or move are more likely to drop out, so
  separations are understated. The weights are for one year, and don't correct for this.
- **First child** means having no child under 16 of one's own at home in one year and at least one in the next.
- **The British Household Panel Survey and Understanding Society** have different samples, so compare trends across 2008–2009 with care.
- **Wealth** is measured after people couple up, and couples share homes, so it can't be read as a cause of coupling.
- **Time use:** in 2000 people weren't asked who they were with while asleep, at work or studying, so that time is left out of both years.
- **`n`** counts people. **`se`** allows for weights and for people counted more than once, but not for the clustered samples, so it is
  slightly too small.
