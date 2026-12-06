# C4 Architecture Skill for Claude

A [Claude Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)
for creating, reviewing and maintaining software architecture diagrams with the
[C4 model](https://c4model.com) by Simon Brown.

The skill teaches Claude to produce diagrams that are:

- **Accurate.** Every element and relationship is based on evidence from the
  codebase or the user's description. Anything inferred is listed as an
  assumption instead of being drawn as fact.
- **Self-describing.** Every diagram has a title and a legend. Every element
  shows its type, responsibility and technology. Every arrow points one way and
  says what it does.
- **Maintainable.** The diagrams are text files stored next to the code. With
  Structurizr DSL, the system is defined once and every view is drawn from that
  single model.

## What it covers

| Diagram | Scope | Typical audience |
|---|---|---|
| System Landscape | Whole organisation | Everyone |
| **System Context** (level 1) | One software system | Everyone, including non-technical people |
| **Container** (level 2) | One software system | Architects, developers, ops |
| **Component** (level 3) | One container | Developers of that container |
| Code (level 4) | One component | Usually skipped; generate it from the IDE instead |
| Dynamic | One scenario or flow | Developers, reviewers |
| Deployment | One environment | Ops, SRE, architects |

Supported notations:

| Notation | Best for |
|---|---|
| **Structurizr DSL** (default) | Several views of one system and long-lived docs |
| **Mermaid C4** | Diagrams that render directly in GitHub/GitLab Markdown |
| **C4-PlantUML** | Teams already using PlantUML, or work that needs fine layout control |

If a repository already uses one of these notations, the skill keeps using it.

## Usage modes

1. **Create.** Builds diagrams from a codebase ("document the architecture of
   this repo") or from a description ("draw a container diagram for a system
   with a React SPA, a Go API and Postgres").
2. **Review.** Critiques an existing diagram. Findings are grouped as
   *Incorrect*, *Unclear* and *Missing*, each with a concrete fix.
3. **Update.** Brings diagrams back in line with the code after a change, such
   as new services, removed dependencies or renamed components.

## Example prompts

```text
Create C4 context and container diagrams for this repository.
Draw a C4 container diagram in Mermaid for our checkout service so it renders in the README.
Review docs/architecture/workspace.dsl against the current code.
Add a deployment diagram for production based on the Terraform in infra/.
Show the "place order" flow as a C4 dynamic diagram.
We just added a notification worker that consumes Kafka events. Update the architecture diagrams.
```

The skill also triggers on related requests that don't mention C4, such as
"document the architecture", "draw boxes and arrows for this system" or "write
the architecture section of this RFC".

## Installation

### Claude Code (personal, all projects)

```powershell
Copy-Item -Recurse .\c4 "$HOME\.claude\skills\c4"
```

```bash
cp -r c4 ~/.claude/skills/c4
```

### Claude Code (one project, shared with the team via git)

```bash
mkdir -p .claude/skills && cp -r c4 .claude/skills/c4
```

### Claude.ai / Claude desktop app

Zip the `c4` folder with `SKILL.md` at the top level of the folder, then upload
it under **Settings → Capabilities → Skills**.

### Claude API / Agent SDK

Upload the folder as a custom skill through the Skills API, or place it in the
skills directory your agent loads. See the
[Agent Skills documentation](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview).

## Folder structure

```text
c4/
├── SKILL.md                         # Entry point: workflow, rules, when to read what
├── README.md                        # This file
├── references/
│   ├── c4-model.md                  # Abstractions, diagram types, notation rules, common mistakes
│   ├── codebase-discovery.md        # How to derive the model from a repository
│   ├── structurizr-dsl.md           # Structurizr DSL syntax, styling, deployment, export
│   ├── mermaid-c4.md                # Mermaid C4 syntax and complete examples
│   ├── plantuml-c4.md               # C4-PlantUML syntax and complete examples
│   └── review-checklist.md          # Quality checklist for creating and reviewing diagrams
├── assets/
│   ├── workspace-template.dsl       # Complete Structurizr workspace (all view types)
│   └── architecture-doc-template.md # Markdown architecture doc with Mermaid diagrams
└── scripts/
    └── c4_lint.py                   # Linter for DSL, Mermaid and PlantUML C4 sources
```

`SKILL.md` stays short. Claude opens the reference files only when a task needs
them. For example, it reads `structurizr-dsl.md` only when writing Structurizr
DSL.

## The linter

`scripts/c4_lint.py` checks C4 sources for structural and notation problems.
It needs only Python 3.9 or later and the standard library.

```bash
python scripts/c4_lint.py docs/architecture/                 # a directory, searched recursively
python scripts/c4_lint.py workspace.dsl architecture.md      # specific files
python scripts/c4_lint.py docs/ --strict                     # fail on warnings too (useful in CI)
python scripts/c4_lint.py docs/ --json                       # machine-readable output
python scripts/c4_lint.py docs/ --quiet --max-elements 15    # hide INFO, lower the size limit
```

**Inputs:** `.dsl`, `.mmd`/`.mermaid`, `.puml`/`.plantuml`/`.pu`/`.iuml`,
and `.md`/`.markdown`. In Markdown files, the linter checks fenced
` ```mermaid ` and ` ```plantuml ` blocks.

**What it checks:**

| Severity | Checks |
|---|---|
| ERROR | References to undefined elements, duplicate identifiers or view keys, relationships without a label, unclosed blocks |
| WARN | Missing title or legend, elements without a description, containers or components without a technology, vague labels ("uses", "calls"), relationships between processes with no protocol, two-way arrows, elements with no relationships, more than 20 elements in a diagram, levels mixed in one diagram, duplicate or self relationships, description and technology entered in the wrong order, Dynamic view steps with no matching model relationship, a workspace with no views, a missing C4-PlantUML `!include` |
| INFO | A description that only repeats the name, tags with no style, external systems not marked as external, deprecated syntax, views without a stable key |

**Exit codes:** `0` means no errors (warnings are allowed), `1` means errors
were found (or warnings, with `--strict`), and `2` means a usage error.

### Using it in CI

```yaml
# .github/workflows/architecture.yml
name: architecture-lint
on: [pull_request]
jobs:
  c4-lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: python .claude/skills/c4/scripts/c4_lint.py docs/architecture --strict
```

## Rendering diagrams

| Notation | How to render |
|---|---|
| Structurizr DSL | Run `docker run -it --rm -p 8080:8080 -v "$PWD/docs/architecture:/usr/local/structurizr" structurizr/structurizr local`, then open <http://localhost:8080>. To validate or export without the UI: `docker run --rm -v "$PWD/docs/architecture:/w" structurizr/structurizr validate -w /w/workspace.dsl`, or `... export -w /w/workspace.dsl -f plantuml/c4plantuml -o /w/export` (also `-f mermaid`). The older `structurizr/cli` and `structurizr/lite` images are deprecated. |
| Mermaid C4 | Renders natively in GitHub, GitLab, Azure DevOps, Notion and Obsidian. Locally, use `npx -p @mermaid-js/mermaid-cli mmdc -i diagram.mmd -o diagram.svg`. |
| C4-PlantUML | `docker run --rm -v "$PWD:/data" plantuml/plantuml -tsvg /data/docs/architecture/*.puml`, or a PlantUML IDE plugin. |

Tool names and options change over time. Check the
[Structurizr docs](https://docs.structurizr.com),
[Mermaid C4 docs](https://mermaid.js.org/syntax/c4.html) and
[C4-PlantUML](https://github.com/plantuml-stdlib/C4-PlantUML) for current details.

## Core rules the skill enforces

1. Default to a **System Context and a Container** diagram. Add Component,
   Dynamic and Deployment diagrams only when they add value.
2. **One level of abstraction and one scope per diagram.**
3. **Containers are units that run or are deployed on their own, or data
   stores.** Libraries, layers, "Kubernetes" and load balancers are not
   containers.
4. **Every arrow points one way and has a specific label.** From the Container
   level down, it also states its protocol.
5. **Every diagram has a title and a legend.** Colour is never the only way
   meaning is shown.
6. **No more than about 20 elements per diagram.** Split larger diagrams
   instead of cramming.
7. **Don't invent architecture.** Inferred facts go in an assumptions list.

## Further reading

- [c4model.com](https://c4model.com): the official C4 model website
- Simon Brown, *The C4 model for visualising software architecture* (Leanpub)
- [Structurizr DSL language reference](https://docs.structurizr.com/dsl/language)
- [C4-PlantUML](https://github.com/plantuml-stdlib/C4-PlantUML)
- [Mermaid C4 diagrams](https://mermaid.js.org/syntax/c4.html)
