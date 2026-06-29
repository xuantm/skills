# Claude Onboarding Project Skill

Generates token-efficient, evidence-backed Claude context for a repository:

```text
CLAUDE.md
.claude/context/index.md
.claude/context/<concern>/*.md
.claude/context/.manifest.json   # file→source map + fingerprint for drift detection
.claude/settings.json            # optional: hooks that auto-flag drift
.claude/hooks/check_context_drift.py  # optional: deterministic drift detector
```

## Use

```text
Use claude_onboarding_project to bootstrap CLAUDE.md and .claude/context for this repo.
```

Also triggers on: onboarding a new/inherited repo, "generate CLAUDE.md", "set up
.claude/context", documenting a codebase for Claude Code, refreshing context after
changes, or auditing context drift.

## Design

Progressive disclosure at two levels:

- **The skill** — `SKILL.md` is a lean orchestrator + routing table. Catalogs,
  templates, patterns, and checklists live in `references/` and load only when a
  task needs them.
- **The output** — a short `CLAUDE.md` + a routing `index.md` + per-concern files,
  so a future session reads one small file instead of crawling the repo. Budgets
  and anti-bloat rules: `references/token-optimization.md`.

`scripts/scan_repo.py` runs first and replaces dozens of manual `ls`/`grep`/`cat`
calls with one compact survey. It is read-only and never reads real `.env` values.

**Lossless optimization.** Trimming compresses *transport* (link instead of paste,
tables over prose, drop the obvious) but never drops project facts — entrypoints,
commands, contracts, env-var names, gotchas, and `⚠️ Verify` items always survive.

**Stays fresh automatically.** After Bootstrap, optional Claude Code hooks run
`scripts/check_context_drift.py` (self-contained, read-only by default). The
recommended default pairs two events: a `Stop` hook (`--stamp`) marks the affected
context files `needs-review` as code drifts during a session — cheap, metadata only,
and visible the moment Claude opens a marked file — while a `SessionStart` hook
(`--quiet --directive`) checks at the start of the next session and, when stale,
prompts Claude to run **Refresh**, batching the accumulated change into one update
where the token cost belongs (and staying silent when fresh). Optional `FileChanged`
and per-edit `PostToolUse` hooks add extra reactivity. Detection is deterministic and
only ever touches doc *metadata* (markers are transient — Refresh clears them); the
full rewrite still goes through the skill's judgment, so prose is never silently
overwritten. See `references/hooks-auto-refresh.md`.

## Layout

```text
claude_onboarding_project/
├── SKILL.md                    # orchestrator + reference routing
├── scripts/
│   ├── scan_repo.py            # deterministic read-only repo survey → JSON
│   └── check_context_drift.py  # read-only drift detector for auto-refresh hooks
└── references/
    ├── project-detection.md
    ├── context-catalog.md
    ├── templates.md
    ├── token-optimization.md   # budgets, disclosure, anti-bloat, lossless rule
    ├── hooks-auto-refresh.md   # Claude Code hooks that auto-flag drift
    ├── backend-patterns.md
    ├── frontend-patterns.md
    ├── contracts-patterns.md
    ├── database-patterns.md
    ├── ddd-cqrs-patterns.md
    ├── microservice-patterns.md
    ├── security-checklist.md
    ├── observability-ops-checklist.md
    └── validation-checklist.md
```

## Upgraded from `codex_onboarding_project`

- Targets Claude / Claude Code (`CLAUDE.md`, `.claude/context/`) instead of
  Codex (`AGENTS.md`, `.codex/context/`).
- Adds `scripts/scan_repo.py` for cheap, deterministic discovery.
- Adds `references/token-optimization.md` and token-economy validation.
- Adds `.manifest.json` for mechanical drift detection on Refresh.
- Slimmer `SKILL.md` (orchestration only) with a richer reference set.
