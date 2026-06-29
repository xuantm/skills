# Token Optimization Reference

Read when shaping the skill's own footprint or the generated context. The goal is
blunt: every file here should *save* a future session more tokens than it costs
to read. A context set that is never cheaper to consult than re-reading the repo
is a net loss — delete it rather than ship it.

## Contents
- The disclosure model (what loads when)
- Lossless: compress transport, never content
- Per-file budgets
- Anti-bloat rules
- The "would this save tokens?" test
- Cheap-discovery checklist
- Worked before/after

---

## The disclosure model

Three load tiers. Spend the fewest tokens in the tiers that load most often.

| Tier | Loads | Cost discipline |
|---|---|---|
| Frontmatter (`name` + `description`) | every session, for every skill | one tight paragraph; this is triggering, not docs |
| `SKILL.md` body | whenever this skill triggers | orchestration + routing only; no catalogs/templates inline |
| `references/*`, `scripts/*` | only when the routing table sends you there | may be long; one file per concern so unrelated detail never loads |

Mirror this in the **output**:

| Output tier | Loads for the consuming agent | Discipline |
|---|---|---|
| `CLAUDE.md` | first, almost always | short; commands + map + pointers |
| `.claude/context/index.md` | when the agent needs to find something | a routing table, not content |
| `.claude/context/<concern>/*.md` | only when working in that concern | the real detail lives here |

The index is the load-bearing optimization: if it accurately says "read X only
when doing Y," the agent reads one file instead of ten.

---

## Lossless: compress transport, never content

Token optimization here is **lossless about the project**. You compress the *form* a
fact travels in; you never drop the fact. A smaller file that still names every
entrypoint, command, contract, and gotcha is the win. A smaller file that quietly
forgets the migration command is a regression, no matter how lean it looks.

| Safe to cut (transport) | Never cut (project knowledge) |
|---|---|
| Restating what the code/stack obviously does | Entrypoints, run/build/test/migrate commands |
| Duplicated facts (keep one, link the rest) | API routes, contracts, schemas (as **source links**) |
| Pasted DTO/schema/handler bodies (link instead) | Env-var **names**, required services, ports |
| Hedging, intros, conclusions, restated headings | Non-default choices, gotchas, footguns, safety boundaries |
| Verbose prose a table can carry | Ownership, deploy boundaries, generated-source-of-truth |
| Areas you legitimately sampled vs. crawled | Anything marked `⚠️ Verify` (a known unknown is information) |

Test each cut: *"Could a future session still act correctly without re-reading the
repo?"* If removing a line would force a re-crawl or risk a wrong change, it was
content, not transport — keep it (as a pointer if not a value). On Refresh/Audit,
when you compress a section, confirm every prior fact is still present or linked
before saving (see the lossless check in `validation-checklist.md`).

---

## Per-file budgets

Soft targets, not hard limits — go over when the repo genuinely needs it, but
justify it to yourself first.

| File | Target | Hard smell-test |
|---|---|---|
| `SKILL.md` body | ≤ ~250 lines | if longer, push a section into `references/` |
| `CLAUDE.md` | ≤ ~120 lines | if longer, you're inlining context that belongs in a concern file |
| `index.md` | one row per context file | if it contains paragraphs of facts, you copied content into the map |
| A concern file | ≤ ~150 lines | if longer, split by sub-area (e.g. `api-catalog` vs `auth`) |
| Frontmatter `description` | ≤ ~80 words | triggering only |

For any reference or context file over ~300 lines, add a short **Contents** list
at the top so a reader can jump without loading the whole thing into working
memory.

---

## Anti-bloat rules

These are where tokens actually leak.

1. **Say each fact once.** If two files need the same fact, put it in the more
   specific file and *link* from the other. Duplication multiplies update cost and
   read cost, and invites contradictions.
2. **Tables over prose.** A row carries the same facts as a paragraph in a
   fraction of the tokens and is easier to diff on Refresh.
3. **Link, don't transcribe.** Point to `src/auth/jwt.ts:42`; do not paste the
   handler. The agent can open the file when it needs the body.
4. **No DTO/schema dumps.** Record the *source path* of a schema, not its fields.
   Generated artifacts especially: name the source of truth and the regenerate
   command, nothing more.
5. **Drop the obvious.** A senior engineer reading the stack doesn't need "React
   is a UI library." Spend tokens on what's specific and non-discoverable: the
   *non-default* choices, the gotchas, the safety boundaries.
6. **Cut ceremony.** No "Introduction", "Conclusion", restated headings, or
   throat-clearing. Frontmatter + facts.
7. **Prune on every pass.** Refresh and Audit should *remove* stale or low-value
   lines, not only add. Net size should stay flat or shrink as the repo matures.
8. **Prefer the scanner's JSON to re-deriving facts.** If `repo_scan.json`
   already has the manifest list, runtimes, or env-var names, cite it; don't
   re-walk the tree by hand.

---

## The "would this save tokens?" test

Before creating or keeping any context file, answer yes to both:

- **Reuse:** will a future session need this *without* wanting to read the
  underlying files anyway? (If they'd open the source regardless, a pointer beats
  a summary.)
- **Compression:** is the file meaningfully smaller than the evidence it
  replaces, while staying accurate? (If your "summary" is as long as the code,
  link to the code.)

If either is no, skip the file or collapse it into the index.

---

## Cheap-discovery checklist

Discovery is where a careless session burns the most tokens. Keep it lean:

- Run `scripts/scan_repo.py` **first**; read its summary before any manual `cat`.
- Read manifests and entrypoints in full; **sample** large or repetitive trees.
- Never deep-read skipped areas (deps, build output, vendor, generated, fixtures,
  binaries, lockfiles) unless they are the task.
- Follow imports only when they reveal architecture, not for completeness.
- Batch related reads; avoid one-file-per-call walks when a single survey covers it.
- For large repos, record which areas you sampled vs. skipped instead of forcing
  full coverage.

---

## Worked before/after

**Bloated (don't):**
```markdown
## Authentication
This service uses authentication. Authentication is important for security.
The login endpoint is implemented in the auth controller. When a user logs in,
they send a username and a password. The system then checks the password against
the stored hash using bcrypt with 10 rounds, and if it matches, it issues a JWT
token containing the user id, the email, the role, and an expiry of 3600 seconds,
which the frontend stores and sends back on every request in the Authorization
header as a Bearer token...
```

**Tight (do):**
```markdown
## Auth
| Fact | Source |
|---|---|
| Login | `POST /auth/login` → `src/auth/auth.controller.ts:31` |
| Hash | bcrypt, 10 rounds → `src/auth/hash.ts` |
| Token | JWT {sub,email,role}, exp 3600s → `src/auth/jwt.strategy.ts` |
| Transport | `Authorization: Bearer` header |
> ⚠️ Verify: refresh-token flow not found.
```

Same information, a fraction of the tokens, trivially diffable, and it tells the
agent exactly which file to open for the body.
