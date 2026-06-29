# Hooks — keep context fresh automatically

Read when installing or explaining the auto-refresh hooks. Goal: after Bootstrap,
the repo keeps its own `.claude/context/` honest — when new files appear or a
feature touches many files, Claude is told to **Refresh** instead of acting on a
stale map.

## The split: detect deterministically, rewrite with judgment

A hook is a shell command Claude Code runs at a fixed lifecycle point, so it is the
right tool for things that must happen every time. But writing an accurate
`CLAUDE.md`/context file needs judgment, which a blind script can't supply. So:

- **The hook detects + flags** drift mechanically (`scripts/check_context_drift.py`)
  and, at session start, injects a short note into Claude's context.
- **The skill rewrites** the affected files in **Refresh** mode — accurate because a
  model re-reads the evidence, not because a script guessed.

This keeps it automatic *and* correct: nothing silently overwrites docs, and the
context can't drift unnoticed.

Source: Claude Code hooks guide — https://code.claude.com/docs/en/hooks-guide
(see also the reference at https://code.claude.com/docs/en/hooks).

## What the drift checker decides

`check_context_drift.py` reads a fingerprint baseline from
`.claude/context/.manifest.json` and compares it to the repo now. It is read-only
(it lists paths via `git ls-files`; it never reads source or `.env`). Verdicts:

| Verdict | Meaning | Hook reaction |
|---|---|---|
| `ok` | within thresholds | stay quiet |
| `minor` | one small/non-structural change | optional note |
| `stale` | new manifest/workspace/top-dir, or many files changed | inject "run Refresh" |
| `no-baseline` | no fingerprint yet | tell user to `--init` / Bootstrap |

A change is **stale** (worth a refresh) when any of these is true: a structural file
appeared or moved (`package.json`, `*.csproj`, `go.mod`, `pyproject.toml`,
`schema.prisma`, `openapi.*`, `*.proto`, `Dockerfile`, …); a new monorepo workspace
or top-level area appeared; ≥ `--threshold-files` files changed since the baseline
(default 25); or ≥ `--threshold-new` brand-new files (default 12). Tune per repo
with env vars `CLAUDE_CTX_DRIFT_FILES` / `CLAUDE_CTX_DRIFT_NEW`.

## Lifecycle: init → check → refresh → update

1. **Bootstrap** writes the context, then stamps the baseline:
   `python3 .claude/hooks/check_context_drift.py --init`
2. **Hooks check** on the events below. With `--directive` on `SessionStart`, a
   `stale` verdict prints an action-first note that prompts Claude to run Refresh at
   the start of that session; clean sessions print nothing.
3. **Refresh** (the skill) updates only impacted files.
4. **Re-baseline** so the next check compares against the new state:
   `python3 .claude/hooks/check_context_drift.py --update`

## Install the script into the repo

Hooks run inside the project, so copy the checker (self-contained, stdlib only)
next to the project and make it executable:

```bash
mkdir -p .claude/hooks
cp "<skill>/scripts/check_context_drift.py" .claude/hooks/
chmod +x .claude/hooks/check_context_drift.py
```

## Wire `.claude/settings.json`

Project-level hooks live in `.claude/settings.json` (committed, shared with the
team). If the file already has a `hooks` key, add each event as a **sibling** — do
not replace the object. Use `$CLAUDE_PROJECT_DIR` for absolute paths.

**Recommended default — mark mid-session, Refresh at the next start.** Two events
working together:

- **`Stop` with `--stamp`** runs once per turn (just before Claude finishes). As code
  drifts during a session, it flips the affected context files to `status: needs-review`
  with a dated `⚠️ Possibly stale` marker — a cheap, metadata-only update that makes the
  staleness visible *inside the session*: the moment Claude opens a marked file it sees
  it's not to be trusted yet.
- **`SessionStart` with `--quiet --directive`** runs once at the top of a new session.
  Because its stdout is injected as session context, Claude reads: nothing when the
  context is fresh (`--quiet`, so zero cost), or — when `stale` — an action-first note
  telling it to run the skill in **Refresh** mode now. That batches all accumulated
  change into one update at the start, where the heavy (token-spending) work belongs.

So small changes get flagged continuously and cheaply; the expensive rewrite happens
once per session, and only when code actually drifted. The hook only detects and marks;
Claude does the rewrite (judgment preserved). The `Stop` markers are transient — Refresh
overwrites them and resets `status: verified`, so they never pile up.

````json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py --quiet --directive"
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py --stamp"
          }
        ]
      }
    ]
  }
}
````

The `--directive` phrasing is written as a *recommended first action*, not an
out-of-band system command, so it informs Claude without tripping prompt-injection
surfacing. Drop `--directive` if you only want a passive note Claude may act on; drop
the `Stop` block if you don't want in-session marking.

The events below are **optional** add-ons for extra reactivity; they add latency, not
token cost.

**Proactive** — also react the moment a structural file changes on disk.
`FileChanged`'s `matcher` is a `|`-separated list of **literal filenames** to watch
(not a regex), so list the manifests that signify architectural change:

````json
{
  "hooks": {
    "FileChanged": [
      {
        "matcher": "package.json|pnpm-workspace.yaml|turbo.json|go.mod|pyproject.toml|requirements.txt|pom.xml|build.gradle|Cargo.toml|schema.prisma|openapi.yaml|openapi.yml|openapi.json|docker-compose.yml|Dockerfile",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py"
          }
        ]
      }
    ]
  }
}
````

**Real-time, per-edit (use sparingly)** — to react after *each* file-editing tool
call rather than once per turn, `PostToolUse` with an `Edit|Write|MultiEdit` matcher
fires after file edits:

````json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_context_drift.py --quiet"
          }
        ]
      }
    ]
  }
}
````

> ⚠️ **Do not combine `--stamp` with a `PostToolUse(Edit|Write)` hook.** `--stamp`
> writes `.md` files, which is itself an edit and re-fires `PostToolUse` — a feedback
> loop. Keep stamping on `Stop` (once per turn) or `SessionStart`; keep `PostToolUse`
> read-only (`--quiet`, no `--stamp`).

Per-edit checks add latency to every edit; prefer `SessionStart` + `FileChanged` +
`Stop` for most repos and reach for `PostToolUse` only when you want a check after
every individual edit.

## Verify

After editing settings, run `/hooks` in Claude Code to confirm each event is
registered (the menu is read-only). Then test: add a throwaway `package.json` in a
new folder and start a session — the SessionStart note should report it as `stale`.

## Safety

- The checker is read-only by default; only `--init`, `--update`, and `--stamp`
  write, and only to the manifest or context-file metadata — never to source.
- It lists file paths only; it never reads `.env` or secret values.
- Hooks execute shell commands with your environment — keep the watch list and
  commands in version control and review changes like any other code.
