# DDD and CQRS Patterns Reference

For domain-driven and command/query-separated codebases. Verify structure before
labeling — naming alone is not evidence.

## DDD signals
`Domain/`, `Application/`, `Infrastructure/`, `SharedKernel/` folders; aggregate
roots, value objects, domain events; bounded-context naming; repositories per
aggregate; factories/specifications/state machines.

## CQRS signals
Commands/Queries folders; MediatR or another mediator; pipeline behaviors;
handlers and validators; separate read/write models; projections.

## Context files

| File | Capture |
|---|---|
| `domain/bounded-contexts.md` | contexts, language, owners, integration boundaries |
| `domain/aggregate-map.md` | aggregate roots, invariants, repositories, factories |
| `domain/domain-events.md` | events, publishers, handlers, payloads, side effects |
| `domain/state-machines.md` | states, transitions, guards, side effects |
| `application/cqrs-patterns.md` | command/query naming, handlers, validators, pipelines |
| `application/use-cases.md` | use-case boundaries and transaction points |

## Invariant rules
For each aggregate, capture: creation rules; state-transition rules; consistency
boundary; events raised; the repository responsible; tests proving invariants.

## Avoid guessing
Do not label an entity an aggregate root just because it has an ID. Confirm via
repository ownership, enforced invariants, and the mutation entrypoint. If you
can't confirm, mark `inferred` + `⚠️ Verify`.
