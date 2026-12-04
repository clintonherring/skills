# Recent decisions (overall)

<!-- Newest first. Cross-repo choices. -->

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-11-10 | All memory goes to the NocoDB Agent Memory DB; never install or keep the older NOW.md-only kit | Clinton's memory lives in the DB; a repo that only writes NOW.md silently drops state for Cloud and other machines |
| 2026-10-08 | Global ECC in Cursor via junctions + always-on `ecc-way-of-working`; Ultra default model = Auto (Cost) | Intentional ECC workflow across all projects; Auto Cost beats pinning frontier models on Ultra |
| 2026-12-04 | agent-memory only for NocoDB work; leave unified-memory (vault files) unchanged | unified-memory has no NocoDB; focusing agent-memory avoids dual systems |
| 2026-12-04 | After compaction: pull NocoDB (overall + this Project), compare to local md, fill missing/stale, then reinject; preCompact pushes first | Local-only restore misses Cloud/archive rows; hooks cannot call MCP so sync is via nocodb_sync.py |
| 2026-12-04 | Memory scope: clear repo → per-repo Project; unclear or no repo → overall; agent classifies each NOW/fact/decision write | Keeps shared choices out of one repo’s hot file while still one NocoDB base |
| 2026-12-04 | Local Cursor uses Python hooks for NocoDB sync; Cloud Agents use Agent Memory MCP for the same compare+fill | Hooks cannot call MCP; Cloud should not rely on desktop compact hooks |
