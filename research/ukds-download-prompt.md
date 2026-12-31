# Prompt: download studies from the UK Data Service

Paste the block below into a Claude Code session that can use Chrome, after filling in the first two lines. Before that, a
person has to sign in to the [UK Data Service](https://ukdataservice.ac.uk/), add each study to the project and accept
any terms. The method and the reasons for the limits are in [restricted-data.md](restricted-data.md).

```text
Download these UK Data Service studies from my account in Chrome: <study numbers and years, e.g. 5828 HBAI 1994/95-2024/25>
Project: <project title>. Format: STATA.

Read research/restricted-data.md first. The licence keeps these files from AI tools, so:
- Work only on the account's project and download pages. Don't open, unzip, move or read the downloaded files, their
  names or their documentation. Checking how many there are, their type, size and time in Downloads is fine.
- Don't accept terms, add studies to the project, edit the project or sign in. If any of that is needed, stop and tell me.
- Once I've moved the files to the restricted folder, don't list or read it, or the terminal I run the script in.

Steps:
1. Open https://beta.ukdataservice.ac.uk/myaccount/data/projects/ and open the project, then its Datasets tab. (The
   /projects/download address gives an error unless it is reached from here.) Compare the study numbers with my list. Tell me
   which are missing or not Active, and carry on with the rest.
2. Tick at most 10 studies and click "Download selected". On the next page tick only their STATA rows, note the
   listed sizes, and click "Download selected". The site sends at most 10 files per click.
3. Wait in the background until that batch has finished: the number of new .zip files and their total size match the listed
   sizes, and no .crdownload files are left. Windows can show an old size for a file still being written, so check twice before
   calling it stuck.
4. For the next batch, start again from step 1. Links on an old download page expire, and the site then sends small
   .htm files instead of data. If that happens, reload from step 1, retry one file, then the rest. Tell me about the .htm files.
5. At the end report files expected and received, total size against the listed total, and anything missing. Then give me
   PowerShell commands to move only these zips to C:/Users/<you>/restricted/ukds/<study>/ and unzip each into its
   own folder, and the command for the script if there is one. I run them in an ordinary PowerShell window.
```
