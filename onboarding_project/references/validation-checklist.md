# Validation Checklist

Run before completing any Bootstrap, Refresh, Repair, or Audit.

## Structure
- [ ] `CLAUDE.md` exists at the repo root.
- [ ] `.claude/context/index.md` exists.
- [ ] Every generated context file is linked from the index.
- [ ] Every linked file exists.
- [ ] No empty/placeholder context files were created.
- [ ] Nested `CLAUDE.md` files exist only where commands/conventions differ.

## Frontmatter
- [ ] Every context file has YAML frontmatter.
- [ ] `scope` is accurate.
- [ ] `status` is one of `verified` / `partial` / `inferred`.
- [ ] `sources` list real inspected paths where possible.
- [ ] `last_verified_commit` is the current commit only if actually verified.

## Accuracy
- [ ] Commands exist in README/scripts/build/CI or are marked `⚠️ Verify`.
- [ ] Referenced paths exist or are marked `⚠️ Verify`.
- [ ] Env vars come from examples/configs and include **no secret values**.
- [ ] Endpoint docs are traced to handlers/routes.
- [ ] Database docs are traced to migrations/entities/schema.
- [ ] Frontend API calls are traced to client/service files.
- [ ] Generated files identify source of truth and regenerate command or `⚠️ Verify`.

## Full-stack contract checks (if backend + frontend both exist)
- [ ] At least one UI → API → backend → data flow is documented.
- [ ] API client source of truth is identified.
- [ ] Generated client outputs are marked do-not-edit.
- [ ] Stale/missing OpenAPI/proto/schema is flagged.
- [ ] DTO duplication / manual-contract risk is flagged.

## Token economy (the reason these files exist)
- [ ] `CLAUDE.md` is short and points to context rather than inlining it.
- [ ] `index.md` is a routing table, not a copy of the facts.
- [ ] No fact is repeated across files (linked instead).
- [ ] No DTO/schema/handler bodies pasted in; sources linked.
- [ ] File count matches repo scale (see catalog scale guide) — nothing speculative.
- [ ] Each kept file passes the "would this save tokens?" test in `token-optimization.md`.
- [ ] Refresh/Audit removed stale lines, not only added.
- [ ] **Lossless:** every project fact present before this pass is still present or
      linked — no entrypoint, command, env-var name, contract, or `⚠️ Verify` was
      dropped while trimming (see `token-optimization.md` → Lossless).

## Safety
- [ ] No real secrets, tokens, keys, certificates, or production payloads.
- [ ] Destructive commands not recommended by default.
- [ ] Production deploy/migration commands guarded or excluded.
- [ ] Vendor/generated/binary/large files not deep-scanned unnecessarily.

## Auto-refresh hooks (if installed, Phase 5)
- [ ] `.claude/context/.manifest.json` has a `fingerprint` block (`--init` was run).
- [ ] `.claude/hooks/check_context_drift.py` exists and is executable.
- [ ] `.claude/settings.json` is valid JSON and its `hooks` merged as siblings (didn't clobber an existing block).
- [ ] At least a `SessionStart` (`startup|resume|clear|compact`) hook runs the checker.
- [ ] For per-session auto-Refresh, the `SessionStart` hook uses `--quiet --directive`.
- [ ] If docs should auto-update on code change, a `Stop` hook runs the checker with `--stamp`.
- [ ] `--stamp` appears only on `Stop`/`SessionStart`, never on `PostToolUse` (stamping writes files → would loop).
- [ ] `FileChanged` matcher lists literal manifest filenames (not a regex).
- [ ] Hook commands use `python3` and `$CLAUDE_PROJECT_DIR` (absolute), not `python` or relative paths.
- [ ] Re-baseline step (`--update`) is documented/applied after Refresh.

## Final report
State: files created/updated; major layers detected; commands verified vs.
`⚠️ Verify`; gaps or risky assumptions; and the recommended next action if context
could not be fully verified.
