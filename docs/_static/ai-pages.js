// Hides AI-drafted pages from the navigation; see docs/_ext/ai_pages.py.
(function () {
  const list = window.AI_PAGES_HIDDEN; // _static/ai-pages-data.js, written at build time
  if (!list) return;
  const root = new URL(document.documentElement.dataset.content_root || "./", location.href);
  const hidden = new Set(list.map((uri) => new URL(uri, root).pathname));
  const isHidden = (a) => {
    const href = a.getAttribute("href");
    if (!href || href.startsWith("#")) return false;
    return hidden.has(new URL(href, location.href).pathname);
  };

  const mark = (selector, target) => {
    document.querySelectorAll(selector).forEach((a) => {
      if (isHidden(a)) target(a).classList.add("ai-hidden");
    });
  };
  mark(".sidebar-tree li > a.reference.internal", (a) => a.parentElement);
  mark(".toctree-wrapper li > a.reference.internal", (a) => a.parentElement);
  mark(".related-pages a", (a) => a);

  const tree = document.querySelector(".sidebar-tree");
  if (!tree || !hidden.size) return;
  const p = document.createElement("p");
  p.className = "ai-toggle";
  const link = document.createElement("a");
  link.href = "#";
  const html = document.documentElement;
  const label = () => {
    link.textContent = html.classList.contains("show-ai")
      ? "Hide AI-drafted pages"
      : "Show AI-drafted pages";
  };
  link.addEventListener("click", (e) => {
    e.preventDefault();
    const show = html.classList.toggle("show-ai");
    try {
      localStorage.setItem("showAI", show ? "1" : "0");
    } catch (err) {}
    label();
  });
  label();
  p.appendChild(link);
  tree.appendChild(p);
})();
