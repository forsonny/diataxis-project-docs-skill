---
id: home
title: Diataxis Project Docs Skill
type: index
summary: Choose a task and find the source, site and exports for this skill.
audience: [first-time users, maintainers, agents]
status: verified
sources: [SKILL.md, scripts/docs.py]
related: []
---

# Diataxis Project Docs Skill

Use this skill to turn evidence from a repository into documentation for readers and agents. The author checks the project and writes Markdown. The Python generator validates those pages and builds a searchable website and matching JSON and YAML files.

## Start here

- [Trace a page from search to source](tutorials/trace-a-page.md) to see how the site and exports fit together.
- [Rebuild these docs](how-to/rebuild.md) after editing a page.
- [Look up generator commands](reference/commands.md) to choose between checking sources, writing files and checking freshness.

## Reading with an agent

Select a page by ID or summary in `docs/manifest.json`. Find the same ID in `docs/content.json` for the full Markdown body. Check the review status and inspect the files listed in `sources` before relying on a claim. Both exports are also available as YAML.
