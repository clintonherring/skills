# PI-37785 -- IFA Host Assist During Invoicing Stop

## PI Ticket
[PI-37785](https://justeattakeaway.atlassian.net/browse/PI-37785) -- "INC-222: Invoicing for DE and NL cannot be completed due to a New Year bug."

## Date
2027-01-01

## Symptom Type
IFA host assist / process stop during a PI

## Affected Markets
DE, NL. Later dry-run validation also included BG.

## Triggers
- IFA asked which production instance to log into
- Need to confirm the job was a PHP script rather than a container
- Another operator's `.bash_history` did not show the live commands
- Request to stop only the DE weekly invoicing process
- Later checks: what invoicing was dry-running, whether NL was done, whether a rerun had started

## Check First
1. PI ticket for host, market, and stop scope
2. Datadog invoicing logs grouped by host
3. Live process list on the host
4. Datadog `service:logger` audit, not `.bash_history`

## What happened
- Production execute host: `p-ew1-infgnrl-invoicingsb1`
- Prodlike / dry-run host: `p-ew1-infgnrl-invoicingsb2`
- `docker-php5-invoicing.service` had been inactive since 2026-10-20. The live jobs were host PHP processes owned by `cronscriptdeploy`
- DE process stopped with `sudo kill 2911404` for `php invoicing.php batch week 2027-01-01 2 0 1`
- NL was left running and later logged `Invoicing complete for nl`
- After NL completed, `ps` for `invoicing.php` / `schedule.php` was empty. That meant idle, not a failed restart
- Deploy, dry-run, and manual DE rerun belonged to invoicing

## Command reconstruction
`.bash_history` was stale because the operator was still logged in, and the file showed a previous session. Live commands were in syslog via `logger` and in Datadog as `service:logger`.

Useful queries:

```text
host:p-ew1-infgnrl-invoicingsb1 service:logger *audit*
host:p-ew1-infgnrl-invoicingsb1 service:sudo
host:p-ew1-infgnrl-invoicingsb1 dirname:/var/log/invoicing @context.country_id:2
```

## Process identification
Discovery listing used in the incident:

```bash
ps -aux | grep php
```

That was enough to see the PIDs. A later stop should still match the full command line:

```bash
ps -eo pid,ppid,user,lstart,cmd | grep '[i]nvoicing.php batch week'
tr '\0' ' ' < /proc/<PID>/cmdline; echo
```

Parent chain:

```text
php schedule.php <date> <country_id> invoicing execute
  sh -c php invoicing.php batch week <date> <country_id> 0 1
    php invoicing.php batch week <date> <country_id> 0 1
```

## If asked to help with a later start
Ask invoicing for the exact command, host, user, directory, and error. Likely shapes:

```bash
php schedule.php "2027-01-01" "2" invoicing execute
php invoicing.php batch week 2027-01-01 2 0 1
```

Do not start the rerun unless they explicitly ask IFA to run a named command.

## Learnings
- Host assist needs written scope before any stop
- Confirm script vs container from `ps`, not from a guessed service
- Use audit logs for live operator commands
- Stop only the confirmed PID
- Re-query Datadog before trusting an earlier process list
- Empty `ps` after completion is idle
