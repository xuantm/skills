# Context File Catalog

Create only files relevant to detected layers/concerns. Skip files that would be
mostly empty or duplicate another. Paths are under `.claude/context/`.

## Contents
- How many files to create (scale guide)
- Always
- Architecture / Backend / Frontend / Contracts
- Database / DDD-CQRS / Messaging-Microservices
- Infra / Security / Observability
- Testing / Development / Specialized

---

## How many files to create (scale guide)

Match the set to the repo; over-generation defeats the token purpose.

| Repo scale | Typical context set |
|---|---|
| Script / tiny tool | `index.md` only, or fold everything into `CLAUDE.md` and skip `.claude/context/` |
| Single-layer app | `index.md` + 2–4 concern files (e.g. folder-structure, api-catalog, data-patterns) |
| Full-stack app | + frontend, contracts, database, auth, testing files |
| Distributed / enterprise | + architecture/service-map, messaging, infra, observability, security, domain |

When unsure, start smaller. It's cheaper to add a file in a Layer-Add pass than
to maintain one nobody reads.

---

## Always

| File | Purpose |
|---|---|
| `index.md` | Routing map for all context files: file · scope · read-when · canonical facts · status · sources |

## Architecture

| File | Create when | Content |
|---|---|---|
| `architecture/system-overview.md` | any non-trivial repo | purpose, deploy units, major flows, integrations |
| `architecture/service-map.md` | ≥3 services/apps/workers | services, ownership, ports, dependencies, protocols |
| `architecture/module-dependencies.md` | modular monolith / large app | module boundaries, allowed direction, forbidden imports |
| `architecture/cross-layer-flows.md` | full-stack or distributed | entrypoint→persistence flows across layers |
| `architecture/change-impact-map.md` | enterprise repo | which files/context/tests to touch for common changes |

## Backend

| File | Content |
|---|---|
| `backend/folder-structure.md` | canonical paths, naming, where to add controllers/services/DTOs/tests |
| `backend/api-catalog.md` | method · route · auth · request · response · handler · test path |
| `backend/auth-and-security.md` | middleware/filter chain, token/session setup, claims, scopes, gates |
| `backend/data-patterns.md` | repositories/ORM/query patterns, transactions, migration interaction |
| `backend/domain-model.md` | entities, value objects, enums, state machines, aggregate roots |
| `backend/integrations.md` | external clients, auth, operations, retry/error handling |
| `backend/error-handling.md` | exception mapping, error shape, validation errors, logging rules |
| `backend/background-jobs.md` | hosted services, cron, workers, schedules, idempotency |

## Frontend

| File | Content |
|---|---|
| `frontend/folder-structure.md` | pages/routes/components/hooks/services/test paths |
| `frontend/component-map.md` | route tree, major components, state management, providers |
| `frontend/api-client-and-auth.md` | call patterns, generated/manual clients, token/session storage, interceptors |
| `frontend/forms-validation.md` | schemas, validators, form libs, cross-layer validation |
| `frontend/error-loading-states.md` | error boundary/toast/loading/retry patterns |
| `frontend/build-runtime.md` | env vars, build modes, static/SSR/CSR hosting |

## Contracts

| File | Content |
|---|---|
| `contracts/api-contracts.md` | OpenAPI/Swagger/REST contracts, source files, generated outputs |
| `contracts/rpc-contracts.md` | gRPC/protobuf definitions, generated outputs |
| `contracts/graphql-contracts.md` | schema, resolvers, generated types/client |
| `contracts/client-generation.md` | generation command, source contract, output dirs, do-not-edit notes |
| `contracts/compatibility.md` | backward-compat rules, versioning, breaking-change checklist |
| `contracts/cross-layer-flows.md` | frontend call → client → contract → handler → response mapping |

## Database

| File | Content |
|---|---|
| `database/schema-map.md` | schemas/tables/entities/views/sequences and ownership |
| `database/migrations.md` | tool, folder, naming, order, rollback, environment rules |
| `database/transaction-patterns.md` | boundaries, isolation, retry, locking, idempotency |
| `database/query-performance.md` | indexes, pagination, hot queries, plans, N+1 risks |
| `database/data-retention-audit.md` | retention, archival, audit tables, PII masking |
| `database/migration-tooling.md` | source/target migration workflow, validation, rollback |

## DDD / CQRS

