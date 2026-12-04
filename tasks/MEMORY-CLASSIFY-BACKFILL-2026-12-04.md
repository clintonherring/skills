# Memory classify + backfill — 2026-12-04

## Done

- `facts.Project` column live; 8 bootstrap rows set to `clintonherring/skills`
- Kit updated in skills (sync commands, hooks, skill, overall files, tests)
- Copied kit to: monitoring, opensarcompanion, pocketatc, infrastructure, apex, agentic-dev-bootstrap-android
- Classification via `scripts/oneoff_classify_memory.py` (monitoring: opensar/NOTAM/flight-area → overall; others: cross-cutting ECC/memory rules → overall)
- `push-all --scope all` from each kit repo
- Fixed apex + agentic `nocodb.project` (were falling back to skills and briefly overwrote skills NOW; restored)

## Not done

- opensar-dev / rover: no agent-memory kit yet
- Cloud MCP compare+fill: skill documented; not live-tested in a Cloud session

## Classify counts (approx)

| Repo | decisions repo/overall | facts repo/overall |
| --- | --- | --- |
| monitoring | 17 / 20 | 13 / 20 |
| opensarcompanion | 18 / 6 | 12 / 1 |
| pocketatc | 5 / 6 | 6 / 1 |
| infrastructure | 1 / 5 | 7 / 1 |
| skills | 6 / 6 | 11 / 2 |
| apex / agentic | mostly overall seed | thin |
