# Backend Patterns Reference

For documenting a backend/API layer. Capture what an agent needs to change code
safely, not an exhaustive description.

## Inspect
- entrypoint and DI/bootstrap; route/controller/minimal-API registration;
- middleware/filter/interceptor pipeline; service/application boundaries;
- repository/ORM/query abstractions; DTO/request/response models;
- validation and error handling; tests for representative endpoints.

## Document (in `backend/*`)

| Topic | Capture |
|---|---|
| Entry points | main/startup class, route registration |
| Dependency direction | controller → application/service → domain → infra/data |
| API conventions | route prefix, versioning, response wrapper, error shape |
| Auth | where authn and authz are enforced (and inherited from middleware) |
| Validation | annotations/validators/pipeline behaviors, exception mapping |
| Transactions | declarative/manual boundaries, unit of work |
| Data access | ORM/query style, repositories, raw-SQL rules |
| Integrations | client classes, config, retry/circuit breaker |

## API catalog rules
- Only list endpoints verified from route definitions/handlers.
- Convention-based but untraced routes → `status: partial`.
- Always note the auth requirement, even if inherited from middleware.
- Record request/response **source paths**, not full DTO dumps.
- Shard huge APIs by module/bounded context.

## Error handling
Capture exception hierarchy, validation error shape, HTTP status mapping, global
filters/handlers, log-level expectations, correlation/request-ID handling.

## Safe-change sequence (put in "How To Change Safely")
For a new/changed endpoint, the agent inspects/updates:
1. route/controller/handler → 2. request/response DTOs → 3. validator →
4. application/service method → 5. transaction/data access → 6. auth/permission →
7. API contract/OpenAPI if used → 8. tests → 9. frontend client if full-stack.
