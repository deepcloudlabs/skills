---
name: c4
description: Create, review, and maintain software architecture diagrams using the C4 model (System Context, Container, Component, Code, plus System Landscape, Dynamic, and Deployment views). Use this skill whenever the user asks to document, visualize, diagram, or explain a system's architecture; mentions C4, Simon Brown, Structurizr, C4-PlantUML, or Mermaid C4; wants "architecture docs", "context diagram", "container diagram", "component diagram", "deployment diagram", or "boxes and arrows" for a codebase; asks to reverse-engineer the architecture of a repository; or wants an existing architecture diagram critiqued or updated after code changes. Also use it when writing architecture sections of design docs, RFCs, ADRs, or onboarding guides, even if the user does not say "C4".
---

# C4 Architecture Diagrams

The C4 model describes software architecture as a hierarchy of abstractions
(**software systems → containers → components → code**) shown through a small
set of views, each zoomed in one level from the previous one. Treat it like a
map: the System Context diagram is the country, the Component diagram is the
street. Each diagram should tell one story to one audience.

This skill produces diagrams that are **accurate** (grounded in evidence),
**self-describing** (readable without a narrator), and **maintainable** (one
model, many views, stored as text next to the code).

## Reference files

Read these as needed — not all at once:

| File | Read when |
|---|---|
| `references/c4-model.md` | Always skim once: abstractions, diagram types, notation rules, common mistakes |
| `references/codebase-discovery.md` | Deriving the architecture from a repository |
| `references/structurizr-dsl.md` | Writing Structurizr DSL (the default notation) |
| `references/mermaid-c4.md` | Writing Mermaid C4 (renders natively in GitHub/GitLab Markdown) |
| `references/plantuml-c4.md` | Writing C4-PlantUML |
| `references/review-checklist.md` | Reviewing a diagram (yours or the user's) before delivering |
| `assets/workspace-template.dsl` | Starting point for a new Structurizr workspace |
| `assets/architecture-doc-template.md` | Starting point for a Markdown architecture document with Mermaid diagrams |
| `scripts/c4_lint.py` | Lint DSL / Mermaid / PlantUML C4 sources for structural and notation issues |

## Workflow

### 1. Pin down scope, audience, and mode

Work out (ask only if it genuinely cannot be inferred):

- **Mode** — *create* new diagrams, *review* existing ones, or *update* them after a change.
- **Scope** — which software system is "in scope"? Everything else is a person or an external system.
- **Audience** — this decides the levels:

| Audience | Diagrams |
|---|---|
| Executives, product, non-technical stakeholders | System Context (maybe System Landscape) |
| Architects, ops, new engineers | System Context + Container (+ Deployment) |
| Developers working on one container | Component for that container (+ Dynamic for key flows) |

**Default when unspecified: System Context + Container.** These two give the
most value for the least maintenance. Add a Component diagram only for
containers that are complex enough to need it, and a Code diagram almost never
(generate it from the IDE instead). Add a Dynamic diagram for a flow the user
cares about, and a Deployment diagram when infrastructure or environments
matter.

### 2. Gather facts — do not invent architecture

- **From a codebase:** follow `references/codebase-discovery.md`. Deployment
  descriptors, build manifests, config, and client SDK usage reveal containers,
  external systems, and protocols far more reliably than folder names.
- **From a description:** extract people, systems, containers, and interactions
  from what the user said. Ask targeted questions for gaps that would change the
  picture (e.g. "Does the mobile app call the API directly or via a gateway?").
- **Mark anything inferred.** Unknown technology → leave it out or tag it
  `"Assumed"`; list assumptions explicitly in your response. A confident-looking
  diagram that is wrong is worse than an incomplete one.

### 3. Build the element inventory before drawing

Write a short inventory (in your head or in the response) — it makes the
diagrams consistent across levels:

```
People:            Customer, Support Agent
In-scope system:   Online Store
  Containers:      Web App (React SPA) · API (Kotlin, Spring Boot) · DB (PostgreSQL) · Worker (Kotlin)
External systems:  Payment Provider (Stripe), Email Service (SendGrid), Identity Provider (Auth0)
Key relationships: Customer → Web App: "Browses products and places orders using" [HTTPS]
                   API → Payment Provider: "Charges cards using" [HTTPS/REST]
```

Every element needs a **name**, a **type**, a one-sentence **description** of
its responsibility, and — for containers and components — a **technology**.
Every relationship needs a **specific verb phrase** and, from Container level
down, a **technology/protocol**.

### 4. Choose the notation

1. **Match what the repo already uses.** Look for `*.dsl`, `workspace.json`,
   `*.puml` with `C4_` includes, or Markdown with ` ```mermaid ` + `C4Context`.
2. Otherwise choose by need:

| Notation | Choose when | Trade-off |
|---|---|---|
| **Structurizr DSL** (default) | Multiple views, long-lived docs, consistency matters | Needs Structurizr tooling to render; can export to PlantUML/Mermaid |
| **Mermaid C4** | Must render inline in GitHub/GitLab/Markdown/Notion, ≤ ~15 elements | Experimental; manual layout; each diagram repeats its elements |
| **C4-PlantUML** | Existing PlantUML toolchain, need fine layout control | Needs PlantUML renderer; each diagram repeats its elements |

Structurizr DSL is the default because it is **model-based**: elements and
relationships are defined once and every view is a projection, so the Context
and Container diagrams can never disagree.

### 5. Write the diagrams

Follow the notation reference for syntax. Non-negotiable rules:

- **Title** on every diagram stating type and scope: `Container diagram for Online Store`.
- **Key/legend** shown (Structurizr renders it automatically; use `SHOW_LEGEND()` in PlantUML).
- **One abstraction level per diagram.** No components on a Container diagram,
  no containers of external systems on a Context diagram.
- **Containers are separately runnable/deployable units or data stores**
  (web app, API, SPA, mobile app, worker, database, bucket, queue/topic) —
  *not* libraries, layers, packages, or "microservices" as a vague cloud.
- **Relationships are unidirectional and labelled with intent**:
  `"Reads and writes order data using" [JDBC]`, not `"uses"`. Prefer the
  direction of the dependency/initiator. Avoid bidirectional arrows; draw two
  relationships if both directions matter.
- **≤ ~20 elements per diagram.** Split by boundary, use a System Landscape, or
  create one Component diagram per container instead of one mega-diagram.
- **External systems visually distinct** (grey) and labelled with who owns them
  when relevant.
- **Consistent names** across all diagrams and the codebase.
- **Database/queue shapes** for stores (`ContainerDb`, `ContainerQueue`, or the `Database` tag).

### 6. Validate

Run the linter on every file you produce or review:

```bash
python scripts/c4_lint.py path/to/workspace.dsl path/to/architecture.md
```

It accepts `.dsl`, `.puml`/`.plantuml`, `.mmd`, and `.md` (it extracts fenced
` ```mermaid ` / ` ```plantuml ` blocks). It checks for undefined references,
missing descriptions/technologies, vague or missing relationship labels,
orphan elements, bidirectional relationships, oversized diagrams, and missing
titles/legends. Fix all `ERROR`s; fix `WARN`s unless there is a stated reason.
Use `--strict` to fail on warnings, `--json` for machine-readable output.

Then walk through `references/review-checklist.md`. If a renderer is available
(`structurizr/structurizr validate`, `plantuml`, `mmdc`), render once to confirm the source
parses — say so if you could not render.

### 7. Deliver

- Save files where the project keeps docs (default `docs/architecture/`):
  `workspace.dsl` for Structurizr, `architecture.md` with Mermaid blocks, or
  `c4-<level>-<scope>.puml` for PlantUML.
- In the response, give for each diagram: one or two sentences on what it
  shows and who it is for, then **assumptions and open questions** as a list.
- Mention how to render (see notation reference) if the format needs tooling.

## Reviewing an existing diagram

1. Identify the intended level and audience; check the diagram commits to one.
2. Run `scripts/c4_lint.py` if it is in a supported text format.
3. Apply `references/review-checklist.md`; also check against the code if
   available (missing containers, stale technologies, relationships that no
   longer exist).
4. Report findings grouped as **Incorrect** (doesn't match reality),
   **Unclear** (notation/labelling problems), **Missing** (important elements or
   flows absent) — each with a concrete fix. Offer a corrected version.

## Updating diagrams after a change

Diff the change against the model: new deployables → containers; new outbound
clients/SDKs → external systems + relationships; removed services → delete
elements *and* their relationships; renamed things → rename everywhere.
In Structurizr DSL edit the model once; in Mermaid/PlantUML update every
diagram that shows the element. Re-run the linter.
