# Deriving a C4 Model from a Codebase

Goal: an evidence-backed element inventory. Every element and relationship you
draw should trace back to a file you can cite. Keep a running list of
`element → evidence (path:line)` while exploring; it doubles as the assumptions
list in your final answer.

## Contents
1. Search order
2. Finding containers
3. Finding external systems and people
4. Finding relationships and protocols
5. Finding components
6. Finding deployment information
7. Monorepo / multi-repo tips
8. Output: the inventory

---

## 1. Search order

Highest signal first — deployment and build descriptors describe what *runs*:

1. `README*`, `docs/`, existing `*.dsl`, `*.puml`, `architecture*.md`, ADRs (`docs/adr`, `doc/architecture/decisions`)
2. Deployment: `docker-compose*.yml`, `compose*.yaml`, `Dockerfile*`, `k8s/`, `helm/`, `charts/`, `*.tf`, `serverless.yml`, `template.yaml` (SAM), `cdk*`, `Pulumi.*`, `app.yaml`, `Procfile`, `fly.toml`, `render.yaml`, `vercel.json`, `netlify.toml`
3. Build manifests (one per deployable usually): `package.json`, `pom.xml`, `build.gradle(.kts)`, `go.mod`, `Cargo.toml`, `pyproject.toml`, `requirements*.txt`, `*.csproj`/`*.sln`, `Gemfile`, `mix.exs`
4. CI/CD: `.github/workflows/`, `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines.yml` — what gets built and deployed separately
5. Configuration: `.env.example`, `application*.yml/properties`, `appsettings*.json`, `config/`, `settings.py` — URLs, hosts, queue names, API keys (names only!)
6. Entry points: `main.*`, `cmd/*/main.go`, `src/index.*`, `Program.cs`, `manage.py`, `app.py`, `@SpringBootApplication`, `bin/`
7. Source for clients/routes/handlers (for relationships and components)

Never copy secret values from config into diagrams or responses.

## 2. Finding containers

A container candidate is anything with its own **entry point + build artefact + runtime**:

| Signal | Likely container |
|---|---|
| Compose/K8s service with a build context or your own image | Application container (name it after its role, not the image) |
| Compose/K8s service using `postgres`, `mysql`, `mongo`, `redis`, `elasticsearch` image | Data store container (if owned by this system) |
| `rabbitmq`, `kafka`, `nats` image / topic/queue declarations | Queue/topic container (or shared infra — see c4-model.md §5) |
| Separate `package.json` with React/Vue/Angular/Svelte + build to static | SPA container (technology: e.g. "TypeScript, React") |
| Next.js/Nuxt/Remix/Rails/Django with server rendering | Server-side web app container |
| `ios/`, `android/`, React Native, Flutter | Mobile app container |
| Lambda/Cloud Function handlers, `serverless.yml` functions | Serverless function container(s) — group related functions into one container if deployed together |
| Cron/worker/consumer entry point (`celery`, `sidekiq`, `@KafkaListener`, `BackgroundService`) | Worker/batch container |
| S3/GCS/Blob bucket in IaC used by the app | Blob store container |
| Library-only package (no entry point) | **Not** a container — candidate component or ignore |

Technology string = language + main framework (+ version only if it matters):
`"Python 3.12, FastAPI"`, `"TypeScript, Next.js"`, `"PostgreSQL 16"`.

## 3. Finding external systems and people

**External systems** — look for:
- SDK dependencies: `stripe`, `@aws-sdk/*`, `boto3`, `twilio`, `sendgrid`, `@sentry/*`, `firebase-admin`, `googleapis`, `openai`/`anthropic`, `auth0`, `okta`, `salesforce`
- Env/config keys: `*_URL`, `*_ENDPOINT`, `*_HOST`, `*_API_KEY`, `*_WEBHOOK_*`
- HTTP clients with base URLs: `axios.create({baseURL})`, `RestTemplate`, `WebClient`, `HttpClient`, `requests.Session`, Feign/Retrofit interfaces, OpenAPI-generated clients
- Webhook endpoints (incoming relationship from the external system)
- Other repos/services in the same organisation that this system calls → external software system (unless they are in scope)

Name external systems by **what they do for this system**, add the vendor in
the description: `Payment Provider` — "Processes card payments (Stripe)". Omit
pure dev-time tooling (linters, CI) and usually observability (Sentry, Datadog)
unless the audience cares.

