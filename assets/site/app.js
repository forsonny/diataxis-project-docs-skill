"use strict";
(function () {
  const input = document.getElementById("doc-search");
  const list = document.getElementById("search-results");
  const status = document.getElementById("search-status");
  if (!input || !list || !status || !Array.isArray(window.DIATAXIS_SEARCH)) return;
  const root = document.body.dataset.root || "";
  const typeNames = {
    index: "Overview", tutorial: "Tutorial", "how-to": "How-to",
    reference: "Reference", explanation: "Explanation"
  };
  const pages = window.DIATAXIS_SEARCH.map(function (page, order) {
    const fields = {
      title: page.title.toLowerCase(),
      headings: (page.headings || []).join("\n").toLowerCase(),
      summary: page.summary.toLowerCase(),
      text: page.text.toLowerCase()
    };
    return Object.assign({}, page, {
      fields: fields,
      order: order,
      typeName: typeNames[page.type] || page.type,
      searchable: [fields.title, fields.headings, fields.summary, page.type,
        typeNames[page.type] || "", fields.text].join("\n").toLowerCase()
    });
  });
  function clearResults() {
    list.replaceChildren();
    list.hidden = true;
    status.textContent = "";
  }
  function score(page, query, words) {
    const allIn = function (field) {
      return words.every(function (word) { return field.includes(word); });
    };
    if (page.fields.title.includes(query)) return 5;
    if (allIn(page.fields.title)) return 4;
    if (allIn(page.fields.headings)) return 3;
    if (allIn(page.fields.summary)) return 2;
    if (allIn(page.fields.text)) return 1;
    return 0;
  }
  input.addEventListener("input", function () {
    const query = input.value.trim().toLowerCase().replace(/\s+/g, " ");
    clearResults();
    if (!query) return;
    const words = query.split(/\s+/);
    const matches = pages.filter(function (page) {
      return words.every(function (word) { return page.searchable.includes(word); });
    }).map(function (page) {
      return {page: page, score: score(page, query, words)};
    });
    matches.sort(function (a, b) {
      return b.score - a.score || a.page.order - b.page.order;
    });
    const shown = matches.slice(0, 20);
    shown.forEach(function (match) {
      const page = match.page;
      const item = document.createElement("li");
      const link = document.createElement("a");
      const badge = document.createElement("span");
      const summary = document.createElement("p");
      link.href = root + page.path;
      link.textContent = page.title;
      badge.className = "search-type";
      badge.textContent = page.typeName;
      summary.textContent = page.summary;
      item.append(link, badge, summary);
      list.append(item);
    });
    list.hidden = shown.length === 0;
    status.textContent = matches.length === 0 ? "No matching pages." :
      matches.length + (matches.length === 1 ? " matching page." : " matching pages.") +
      (matches.length > shown.length ? " Showing the first " + shown.length + "." : "");
  });
  input.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    event.preventDefault();
    input.value = "";
    clearResults();
  });
}());
