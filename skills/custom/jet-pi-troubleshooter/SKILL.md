---
name: jet-pi-troubleshooter
description: >-
  Investigate and root-cause production incidents (PIs) at JET, and support IFA host-assist
  work during a PI. Use this skill when a user wants to troubleshoot a PI, find the root cause,
  check what changed, or when IFA is asked to identify a live host, confirm script vs container,
  reconstruct operator commands, inspect or stop a process, or stand by for a manual start.
  Triggers on phrases like "troubleshoot this PI", "what caused this outage", "find the root
  cause", "stop this script", "which instance do I log into", "what did they run", "is it still
  running", "investigate this incident", or any request to correlate changes with production
  failures or help on a production host during a PI.
  Do NOT use for pi timeline, pi catchup, pi post-mortem, or pi prodmeet commands -- those
  belong to jet-pi-summary.
---

# PI Troubleshooter

## Self-Improving Context

Before starting any investigation:
1. **Check `examples/`** for past PI investigations with similar symptoms or affected services
2. **Apply `learnings.md`** patterns -- known root causes, common correlations, shortcuts
3. **Search past Jira tickets** for similar issues -- the fix may already be documented in comments or linked retro tickets

After completing an investigation:
- The user may say **"new pi example"** to capture this PI as a reference for future investigations

---

Systematically investigate production incidents by correlating five evidence streams:
1. **Jira ticket data** -- timeline, impacted components, comments, linked tickets
2. **Datadog observability** -- error logs, metrics spikes, events during the incident window
3. **GitHub PR history** -- recent infrastructure and application changes in key repositories
4. **AWS events** -- CloudTrail console changes, CloudWatch alarms, Route53 record modifications
5. **Wiz security** -- vulnerabilities, misconfigurations, security issues on affected resources, and **resource lookups** (find which account/region any resource -- by name, IP, hostname, ARN, etc. -- belongs to via the cloud resource graph)

The goal is to move from "something is broken" to "this specific change caused it" as fast as possible. Some PI requests are host-assist work rather than RCA: identify the live machine, confirm what is running, reconstruct commands, or stop one process. Use **IFA Operational Assist** for those.

## Choose the workflow

1. **RCA / cause-finding** -- follow **Investigation Workflow**.
2. **Host assist** -- follow **IFA Operational Assist**. Still read the PI ticket for scope, market, and the exact ask.
3. **Both** -- do the assist work first if someone is waiting on a host action, then continue RCA if asked.

Do not reboot a host, stop every process, or start an application rerun unless the owning team explicitly asks for that named action.

## Prerequisites

### Always load (core PI toolkit)
- **jet-company-standards** -- JET conventions, auth patterns, shared tool setup (foundation)
- **jet-datadog** -- `pup` logs/metrics/events (`DD_SITE=datadoghq.eu`, `--storage=flex`)
- **jet-aws** -- CloudTrail, CloudWatch, Route53, SSO profiles
- **wiz-skill** -- resource graph, account/region lookup, vulns/misconfigs, blast radius. **Use Wiz as a universal resource lookup tool**

> **JET skills are maintained at** `github.je-labs.com/ai-platform/skills` (master branch, `skills/` path). If a skill is outdated locally, pull the latest with `skill-manager.ps1 sync-remote jet` or fetch directly via `gh api`.

If a tool is not on PATH, check `toolkit/` for Windows-specific locations, setup instructions, and PowerShell escaping tips.
Toolkit root: `C:\Users\ClintonHerring\Documents\ai\skills\toolkit\` — `backstage.md`, `confluence.md`, `cursor-agent-shell.md`, `wiz.md`, `acli.md`, `gh.md`, `pup.md`.

```powershell
$env:PATH = "C:\Users\ClintonHerring;C:\Users\ClintonHerring\pup;$env:PATH"
```

### Companion skills — load explicitly when the investigation needs them

Do **not** reinvent these workflows. **Read and follow the named skill** when the condition matches.

| When you need… | Load / call |
|----------------|-------------|
| Jira ticket view/search/transition/comment beyond basics | **jet-jira** |
| Breaking epics / refining tickets during PI follow-up | **jet-jira-refinement** |
| Structured interview to flesh out a PI-related story | **jet-jira-story-interview** |
| Drafting / updating PI ticket narrative & acceptance | **jet-ticket-copilot** |
| Confluence runbooks / wiki pages | **jet-confluence** (+ `toolkit/confluence.md` → prefer `acli confluence`) |
| TechDocs / software-catalog / people / teams in Backstage | **jet-backstage** (+ `toolkit/backstage.md`; refresh `BACKSTAGE_API_KEY` each session if needed) |
| Component → repo / team / AWS account / env metadata | **jet-platform-metadata** |
| GHE PR/issue/API patterns beyond basic `gh` | **jet-github** |
| Commit / PR message conventions | **jet-git-standards** |
| Addressing review comments on infra/app PRs found in the PI | **jet-address-pr-review-comments** |
| Blast radius / who owns a dependency / ownership graph | **jet-dependency-impact** |
| Whether monitors/SLOs/alerts for the service are adequate | **jet-datadog-monitoring-audit** |
| Partner-facing Datadog access / partner monitor paths | **partner-access-datadog** |
| DR posture / failover discovery for affected services | **jet-dr-discovery** |
| Aura reliability patterns / related product reliability | **jet-aura-reliability** |
| AuthN/Z, SSO, IAM, security control failures | **jet-auth-security** |
| Canary / Argo Rollouts / progressive delivery issues | **jet-canary-setup** |
| .NET memory leak / OOM on EKS | **jet-dotnet-memory-leak-eks** |
| Unmanaged / shadow DNS domain issues | **jet-unmanaged-domain** |
| “Is there a skill for X?” mid-investigation | **jet-discover-skills** |
| TGW→Cloud WAN cutover / inspection path / `cloudwan-inspection` dash | **jet-cloudwan-migration** (local fork) → `references/cloudwan-inspection.md` |
| Flux ML pipeline outage (if in blast radius) | **flux** |
| PI timeline / catchup / post-mortem / prodmeet write-up | **jet-pi-summary** (not this skill) |
| K8s pod/node debugging deep-dive | **jet-k8s-debugger** |
| PagerDuty incident correlation | **jet-pagerduty** |
| Finding which GitHub repo owns a Jira component | **jet-jira-repo-finder** |
| Formal runbook generation after RCA | **jet-runbook** |
| Host login during a PI | IFA Okta PAM guide `docs/how-to-guides/okta-privileged-access/working-with-okta-pam.md` |

## IFA/docs Reference (Live Resource)

> **This is a live GitHub repo** -- always fetch the latest content via `gh api` rather than relying on cached copies. The structure below is a L0/L1 index; fetch individual files for L2 detail when investigating a specific symptom type.

**Repo**: `IFA/docs` on `github.je-labs.com` (TechDocs for GBPI/IFA)

**How to read a doc**:
```powershell
gh api --hostname github.je-labs.com /repos/IFA/docs/contents/docs/<path> --jq .content | 
  % { [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($_)) }
