# skills

A collection of [Agent Skills](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for Claude. Each skill is a folder of instructions, reference material, templates
and scripts. Claude loads a skill automatically when a task matches it.

Skills work in Claude Code, the Claude apps (Claude.ai and desktop) and the
Claude API / Agent SDK.

## Available skills

| Skill | Description |
|---|---|
| [**c4**](c4/) | Create, review and maintain software architecture diagrams with the [C4 model](https://c4model.com): System Context, Container, Component, Dynamic and Deployment views in Structurizr DSL, Mermaid or C4-PlantUML. Includes a linter for all three notations. |

## Installation

Clone the repository:

```bash
git clone https://github.com/deepcloudlabs/skills.git
cd skills
```

Then install the skills you want.

### Claude Code: personal (all your projects)

```powershell
Copy-Item -Recurse .\c4 "$HOME\.claude\skills\c4"
```

```bash
mkdir -p ~/.claude/skills && cp -r c4 ~/.claude/skills/
```

### Claude Code: one project (shared with your team through git)

```bash
mkdir -p /path/to/project/.claude/skills && cp -r c4 /path/to/project/.claude/skills/
```

Start a new Claude Code session so it picks up the skill.

### Claude.ai and the Claude desktop app

Zip the skill folder so that `SKILL.md` sits at the top level of the folder:

```powershell
Compress-Archive -Path .\c4 -DestinationPath c4.zip
```

```bash
zip -r c4.zip c4
```

Then upload the zip under **Settings → Capabilities → Skills**.

### Claude API / Agent SDK

Upload a skill folder as a custom skill through the Skills API, or point your
agent at a directory containing the skill folders. See the
[Agent Skills documentation](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview).

## Using a skill

You don't need to invoke a skill by name. Describe the task, and Claude loads
the matching skill based on its description:

```text
Create C4 context and container diagrams for this repository.
```

In Claude Code you can also call a skill directly, for example `/c4`.

## Repository layout

Every skill follows the same structure:

```text
<skill-name>/
├── SKILL.md        # Required: YAML front matter (name, description) + instructions
├── README.md       # Human-facing documentation for the skill
├── references/     # Detailed docs Claude reads only when needed
├── assets/         # Templates and other files used in the output
└── scripts/        # Executable helpers (validators, generators, …)
```

`SKILL.md` stays short. The front matter `description` decides when Claude uses
the skill, and the body says which reference file to read for which sub-task.
This keeps each skill cheap to load: details enter the context only when a task
needs them.

## Contributing a skill

1. Create a folder named after the skill in lowercase, kebab-case
   (for example `api-design`).
2. Add a `SKILL.md`:

   ```markdown
   ---
   name: api-design
   description: What the skill does and, specifically, when Claude should use it.
     Mention the phrases and situations that should trigger it.
   ---

   # API Design

   Workflow, rules and pointers to references/…
   ```

3. Keep `SKILL.md` under about 500 lines. Move long material into `references/`
   and say in `SKILL.md` when to read each file.
4. Make scripts self-contained, preferably with the standard library only.
   Document their usage and exit codes.
5. Add a `README.md` for humans, and add the skill to the
   [Available skills](#available-skills) table above.
6. Test the skill: install it locally, try realistic prompts, and check that it
   triggers when it should, and not when it shouldn't.

## License

[MIT](LICENSE) © 2026 Binnur KURT
