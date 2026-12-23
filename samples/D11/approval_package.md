# D11: false alarm

**Signal:** rows_fct is 103, allowed range 117.8 to 120.2

**Root cause:** The monitor configuration was changed to allow only values between 99% and 101% of the expected count (min_ratio: 0.99, max_ratio: 1.01). The pipeline produced a valid count of 103 rows, which is within the old tolerance but outside this new strict range.

**Where:** infrastructure_or_config  
**Path:** config/monitors.json > rows_fct monitor > fct_deliveries table  
**Class:** infrastructure_or_config  
**Severity:** low  
**Confidence:** high (93 of 100)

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

