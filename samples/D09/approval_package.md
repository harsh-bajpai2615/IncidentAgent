# D09: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** A commit changed the task execution order in config/schedule.json, placing build_fct_deliveries before ingest_scans. This caused the build job to execute at 13:00 while the ingestion job was still running and had not yet populated the source data.

**Where:** pipeline  
**Path:** config/schedule.json > task order > build_fct_deliveries > fct_deliveries table > rows_fct metric  
**Class:** pipeline  
**Severity:** medium  
**Confidence:** high (100 of 100)

## From cause to alert

1. The schedule order was swapped so build_fct_deliveries runs before ingest_scans.
   `- "ingest_scans", - "build_fct_deliveries" + "build_fct_deliveries", + "ingest_scans"` [E9]
2. The build task started at 13:00 but found no rows because ingestion had not finished.
   `run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:00:00Z | 24.2 | success | 0` [E13]
3. The ingestion task did not complete until 13:04, after the build had already run.
   `run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:04:00Z | 13.9 | success | 125` [E13]
4. The monitor fired because the build task reported zero rows while data was still arriving.
   `"rows_fct is 0, allowed range 83.3 to 178.5"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 391a375 by person-d922: Tidy the schedule file [config/schedule.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 105 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert is not a false alarm caused by a monitor change or expected holiday. `"monitor": "rows_fct"` [E1]
- The data source did not fail; ingestion completed successfully with 125 rows. `run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:04:00Z | 13.9 | success | 125` [E13]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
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
  "value": 0,
  "allowed": [
    83.3,
    178.5
  ],
  "message": "rows_fct is 0, allowed range 83.3 to 178.5"
}

```

### E9: show_commit(sha='391a375')

```
commit 391a375
author person-d922
date 2026-12-08T12:42:00Z
message Tidy the schedule file

diff --git a/config/schedule.json b/config/schedule.json
index 4c77e90..02d0298 100644
--- a/config/schedule.json
+++ b/config/schedule.json
@@ -1,7 +1,7 @@
 {
   "order": [
-    "ingest_scans",
-    "build_fct_deliveries"
+    "build_fct_deliveries",
+    "ingest_scans"
   ],
   "every_minutes": 60
 }
```

### E13: query(sql="SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs WHERE run_id IN ('run_2026-12-08_13Z', 'run_2026-12-08_14Z') ORDER BY started_at")

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:00:00Z | 24.2 | success | 0
run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:04:00Z | 13.9 | success | 125
run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:00:00Z | 9.4 | success | 0
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:04:00Z | 33.0 | success | 130
```

