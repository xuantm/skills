# Observability and Operations Checklist

For logging, metrics, tracing, health, runbooks, and recovery.

## Inspect
- logging framework/config; request/correlation-ID handling; OpenTelemetry/tracing;
- metrics exporters; health/readiness/liveness checks; dashboards/alerts docs;
- runbooks; deployment manifests; backup/restore scripts; feature-flag operations.

## Logging / metrics / tracing
| Concern | Source | Notes |
|---|---|---|
| Log format | `<path>` | JSON/text, fields |
| Correlation ID | `<path>` | header/key propagation |
| Metrics | `<path>` | exporter, endpoints |
| Traces | `<path>` | instrumentation, service name |
| Health checks | `<path>` | readiness/liveness/dependencies |

## Runbook
| Symptom | Likely cause | Safe checks | Unsafe actions to avoid | Escalation |
|---|---|---|---|---|

## Backup / recovery
Capture (or `⚠️ Verify` if undocumented): backup location/type/frequency; restore
command if safe and documented; RPO/RTO; DR dependencies; data-loss assumptions.

## Production safety
Context must **not** tell an agent to deploy to prod, apply prod migrations,
rotate prod secrets, delete prod data, replay a DLQ in prod, or change alert
thresholds — unless the user explicitly asks and provides operational context.
