# ![Diátaxis Project Docs](assets/banner.svg)

[![Latest release](https://img.shields.io/github/v/release/forsonny/diataxis-project-docs-skill?color=2563eb)](https://github.com/forsonny/diataxis-project-docs-skill/releases/latest)
[![Package publishing status](https://img.shields.io/github/actions/workflow/status/forsonny/diataxis-project-docs-skill/package.yml?label=package)](https://github.com/forsonny/diataxis-project-docs-skill/actions/workflows/package.yml)
[![Agent Skills: SKILL.md](https://img.shields.io/badge/Agent%20Skills-SKILL.md-087e76)](SKILL.md)
[![Python 3.10 or later](https://img.shields.io/badge/Python-3.10%2B-2563eb)](#build-a-standalone-site)
[![Apache 2.0 license](https://img.shields.io/badge/license-Apache--2.0-64748b)](LICENSE)

Give your coding agent a way to write and maintain documentation from the code it can inspect. The skill guides the agent through checking commands, reading tests, writing for a specific reader, and verifying examples. You can use it with an existing documentation site or start a Markdown project with the bundled Python generator.

**[Install](#install) | [Try it](#try-it) | [Browse the example](docs/index.md) | [Configure automatic reviews](#optional-automatic-reviews)**

## Install

Choose one installation method. The skill name is `diataxis-project-docs`. The GitHub repository name ends in `-skill`.

### Install with the Skills CLI

Run this from the project you want to document. You need Git, Node.js with `npx`, and access to the source repository. The [Skills CLI](https://github.com/vercel-labs/skills) version tested here, 1.10.1, requires Node.js 22.20.0 or later.

```sh
npx skills add forsonny/diataxis-project-docs-skill --skill diataxis-project-docs -a codex claude-code --copy
npx skills list
```

Look for `diataxis-project-docs` in the list. The command installs project-local copies for Codex and Claude Code. To use a different agent, replace the names after `-a` with one or more IDs from the table.

| Agent | CLI ID | Project skill directory |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `codex` | `.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude-code` | `.claude/skills/` |
| [Cursor](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) | `cursor` | `.agents/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `gemini-cli` | `.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `github-copilot` | `.agents/skills/` |
| [OpenCode](https://opencode.ai/docs/skills) | `opencode` | `.agents/skills/` |

For a personal installation across projects, use the global option instead. This example installs into `~/.agents/skills/` and `~/.claude/skills/`.

```sh
npx skills add forsonny/diataxis-project-docs-skill --skill diataxis-project-docs -a codex claude-code --copy -g
npx skills list -g
```

**For teams**, review and commit the project’s `skills-lock.json` if you want teammates to restore the selection. Run `npx skills install` from a checkout containing that file. The CLI restores into `.agents/skills/`. To create a separate Claude Code copy, run the project install command with `-a claude-code --copy`.

### Install a specific release

Download `diataxis-project-docs-1.0.0.zip` and `SHA256SUMS.txt` from [release v1.0.0](https://github.com/forsonny/diataxis-project-docs-skill/releases/tag/v1.0.0). Compare the ZIP's SHA-256 digest with the checksum before extracting it. Place the enclosed `diataxis-project-docs` folder directly inside your agent's skill directory from the table above.

The [GitHub Packages distribution](https://github.com/forsonny/diataxis-project-docs-skill/pkgs/npm/diataxis-project-docs) is `@forsonny/diataxis-project-docs@1.0.0` on `https://npm.pkg.github.com`. Registry access requires authentication. The release ZIP is available without signing in.

### Install manually with the Agent Skills layout

For a client that reads the [Agent Skills specification](https://agentskills.io/specification), create a directory named `diataxis-project-docs` inside its skill directory. Copy the following files and folders from this repository into it. Preserve their relative paths.

```text
diataxis-project-docs/
  SKILL.md
  LICENSE
  agents/
  assets/
  references/
  scripts/
```

For example, Codex should find `.agents/skills/diataxis-project-docs/SKILL.md`. Claude Code should find `.claude/skills/diataxis-project-docs/SKILL.md`. Copying only the instruction file leaves the agent without its templates, schemas and generator.

## Try it

Start a new session in the target project. In Codex, type `$diataxis-project-docs`. In Claude Code, type `/diataxis-project-docs`. Follow the skill name with a task, or ask your agent in plain language.

> Use diataxis-project-docs to write a first-run tutorial for this repository. Check the prerequisites and run the smallest safe example. Show the expected output. Preserve the existing documentation framework and flag anything you could not verify.

For a read-only first pass, try this request.

> Use diataxis-project-docs to compare the setup guide with the current CLI and tests. Report stale commands with evidence. Do not edit files.

The skill follows [Diátaxis](https://diataxis.fr/). Ask for a **tutorial** to teach a first success, a **how-to guide** to complete a task, **reference** to look up precise options, or **explanation** to understand a design. A project only needs pages that serve its readers.

## Build a standalone site

The bundled generator uses Python 3.10 or later. The agent authors the pages. The generator checks their structure and builds the site and exports. Projects with an existing documentation system can [keep their current builder](references/existing-docs.md).

For a project **without a `docs/` directory**, activate a Python environment and run these commands from the project root. They assume a project-local Codex installation. For Claude Code alone, replace `.agents` with `.claude`. Use `python3` if that is your interpreter’s name.

```sh
python -m pip install -r .agents/skills/diataxis-project-docs/assets/requirements.txt
python .agents/skills/diataxis-project-docs/scripts/docs.py init --repo . --project "Example project"
python docs/_tooling/docs.py build --repo .
```

Replace `Example project` with your project name. Open `docs/site/index.html` locally. A draft warning is expected. Initialization refuses an existing `docs/` directory and copies the build tools into `docs/_tooling/` so future builds can run independently.

Ask the agent to replace the draft with checked content. Edit Markdown and register pages in `docs/docs.yaml`. Once the pages are reviewed, run these checks in order.

```sh
python docs/_tooling/docs.py validate --repo . --strict
python docs/_tooling/docs.py build --repo . --strict
python docs/_tooling/docs.py build --repo . --strict --check
```

| Output | Use |
| --- | --- |
| [Markdown](docs/index.md) and [page list](docs/docs.yaml) | Edit the canonical content and navigation. |
| [Manifest](docs/manifest.json) | Find pages by stable ID, summary, heading or evidence path. |
| [Full content](docs/content.json) | Read complete Markdown bodies. Both exports also come in YAML. |
| [Standalone site](docs/site/) | Open the local index in a browser. Keep the directory together for navigation, search and downloads. |

**Before publishing**, inspect every listed page, its evidence paths and linked media. The site includes downloadable Markdown and full exports. Strict validation checks metadata, local links and authoring warnings. Verify factual claims, external links and example commands separately.

## Optional automatic reviews

Installing the skill leaves hooks disabled unless you configure them separately. For [Codex](https://developers.openai.com/codex/hooks/) or [Claude Code](https://code.claude.com/docs/en/hooks), review [the hook script](scripts/docs_hook.py) before enabling it. Use a trusted copy outside repositories that other people can modify.

1. Locate your installed `scripts/docs_hook.py` and Python executable. Use absolute paths and confirm Git is available.
2. Add the following entries to your user configuration in `~/.codex/hooks.json` or `~/.claude/settings.json`. Replace both example paths in both commands. If the events already exist, append each group to its existing array. Preserve your other settings.
3. Start a new session. In Codex, open `/hooks` and review and trust both entries.

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          { "type": "command", "command": "/usr/bin/python3 /opt/diataxis-project-docs/scripts/docs_hook.py", "timeout": 20 }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "/usr/bin/python3 /opt/diataxis-project-docs/scripts/docs_hook.py", "timeout": 20 }
        ]
      }
    ]
  }
}
```

At prompt submission, the hook saves a fingerprint of Git status and changed-file metadata. When the agent finishes, a changed fingerprint requests one review. The agent checks the task’s impact, updates affected pages and verifies the result within the task’s permissions. The hook skips an active stop continuation. Outside Git, a directory with `docs/` or `README.md` can trigger a review every time.

Check the resulting diff. The hook does not authorize commits, pushes or deployment. To disable the review, remove only the two groups you added.

## Working on this repository

This repository includes [its own documentation](docs/index.md). See the [rebuild guide](docs/how-to/rebuild.md), [command reference](docs/reference/commands.md) and [format and recovery contract](references/output-contract.md).

From the repository root, run the Python and site search tests with Python and Node.js installed.

```sh
python -m pip install -r scripts/requirements-test.txt
python -m unittest discover -s scripts -p "test_*.py"
node --test scripts/test_site_search.js
```

## License

Licensed under the [Apache License, Version 2.0](LICENSE).
