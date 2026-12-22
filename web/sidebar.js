(() => {
  "use strict";
  const groups = /*MOVIELOG_BRANCH_DATA*/{};
  const home = new URL(document.body.dataset.siteRoot, document.baseURI);
  const current = new URL(location.href);
  current.search = current.hash = "";
  if (current.pathname.endsWith("/")) current.pathname += "index.html";
  for (const list of document.querySelectorAll("#site-sidebar ul[data-branch]")) {
    const rows = groups[list.dataset.branch];
    if (!Array.isArray(rows)) continue;
    const fragment = document.createDocumentFragment();
    for (const [route, label, count] of rows) {
      const li = document.createElement("li");
      const link = document.createElement("a");
      link.href = new URL(route, home).href;
      if (link.href === current.href) link.setAttribute("aria-current", "page");
      const title = document.createElement("span");
      title.className = "tree-label";
      title.textContent = label;
      const number = document.createElement("span");
      number.className = "tree-count";
      number.textContent = count.toLocaleString("en-US");
      link.append(title, number);
      li.append(link);
      fragment.append(li);
    }
    list.replaceChildren(fragment);
  }
})();
