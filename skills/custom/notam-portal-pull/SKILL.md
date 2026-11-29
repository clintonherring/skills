---
name: notam-portal-pull
description: Pull Valid NOTAMs from the LVNL NOTAM Portal into cloud_sample.notaminbox via the OpenSAR NocoDB MCP. Use when Clinton asks to pull NOTAMs, refresh the NOTAM inbox, or run the notam-portal-pull skill.
---

# NOTAM Portal pull

Copy the Valid NOTAMs list into `cloud_sample.notaminbox` (one notice per row). Clinton runs the backend import himself. You never write the `notam` table.

Inbox contract and import commands: [references/inbox-contract.md](references/inbox-contract.md).

## Portal URL

- Direct: https://hbs-notamportal.ixosystem.eu/notams
- Or open https://hbs-notamportal.ixosystem.eu/ then go to `/notams`

## Credentials

- Read `NOTAMPORTAL_USERNAME` and `NOTAMPORTAL_PASSWORD` from Cloud Agent Runtime Secrets only.
- Never print, log, chat, or store those values. Never write them into NocoDB.

## Captcha and login walls

Cursor expects a human to clear captchas. You do not solve them.

1. Fill the login form from the secrets and submit.
2. If you see a captcha, 2FA, terms acceptance, or any "identify these" challenge: **stop**. Describe what is on screen. Wait for Clinton.
3. After he replies that it is cleared, continue from the same session. Do not restart login unless the session was lost.
4. Never guess captcha answers or use a solver.

## Do

1. Open https://hbs-notamportal.ixosystem.eu/notams (or https://hbs-notamportal.ixosystem.eu/ then `/notams`). Log in with the secrets.
2. Stay on **Valid NOTAMs** only.
3. Note the total the portal shows. That is `expected_total`.
4. Choose a `pull_id` as a UTC stamp, e.g. `2026-11-29T2155Z`. Same value on every row of this pull.
5. Go through every page of the list. For each notice, copy the visible ICAO text unchanged, from the header line `(M4686/26 NOTAMN` (or similar) through the closing `)`.
6. Write one row per notice to NocoDB table `notaminbox` (OpenSAR MCP; table id `me2vc7yz9a8xmhk` if present, otherwise find by title via `getTablesList`):
   - `pull_id`, `seq` (1..N in list order), `expected_total`, `text`
   - leave `processed_at` and `error` empty
7. Count the rows you wrote for this `pull_id`. If the count is not `expected_total`, report the mismatch and stop. Do not pad or trim.
8. Report: `pull_id`, count, and tell Clinton to run the notamportal import (see inbox-contract).

## Do not

- Open, read, or change **Proposals** or **Templates**.
- Use page source, scripts, or network payloads. Only what the list visibly shows.
- Accept terms or prompts on Clinton's behalf.
- Call any portal API or scrape hidden endpoints.
- Run `import-notams.js`, write the `notam` table, or edit older pulls.
- Write portal credentials into the inbox or anywhere else.

## NocoDB

- Base: OpenSAR MCP (`NocoDB Base - opensar`).
- Table: `notaminbox` in source `cloud_sample`. Prefer batch `createRecords`.
- If the table is missing after a sync, stop and ask Clinton.
