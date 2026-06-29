# Contracts Patterns Reference

For API/RPC/GraphQL contracts and the full-stack flow that depends on them. The
single most valuable thing to capture is one verified cross-layer trace.

## Contract types

| Type | Signals | Context files |
|---|---|---|
| REST/OpenAPI | `openapi.yaml`, `swagger.json`, doc-generating annotations | `contracts/api-contracts.md`, `client-generation.md` |
| gRPC/Proto | `.proto`, protoc scripts, generated stubs | `contracts/rpc-contracts.md`, `client-generation.md` |
| GraphQL | schema/resolvers/generated types | `contracts/graphql-contracts.md` |
| Manual DTO sharing | shared package/models, no explicit schema | `contracts/api-contracts.md`, `compatibility.md` |

## Required cross-layer trace
For full-stack repos, document at least one representative flow:

```text
Frontend route/component → API client/service → source contract/schema →
backend route/handler → validator/auth → domain/service → database/message →
response DTO/error mapping → frontend state/UI handling
```

## Compatibility rules
Document the repo's actual policy for: additive vs breaking DTO changes;
versioning; optional/required fields; enum evolution; pagination/filter contract;
error-response compatibility; generated-client regeneration.

## Generated client rules

| Item | Required |
|---|---|
| Source contract | path to OpenAPI/proto/schema |
| Generation command | script/Makefile/CI job or `⚠️ Verify` |
| Output path | generated client/stub dir |
| Do-not-edit note | required |
| Verification | typecheck/build/contract test |

## Red flags → `⚠️ Verify`
- frontend calls endpoints not found in backend;
- generated client's source schema is missing;
- backend route exists but contract is stale;
- DTOs manually duplicated across backend/frontend;
- no compatibility policy for public APIs.
