---
id: rebuild
title: Rebuild these docs
type: how-to
summary: Update a reviewed page and check the generated site and exports before committing.
audience: [maintainers]
status: verified
sources: [SKILL.md, scripts/docs.py, assets/requirements.txt, scripts/docs_hook.py]
related: [generator-commands]
---

# Rebuild these docs

Work from the repository root with Python 3.10 or later and the packages in `docs/_tooling/requirements.txt` installed. The commands use `python` for that interpreter.

1. Find the page in `docs/docs.yaml`. Edit the listed Markdown file under `docs/` and keep its ID stable.
2. Check affected claims against the repository files in `sources`. Run any changed examples. Use `needs-review` while checks are pending and `verified` once they pass.
3. Run each command in order. Stop on the first error.

```sh
python docs/_tooling/docs.py validate --repo . --strict
python docs/_tooling/docs.py build --repo . --strict
python docs/_tooling/docs.py build --repo . --strict --check
```

The last command checks the generated files without writing. Open `docs/site/index.html` and follow the link to the edited page. Confirm the text matches your source. Keep the generated exports, site and `docs/.diataxis-generated.json` together in the commit.

If the builder reports a manually edited output, preserve the edit and compare it with the source. Transfer intended text changes to Markdown and restore the matching generated file from the same revision as the ownership record before rebuilding.

## Check an automatic update

When the optional `scripts/docs_hook.py` command is registered for both `UserPromptSubmit` and `Stop` in Codex or Claude Code, the first event records a fingerprint of Git status and changed file metadata. At completion, a different fingerprint asks the agent to review the task, update affected docs and verify the result. An unchanged fingerprint skips the review. Outside Git, a working directory containing `docs/` or `README.md` can trigger a review on every task.

Check the agent's report and inspect the resulting diff. If the agent could not rebuild, run the commands above. The hook requests one review and skips an active stop continuation. It grants no permission to commit, push or publish.
