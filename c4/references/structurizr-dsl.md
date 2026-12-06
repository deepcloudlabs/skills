# Structurizr DSL — Reference

Structurizr DSL defines a **model** once and derives **views** from it. This is
the recommended notation for anything with more than one diagram.

## Contents
1. Skeleton
2. Elements
3. Relationships
4. Views
5. Styles and themes
6. Deployment model
7. Documentation and ADRs
8. Rendering and export
9. Gotchas

---

## 1. Skeleton

```
workspace "Online Store" "Architecture of the Online Store." {

    model {
        # people, software systems (with containers/components), relationships,
        # deployment environments
    }

    views {
        # systemLandscape, systemContext, container, component, dynamic, deployment
        styles { }
    }

    configuration {
        scope softwaresystem
    }
}
```

Comments: `#`, `//`, or `/* ... */`. Strings with spaces must be in double quotes.
`!identifiers hierarchical` (inside `workspace`) lets you reference nested
elements as `store.api`; the default (flat) requires globally unique identifiers.
This reference uses **flat** identifiers.

## 2. Elements

```
<id> = person "<name>" "[description]" "[tags]"
<id> = softwareSystem "<name>" "[description]" "[tags]" {
    <id> = container "<name>" "[description]" "[technology]" "[tags]" {
        <id> = component "<name>" "[description]" "[technology]" "[tags]"
    }
}
```

Element blocks accept extra properties:

```
api = container "Orders API" "Handles orders and payments." "Kotlin, Spring Boot" {
    tags "Service"
    url "https://git.example.com/store/orders"
    properties {
        "Owner" "Team Checkout"
    }
    perspectives {
        "Security" "All endpoints require OAuth2 bearer tokens."
    }
}
```

Groups (team/domain/bounded context) — `group "Checkout" { ... }` around elements.

Built-in tags applied automatically: `Element`, `Person`, `Software System`,
`Container`, `Component`, `Relationship`, `Deployment Node`,
`Infrastructure Node`, `Container Instance`. Add your own, e.g. `"Database"`,
`"Queue"`, `"External"`, `"Web Browser"`, `"Mobile App"`.

## 3. Relationships

```
<source> -> <destination> "[description]" "[technology]" "[tags]"
```

Inside an element block, the source can be implied:

```
api = container "Orders API" ... {
    -> db "Reads from and writes to" "JDBC"
}
```

`this` refers to the enclosing element. Relationships declared between
containers/components are **implied** upwards (e.g. `customer -> spa` implies
`customer -> store`), so the System Context view picks them up automatically —
you rarely need to declare system-level relationships by hand. Declaring both
an explicit system-level relationship *and* lower-level ones can produce
duplicate lines; prefer only the lower-level ones.

## 4. Views

```
views {
    systemLandscape "Landscape" "All systems at Example Corp." {
        include *
        autoLayout lr
    }

    systemContext store "SystemContext" "System context for the Online Store." {
        include *
        autoLayout lr
    }

    container store "Containers" "Containers of the Online Store." {
        include *
        autoLayout lr
    }

    component api "Components" "Components of the Orders API." {
        include *
        autoLayout lr
    }

    dynamic api "PlaceOrder" "How an order is placed." {
        spa -> orderController "Submits order to" "JSON/HTTPS"
        orderController -> orderService "Calls"
        orderService -> paymentGateway "Requests payment via"
        paymentGateway -> payments "Charges card using" "HTTPS"
        orderService -> orderRepository "Saves order using"
        orderRepository -> db "Inserts order into" "JDBC"
        autoLayout lr
    }

    deployment store "Production" "ProdDeployment" "Production deployment." {
        include *
        autoLayout lr
    }
}
```

- View keys (`"SystemContext"`) must be unique and stable — they are used in URLs/exports.
- `include *` on a systemContext view = the system + directly connected people/systems; on a container view = containers + directly connected people/systems; on a component view = components + directly connected elements.
- Fine-tune with `include <id> ...`, `exclude <id> ...`, `exclude "relationship.tag==Telemetry"`, `exclude "* -> logging"`.
- `autoLayout [tb|bt|lr|rl] [rankSeparation] [nodeSeparation]`. Use `lr` for wide diagrams, `tb` for deep ones.
- Dynamic view scope: `*` (landscape), a software system, or a container. Every relationship listed in a dynamic view must exist in the model (same source/destination); the description may differ. Steps are numbered in order. Use `{ { a -> b } { a -> c } }` for parallel sequences.
- Optional per-view: `title "..."`, `description "..."`, `animation { ... }`, `properties { "structurizr.groups" "false" }`.
- Filtered views: `filtered <baseKey> include "Tag1,Tag2" <key>`.

## 5. Styles and themes

```
styles {
    element "Element" {
        color #ffffff
    }
    element "Person" {
        shape Person
        background #08427b
    }
    element "Software System" {
        background #1168bd
    }
    element "Container" {
        background #438dd5
    }
    element "Component" {
        background #85bbf0
        color #000000
    }
    element "External" {
        background #999999
    }
    element "Database" {
        shape Cylinder
    }
    element "Queue" {
        shape Pipe
    }
    element "Web Browser" {
        shape WebBrowser
    }
    element "Mobile App" {
        shape MobileDevicePortrait
    }
    relationship "Relationship" {
        style solid
    }
    relationship "Async" {
        style dashed
    }
}
```

