"""Report leftover worktrees, docs-host servers and stale pull requests; optionally clean up.

    pixi run tidy                  report only
    pixi run tidy --stop-servers   also stop every worktree's docs-host server
    pixi run tidy --remove         also remove worktrees that are merged and have no
                                   uncommitted changes (stopping their docs-host first)

A worktree counts as merged when its HEAD is already in origin/main, or its branch's
pull request was merged. Branches are kept (`git worktree remove` only deletes the
folder), so nothing committed is lost. Needs `gh` for pull-request state; without it
only the ancestry check is used.
"""

import argparse
import json
import os
import shutil
import stat
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STALE_DAYS = 30


def run(*cmd, cwd=REPO, check=True):
    out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if check and out.returncode:
        raise RuntimeError(f"{' '.join(cmd)}: {out.stderr.strip()}")
    return out


def worktrees():
    """[{path, head, branch}] from `git worktree list --porcelain`, main checkout first."""
    items, cur = [], {}
    for line in run("git", "worktree", "list", "--porcelain").stdout.splitlines() + [""]:
        if not line:
            if cur:
                items.append(cur)
            cur = {}
        elif line.startswith("worktree "):
            cur["path"] = Path(line[9:])
        elif line.startswith("HEAD "):
            cur["head"] = line[5:]
        elif line.startswith("branch "):
            cur["branch"] = line[7:].removeprefix("refs/heads/")
    return items


def pull_requests():
    """{branch: state} for every pull request, and the open ones, or ({}, []) without gh."""
    if not shutil.which("gh"):
        return {}, []
    out = run("gh", "pr", "list", "--state", "all", "--limit", "500",
              "--json", "number,title,headRefName,state,updatedAt,url", check=False)
    if out.returncode:
        return {}, []
    prs = json.loads(out.stdout)
    # Latest PR per branch wins (list is newest first).
    state = {}
    for pr in prs:
        state.setdefault(pr["headRefName"], pr["state"])
    return state, [pr for pr in prs if pr["state"] == "OPEN"]


def host_state(path):
    """Port of the worktree's docs-host if its supervisor is alive, else None."""
    build = path / "docs" / "_build"
    log, state = build / "host.log", build / "host.json"
    if not (state.exists() and log.exists() and time.time() - log.stat().st_mtime < 15):
        return None
    try:
        return json.loads(state.read_text())["port"]
    except (OSError, ValueError, KeyError):
        return None


def stop_host(path):
    # The supervisor exits within 2 s of host.json disappearing (see common/docs_host.py).
    (path / "docs" / "_build" / "host.json").unlink(missing_ok=True)


def remove_worktree(path):
    """`git worktree remove`, then delete whatever it left behind.

    On Windows git often unregisters the worktree but fails partway through deleting
    the folder (read-only files in .pixi, slow-to-close handles); finish the job.
    """
    out = run("git", "worktree", "remove", str(path), check=False)
    if path.exists():
        def force(func, p, _):
            os.chmod(p, stat.S_IWRITE)
            func(p)
        shutil.rmtree(path, onexc=force)
    if path.exists():
        return "unregistered, folder still in use: delete it once nothing has it open"
    return "removed" if out.returncode == 0 or not path.exists() else out.stderr.strip()[:60]


def orphans(registered):
    """Folders under .claude/worktrees that git no longer knows as worktrees."""
    root = trees_root()
    if not root.is_dir():
        return []
    known = {p.resolve() for p in registered}
    return sorted(d for d in root.iterdir() if d.is_dir() and d.resolve() not in known)


def trees_root():
    return Path(run("git", "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()).parent / ".claude" / "worktrees"


def dirty(path):
    """Uncommitted changes to tracked files, or untracked files that aren't ignored."""
    return bool(run("git", "status", "--porcelain", cwd=path, check=False).stdout.strip())


def merged(wt, pr_state):
    in_main = run("git", "merge-base", "--is-ancestor", wt["head"], "origin/main", check=False)
    return in_main.returncode == 0 or pr_state.get(wt.get("branch")) == "MERGED"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stop-servers", action="store_true")
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()

    run("git", "fetch", "--quiet", "origin", "main", check=False)
    pr_state, open_prs = pull_requests()
    here = REPO.resolve()
    trees = worktrees()
    main_path = trees[0]["path"].resolve()

    rows = []
    for wt in trees[1:]:
        path = wt["path"]
        if not path.exists():
            rows.append((path.name, wt.get("branch", "(detached)"), "missing", "", ""))
            continue
        port = host_state(path)
        is_merged = merged(wt, pr_state)
        is_dirty = dirty(path)
        action = ""
        removing = args.remove and is_merged and not is_dirty and path.resolve() != here
        if port and (args.stop_servers or removing):
            stop_host(path)
            action = f"stopped :{port}"
        if removing:
            if port:
                time.sleep(5)  # let the supervisor exit and release files
            action = remove_worktree(path)
        status = ", ".join(s for s in [
            "merged" if is_merged else "unmerged",
            "dirty" if is_dirty else "",
            f"docs-host :{port}" if port else "",
            "this session" if path.resolve() == here else "",
        ] if s)
        rows.append((path.name, wt.get("branch", "(detached)"), status, action, ""))

    print(f"Worktrees ({len(rows)}, main checkout {main_path} not listed):")
    for name, branch, status, action, _ in sorted(rows, key=lambda r: r[2]):
        print(f"  {name:<52} {branch:<52} {status}{'  -> ' + action if action else ''}")
    removable = [r for r in rows if r[2].startswith("merged") and "dirty" not in r[2]
                 and "this session" not in r[2] and r[3] != "removed"]
    if removable and not args.remove:
        print(f"\n{len(removable)} merged and clean: `pixi run tidy --remove` removes them "
              "(branches are kept). Close their sessions in the app first.")

    stray = orphans([wt["path"] for wt in trees])
    if stray:
        print(f"\nFolders in {trees_root()} that aren't git worktrees (check, then delete by hand):")
        for d in stray:
            print(f"  {d.name}")

    now = datetime.now(timezone.utc)
    stale = [pr for pr in open_prs
             if (now - datetime.fromisoformat(pr["updatedAt"].replace("Z", "+00:00"))).days > STALE_DAYS]
    if stale:
        print(f"\nOpen pull requests not updated in {STALE_DAYS} days:")
        for pr in stale:
            print(f"  #{pr['number']} {pr['title']} ({pr['updatedAt'][:10]}) {pr['url']}")
    elif not shutil.which("gh"):
        print("\n`gh` not found: pull-request state not checked.")


if __name__ == "__main__":
    main()
