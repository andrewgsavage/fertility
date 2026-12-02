# fertility

Analysis of falling fertility: what is driving it (coupling, timing, family size, education, housing, abortion, ART and more), measured across countries from demographic databases, statistics offices and surveys. Scripts turn the raw data into charts and tables; a Sphinx site presents them with commentary.

Site: <https://andrewgsavage.github.io/fertility/>

## Setup

Uses [pixi](https://pixi.sh) (environment is pinned in `pixi.toml` / `pixi.lock`).

```sh
pixi install            # create the environment
pixi run docs-serve     # live-reloading docs at http://127.0.0.1:8000
pixi run docs-host      # same, in the background for 12 hours (`--stop` to end it)
pixi run tidy           # list worktrees, running docs-host servers and stale PRs
pixi run check          # AGENTS.md rules on changed pages, plus sources-check and searches-check
pixi run docs-build     # one-off build into docs/_build/html
pixi run python HFD/scripts/mdf_facet.py   # run a single analysis script
pixi run outputs        # rerun every analysis script (or `pixi run outputs ONS` for one folder)
```

The docs build only needs the tracked `*/outputs/`; raw data is needed only to regenerate them, with `pixi run outputs` (scripts whose data isn't downloaded are skipped and listed in its summary).

## Raw data

Raw inputs go in `<folder>/data/` (gitignored, not redistributed) in the **main checkout**. Git worktrees don't keep their own copy: `common.paths.data_dir()` resolves to the main checkout's folder, so a download made in any worktree lands there and outlives the worktree. Set `FERTILITY_DATA` to keep the folders elsewhere (`$FERTILITY_DATA/<folder>/data`). Scripts must reach raw data through `data_dir()`, never `REPO / "<folder>" / "data"`.

Where each dataset comes from is recorded in its `sources/<id>.yaml` entry (`url`, `local`, `scripts`); each script's docstring gives the exact download URL and the file name it expects.

## Layout and conventions

- `<folder>/scripts/*.py` read `<folder>/data/` and write `<folder>/outputs/` (HTML charts, PNGs, CSVs). Outputs are tracked in git.
- `ONS/intermediate/` holds tracked derived inputs that aren't published: the LAD boundaries, fertility, population and housing files written by `ONS/scripts/simplify_geojson.py` and `parse_*.py` and read by `build_plotly_map.py`, `build_plotly_scatter.py` and `docs/_ext/scatter_controls.py`.
- `docs/conf.py` mirrors every `*/outputs/` into `docs/_static/<folder lowercased>/` at build time; pages reference `../_static/<folder>/<file>`. Don't commit `docs/_static/<folder>/`.
- Shared code lives in `common/` (repo-anchored paths, `write_html`, HFD reader, plot colours, country names, loaders shared across sources). pixi puts the repo root on `PYTHONPATH`, so run scripts with `pixi run python <folder>/scripts/<x>.py` from any directory.
- Chart conventions: [agents-plotting.md](agents-plotting.md). Docs-writing rules for agents: [AGENTS.md](AGENTS.md).