**People** — look for:
- Auth roles/scopes/permissions (`ROLE_ADMIN`, `is_staff`, RBAC enums)
- Separate UIs: admin panel, customer portal, partner portal
- README/user docs describing user types

## 4. Finding relationships and protocols

| Evidence | Relationship |
|---|---|
| Frontend fetch/axios calls to `/api/...` | SPA → API, `"Makes API calls to"`, `JSON/HTTPS` |
| ORM/DB driver + connection string | App → DB, `"Reads from and writes to"`, `SQL/TCP` or `JDBC`, `Prisma`, etc. |
| Publish call (`producer.send`, `channel.publish`, `sns.publish`) | App → Topic, `"Publishes <Event> events to"` |
| Subscribe/consumer annotation | Topic → Worker is *wrong direction*; draw Worker → Topic `"Consumes <Event> events from"` |
| gRPC stubs / `.proto` | `gRPC` |
| GraphQL client | `GraphQL/HTTPS` |
| Webhook route | External → API, `"Sends payment status webhooks to"`, `HTTPS` |
| Shared file system/volume | `"Writes reports to"`, `File I/O` / `NFS` |
| Browser loads static bundle from CDN/web server | Person → Web App `"Visits"`; Web App → SPA `"Delivers to the customer's browser"` |

Write the label from the code's *purpose* (look at the calling function name and
its callers), not just "calls".

## 5. Finding components

Only for containers that warrant a Component diagram. Good component
boundaries are usually where the code itself has explicit structure:

- Controllers/route modules/resolvers (entry points) — often group by feature: "Orders API Controller"
- Services/use-cases/application layer classes — group by domain capability
- Repositories/DAOs/gateways — one component per aggregate or external integration
- Modules in modular monoliths (NestJS modules, Spring Modulith modules, Django apps, Rails engines, Go packages under `internal/`)
- Explicitly registered DI beans/providers

Aim for **5–15 components**. Merge trivial helpers; do not draw utility classes,
DTOs, or config. Component relationships come from imports/DI injection
(`constructor(private readonly x: X)`, `@Autowired`, `Depends(...)`).

## 6. Finding deployment information

- IaC resources → deployment nodes: cloud account/region → VPC/cluster → node/pod/service
- K8s: `Deployment` (replicas → instances), `Service`, `Ingress` (infrastructure node), `StatefulSet` (data stores)
- Managed services (`aws_db_instance`, `azurerm_postgresql_flexible_server`, Cloud SQL) → deployment node with the DB container instance inside
- CDN/load balancer/DNS/WAF → infrastructure nodes
- Draw one Deployment diagram **per environment**; if only prod is defined in IaC, say that.

## 7. Monorepo / multi-repo tips

- In a monorepo, workspaces (`pnpm-workspace.yaml`, `nx.json`, `turbo.json`, `lerna.json`, Gradle `settings.gradle`, Cargo workspace, Go `go.work`) list packages — split them into deployables (containers) vs shared libs (not containers).
- If services are owned by different teams with separate data stores, model each as a **software system** and use a System Landscape diagram.
- If only one repo of a multi-repo system is available, model the other repos as external systems and state that you could not see their internals.

## 8. Output: the inventory

Before writing diagram code, produce something like:

```
Element                 Type       Technology            Evidence
Customer                Person     –                     README "Customers can..."
Online Store            System     –                     repo
  Storefront            Container  TypeScript, Next.js   apps/web/package.json, docker-compose.yml:12
  Orders API            Container  Kotlin, Spring Boot   services/orders/build.gradle.kts
  Orders DB             Container  PostgreSQL 16         docker-compose.yml:30
Payment Provider        External   (Stripe)              services/orders/.../StripeClient.kt

Relationship                                  Technology   Evidence
Storefront → Orders API "Places orders using" JSON/HTTPS   apps/web/lib/api.ts:8
Orders API → Orders DB "Reads/writes orders"  JDBC         application.yml:5
Orders API → Payment Provider "Charges cards" HTTPS        StripeClient.kt:22

Assumptions / gaps:
- No IaC found; deployment diagram not produced.
- Worker purpose inferred from class name `ReconciliationJob`.
```