| File | Content |
|---|---|
| `domain/bounded-contexts.md` | contexts, ownership, ubiquitous language, integrations |
| `domain/aggregate-map.md` | aggregate roots, invariants, factories, repositories |
| `domain/domain-events.md` | event names, publishers, handlers, payloads, delivery |
| `domain/state-machines.md` | states, transitions, guards, side effects |
| `application/cqrs-patterns.md` | commands/queries/handlers/validators/pipelines |
| `application/use-cases.md` | application services, use-case boundaries, orchestration |

## Messaging / Microservices

| File | Content |
|---|---|
| `messaging/topology.md` | brokers, topics/queues/exchanges, producers/consumers |
| `messaging/message-contracts.md` | event/command schemas, versioning, compatibility |
| `messaging/failure-handling.md` | retry, backoff, DLQ, poison messages, replay |
| `messaging/idempotency-ordering.md` | keys, dedup, ordering, delivery guarantees |
| `microservices/service-boundaries.md` | ownership, APIs, DB ownership, dependency rules |
| `microservices/saga-workflows.md` | orchestration/choreography, compensation, state tracking |

## Infrastructure / DevOps

| File | Content |
|---|---|
| `infra/environments.md` | local/dev/stage/prod differences, env vars, config sources |
| `infra/pipelines.md` | CI/CD jobs, triggers, gates, artifacts, deployments |
| `infra/containers.md` | Dockerfiles, compose, images, ports, health checks |
| `infra/kubernetes.md` | Helm/k8s manifests, resources, probes, secrets/configmaps |
| `infra/cloud-resources.md` | cloud services, IAM, networking, storage, queues |
| `infra/secrets-management.md` | where secrets live, how referenced, forbidden handling |

## Security / Compliance

| File | Content |
|---|---|
| `security/threat-model.md` | assets, trust boundaries, entrypoints, likely threats |
| `security/authentication.md` | login/OAuth/OIDC/session/JWT flows |
| `security/authorization.md` | roles/scopes/policies/permission checks |
| `security/data-protection.md` | PII, encryption, masking, sensitive logs, retention |
| `security/compliance-audit.md` | audit logging, approval flows, compliance rules |

## Observability / Operations

| File | Content |
|---|---|
| `observability/logging-metrics-tracing.md` | log format, metrics, traces, correlation IDs |
| `observability/health-checks.md` | readiness/liveness, dependency checks, smoke tests |
| `observability/alerts-dashboards.md` | dashboards, alerts, SLOs, ownership |
| `observability/runbook.md` | common failures, diagnosis, safe recovery steps |
| `observability/backup-recovery.md` | backups, restore, DR, data-loss assumptions |

## Testing / QA

| File | Content |
|---|---|
| `testing/verification-matrix.md` | change type → commands/tests to run |
| `testing/test-strategy.md` | unit/integration/e2e/contract/load tests, tools, data |
| `testing/environments.md` | test env config, fixtures, secrets, dependencies |
| `testing/flakiness.md` | known flaky tests, retry policy, isolation problems |

## Development / Ownership

| File | Content |
|---|---|
| `development/generated-code.md` | generated dirs/files, source of truth, regenerate commands |
| `development/coding-standards.md` | naming, linting, formatting, review expectations |
| `development/ownership.md` | CODEOWNERS, team/module owners, escalation |
| `development/local-debugging.md` | debugger configs, logs, common local issues |

## Specialized (Feature Mgmt / Tenancy / Performance / SDK / CLI / Mobile)

| File | Content |
|---|---|
| `feature-management/feature-flags.md` | flags, owners, defaults, rollout/cleanup rules |
| `multitenancy/tenant-model.md` | tenant resolution, isolation, schema/config/data ownership |
| `performance/caching.md` | cache keys, TTLs, invalidation, stampede prevention |
| `performance/concurrency.md` | locks, async patterns, thread pools, race risks |
| `performance/capacity-hot-paths.md` | hot paths, rate limits, bottlenecks, load tests |
| `sdk/public-api.md` | exports, public types/functions, compatibility |
| `sdk/build-release.md` | build outputs, versioning, publishing |
| `cli/commands.md` | commands/subcommands/flags/examples |
| `cli/plugin-model.md` | plugin discovery, registration, execution contract |
| `mobile/build-signing.md` | build flavors, signing, deployment targets |
| `mobile/api-auth.md` | mobile API/auth/storage/offline behavior |
