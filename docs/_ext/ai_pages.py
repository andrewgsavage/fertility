"""Hide AI-drafted pages from the navigation unless the reader asks to see them.

A page is AI-drafted if its source contains the AI warning that AGENTS.md asks for
("written by AI"). Such a page is hidden from the sidebar, in-page toctrees and prev/next
links, unless one of its toctree descendants is reviewed. A section `index` page is shown
only if one of its descendants is reviewed, whatever its own tag, so no section is empty. Pages are still built and reachable by URL and search.

The reader reveals them with the "Show AI-drafted pages" link in the sidebar, or `?ai=1`
(`?ai=0` hides them again). The choice is kept in localStorage, and in a cookie because each
worktree's docs-host has its own port: cookies are shared between ports, localStorage isn't.
`ai_pages_show_default`
(conf.py, from the DOCS_SHOW_AI env var) makes them visible unless the reader hid them.
"""

from __future__ import annotations

import json
import pathlib

from sphinx.application import Sphinx

MARKER = "written by AI"  # same as WARNING_TEXT in common/check.py


def _source_read(app: Sphinx, docname: str, source: list[str]) -> None:
    env = app.env
    if not hasattr(env, "ai_pages"):
        env.ai_pages = set()
    if MARKER in source[0]:
        env.ai_pages.add(docname)
    else:
        env.ai_pages.discard(docname)


def _purge(app, env, docname) -> None:
    if hasattr(env, "ai_pages"):
        env.ai_pages.discard(docname)


def _merge(app, env, docnames, other) -> None:
    if not hasattr(env, "ai_pages"):
        env.ai_pages = set()
    env.ai_pages |= getattr(other, "ai_pages", set()) & set(docnames)


def _hidden(env) -> list[str]:
    ai = getattr(env, "ai_pages", set())
    includes = env.toctree_includes
    memo: dict[str, bool] = {}

    def has_reviewed(doc: str, seen: frozenset) -> bool:
        if doc in memo:
            return memo[doc]
        if doc in seen:
            return False
        # Section index pages carry no AI warning (AGENTS.md), so judge them by their pages.
        reviewed = doc not in ai and not doc.endswith("/index")
        result = reviewed or any(
            has_reviewed(child, seen | {doc}) for child in includes.get(doc, [])
        )
        memo[doc] = result
        return result

    return sorted(
        d for d in env.all_docs if d != env.config.root_doc and not has_reviewed(d, frozenset())
    )


def _page_context(app: Sphinx, pagename, templatename, context, doctree) -> None:
    # In <head>, so the html.show-ai class is set before the sidebar renders (no flash).
    default = "true" if app.config.ai_pages_show_default else "false"
    script = (
        "<script>(function(){"
        "window.saveShowAI=function(v){try{localStorage.setItem('showAI',v)}catch(e){}"
        "try{document.cookie='showAI='+v+';path=/;max-age=34560000;samesite=lax'}catch(e){}};"
        "var q=new URLSearchParams(location.search).get('ai'),s=null;"
        "try{var c=/(?:^|; )showAI=([01])/.exec(document.cookie);"
        "s=c?c[1]:localStorage.getItem('showAI')}catch(e){}"
        "if(q==='1'||q==='0')s=q;"
        "if(s==='1'||s==='0')window.saveShowAI(s);"
        f"if(s==='1'||(s===null&&{default}))"
        "document.documentElement.classList.add('show-ai');})();</script>\n"
    )
    context["metatags"] = context.get("metatags", "") + script


def _write_list(app: Sphinx, exception) -> None:
    # A separate file, rewritten on every build: an incremental build rewrites only the
    # changed pages, so a list inlined in each page would go stale.
    if exception or app.builder.format != "html":
        return
    hidden = [app.builder.get_target_uri(d) for d in _hidden(app.env)]
    out = pathlib.Path(app.builder.outdir) / "_static" / "ai-pages-data.js"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("window.AI_PAGES_HIDDEN=" + json.dumps(hidden) + ";\n", encoding="utf-8")


def setup(app: Sphinx):
    app.add_config_value("ai_pages_show_default", False, "html")
    app.connect("source-read", _source_read)
    app.connect("env-purge-doc", _purge)
    app.connect("env-merge-info", _merge)
    app.connect("html-page-context", _page_context)
    app.connect("build-finished", _write_list)
    app.add_js_file("ai-pages-data.js", defer="defer")
    app.add_js_file("ai-pages.js", defer="defer")
    app.add_css_file("ai-pages.css")
    return {"version": "1", "parallel_read_safe": True, "env_version": 2}
