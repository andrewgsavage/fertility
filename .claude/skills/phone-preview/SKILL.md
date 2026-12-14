---
name: phone-preview
description: Publish a built docs page, with its charts, as a private artifact the user can open in the Claude app on their phone. Use when the user asks to see, preview or check a page on their phone, or asks for a page "as an artifact", or after editing a page in a session they are driving over Remote Control.
---

The user drives sessions from their phone over Remote Control and can't reach
`docs-host` there, so show them a page as a private artifact instead.

1. Bundle the page (builds it first if its `.md` is newer than its `.html`):

   ```
   pixi run page-bundle docs/<section>/<page>.md
   ```

   It prints `title`, `files_json`, `count`, `charts_in_page`, `frames_left`,
   `wont_show` and `mb`, and writes `docs/_build/artifact/<section>__<page>/`. Plotly
   charts are written into `index.html` and Plotly is bundled as `static/plotly.min.js`,
   because its CDN didn't load in the artifact on the user's phone. Charts in
   `wont_show` still need the CDN: name them to the user and offer a screenshot.
   Folders that start with `_` are renamed
   (`_static` → `static`), because the artifact server reserves those names.

2. Check the bundle before publishing: list its files and sizes, and look at
   `index.html` and any file you have not seen in this session. It is the repo's own
   built page, but publishing distributes it, so read what you send.

3. Find an artifact already made for this page: `list_artifacts` with `query` set to
   the title. If there is one of yours, call `list_files` on it and then republish
   with `publish_files`, `slug`, `base_version` and `mode: "replace"`, so charts the
   page no longer uses are removed. If not, create one with `publish_files`, `title`
   from the output and `icon: "chart"`.

4. Pass every entry of `files.json` as `files` (`as` and `path` as given).

5. Give the user the artifact link in one line. Links to other docs pages, search and
   the sidebar don't work inside the artifact. Only this page is in it. Artifacts start
   private. Don't share them.
