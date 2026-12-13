"use strict";

// Development check: node --test scripts/test_site_search.js
// This DOM fixture checks search behavior, not browser layout or accessibility.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../assets/site/app.js"), "utf8");

class Element {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.listeners = {};
    this.textContent = "";
    this.value = "";
    this.hidden = false;
  }
  set innerHTML(value) {
    throw new Error("Search must use textContent and DOM nodes, not innerHTML");
  }
  append(...children) {
    this.children.push(...children);
  }
  replaceChildren(...children) {
    this.children = children;
  }
  addEventListener(name, listener) {
    this.listeners[name] = listener;
  }
}

function page(overrides = {}) {
  return Object.assign({
    title: "Page", summary: "Summary", type: "reference",
    headings: [], path: "reference/page.html", text: "Body"
  }, overrides);
}

function fixture(pages, root = "../") {
  const input = new Element("input");
  const list = new Element("ul");
  list.hidden = true;
  const status = new Element("p");
  const elements = {"doc-search": input, "search-results": list, "search-status": status};
  const document = {
    body: {dataset: {root: root}},
    getElementById: function (id) { return elements[id]; },
    createElement: function (tag) { return new Element(tag); }
  };
  vm.runInNewContext(source, {document: document, window: {DIATAXIS_SEARCH: pages}});
  return {
    input: input, list: list, status: status,
    search: function (query) {
      input.value = query;
      input.listeners.input();
      return list.children.map(function (item) { return item.children[0].textContent; });
    }
  };
}

test("ranks title phrase, title words, headings, summary, body, then mixed fields", function () {
  const app = fixture([
    page({title: "Body", text: "alpha beta"}),
    page({title: "Summary", summary: "alpha beta"}),
    page({title: "Headings", headings: ["alpha", "beta"]}),
    page({title: "beta before alpha"}),
    page({title: "Complete alpha beta phrase"}),
    page({title: "Mixed alpha", text: "beta"})
  ]);
  assert.deepEqual(app.search("ALPHA   beta"), [
    "Complete alpha beta phrase", "beta before alpha", "Headings",
    "Summary", "Body", "Mixed alpha"
  ]);
  assert.equal(app.status.textContent, "6 matching pages.");
});

test("retains manifest order for equally ranked results", function () {
  const app = fixture([
    page({title: "Zebra", text: "keyword"}),
    page({title: "Apple", text: "keyword"}),
    page({title: "Middle", text: "keyword"})
  ]);
  assert.deepEqual(app.search("keyword"), ["Zebra", "Apple", "Middle"]);
  assert.deepEqual(app.search("keyword"), ["Zebra", "Apple", "Middle"]);
});

test("renders type badges, relative links and unparsed text", function () {
  const title = "<strong>alpha</strong>";
  const app = fixture([page({title: title, type: "how-to", summary: "<img src=x>", path: "how-to/task.html"})]);
  app.search("alpha");
  const [link, badge, summary] = app.list.children[0].children;
  assert.equal(link.tagName, "a");
  assert.equal(link.href, "../how-to/task.html");
  assert.equal(link.textContent, title);
  assert.equal(badge.tagName, "span");
  assert.equal(badge.className, "search-type");
  assert.equal(badge.textContent, "How-to");
  assert.equal(summary.textContent, "<img src=x>");
  assert.equal(app.list.hidden, false);
});

test("finds type names and tolerates old search entries without headings", function () {
  const oldPage = page({type: "tutorial"});
  delete oldPage.headings;
  const app = fixture([oldPage]);
  assert.deepEqual(app.search("tutorial"), ["Page"]);
  assert.equal(app.status.textContent, "1 matching page.");
});

test("Escape clears the query, nodes and live status", function () {
  const app = fixture([page({title: "Alpha"})]);
  app.search("alpha");
  let prevented = false;
  app.input.listeners.keydown({key: "Escape", preventDefault: function () { prevented = true; }});
  assert.equal(prevented, true);
  assert.equal(app.input.value, "");
  assert.equal(app.list.hidden, true);
  assert.deepEqual(app.list.children, []);
  assert.equal(app.status.textContent, "");
});

test("other keys preserve results and whitespace input clears them", function () {
  const app = fixture([page({title: "Alpha"})]);
  app.search("alpha");
  app.input.listeners.keydown({key: "Enter", preventDefault: function () { assert.fail("Unexpected preventDefault"); }});
  assert.equal(app.input.value, "alpha");
  assert.equal(app.list.children.length, 1);
  assert.deepEqual(app.search("  \n\t "), []);
  assert.equal(app.list.hidden, true);
  assert.equal(app.status.textContent, "");
});

test("requires every query word and reports no results", function () {
  const app = fixture([page({title: "Alpha"})]);
  assert.deepEqual(app.search("alpha missing"), []);
  assert.equal(app.list.hidden, true);
  assert.equal(app.status.textContent, "No matching pages.");
});

test("caps displayed results at twenty while reporting the complete count", function () {
  const app = fixture(Array.from({length: 23}, function (_, i) { return page({title: "Alpha " + i}); }));
  assert.equal(app.search("alpha").length, 20);
  assert.equal(app.list.children[19].children[0].textContent, "Alpha 19");
  assert.equal(app.status.textContent, "23 matching pages. Showing the first 20.");
});

test("does nothing when search elements or the data array are absent", function () {
  assert.doesNotThrow(function () {
    vm.runInNewContext(source, {document: {getElementById: function () { return null; }}, window: {}});
  });
});
