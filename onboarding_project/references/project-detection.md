# Project Detection Reference

Classify repo shape, layers, runtimes, and cross-cutting concerns before
generating context. Start from `repo_scan.json` (Phase 0) and verify its signals
against real files — the scanner reports *evidence*, you decide *meaning*.

## Contents
- Mapping scanner output → decisions
- Project types
- Runtime signals
- Cross-cutting concern signals
- Monorepo rules
- Evidence priority & confidence
- `⚠️ Verify` triggers

---

## Mapping scanner output → decisions

| Scanner field | Use it to… |
|---|---|
| `workspaces`, multiple `manifests` | decide monorepo vs single app; plan per-package context |
| `runtimes[]` | pick backend/frontend/runtime reference files |
| `entrypoints[]` | locate the runtime pass starting points |
| `commands.npm_scripts` / `make_targets` | seed CLAUDE.md setup/run/test/build (still verify they work) |
| `env_files[].keys` | list required config by **name**; never copy values |
| `concern_signals{}` | choose which concern files the catalog should emit |
| `ci`, `containers`, `iac` | decide infra/pipeline context |
| `notes` | things to double-check before marking `verified` |

If a signal is absent from the scan but you suspect it exists, look manually
before concluding it's missing — the scanner samples and caps lists.

---

## Project Types

| Type | Signals | Generate emphasis |
|---|---|---|
| Web API | controllers/routes, Spring/ASP.NET/Express/FastAPI/Django/Rails entrypoints | backend API, auth, data, integrations, contracts |
| Frontend/UI | React/Vue/Angular/Svelte/Next/Nuxt/Vite config, pages/components/router | component map, API client/auth, env, validation |
| Monorepo | `apps/`, `packages/`, `services/`, workspaces, Nx/Turbo/pnpm/rush | root CLAUDE.md + per-package context; service map |
| Modular monolith | feature modules bounded inside one deployable | module dependencies, domain map, internal boundaries |
| Microservices | multiple deployables, compose/k8s, independent configs | service map, contracts, messaging, deployment |
| Worker/Pipeline | queue consumers, cron/scheduler, Celery/Bull/Sidekiq/Quartz/Hangfire | background jobs, messaging, retry/DLQ |
| Infra/DevOps | Terraform/Helm/k8s/Ansible/CI dominant | environments, pipelines, runbooks, secrets handling |
| QA/Test | Cypress/Playwright/k6/pytest/JUnit majority | test strategy, environments, fixtures |
| SDK/Library | public exports, no server entrypoint | public API, build/release, compatibility |
| CLI | `bin/`, `cmd/`, cobra/commander/click/argparse | commands, flags, plugin model |
| Mobile | iOS/Android/Flutter/React Native | mobile architecture, build/signing, API/auth |
| Migration/ETL tool | DB migration/conversion scripts, source/target adapters | migration workflow, validation, rollback, data integrity |

A repo can be several at once (e.g. monorepo containing a Web API + Frontend +
Worker). Emit context for each layer present.

---

## Runtime Signals

| Runtime | Signals |
|---|---|
| Java/Spring | `pom.xml`, `build.gradle(.kts)`, `@SpringBootApplication`, `src/main/java`, `application.yml` |
| .NET | `.sln`, `.csproj`, `Program.cs`, `Startup.cs`, `appsettings*.json`, Controllers/Minimal APIs |
| Node backend | `package.json` with Express/Nest/Fastify/Koa; server entrypoints |
| Python | `pyproject.toml`, `requirements.txt`, `manage.py`, FastAPI/Django/Flask/Celery |
| Go | `go.mod`, `cmd/`, `internal/`, `main.go` |
| Rust | `Cargo.toml`, `src/main.rs`, `src/lib.rs` |
| Ruby | `Gemfile`, Rails `config/application.rb` |
| PHP | `composer.json`, Laravel/Symfony structure |
| Angular | `angular.json`, `*.component.ts`, `*.module.ts` |
| React/Vite | `vite.config.*`, `src/components`, `src/App.*` |
| Next.js | `next.config.*`, `pages/` or `app/` |
| Vue/Nuxt | `vue.config.*`, `nuxt.config.*`, `src/views` |
| Svelte(Kit) | `svelte.config.*`, `.svelte` files |
| Flutter/Dart | `pubspec.yaml`, `lib/main.dart` |

---

## Cross-Cutting Concern Signals

| Concern | Signals | Context area |
|---|---|---|
| API contracts | OpenAPI/Swagger, `.proto`, GraphQL schema, generated clients | contracts |
| Auth | JWT/session/OAuth/OIDC, Spring Security, ASP.NET auth, guards/interceptors | backend/frontend/security |
| Authorization | roles, scopes, permissions, policies, RBAC/ABAC | security |
| Multi-tenancy | tenant resolver/header/schema, tenant ID in entities | multitenancy |
| Feature flags | LaunchDarkly, Unleash, Togglz, Flagsmith, toggle config | feature-management |
| Database | migrations, ORM config, repositories, SQL/schema/prisma | database |
| Messaging | Kafka/Rabbit/SQS/SNS/PubSub/Redis Streams, consumers/producers, DLQ | messaging |
| Caching | Redis, memory cache, CDN, cache annotations | performance/caching |
| Observability | OpenTelemetry, log config, metrics, health/actuator, tracing | observability |
| Compliance/Audit | audit tables, PII masking, retention, approval flows | security/compliance |
| Background jobs | hosted services, cron, Celery/Bull/Sidekiq/Quartz | backend/background-jobs |
| DDD/CQRS | Domain/Application layers, aggregates, MediatR, command/query handlers | domain/application |
| Generated code | codegen scripts, generated comments, OpenAPI/proto clients | development/generated-code |

---

## Monorepo Rules

- Detect each app/package independently from its own manifest.
- One root `CLAUDE.md` for global commands and safety; nested `CLAUDE.md` only
  where commands or conventions differ materially.
- Namespace context paths by package/service when it aids navigation:

```text
.claude/context/services/payment/backend-api.md
.claude/context/apps/admin/frontend.md
```

- A `service-map` becomes worthwhile once there are ≥3 deployables or clear
  service-to-service calls.

---

## Evidence Priority & Confidence

When sources disagree, trust in this order and set `status` accordingly:

1. Running code & passing tests — `verified`.
2. Committed configuration (appsettings, application.yml, compose, k8s) — `verified`.
3. CI/build definitions — usually `verified` for commands.
4. README / docs prose — `partial` unless cross-checked.
5. Folder names / framework conventions alone — `inferred`, always with `⚠️ Verify`.

Never let a higher tier's absence promote a lower tier: if no test confirms an
endpoint's auth, say so rather than inferring it from a decorator you didn't read.

---

## `⚠️ Verify` triggers

Mark `⚠️ Verify` when:

- a command appears only in README, not in scripts/CI/build files;
- an env var is referenced but no example/default exists;
- an endpoint is inferred from routing convention but the handler wasn't read;
- a generated client exists but its source contract is missing or stale;
- a test strategy is implied by dependencies but no tests are present;
- the scanner's `notes` flagged an ambiguity you couldn't resolve.
