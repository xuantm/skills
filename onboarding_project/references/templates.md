# Templates

Copy and fill. Keep everything dense; delete sections a repo doesn't need. Outer
fences below use four backticks so the inner ```bash / ```yaml blocks render
correctly — paste only the inner content into real files.

## Contents
- CLAUDE.md
- Nested CLAUDE.md
- Context file (frontmatter + body)
- Context index
- API catalog
- Cross-layer flow
- Verification matrix
- `.manifest.json`
- `.claude/settings.json` hooks (auto-refresh)

---

## CLAUDE.md

````markdown
# CLAUDE.md

> Read `.claude/context/index.md` for focused, on-demand context. Keep this file short.

## Project Overview
<one short paragraph: domain, detected layers, architecture style, key integrations>

## Setup Commands
```bash
<install / prerequisites, per layer>
```

## Run Commands
```bash
<local dev commands, ports, required services>
```

## Test / Build / Lint
```bash
<unit/integration/e2e/contract>   # test
<build / typecheck>               # build
<lint / format>                   # quality
```

## Repository Map
| Area | Path | Notes |
|---|---|---|
| Backend | `<path>` | `<runtime, entrypoint>` |
| Frontend | `<path>` | `<framework>` |

## Working Rules
- Prefer small, reviewable patches; follow existing naming, layering, and test conventions.
- Do not edit generated files; change the source schema/contract/generator instead.
- Do not run destructive commands, migrations, deploys, or cleanup unless explicitly asked.
- Never read, print, or commit real secrets.
- Update the relevant `.claude/context/*` file when changing architecture, commands, contracts, auth, data, or deployment behavior.

## Generated / Do Not Edit
| Path | Source of truth | Regenerate |
|---|---|---|
| `<generated path>` | `<schema/contract>` | `<command or ⚠️ Verify>` |

## Verification Before Completion
Run the smallest relevant checks first (see `.claude/context/testing/verification-matrix.md`).
If full verification is unavailable, state what was and was not run.
````

---

## Nested CLAUDE.md

Only when a subproject's commands/conventions/safety differ. Contains deltas only.

````markdown
# CLAUDE.md — <subproject>

Adds rules for `<subproject path>`. Root rules still apply: see `../CLAUDE.md`.

## Commands
```bash
<subproject-specific commands>
```

## Local Rules
- <only what differs from root>

## Context
Relevant context: `<relative path to .claude/context/index.md>`.
````

---

## Context file (frontmatter + body)

````markdown
---
scope: <area/scope>
status: verified | partial | inferred
sources:
  - <path/to/evidence>
last_verified_commit: <git-sha-or-unknown>
---

# <Title>

## Canonical Facts
| Fact | Source |
|---|---|
| <fact> | `<path[:line]>` |

## How To Change Safely
| Change | Files to inspect | Verification |
|---|---|---|
| <change type> | `<paths>` | `<commands>` |

## Gaps / Verify
> ⚠️ Verify: <unclear fact or missing source>
````

Drop "How To Change Safely" for purely descriptive files; keep it for anything an
agent will modify.

---

## Context index

````markdown
# Context Index

> Read a file only when its "Read when" applies. Facts live in the files, not here.

| File | Scope | Read when | Canonical facts | Status | Sources |
|---|---|---|---|---|---|
| `architecture/system-overview.md` | system | understanding deploy units & flow | services, integrations | verified | `<paths>` |
| `backend/api-catalog.md` | backend/api | adding/changing an endpoint | routes, auth, handlers | partial | `<paths>` |
````

---

## API catalog

````markdown
---
scope: backend/api
status: partial
sources: [<router/controller paths>]
last_verified_commit: <sha>
---

# API Catalog

| Method | Route | Auth | Request | Response | Handler | Tests |
|---|---|---|---|---|---|---|
| `POST` | `/api/...` | role/scope | DTO/schema path | DTO/schema path | `<path:line>` | `<path or ⚠️ Verify>` |
````

