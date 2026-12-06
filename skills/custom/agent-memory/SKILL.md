---
name: agent-memory
description: >-
  Maintain and sync project agent memory (NOW.md, facts, decisions) so intent
  survives context compaction and model switches. Use when updating memory,
  after compaction, diagnosing memory hooks, or syncing with NocoDB Agent Memory.
---

# Agent memory

## Layers

| Layer | Role | Cost |
| --- | --- | --- |
| Rule `.cursor/rules/agent-memory.mdc` | Tiny always-on reflex | Every turn |
| This skill | Procedure: when/what to write, promote, sync | On demand |
| Hooks in `.cursor/hooks.json` | Enforcement: restore after compact, checkpoint nag | Automatic |

## Scope routing (required on every write)

Before writing NOW / facts / decisions, classify:

- **Clear repo** in play → that repo’s `memory/` (`nocodb.project` in `memory.config.json`)
- **No clear repo**, or **unclear** → `memory/overall/` (`Project=overall`)

Ask once only if mis-routing would be costly; default is **overall**.

| Path | NocoDB `Project` |
| --- | --- |
| `memory/NOW.md`, `facts.md`, `decisions.md` | this repo |
| `memory/overall/NOW.md`, `facts.md`, `decisions.md` | `overall` |

## Client split

| Client | NocoDB access | Compact / session fill |
| --- | --- | --- |
| **Local Cursor** | Python hooks + `scripts/nocodb_sync.py` | Automatic: preCompact `push-all` → postToolUse `pull-diff` (compare+fill) → reinject |
| **Cloud Agents** | **MCP** `NocoDB Base - Agent Memory` | Skill-driven: query `{overall, this project}`, compare to local md, write fills, continue |

Hooks cannot call MCP. Same tables and compare+fill rules for both.

## Compaction contract

1. **Pull** NOW / facts / decisions for `Project` in `{overall, this repo}`
2. **Compare** to local markdown
3. **Fill** missing or newer remote rows (never delete local-only rows)
4. **Use** filled local files (hook reinject or Cloud continues with updated files)

Restore order (budget ~3000 tokens, truncate from end): repo NOW → task → repo facts → repo decisions → overall NOW → overall facts → overall decisions.

## Files

| Path | Purpose |
| --- | --- |
| `memory/NOW.md` | Current goal, constraints, next action (≤ ~80 lines) |
| `memory/facts.md` | Durable project truths |
| `memory/decisions.md` | Recent decisions, newest first |
| `memory/overall/*` | Cross-repo NOW / facts / decisions |
| `memory/vault/` | Portable `ecc.memory.v1` entries (`scripts/memory_vault.py`) |
| `memory/sessions/` | Save/resume session handoff files |
| `tasks/ACTIVE` | Optional one-line slug |
| `tasks/<slug>/state.md` | Overflow task state |
| `memory.config.json` | Budgets + NocoDB env var names + `overall_project` |

## When to write

1. **Goal shift** → rewrite the right NOW (`memory/` or `memory/overall/`).
2. **Durable discovery** → add a row to the right `facts.md`.
3. **Choice made** → prepend to the right `decisions.md`.
4. **Cross-agent handoff / lesson** → `python3 scripts/memory_vault.py save|handoff` (see `unified-memory`).
5. **End of session** → `save-session` skill + NOW checkpoint (stop-hook may remind once).
6. **Before phase change** → `strategic-compact` (write to disk first).

## Companion skills (ECC-adapted)

| Skill | Role |
| --- | --- |
| `unified-memory` | Vault save/search/read/handoff (files only; no NocoDB) |
| `strategic-compact` | When to checkpoint before compaction |
| `knowledge-ops` | Which layer to store knowledge in |
| `save-session` / `resume-session` | Session files under `memory/sessions/` |
| `session-lessons` | Distill lessons without ECC learning daemons |

## NocoDB (Agent Memory base)

One base; rows scoped by `Project`. Sync via `python3 scripts/nocodb_sync.py`:

| Command | Role |
| --- | --- |
| `push-all --scope all` | Upsert facts + decisions + now (repo + overall) |
| `push-facts` / `push-decisions` / `push-now` | Scoped upserts (`--scope repo\|overall\|all`) |
| `pull-diff --scope all` | Compare remote → fill local md (post-compact) |
| `pull-facts` / `pull-now` | Project-filtered pulls (no global overwrite) |
| `check` | Schema contract vs `nocodb/tables.csv` |

**Local auto:** `afterFileEdit` pushes the touched scope; `preCompact` runs `push-all`; `postToolUse` runs `pull-diff` then reinjects; `stop` retries failed pushes. Decision pushes pass `--conversation-id` from the hook payload so new rows get `ConversationId` stamped (updates only fill the field when remote is blank — first-writer provenance).

**Cloud:** at session start (and after compaction if context looks thin), MCP-query facts/decisions/now for `Project` in `{overall, <memory.config.json project>}`, merge into local files using the same fill rules, then continue. Prefer MCP over relying on desktop hooks. When creating (or updating blank) decision rows via MCP, set `ConversationId` to the Cloud run/session id (`bc-…` or equivalent). Same-environment provenance only — desktop uuid and Cloud id are not interchangeable.

Toggle auto-push in `memory.config.json` → `nocodb.auto_push_decisions` / `auto_push_now` / `auto_push_facts` (default `true`).

Env vars: `NOCODB_BASE_URL`, `NOCODB_TOKEN`, `NOCODB_FACTS_TABLE`, `NOCODB_DECISIONS_TABLE`, `NOCODB_NOW_TABLE` (or `nocodb.now_table`).

## Diagnose

```bash
python3 scripts/memory_doctor.py
python3 scripts/nocodb_sync.py check
```

Hooks fail open by design; doctor reports missing config, flags, and script errors.

## Install into another repo

Copy `.cursor/hooks.json`, `.cursor/hooks/`, `.cursor/rules/agent-memory.mdc`, `.cursor/skills/agent-memory/`, `memory/` (including `memory/overall/`), `memory.config.json`, `scripts/memory_doctor.py`, `scripts/memory_vault.py`, `scripts/nocodb_sync.py`, `scripts/nocodb_bootstrap.py`, `schemas/memory.schema.json`, and `nocodb/tables.csv`. Set `nocodb.project` for that repo. Then run `memory_doctor.py` and `memory_vault.py init`.