```

### L0: Structure Map

```
docs/
├── runbooks/                    # Incident response procedures
├── how-to-guides/               # Operational procedures
│   ├── databases/               # MySQL, replication, Galera, InnoDB
│   ├── proxysql/                # ProxySQL enable/disable servers
│   ├── domain-routing/          # Cloudflare, WAF, microservices routing
│   ├── network/                 # TGW, DNS zones, Route53, VPN
│   ├── procedures/              # CDN, merge requests, server phase-out
│   ├── puppet/                  # Puppet config management
│   ├── teleport/                # Teleport access
│   └── okta-privileged-access/  # Okta elevated access
├── aws/
│   ├── auth/                    # GCP cross-auth
│   └── NAT_Gateway/             # NAT gateway overview
└── guidelines/                  # Monitoring, audit logging, SDLC, patch mgmt
```

### L1: Symptom-to-Doc Mapping

Use this to quickly find the right doc during an investigation:

| Symptom | Fetch this doc | Path |
|---|---|---|
| Network disruption, packet loss, connectivity | Network disruptions runbook | `docs/runbooks/network-disruptions.md` |
| Database replication lag, slave stop, max connections | Database issues runbook | `docs/runbooks/database-issues-in-production.md` |
| Environment unreachable, DC/AWS/AZ failure | Environments runbook | `docs/runbooks/environments-unreachableunavailable.md` |
| Cloudflare HTTP 500s, WAF blocks, CDN issues | Cloudflare general runbook | `docs/runbooks/cloudflare-general.md` |
| Puppet/Vault token retrieval failure | Puppet Vault token runbook | `docs/runbooks/puppetserver-was-unable-to-retrieve-a-valid-vault-token.md` |
| TMS unavailable, orders not displaying | TMS issues runbook | `docs/runbooks/tms-issues.md` |
| AWS SCP blocking actions | SCP runbook | `docs/runbooks/aws-organizations-scp.md` |
| Backup job failures | Backup runbook | `docs/runbooks/backup-jobs-failingfailed.md` |
| Slave stopped, replication broken | Slave stop guide | `docs/how-to-guides/databases/slave-stopped-on-production.md` |
| Too many DB connections | Connections guide | `docs/how-to-guides/databases/too-many-connections.md` |
| Large InnoDB history length | InnoDB guide | `docs/how-to-guides/databases/large-innodb-history-length.md` |
| Aurora master switch needed | Aurora switch guide | `docs/how-to-guides/databases/switch-aurora-master.md` |
| ProxySQL server enable/disable | ProxySQL guide | `docs/how-to-guides/proxysql/enabling-or-disabling-a-mysql-server.md` |
| Domain routing / subfolder proxy | Domain routing guide | `docs/how-to-guides/domain-routing/runbooks-domain-routing.md` |
| DNS zone locations, which account owns what | DNS zones guide | `docs/how-to-guides/network/dns-hosted-zones-locations-just-eat-and-other.md` |
| Transit gateway routing | TGW guide | `docs/how-to-guides/network/aws-tgw-overview.md` |
| DDoS attack suspected | DDoS guide | `docs/how-to-guides/ddos-protection.md` |

> **Enhancement note**: When a PI investigation leads you to an IFA/docs page that resolved the issue, add the path to this mapping table so future investigations find it faster.

## IFA Operational Assist

Use this when IFA is paged to help on a host during a PI: identify the instance, confirm script vs container, see what another operator ran, stop one process, or stand by for a manual start.

Keep IFA scope small. Application deploy, dry-run, data cleanup, and rerun belong to the owning team unless they explicitly ask IFA to run a named command.

### 1. Get the ask in writing

Need: PI/INC id, host or how to find it, market or job id, and the exact action. For a stop: which process, and what must keep running. For a start: the full command they intend to run.

Do not act on a vague "stop invoicing" or "restart it" without that scope.

### 2. Identify the live host

Use Datadog first, then confirm on the box.

- Group the relevant logs by `host`
- Prefer the host whose logs are live execute, not dry-run
- A backup or prodlike host can still emit similar logs
- If Datadog is unclear, ask the owning team which host is live

Then log in with Okta PAM (`sft login` / `sft ssh <host>`).

### 3. Confirm script vs container vs service

On the host:

```bash
hostname
ps -eo pid,ppid,user,lstart,cmd | grep '[p]hp\|[j]ava\|[p]ython'
sudo docker ps
sudo systemctl status <guessed-service>
```

A named systemd unit or Docker service may be inactive while the live job is a host process started by cron. Stopping the inactive unit does not stop the live job.

Root crontab is often the wrong place. Check the deploy/cron user crontab if the job is scheduled.

### 4. Reconstruct what someone else ran

`.bash_history` is incomplete while that session is still open, and it can show an older session. `sudo su` writes later commands to root's history. Use the live audit trail:

```bash
who
sudo journalctl -t logger --since "1 hour ago" | grep audit
sudo journalctl -t sudo --since "1 hour ago"
```

Datadog (`DD_SITE=datadoghq.eu`, Flex):

```text
host:<hostname> service:logger *audit*
host:<hostname> service:sudo
host:<hostname> service:sshd
```

`ps -aux | grep <name>` is enough to discover processes. Prefer `ps -eo pid,ppid,user,lstart,cmd` plus `/proc/<PID>/cmdline` before a stop.

### 5. Stop only the requested process

Match the full command line, including market/country/job id. Confirm the PID, then stop that PID only. If the owner is another user, `sudo` is required. Plain `kill` sends SIGTERM.

```bash
ps -eo pid,ppid,user,lstart,cmd | grep '[<job>]'
tr '\0' ' ' < /proc/<PID>/cmdline; echo
sudo kill <PID>
ps -eo pid,ppid,user,lstart,cmd | grep '[<job>]'
```

Confirm in Datadog that the stopped job went quiet and any job that should keep running is still writing logs.

### 6. Later status, completion, and standby

Re-query Datadog before trusting an earlier process list. PIDs change as a batch moves to the next step.

- Logs still arriving: the job is running
- Completion line plus no later logs: the job finished
- Empty `ps` after completion: idle, not a failed restart
- Empty `ps` while a deploy is still running: the rerun may not have started yet

If the owning team will start it manually, ask for:

1. Exact command, copied in full
2. Host
3. User, and whether they used `sudo` or `screen`
4. Directory
5. Terminal output or error
6. Market/job id and execute vs dry-run
7. Whether the production deploy has finished

Do not pick or start the command unless they explicitly ask IFA to run it.

### 7. Report back

Host, command line, PID if relevant, time, what was left running, and whether the next action belongs to IFA or the owning team.

See `examples/pi-37785-invoicing-host-assist.md`.

## Investigation Workflow

The investigation is **evidence-driven**. You start broad, and whenever a finding from one source gives you new information (a hostname, an ARN, a timestamp, a username), you take that back to the other sources to narrow down. Don't loop for the sake of looping -- only go back when you have something new to look for.

```
  Jira → incident window, components, symptoms
                    │
                    ▼
         ┌──── Start broad ────┐
         │                     │
      Datadog               GitHub PRs
      (errors)              (recent changes)
         │                     │
         └──── new info? ──────┘
                    │
        ┌───yes─────┴─────no──────┐
        │                         │
   Take the new info         Widen the search
   (hostname, ARN,           or check CloudTrail /
    error code, IP)          Wiz for other angles
   back to the other
   sources to narrow
        │                         │
        └─────────┬───────────────┘
                  │
       ┌──────────┴──────────┐
       │                     │
  AWS CloudTrail /       Wiz Security
  CloudWatch             (vulnerabilities,
  (confirm state         misconfigs on
   changes, catch        affected resources,
   console changes)      security context)
       │                     │
       └──────────┬──────────┘
                  │
           Correlate & Conclude
