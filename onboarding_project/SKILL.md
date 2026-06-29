---
name: onboarding-project
description: >
  Inspects a new, unfamiliar, or changed codebase and produces a verified,
  token-efficient CLAUDE.md plus focused .claude/context/ files so future Claude
  (and Claude Code) sessions act safely without rescanning the whole repo. Use
  whenever the user wants to onboard onto a repo, "generate CLAUDE.md", "set up
  .claude/context", document a codebase for AI-assisted development, bootstrap or
  refresh agent context, audit context drift, or prepare a repo for Claude Code.
  Trigger even if the user only says they are starting on a new project, inherited
  a codebase, or want Claude to understand the backend/frontend/infra safely —
  and even if they don't say the words "CLAUDE.md" or "context".
---

# Generate and Maintain Claude Project Context

Produce the **smallest sufficient, evidence-backed** context that lets a future
Claude session change code safely without re-reading the repo:

```text
CLAUDE.md                       # root file Claude Code reads first
.claude/context/index.md        # routing + freshness map
.claude/context/<concern>/*.md  # focused, on-demand detail
.claude/context/.manifest.json  # file→source map + fingerprint for drift detection
.claude/settings.json           # optional: hooks that auto-flag drift (Phase 5)
.claude/hooks/check_context_drift.py  # optional: deterministic drift detector
```

Repository evidence is the source of truth. Never state a fact from a folder name
or framework convention alone — confirm it in a file/config/test, or mark it
`⚠️ Verify`.

## Token economy is the product

These files exist to **save tokens later**: a good set means a future session
reads one small index plus one concern file instead of crawling the tree. So keep
both the skill and its output lean — push detail down a level and never load or
write more than the task needs.

- **The skill:** this file is orchestration only; it loads on every trigger.
  Read a `references/*` file **only** when the routing table sends you there.
- **The output:** short `CLAUDE.md` → routing `index.md` → per-concern files; no
  fact repeated across files. Budgets and anti-bloat rules:
  `references/token-optimization.md`.
- **Discovery:** run `scripts/scan_repo.py` first — one structured survey instead
  of dozens of `ls`/`grep`/`cat` calls.

**Lossless rule:** optimize *transport, not content*. Compress how a fact is carried
(link instead of paste, table instead of prose, drop the obvious) but never drop a
project-specific fact — entrypoints, commands, contracts, env-var names, ownership,
gotchas, and `⚠️ Verify` items survive every pass. Saving tokens must never cost
project knowledge: `references/token-optimization.md`.

## Reference routing — read only what the task needs

| About to… | Read |
|---|---|
| Classify repo type, runtimes, concerns | `references/project-detection.md` |
| Pick which context files to create | `references/context-catalog.md` |
| Write CLAUDE.md / index / a context file | `references/templates.md` |
| Keep skill + output token-cheap | `references/token-optimization.md` |
| Install hooks that auto-flag drift | `references/hooks-auto-refresh.md` |
| Document backend / API | `references/backend-patterns.md` |
| Document frontend / UI | `references/frontend-patterns.md` |
| Document API/RPC/GraphQL contracts | `references/contracts-patterns.md` |
| Document DB / migrations / transactions | `references/database-patterns.md` |
| Document DDD / CQRS | `references/ddd-cqrs-patterns.md` |
| Document microservices / messaging | `references/microservice-patterns.md` |
| Document auth / authz / compliance | `references/security-checklist.md` |
| Document logging / metrics / runbooks | `references/observability-ops-checklist.md` |
| Validate before declaring done | `references/validation-checklist.md` |

If the repo lacks a concern, skip its reference and create no file for it. Use
`superpowers:` skills when installed; otherwise do the equivalent directly — never
fail just because a helper skill is missing.

## Modes

Infer from the request; default to **Bootstrap**.

| Mode | When | Behavior |
|---|---|---|
| **Bootstrap** | no useful context exists | discover broadly; create the minimum sufficient set |
| **Refresh** | context exists, code changed | diff since `last_verified_commit`/manifest; update only impacted files; bump that commit only on rechecked files; clear any `needs-review` status + `⚠️ Possibly stale` markers on files it re-verifies; downgrade to `partial`+`⚠️ Verify` when unsure; leave unrelated context alone; re-baseline drift after (`check_context_drift.py --update`) |
| **Audit** | review/improve request | report drift, gaps, duplication, oversize, conflicts, dead paths, missing cross-layer docs; edit only if asked |
| **Repair** | context broken | fix links, frontmatter, missing index rows, dead paths, stale status — without changing verified facts |
| **Layer Add** | new package/service appeared | add only that layer's context; update the index |

---

## Phase 0 — Safety + Survey

1. Resolve repo root from Git/workspace/build evidence; check `git status`, any existing `CLAUDE.md`, and `.claude/context/`.
2. **Never overwrite uncommitted human edits** — merge surgically or report the conflict.
3. Discovery is **read-only**: no deploys, migrations, seeders, cleanup, or prod commands.
4. **Never read or copy secret values** — prefer `.env.example`, typed config, schemas, key names.

Then survey once and use it as the spine of discovery:

```bash
python3 scripts/scan_repo.py <repo-root> --json /tmp/repo_scan.json
```

It prints a compact survey (git state, runtimes, manifests, entrypoints, lifted
commands, concern signals, env-var **names only**) and writes full JSON you can
`grep`. It refuses to read real `.env` files.

