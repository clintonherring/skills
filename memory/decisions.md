# Recent decisions

<!-- Newest first. -->

| Date | Decision | Rationale |
| --- | --- | --- |
| 2026-12-16 | Penta Network Automation CV leads with Cisco firewall/network security, Python scripting, change-review automation, and multi-vendor Cisco/Radware/Raytheon; omit FortiSOAR, Cortex XSOAR, Tufin, AlgoSec, Fortinet, and Palo Alto product claims | Map-not-stuff; JD is SOAR-product heavy and those tools are not in facts.md — gaps stay in match.md until Clinton confirms exposure |
| 2026-12-16 | Sezzle PIE CV leads with JET AWS/K8s + incident RCA, AI investigation tooling, and Allan Gray financial-services infra; omit Aurora DBA, Golang, Terraform, named EKS, Prometheus, Gitlab CI, and unverified scaling/cost/DR claims | Map-not-stuff against facts.md; JD wants those depths but Clinton has not verified them — gaps stay in match.md / letter until he answers open questions |
| 2026-12-05 | On LVNL NOTAM portal captcha/2FA/terms: stop, describe screen, wait for Clinton; resume same session after clear | Skill contract; Cursor expects humans to clear captchas; guessing/solving is disallowed |
| 2026-11-06 | Install the memory kit into `opensarcompanion` and `pocketatc` by copying from this repo | App repos need compaction survival too; this repo stays the source of truth for the kit |
| 2026-10-16 | `resume-writer` skill owns the canonical CV fact base and JD workflow; `clinton-cv` keeps the Rituals notes and original extract | One fact file to correct; AI-era rules (ATS layout, map-not-stuff, brain-dump bullets, verified numbers, proven AI) apply to every application |
| 2026-10-08 | Snapshot `memory/NOW.md` to Noco `now` table on edit (pull-now for Cloud) | Lets Cloud read live intent without merging every session; still checkpoint via git for branch history |
| 2026-10-08 | Treat NocoDB Agent Memory as live on this Cloud env | `nocodb_sync.py check` + doctor both pass with all `NOCODB_*` vars set |
| 2026-10-08 | Port ECC memory skills via stdlib Python vault, not full `ecc-universal` | Cloud Agents need repo-local tooling; optional npm later for official MCP |
| 2026-09-23 | Use repo files + hooks for compaction survival | Cursor Memories is per-user/app-scoped and unreachable to Cloud Agents |