```

### Phase 1: Establish the Facts

The first job is to understand what happened, when, and what was affected. Without this, you're searching blind.

**If given a PI ticket number:**
```bash
acli jira workitem view <TICKET> --json --fields="*all"
```

Extract from the ticket:
- **Summary and description** -- what was reported
- **Incident start time** (`customfield_31570`) and end time (`customfield_21029`)
- **Impacted components** (`customfield_21014`) -- the list of affected services
- **Root cause category** (`customfield_20612`, `customfield_20613`) -- if already filled
- **Linked tickets** (`issuelinks`) -- related PIs, retro tickets, follow-up tasks
- **Comments** -- often contain the real investigation details
- **Timeline field** (`customfield_12341`) -- structured incident timeline if populated
- **RCA field** (`customfield_12520`) -- root cause analysis if populated
- **Labels** -- e.g. `releasewarranty` indicates a recent deployment

Also fetch comments separately for the full discussion:
```bash
acli jira workitem comment list --key <TICKET> --json
```

Check all linked tickets too -- retro tickets and related PIs often contain the actual root cause details.

**If given a symptom description:**
Ask the user:
1. When did the issue start? (approximate time)
2. Which service(s) or market(s) are affected?
3. What's the user-visible symptom?

Then search for matching PI tickets:
```bash
acli jira workitem search --jql "project = PI AND summary ~ '<keywords>' AND created >= '-7d'" --json --fields="summary,status,created"
```

### Phase 1.5: Check for Prior Art

Before diving into deep investigation, search for past tickets with similar symptoms or affected components. Someone may have already diagnosed and fixed the same issue.

```bash
# Search for past PIs affecting the same component
acli jira workitem search --jql "project = PI AND text ~ '<component-name>' AND created >= '-365d'" --json --fields="summary,status,created,customfield_12520,resolution"

# Search for past PIs with similar symptoms
acli jira workitem search --jql "project = PI AND summary ~ '<symptom-keyword>' AND created >= '-180d'" --json --fields="summary,status,created,customfield_12520"

# Search retro/follow-up tickets that may contain the fix
acli jira workitem search --jql "text ~ '<component-name>' AND type in ('Task', 'Story') AND text ~ 'retro' AND created >= '-365d'" --json --fields="summary,status,description"
```

Look for:
- **RCA field** (`customfield_12520`) on resolved PIs -- contains the root cause analysis
- **Comments** on past PIs -- often contain step-by-step fix instructions
- **Linked tickets** -- retro tickets and follow-up tasks describe what was done to fix and prevent recurrence
- **Resolution** -- "Done" or "Fixed" PIs for the same component tell you the fix worked

If you find a matching past PI, **read its comments and linked tickets in full** before proceeding. The fix may be directly reusable, or the past investigation may reveal a recurring pattern that points you to the root cause faster.

### Phase 2: Recursive Investigation Loop

This is the core of the investigation. You iterate between Datadog, GitHub, and AWS until you can pinpoint the exact change that caused the failure. Each iteration should narrow the search.

**Time window**: Start from the incident start time and look back **up to 24 hours**. Even if the ticket has a precise start time, go back further because changes can have delayed effects (e.g., DNS TTL expiry, cron-triggered config reloads, gradual connection pool exhaustion).

Always set Datadog to the EU site:
```bash
export DD_SITE=datadoghq.eu
```

#### Start Broad: Get the Initial Picture

Run these in parallel to see what's going on:

**Datadog -- error landscape:**
```bash
# Broad error count by service during incident window
pup logs aggregate \
  --query="status:error" \
  --from="<incident-start-minus-30min>" \
  --to="<incident-end-plus-30min>" \
  --compute="count" \
  --group-by="service" \
  --storage=flex
```

**GitHub -- recent PRs in symptom-relevant repos** (see Symptom-to-Repo Mapping below):
```bash
# Include ALL PRs (open and merged) -- open PRs may have applied changes via CI
gh api --hostname github.je-labs.com "/repos/IFA/<repo>/pulls?state=all&sort=updated&direction=desc&per_page=30" \
  | jq '.[] | {number, title, state, merged_at, updated_at, user: .user.login}'
```

**CloudTrail -- infrastructure API calls:**
```bash
# Check for changes to the relevant AWS service (route53, iam, ec2, rds, etc.)
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventSource,AttributeValue=<service>.amazonaws.com \
  --start-time <24h-before-incident-UTC> \
  --end-time <incident-end-UTC> \
  --output json
```

**CloudWatch -- check for alarm state changes and anomalies:**
```bash
# List alarms that fired during the incident window
aws cloudwatch describe-alarm-history \
  --start-date <24h-before-incident-UTC> \
  --end-date <incident-end-UTC> \
  --history-item-type StateUpdate \
  --output json

# Check for specific metric anomalies (e.g., DNS query failures, error rates)
aws cloudwatch get-metric-statistics \
  --namespace AWS/Route53 \
  --metric-name DNSQueries \
  --dimensions Name=HostedZoneId,Value=<zone-id> \
  --start-time <start> --end-time <end> \
  --period 60 --statistics Sum \
  --output json
```

**Wiz -- check for security issues on affected components:**
```bash
# See toolkit/wiz.md for the correct path to wiz_api.sh on this machine
source "C:/Users/ClintonHerring/Documents/ai/skills/jet/wiz-skill/scripts/wiz_api.sh"

# Search for the affected service's Wiz project
wiz_search_projects "<component-name>"

# List open security issues for the affected service
wiz_list_issues --project-name "<component-name>" --status OPEN --severity CRITICAL,HIGH --limit 10

# Check for vulnerabilities on the affected service
wiz_vuln_report "<component-name>"
```

#### Follow the Leads: Use New Information to Narrow Down

When you find something specific -- a hostname in an error message, an ARN in a CloudTrail event, a timestamp from a CI run -- take it back to the other sources to narrow the search.

**Datadog → extract specific identifiers from errors:**
```bash
# Sample actual error messages from the highest-count service
pup logs search \
  --query="status:error AND service:<name>" \
  --from="<start>" --to="<end>" \
  --limit=5 \
  --storage=flex
```

Look for actionable identifiers in the error messages:
- **Hostnames**: `consumerorderqueriesapi-production.je-apis.com` → search Route53 PRs for this hostname
- **Resource ARNs**: `arn:aws:iam::123456:role/foo` → search CloudTrail for this ARN
- **Database names / usernames**: `v-kubernetes-live-orders-*` → search for ProxySQL/Vault changes
- **IP addresses**: `10.x.x.x connection refused` → search security group / NACL changes
- **Error codes**: `NXDOMAIN`, `AccessDenied`, `SQLSTATE` → classifies the failure type

**GitHub → match identifiers to PR diffs:**
```bash
# Search for the specific hostname/resource across IFA repos
gh api --hostname github.je-labs.com "/search/code?q=org:IFA+<hostname-or-identifier>" \
  | jq '.items[] | {repository: .repository.full_name, path: .path}'

# Once you find a candidate PR, get its diff
gh api --hostname github.je-labs.com "/repos/IFA/<repo>/pulls/<number>/files" \
  | jq '.[] | {filename, status, additions, deletions, patch}'
```

**GitHub → check CI apply times (not just merge times):**

In IaC repos, `terraform apply` runs during CI on push -- often well before the PR is merged. The actual infrastructure change happens at apply time.

```bash
# Get the PR's branch name
gh api --hostname github.je-labs.com "/repos/IFA/<repo>/pulls/<number>" \
  | jq '{head_ref: .head.ref, created_at, updated_at, merged_at, state}'

