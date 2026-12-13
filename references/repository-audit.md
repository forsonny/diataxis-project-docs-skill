# Inspect the repository before documenting it

Use this reference during the first pass through an unfamiliar project and when a change could make documentation stale. The goal is a small evidence inventory that makes writing accurate. Do not turn the inventory into a second documentation system.

## Read the visible contract first

Read applicable project instructions, the README, package manifests, lockfiles, supported runtime declarations, public entry points, CLI help, example configuration, tests, and build scripts. Inspect only paths relevant to the requested audience and task. Use `rg --files` and targeted text searches when available.

Identify whether the project is a library, CLI, service, application, data project, or a combination. Inspect existing documentation tooling before choosing a new one. Do not infer the supported runtime from the runtime available in the current shell.

Record a short working table outside the published pages:

| Reader task or interface | Evidence inspected | Page to create or update | Remaining uncertainty |
| --- | --- | --- | --- |
| Install and run a minimal example | Actual package manifest, entry point, and executed example | Tutorial | Record an untested platform if relevant |
| Complete an existing user's task | Relevant public interface and supporting tests | How-to | Record any branch not exercised |
| Look up options or configuration | Parser, schema, types, and defaults in implementation | Reference | Record discrepancies with old prose |
| Understand a design choice | Design record, maintained comments, or observed code structure | Explanation | Separate inferred tradeoffs from recorded rationale |

These rows are examples of evidence selection, not claims that every project needs these pages.

## Separate observation from deduction

Use source files to establish exact public names, accepted inputs, defaults, return values, errors, file formats, and state changes. Use tests and safe examples to check representative behavior. A test name alone does not establish what it asserts.

If implementation and older documentation disagree, describe what the checked version does and flag the disagreement. Do not quietly edit the application to make the documentation true. If intent is ambiguous, preserve the distinction between observed behavior and intended behavior.

Explain a design's actual structure directly. Attribute historical motives only when a design record or maintainer statement supports them. Label a deduction as an inference. Avoid confident stories about why a dependency or architecture was chosen.

## Check examples safely

Use a temporary directory and synthetic, non-sensitive data. Inspect scripts before invoking them. Prefer the documented public entry point over reaching into private internals. Record the working directory, runtime, relevant dependency version, exact command, and observable output when they affect reproducibility.

Do not run commands that deploy, send messages, incur charges, change credentials, delete user data, or write to production just to verify prose. Existing authorization still applies. Mark the unexecuted step and finish other pages instead of blocking the entire documentation task.

Use realistic example values clearly identified as examples. Include cleanup for files or processes the reader creates. Never copy credentials or personal records into documentation, fixtures, exports, or screenshots.

## Choose meaningful coverage

Start from the user's stated goal and the public surface. Include common errors where the implementation establishes them. Document internal architecture only when the intended reader needs it. Avoid duplicating entire source files or generated dependency inventories.

For comprehensive documentation, account for public interfaces and major workflows. For a small requested improvement, complete that improvement and its links. Do not create a tutorial, how-to, reference, and explanation merely because four categories exist.

## Review after a code change

Map changed public symbols, CLI options, defaults, schemas, and workflows to page `sources` and stable IDs. A matching source path identifies a review candidate; it does not establish that a page is stale. Read the relevant change and update affected claims.

Keep the evidence path list small and specific. It should help the next agent find the implementation, not merely list the whole repository. If an evidence file moves, update the path. If a page's example was not rerun after a relevant behavior change, use `needs-review` and state what still needs checking.
