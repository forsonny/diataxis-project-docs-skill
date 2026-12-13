# Apply Diátaxis to project documentation

Read this reference when choosing a page type, reviewing mixed content, or adapting an existing documentation set. The four modes and writing principles below come from the official sources listed at the end. File names, frontmatter, exports, and checks are conventions of this skill, not requirements imposed by Diátaxis.

## Contents

- Choose the reader's need
- Write for one primary purpose
- Review each mode
- Improve existing documentation
- Sources

## Choose the reader's need

Ask what the reader is trying to do now, then use the two distinctions in the Diátaxis compass: action or knowledge, and learning or working. [S1]

| Reader's need | Activity | Purpose | Page type | Example topic |
| --- | --- | --- | --- | --- |
| Learn through a guided exercise | Action | Learning | `tutorial` | Build a first working example |
| Complete a particular task | Action | Working | `how-to` | Configure a supported deployment target |
| Look up precise facts | Knowledge | Working | `reference` | Configuration keys and defaults |
| Understand context and reasoning | Knowledge | Learning | `explanation` | Why the system separates these responsibilities |

Choose by reader need rather than a title alone. A page called “Getting started” might be a tutorial, installation instructions, or an index. A procedure becomes a tutorial through its learning purpose, not merely through numbered steps. [S1]

The package's `index` type is a navigation convention. It is not a fifth Diátaxis mode. An index connects readers with pages that meet their needs without becoming a long combined manual.

## Write for one primary purpose

Give each page a clear primary need. Move a substantial change of purpose to a linked page. Readers can enter the documentation through any mode and move between modes as their needs change; the categories are not a required reading sequence. [S6]

Keep context necessary for the immediate action close to that action. Move extended rationale, exhaustive option lists, and alternative learning paths out of a procedural page. A short usage example can belong in reference when it illustrates documented behavior. Split for reader needs, not for arbitrary paragraph counts. [S2][S3][S4]

For this skill, connect pages in two ways: relative Markdown links for readers and stable page IDs in `related` for agents. The frontmatter `sources` field records inspected repository files supporting factual claims. Do not turn a related document into evidence for an implementation claim without checking it.

## Review each mode

### Tutorial

A tutorial teaches through a bounded practical exercise. Pick a concrete result, guide a learner through a dependable route, and show recognizable outcomes along the way. Resolve unnecessary choices for the learner. Keep explanations brief and offer deeper reading after the activity. [S2]

Review questions:

- Is the learning goal distinct from the thing being built?
- Are prerequisites, starting state, actions, and observed results clear?
- Can a newcomer follow the selected route without making expert decisions?
- Does each step support the lesson?

Use `assets/templates/tutorial.md`. Run the example in an appropriate environment before describing it as verified. State any steps that could not be exercised.

### How-to guide

A how-to guide helps a reader who already understands the relevant basics complete a particular real task. Start with that goal. Include branches when real situations require them, with conditions that tell the reader which route applies. Keep the instructions focused on the result. [S3]

Review questions:

- Does the title identify an actual task or problem?
- Are necessary assumptions and starting conditions explicit?
- Do branches serve the task rather than enumerate every product feature?
- Can the reader recognize success and recover from likely failures?

Use `assets/templates/how-to.md`. Verify commands, paths, and expected changes against the repository. Document destructive effects before the relevant action.

### Reference

Reference describes the product precisely and consistently. Organize it around the entities being documented, such as commands, configuration sections, or interfaces. Record facts a reader needs to consult: names, types, defaults, requirements, returns, errors, and limits where applicable. Examples should illustrate those facts. [S4]

Review questions:

- Does the organization reflect the documented system?
- Are comparable entities described with the same fields?
- Are absent defaults distinguished from unknown defaults?
- Can every behavior claim be traced to inspected evidence?

Use `assets/templates/reference.md`. Generate reference from existing authoritative schemas or source tooling when that preserves meaning. Generated reference does not replace the other modes.

### Explanation

Explanation develops understanding of a bounded topic. Connect concepts, describe relevant context, and discuss reasons, constraints, and alternatives. A useful starting question is why the system takes a particular approach. Different perspectives can belong here when their basis is clear. [S5]

Review questions:

- Does the page answer a meaningful conceptual question?
- Are relationships and tradeoffs explained rather than merely listed?
- Are documented decisions separated from inferred reasons?
- Does the page stay focused instead of becoming an installation guide?

Use `assets/templates/explanation.md`. If the repository reveals a design but not its motivation, describe the design and label any interpretation as an inference.

## Improve existing documentation

Diátaxis supports iterative improvements, not a requirement to fill four buckets. Start with a specific reader problem or a page already at hand. Assess its purpose, make a concrete improvement, then repeat. Add category directories and navigation entries when real content needs them. Do not create empty published sections or invent pages to satisfy a category quota. [S7]

For this skill, preserve existing URLs and working navigation unless a migration is needed. When moving a page, update inbound links and record any redirect requirements. Keep unsupported statements as review issues rather than polishing them into apparent certainty. These are project maintenance choices, not additional Diátaxis modes.

## Sources

Official Diátaxis documentation checked on 2026-12-13. These references are paraphrased in original wording. Recheck the official pages when changing the framework guidance.

[S1] The compass

https://diataxis.fr/compass/

[S2] Tutorials

https://diataxis.fr/tutorials/

[S3] How-to guides

https://diataxis.fr/how-to-guides/

[S4] Reference

https://diataxis.fr/reference/

[S5] Explanation

https://diataxis.fr/explanation/

[S6] The map

https://diataxis.fr/map/

[S7] Diátaxis as a guide to work

https://diataxis.fr/how-to-use-diataxis/
