# Sezzle — Principal Infrastructure Engineer

Recruiter: (none named on LinkedIn) · Office: Amsterdam · Source: https://www.linkedin.com/jobs/view/4487928984/ · Saved 2026-12-16

## Problems this employer needs solved

1. **Hard infrastructure at scale on AWS + Kubernetes + Aurora.** Throughput, latency, capacity bottlenecks, and resilience as traffic and data volume grow. Stack is named: AWS, Kubernetes (EKS preferred), Aurora RDS (MySQL/Postgres).
2. **Production ownership under pressure.** On-call, major-incident recovery, evidence-based triage from logs/metrics/traces, then lasting fixes from postmortems (not ticket-only fixes).
3. **AI-assisted SRE tooling that is safe to run.** Incident investigation, runbooks, capacity/toil reduction, with bounded permissions, reviewable actions, and measurable results.
4. **Cross-team system thinking in fintech.** Connect customer journeys and transaction patterns to infra demand; work with app eng, Security, Compliance; improve cost and reliability beyond one service.

## Keywords that matter (from the JD)

Lead: AWS, Kubernetes, infrastructure architecture, incident response / on-call, observability, AI-assisted operational tooling, IAM / networking, reliability / resilience  
Support: automation / IaC, RDS / databases, production debugging (DNS, CloudTrail), financial-services reliability and compliance  
Nice to have: Aurora/MySQL/Postgres depth, Golang/Python tooling, Terraform, EKS by name, Prometheus/Grafana stack, multi-region / DR testing, Gitlab CI/CD, payments/fintech

## JD → evidence

| JD ask | Evidence in facts.md | Bullet / where it goes |
|--------|----------------------|------------------------|
| 12+ years infra / platform / SRE-adjacent | 20+ years; Platform Engineer (JET); Principal Architect (CGI/Suitsupply); Infrastructure Architect 15y Allan Gray | Summary + Experience |
| AWS production (compute, IAM, networking) | AWS since 2016; AWS Solutions Architect Associate; JET AWS platform; IAM/DNS change review; CloudTrail | Skills + JET + Allan Gray |
| Kubernetes in production | JET: AWS and Kubernetes platform; incident tracing across infra | Skills + JET |
| Evidence-based incident triage (logs, metrics, traces) | JET: Datadog, CloudTrail, PRs, infrastructure changes → root cause; problem management into the standard | JET bullets |
| AI-assisted incident investigation / ops tooling | JET: reusable AI agent skills for incident investigation and ticket/change review (no repo link) | First JET bullet (rule 5) |
| Reliability / HA where downtime matters | Allan Gray VPN 100% uptime since Mar 2020; financial-services estate 7 offices / ~1500 staff | Allan Gray |
| Networking, DNS, TLS-adjacent fundamentals | Career networking (Cisco, VPN, WAN/DC); JET DNS/IAM review | Skills + JET + Allan Gray |
| Architecture → documented decisions | Business cases, project/tech docs (CGI); infrastructure direction (Allan Gray); standards/supportability (Suitsupply) | CGI / Allan Gray / Suitsupply |
| Security + compliance collaboration | Operational security; risk/compliance-driven controls at Allan Gray; C2M2 advice for clients | Skills + Allan Gray / Suitsupply intro |
| Fintech / financial services reliability | Allan Gray (asset management); smaller financial-services clients alongside Suitsupply | Summary + Allan Gray |
| Observability (comparable stack) | Datadog at JET; monitoring/troubleshooting career-long; SolarWinds historically | Skills (Datadog, not Prometheus) |
| Safe changes / review before close | JET: review DNS, IAM, access before tickets closed | JET |
| Bachelor's / similar technical degree | BCom (Hons) Information Systems, UCT | Education |
| NL / Amsterdam practical | Almere near Amsterdam; Arbeid vrij toegestaan, TWV niet vereist | Contact / status line |

## Honest gaps (do not fake)

- **Aurora RDS / MySQL / Postgres depth** (query tuning, replication, failover, migrations) → omit DBA ownership. Facts now support **RDS IAM auth incident investigation** (worked examples); say that, not Aurora admin.
- **EKS by name** → facts now support OneEKS / EKS as the production estate Clinton investigates on. OK to say EKS/OneEKS in investigation context; still not cluster-lifecycle ownership.
- **Golang** → still not in facts; omit.
- **Python** → now supported via public `job-post-resume-writer` automation (stdlib). OK for tooling/automation wording, not as primary language for Sezzle’s Golang stack.
- **Terraform / IaC** → correlate apply/CI evidence in incidents (facts); do **not** claim Terraform author/owner.
- **Load/stress testing, capacity models, cost-per-workload numbers** → no numbers; omit quantified scaling claims; ask if any exist.
- **SLOs / error budgets, backpressure, load shedding** → not in facts; omit jargon.
- **DR exercises against RTO/RPO** → omit; resilience example is the lockdown VPN, not a DR test programme.
- **Prometheus / Grafana / Loki / Tempo** → use Datadog as comparable; do not name Prometheus stack.
- **Gitlab CI/CD** → omit.
- **24/7 on-call rotation willingness** → ask Clinton before letter claims it.
- **Multi-region / chaos engineering** → omit.
- **Title match** → current title is Platform Engineer; Principal was at CGI/Suitsupply. Lead with platform + principal architecture tenure, not inflate JET title.

## Emphasis decision

Lead with: **(1)** AWS + OneEKS/Kubernetes platform work and evidence-based incident RCA at Just Eat Takeaway, **(2)** AI-assisted investigation/change-review tooling plus packaged public agent skills (direct JD ask), **(3)** long financial-services infrastructure ownership and resilience at Allan Gray.  
Support with: architecture/docs/standards from CGI and Suitsupply; networking/IAM/security depth; NL location; Python automation for agent tooling.  
Leave out: retail Meraki/POS/Jamf detail (wrong employer problem); Rituals partner map; ServiceNow store training as a lead; unused retail keywords from jd_match UNUSED list.

## Open questions for Clinton

- JET AI skills: before/after investigation time, how many incidents/tickets, how many engineers use them? (needed for rule 4/5 metrics)
- JET: Entra ID — roughly how many internal users?
- Are you willing to join a 24/7 on-call rotation for this role?
- Any load-test, capacity, cost, or DR numbers you can verify from JET or earlier?
- Prefer headline as Platform / Infrastructure Engineer, or keep Enterprise Architect framing?
- For this Sezzle application: may we put URLs for `job-post-resume-writer` / `agentic-dev-bootstrap-android` / `central-guestbook` on the CV or only in the letter?
