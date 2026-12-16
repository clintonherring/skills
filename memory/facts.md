# Durable facts

<!-- Repo facts. -->

| Key | Value | Updated |
| --- | --- | --- |
| project | clintonherring/skills | 2026-09-23 |
| memory_base | Agent Memory (NocoDB) — tables `facts` / `decisions` per `nocodb/tables.csv` | 2026-09-23 |
| memory_kit | Repo files + hooks: `memory/NOW.md`, facts, decisions; `.cursor/hooks.json` reinjects after compact | 2026-10-08 |
| memory_vault | `scripts/memory_vault.py` + `memory/vault/` (`ecc.memory.v1`); project scope gitignored | 2026-10-08 |
| ecc_source | Memory skills adapted from affaan-m/ECC (MIT); not full `ecc-universal` runtime | 2026-10-08 |
| ecc_memory_pr | https://github.com/clintonherring/skills/pull/4 (merged) | 2026-10-08 |
| memory_skills | agent-memory, unified-memory, strategic-compact, knowledge-ops, save-session, resume-session, session-lessons | 2026-10-08 |
| nocodb_env | Cloud env has NOCODB_BASE_URL, NOCODB_TOKEN, NOCODB_FACTS_TABLE, NOCODB_DECISIONS_TABLE; `nocodb_sync.py check` matches contract | 2026-10-08 |
| resume_writer | `skills/custom/resume-writer` — facts.md, voice.md, ai-era-guidelines.md, jd-matching.md, `jd_match.py`, `build-cv.js`; CVs saved as Markdown in `assets/`; working files in `tasks/applications/<company>-<role>/` | 2026-10-16 |
| clinton_voice | `skills/custom/clinton-voice` — how Clinton writes for CV/letter/LinkedIn/bio; adapted from `clintonherring/videos` `.cursor/skills/clinton-voice` (guide-calibrated register) without the video pipeline | 2026-10-17 |
| job_post_resume_writer | `job-post-resume-writer/` — generic, personal-data-free bundle (skills `job-post-resume-writer` + `my-voice`, `install.py`, `cv_check.py`, `jd_match.py`, `md_to_cvjson.py`, `build-cv.js`, `selftest.py`, fictional `examples/`); data lives in `~/.job-post-resume-writer/config.json` + chosen data dir; meant to be lifted into its own public repo | 2026-10-16 |
| notam_portal_pull | skills/custom/notam-portal-pull — Valid NOTAMs from https://hbs-notamportal.ixosystem.eu/notams → OpenSAR NocoDB notaminbox (me2vc7yz9a8xmhk); agent never writes notam or runs import; Clinton imports with docker exec opensar-backend node src/scripts/import-notams.js --source notamportal | 2026-12-05 |
| notam_portal_secrets | Cloud Runtime Secrets NOTAMPORTAL_USERNAME + NOTAMPORTAL_PASSWORD (never print/log/store in NocoDB) | 2026-12-05 |
| notam_portal_captcha | Portal login fires Google reCAPTCHA; agent stops and waits for Clinton — no solvers; headed Chrome required (headless login page was blank white) | 2026-12-05 |
| sezzle_pie_application | Sezzle Principal Infrastructure Engineer (Amsterdam); LinkedIn https://www.linkedin.com/jobs/view/4487928984/; pack in `tasks/applications/sezzle-principal-infrastructure-engineer/`; CV+review in `skills/custom/resume-writer/assets/2026-12-sezzle-principal-infrastructure-engineer*.md`; PR https://github.com/clintonherring/skills/pull/11; awaiting Clinton review | 2026-12-16 |
| public_ai_repos | clintonherring public AI portfolio: job-post-resume-writer (MIT packaged skills + Python selftest), agentic-dev-bootstrap-android (MIT durable Android agent bootstrap), smma-videos (multi-skill video DAG + gap protocol), central-guestbook (prompt-injection transparency). skills repo public but CV URL still gated. | 2026-12-16 |
| penta_soar_application | Penta Consulting Network Automation & SOAR Engineer (LinkedIn title Network Engineer); https://www.linkedin.com/jobs/view/4501983336/; pack in `tasks/applications/penta-network-automation-soar-engineer/`; CV+review in `skills/custom/resume-writer/assets/2026-12-penta-network-automation-soar-engineer*.md`; SOAR/Tufin/AlgoSec/Fortinet/Palo Alto not in facts — CV leads Cisco firewall + Python automation | 2026-12-16 |
