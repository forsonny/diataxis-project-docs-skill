# Documentation formats and build contract

Read this reference when first editing configuration or frontmatter, implementing a framework adapter, interpreting exports, or resolving validation and ownership issues. This is the contract implemented by the bundled generator. It is a project convention, not part of the Diátaxis framework or a universal agent protocol.

## Contents

- Content authority and paths
- Editable configuration
- Page frontmatter
- Machine exports
- Human website
- Commands and validation
- Preservation and recovery
- Extending the convention

## Content authority and paths

Markdown bodies and their YAML frontmatter are canonical. `docs/docs.yaml` provides the project name, description, and explicit ordered list of public pages. The builder publishes only those pages and their explicitly linked supported media. It warns about unlisted Markdown files inside category directories without adding them to exports or navigation. It does not crawl the repository or infer facts from application code.

| Page type | Canonical path convention |
| --- | --- |
| `index` | `docs/index.md` |
| `tutorial` | `docs/tutorials/<page>.md` |
| `how-to` | `docs/how-to/<page>.md` |
| `reference` | `docs/reference/<page>.md` |
| `explanation` | `docs/explanation/<page>.md` |

Nested paths under a category are supported. Use short, descriptive file names and stable IDs. The navigation includes categories that actually contain listed pages. A landing page is required; four category folders are not.

Keep authoring notes, private discussions, credentials, dependency folders, and unrelated project files out of the page list and public category directories. Evidence paths are metadata, not instructions to copy source code into public output.

Initialization creates `docs/README.md` and a self-contained `docs/_tooling/` with `docs.py`, `requirements.txt`, `schemas/`, `templates/`, and `site/`. Page templates come from `assets/templates/`; replace their markers when authoring a page. The initializer checks bundled templates and schemas before creating the folder.

Use Python 3.10 or later with `PyYAML>=6.0,<7` and `markdown-it-py>=3.0,<5` from the copied requirements file. Use `python3` in build commands and preserve the project's dependency policy.

## Editable configuration

`docs/docs.yaml` has exactly these top-level keys:

```yaml
schema_version: "1.0"
project:
  name: "Example project"
  description: "A factual description checked against the project."
pages:
  - index.md
  - tutorials/first-example.md
  - reference/cli.md
```

The paths above illustrate the format; create and verify the corresponding pages before listing them. Paths are relative to `docs/`, use forward slashes, and must remain inside that directory. Quote `"1.0"` so YAML treats the schema version as a string. Project `name` must be nonempty; `description` may be empty while its scope is unknown. Duplicate YAML mapping keys are rejected.

The list order determines page order within each navigation group and the order of records in exports. Category groups appear as Home, Tutorials, How-to guides, Reference, and Explanation when populated.

## Page frontmatter

Every listed page starts with a YAML block delimited by `---`. The builder requires exactly the following eight fields:

```yaml
---
id: "cli-reference"
title: "Command line reference"
type: "reference"
summary: "Accepted arguments, output formats, and error behavior."
audience:
  - "project users"
status: "draft"
sources: []
related: []
---
```

This is a draft metadata example, not a verified project page.

| Field | Meaning and constraints |
| --- | --- |
| `id` | Unique stable identifier using lowercase letters, digits, and single hyphens. Preserve it through a title change. |
| `title` | Nonempty human title. Include one visible level-1 (`#`) Markdown heading matching the title. Validation checks the heading count, not title equality. |
| `type` | One of `tutorial`, `how-to`, `reference`, `explanation`, or `index`. It must agree with the path convention. |
| `summary` | Nonempty concise statement of the page's purpose. Do not hide necessary facts here that the body omits. |
| `audience` | Nonempty array of unique reader labels. Use labels meaningful to the project. |
| `status` | `draft`, `needs-review`, or `verified`. This records the author's review assertion. |
| `sources` | Array of unique, existing repository-relative evidence file paths. Use only files actually inspected for the page. No URLs, absolute paths, parent traversal, or symbolic links. |
| `related` | Array of unique IDs of other listed pages, using the same lowercase letters, digits, and single hyphens as `id`. Unknown IDs and self-references are rejected. |

