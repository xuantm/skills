#!/usr/bin/env python3
"""
check_context_drift.py — decide whether .claude/context/ is stale.

Self-contained (stdlib only) and safe to run from a Claude Code hook:
  - read-only by default; never reads file *contents* except the manifest it owns
    and (only with --stamp) context-file frontmatter. It never reads .env or source.
  - compares a cheap structural fingerprint of the repo against a baseline stored in
    .claude/context/.manifest.json, and prints a verdict a human or Claude can act on.

Typical wiring (see references/hooks-auto-refresh.md):
  after Bootstrap writes the context:   python3 .claude/hooks/check_context_drift.py --init
  SessionStart hook (auto-Refresh):     python3 .claude/hooks/check_context_drift.py --quiet --directive
  FileChanged / Stop hook:               python3 .claude/hooks/check_context_drift.py
  after a Refresh updates the context:   python3 .claude/hooks/check_context_drift.py --update

Verdicts:
  ok          fingerprint matches within thresholds
  minor       a small change (e.g. one new non-structural file) — informational only
  stale       a refresh is warranted (new manifest/workspace/top-dir, or many files changed)
  no-baseline no manifest fingerprint yet — run --init (or Bootstrap the skill first)

Exit code is 0 by default (so a SessionStart hook never breaks the session). Pass
--exit-code to exit 1 when the verdict is "stale" (useful for stricter gates).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

# ---- structural signals -----------------------------------------------------
# Presence/movement of these files implies the architecture itself changed.
STRUCTURAL_NAMES = {
    "package.json", "pnpm-workspace.yaml", "turbo.json", "nx.json", "lerna.json",
    "go.mod", "cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts",
    "settings.gradle", "requirements.txt", "pyproject.toml", "pipfile",
    "composer.json", "gemfile", "mix.exs", "dockerfile", "docker-compose.yml",
    "docker-compose.yaml", "schema.prisma", "openapi.yaml", "openapi.yml",
    "openapi.json", "serverless.yml", "serverless.yaml", "manifest.yaml",
}
STRUCTURAL_SUFFIXES = (".csproj", ".fsproj", ".sln", ".proto", ".tf")

# Monorepo roots whose immediate children are treated as workspaces/services.
WORKSPACE_ROOTS = {"apps", "packages", "services", "libs", "modules", "cmd",
                   "internal", "projects"}

# Directories never worth fingerprinting.
SKIP_DIRS = {
    ".git", "node_modules", "dist", "build", "out", ".next", ".nuxt", ".svelte-kit",
    "coverage", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache",
    "vendor", "target", "bin", "obj", ".idea", ".vscode", ".gradle", ".turbo",
    ".terraform", "tmp", ".cache",
}

DEFAULT_THRESHOLD_FILES = 25  # changed files since baseline => stale
DEFAULT_THRESHOLD_NEW = 12    # brand-new files since baseline => stale


# ---- git helpers (graceful when there is no git) ----------------------------
def git(root: str, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", root, *args],
            capture_output=True, text=True, timeout=20,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return out.stdout


def is_git(root: str) -> bool:
    return git(root, "rev-parse", "--is-inside-work-tree") is not None


def git_lines(root: str, *args: str) -> list[str]:
    out = git(root, *args)
    if not out:
        return []
    return [ln for ln in out.splitlines() if ln.strip()]


# ---- path inventory ---------------------------------------------------------
def _own_artifact(rel_path: str) -> bool:
    """Files we generate (.claude/) must not count as project drift."""
    return rel_path == ".claude" or rel_path.startswith(".claude/")


def list_paths(root: str) -> list[str]:
    """Relative POSIX paths of tracked (git) or walked (non-git) files,
    excluding our own .claude/ artifacts."""
    if is_git(root):
        tracked = git_lines(root, "ls-files")
        untracked = git_lines(root, "ls-files", "--others", "--exclude-standard")
        paths = set(tracked) | set(untracked)
        return sorted(p for p in paths if not _own_artifact(p))
    paths: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and d != ".claude"
                       and not d.startswith(".git")]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            rp = os.path.relpath(full, root).replace(os.sep, "/")
            if not _own_artifact(rp):
                paths.append(rp)
    return sorted(set(paths))


def is_structural(rel_path: str) -> bool:
    base = os.path.basename(rel_path).lower()
    return base in STRUCTURAL_NAMES or rel_path.lower().endswith(STRUCTURAL_SUFFIXES)


def build_fingerprint(root: str) -> dict:
    paths = list_paths(root)
    structural = sorted(p for p in paths if is_structural(p))[:300]
    top_dirs: set[str] = set()
    workspaces: set[str] = set()
    for p in paths:
        parts = p.split("/")
        if len(parts) >= 2:
            d0 = parts[0]
            if d0 not in SKIP_DIRS and not d0.startswith("."):
                top_dirs.add(d0)
                if d0.lower() in WORKSPACE_ROOTS:
                    workspaces.add(f"{parts[0]}/{parts[1]}")
    joined = "\n".join(paths).encode("utf-8", "replace")
    commit = (git(root, "rev-parse", "HEAD") or "").strip() or None
    branch = (git(root, "rev-parse", "--abbrev-ref", "HEAD") or "").strip() or None
    return {
        "commit": commit,
        "branch": branch,
        "tracked_count": len(paths),
        "paths_sha256": hashlib.sha256(joined).hexdigest(),
        "structural": structural,
        "top_dirs": sorted(top_dirs),
        "workspaces": sorted(workspaces),
    }


def changed_since(root: str, base_commit: str | None,
                  base_paths: set[str], cur_paths: set[str]) -> list[str]:
    """Best-effort set of files changed since the baseline (excludes .claude/)."""
    if is_git(root) and base_commit:
        diff = git(root, "diff", "--name-only", base_commit, "--")
        if diff is not None:
            changed = set(ln for ln in diff.splitlines() if ln.strip())
            changed |= set(git_lines(root, "ls-files", "--others", "--exclude-standard"))
            return sorted(p for p in changed if not _own_artifact(p))
    # Fallback: symmetric difference of inventories (adds + removes).
    return sorted(base_paths ^ cur_paths)


# ---- manifest read/write ----------------------------------------------------
def load_manifest(path: str) -> dict | None:
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def write_manifest(path: str, fp: dict, existing: dict | None, *, updating: bool) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = dict(existing) if isinstance(existing, dict) else {}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    data.setdefault("files", [])
    if "generated_at" not in data:
        data["generated_at"] = now
    if updating:
        data["updated_at"] = now
    data["repo_commit"] = fp.get("commit")
    data["fingerprint"] = fp
    data["last_checked"] = now
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


# ---- drift evaluation -------------------------------------------------------
def evaluate(root: str, manifest: dict, thr_files: int, thr_new: int) -> dict:
    base = manifest.get("fingerprint")
    if not isinstance(base, dict):
        return {"verdict": "no-baseline", "reasons": [
            "No fingerprint in .manifest.json — run with --init or Bootstrap the skill."]}

    cur = build_fingerprint(root)

    new_structural = sorted(set(cur["structural"]) - set(base.get("structural", [])))
    gone_structural = sorted(set(base.get("structural", [])) - set(cur["structural"]))
    new_top = sorted(set(cur["top_dirs"]) - set(base.get("top_dirs", [])))
    new_ws = sorted(set(cur["workspaces"]) - set(base.get("workspaces", [])))
    count_delta = cur["tracked_count"] - int(base.get("tracked_count", 0))
    paths_moved = cur["paths_sha256"] != base.get("paths_sha256")

    # Change magnitude: exact via git when a baseline commit exists; otherwise we
    # only stored a path hash, so fall back to add/remove deltas (modifications to
    # existing files are invisible without git, which is acceptable for non-git repos).
    if is_git(root) and base.get("commit"):
        changed_list = changed_since(root, base.get("commit"), set(), set())
        changed_count = len(changed_list)
        added = [p for p in git_lines(root, "diff", "--name-only",
                                      "--diff-filter=A", base.get("commit"), "--")
                 if not _own_artifact(p)]
        untracked = [p for p in git_lines(root, "ls-files", "--others",
                                          "--exclude-standard")
                     if not _own_artifact(p)]
        new_count = len(set(added) | set(untracked))
    else:
        changed_count = abs(count_delta)
        new_count = max(count_delta, 0)

    reasons: list[str] = []
    if new_structural:
        reasons.append(f"new structural file(s): {', '.join(new_structural[:6])}"
                       + ("…" if len(new_structural) > 6 else ""))
    if gone_structural:
        reasons.append(f"removed structural file(s): {', '.join(gone_structural[:6])}"
                       + ("…" if len(gone_structural) > 6 else ""))
    if new_ws:
        reasons.append(f"new workspace/service: {', '.join(new_ws[:6])}"
                       + ("…" if len(new_ws) > 6 else ""))
    if new_top:
        reasons.append(f"new top-level area: {', '.join(new_top[:6])}"
                       + ("…" if len(new_top) > 6 else ""))
    if changed_count >= thr_files:
        reasons.append(f"{changed_count} files changed since baseline "
                       f"(threshold {thr_files})")
    if new_count >= thr_new:
        reasons.append(f"{new_count} new files since baseline (threshold {thr_new})")

    if reasons:
        verdict = "stale"
    elif paths_moved or count_delta != 0:
        verdict = "minor"
        reasons.append(f"{changed_count} file(s) changed since baseline "
                       f"(below thresholds)")
    else:
        verdict = "ok"

    return {
        "verdict": verdict,
        "reasons": reasons,
        "changed_files": changed_count,
        "new_files": new_count,
        "new_structural": new_structural,
        "removed_structural": gone_structural,
        "new_workspaces": new_ws,
        "new_top_dirs": new_top,
        "count_delta": count_delta,
        "baseline_commit": base.get("commit"),
        "current_commit": cur.get("commit"),
        "threshold_files": thr_files,
        "threshold_new": thr_new,
    }


# ---- optional: stamp stale context files (opt-in, additive) -----------------
def stamp_stale(context_dir: str, manifest: dict, changed: list[str]) -> list[str]:
    """Mark context files whose sources intersect changed files as needs-review.

    Additive and idempotent: flips frontmatter status to `needs-review` and inserts
    a single ⚠️ marker after the frontmatter. Touches only files under context_dir.
    """
    stamped: list[str] = []
    changed_set = set(changed)
    today = datetime.now(timezone.utc).date().isoformat()
    marker = f"> ⚠️ Possibly stale (auto-detected {today}) — verify against current code."
    entries = manifest.get("files") if isinstance(manifest.get("files"), list) else []

    def touched(sources: list[str]) -> bool:
        # Match a changed path against a declared source by path semantics, not raw
        # substring: a source is either an exact file or a directory prefix. (A loose
        # `s in c` test mis-flags e.g. source "src/api" against "x/src/api-helpers".)
        for s in sources or []:
            s = s.rstrip("/")
            for c in changed_set:
                if c == s or c.startswith(s + "/"):
                    return True
        return False

    targets = set()
    for e in entries:
        ctx = e.get("context")
        if ctx and touched(e.get("sources", [])):
            targets.add(ctx)
    # If we can't map sources, fall back to flagging the index only.
    if not targets:
        idx = os.path.join(context_dir, "index.md")
        if os.path.isfile(idx):
            targets.add(os.path.relpath(idx, os.path.dirname(context_dir)))

    for rel in targets:
        # rel may be repo-relative (".claude/context/...") or already absolute-ish
        candidate = rel
        if not os.path.isabs(candidate):
            # try context_dir-relative then repo-relative
            base_repo = os.path.dirname(os.path.dirname(context_dir))  # repo root
            candidate = os.path.join(base_repo, rel)
        if not os.path.isfile(candidate):
            continue
        try:
            with open(candidate, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        if marker in text:
            continue
        lines = text.splitlines()
        out: list[str] = []
        in_fm = False
        fm_done = False
        inserted = False
        for i, ln in enumerate(lines):
            if i == 0 and ln.strip() == "---":
                in_fm = True
                out.append(ln)
                continue
            if in_fm and not fm_done:
                if ln.strip() == "---":
                    fm_done = True
                    in_fm = False
                    out.append(ln)
                    continue
                if ln.lower().startswith("status:"):
                    ln = "status: needs-review"
                out.append(ln)
                continue
            if fm_done and not inserted:
                out.append("")
                out.append(marker)
                inserted = True
            out.append(ln)
        if not fm_done:  # no frontmatter; prepend marker
            out = [marker, ""] + lines
        with open(candidate, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")
        stamped.append(candidate)
    return stamped


# ---- human-readable rendering ----------------------------------------------
def render(result: dict, *, quiet: bool, directive: bool = False) -> str:
    v = result["verdict"]
    if v == "no-baseline":
        return ("ℹ️  No Claude-context baseline found.\n"
                "    Run: python3 .claude/hooks/check_context_drift.py --init\n"
                "    (or Bootstrap with the claude_onboarding_project skill first).")
    if v == "ok":
        return "" if quiet else "✅ Claude context fingerprint OK — no refresh needed."
    if v == "minor":
        if quiet:
            return ""
        return (f"ℹ️  Minor change since baseline "
                f"({result['changed_files']} file(s)) — refresh optional.")
    # stale
    bullets = "\n".join(f"   - {r}" for r in result["reasons"])
    short = (result.get("baseline_commit") or "unknown")[:8]
    if directive:
        # Stronger, action-first phrasing for SessionStart: this stdout is injected
        # as session context, so it reads as a recommended first action rather than a
        # spoofed system command (which would trip prompt-injection surfacing).
        return (
            "The Claude project context in .claude/context/ is STALE — the repo "
            "changed since it was last verified (auto-detected at session start). "
            "Recommended first action this session, before relying on that context: "
            "run the `claude_onboarding_project` skill in Refresh mode to update only "
            "the impacted .claude/context/ files for the changes below, then re-baseline "
            "with `python3 .claude/hooks/check_context_drift.py --update`.\n"
            f"{bullets}\n"
            f"(baseline {short}; {result['changed_files']} file(s) changed since.)"
        )
    return (
        "⚠️  Claude context looks STALE (auto-detected).\n"
        f"{bullets}\n"
        "   Action: run the `claude_onboarding_project` skill in **Refresh** mode to\n"
        "   update .claude/context/, then run:\n"
        "       python3 .claude/hooks/check_context_drift.py --update\n"
        f"   (baseline {short}; {result['changed_files']} file(s) changed since)."
    )


# ---- CLI --------------------------------------------------------------------
def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Detect Claude-context drift.")
    ap.add_argument("root", nargs="?", default=os.environ.get("CLAUDE_PROJECT_DIR", "."))
    ap.add_argument("--manifest", default=None,
                    help="manifest path (default <root>/.claude/context/.manifest.json)")
    ap.add_argument("--context-dir", default=None,
                    help="context dir (default <root>/.claude/context)")
    ap.add_argument("--init", action="store_true",
                    help="write the baseline fingerprint and exit")
    ap.add_argument("--update", action="store_true",
                    help="recompute the baseline after a refresh and exit")
    ap.add_argument("--stamp", action="store_true",
                    help="when stale, mark affected context files needs-review (writes)")
    ap.add_argument("--json", dest="as_json", action="store_true",
                    help="emit the verdict as JSON")
    ap.add_argument("--threshold-files", type=int,
                    default=int(os.environ.get("CLAUDE_CTX_DRIFT_FILES",
                                               DEFAULT_THRESHOLD_FILES)))
    ap.add_argument("--threshold-new", type=int,
                    default=int(os.environ.get("CLAUDE_CTX_DRIFT_NEW",
                                               DEFAULT_THRESHOLD_NEW)))
    ap.add_argument("--exit-code", action="store_true",
                    help="exit 1 when the verdict is stale (default always 0)")
    ap.add_argument("--quiet", action="store_true",
                    help="suppress human text for ok/minor verdicts")
    ap.add_argument("--directive", action="store_true",
                    help="on stale, print an action-first 'run Refresh now' message "
                         "(for SessionStart, whose stdout is injected as context)")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    if not os.path.isdir(root):
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 1
    context_dir = args.context_dir or os.path.join(root, ".claude", "context")
    manifest_path = args.manifest or os.path.join(context_dir, ".manifest.json")

    if args.init or args.update:
        existing = load_manifest(manifest_path)
        if args.update and existing is None:
            print("error: --update needs an existing manifest; use --init first",
                  file=sys.stderr)
            return 1
        fp = build_fingerprint(root)
        write_manifest(manifest_path, fp, existing, updating=args.update)
        verb = "updated" if args.update else "initialized"
        print(f"baseline {verb}: {os.path.relpath(manifest_path, root)} "
              f"(commit {(fp['commit'] or 'none')[:8]}, {fp['tracked_count']} files)")
        return 0

    manifest = load_manifest(manifest_path)
    if manifest is None:
        result = {"verdict": "no-baseline", "reasons": [
            f"manifest not found: {os.path.relpath(manifest_path, root)}"]}
    else:
        result = evaluate(root, manifest, args.threshold_files, args.threshold_new)

    if args.stamp and result.get("verdict") == "stale" and manifest is not None:
        changed = changed_since(
            root, result.get("baseline_commit"), set(), set(list_paths(root)))
        stamped = stamp_stale(context_dir, manifest, changed)
        result["stamped"] = stamped

    if args.as_json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        text = render(result, quiet=args.quiet, directive=args.directive)
        if text:
            print(text)

    if args.exit_code and result.get("verdict") == "stale":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
