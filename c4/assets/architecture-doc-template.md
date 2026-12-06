# <System Name> — Architecture

> Status: Draft · Last reviewed: <YYYY-MM-DD> · Owner: <team>
>
> Diagrams follow the [C4 model](https://c4model.com). Sources are the Mermaid
> blocks below; edit them in place and keep element names identical across diagrams.

## 1. Context

<One paragraph: what the system does, for whom, and why it exists.>

```mermaid
C4Context
  title System Context diagram for <System Name>

  Person(user, "<User role>", "<What they do with the system.>")

  System(sys, "<System Name>", "<One-sentence responsibility.>")

  System_Ext(ext1, "<External System>", "<What it does for us (vendor).>")

  Rel(user, sys, "<Specific verb phrase, e.g. 'Places orders using'>")
  Rel(sys, ext1, "<Specific verb phrase>")
```

**Key:** blue = in-scope system · dark blue = person · grey = external system (owned by others).

## 2. Containers

<One paragraph: main building blocks and how they communicate.>

```mermaid
C4Container
  title Container diagram for <System Name>

  Person(user, "<User role>", "<What they do.>")

  System_Boundary(sys, "<System Name>") {
    Container(web, "<Web App>", "<Language, Framework>", "<Responsibility.>")
    Container(api, "<API>", "<Language, Framework>", "<Responsibility.>")
    ContainerDb(db, "<Database>", "<Product version>", "<What it stores.>")
  }

  System_Ext(ext1, "<External System>", "<What it does for us (vendor).>")

  Rel(user, web, "<Verb phrase>", "HTTPS")
  Rel(web, api, "<Verb phrase>", "JSON/HTTPS")
  Rel(api, db, "<Verb phrase>", "<Protocol>")
  Rel(api, ext1, "<Verb phrase>", "<Protocol>")
```

**Key:** cylinder = data store · dashed box = system boundary · grey = external · arrow label = purpose, [brackets] = technology.

| Container | Technology | Responsibility | Source |
|---|---|---|---|
| <Web App> | <tech> | <responsibility> | `<path>` |
| <API> | <tech> | <responsibility> | `<path>` |
| <Database> | <tech> | <what it stores> | `<path>` |

## 3. Components — <Container name> (optional)

<Only for containers complex enough to need it.>

## 4. Key flows (optional)

<C4Dynamic diagram per important scenario.>

## 5. Deployment (optional)

<C4Deployment diagram per environment.>

## 6. Assumptions and open questions

- <Anything inferred rather than verified.>
- <Questions for the team.>

## 7. Related decisions

- <Links to ADRs.>