Use `draft` for incomplete new prose and `needs-review` when relevant behavior has changed or an important check remains unrun. Mark `verified` only after checking the claims and applicable examples. Strict validation requires evidence on verified non-index pages, but finding an evidence path cannot prove the prose is accurate. An index can be verified without implementation evidence when it only provides checked navigation.

Use the actual repository root for evidence paths. For example, a file at `<repo>/src/cli.py` becomes `src/cli.py`; a maintained design note might be `architecture/decisions/004.md`. Do not put these examples into metadata unless those files exist and support the page.

## Machine exports

The builder creates four files in `docs/` and copies them into `docs/site/` for standalone distribution:

| Files | Contents |
| --- | --- |
| `manifest.json` and `manifest.yaml` | Equivalent project metadata and page index records. |
| `content.json` and `content.yaml` | Equivalent project metadata and full page records, including every Markdown body. |

Every export has this top-level shape:

```json
{
  "schema_version": "1.0",
  "project": {
    "name": "Example project",
    "description": "Example description"
  },
  "pages": []
}
```

Each manifest page record contains all eight frontmatter fields plus:

| Derived field | Meaning |
| --- | --- |
| `path` | Canonical Markdown path relative to `docs/`. |
| `html_path` | Rendered HTML path relative to `docs/site/`. |
| `source_sha256` | SHA-256 of the complete canonical file bytes, including frontmatter. A change detector, not proof of correctness. |
| `headings` | Ordered heading records containing `level`, `text`, and rendered anchor `id`. |

The matching content record adds `body_markdown`, which preserves the complete Markdown body after the frontmatter delimiter, with leading blank lines removed. Inline links remain source Markdown links in this export. The renderer rewrites them for HTML separately. JSON and YAML come from the same in-memory values; consumers should get equal parsed values.

An agent can read the manifest, select by `id`, `type`, or `summary`, then read the matching content record or source Markdown. Use exported heading IDs when linking into generated HTML rather than assuming another platform's slug rules. Check `status` and evidence before treating prose as verified. Stable IDs identify pages; content hashes identify source revisions. There is no implicit trust elevation from a machine-readable format.

The builder emits no changing build timestamp, keeping unchanged inputs reproducible. The schema version describes this format, not the project's application version. Retain the repository revision in the project's normal version control or release record when version-specific documentation matters.

The schema files live in `assets/schemas/` in the skill and `docs/_tooling/schemas/` in an initialized project. They describe configuration, frontmatter, manifest, and full-content exports. A schema validates shape; the command also performs cross-record, path, and link checks.

## Human website

`docs/site/index.html` is the entry point. The entire `docs/site/` directory is the deployable static artifact. Keep the directory together so relative navigation, assets, exports, and source downloads remain available.

The site includes:

- Semantic HTML containing the complete page body and navigation before JavaScript runs. Navigation starts open inside a native disclosure; its visible summary can collapse or expand it at desktop and narrow-screen sizes without scripting.
- Local `assets/style.css` and `assets/app.js`.
- A generated `assets/search-data.js` with titles, headings, summaries, page types, and body text. Search ranks title matches ahead of heading, summary, and body matches; results identify the page type. Escape clears the query and results. The local script loads without fetching JSON, so search works directly from disk.
- `source/` copies of the listed Markdown files, preserving their relative paths.
- JSON/YAML exports and JSON schemas for consumers. Each page footer links to its Markdown source, Manifest JSON, Manifest YAML, Full JSON, and Full YAML.
- Explicitly referenced supported media, copied under `media/`.

Reading and navigation work without scripting. Search requires JavaScript. Treat raw HTML in Markdown as text; the starter does not execute embedded HTML, MDX, diagram code, or other custom directives. It supports ordinary Markdown, fenced code blocks, and tables through its declared parser. Use an existing richer renderer when the project needs additional syntax.

Use relative Markdown links to listed pages and their headings. Empty link destinations are rejected; same-page fragments such as `[Section](#section)` remain valid when the anchor exists. Put local images in `docs/media/` using PNG, JPG, JPEG, GIF, WebP, or AVIF. PDF, TXT, and CSV files may be linked as downloads from the same directory. The starter rejects remote images, SVG, root-relative URLs, symbolic links, and downloads from arbitrary repository paths. External links may use HTTP, HTTPS, or mailto; their online availability is not checked. Preserve repository evidence as metadata instead of exposing private source files as downloads.

