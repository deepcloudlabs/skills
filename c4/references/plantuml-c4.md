# C4-PlantUML — Reference

C4-PlantUML (https://github.com/plantuml-stdlib/C4-PlantUML) is a macro library
for PlantUML. It has the richest layout control of the text notations and is
bundled in PlantUML's standard library.

## Contents
1. Includes
2. Elements and boundaries
3. Relationships
4. Layout, legend, styling
5. Full example
6. Dynamic and deployment
7. Rendering
8. Gotchas

---

## 1. Includes

Pick the include for the **most detailed** level used in the file (each includes the levels above it):

```
' Bundled stdlib (offline, version tied to your PlantUML):
!include <C4/C4_Context>
!include <C4/C4_Container>
!include <C4/C4_Component>
!include <C4/C4_Dynamic>
!include <C4/C4_Deployment>

' Latest from GitHub (needs network at render time):
!include https://raw.githubusercontent.com/plantuml-stdlib/C4-PlantUML/master/C4_Container.puml
```

Prefer the stdlib form for reproducible, offline builds.

## 2. Elements and boundaries

| Macro | Arguments |
|---|---|
| `Person`, `Person_Ext` | `(alias, label, ?descr, ?sprite, ?tags, ?link)` |
| `System`, `System_Ext`, `SystemDb`, `SystemDb_Ext`, `SystemQueue`, `SystemQueue_Ext` | `(alias, label, ?descr, ...)` |
| `Container`, `Container_Ext`, `ContainerDb`, `ContainerDb_Ext`, `ContainerQueue`, `ContainerQueue_Ext` | `(alias, label, ?techn, ?descr, ...)` |
| `Component`, `Component_Ext`, `ComponentDb`, `ComponentQueue` (+ `_Ext`) | `(alias, label, ?techn, ?descr, ...)` |
| `Enterprise_Boundary`, `System_Boundary`, `Container_Boundary`, `Boundary` | `(alias, label, ?type) { ... }` |
| `Deployment_Node`, `Node`, `Node_L`, `Node_R` | `(alias, label, ?type, ?descr) { ... }` |

Use named arguments to skip positions: `Container(api, "Orders API", $techn="Kotlin", $descr="...")`.

## 3. Relationships

```
Rel(from, to, label, ?techn, ?descr)
Rel_U / Rel_D / Rel_L / Rel_R     ' layout hint: place 'to' above/below/left/right of 'from'
Rel_Back(from, to, label, ?techn) ' arrow drawn to->from visually, but keep semantics clear
Rel_Neighbor(from, to, label)      ' force adjacent placement
BiRel(from, to, label)             ' avoid
Lay_U / Lay_D / Lay_L / Lay_R(a, b) ' invisible layout constraint, no arrow
```

## 4. Layout, legend, styling

```
LAYOUT_TOP_DOWN()        ' default
LAYOUT_LEFT_RIGHT()
LAYOUT_LANDSCAPE()
LAYOUT_WITH_LEGEND()     ' legend at bottom-right (alternative: SHOW_LEGEND() at the end)
HIDE_STEREOTYPE()
SHOW_PERSON_OUTLINE()

AddElementTag("external_ish", $bgColor="#999999", $legendText="owned by another team")
AddRelTag("async", $lineStyle=DashedLine(), $legendText="asynchronous")
Rel(api, queue, "Publishes OrderPaid events to", "AMQP", $tags="async")
```

**Always include a legend**: `SHOW_LEGEND()` as the last line before `@enduml`
(or `LAYOUT_WITH_LEGEND()` at the top). Custom tags appear in the legend
automatically.

## 5. Full example (Container)

```plantuml
@startuml c4-container-online-store
!include <C4/C4_Container>
LAYOUT_LEFT_RIGHT()

title Container diagram for Online Store

AddRelTag("async", $lineStyle=DashedLine(), $legendText="asynchronous messaging")

Person(customer, "Customer", "Buys products online.")

System_Boundary(store, "Online Store") {
  Container(spa, "Storefront", "TypeScript, React", "Catalogue, basket and checkout UI in the browser.")
  Container(api, "Orders API", "Kotlin, Spring Boot", "Catalogue, basket and order functionality via JSON/HTTPS.")
  Container(worker, "Fulfilment Worker", "Kotlin", "Processes paid orders and sends notifications.")
  ContainerDb(db, "Orders Database", "PostgreSQL 16", "Products, customers and orders.")
  ContainerQueue(queue, "Order Events", "RabbitMQ", "OrderPaid events.")
}

System_Ext(payments, "Payment Provider", "Processes card payments (Stripe).")
System_Ext(email, "Email Service", "Sends transactional email (SendGrid).")

Rel(customer, spa, "Browses and places orders using", "HTTPS")
Rel(spa, api, "Makes API calls to", "JSON/HTTPS")
Rel(api, db, "Reads from and writes to", "JDBC")
Rel(api, payments, "Charges cards using", "HTTPS/REST")
Rel(api, queue, "Publishes OrderPaid events to", "AMQP", $tags="async")
Rel(worker, queue, "Consumes OrderPaid events from", "AMQP", $tags="async")
Rel(worker, email, "Sends order confirmations using", "HTTPS/REST")

SHOW_LEGEND()
@enduml
```

## 6. Dynamic and deployment

Dynamic (`!include <C4/C4_Dynamic>`): `Rel` statements are auto-numbered; use
`RelIndex(Index(), from, to, label, techn)` / `increment()` / `setIndex(n)` for
explicit numbering, or `SHOW_INDEX()`.

Deployment (`!include <C4/C4_Deployment>`):

```plantuml
@startuml
!include <C4/C4_Deployment>
title Deployment diagram for Online Store — Production

Deployment_Node(aws, "AWS", "eu-west-1") {
  Deployment_Node(eks, "EKS cluster", "Kubernetes 1.30") {
    Deployment_Node(pod, "orders-api pod", "Docker", "x3") {
      Container(api, "Orders API", "Kotlin, Spring Boot", "Order functionality.")
    }
  }
  Deployment_Node(rds, "Amazon RDS", "PostgreSQL 16") {
    ContainerDb(db, "Orders Database", "PostgreSQL 16", "Orders data.")
  }
  Node(alb, "Application Load Balancer", "AWS ALB", "Terminates TLS.")
}

Rel(alb, api, "Forwards requests to", "HTTPS")
Rel(api, db, "Reads from and writes to", "JDBC")
SHOW_LEGEND()
@enduml
```

Cloud icons: include `<awslib/...>`, `<azure/...>`, or the GCP/k8s sprite
libraries and pass `$sprite="..."` to elements.

## 7. Rendering

```
plantuml -tsvg docs/architecture/*.puml          # local PlantUML (needs Java + Graphviz for some layouts)
docker run --rm -v "$PWD:/data" plantuml/plantuml -tsvg /data/docs/architecture/*.puml
```

IDE plugins (VS Code "PlantUML", JetBrains PlantUML Integration) preview live.
GitLab renders ` ```plantuml ` blocks if the instance has PlantUML enabled;
GitHub does not — commit rendered SVGs or use Mermaid there.

## 8. Gotchas

- One `@startuml ... @enduml` per diagram; the optional name after `@startuml` sets the output filename.
- Comments use `'` (single quote) or `/' ... '/`.
- Aliases: no spaces/hyphens.
- Quote any argument containing commas or parentheses.
- `Rel_U/D/L/R` change layout, not meaning — still pick the semantically correct source/destination.
- Large diagrams: use `Lay_*` hints and `LAYOUT_LEFT_RIGHT()` before reaching for many directional `Rel_*`.
