# Survey files that AI tools may not read

How to use survey data whose licence keeps the files from AI tools. A person downloads the files and runs a script
an agent wrote without seeing them. The agent then works from the finished table.

| Provider | Studies here | Run instructions |
|---|---|---|
| UK Data Service (UK) | Labour Force Survey household files | [lfs-household-run.md](lfs-household-run.md) |
| UK Data Service (UK) | Households Below Average Income | [hbai-run.md](hbai-run.md) |
| UK Data Service (UK) | Understanding Society, Wealth and Assets, Time Use Surveys | [ukds-run.md](ukds-run.md) |
| ICPSR (US) | Monitoring the Future | [mtf-icpsr-run.md](mtf-icpsr-run.md) |
| Pew Research Center (US) | American Trends Panel | [pew-atp-run.md](pew-atp-run.md) |

## Who does what

| | Agent | Person |
|---|---|---|
| Account, terms, project description | Never | Yes |
| Clicking download on the provider's site | Only when asked, with [this prompt](ukds-download-prompt.md) (UK Data Service). Files go straight to disk, unopened | Yes, or asks an agent |
| Survey files, and any printout of rows or values from them | Never | Yes |
| Questionnaires and codebooks | Only copies the survey's producer publishes openly | Yes |
| Script | Writes it, tests it on made-up data | Runs it |
| Finished table in `checked/` | After the person has looked at it and copied it to the repo | Looks at it first |
| Charts, prose, citation | Yes | Reviews |

**Agents: don't open the files, list or search their folder, run a script on them, or read the terminal it ran in.**
This holds even if asked in passing: point to this page. Made-up test data must come from the published guide, not
from the real files, because the UK licence treats synthetic copies as the data.

## Steps

1. **Agent: read the terms** at the provider's site, add a row to the table below, and log it with `log-search`.
   Terms change, so reread them for each new study.
2. **Agent: write the script** from openly published guides. Use `common/restricted.py`: `check_folder` refuses to run
   for an agent, inside the repo or in a synced folder, `suppress` blanks small cells and `write_checked` writes to
   `checked/`. Messages may name variables from the published guide, never values. Add the script to `SKIP` in
   `common/run_all.py`.
3. **Agent: test it on made-up data**, and write a run page with the study numbers, the command and what to check.
4. **Person: register, describe the project, accept the terms and download.** Read any extra conditions shown for
   the study. For many files, an agent can do the clicking: [ukds-download-prompt.md](ukds-download-prompt.md).
5. **Person: store the files** as below and run the script in an ordinary PowerShell window, not in Claude's
   terminal panel, which an agent can read.
6. **Person: look at the table in `checked/`**, then copy that one file into `analysis/<SOURCE>/intermediate/`.
7. **Agent: make the charts**, citing each study in the page's `{note}`.
8. **Person: send the provider the citation** once published, and delete the files when the project ends.

If the script fails, tell the agent the message it printed. Don't paste rows, values or a list of the file's variables.

## Storage

- Keep files in `C:/Users/<you>/restricted/<provider>/<study>/`: outside the repo, outside its `data/` folder (every
  worktree and agent reads that), and outside OneDrive, Dropbox and Google Drive.
- Turn on disk encryption (BitLocker or Device Encryption) and a screen lock. The UK Data Service requires encryption for portable
  media such as USB sticks.
- Don't add the folder to a Claude session, or attach files from it.
- To have Claude Code refuse the folder as well, add this to `permissions.deny` in `~/.claude/settings.json`. It covers
  Claude's file tools and the shell commands it recognises, not every program, so the rules above still apply:

```json
"Read(//c/Users/<you>/restricted/**)", "Edit(//c/Users/<you>/restricted/**)"
```

- To delete at the end of a project, the UK Data Service asks for a secure erasure program such as Eraser, an empty
  recycle bin, and the same for backups. Deleting covers subsets and derived datasets. Published tables can stay.

## Terms by provider

| | UK Data Service, Safeguarded data | ICPSR, public-use data |
|---|---|---|
| Read | [End User Licence](https://ukdataservice.ac.uk/app/uploads/cd137-enduserlicence.pdf) v16.00 and [data handling guide](https://ukdataservice.ac.uk/app/uploads/cd171-researchdatahandling.pdf) v20.00, on 2026-12-30 | [AI policy](https://wpvip.icpsr.umich.edu/icpsr/wp-content/uploads/sites/11/2025/06/ICPSR-Policy-on-the-Use-of-Large-Language-Models.pdf) of 11 December 2024, on 2026-12-30; download terms on 2026-12-28 |
| AI tools | Barred without written permission (clause 5). Individual-level data is never allowed in personal accounts, paid ones included; an institution's managed account can apply | Barred if the model retains what it is given. Contact ICPSR before using an institution-licensed one that doesn't |
| AI on your own computer | Allowed if nothing is sent over the internet | Not covered, other than for models under an institution's contract |
| Codebooks | Count as part of the data | "Data or other materials" can't be redistributed; ICPSR's study-level descriptions can |
| Sharing files | Registered users only, for the registered project (clauses 2 and 4) | Not without written permission |
| Another project | Register it separately and add the data to it | Not stated in the terms read |
| Published tables | No cell resting on 1 or 2 people; 10 or more advised. No area smaller than a region unless justified | No rule in the terms read. The script leaves out groups under 50, or 100 in breakdowns |
| AI on published tables | Allowed once disclosure-checked | Not mentioned |
| Citing | Cite as the study's page says and send the Service the publication details (clauses 11 and 12) | Cite each study and send the citation to icpsrbibliography@umich.edu |
| At the end | Destroy all copies (clause 18) | Not stated in the terms read |

Pew Research Center's American Trends Panel has its own agreement, shown on each dataset's page after logging in (read on
2026-12-31), not the site's general terms:

- **AI tools** aren't mentioned. However, you "may not share (or otherwise permit access to) the Data to any other
  individual or entity" and must keep it confidential, so files aren't given to an AI service here.
- **Use** is for research, scholarly or academic purposes, or personal non-commercial use. No attempt to identify anyone.
- **Published tables:** "limited portions" may go in scholarly, research or academic publications or news reporting, with the
  citation "Pew Research Center's American Trends Panel" and the disclaimer in [pew-atp-run.md](pew-atp-run.md). No rule on
  small cells. The script leaves out groups under 100.
- **At the end:** destroy all copies if the licence is terminated.

This is a reading of the terms, not legal advice. Ask the provider if a use isn't clearly covered.

UK Data Service files marked **Open** need no account and none of this. Files marked **Special Licence** can't be kept on a
personal device, and **Controlled** (Secure Access) files can't be downloaded, so neither fits this method.

## Small cells

`suppress` blanks a percentage if fewer than 10 people are counted in it, if fewer than 10 are left out of it, or if
the group has fewer than 100. If shares add up and only one is blank, it blanks a second, because the first could be
worked out. It rounds group sizes to the nearest 10 and never writes the count behind a percentage.