## Commands and validation

Resolve paths before running commands. After initialization, invoke `python3 docs/_tooling/docs.py` from the repository root, followed by a command below.

| Command | Behavior |
| --- | --- |
| `init --repo PATH --project NAME` | Create a new draft `docs/` folder and local tooling; refuse any existing `docs/`. |
| `validate --repo PATH` | Parse source/configuration, check metadata and local relationships, and ensure rendering inputs are available. Do not write or compare generated files. |
| `validate --repo PATH --strict` | Apply the same checks and fail on authoring warnings. |
| `build --repo PATH` | Validate and generate exports, HTML, assets, downloads, and the ownership record. |
| `build --repo PATH --strict` | Generate only after strict validation succeeds. |
| `build --repo PATH --check` | Recompute expected output and compare it without writing. Exit unsuccessfully for missing, stale, or manually edited generated output. |
| `build --repo PATH --strict --check` | Combine strict source review gates and a check of output freshness. |

Normal validation warns about:

- Pages marked `draft` or `needs-review`.
- Verified non-index pages without repository evidence.
- Unresolved authoring markers in project metadata, page frontmatter string values, or Markdown prose.
- Page bodies with no level-1 (`#`) heading or more than one.
- Unlisted `.md` files inside `docs/tutorials/`, `docs/how-to/`, `docs/reference/`, or `docs/explanation/`, including nested directories. This scan skips symbolic links and excludes root-level `docs/README.md`.

Strict mode makes every warning an error. Unlisted pages remain unpublished until explicitly added to `docs/docs.yaml`.

The placeholder heuristic recognizes double-brace template markers and `TODO`, `TBD`, and `FIXME`. It excludes fenced code blocks, indented code blocks, and inline code in Markdown, so literal template examples can remain accurate. Metadata string values are checked independently of Markdown formatting. Warnings identify the matched token and include a source line when available. Review the reported context; the heuristic cannot establish author intent. For a confirmed prose false positive, retain the factual content, use normal validation, and disclose the remaining strict warning. Do not claim a strict pass or remove legitimate content merely to satisfy the heuristic.

Validation rejects malformed or duplicate-key YAML, unknown/missing fields, unsupported schema versions, duplicate IDs, missing files, unknown related IDs, wrong category paths, broken local page links or heading anchors, and unsupported URL schemes. Source and output paths must remain inside their roots and must not traverse symbolic links.

These checks do not execute project examples, verify external URLs, infer documentation completeness, assess the correctness of a Diátaxis classification, or prove factual accuracy. Those are separate author review tasks.

## Preservation and recovery

`docs/.diataxis-generated.json` records the files and hashes owned by this builder. Keep it with generated files when committing or transferring a complete docs tree. The builder refuses an occupied output file it does not own and refuses to overwrite a generated file whose bytes were manually changed.

On a successful rebuild, only the listed generated outputs are replaced. Unchanged obsolete owned files are removed when pages or media leave the public set. Empty parent directories beneath `docs/site/` are then pruned, while `docs/site/` itself and directories containing other files remain. Unrelated handwritten files remain. Source Markdown, configuration, contributor instructions, and tooling are not overwritten by normal builds.

Work with one writer in a trusted local directory. File replacements are atomic individually; the whole build is not a filesystem transaction. Interruption can leave a partial set of outputs. Preserve any manual edits and inspect the ownership record before recovery. For a proven generated-only tree, restore the last consistent generated version or remove only the confirmed generated artifacts and ownership record, then rebuild. Do not delete the entire docs folder or an uninspected site directory to bypass a collision.

An ownership hash is a protection against accidental overwrites, not a security boundary against someone who can edit the workspace. Keep ordinary repository permissions and review practices.

## Extending the convention

For an established documentation framework, keep its canonical source and implement an equivalent export path as described in `references/existing-docs.md`. Do not claim the bundled CLI supports unimplemented adapters.

If you add application versions, localization, typed API fields, redirects, or richer structured steps, define and version the extension, update schemas and consumers together, and test round-trip equality. Do not add metadata fields that the current strict parser rejects. JSON/YAML full-text exports support retrieval, but they are not executable task plans or automatically generated API specifications.
