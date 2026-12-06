# C4 Diagram Review Checklist

Use for your own output before delivering, and for critiquing someone else's
diagram. Report problems as **Incorrect / Unclear / Missing**, each with a fix.

## General
- [ ] Has a **title** naming diagram type and scope ("Container diagram for X").
- [ ] Has a **key/legend**; every colour, shape, line style, border style and acronym is explained.
- [ ] Commits to **one level of abstraction** and **one scope**.
- [ ] Audience is clear and the level of detail suits them.
- [ ] ≤ ~20 elements; no crossing-line spaghetti. Otherwise split.
- [ ] Readable in black-and-white (meaning not carried by colour alone).
- [ ] Names are consistent with other diagrams and with the code/infra.

## Elements
- [ ] Every element shows its **type** (Person / Software System / Container / Component, external or not).
- [ ] Every element has a short **description** of its responsibility (not just a restated name).
- [ ] Every container and component has a **technology** (language/framework/product).
- [ ] Containers are genuinely runnable/deployable units or data stores — no libraries, layers, "Kubernetes", "AWS", load balancers.
- [ ] Data stores use the database/queue shape.
- [ ] External systems/people are visually distinct and do not show their internals.
- [ ] No orphan elements (each element participates in at least one relationship, or its presence is explained).
- [ ] Every container belongs to exactly one software system (no ownerless shared databases).

## Relationships
- [ ] Every line is **unidirectional** (or bidirectionality is explicitly justified).
- [ ] Every line has a **specific description** that reads as a sentence `source <label> destination` — no "uses", "calls", "data", blank labels.
- [ ] Container-level and below: every line states **technology/protocol** (HTTPS/JSON, gRPC, JDBC, AMQP, …).
- [ ] Direction matches who initiates (consumers point at the queue they read from; webhooks point from the sender).
- [ ] Sync vs async is distinguishable (line style or technology) where it matters.
- [ ] No duplicate lines between the same pair saying the same thing.

## Per diagram type
- **System Context:** exactly one in-scope system; no containers, no infra; all users and dependencies present.
- **Container:** system boundary drawn; every container from the inventory present; external elements connect to the specific container they talk to.
- **Component:** container boundary drawn; components cohesive (5–15); connected containers/systems shown outside the boundary.
- **Dynamic:** one scenario; steps numbered; every step corresponds to a real relationship.
- **Deployment:** one environment named in title; container *instances* inside deployment nodes; replica counts shown where relevant; infrastructure nodes (LB, DNS, firewall) included when they matter.

## Accuracy (when code/infra is available)
- [ ] Every container maps to a build/deploy artefact you can point to.
- [ ] Every external system maps to an SDK/client/config entry or documented integration.
- [ ] Technologies and versions match manifests.
- [ ] Nothing in the diagram was removed from the code; nothing new in the code is missing from the diagram.
- [ ] Assumptions are listed, not silently drawn as fact.
