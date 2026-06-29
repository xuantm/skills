# Microservice and Messaging Patterns Reference

For multiple deployables and async communication.

## Inspect
- deployable service directories; ports and protocols; inter-service contracts;
- broker config/topics/queues; producers/consumers; retry/DLQ config;
- outbox/inbox/idempotency; service and DB ownership; local compose/k8s topology.

## Service map
| Service | Path | Runtime | Port | Owns DB? | Calls | Called by | Notes |
|---|---|---|---|---|---|---|---|

## Messaging topology
| Topic/Queue | Producer | Consumer | Message | Delivery assumption | Retry/DLQ |
|---|---|---|---|---|---|

## Failure handling
Document retry count/backoff; DLQ naming and replay procedure; poison-message
behavior; idempotency keys; ordering guarantees; duplicate handling;
monitoring/alerts.

## Saga workflow (if present)
| Step | Service | Action | Event/Command | Compensation | State source |
|---|---|---|---|---|---|

## Boundary rules to document
- no direct DB access across a service boundary;
- synchronous vs asynchronous dependency preference;
- public vs internal endpoints;
- versioning and compatibility;
- ownership and deployment coupling.