Structurizr draws **every relationship dashed by default**. Set
`relationship "Relationship" { style solid }` as above so that only
relationships you tag (for example `"Async"`) are dashed and line style
carries meaning. Relationship `style` accepts `solid`, `dashed` or `dotted`.
Use `style` rather than the legacy `dashed true|false`: the C4-PlantUML
exporter ignores `dashed false`.

Style declarations are applied in order — put `"External"` **after**
`"Software System"`/`"Container"` so it wins. Other shapes: `Box`,
`RoundedBox`, `Circle`, `Ellipse`, `Hexagon`, `Folder`, `Component`, `Robot`.
Cloud icon themes: `theme default` or `themes <url> [url...]` (e.g. AWS/Azure/GCP
theme URLs from the Structurizr docs) — then tag deployment nodes with the
theme's tag names such as `"Amazon Web Services - RDS"`.

## 6. Deployment model

```
model {
    ...
    prod = deploymentEnvironment "Production" {
        deploymentNode "Customer's device" "" "Web browser" {
            containerInstance spa
        }
        deploymentNode "Amazon Web Services" "" "" {
            tags "Amazon Web Services - Cloud"
            deploymentNode "eu-west-1" {
                lb = infrastructureNode "Application Load Balancer" "Routes HTTPS traffic." "AWS ALB"
                deploymentNode "EKS cluster" "" "Kubernetes 1.30" {
                    deploymentNode "orders-api pod" "" "Docker" 3 {
                        apiInstance = containerInstance api
                    }
                }
                deploymentNode "RDS" "" "Amazon RDS for PostgreSQL" {
                    containerInstance db
                }
                lb -> apiInstance "Forwards requests to" "HTTPS"
            }
        }
    }
}
```

- `deploymentNode "<name>" "[description]" "[technology]" "[instances]" "[tags]"` — instances can be a number or range (`"2..4"`).
- `containerInstance <containerId>` / `softwareSystemInstance <systemId>`.
- Relationships between container instances are **replicated automatically** from container relationships; only declare relationships involving infrastructure nodes.
- One deployment view per environment: `deployment <system|*> "<environment name>" "<key>" { include * autoLayout }`.

## 7. Documentation and ADRs

Inside `workspace` (or a software system):

```
!docs docs          # folder of Markdown/AsciiDoc files, rendered as documentation
!adrs decisions     # folder of ADRs (adr-tools / MADR / log4brains formats)
```

Other useful directives: `!include <file|url>` (split the model across files),
`!const NAME "value"`, `!ref <id>` (extend an existing element), and
`workspace extends <file|url>` (build on a shared landscape).

## 8. Rendering and export

Structurizr now ships as **one consolidated tool**, the `structurizr/structurizr`
Docker image or prebuilt binaries. The older `structurizr/cli` and
`structurizr/lite` images are deprecated; the `structurizr/cli` image now only
prints a migration notice. Check https://docs.structurizr.com/commands for
current options. The commands below were tested with v2026.10.26.

- **Validate:** exits non-zero and reports the line of the first error.
  ```
  docker run --rm -v "$PWD/docs/architecture:/w" structurizr/structurizr validate -w /w/workspace.dsl
  ```
- **Export:** writes one file per view. Formats: `plantuml/c4plantuml`,
  `plantuml/structurizr`, `plantuml`, `mermaid`, `websequencediagrams`, `json`,
  `static`.
  ```
  docker run --rm -v "$PWD/docs/architecture:/w" structurizr/structurizr export -w /w/workspace.dsl -f plantuml/c4plantuml -o /w/export
  docker run --rm -v "$PWD/docs/architecture:/w" structurizr/structurizr export -w /w/workspace.dsl -f mermaid -o /w/export
  ```
  Files written from the container may belong to root. Copy them elsewhere
  before rendering them with another container.
- **Local interactive editor/viewer** (replaces Structurizr Lite): serves the
  folder containing `workspace.dsl`.
  ```
  docker run -it --rm -p 8080:8080 -v "$PWD/docs/architecture:/usr/local/structurizr" structurizr/structurizr local
  ```
  Then open http://localhost:8080. Layout changes are saved to `workspace.json`
  next to the DSL; commit that file.
- **Keep custom styles in C4-PlantUML exports:** by default the
  `plantuml/c4plantuml` exporter ignores custom tag styles, so `External`
  systems come out blue. Add this inside `views`:
  ```
  properties {
      "c4plantuml.tags" "true"
  }
  ```
  The export then emits `AddElementTag`/`AddRelTag` for your styles. The
  legend gets longer, because every tag combination is listed.
- **VS Code:** extensions exist for Structurizr DSL syntax highlighting.
  Previews still need the tool above.

## 9. Gotchas

- Identifiers are case-sensitive and must be defined **before** use in relationships (declare relationships after all elements, or at the bottom of `model`).
- With flat identifiers, every identifier is global — don't reuse `db` in two systems.
- Positional strings: `container "Name" "Description" "Technology"` — swapping description and technology is the #1 silent mistake.
- Empty positional values must be written as `""` when a later value is needed.
- External systems: tag them (`"External"`) *and* consider `configuration { scope softwaresystem }` + `group` for org boundaries. Older workspaces use `location External` / `enterprise` — both deprecated; prefer groups and tags.
- `autoLayout` disables manual positioning for that view; remove it if you want to hand-arrange in Lite.
- Relationships in `dynamic` views that don't exist in the model cause a parse error.
