# The C4 Model — Reference

## Contents
1. Abstractions
2. Core diagrams (levels 1–4)
3. Supplementary diagrams
4. Notation rules
5. Deciding "is this a container?"
6. Common mistakes

---

## 1. Abstractions

| Abstraction | What it is | Examples | Not this |
|---|---|---|---|
| **Person** | A human user role, actor, persona, or group | Customer, Back-office Clerk, On-call Engineer | Individual named people (unless that is the point) |
| **Software System** | The highest-level unit that delivers value to users; usually owned by one team; the thing you are describing or something it depends on | Online Store, Payment Provider, HR System | A single microservice (usually a container), a product suite (usually several systems) |
| **Container** | A separately runnable/deployable application or data store *inside* a software system. Something must be running for the system to work | Server-side web app, SPA, mobile app, desktop app, CLI, serverless function, batch job, worker, database schema, blob bucket, message topic/queue, file system | Docker container (coincidental name clash), library, JAR, namespace, layer, module |
| **Component** | A grouping of related functionality behind a well-defined interface *inside* one container; not separately deployable | `OrderController`, `PaymentService`, `CustomerRepository`, "Fraud Rules Engine" module | A single trivial class; a folder with no cohesive responsibility |
| **Code** | Classes, interfaces, functions, tables implementing a component | UML class diagram, ER diagram | — |

**Relationship** — a unidirectional interaction between two elements, with a
description (what/why) and, from Container level down, a technology/protocol.

**Boundaries** group elements: the software-system boundary on a Container
diagram, the container boundary on a Component diagram, and optionally an
enterprise/organisation boundary or a `group` for teams/domains.

## 2. Core diagrams

### Level 1 — System Context
- **Scope:** one software system.
- **Shows:** the system as a single box in the centre, the people who use it, and the external software systems it interacts with.
- **Audience:** everyone, including non-technical people.
- **Rules:** no containers, no technologies required, no protocols required. Focus on people and systems, not tech.
- **Answer it gives:** "What is this system, who uses it, and what does it depend on?"

### Level 2 — Container
- **Scope:** one software system.
- **Shows:** the containers inside the system boundary, plus the people and external systems connected *directly* to those containers.
- **Audience:** technical people inside and outside the team, including ops.
- **Rules:** every container has a technology; every relationship has a protocol (HTTPS/JSON, gRPC, JDBC, AMQP, SQL, file I/O…). External systems stay as single boxes.
- **Answer it gives:** "What are the major technical building blocks, and how do they communicate?"

### Level 3 — Component
- **Scope:** one container.
- **Shows:** the components inside the container boundary, plus the other containers, people, and external systems they connect to.
- **Audience:** architects and developers of that container.
- **Rules:** only draw for containers where it adds value; one diagram per container; keep it automatable (generate from code if possible).
- **Answer it gives:** "How is this container structured, and where does each responsibility live?"

### Level 4 — Code
- **Scope:** one component.
- **Shows:** classes/interfaces/tables (UML class or ER diagram).
- **Recommendation:** usually skip. Generate on demand from the IDE or DB tooling; hand-drawn code diagrams rot instantly.

## 3. Supplementary diagrams

| Diagram | Scope | Use for |
|---|---|---|
| **System Landscape** | An enterprise/organisation | A map of *all* systems and people, without a single focal system. Great entry point for a portfolio. |
| **Dynamic** | An enterprise, system, or container | One runtime scenario (use case, user story, request flow) with **numbered** interactions. Collaboration-style (boxes) or sequence-style. Keep to one feature/flow. |
| **Deployment** | One or more systems in **one environment** (dev, staging, prod) | How container *instances* map to infrastructure: deployment nodes (regions, clusters, VMs, pods, PaaS services, browsers, devices) and infrastructure nodes (load balancers, DNS, firewalls). |

## 4. Notation rules

C4 is notation-independent; these rules make any notation readable:

1. **Every diagram has a title** naming type and scope.
2. **Every diagram has a key/legend** explaining shapes, colours, line styles, and acronyms.
3. **Every element shows its type** explicitly: `[Person]`, `[Software System]`, `[Container: Java, Spring Boot]`, `[Component: Spring Bean]`.
4. **Every element has a short description** of its responsibility (one sentence).
5. **Every line is unidirectional** and labelled with a specific description consistent with its direction; container/component-level lines also state technology.
6. **Acronyms and jargon are explained** in the key or avoided.
7. **Colour and shape are supplementary**, never the only carrier of meaning (legend + text type labels). Conventional palette: Person `#08427b`, Software System `#1168bd`, Container `#438dd5`, Component `#85bbf0`, External `#999999`.
8. **Shapes:** cylinder for databases, pipe/queue for queues/topics, person shape for people, browser/mobile shapes optional for front-ends.

### Writing good relationship labels
Phrase from the source's perspective, and read it as `<source> <label> <destination>`:

| Weak | Strong |
|---|---|
| `uses` | `Places orders using` |
| `calls` | `Fetches customer profiles from` |
| `data` | `Publishes OrderPlaced events to` |
| `read/write` | `Reads from and writes order data to` |
| `HTTP` (as label) | label `Makes payment requests to`, technology `HTTPS/JSON` |

For async messaging prefer drawing producer → topic container → consumer, rather
than a direct arrow labelled "via Kafka", **when the broker/topic is part of your
system**. If the broker is shared infrastructure, a direct arrow with technology
`Kafka topic: orders` is acceptable.

## 5. Is this a container?

Ask in order:
1. Does it run in its own process/runtime, or is it a separate data store? → **container**.
2. Is it deployed independently (own pipeline/artefact/image/function)? → **container**.
3. Is it a library, module, package, or layer linked into something else? → **component** (or not shown).
4. Is it infrastructure that merely hosts things (Kubernetes, VM, API gateway product, load balancer)? → **deployment node / infrastructure node** on a Deployment diagram, not a container. Exception: if the gateway/proxy contains *your* logic or config that matters to readers, show it as a container.
5. Is it owned and run by another team/company? → **external software system**, even if it runs in your cluster.

A **microservice** is usually a container (single-team system) or a software
system (when each service is owned by a separate team and has its own
containers, e.g. API + database). Pick one interpretation and apply it
consistently.

## 6. Common mistakes

- Mixing levels (components and containers on one diagram; showing an external system's internals).
- Labelling relationships "uses" or leaving them blank.
- Bidirectional arrows hiding which side initiates.
- Missing technology on containers/relationships at Container level.
- Treating "Kubernetes", "AWS", or "the cloud" as a container.
- Drawing a shared database as belonging to no system — every container belongs to exactly one system.
- One diagram trying to show everything (> 20 elements); split instead.
- Inconsistent names across levels (`Order API` vs `Orders Service`).
- Showing infrastructure (load balancers, firewalls) on Container diagrams — that belongs on Deployment diagrams.
- No legend, no title, unexplained colours or acronyms.
- Hand-maintained Component/Code diagrams for every container — they go stale. Be selective.
