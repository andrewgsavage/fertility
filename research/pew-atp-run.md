# Childless adults unlikely to have children, from Pew's American Trends Panel

Steps for a person to run, following [restricted-data.md](restricted-data.md). **Agents: don't open the files, run the
script on them or read their folder.** Work only from the finished table once a person has put it in the repo.

It tests whether the jump in childless young women intending no children in the National Survey of Family Growth (NSFG)
in 2022–23 is real. The NSFG moved mostly to the web in that round. Pew's panel answered online before and after, so a
similar jump there couldn't come from a change to web interviews.

## 1. Files

On each page, choose Download Dataset, read the agreement and accept it if you agree. Unzip them under
`C:/Users/<you>/restricted/pew`. Subfolders are fine. Don't convert the `.sav` files: the script reads their value labels.

| Wave | Dates | Adults 18–49 without children |
|---|---|--:|
| [37](https://www.pewresearch.org/politics/dataset/american-trends-panel-wave-37/) | 30 July–12 August 2018 | not printed |
| [98](https://www.pewresearch.org/methods/dataset/american-trends-panel-wave-98/) | 18–24 October 2021 | 1,617 |
| [133](https://www.pewresearch.org/dataset/american-trends-panel-wave-133/) | 7–27 August 2023 | 1,916 |

[Wave 150](https://www.pewresearch.org/dataset/american-trends-panel-wave-150/) (15 July–4 August 2024) is optional. It is the
next yearly profile survey after Wave 133, but whether it asked the question isn't known. The script uses it if it did and
says so if not. No other wave is worth downloading:

- **Before August 2023:** Pew's 2023 topline gives only 2018 and 2021 as earlier dates.
- **Wave 147 (2024)** took only people who had already said they were unlikely to have children, so it can't give a share.
- **Wave 137 (October–November 2023)** asks non-parents whether they want children, a different question. The only later survey
  found asking it, Wave 160 (January 2025), isn't public.

## 2. Run

In an ordinary PowerShell window, not Claude's terminal panel, from the repo:

```powershell
pixi exec -s "python=3.13" -s "pandas<3" -s pyreadstat python analysis/SURVEYS/scripts/pew_unlikely_children.py C:/Users/<you>/restricted/pew
```

`pixi exec` makes a temporary environment, because the SPSS reader isn't in the repo's. The script writes
`checked/pew_unlikely_children.csv` in that folder. What it prints has no rows of data, so it can be pasted to an agent.

## 3. Check

- **There is a "used" line for 2018, 2021 and 2023**, and no SKIPPED or MISSING. The question may be absent from a public
  file, because the pages don't list the questions.
- **It says "Matches the published figures."** It compares each answer with the
  [2021](https://www.pewresearch.org/wp-content/uploads/2021/11/Fertility-topline_final.pdf) and
  [2023](https://www.pewresearch.org/wp-content/uploads/sites/20/2024/07/PST_2024.7.26_adults-without-children_W133_topline.pdf)
  toplines.
- **The table has percentages and rounded group sizes only.**

Then copy `pew_unlikely_children.csv` to `analysis/SURVEYS/intermediate/` and tell the agent.

## 4. Before using the numbers

- **Compare with** `research/data/survey_nsfg_intend_none_18_29.csv`. Childless people aged 18–29 not intending any children:

| NSFG | 2017–19 | 2022–23 | 2022–23 face to face | 2022–23 web |
|---|--:|--:|--:|--:|
| Women | 19.8% | 37.4% | 24.3% | 41.6% |
| Men | 16.8% | 28.7% | 22.0% | 31.4% |

- **Compare changes, not levels.** Pew asks how likely people are to have children, the NSFG whether they intend to.
- **How people answered in the NSFG wasn't random.** Interviewers followed up people who hadn't answered online.
- **Ages** are 18–29 and 30–49 only.
- **There is no 2022 wave**, so the timing of a change between 2021 and 2023 isn't known.
- **Panel changes:** Pew began recruiting by address instead of telephone in August 2018, so the 2018 wave has a
  differently recruited sample.
- **`se`** allows for unequal weights only. Some people are in more than one wave, which the errors ignore.
- **On a docs page**, cite "Pew Research Center's American Trends Panel" and include its disclaimer: "The opinions expressed
  herein, including any implications for policy, are those of the author and not of Pew Research Center."

**Run on the real files, 2026-12-31:** 2018 and 2021 only, both matching the published figures (37% and 44% unlikely at
18–49). The public files for Waves 133 and 150 don't have the question, by
name or by wording in the variable labels, so Pew can't test the 2022–23 jump unless it supplies 2023 by age and sex
(info@pewresearch.org).

Pew's published total for 2023 (47%) can't settle it. With the 2021 mix of ages and sexes, a rise among under-30s as large as
the NSFG's needs about 57% at 30–49, and no change among under-30s since 2021 needs about 70%, against 63% (standard error
2.4) in 2021.
