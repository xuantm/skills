#!/usr/bin/env python3
"""
scan_repo.py - Deterministic, read-only repository survey for Claude onboarding.

WHY THIS EXISTS
---------------
Discovering a repo by hand costs many tool round-trips (ls, find, grep, cat) and
the model re-derives the same mechanical facts every time. This script does that
survey once and prints compact JSON, so Claude spends its tokens on judgement
(architecture, contracts, safety) instead of plumbing.

It NEVER prints secret VALUES. It reports the existence and key NAMES of env
files only. It is read-only: it opens files for reading and writes nothing.

USAGE
-----
    python3 scan_repo.py [REPO_ROOT] [--json out.json] [--max-bytes N] [--full]

    REPO_ROOT     Path to scan. Default: current directory.
    --json PATH   Also write the JSON to PATH (still prints a summary to stdout).
    --max-bytes   Per-file read cap when sniffing manifests/configs. Default 200000.
    --full        Print the full JSON to stdout instead of the compact summary.

OUTPUT (JSON keys)
------------------
    root, scanned_at, git{commit,branch,dirty,remote}
    counts{files_total, files_by_ext (top), dirs_total, skipped_dirs}
    workspaces[]            monorepo/workspace markers found
    manifests[]             {path, kind} for package/build manifests
    runtimes[]              detected language/framework signals with evidence paths
    entrypoints[]           likely app/CLI/worker entrypoints
    commands{scripts...}    raw script blocks lifted from manifests (npm/make/etc.)
    env_files[]             {path, keys[]}  -- NAMES ONLY, never values
    concern_signals{...}    concern -> [evidence paths]  (auth, db, messaging, ...)
    ci[], containers[], iac[], docs[], tests_hint[]
    notes[]                 anything the model should double-check

Exit code is always 0 unless the root does not exist.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

# --------------------------------------------------------------------------- #
# Configuration: what to skip, what to notice.
# --------------------------------------------------------------------------- #

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", "out", "coverage",
    "target", "bin", "obj", ".next", ".nuxt", ".cache", "__pycache__",
    ".venv", "venv", "env", ".idea", ".vscode", ".gradle", ".mvn",
    ".terraform", ".pytest_cache", ".mypy_cache", ".tox", ".svelte-kit",
    "Pods", "DerivedData", ".dart_tool",
}

# Files we read a little of to lift commands / detect frameworks.
MANIFEST_KINDS = {
    "package.json": "node",
    "pnpm-workspace.yaml": "node-workspace",
    "lerna.json": "node-workspace",
    "nx.json": "node-workspace",
    "turbo.json": "node-workspace",
    "pom.xml": "maven",
    "build.gradle": "gradle",
    "build.gradle.kts": "gradle",
    "settings.gradle": "gradle",
    "settings.gradle.kts": "gradle",
    "go.mod": "go",
    "Cargo.toml": "rust",
    "pyproject.toml": "python",
    "requirements.txt": "python",
    "Pipfile": "python",
    "setup.py": "python",
    "Gemfile": "ruby",
    "composer.json": "php",
    "pubspec.yaml": "dart",
    "Makefile": "make",
    "makefile": "make",
    "Taskfile.yml": "task",
    "justfile": "just",
}

SOLUTION_EXT = {".sln", ".csproj", ".fsproj", ".vbproj"}

WORKSPACE_MARKERS = [
    "pnpm-workspace.yaml", "lerna.json", "nx.json", "turbo.json",
    "go.work", "rush.json",
]

ENTRYPOINT_HINTS = [
    # (regex on relative path, label)
    (re.compile(r"(^|/)main\.(go|py|rs|ts|js)$"), "main"),
    (re.compile(r"(^|/)Program\.cs$"), "dotnet-program"),
    (re.compile(r"(^|/)Startup\.cs$"), "dotnet-startup"),
    (re.compile(r"(^|/)app\.(py|js|ts)$"), "app"),
    (re.compile(r"(^|/)server\.(py|js|ts)$"), "server"),
    (re.compile(r"(^|/)index\.(js|ts)$"), "index"),
    (re.compile(r"(^|/)manage\.py$"), "django-manage"),
    (re.compile(r"(^|/)wsgi\.py$"), "wsgi"),
    (re.compile(r"(^|/)asgi\.py$"), "asgi"),
    (re.compile(r"Application\.java$"), "spring-application"),
    (re.compile(r"(^|/)cmd/[^/]+/main\.go$"), "go-cmd"),
]

# Concern signals: concern -> list of (regex on lowercased relative path).
CONCERN_PATTERNS = {
    "api_contracts": [r"openapi", r"swagger", r"\.proto$", r"schema\.graphql$", r"\.graphql$"],
    "auth": [r"auth", r"jwt", r"oauth", r"oidc", r"security", r"guard", r"interceptor", r"middleware"],
    "authorization": [r"permission", r"role", r"policy", r"scope", r"rbac", r"abac"],
    "multitenancy": [r"tenant", r"multitenan"],
    "feature_flags": [r"feature.?flag", r"launchdarkly", r"unleash", r"togglz", r"flagsmith"],
    "database": [r"migration", r"migrate", r"\.sql$", r"schema\.prisma$", r"flyway", r"liquibase",
                 r"alembic", r"entities?/", r"repositor", r"dbcontext"],
    "messaging": [r"kafka", r"rabbit", r"\bsqs\b", r"\bsns\b", r"pubsub", r"redis.?stream",
                  r"consumer", r"producer", r"\bdlq\b", r"outbox", r"inbox"],
    "caching": [r"redis", r"memcache", r"cache"],
    "observability": [r"opentelemetry", r"\botel\b", r"prometheus", r"grafana", r"tracing",
                      r"metrics", r"healthcheck", r"health.?check", r"actuator"],
    "compliance_audit": [r"audit", r"\bpii\b", r"retention", r"gdpr", r"hipaa", r"\bsox\b"],
    "background_jobs": [r"celery", r"sidekiq", r"\bbull\b", r"quartz", r"hangfire", r"scheduler",
                        r"cron", r"worker", r"hostedservice"],
    "ddd_cqrs": [r"domain/", r"aggregate", r"valueobject", r"value_object", r"mediatr",
                 r"command.?handler", r"query.?handler", r"bounded.?context"],
    "generated_code": [r"generated", r"\.g\.(cs|dart|ts)$", r"__generated__", r"codegen"],
}

CI_HINTS = [
    ".github/workflows", ".gitlab-ci.yml", "azure-pipelines.yml", "Jenkinsfile",
    ".circleci/config.yml", "bitbucket-pipelines.yml", ".drone.yml", ".buildkite",
]
CONTAINER_HINTS = ["Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml", ".dockerignore"]
IAC_HINTS = [".tf", ".tfvars", "Chart.yaml", "values.yaml", "kustomization.yaml", "ansible", "serverless.yml", "template.yaml", "cdk.json"]
DOC_HINTS = ["README", "CONTRIBUTING", "ARCHITECTURE", "docs/", "ADR", "CHANGELOG"]
TEST_DIR_HINTS = ["test", "tests", "spec", "__tests__", "e2e", "integration", "cypress", "playwright"]

ENV_KEY_RE = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{2,})\s*=", re.MULTILINE)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def run_git(root: str, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", root, *args],
            capture_output=True, text=True, timeout=10,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return None


def read_head(path: str, max_bytes: int) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return fh.read(max_bytes)
    except Exception:
        return ""


def rel(root: str, path: str) -> str:
    return os.path.relpath(path, root).replace(os.sep, "/")


# --------------------------------------------------------------------------- #
# Command extraction (kept deliberately shallow & safe)
# --------------------------------------------------------------------------- #

def lift_npm_scripts(text: str) -> dict:
    try:
        data = json.loads(text)
    except Exception:
        return {}
    scripts = data.get("scripts") if isinstance(data, dict) else None
    return scripts if isinstance(scripts, dict) else {}


def lift_make_targets(text: str) -> list[str]:
    targets = []
    for line in text.splitlines():
        m = re.match(r"^([a-zA-Z0-9_.-]+):(?!=)", line)
        if m and m.group(1).lower() not in {".phony"}:
            targets.append(m.group(1))
    return targets[:40]


# --------------------------------------------------------------------------- #
# Main scan
# --------------------------------------------------------------------------- #

def scan(root: str, max_bytes: int) -> dict:
    root = os.path.abspath(root)
    result: dict = {
        "root": root,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "git": {},
        "counts": {},
        "workspaces": [],
        "manifests": [],
        "runtimes": [],
        "entrypoints": [],
        "commands": {},
        "env_files": [],
        "concern_signals": {},
        "ci": [],
        "containers": [],
        "iac": [],
        "docs": [],
        "tests_hint": [],
        "notes": [],
    }

    # Git metadata
    commit = run_git(root, "rev-parse", "HEAD")
    if commit:
        result["git"] = {
            "commit": commit,
            "branch": run_git(root, "rev-parse", "--abbrev-ref", "HEAD"),
            "dirty": bool(run_git(root, "status", "--porcelain")),
            "remote": run_git(root, "config", "--get", "remote.origin.url"),
        }
    else:
        result["git"] = {"commit": None, "note": "not a git repo or git unavailable"}

    ext_counter: Counter = Counter()
    dirs_total = 0
    files_total = 0
    skipped = set()
    concern_hits: dict = defaultdict(set)
    runtime_evidence: dict = defaultdict(set)
    dotnet_solutions: list = []

    for dirpath, dirnames, filenames in os.walk(root):
        # prune skip dirs in place
        pruned = []
        for d in list(dirnames):
            if d in SKIP_DIRS or (d.startswith(".") and d not in {".github", ".codex", ".claude"}):
                skipped.add(d)
                pruned.append(d)
        dirnames[:] = [d for d in dirnames if d not in pruned]
        dirs_total += len(dirnames)

        for name in filenames:
            files_total += 1
            full = os.path.join(dirpath, name)
            rpath = rel(root, full)
            rlow = rpath.lower()
            ext = os.path.splitext(name)[1].lower()
            if ext:
                ext_counter[ext] += 1

            # workspace markers
            if name in WORKSPACE_MARKERS:
                result["workspaces"].append(rpath)

            # .NET solutions/projects
            if ext in SOLUTION_EXT:
                dotnet_solutions.append(rpath)
                runtime_evidence["dotnet"].add(rpath)

            # manifests
            kind = MANIFEST_KINDS.get(name)
            if kind:
                result["manifests"].append({"path": rpath, "kind": kind})
                head = read_head(full, max_bytes)
                runtime_evidence[kind.split("-")[0]].add(rpath)
                # lift commands
                if name == "package.json":
                    scripts = lift_npm_scripts(head)
                    if scripts:
                        result["commands"].setdefault("npm_scripts", {})[rpath] = scripts
                    # framework sniff
                    for fw in ("next", "nuxt", "vite", "@angular/core", "react",
                               "vue", "svelte", "express", "@nestjs/core", "fastify", "koa"):
                        if f'"{fw}"' in head:
                            runtime_evidence[fw.replace("@", "").replace("/core", "")].add(rpath)
                elif name in {"Makefile", "makefile"}:
                    tg = lift_make_targets(head)
                    if tg:
                        result["commands"].setdefault("make_targets", {})[rpath] = tg
                elif name == "pyproject.toml":
                    for fw in ("fastapi", "django", "flask", "celery"):
                        if fw in head.lower():
                            runtime_evidence[fw].add(rpath)
                elif name == "pom.xml" or name.startswith("build.gradle"):
                    if "spring" in head.lower():
                        runtime_evidence["spring"].add(rpath)

            # env files: record NAMES only, never values
            if name == ".env.example" or name.endswith(".env.example") or name in {".env.sample", ".env.template"}:
                head = read_head(full, max_bytes)
                keys = ENV_KEY_RE.findall(head)
                result["env_files"].append({"path": rpath, "keys": sorted(set(keys))[:60]})
            elif name == ".env" or re.match(r"^\.env\.", name):
                # Do NOT read real .env values; just flag presence.
                result["env_files"].append({"path": rpath, "keys": ["<not read: real env, values withheld>"]})
                result["notes"].append(f"Found real env file {rpath}; values intentionally not read.")

            # entrypoints
            for rx, label in ENTRYPOINT_HINTS:
                if rx.search(rpath):
                    result["entrypoints"].append({"path": rpath, "kind": label})
                    break

            # CI / containers / iac / docs / tests
            if any(h in rpath for h in CI_HINTS):
                result["ci"].append(rpath)
            if name in CONTAINER_HINTS or name.startswith("Dockerfile"):
                result["containers"].append(rpath)
            if ext in {".tf", ".tfvars"} or name in {"Chart.yaml", "values.yaml", "kustomization.yaml", "serverless.yml", "cdk.json"}:
                result["iac"].append(rpath)
            base_up = name.upper()
            if any(base_up.startswith(d.upper()) for d in ["README", "CONTRIBUTING", "ARCHITECTURE", "CHANGELOG"]) or "/adr" in rlow or rlow.startswith("adr"):
                result["docs"].append(rpath)

            # concern signals
            for concern, pats in CONCERN_PATTERNS.items():
                for p in pats:
                    if re.search(p, rlow):
                        concern_hits[concern].add(rpath)
                        break

        # test directory hints (by dir name)
        base = os.path.basename(dirpath).lower()
        if base in TEST_DIR_HINTS:
            result["tests_hint"].append(rel(root, dirpath))

    # finalize counts
    result["counts"] = {
        "files_total": files_total,
        "dirs_total": dirs_total,
        "files_by_ext": dict(ext_counter.most_common(20)),
        "skipped_dirs": sorted(skipped),
    }

    # runtimes (sorted, capped evidence)
    runtimes = []
    for rt, evid in sorted(runtime_evidence.items()):
        runtimes.append({"runtime": rt, "evidence": sorted(evid)[:5]})
    result["runtimes"] = runtimes

    # concern signals (cap evidence per concern to keep JSON small)
    result["concern_signals"] = {
        c: sorted(list(paths))[:8] for c, paths in sorted(concern_hits.items())
    }

    # de-dup + cap a few noisy lists
    for key in ("ci", "containers", "iac", "docs", "tests_hint", "workspaces", "entrypoints"):
        if key == "entrypoints":
            seen = set()
            uniq = []
            for e in result[key]:
                t = (e["path"], e["kind"])
                if t not in seen:
                    seen.add(t)
                    uniq.append(e)
            result[key] = uniq[:40]
        else:
            result[key] = sorted(set(result[key]))[:40]

    if dotnet_solutions:
        result["dotnet_solutions"] = sorted(set(dotnet_solutions))[:20]

    # heuristics / notes
    if result["workspaces"] or len([m for m in result["manifests"] if m["kind"] == "node"]) > 1:
        result["notes"].append("Multiple manifests / workspace markers suggest a monorepo or multi-package layout.")
    if not result["manifests"] and not dotnet_solutions:
        result["notes"].append("No standard manifest detected at expected depth; confirm project type manually.")
    if files_total > 8000:
        result["notes"].append(f"Large repo ({files_total} files scanned); sample deep-reads and record skipped areas.")

    return result


def compact_summary(data: dict) -> str:
    """Human-skimmable summary so stdout stays cheap; full JSON goes to --json."""
    g = data.get("git", {})
    lines = []
    lines.append(f"root: {data['root']}")
    if g.get("commit"):
        lines.append(f"git: {g['commit'][:10]} ({g.get('branch')}){' DIRTY' if g.get('dirty') else ''}")
    c = data["counts"]
    lines.append(f"files: {c['files_total']}  dirs: {c['dirs_total']}")
    top_ext = ", ".join(f"{k}:{v}" for k, v in list(c["files_by_ext"].items())[:8])
    lines.append(f"top ext: {top_ext}")
    if data["workspaces"]:
        lines.append(f"workspaces: {', '.join(data['workspaces'])}")
    lines.append("runtimes: " + (", ".join(r["runtime"] for r in data["runtimes"]) or "none detected"))
    lines.append("manifests: " + (", ".join(f"{m['path']}({m['kind']})" for m in data["manifests"][:12]) or "none"))
    if data.get("dotnet_solutions"):
        lines.append("dotnet: " + ", ".join(data["dotnet_solutions"][:8]))
    lines.append("entrypoints: " + (", ".join(e["path"] for e in data["entrypoints"][:10]) or "none obvious"))
    lines.append("concerns: " + (", ".join(data["concern_signals"].keys()) or "none detected"))
    if data["ci"]:
        lines.append("ci: " + ", ".join(data["ci"][:5]))
    if data["containers"]:
        lines.append("containers: " + ", ".join(data["containers"][:5]))
    if data["env_files"]:
        lines.append("env files: " + ", ".join(e["path"] for e in data["env_files"][:6]))
    if data["notes"]:
        lines.append("notes:")
        for n in data["notes"]:
            lines.append(f"  - {n}")
    lines.append("")
    lines.append("(full JSON written to --json path if provided; rerun with --full for everything)")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Read-only repo survey for Claude onboarding.")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--json", dest="json_out", default=None)
    ap.add_argument("--max-bytes", type=int, default=200000)
    ap.add_argument("--full", action="store_true")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.root):
        print(f"error: not a directory: {args.root}", file=sys.stderr)
        return 1

    data = scan(args.root, args.max_bytes)

    if args.json_out:
        try:
            with open(args.json_out, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
        except Exception as exc:  # pragma: no cover
            print(f"warning: could not write {args.json_out}: {exc}", file=sys.stderr)

    if args.full:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(compact_summary(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
