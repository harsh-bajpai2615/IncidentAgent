# H04: incident

**Signal:** rows_fct is 0, allowed range 81.2 to 174.0

**Root cause:** A configuration change reduced the API timeout for the ingest task from 60 seconds to 5 seconds. This caused the load job in the asia-south1 region to fail with a DeadlineExceeded error before it could complete.

**Where:** infrastructure_or_config  
**Path:** config/ingest.json > timeout_seconds > ingest_scans task > landing_scans table > fct_deliveries metric  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Change repo/config/ingest.json line 3 timeout_seconds from 5 to 60.**

Restoring the 60s timeout allows the ingest task in asia-south1 to complete before timing out, restoring data flow.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit repo/config/ingest.json to set timeout_seconds back to 60.
   Undo: Revert the edit or change value back to 5.
2. Commit and deploy the configuration change.
   Undo: Rollback the commit.
3. Trigger a replay of the affected period (2026-12-08T13:00Z to 2026-12-08T14:00Z).
   Undo: Cancel the replay job.

### Exact change

```diff
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -4 +4 @@
-  "timeout_seconds": 5,
+  "timeout_seconds": 60,
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 115.5 (108 to 127). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Data ingestion resumes normally, restoring row counts in fct_deliveries for ops_dashboard and eta_model.
- While it is made: Brief pause during config commit and subsequent replay of the affected hour.
- If nobody acts: The ingest task will continue to fail with DeadlineExceeded errors, keeping rows_fct at 0.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Increased latency if API calls consistently exceed 60s. | low | Monitor task duration metrics; alert if average exceeds 50s. |

### How to see that it worked

- Is rows_fct back between 108 and 127 for three readings in a row? Now 0, which fails, as it should before the fix.
- Verify row count in fct_deliveries is within healthy range. Now 0, which fails, as it should before the fix.
  `SELECT COUNT(*) FROM fct_deliveries WHERE run_id = (SELECT MAX(run_id) FROM task_runs WHERE task='build_fct_deliveries');` has to return 81.2 to 174

### Rollback

- When: If row count drops below 81.2 or errors reappear immediately after change.
- How: Revert the edit in repo/config/ingest.json to timeout_seconds: 5 and redeploy.

### Records of the affected period

Replay the failed run (run_2026-12-08_13Z) using the restored configuration; no manual data fix needed as source is intact.

### Also considered

- Increase memory_mb for ingest_scans in repo/config/resources.json. Not chosen: The root cause is the API timeout limit, not resource exhaustion; increasing memory will not fix the DeadlineExceeded error.

### To catch it earlier

Add a pre-commit check or CI gate to ensure timeout_seconds does not drop below 30s.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Commit 2add2f7 reduced the API timeout from 60s to 5s.
   `- "timeout_seconds": 60, + "timeout_seconds": 5,` [E9]
2. The ingest task failed with a DeadlineExceeded error after 5 seconds.
   `2026-12-08T13:00:05Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 5s region=asia-south1` [E4]
3. The ingest task state changed to failed and produced zero rows.
   `STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success` [E4]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "europe-west1", "service": "warehouse", "state": "DEGRADED", "note": "Elevated load job latency in europe-west1 only"}
- 2026-12-08T12:42Z commit 2add2f7 by person-67c9: Fail fast on slow loads [config/ingest.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 108 to 127
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not a false alarm caused by a monitor change. `monitor: rows_fct, table: fct_deliveries, value: 0` [E1]
- Data quality issues or source errors are not the cause as values were normal before. `no column value stands out in volume, average or empty share` [E7]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 15
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/H04 approve --by "your name"`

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
    81.2,
    174.0
  ],
  "message": "rows_fct is 0, allowed range 81.2 to 174.0"
}

```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:05Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 5s region=asia-south1
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

### E7: the last 2 hours against the day before, by column value

```
no column value stands out in volume, average or empty share
```

### E9: show_commit(sha='2add2f7')

```
commit 2add2f7
author person-67c9
date 2026-12-08T12:42:00Z
message Fail fast on slow loads

diff --git a/config/ingest.json b/config/ingest.json
index c89b34a..74a59e4 100644
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -1,7 +1,7 @@
 {
   "endpoint": "https://scans.carrier.example/v2/events",
   "page_size": 50,
-  "timeout_seconds": 60,
+  "timeout_seconds": 5,
   "api_token": "[masked-token]",
   "fields": {
     "parcel_id": "parcel_id",
```

