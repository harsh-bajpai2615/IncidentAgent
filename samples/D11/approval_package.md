# D11: false alarm

**Signal:** rows_fct is 103, allowed range 117.8 to 120.2

**Root cause:** The monitor configuration was changed to allow only values between 99% and 101% of the expected count (min_ratio: 0.99, max_ratio: 1.01). The pipeline produced a valid count of 103 rows, which is within the old tolerance but outside this new strict range.

**Where:** infrastructure_or_config  
**Path:** config/monitors.json > rows_fct monitor > fct_deliveries table  
**Class:** infrastructure_or_config  
**Severity:** low  
**Confidence:** high (93 of 100)

## Recommendation

**Change config/monitors.json min_ratio from 0.99 to 0.7 and max_ratio from 1.01 to 1.5.**

Restores the original tolerance (117.8 to 120.2 rows) allowing valid counts like 103 to pass.

**Action:** adjust_monitor  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit config/monitors.json to revert thresholds to 0.7 and 1.5.
   Undo: Revert the file edit or apply commit 3f36dda again.
2. Commit the change with message 'Revert strict row count thresholds after false alarm'.
   Undo: Revert this commit to restore the tight limits.
3. Notify stakeholders that the alert is a false alarm and no data repair is needed.
   Undo: None required; communication stands as record.

### Exact change

```diff
--- a/config/monitors.json
+++ b/config/monitors.json
@@ -1,7 +1,7 @@
 {
   "rows_fct": {
-    "min_ratio": 0.99,
-    "max_ratio": 1.01,
+    "min_ratio": 0.7,
+    "max_ratio": 1.5,
     "window_runs": 24
   },
   "null_scan_ts_rate": {
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: rows_fct is 109 at the last reading, usual 118 (105 to 132). 0 of 2 readings since the alert are outside that range.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Stops false alerts for valid data variations, restoring confidence in the monitoring system.
- While it is made: None; this is a configuration correction.
- If nobody acts: The team continues to receive noise from a known false alarm, wasting investigation time.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Wider thresholds may hide future anomalies if row counts drift significantly. | low | Monitor historical trends to ensure the new range covers normal variance without being too loose. |

### Rollback

- When: If row counts consistently exceed 120.2 or drop below 117.8 after the change, indicating a real shift in data volume.
- How: Revert config/monitors.json to min_ratio: 0.99 and max_ratio: 1.01 immediately.

### Records of the affected period

Nothing; the alert was a false alarm and no records need replay or rebuild.

### Also considered

- Ignore the alert until row counts naturally return to the old range. Not chosen: This leaves the system in an incorrect state and wastes time; fixing the config is faster.

### To catch it earlier

Implement a code review requiring justification for threshold changes tighter than historical variance.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: not needed
- reviewer: it removes the cause: passed

## From cause to alert

1. Monitor thresholds were tightened to a very narrow range.
   `- "min_ratio": 0.7, - "max_ratio": 1.5, + "min_ratio": 0.99, + "max_ratio": 1.01,` [E9]
2. The alert fired because the row count fell outside the new allowed range.
   `"value": 103, "allowed": [ 117.8, 120.2 ], "message": "rows_fct is 103, allowed range 117.8 to 120.2"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 3f36dda by person-d922: Tune monitor thresholds [config/monitors.json]
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The pipeline logic or data source changed unexpectedly. `no column value stands out in volume, average or empty share` [E7]
- The ingestion or build tasks failed or timed out. `run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 27.5 | success | 103` [E11]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 13
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D11 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 103,
  "allowed": [
    117.8,
    120.2
  ],
  "message": "rows_fct is 103, allowed range 117.8 to 120.2"
}

```

### E7: the last 2 hours against the day before, by column value

```
no column value stands out in volume, average or empty share
```

### E9: show_commit(sha='3f36dda')

```
commit 3f36dda
author person-d922
date 2026-12-08T12:42:00Z
message Tune monitor thresholds

diff --git a/config/monitors.json b/config/monitors.json
index 06a7d3b..db5440f 100644
--- a/config/monitors.json
+++ b/config/monitors.json
@@ -1,7 +1,7 @@
 {
   "rows_fct": {
-    "min_ratio": 0.7,
-    "max_ratio": 1.5,
+    "min_ratio": 0.99,
+    "max_ratio": 1.01,
     "window_runs": 24
   },
   "null_scan_ts_rate": {
```

### E11: query(sql='SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs ORDER BY started_at DESC LIMIT 5')

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 22.6 | success | 109
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 23.9 | success | 111
run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 27.5 | success | 103
run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 11.9 | success | 105
run_2026-12-08_12Z | build_fct_deliveries | 2026-12-08T12:04:00Z | 33.7 | success | 132
```