# List CI workflow runs on that branch -- look for apply steps and their timestamps
gh api --hostname github.je-labs.com "/repos/IFA/<repo>/actions/runs?branch=<head_ref>&per_page=10" \
  | jq '.workflow_runs[] | {id, name, status, conclusion, created_at, updated_at}'
```

**Important -- drift and reverts**: An unmerged PR's apply can make a change, and a *subsequent* apply on a different PR can revert it. The PR that caused the outage might not contain the problematic change in its final diff -- the damage was done by an intermediate apply. Always check multiple PRs' CI runs to understand the sequence of applies.

**CloudTrail → confirm the actual infrastructure change:**
```bash
# Confirm a specific DNS record change happened
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=ChangeResourceRecordSets \
  --start-time <apply-time-minus-5min> --end-time <apply-time-plus-5min> \
  --output json | jq '.Events[] | {EventTime, Username, CloudTrailEvent}' 

# Confirm IAM policy changes
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=PutRolePolicy \
  --start-time <start> --end-time <end> \
  --output json

# Confirm security group changes
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=AuthorizeSecurityGroupIngress \
  --start-time <start> --end-time <end> \
  --output json
```

**CloudWatch → confirm the impact timeline:**
```bash
# Check error rate metrics for the affected service
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name HTTPCode_Target_5XX_Count \
  --dimensions Name=TargetGroup,Value=<tg-arn> \
  --start-time <start> --end-time <end> \
  --period 60 --statistics Sum \
  --output json

# Check for connection/health check failures
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name UnHealthyHostCount \
  --dimensions Name=TargetGroup,Value=<tg-arn> \
  --start-time <start> --end-time <end> \
  --period 60 --statistics Maximum \
  --output json
```

**Wiz → find where resources live and what they connect to:**

When you have a service name, resource name, IP address, hostname, or any other identifier and need to know which AWS account, region, or VPC it's in -- or what it depends on -- Wiz's cloud resource graph has this. Use Wiz as a universal resource lookup tool during investigations.

```bash
# Find a resource by name and its account/region (use the entity type that fits: VIRTUAL_MACHINE, SERVERLESS, CONTAINER, ENDPOINT, DATABASE, etc.)
wiz_query 'query {
  graphSearch(query: {type: [VIRTUAL_MACHINE, SERVERLESS, CONTAINER, ENDPOINT, DATABASE], 
    where: {name: {CONTAINS: ["<resource-name>"]}}}, first: 5) {
    nodes { entities { id name type properties } }
  }
}' '{}'
# Look for subscriptionExternalId (AWS account ID), subscriptionName, region in the properties

# Find a resource by IP address
wiz_query 'query {
  graphSearch(query: {type: [VIRTUAL_MACHINE, CONTAINER, ENDPOINT, NETWORK_INTERFACE], 
    where: {ipAddress: {EQUALS: ["<ip-address>"]}}}, first: 5) {
    nodes { entities { id name type properties } }
  }
}' '{}'
# Returns the resource name, AWS account (subscriptionExternalId), region, and VPC

# Find what the resource connects to (databases, queues, buckets, endpoints)
wiz_query 'query {
  graphSearch(query: {type: [SERVERLESS], where: {name: {EQUALS: ["<resource-name>"]}},
    relationships: [{type: [{type: ANY_OUTGOING}], with: {type: [DATABASE, BUCKET, ENDPOINT, MESSAGING_SERVICE], select: true}}]
  }, first: 20) {
    nodes { entities { id name type } }
  }
}' '{}'

# Check open security issues on the resource's project
wiz_list_issues --project-name "<project-name>" --status OPEN --severity CRITICAL,HIGH --limit 10
```

Use the account ID and region from Wiz to target your CloudTrail and CloudWatch queries to the right account.

#### Keep Narrowing If Needed

Only continue digging if the evidence so far doesn't clearly connect a change to the failure. Use what you've learned to ask more specific questions:

| If you found... | Then check... |
|---|---|
| NXDOMAIN for a specific hostname | Route53 PRs + CloudTrail `ChangeResourceRecordSets` for that zone |
| Access denied with a specific role ARN | CloudTrail `PutRolePolicy`/`DeleteRolePolicy` + jet-aws-sso PRs |
| Connection refused to a specific IP | Security group changes in CloudTrail + aws-infrastructure PRs |
| Unknown IP or resource in logs/errors | Wiz graph search -- identify the resource, its account, region, and connections |
| ProxySQL error with a Vault username | Vault audit logs, Puppet run history, ProxySQL config PRs |
| Error spike at a specific time | All CI workflow runs across candidate repos at that exact time |
| CloudTrail shows a change but no matching PR | Manual console change -- check `userIdentity` for who did it |
| PR diff matches but apply time doesn't align | Check for other PRs on the same Terraform state -- drift from competing applies |
| Unexplained access/auth failure | Wiz -- check for misconfigurations or security policy changes on the resource |
| Resource behaving unexpectedly | Wiz graph search -- check what it connects to, look for security issues on dependencies |
| Same component has failed before | Search past PI tickets for that component -- read RCA fields and comments for prior fixes |

**Datadog -- refine with narrower queries as you learn more:**
```bash
# Once you know the error pattern, get precise first/last occurrence
pup logs aggregate \
  --query="*<specific-error-string>* AND service:<name>" \
  --from="<wider-window-start>" --to="<wider-window-end>" \
  --compute="count" \
  --group-by="@timestamp" \
  --storage=flex

# Check if the error existed before the incident (pre-existing vs new)
pup logs aggregate \
  --query="*<specific-error-string>*" \
  --from="<24h-before-incident>" --to="<incident-start>" \
  --compute="count" \
  --group-by="service" \
  --storage=flex
```

**Datadog -- deployment and config change events:**
```bash
pup events list --from="<24h-before>" --to="<incident-end>"
```

**Datadog -- metrics for performance-related incidents:**
```bash
# Error rate spike
pup metrics query \
  --query="sum:trace.servlet.request.errors{service:<name>}.as_count()" \
  --from="<start>" --to="<end>"

# Latency spike
pup metrics query \
  --query="avg:trace.servlet.request.duration{service:<name>}" \
  --from="<start>" --to="<end>"
```

**Application repository changes** -- if the ticket identifies specific components:
```bash
# Find the repo in PlatformMetadata
gh api --hostname github.je-labs.com /repos/metadata/PlatformMetadata/contents/Data/global_features/<component>.json \
  | jq -r '.content' | base64 -d

# Check recent PRs (deployments)
gh api --hostname github.je-labs.com "/repos/<org>/<repo>/pulls?state=all&sort=updated&direction=desc&per_page=10" \
  | jq '.[] | select(.merged_at != null) | {number, title, merged_at}'
```

**Date-filtered PR search** when the default list doesn't go back far enough:
```bash
gh api --hostname github.je-labs.com "/search/issues?q=repo:IFA/<repo>+type:pr+updated:<date-start>..<date-end>" \
  | jq '.items[] | {number, title, state, closed_at, user: .user.login}'