## Phase 1 — Discover (verify the scan)

Use superpowers: brainstorming

Treat the scan as a hypothesis, then confirm. Read in passes; don't read everything:

1. **Map** — manifests, workspaces, top-level dirs, CI, containers, IaC, docs.
2. **Runtime** — entrypoints, DI, route/command/message registration, config binding, deployable boundaries.
3. **Concern** — deep-read **only** concerns that will get a file (see catalog).
4. **Validation** — trace one representative end-to-end flow and read its tests/config.

Signals, monorepo rules, and `⚠️ Verify` triggers: `references/project-detection.md`.
**Evidence priority on conflict:** running code & tests > committed config > CI/build
> README prose > folder names; lower confidence → `status: inferred` + `⚠️ Verify`.

**Decision gate before writing:** type(s) and runtimes mapped; exact files chosen
from the catalog; ambiguities flagged; no secrets to be copied; commands/paths
real or marked; cross-layer flow understood if multiple layers exist.

## Phase 2 — Write `CLAUDE.md`

Use superpowers: writing-plans

Compact root file, useful even if read alone (template + sections in
`references/templates.md`): overview, setup/run/test/build, repo map, context-index
pointer, working rules, generated/do-not-edit, verification. Keep depth out — link
to `.claude/context/`. Add a **nested** `CLAUDE.md` only for a subproject whose
commands/conventions/safety truly differ; include deltas only and point to root.

## Phase 3 — Generate `.claude/context/`

Use superpowers: executing-plans

Always create `index.md`. Create only the concern files the repo has (from
`references/context-catalog.md`); **skip anything mostly empty or duplicative**.
Every context file opens with frontmatter:

```yaml
---
scope: backend/api
status: verified | partial | inferred   # verified only with source evidence
sources: [path/to/evidence]
last_verified_commit: <git-sha-or-unknown>
---
```

The `index.md` is a navigation table (file · scope · read-when · canonical facts ·
status · sources), **not** a copy of the content. Shape everything per
`references/token-optimization.md`. Optionally write `.manifest.json` (file→sources
→verified-commit) so Refresh can detect drift mechanically; Phase 5 adds a
`fingerprint` block to it for the auto-refresh hooks.

## Phase 4 — Validate

Use superpowers: verification-before-completion

Apply `references/validation-checklist.md`. Minimum: `CLAUDE.md` + index exist;
index links every file and all links resolve; each file has frontmatter; paths and
commands real or `⚠️ Verify`; cross-layer flow traceable when layers exist;
generated/off-limits identified; no real secrets; nothing guessed marked `verified`.

End by reporting: files created/updated, layers detected, commands verified vs.
`⚠️ Verify`, gaps or risky assumptions, and the recommended next step.

## Phase 5 — Install auto-refresh hooks (recommended)

So the context stays honest as the repo changes, install Claude Code hooks that
detect drift and tell a future session to **Refresh**. Detection is deterministic;
the rewrite still goes through the skill's judgment — hooks never overwrite docs.
Full wiring, thresholds, and safety: `references/hooks-auto-refresh.md`.

1. Stamp a baseline fingerprint once: `python3 scripts/check_context_drift.py <root> --init`
   (writes the `fingerprint` block into `.manifest.json`).
2. Copy `scripts/check_context_drift.py` → `<root>/.claude/hooks/` (`chmod +x`).
3. Add a `hooks` block to `<root>/.claude/settings.json` — merge as siblings, never
   clobber an existing one. **Recommended default — mark mid-session, Refresh at start:**
   - `Stop` with `--stamp` — runs once per turn, so as code drifts during a session it
     auto-marks the affected context files `needs-review` with a dated marker. Cheap
     (metadata only) and it protects you *within* the session: a marked file shows its
     staleness the moment Claude opens it.
   - `SessionStart` (`startup|resume|clear|compact`) with `--quiet --directive` — at the
     start of a new session it checks once and, if drifted, prints an action-first note
     that prompts Claude to run **Refresh** (the heavy, token-spending step), batching
     all accumulated change into one update. Silent (zero cost) when fresh.
   - Optional `FileChanged` (literal manifest filenames) reacts the instant a structural
     file changes; optional `PostToolUse` (`Edit|Write|MultiEdit`, **`--quiet` only**)
     checks after every edit (adds latency).
   The `Stop` markers are transient: Refresh overwrites them and resets `status: verified`,
   so they never accumulate.
   ⚠️ Never put `--stamp` on `PostToolUse`: stamping writes `.md` files, which re-fires
   `PostToolUse` — a loop. Keep stamping on `Stop`/`SessionStart`.
4. After any Refresh, re-baseline: `python3 .claude/hooks/check_context_drift.py --update`.

Hooks detect deterministically and (with `--stamp`) update only doc *metadata*; the
full rewrite still goes through the skill's judgment in Refresh, so nothing silently
overwrites prose.

---

## Output + Safety

- Dense reference markdown: tables, exact paths, short code blocks — no padded prose.
- Never invent commands, env vars, endpoints, or paths; unknowns get `⚠️ Verify`.
- Skip empty files; never repeat a fact (link instead); keep `CLAUDE.md` short.
- Read-only by default; no destructive/prod commands unless explicitly requested with operational context.
- Never print, store, or copy real secrets, tokens, keys, certs, or prod data — env-var **names** only.
- Don't modify generated code unless asked and convention allows; preserve/report uncommitted local changes to context files.
