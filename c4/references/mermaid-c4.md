# Mermaid C4 — Reference

Mermaid's C4 support renders inline in GitHub, GitLab, Azure DevOps, Notion,
Obsidian, and most Markdown viewers. Its syntax is compatible with C4-PlantUML
macros, but it is still marked **experimental**: layout is driven by statement
order (no auto-layout engine), and some PlantUML features are missing.
Keep Mermaid C4 diagrams small (≤ ~15 elements).

## Contents
1. Diagram types
2. Elements
3. Boundaries
4. Relationships
5. Layout and styling
6. Full examples
7. Gotchas

---

## 1. Diagram types

The first line inside the fenced block selects the type:

| Keyword | C4 diagram |
|---|---|
| `C4Context` | System Context / System Landscape |
| `C4Container` | Container |
| `C4Component` | Component |
| `C4Dynamic` | Dynamic |
| `C4Deployment` | Deployment |

Follow with `title <text>` on the next line.

## 2. Elements

Arguments are positional: `(alias, label, ...)`. Quote strings containing commas.

| Macro | Arguments |
|---|---|
| `Person`, `Person_Ext` | `(alias, label, ?descr)` |
| `System`, `System_Ext`, `SystemDb`, `SystemDb_Ext`, `SystemQueue`, `SystemQueue_Ext` | `(alias, label, ?descr)` |
| `Container`, `Container_Ext`, `ContainerDb`, `ContainerDb_Ext`, `ContainerQueue`, `ContainerQueue_Ext` | `(alias, label, ?techn, ?descr)` |
| `Component`, `Component_Ext`, `ComponentDb`, `ComponentDb_Ext`, `ComponentQueue`, `ComponentQueue_Ext` | `(alias, label, ?techn, ?descr)` |
| `Deployment_Node`, `Node`, `Node_L`, `Node_R` | `(alias, label, ?type, ?descr) { ... }` |

Optional named arguments may follow, e.g. `$tags="v1"`, `$link="https://..."`.

## 3. Boundaries

```
Enterprise_Boundary(b0, "Example Corp") { ... }
System_Boundary(store, "Online Store") { ... }
Container_Boundary(api, "Orders API") { ... }
Boundary(b1, "Checkout team", "group") { ... }
```

## 4. Relationships

```
Rel(from, to, label, ?techn, ?descr)
Rel_U / Rel_Up, Rel_D / Rel_Down, Rel_L / Rel_Left, Rel_R / Rel_Right, Rel_Back
BiRel(from, to, label, ?techn)          %% avoid — prefer two Rel lines
RelIndex(index, from, to, label, ?techn) %% Dynamic only; Mermaid numbers by order and ignores index
```

In `C4Dynamic`, plain `Rel` statements are numbered automatically in order of appearance.

## 5. Layout and styling

```
UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
UpdateRelStyle(from, to, $textColor="grey", $lineColor="grey", $offsetX="-40", $offsetY="10")
UpdateElementStyle(alias, $bgColor="grey", $fontColor="white", $borderColor="grey")
```

- Elements are placed left-to-right in declaration order and wrapped into rows. **Statement order is your main layout tool** — declare elements in the order you want them read. Top-level elements (people, external systems) are drawn above boundaries.
- `UpdateLayoutConfig` is not honoured by every renderer: with mermaid-cli 12 the rows stayed at two shapes wide whatever `$c4ShapeInRow` said. Check the result in the target platform instead of relying on it.
- Relationship labels often overlap lines and boxes. Keep labels short, use `UpdateRelStyle` offsets to move the worst ones, and if the diagram is still unreadable, switch to Structurizr DSL or C4-PlantUML.
- Mermaid shows no automatic legend: add a short key under the diagram in Markdown (see `assets/architecture-doc-template.md`).

## 6. Full examples

### System Context

