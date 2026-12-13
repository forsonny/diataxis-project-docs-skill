---
name: "diataxis-project-docs"
license: Apache-2.0
description: "Create, audit, or maintain project documentation with Diátaxis: tutorials, how-to guides, reference, and explanation, with Markdown sources, JSON/YAML exports, and a static HTML site. Use for codebase documentation and docs/ organization, not isolated prose edits, generic Diátaxis questions, or unrelated publishing."
---

# Diátaxis project documentation

Keep Markdown and frontmatter canonical; derive exports and HTML from the same pages. The folder layout is this package's convention. Diátaxis supplies four reader needs, without category quotas.

## Capabilities and resource routing

Work in the authorized workspace. The generator requires Python 3.10+, `PyYAML>=6.0,<7`, and `markdown-it-py>=3.0,<5`; it never executes examples. Resolve bundled paths from this skill's directory and quote command paths.

Read references only when the branch needs them:

- `references/repository-audit.md`: auditing an unfamiliar codebase from scratch.
- `references/diataxis.md`: classifying ambiguous or mixed pages, or auditing existing prose.
- `references/existing-docs.md`: the project already has `docs/` or a documentation framework.
- `references/output-contract.md`: first editing `docs.yaml` or frontmatter, implementing a framework adapter, or interpreting exports, validation failures, or ownership recovery.

Use `assets/templates/`, also copied to `docs/_tooling/templates/`; replace authoring markers.

If execution or dependencies are unavailable, use a compatible project-native generator or deliver sources and report the block. With text-only access, provide complete proposed contents and unexecuted commands. Claim only observed checks and outputs.

## 1. Inspect the project and its evidence

Locate the repository and read its instructions. Inspect public interfaces, manifests, tests, examples, configuration, automation, and docs. Exclude dependencies, generated bundles, credentials, and unrelated private material.

Identify audience and scope; if unspecified, start with a first-time user and a maintainer. Inventory public capabilities, reader tasks, pages, and evidence files. Check README claims against implementation or tests. Record unknowns; never invent commands, fields, defaults, limits, support promises, or design history.

Inspect scripts before running harmless examples in isolation. Obtain missing authorization for production changes, publication, spending, or messages. Continue unaffected work and disclose blocked examples.

## 2. Choose the reader's need and author the page

| Reader's need | Type | Emphasis |
| --- | --- | --- |
| Learn through a guided exercise | `tutorial` | Controlled starting point, meaningful actions, visible checkpoints, complete learning experience |
| Achieve a specific result | `how-to` | Goal, prerequisites, ordered actions, applicable branches, confirmation |
| Look up precise facts | `reference` | Names, syntax, inputs, outputs, defaults, errors, limits |
| Understand a topic or design | `explanation` | Context, relationships, reasons, constraints, supported tradeoffs |

Use `index` for orientation. Complete the highest-priority need before expanding. Cover the requested public surface without empty pages.

Give each page one purpose; link elsewhere when the reader's need changes. State commands, working directories, prerequisites, observable results, and cleanup. Label samples, omit secrets, and state unknowns. Assign `verified` only after checking claims and applicable examples; a build or existing evidence path cannot prove accuracy.

## 3. Establish the canonical docs

For a new folder, initialize after inspecting the project:

```sh
python3 "$skill_root/scripts/docs.py" init --repo "$repo_root" --project "Observed project name"
```

Use discovered paths. `init` refuses existing `docs/`; its draft scaffold needs authoring. For existing docs, preserve sources, assets, links, and the working builder; follow `references/existing-docs.md`.

Use `docs/index.md` and needed category pages. Assign stable IDs, list public pages in `docs/docs.yaml`, follow the metadata contract, and include one visible level-1 heading per page. `sources` records evidence paths without copying repository files into the site.

Edit canonical sources; regenerate `manifest.{json,yaml}`, `content.{json,yaml}`, and `docs/site/` together. Never edit derived prose independently. `docs/_tooling/` contains the generator, requirements, schemas, templates, and site assets. Retain authoritative API specifications and generated reference.

## 4. Build the agent and human outputs

Use the project's isolated environment and dependency policy. Do not silently upgrade its application runtime to build docs.

```sh
python3 -m pip install -r "$repo_root/docs/_tooling/requirements.txt"
python3 "$repo_root/docs/_tooling/docs.py" build --repo "$repo_root"
```

Agents select a page in the manifest, then read its full-content record or Markdown. Preserve review status, evidence paths, heading IDs, and hashes.

Keep reading and navigation usable without JavaScript, including on narrow screens. Use local assets, relative URLs, keyboard access, and visible focus. JavaScript adds search. Preserve footer links to Markdown, both manifests, and both full-content exports. Publish only when requested.

## 5. Verify sources, outputs, and examples

For completed documentation, run:

```sh
python3 "$repo_root/docs/_tooling/docs.py" validate --repo "$repo_root" --strict
python3 "$repo_root/docs/_tooling/docs.py" build --repo "$repo_root" --strict
python3 "$repo_root/docs/_tooling/docs.py" build --repo "$repo_root" --strict --check
```

For requested drafts, use normal validation and report warnings. Placeholder checks inspect metadata and prose, excluding code. Review tokens and locations without erasing legitimate content or calling untested pages verified. Consult the contract for strict gates and false positives.

Check JSON/YAML parity, complete bodies, local links and anchors, output freshness, and preservation of unrelated files. Consult ownership recovery instructions before resolving collisions or manually changed output.

Open representative HTML when possible. Check search, keyboard access, narrow screens, and reading/navigation without scripting; otherwise report visual checks as unrun. Verify examples and external URLs separately from the documentation build.

## 6. Maintain and deliver

Trace changed behavior to affected pages, revise sources, and regenerate. Preserve IDs through title changes; update links and project-native redirects when paths move. Recheck affected tutorials.

Report location, entry point, coverage, rebuild command, and completed or unresolved checks. Distinguish scaffold, authored docs, local site, and deployment. Keep private notes out of public exports. Stop at the requested scope; avoid unrelated branding, framework changes, or deployment.
