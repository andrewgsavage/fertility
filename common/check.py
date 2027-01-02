"""Check the repo against the rules in AGENTS.md that a script can test.

    pixi run check          structural rules everywhere; page-style rules on pages changed
                            on this branch (vs origin/main) and uncommitted ones
    pixi run check --all    page-style rules on every page too

Structural (always, every file):
  static-missing   a docs page links ../_static/<dir>/<file> that no analysis/<SOURCE>/outputs/ or
                   tracked docs/_static/ file provides
  ai-warning       a page added on this branch lacks the AI warning directly under its title
  toctree          a docs page is in no toctree, so it's missing from the sidebar, or a toctree entry
                   has no page
  data-path        a script builds REPO / "data" / "<folder>" (or the old REPO / "<folder>" / "data")
                   instead of using data_dir()
  sources, searches  `sources-check` and `searches-check` fail

Page style (changed pages, or all with --all):
  chart-tabs       a chart (iframe or image) is not inside a tab-set
  chart-notes      a tab-set with a chart has no Notes tab holding a {note}
  warning-place    a {warning} is inside a tab-set, where readers on another tab miss it
  note-script      a {note} names a script file
  table-tabs       a table on a docs/detail/ page is not inside a tab-set
  chart-caption    text describes the marks or the controls ("Each line is", "Hover over",
                   "Use the dropdown") instead of stating findings

Exits 1 if anything fails.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
WARNING_TEXT = "written by AI"
# Tracked data folders that are read directly, not downloads.
TRACKED_DATA = {"research", "university"}

CAPTION_RE = re.compile(
    r"\b(hover (?:over|for)|use the (?:dropdown|slider|buttons?|menu)|drag the slider"
    r"|click (?:a|the|on) (?:legend|line|bar)"
    r"|each (?:dot|line|point|bar|marker|circle|square|panel) (?:is|shows|represents|marks))\b",
    re.I,
)
STATIC_RE = re.compile(r"_static/([A-Za-z0-9_-]+)/([^\"')\s>]+)")
TABLE_RE = re.compile(r"^\|[ :|-]+\|[ \t]*$", re.M)
CHART_RE = re.compile(r"<iframe\b|^\s*!\[|^\s*[:`]{3,}\{(?:image|figure)\}", re.M)
REPO_DATA_RE = re.compile(r"""REPO\s*/\s*["']([^"']+)["']\s*/\s*["']data["']"""
                          r"""|REPO\s*/\s*["']data["']\s*/\s*["']([^"']+)["']""")
SCRIPT_RE = re.compile(r"\b[\w./-]+\.py\b")
OPEN_RE = re.compile(r"^(:{3,})\s*\{([\w-]+)\}\s*(.*)$")
CLOSE_RE = re.compile(r"^(:{3,})\s*$")
TOCTREE_RE = re.compile(r"^(`{3,}|:{3,})\{toctree\}[^\n]*\n(.*?)^\1\s*$", re.M | re.S)
WARNING_RE = re.compile(r"^[`:]{3,}\{warning\}", re.M)
NOTE_RE = re.compile(r"^(`{3,})\{note\}.*?^\1\s*$|^(:{3,})\{note\}.*?^\2\s*$", re.M | re.S)


def git(*args):
    out = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    return out.stdout.strip() if out.returncode == 0 else None


def lineno(text, pos):
    return text.count("\n", 0, pos) + 1


def rel(path):
    return path.relative_to(REPO).as_posix()


def doc_pages():
    return sorted(p for p in DOCS.rglob("*.md") if "_build" not in p.parts)


def branch_changes():
    """(changed, added) repo-relative paths: commits since origin/main plus the working tree."""
    base = git("merge-base", "HEAD", "origin/main")
    changed, added = set(), set()
    if base:
        for line in (git("diff", "--name-status", base) or "").splitlines():
            status, *paths = line.split("\t")
            changed.add(paths[-1])
            if status.startswith("A"):
                added.add(paths[-1])
    for line in (git("status", "--porcelain", "--untracked-files=all") or "").splitlines():
        path = line[3:].split(" -> ")[-1].strip('"')
        changed.add(path)
        if line.startswith("??") or line[0] == "A":
            added.add(path)
    return changed, added


def static_targets():
    """{(dir, file)} that docs/_static/<dir>/<file> will hold after conf.py mirrors outputs."""
    have = set()
    for out in (REPO / "analysis").glob("*/outputs"):
        for f in out.rglob("*"):
            if f.is_file():
                have.add((out.parent.name.lower(), f.relative_to(out).as_posix()))
    for f in (git("ls-files", "docs/_static") or "").splitlines():
        parts = f.split("/", 3)
        if len(parts) == 4:
            have.add((parts[2], parts[3]))
    return have


def blocks(lines):
    """[(name, title, start, end)] for every colon-fenced directive, 0-based line indexes."""
    found, stack, fence = [], [], None
    for i, line in enumerate(lines):
        tick = re.match(r"^(`{3,})", line)
        if tick and fence is None:
            fence = tick.group(1)
            continue
        if fence is not None:
            if line.strip() == fence:
                fence = None
            continue
        m = OPEN_RE.match(line)
        if m:
            stack.append((len(m.group(1)), m.group(2), m.group(3).strip(), i))
            continue
        m = CLOSE_RE.match(line)
        if m:
            n = len(m.group(1))
            for k in range(len(stack) - 1, -1, -1):
                if stack[k][0] == n:
                    _, name, title, start = stack.pop(k)
                    found.append((name, title, start, i))
                    break
    return found


