# notaminbox contract

Portal: https://hbs-notamportal.ixosystem.eu/notams  
(or https://hbs-notamportal.ixosystem.eu/ then `/notams`)

MySQL: `cloud_sample.notaminbox`  
NocoDB (OpenSAR base): table id `me2vc7yz9a8xmhk` (confirm with `getTablesList` if unsure)

## Columns (agent writes these)

| Column | Type | Who | Meaning |
| --- | --- | --- | --- |
| `id` | auto | MySQL | Newest pull = highest id |
| `pull_id` | varchar(64) | agent | Same label on every row of one pull |
| `seq` | int | agent | Position in the portal list, 1..N |
| `expected_total` | int | agent | Total the portal showed |
| `text` | text | agent | One notice, exactly as shown |
| `processed_at` | datetime | import | Empty until imported |
| `error` | text | import | Empty unless a row failed |

A pull is complete only when row count == `expected_total`, `seq` is 1..N with no repeats, and no row has empty `text`.

## Import commands (Clinton runs these)

```bash
# Autorouter (unchanged; currently 403)
docker exec opensar-backend node src/scripts/import-notams.js

# Newest PDF in MinIO
docker exec opensar-backend node src/scripts/import-notams.js --source pdf --dry-run
docker exec opensar-backend node src/scripts/import-notams.js --source pdf

# Newest complete pull in notaminbox
docker exec opensar-backend node src/scripts/import-notams.js --source notamportal --dry-run
docker exec opensar-backend node src/scripts/import-notams.js --source notamportal
```

`--dry-run` is only for `pdf` and `notamportal`. It writes nothing.
