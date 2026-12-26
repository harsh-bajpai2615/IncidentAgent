# D05: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The commit 383d61f reduced the memory limit for the build_fct_deliveries task from 512MB to 128MB. This caused the container to be OOMKilled when it hit the new 128MB peak, preventing row insertion.

**Where:** infrastructure_or_config  
**Path:** config/resources.json > build_fct_deliveries task > fct_deliveries table > rows_fct metric  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (100 of 100)

## Recommendation

**Change memory_mb for build_fct_deliveries from 128 to 512 in repo/config/resources.json.**

Restoring the 512MB limit prevents OOMKilled errors, allowing row insertion and fixing the zero-row alert.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit repo/config/resources.json to set memory_mb back to 512 for build_fct_deliveries.
   Undo: Revert the edit or re-apply the commit that reduced memory.
2. Commit and deploy the configuration change.
   Undo: Rollback the deployment.
3. Trigger a replay of run_2026-12-08_13Z to rebuild fct_deliveries rows.
   Undo: Cancel the replay if it fails or produces incorrect data.

### Exact change

```diff
--- a/config/resources.json
+++ b/config/resources.json
@@ -1,6 +1,6 @@
 {
   "build_fct_deliveries": {
-    "memory_mb": 128
+    "memory_mb": 512
   },
   "ingest_scans": {
     "memory_mb": 256
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 118 (105 to 132). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Restores data freshness for ops_dashboard and eta_model consumers.
- While it is made: Temporary pause during config update and task replay.
- If nobody acts: Data remains stale; downstream models fail to train or predict.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Increased cost due to higher memory allocation. | high | Monitor cloud spend; revert if budget is exceeded. |

### How to see that it worked

- Is rows_fct back between 105 and 132 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If the task fails again with OOMKilled after the change.
- How: Revert repo/config/resources.json to memory_mb: 128 and investigate query optimization.

### Records of the affected period

Replay the failed run_2026-12-08_13Z task using the scheduler; no manual data insertion needed.

### Also considered

- Optimize the SQL query in repo/sql/fct_deliveries.sql to use less memory. Not chosen: The current query is simple; increasing memory is faster and safer than risking logic errors during optimization.

### To catch it earlier

Add a memory usage alert threshold at 90% of the limit to catch growth before OOM.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Commit 383d61f reduced memory_mb for build_fct_deliveries from 512 to 128.
   `- "memory_mb": 512 + "memory_mb": 128` [E9]
2. The container for build_fct_deliveries was OOMKilled at 13:04Z with peak usage of 128MB.
   `NEW since the signal, 2 times, logs/build_fct_deliveries.log: 2026-12-08T13:04:09Z ERROR run=run_2026-12-08_13Z container OOMKilled exit_code=137 peak=128MB` [E4]
3. The task failed to insert rows, resulting in 0 rows_out.
   `task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=22.6, state=failed, rows_out=0` [E6]
4. The monitor detected 0 rows in fct_deliveries and fired alert AL-120813.
   `"value": 0, "allowed": [ 83.3, 178.5 ], "message": "rows_fct is 0, allowed range 83.3 to 178.5"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 383d61f by person-67c9: Right-size container requests to cut cost [config/resources.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 105 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not a false alarm caused by a monitor change. `"message": "rows_fct is 0, allowed range 83.3 to 178.5"` [E1]
- Data quality issues or source changes did not cause the empty rows. `no column value stands out in volume, average or empty share` [E7]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D05 approve --by "your name"`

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
    83.3,
    178.5
  ],
  "message": "rows_fct is 0, allowed range 83.3 to 178.5"
}

```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/build_fct_deliveries.log: 2026-12-08T13:04:09Z ERROR run=run_2026-12-08_13Z container OOMKilled exit_code=137 peak=128MB limit=128MB
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:04:00Z ERROR run=run_2026-12-08_13Z task=build_fct_deliveries state=failed
STOPPED since the signal, was 24 times, logs/build_fct_deliveries.log: INFO run=# inserted # rows into fct_deliveries
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=build_fct_deliveries state=success
```

### E6: sample rows, older and latest

```
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P503947339", "scan_ts": "2026-12-08T00:27:30+05:30", "facility_id": "BLR1", "weight_kg": 1.77}
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P490986493", "scan_ts": "2026-12-08T00:00:29+05:30", "facility_id": "DEL2", "weight_kg": 4.48}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P535722995", "scan_ts": "2026-12-08T18:54:05+05:30", "facility_id": "BLR1", "weight_kg": 4.35}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P844086938", "scan_ts": "2026-12-08T18:33:30+05:30", "facility_id": "BLR1", "weight_kg": 1.58}
raw_scans older: parcel_id=P503947339, scan_ts=2026-12-07T18:57:30Z, facility_id=BLR1, weight_kg=1.77, run_id=run_2026-12-07_19Z
raw_scans older: parcel_id=P490986493, scan_ts=2026-12-07T18:30:29Z, facility_id=DEL2, weight_kg=4.48, run_id=run_2026-12-07_19Z
raw_scans latest: parcel_id=P535722995, scan_ts=2026-12-08T13:24:05Z, facility_id=BLR1, weight_kg=4.35, run_id=run_2026-12-08_14Z
raw_scans latest: parcel_id=P844086938, scan_ts=2026-12-08T13:03:30Z, facility_id=BLR1, weight_kg=1.58, run_id=run_2026-12-08_14Z
fct_deliveries older: parcel_id=P049041601, scan_ts=2026-12-07T17:29:57Z, facility_id=DEL2, region=north, weight_kg=1.95, run_id=run_2026-12-07_18Z
fct_deliveries older: parcel_id=P454870221, scan_ts=2026-12-07T17:22:19Z, facility_id=DEL2, region=north, weight_kg=3.78, run_id=run_2026-12-07_18Z
fct_deliveries latest: parcel_id=P340732045, scan_ts=2026-12-08T11:51:52Z, facility_id=BLR1, region=south, weight_kg=2.86, run_id=run_2026-12-08_12Z
fct_deliveries latest: parcel_id=P487914402, scan_ts=2026-12-08T11:30:45Z, facility_id=DEL2, region=north, weight_kg=3.66, run_id=run_2026-12-08_12Z
task_runs older: run_id=run_2026-12-07_20Z, task=ingest_scans, started_at=2026-12-07T20:00:00Z, seconds=12.4, state=success, rows_out=114
task_runs older: run_id=run_2026-12-07_20Z, task=build_fct_deliveries, started_at=2026-12-07T20:04:00Z, seconds=14.6, state=success, rows_out=113
task_runs latest: run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=23.9, state=success, rows_out=111
task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=22.6, state=failed, rows_out=0
```

### E7: the last 2 hours against the day before, by column value

```
no column value stands out in volume, average or empty share
```

### E9: show_commit(sha='383d61f')

```
commit 383d61f
author person-67c9
date 2026-12-08T12:42:00Z
message Right-size container requests to cut cost

diff --git a/config/resources.json b/config/resources.json
index 9f0da96..b12a495 100644
--- a/config/resources.json
+++ b/config/resources.json
@@ -1,6 +1,6 @@
 {
   "build_fct_deliveries": {
-    "memory_mb": 512
+    "memory_mb": 128
   },
   "ingest_scans": {
     "memory_mb": 256
```

