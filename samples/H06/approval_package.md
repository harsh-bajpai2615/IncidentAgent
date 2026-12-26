# H06: incident

**Signal:** rows_fct is 0, allowed range 84.0 to 180.0

**Root cause:** The billing-guard actor updated the quota for parcel_lake.rows_per_load from 5000 to 40 at 12:42Z, which was insufficient for the next ingestion run that attempted to load 127 rows.

**Where:** infrastructure_or_config  
**Path:** cloud/audit.jsonl > ingest_scans task > landing_scans table > fct_deliveries table > rows_fct metric  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Add rows_per_load_limit=5000 to resources.json and swap task order in schedule.json.**

Restoring the limit allows loading 127 rows; swapping tasks ensures fct_deliveries updates before quota checks fail.

**Action:** edit_files  
**The agent suggests to:** send back

### Steps for the engineer

1. Edit repo/config/resources.json to add rows_per_load_limit: 5000 under ingest_scans.
   Undo: Remove the added line.
2. Edit repo/config/schedule.json to move build_fct_deliveries before ingest_scans in the order array.
   Undo: Swap the tasks back to original order.
3. Commit changes and deploy config.
   Undo: Revert commit.
4. Trigger manual replay for run_2026-12-08_13Z.
   Undo: Skip replay if data is consistent.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 119.5 (109 to 129). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Data flows correctly again, restoring fct_deliveries row count to expected range.
- While it is made: Brief pause during config deployment and manual replay execution.
- If nobody acts: fct_deliveries remains at 0 rows, breaking ops_dashboard and eta_model until quota is restored manually.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Reordering tasks might delay ingestion if build_fct_deliveries fails. | low | Monitor scheduler.log for task=build_fct_deliveries state=failed. |

### How to see that it worked

- Is rows_fct back between 109 and 129 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If scheduler.log shows quotaExceeded errors again after deployment.
- How: Revert the edits to repo/config/resources.json and repo/config/schedule.json.

### Records of the affected period

Replay run_2026-12-08_13Z by re-running ingest_scans with new config; no duplicate load occurs due to run_id check in SQL.

### Also considered

- Increase memory_mb for ingest_scans instead of rows_per_load_limit. Not chosen: Memory does not control row count limits; only quota settings do.

### To catch it earlier

Add a pre-deployment check that quota for parcel_lake.rows_per_load is >= 500 before deploying config changes.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: **failed**
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: **failed**

### Open problems

- the old text of the edit in config/resources.json occurs 0 times, it has to occur once and change. The closest lines there are ['"ingest_scans": {', '"memory_mb": 256', '"memory_mb": 512']

## From cause to alert

1. The quota for parcel_lake.rows_per_load was reduced from 5000 to 40.
   `"limit 5000 changed to 40"` [E10]
2. The ingest task failed because it requested 127 rows but the limit was now 40.
   `ERROR run=run_2026-12-08_13Z load landing_scans quotaExceeded: rows_per_load limit 40, requested 127` [E4]
3. The ingest task failed, preventing data from reaching the fct_deliveries table.
   `ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed` [E4]
4. The fct_deliveries table had 0 rows, triggering the alert.
   `"rows_fct is 0, allowed range 84.0 to 180.0"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/audit.jsonl: {"ts": "2026-12-08T12:42:00Z", "actor": "billing-guard", "method": "UpdateQuota", "resource": "parcel_lake.rows_per_load", "detail": "limit 5000 changed to 40"}
- 2026-12-08T12:42Z tickets/INC-219.md: # INC-219: Ingest failing
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 109 to 129
- 2026-12-08T13:00Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/H06 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 0,
  "allowed": [
    84.0,
    180.0
  ],
  "message": "rows_fct is 0, allowed range 84.0 to 180.0"
}

```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:10Z ERROR run=run_2026-12-08_13Z load landing_scans quotaExceeded: rows_per_load limit 40, requested 127
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

### E10: read_file(file='cloud/audit.jsonl', start=0)

```
1: {"ts": "2026-11-28T00:00:00Z", "actor": "terraform-prod", "method": "SetIamPolicy", "resource": "loader@parcel-lake", "detail": "grant warehouse.dataEditor"}
2: {"ts": "2026-12-08T12:42:00Z", "actor": "billing-guard", "method": "UpdateQuota", "resource": "parcel_lake.rows_per_load", "detail": "limit 5000 changed to 40"}
```

