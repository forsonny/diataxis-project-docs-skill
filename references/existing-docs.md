# Work with existing documentation

Read this reference before modifying an existing `docs/` directory or replacing a documentation build. Preserve the project's working conventions and links. The bundled generator is a default for new or compatible Markdown projects, not a mandatory migration.

## Select an integration route

| Observed project | Route |
| --- | --- |
| No documentation folder | Initialize the bundled structure and author evidence-backed pages. |
| Plain Markdown with no generator | Inspect file names and links. Add metadata and an explicit config for selected pages; copy the bundled tooling only into a new, unoccupied tooling location. |
| Existing static documentation framework | Keep its source language, navigation, theme, extensions, and build. Apply Diátaxis to content and generate compatible machine exports from the same canonical source. |
| Mixed MDX, reStructuredText, notebooks, or another source format | Use the existing parser/build. Produce faithful Markdown exports if Markdown is a required deliverable. Record unsupported constructs and losses. Do not feed that syntax to a plain Markdown parser and claim equivalence. |
| Existing files occupy a generated destination | Inspect ownership and choose a compatible destination or an explicit migration. The bundled generator refuses unowned collisions. Preserve the existing files. |

## Adopt the bundled builder into plain Markdown

Inspect the planned destinations first: `docs/docs.yaml`, `docs/_tooling/`, the four export files, `docs/site/`, and the generator's ownership record. Preserve any file already there. Do not call `init` against an existing directory.

When the destinations are unoccupied, copy `scripts/docs.py` to `docs/_tooling/docs.py`, `assets/requirements.txt` to `docs/_tooling/requirements.txt`, and the `assets/site/`, `assets/schemas/`, and `assets/templates/` directories to the corresponding `_tooling/` paths. Create configuration and page frontmatter according to `output-contract.md`. Keep the explicit page list limited to intended public documentation. The category folders should contain those listed pages; validation warns about unlisted Markdown files there. Keep private authoring notes elsewhere. Include one level-1 heading per page and document literal template syntax in code blocks or inline code.

Use `python3 docs/_tooling/docs.py` from the repository root for `validate`, `build`, and `build --strict --check`. The copied requirements declare compatible dependency ranges. Add contributor instructions covering `docs/_tooling/templates/`, the metadata contract, strict warnings, and the preservation rules in `output-contract.md`.

Use the default category paths only when the move is appropriate. The bundled builder checks page type against its supported layout. If preserving existing URLs requires a different layout, retain the current builder or implement and test an adapter instead of renaming every page automatically.

Validate before building. An initial draft may report incomplete pages. Resolve metadata and link issues before replacing a working published site. Build in the authorized local workspace and inspect the result.

## Preserve one content authority

Do not maintain two manually edited copies of each page. Choose the existing canonical source, then derive every additional format. Use shared records or the framework's parsed content when possible. If a third-party framework already emits HTML, keep that output and add full-content JSON/YAML exports from its canonical pages.

An adapter must preserve stable page IDs, titles, summaries, Diátaxis types, audience, review status, evidence paths, related IDs, canonical source paths, headings, and full content. Carry the schema version and generation provenance. Produce equivalent JSON and YAML values. Keep machine and human navigation aligned and validate internal links after rendering.

Framework-specific directives, components, includes, diagrams, math, and executable notebooks may need specialized handling. A Markdown export must preserve their meaning through text, a supported rendering, or an explicitly documented limitation. Do not silently drop them.

## Migrate in small steps

Improve the content in place when possible. When splitting a mixed page, leave a brief orientation and links, move the substantial material to the relevant purpose, and update incoming links. Preserve an old URL with a project-native redirect when the hosting framework supports it. A static Markdown rename alone does not create a redirect.

Review the diff for deleted content, changed public URLs, dropped navigation entries, and unrelated theme or dependency changes. Keep migration notes out of end-user pages unless the move itself affects users.

## Complete the handoff

State which builder remains in use, how to regenerate machine exports and the human site, which files are canonical, and what was verified. If an adapter was only specified, say that it remains unimplemented. Successful validation of the bundled builder is not evidence that an untested framework adapter works.