For large APIs, shard by module/bounded context instead of one giant table.

---

## Cross-layer flow

````markdown
# Cross-Layer Flows

## <Flow name>
| Step | Layer | Path | Notes |
|---|---|---|---|
| 1 | Frontend route/component | `<path>` | user action |
| 2 | API client | `<path>` | request construction |
| 3 | Contract | `<path>` | source of truth |
| 4 | Backend handler | `<path>` | validation/auth |
| 5 | Domain/service | `<path>` | business rule |
| 6 | Database/message | `<path>` | persistence/side effect |
| 7 | Response handling | `<path>` | frontend state/error |
````

---

## Verification matrix

````markdown
# Verification Matrix

| Change type | Minimal checks | Broader checks | Notes |
|---|---|---|---|
| Backend API | `<command>` | `<command>` | include contract/client checks |
| Frontend UI | `<command>` | `<command>` | typecheck/e2e if available |
| DB migration | `<command>` | `<command>` | never run against prod |
````

---

## `.manifest.json` (drift detection)

Maps changed files to context for Refresh, and carries the `fingerprint` the
auto-refresh hooks compare against. The `files` array is yours to maintain; the
`fingerprint` / `repo_commit` / `last_checked` keys are written by
`scripts/check_context_drift.py --init` / `--update` — don't hand-edit those.

````json
{
  "generated_at": "<iso-8601>",
  "repo_commit": "<sha>",
  "last_checked": "<iso-8601>",
  "files": [
    {
      "context": ".claude/context/backend/api-catalog.md",
      "sources": ["src/api/routes/", "src/api/controllers/"],
      "verified_commit": "<sha>",
      "status": "partial"
    }
  ],
  "fingerprint": {
    "commit": "<sha-or-null>",
    "branch": "<name-or-null>",
    "tracked_count": 0,
    "paths_sha256": "<hash of sorted repo paths>",
    "structural": ["package.json", "apps/api/package.json"],
    "top_dirs": ["apps", "packages"],
    "workspaces": ["apps/api", "apps/web", "packages/contracts"]
  }
}
````

On Refresh: for each `files` entry, diff `sources` since `verified_commit`; if
changed, re-inspect that context file, update it, bump `verified_commit`, then run
`check_context_drift.py --update` to re-stamp the fingerprint.

---

## `.claude/settings.json` hooks (auto-refresh)

Project-level hooks that flag context drift; see `hooks-auto-refresh.md` for the
detect→flag→Refresh model, thresholds, and safety. Merge each event as a **sibling**
if a `hooks` block already exists. The recommended default pairs two events: `Stop`
with `--stamp` marks affected files `needs-review` as code drifts mid-session (cheap,
metadata only), and `SessionStart` with `--quiet --directive` checks at the next start
and prompts Claude to Refresh when stale (silent when fresh). `FileChanged` below is an
optional add-on. The `Stop` markers are transient — Refresh clears them.

````json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          { "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py --quiet --directive" }
        ]
      }
    ],
    "FileChanged": [
      {
        "matcher": "package.json|pnpm-workspace.yaml|turbo.json|go.mod|pyproject.toml|requirements.txt|pom.xml|build.gradle|Cargo.toml|schema.prisma|openapi.yaml|openapi.yml|openapi.json|docker-compose.yml|Dockerfile",
        "hooks": [
          { "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py" }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py --stamp" }
        ]
      }
    ]
  }
}
````

The `Stop` event runs once per turn, just before Claude finishes; `--stamp` makes it
auto-flip affected context files to `status: needs-review` with a dated marker when
code drifts — the "detect change → update docs" path. Add a `PostToolUse` block with
`"matcher": "Edit|Write|MultiEdit"` running the same command **with `--quiet` only
(never `--stamp`)** if you also want a per-edit check; stamping there would re-trigger
`PostToolUse` on its own writes. Per-edit checks cost latency on every edit.