```

#### Stop Condition

Stop iterating when you can state all three:
1. **What changed** -- the specific PR, apply, or console action
2. **When it changed** -- the apply/action timestamp from CI runs or CloudTrail (not the merge time)
3. **How it caused the failure** -- the mechanism connecting the change to the Datadog errors (e.g., "deleted DNS record → NXDOMAIN → service unreachable for 25 min due to negative caching")

If after 3-4 iterations you cannot pinpoint a specific change, the issue may be:
- A non-IaC change (application config, feature flag, external dependency)
- A capacity/scaling issue rather than a change-induced failure
- A delayed effect from a much older change (TTL expiry, cert rotation, lease expiry)

Report what you found and what you ruled out.

### Phase 3: Correlate and Conclude

Build a timeline combining all evidence. Every entry should cite its source.

```
## Investigation Summary

### Timeline
| Time (UTC) | Event | Source |
|---|---|---|
| HH:MM | Terraform apply on PR #X (branch Y) | GitHub Actions |
| HH:MM | CloudTrail: ChangeResourceRecordSets on zone Z | AWS CloudTrail |
| HH:MM | First NXDOMAIN errors for hostname A | Datadog |
| HH:MM | CloudWatch alarm triggered | AWS CloudWatch |
| HH:MM | User reports issue in Slack | PI ticket |
| HH:MM | Service restored (errors stop) | Datadog |

### Root Cause
<What changed, when it was applied (not merged), and the mechanism that caused the failure>

### Evidence Chain
<Datadog error → specific identifier → PR diff / CloudTrail event → CI apply timestamp>

### Contributing Factors
<Why detection was slow, why impact was wider than expected, drift from competing applies, etc.>