def check_static(page, text, have, errors):
    for m in STATIC_RE.finditer(text):
        d, f = m.group(1), m.group(2).split("#")[0].split("?")[0]
        if (d, f) not in have:
            errors.append((page, lineno(text, m.start()), "static-missing", f"_static/{d}/{f} not found"))


def check_toctrees(texts, errors):
    """Every page is listed in a toctree, and every entry has a page."""
    listed = {DOCS / "index.md"}
    for page, text in texts.items():
        for m in TOCTREE_RE.finditer(text):
            for i, line in enumerate(m.group(2).splitlines(), 1):
                entry = line.strip()
                titled = re.fullmatch(r".*<([^>]+)>", entry)
                entry = titled.group(1) if titled else entry
                if not entry or entry.startswith((":", "#")) or "://" in entry or entry == "self":
                    continue
                base = DOCS if entry.startswith("/") else page.parent
                target = (base / (entry.strip("/").removesuffix(".md") + ".md")).resolve()
                listed.add(target)
                if target not in texts:
                    errors.append((page, lineno(text, m.start()) + i, "toctree", f"entry {entry} has no page"))
    for page in texts.keys() - listed:
        errors.append((page, 1, "toctree", "in no toctree, so missing from the sidebar: add it to its section's index.md"))


def check_warning(page, text, errors):
    if page.name == "index.md":
        return
    m = re.match(r"\s*(?:---\n.*?\n---\s*)?#\s[^\n]*\n\s*(`{3,}|:{3,})\{warning\}\s*\n([^\n]*)", text, re.S)
    if not (m and WARNING_TEXT in m.group(2)):
        errors.append((page, 1, "ai-warning", "new page: put the AI warning directly under the title"))


def check_style(page, text, errors):
    lines = text.splitlines()
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line) + 1)
    found = blocks(lines)
    tabsets = [(s, e) for name, _, s, e in found if name == "tab-set"]
    for m in CHART_RE.finditer(text):
        ln = lineno(text, m.start()) - 1
        if not any(s < ln < e for s, e in tabsets):
            errors.append((page, ln + 1, "chart-tabs", "chart not inside a tab-set"))
    if page.is_relative_to(DOCS / "detail"):
        for m in TABLE_RE.finditer(text):
            ln = lineno(text, m.start()) - 1
            if not any(s < ln < e for s, e in tabsets):
                errors.append((page, ln + 1, "table-tabs",
                               "table not inside a tab-set: put it in a Data tab, with a Notes tab beside it"))
    # A tab-set nested in another (one tab per country, say) shares the outer one's Notes tab.
    outer = [(s, e) for s, e in tabsets if not any(os < s and e < oe for os, oe in tabsets)]
    for s, e in outer:
        body = "\n".join(lines[s:e + 1])
        if not CHART_RE.search(body):
            continue
        notes = [(ts, te) for name, title, ts, te in found
                 if name == "tab-item" and title.lower().startswith("note") and s < ts and te < e]
        if not any("{note}" in "\n".join(lines[ts:te]) for ts, te in notes):
            errors.append((page, s + 1, "chart-notes", "chart tab-set has no Notes tab with a {note}"))
    for m in WARNING_RE.finditer(text):
        ln = lineno(text, m.start()) - 1
        if any(s < ln < e for s, e in outer):
            errors.append((page, ln + 1, "warning-place", "{warning} inside a tab-set: put it directly above the tab-set"))
    for m in NOTE_RE.finditer(text):
        for s in SCRIPT_RE.finditer(m.group(0)):
            errors.append((page, lineno(text, m.start() + s.start()), "note-script",
                           f"{s.group(0)} in a {{note}}: cite the dataset, not the script"))
    for m in CAPTION_RE.finditer(text):
        errors.append((page, lineno(text, m.start()), "chart-caption",
                       f'"{m.group(0)}": state findings, not what the chart shows or how to use it'))


def check_scripts(errors):
    for path in sorted((REPO / "analysis").glob("*/scripts/*.py")) + sorted(REPO.glob("common/*.py")):
        if path.name == "check.py":
            continue
        text = path.read_text(encoding="utf-8")
        for m in REPO_DATA_RE.finditer(text):
            folder = m.group(1) or m.group(2)
            if folder not in TRACKED_DATA:
                errors.append((path, lineno(text, m.start()), "data-path",
                               f'use data_dir("{folder}"), not a path built from REPO'))


def run_task(name, cmd, errors):
    out = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        tail = (out.stdout + out.stderr).strip().splitlines()[-10:]
        errors.append((None, 0, name, "failed:\n    " + "\n    ".join(tail)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="page-style rules on every page")
    args = parser.parse_args()

    changed, added = branch_changes()
    errors = []
    have = static_targets()
    styled = 0
    texts = {page: page.read_text(encoding="utf-8") for page in doc_pages()}
    check_toctrees(texts, errors)
    for page, text in texts.items():
        check_static(page, text, have, errors)
        if rel(page) in added:
            check_warning(page, text, errors)
        if args.all or rel(page) in changed:
            check_style(page, text, errors)
            styled += 1
    check_scripts(errors)
    run_task("sources", [sys.executable, "sources/sources.py"], errors)
    run_task("searches", [sys.executable, "sources/searches.py"], errors)

    for path, ln, rule, msg in errors:
        where = f"{rel(path)}:{ln}: " if path else ""
        print(f"{where}[{rule}] {msg}")
    scope = "all pages" if args.all else f"{styled} changed page(s)"
    print(f"\n{len(errors)} problem(s); page-style rules checked on {scope}.")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