````markdown
```mermaid
C4Context
  title System Context diagram for Online Store

  Person(customer, "Customer", "Buys products online.")
  Person(support, "Support Agent", "Handles customer queries and refunds.")

  System(store, "Online Store", "Lets customers browse products, place orders and track deliveries.")

  System_Ext(payments, "Payment Provider", "Processes card payments (Stripe).")
  System_Ext(email, "Email Service", "Sends transactional email (SendGrid).")
  System_Ext(idp, "Identity Provider", "Authenticates customers and staff (Auth0).")

  Rel(customer, store, "Browses products and places orders using")
  Rel(support, store, "Manages orders and refunds using")
  Rel(store, payments, "Charges cards using")
  Rel(store, email, "Sends order confirmations using")
  Rel(store, idp, "Delegates authentication to")
  Rel(email, customer, "Sends emails to")

  UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```
````

### Container

````markdown
```mermaid
C4Container
  title Container diagram for Online Store

  Person(customer, "Customer", "Buys products online.")

  System_Ext(payments, "Payment Provider", "Processes card payments (Stripe).")
  System_Ext(email, "Email Service", "Sends transactional email (SendGrid).")

  System_Boundary(store, "Online Store") {
    Container(spa, "Storefront", "TypeScript, React", "Product catalogue, basket and checkout UI in the browser.")
    Container(api, "Orders API", "Kotlin, Spring Boot", "Provides catalogue, basket and order functionality via JSON/HTTPS.")
    Container(worker, "Fulfilment Worker", "Kotlin", "Processes paid orders and sends notifications.")
    ContainerDb(db, "Orders Database", "PostgreSQL 16", "Stores products, customers and orders.")
    ContainerQueue(queue, "Order Events", "RabbitMQ", "Carries OrderPaid events.")
  }

  Rel(customer, spa, "Browses and places orders using", "HTTPS")
  Rel(spa, api, "Makes API calls to", "JSON/HTTPS")
  Rel(api, payments, "Charges cards using", "HTTPS/REST")
  Rel(api, db, "Reads from and writes to", "JDBC")
  Rel(api, queue, "Publishes OrderPaid events to", "AMQP")
  Rel(worker, queue, "Consumes OrderPaid events from", "AMQP")
  Rel(worker, email, "Sends order confirmations using", "HTTPS/REST")

  UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```
````

### Dynamic

````markdown
```mermaid
C4Dynamic
  title Dynamic diagram: customer places an order

  Person(customer, "Customer")
  Container(spa, "Storefront", "TypeScript, React")
  Container(api, "Orders API", "Kotlin, Spring Boot")
  ContainerDb(db, "Orders Database", "PostgreSQL 16")
  System_Ext(payments, "Payment Provider")

  Rel(customer, spa, "Clicks 'Place order' in", "HTTPS")
  Rel(spa, api, "Submits order to", "JSON/HTTPS")
  Rel(api, payments, "Charges card using", "HTTPS/REST")
  Rel(api, db, "Stores paid order in", "JDBC")
```
````

### Deployment

````markdown
```mermaid
C4Deployment
  title Deployment diagram for Online Store — Production

  Deployment_Node(browser, "Customer's browser", "Chrome, Firefox, Safari") {
    Container(spa, "Storefront", "TypeScript, React", "Checkout UI.")
  }
  Deployment_Node(aws, "AWS", "eu-west-1") {
    Deployment_Node(eks, "EKS cluster", "Kubernetes 1.30") {
      Container(api, "Orders API", "Kotlin, Spring Boot", "Order functionality. 3 replicas.")
    }
    Deployment_Node(rds, "Amazon RDS", "PostgreSQL 16") {
      ContainerDb(db, "Orders Database", "PostgreSQL 16", "Orders data.")
    }
  }

  Rel(spa, api, "Makes API calls to", "JSON/HTTPS")
  Rel(api, db, "Reads from and writes to", "JDBC")
```
````

## 7. Gotchas

- Aliases must be unique per diagram and contain no spaces or hyphens (use `snake_case`).
- Commas inside a label/description need double quotes around the whole argument.
- Parentheses inside unquoted text break parsing — quote the argument.
- There is no `!include`, no `LAYOUT_*` macros, no `SHOW_LEGEND()` and no sprites/icons in most renderers.
- `%%` starts a comment.
- Boundaries render as dashed boxes; nesting depth > 2 gets messy — flatten.
- GitHub renders a specific Mermaid version; very new syntax may not render. Test in the target platform.
- Each Mermaid diagram is independent: when an element changes, update it in **every** diagram (search by alias).
