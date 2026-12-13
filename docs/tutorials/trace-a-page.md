---
id: trace-a-page
title: Trace a page from search to source
type: tutorial
summary: Find a command in the local site and match it to the Markdown and JSON records.
audience: [first-time users]
status: verified
sources: [scripts/docs.py, assets/site/app.js, docs/reference/commands.md]
related: [rebuild]
---

# Trace a page from search to source

Start with a checkout of this repository and a browser with JavaScript enabled. You can do this exercise offline.

## Find the page

Open `docs/site/index.html` in the browser. Type `generator commands` in the search field. The first result is **Generator commands**. Press Tab and then Enter to open it. The operations table describes what each command writes.

## Find the original text

Open `docs/reference/commands.md` in a text editor. Compare the table with the browser page. Above the Markdown heading, find the line `id: generator-commands`. That ID connects the human page to its machine-readable records.

## Check the exports

Open `docs/manifest.json` and find the record with that ID. Its path is `reference/commands.md`. Find the same record in `docs/content.json` and locate the table in `body_markdown`. You can now use the smaller manifest to find a page and read its complete text from the content export. Close the files when finished. The exercise creates no project files.