### Recommendations
<What to fix to prevent recurrence>
```

## Investigation Patterns by Symptom Type

> **Note**: These patterns are enhanced over time. When a new PI reveals a novel pattern, add it to `examples/` and update this section with a summary + reference. Check `examples/` for detailed step-by-step investigation patterns beyond what's summarised here.

### IFA Host Assist / Process Stop or Start
**Symptoms**: IFA is asked which host to log into, whether a job is a script or container, what another operator ran, to stop one process, or to stand by for a manual start
**Check first**: PI ticket scope, Datadog logs grouped by host, live process list, `service:logger` audit
**Common traps**:
- `.bash_history` shows an old session while the live operator is still logged in
- An inactive Docker/systemd unit is not the live job
- `ps -aux | grep php` finds the processes, but a later stop needs the exact PID and command line
- Empty `ps` after a completed run means idle, not a failed restart
- Dry-run logs on a prodlike host can look like production
**Key Datadog queries**: `host:<hostname> service:logger *audit*`; application logs grouped by `host`
**See**: `examples/pi-37785-invoicing-host-assist.md`

### DNS Issues
**Symptoms**: Service unreachable, NXDOMAIN, "cannot resolve hostname"
**Check first**: IFA/route53 PRs, IFA/domain-routing PRs, IFA/cloudflareplatformproduction PRs
**Common causes**: 
- Terraform delete-then-create race condition on record type changes
- Negative DNS caching extending outage beyond the actual record gap
- SmartPipelines recreating old DNS records after migration
**Key Datadog query**: `*NXDOMAIN* OR *no such host* OR *connection refused*`

### DNS Weighted Routing Migration Failures
**Symptoms**: Downstream 404s or 5xx errors from a service that was previously working; errors appear in a **different service** than the one being changed; multiple consumers affected simultaneously
**Check first**: IFA/route53 PRs changing `weighted_routing_policy` weights between `l-je` (ELB) and `oneeks` (Istio)
**Common causes**:
- OneEKS (Istio) endpoint not serving full API surface -- missing VirtualService routes cause 404s when traffic shifts
- Weight change takes effect immediately (unlike pod rollouts) -- 50% of traffic fails at once
- PR author lacking `IFA/route53` write permissions slows revert (Atlantis permission check)
**Key Datadog query**: `status:error AND @StatusCode:"NotFound" AND @Uri:*<service-domain>*`
**Key investigation step**: Trace the `Uri` field in downstream error logs to identify the actual affected service, then search `IFA/route53` for recent weight changes to that service's domain
**See**: `examples/dns-weighted-routing-coq-404.md`

### Database Connection Failures
**Symptoms**: "Access denied", ProxySQL errors, connection pool exhaustion
**Check first**: ProxySQL config changes (Puppet repos), Vault lease expiry
**Common causes**:
- ProxySQL restart loading stale user config (Vault-issued credentials not in on-disk config)
- Vault credential rotation failure
- Puppet run resetting ProxySQL mysql_users table
**Key Datadog query**: `*ProxySQL Error* OR *Access denied* OR *connection pool* OR *SQLSTATE*`

### Networking Issues
**Symptoms**: Timeouts between services, cross-account access failures, widespread connectivity loss during or after network migrations
**Check first**: IFA/aws-infrastructure PRs (transit gateways, Cloud WAN flags/routes, security groups, NACLs); recent TGW→Cloud WAN phase applies
**Common causes**:
- Security group rule changes
- Transit gateway route table modifications (including stale `20_tgw-routes` statics shadowing Cloud WAN)
- Cloud WAN Phase 2 `/9` or Phase 3 `/8` route switches, missing attachment segment tags, or firewall-pin gaps (INF-7980)
- VPC peering changes
**Cloud WAN / inspection path (account `060795935540`)**: When symptoms look like cross-VPC / cross-account routing failure, or a Cloud WAN migration was in flight, open the **`cloudwan-inspection`** CloudWatch dashboard in the global-network account (or query the same metrics via CLI with operator temp creds — no SSO-autogen profile for this account). Full false-alarm traps live in `jet-cloudwan-migration` → `references/cloudwan-inspection.md`.
- Watch **PacketDropCountNoRoute / Blackhole / NoPolicy** (metrics in **us-west-2**, namespace **`AWS/Network Manager`** with a space) and **NFW engine drops** (StreamException / InvalidDropped / OtherDropped — these leave **no** Suricata ALERT).
- Do **not** treat as incidents: empty Suricata tables; flat NFW rows in regions that are not yet carrying inspection traffic; steady eu-west-1 NoRoute ~60/5m (alarm threshold 500); missing liveness/anomaly alarm tiles (flags off by design); dashboard header text (can be stale — trust graphs).
- Alarms on that dashboard **page nobody** — useful for timeline correlation only, not “why didn’t we get paged?”
**Key Datadog query**: `*connection timed out* OR *connection refused* OR *network unreachable*`

### IAM / Authentication Failures
**Symptoms**: 403 errors, "access denied" to AWS resources, SSO failures, RDS IAM auth failures
**Check first**: IFA/jet-aws-sso PRs, IFA/aws-sso-legacy-takeaway PRs, CloudTrail IAM events, Wiz issues on the affected resource
**Common causes**:
- SSO permission set changes
- IAM policy modifications
- IRSA (IAM Roles for Service Accounts) configuration changes
- Security policy enforcement (Wiz-detected misconfigurations leading to automated remediation)
- **ABAC / session tag misconfiguration** -- IAM policies referencing `${aws:PrincipalTag/*}` variables that never resolve because Identity Center ABAC attribute mapping is missing or broken (see ABAC investigation pattern below)
- **One SSO profile works, another doesn't** -- often means the working profile has a broad managed policy (e.g., `AdministratorAccess`) that bypasses tag-based or resource-scoped restrictions entirely
**Key Datadog query**: `*AccessDenied* OR *403* OR *not authorized* OR *AssumeRole*`

#### ABAC / Session Tag Investigation Pattern

> **See**: `examples/abac-rds-iam-auth.md` for the full step-by-step investigation pattern including IAM Policy Simulator usage, Identity Center ABAC checks, and permission set discovery.

**Quick summary**: When IAM policies use `${aws:PrincipalTag/<tagName>}`, the tag must be passed via Identity Center ABAC. If ABAC is not configured, the variable resolves to empty and policies silently fail. Use IAM Policy Simulator to confirm, then check `describe-instance-access-control-attribute-configuration` in mgmt account `778305418618`.

### S3 Replication Tracing
**Symptoms**: Files missing or stale in a destination bucket, replication lag, data not arriving
**Investigation approach**: Destination bucket → bucket policy (find source account + role) → Wiz (find source bucket in that account) → confirm replication config → check data events or fall back to object timestamps.
**Key insight**: S3 replication events are data events, not management events — CloudTrail `lookup-events` won't find them. Fall back to `s3 ls` timestamps (LastModified = replication completion time).
**See**: `examples/s3-replication-tracing.md` for the full multi-tool walkthrough.

### Cross-Account & Cross-Tool Investigation

Investigations rarely stay in one tool or one account. The general pattern is:

```
  Jira (PI ticket)
    → symptoms, affected components, timeline
    → component name → Backstage/PlatformMetadata → repo, team, account
         │
  Wiz (resource graph)
    → "I have a name/ARN/IP, which account is it in?"
    → subscriptionExternalId = AWS account ID
    → tags: jet:team, jet:repo, jet:environment
    → dependencies: what databases, buckets, queues does it connect to?
         │
  AWS (CloudTrail, CloudWatch, S3, IAM)
    → now you know WHICH account to query
    → if no SSO profile → ask user for temp credentials
    → CloudTrail for mutations, CloudWatch for metrics/alarms
         │
  Datadog (logs, metrics, traces)
    → correlate error onset with CloudTrail timestamps
    → trace identifiers (hostnames, ARNs, IPs) from errors back to AWS/Wiz
         │
  GitHub (PRs, CI runs, code search)
    → match identifiers to PR diffs
    → check CI apply timestamps (not merge times)
```

**When you hit an account you can't access:**

1. **Check `~/.aws/config`** first: `Select-String -Path "$env:USERPROFILE\.aws\config" -Pattern "<account-id>"`
2. **If no profile**, ask the user: "I need access to account `<account-id>`. Can you provide temporary credentials from the AWS SSO portal?"
3. **Set temp creds:**
```powershell
$env:AWS_ACCESS_KEY_ID="<key>"
$env:AWS_SECRET_ACCESS_KEY="<secret>"
$env:AWS_SESSION_TOKEN="<token>"
$env:AWS_DEFAULT_REGION="eu-west-1"
aws sts get-caller-identity  # always verify first
```
4. Temp credentials expire (~1 hour). If `ExpiredToken`, ask for fresh creds.

**When Wiz auth expires:**
```powershell
wizcli.exe auth --use-device-code
# Auth file: C:\Users\ClintonHerring\AppData\Local\Wiz\auth.json
```

**When Datadog needs the EU site:**
```bash
export DD_SITE=datadoghq.eu
```

**The key principle**: Use each tool for what it's best at, and pass identifiers between them:
| Tool | Best for | Gives you |
|------|----------|-----------|
| **Jira** (acli) | Incident context, affected components, timeline | Component names, symptom descriptions, timestamps |
| **Wiz** | Resource discovery, account mapping, dependencies | Account IDs, regions, tags, dependency graphs |
| **AWS** (CLI) | Confirming state changes, reading configs, CloudTrail | Who changed what, when, from where |
| **Datadog** (pup) | Error patterns, metrics, log analysis | Error onset times, affected services, error identifiers |
| **GitHub** (gh) | Code/config changes, CI apply timestamps | PR diffs, apply times, who authored the change |

### Security / Misconfiguration
**Symptoms**: Unexpected resource behavior, access patterns changing, compliance-driven service disruption
**Check first**: Wiz open issues on the affected component/project, recent Wiz issue status changes
**Common causes**:
- Automated remediation of a Wiz-detected misconfiguration (e.g., public access revoked, encryption enforced)
- Vulnerability patching causing service restart or incompatibility
- Security group / network policy tightened due to a Wiz finding
**Key Wiz query**: `wiz_list_issues --project-name "<component>" --status OPEN,IN_PROGRESS,RESOLVED --severity CRITICAL,HIGH --limit 25` (include RESOLVED to see recently-fixed issues that may have caused disruption)

### RDS IAM Authentication Failures

> **See**: `examples/rds-iam-auth-failure.md` for the full pattern including check-first list, common causes, key repos, and Datadog queries.

**Symptoms**: "Access denied" when connecting to RDS with IAM auth, `generate-db-auth-token` succeeds but connection fails, works with one SSO profile but not another
**Quick checks**: IAM Policy Simulator, Identity Center ABAC config, Terraform DB user provisioning, SSO policy repos
**Key Datadog query**: `*rds-db:connect* OR *Access denied* OR *authentication* AND service:<db-related-service>`

## Key IFA Repositories Reference

| Repository | Purpose | Check for |
|---|---|---|
| `IFA/route53` | DNS record management (Terraform) | DNS-related outages |
| `IFA/domain-routing` | Domain routing configuration | DNS routing / service discovery issues |
| `IFA/cloudflareplatformproduction` | Cloudflare production config | CDN/WAF/DNS proxy issues |
| `IFA/cloudflareplatformstaging` | Cloudflare staging config | Staging DNS issues |
| `IFA/aws-infrastructure` | Core AWS infra (VPCs, TGWs, SGs) | Networking issues |
| `IFA/jet-aws-sso` | AWS SSO / IAM config (JET) | Auth/permission failures, ABAC policies |
| `IFA/aws-sso-legacy-takeaway` | AWS SSO / IAM config (legacy Takeaway) | Auth/permission failures, ABAC policies |
| `IFA/puppet7-control-*` | Puppet config management | ProxySQL, server config |
| `Data-Infrastructure-Platform-Services/tkwy-aws-datastores` | RDS cluster definitions, DB user provisioning (Terraform) | RDS IAM auth failures, missing DB users |

All IFA repositories: `https://github.je-labs.com/orgs/IFA/repositories`

## Tips

> **Note**: Tips are accumulated from real PI investigations. When a new investigation reveals a reusable insight, add it here and create a detailed example in `examples/` if the pattern is complex enough to warrant step-by-step instructions.

- **Timing is everything**: The most powerful signal is a change that was merged/applied minutes before the first error. Always sort PRs by merge time and compare with Datadog error timestamps.
- **Negative DNS caching**: A 2-minute DNS gap can cause a 30-minute outage. When DNS is involved, the duration of the record being missing is NOT the duration of the outage.
- **Check staging too**: Staging ProxySQL/infra issues (e.g., PI-31994) sometimes indicate production risk.
- **Follow the links**: PI tickets often have linked retro tickets, related PIs, and follow-up tasks that contain the actual root cause analysis.
- **Console changes are invisible in code**: Always check CloudTrail for manual AWS console changes that bypass the IaC pipeline.
- **Terraform apply != PR merge**: In IaC repos, the infrastructure change happens at `terraform apply` time during CI, which can be well before the PR is merged -- or the PR may never be merged at all. A partial apply on an unmerged PR can cause an outage, and a subsequent apply on a different PR can silently revert the change, making the root cause hard to trace from diffs alone. Always check CI run history and apply logs.
- **Vault credentials**: Username patterns like `v-kubernetes-*` indicate Vault-issued dynamic credentials. If these get "access denied", the issue is usually at the ProxySQL layer, not the database.
- **Wiz as a resource map**: Wiz knows which AWS accounts, regions, and subscriptions resources live in. When you have a service name but don't know which account to query CloudTrail or CloudWatch in, use Wiz graph search to find the resource and read its `subscriptionExternalId` (AWS account ID), `subscriptionName`, and `region`. Wiz also maps dependencies -- what databases, queues, buckets, and endpoints a service connects to -- which helps identify blast radius and trace failures across service boundaries.
- **Cloud WAN cutover watch**: For cross-account / cross-VPC timeouts during network changes, pull `cloudwan-inspection` in `060795935540` (see `jet-cloudwan-migration` → `references/cloudwan-inspection.md`). Empty Suricata or flat non-cutover-region NFW graphs are expected traps, not proof of health or of outage.
- **IAM Policy Simulator is your best friend for auth issues**: When debugging "access denied" or "implicit deny" problems, use `aws iam simulate-principal-policy` against the exact role ARN. It tells you which statement matched or didn't, and critically, which `MissingContextValues` (like session tags) the policy expected but didn't receive. This is often faster than reading policy JSON and guessing.
- **ABAC might not be configured**: If IAM policies use `${aws:PrincipalTag/*}` variables, those tags must be propagated via Identity Center ABAC attribute mapping. If ABAC was never enabled on the Identity Center instance, ALL such policies are silently broken. The management account for Identity Center is `778305418618`. Check with `describe-instance-access-control-attribute-configuration`.
- **IaC gaps are a root cause category**: Some critical AWS configurations (like Identity Center ABAC attribute mappings) are not managed as code in any repo. When you can't find the config in GitHub, it may only exist in the AWS console -- and may have been accidentally deleted or never created. Always check whether the config you're investigating is actually IaC-managed before assuming a PR caused the change.
- **"Works with one profile, broken with another" is a policy comparison problem**: When the same action works with one SSO profile but not another, immediately compare their managed policies. A profile with `AdministratorAccess` bypasses all resource-scoped and tag-based restrictions, masking underlying misconfigurations that affect least-privilege profiles.
- **"Missing" ≠ "never existed" — always check CloudTrail for deletion**: When a configuration is missing (e.g., `ResourceNotFoundException` from an AWS describe call), do NOT assume it was never created. Immediately query CloudTrail in the owning account for `Delete*` events on that resource. The pattern is: (1) confirm the config is missing, (2) search CloudTrail for creation and deletion events, (3) identify who deleted it, when, and from where (console vs CLI vs Terraform). This distinguishes accidental deletion from never-configured, which changes the remediation path entirely. For Identity Center ABAC: search for `DeleteInstanceAccessControlAttributeConfiguration` and `CreateInstanceAccessControlAttributeConfiguration` in management account `778305418618`.
- **Correlate with Datadog error onset**: When you find a CloudTrail mutation event, check Datadog for errors that started at the same time. For IAM/auth issues, search Flex Logs for `AccessDenied`, `AuthorizationError`, or connection failures in the affected services. The error onset time should match the CloudTrail event timestamp, confirming causation.
- **S3 data events are invisible by default**: Replication, PutObject, GetObject events are S3 data events, not management events. `cloudtrail lookup-events` won't find them. Check `get-event-selectors` on each trail. Fall back to `s3 ls` timestamps.
- **Resource policies reveal cross-account relationships**: S3 bucket policies, IAM trust policies, and KMS key policies all contain cross-account principal ARNs. When you need to trace a relationship (replication source, cross-account access), read the resource policy first — it tells you who is allowed to do what from where.
- **Pass identifiers between tools**: The investigation flow is cyclical. An ARN from CloudTrail → Wiz to find the account → AWS CLI to check config → Datadog to correlate errors → GitHub to find the change. Each tool gives you something the others need.
- **Search past tickets before going deep**: Many issues are recurring. Search Jira for past PIs on the same component or with similar symptoms. The RCA field, comments, and linked retro tickets often contain the exact fix. A 2-minute JQL search can save an hour of investigation.
- **Host assist is not RCA**: If IFA is asked to stop a script or find a host, get the written scope first, confirm the live process, and leave deploy/rerun with the owning team unless they ask IFA to run a named command.
- **`.bash_history` is the wrong first source during a live PI**: Use Datadog `service:logger` audit and `service:sudo`. History is flushed on logout and can show a previous session.
- **Empty process list after completion is idle**: Re-check Datadog for a completion line before treating "nothing running" as a failed start.

## IFA Confluence Reference

The IFA team space at `https://justeattakeaway.atlassian.net/wiki/spaces/INFOPS/overview` contains documentation for troubleshooting. Use `acli confluence page view --id <page-id> --body-format storage --json` to read pages.

### Key Pages

| Page | ID | What it contains |
|---|---|---|
| **Important DNS Hosted Zones** | `6513295957` | List of all DNS zones, which AWS accounts they live in, account IDs, zone IDs, and which are IaC-managed vs manual. Essential for knowing where to look in CloudTrail. |
| **DNS in Route53 Repository** | `6599083795` | How the IFA/route53 repo works, when to use it, PR process. |
| **JET Networking** | `8467612150` | Full explanation of JET's network architecture: VPCs, subnets, transit gateways, firewalls, security groups, TGW classification by env type and region. |
| **Connectivity Test Runbook** | `8831009173` | Checklist for verifying basic connectivity after network changes. Links to a spreadsheet of SMG health checks, Vault endpoints, EKS cluster APIs, Kafka endpoints. |
| **Cloudflare Runbooks** | `8892186827` | Cloudflare operations: certificate auto-renewal failures (`8777269292`), general operations & access (`8894611463`). |
| **SSO** | `6470664207` | AWS SSO managed by IFA as IaC. Legacy TKWY and JE repos, elevated access procedure (`6800572630`). |
| **How to contact IFA** | `8449065070` | Slack channels: `#help-infra-foundations-aws` for questions/PRs, `@support-ifa` for help, `@on-call-ifa` for incidents only. Support hours 9:00-23:00 CEST Mon-Fri. |

### Navigating the Space

```
INFOPS Space (homepage: 6135481117)
├── About IFA (8448540761) -- team info, contact, contribution guide
├── Knowledge Space (8449163378)
│   ├── Infrastructure AWS (8448442469)
│   │   └── JET Networking (8467612150)
│   ├── DNS (8448213097)
│   │   ├── AWS Route53 (8449196162)
│   │   ├── CloudFlare (8448933994)
│   │   └── Important DNS Hosted Zones (6513295957)
│   └── IAM (8448704645)
│       ├── OneEKS (8448278659)
│       ├── Team Onboardings (8448245903)
│       └── SSO (6470664207)
├── Runbooks (8775991670)
│   ├── Connectivity Test (8831009173)
│   ├── Cloudflare Runbooks (8892186827)
│   └── Runbooks Old (6137152911)
├── Guides (8448213135)
│   ├── AWS Infrastructure (8448344429)
│   ├── Request Okta Group (6675923612)
│   └── Teleport (6307681922)
└── Internal (8448409740)
```

## Worked Example: PI-34099 -- ZScaler App Connector DNS Failure

This example illustrates an incident where Datadog was a dead end and the root cause was found entirely through Jira comments and ZScaler configuration investigation.

### The Incident

**Summary**: Intermittent Cloudflare timeout errors for agents accessing Invoicing Management, Customer Management, and Payment Management across UK, IE, IT, and ES markets.

**Initial symptoms**: 15 UK agents and 7 IE agents couldn't access Invoicing Management. Cloudflare error pages shown intermittently.

### Investigation Path

**Step 1: Jira ticket** -- Established the timeline and affected services. The ticket identified three components: invoicemanagement, customermanagement, paymentmanagement. Markets: UK, IE, IT.

**Step 2: Datadog** -- Searched for error logs across all three services. **Result: zero logs.** No application errors, no Cloudflare logs, no ZScaler logs in Datadog. This was the key signal -- the failure was in the network layer before traffic reached the applications.

**Step 3: Initial (wrong) hypothesis** -- WAPS decommissioning. The team discovered that Cloudflare origins for these services still pointed to `waps.just-eat.com`, which was decommissioned in April. Route53 records for UK/IT pointed through Cloudflare CDN while ES/IE pointed directly to internal LBs. This seemed like the root cause.

**Step 4: Fix applied but problems continued** -- Route53 records were updated to bypass Cloudflare and point directly to internal endpoints (e.g., `invoicingmanagement.internal.je-apis.com`). However, ZScaler DNS caching prevented immediate resolution. Users needed machine reboots.

**Step 5: The real root cause (from Jira comments)** -- Fredrik Wilandh's investigation revealed that the ZScaler ZPA Server Group `JET-IE-Apps` contained two App Connector Groups:
- `aws-networks-ew1-p-zac-grp-v2` (production) -- healthy, correct DNS
- `aws-networks-ew1-d-zac-grp-v2` (disaster recovery) -- **broken `/etc/resolv.conf`**

ZPA load-balances round-robin across both groups. Requests hitting the DR connectors failed DNS resolution; requests hitting production connectors succeeded. This explained the intermittent nature perfectly.

**Fix**: Manually corrected `/etc/resolv.conf` on the affected DR App Connectors. Permanent remediation: migrate app-segments to a Server Group using App Connectors in the Networks production VPC (`10.18.0.0/16`).

### Key Lessons from This Incident

1. **Datadog returning nothing IS the finding** -- don't keep trying more queries. Pivot to other sources.
2. **Jira comments contain the real RCA** -- the ticket timeline had the initial (incomplete) hypothesis, but the comment from Fredrik had the actual root cause. Always read comments.
3. **Intermittent = load-balanced infrastructure** -- random success/failure across users pointed to a pool with a broken member.
4. **The obvious cause wasn't the real cause** -- WAPS decommissioning was a contributing factor (stale Cloudflare config) but the actual trigger was the DR App Connector DNS misconfiguration.
5. **Scope expands** -- what started as one service (Invoicing Management) in one market (UK) turned out to affect three services across four markets. Always check related services when you find a network-layer root cause.

## Worked Example: PI-34282 -- Shared Helm Chart Breaking All Canary Deployments

This example illustrates a platform-wide incident where the PI ticket named only two services, but the root cause was a shared Helm chart regression affecting all OneEKS applications. It demonstrates why the **blast radius check** must come before service-specific investigation.

### The Incident

**Summary**: AutocompleteAPI and AddressGeocodingAPI returning 5XX errors in production (UK, AU, NZ markets). PI ticket named these two location-services components.

**Incident window**: 2025-05-15, first errors ~08:25 BST, alert at 08:28, PI created 08:40, resolved ~10:30 BST.

### Investigation Path

**Step 1: Jira ticket** -- Established the affected services (autocompleteapi, addressgeocodingapi) and timeline. Comments showed the team initially investigating their own services and their shared dependency, GeodataAPI.

**Step 2: Wrong path -- service-specific deep-dive** -- Investigation anchored on the two named services and their dependency chain. Found that GeodataAPI had a recent PR (#1099, OpenRasta removal) and database connection errors. This looked plausible as a root cause: GeodataAPI down → autocompleteapi/addressgeocodingapi fail. **This was a coincidence, not the cause.**

**Step 3: Blast radius check (should have been Step 2)** -- Querying Datadog errors across ALL services revealed that **many unrelated services** were failing simultaneously: PartnerListingAPI, DishSearchAPI, SmartGateway, and others. These services have no dependency on GeodataAPI. This immediately ruled out an application-level root cause.

**Step 4: Shared infrastructure investigation** -- With the blast radius established, focus shifted to shared layers. The common factor: all affected services were on OneEKS and used the `basic-application` Helm chart. Checking the Helm chart repository revealed:
- `basic-application` v1.1.29 was released shortly before the incident
- The chart introduced a spec error that caused `invalidSpec` errors on canary deployments
- Any service that attempted a canary rollout after the chart update failed

**Step 5: Confirmation** -- Datadog Orchestration Explorer filtered by `label#helm.sh/chart:basic-application-1.1.29` showed widespread pod failures. Platform announcements confirmed the issue. Fix was `basic-application` v1.1.30, released ~10:15 BST.

### Key Lessons from This Incident

1. **Blast radius check FIRST** -- If the first query had been "how many services are erroring?" instead of "what's wrong with autocompleteapi?", the shared-infra root cause would have been obvious within minutes. The PI ticket naming only two services was misleading.
2. **Simultaneous failures across unrelated services = shared layer** -- AutocompleteAPI, PartnerListingAPI, and DishSearchAPI have no common application dependency. When they all fail at the same time, the cause must be in a layer they all share: Helm chart, Istio, cluster, or DNS.
3. **Coincidental failures are traps** -- GeodataAPI genuinely had database issues during the same window. This made it look like the root cause for the location-services failures. But correlation is not causation -- the blast radius check disproves this by showing non-location-services also failing.
4. **Helm charts are shared infrastructure** -- `basic-application` is used by most OneEKS services. A single bad release can break every service that does a canary deployment. Treat Helm chart releases like cluster-level changes.
5. **Check `#announce-platform` early** -- Platform teams often know about shared-infra issues before individual service teams do. A quick Slack check can short-circuit hours of investigation.

## Worked Example: PI-37785 -- IFA Host Assist During Invoicing Stop

This example is IFA operational assist during a PI, not a full RCA. See `examples/pi-37785-invoicing-host-assist.md`.

### The Incident

**Summary**: Weekly invoicing for DE and NL could not complete because of a New Year date bug. IFA was asked to identify the host, confirm the job was a script, and stop only the DE run.

### What IFA actually needed

1. Live host was `p-ew1-infgnrl-invoicingsb1`, not the inactive `docker-php5-invoicing.service`
2. Another operator's `.bash_history` was stale; Datadog `service:logger` had the real commands
3. `ps -aux | grep php` listed DE and NL PHP batches; invoicing confirmed `php invoicing.php batch week 2027-01-01 2 0 1`
4. Stop command was `sudo kill 2911404`; NL was left running and later completed
5. After NL finished, empty `ps` meant idle. Deploy and manual DE rerun belonged to invoicing

### Key Lessons

1. Get host, market, and stop/start scope in writing before acting
2. Confirm script vs container from the process list, not from a guessed service name
3. Reconstruct live commands from audit logs
4. Stop only the confirmed PID
5. If asked to help with a later start, ask for the exact command and host output
