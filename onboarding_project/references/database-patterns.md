# Database Patterns Reference

For persistence, migrations, transactions, and data movement.

## Inspect
- ORM config and connection setup; migration folders and tooling;
- schema/table/entity mappings; repositories/query builders/raw SQL;
- transaction boundaries; indexes and performance hints;
- seed/test data; retention/audit/PII handling.

## Document (in `database/*`)

| File | Capture |
|---|---|
| `schema-map.md` | schemas, main tables/entities/views/sequences, ownership |
| `migrations.md` | tool, commands, naming, rollback, environment rules |
| `transaction-patterns.md` | boundaries, isolation, retries, locks |
| `query-performance.md` | hot queries, indexes, pagination, N+1 risks |
| `data-retention-audit.md` | audit tables, PII, retention, masking |
| `migration-tooling.md` | source/target migration workflow, validation, rollback |

## Migration safety
- Never instruct the agent to run migrations against production.
- Separate dry-run/local commands from apply commands.
- Identify irreversible migrations; capture rollback strategy or `⚠️ Verify`.
- Link migrations to the application code that depends on them.

## Transaction notes
Capture: the method where a transaction starts; nested-transaction behavior;
isolation level if configured; outbox/inbox interaction; retry/lock behavior;
idempotency keys.

## Performance notes
For hot paths: query path & repository; expected indexes; pagination style;
sort/filter fields; known slow queries or explain-plan docs; cache interaction.

> PostgreSQL-heavy repos: also note locale/collation assumptions in date/text
> parsing, schema-qualified function ownership, and any session-locale-dependent
> behavior — these cause subtle, environment-specific bugs.
