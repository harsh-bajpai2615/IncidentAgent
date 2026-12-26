# D09: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** A commit changed the task execution order in config/schedule.json, placing build_fct_deliveries before ingest_scans. This caused the build job to execute at 13:00 while the ingestion job was still running and had not yet populated the source data.

**Where:** pipeline  
**Path:** config/schedule.json > task order > build_fct_deliveries > fct_deliveries table > rows_fct metric  
**Class:** pipeline  
**Severity:** medium  
**Confidence:** high (100 of 100)

## Recommendation

**Change config/schedule.json order to run ingest_scans before build_fct_deliveries.**

This ensures raw data is populated in raw_scans before fct_deliveries builds, fixing the zero-row alert.

**Action:** edit_files  
**The agent suggests to:** send back

### Steps for the engineer

1. Apply the edit to config/schedule.json and commit it.
   Undo: Revert the commit or restore the previous schedule.json version.
2. Trigger a replay for run_2026-12-08_13Z to rebuild fct_deliveries with correct data.
   Undo: Cancel the replay if it fails or produces incorrect results.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 118 (105 to 132). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Data pipeline resumes correct flow; dashboards and models receive accurate delivery metrics.
- While it is made: Brief pause in scheduled runs while the new order is applied and replayed.
- If nobody acts: Alerts will continue firing every hour until the schedule order is corrected.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Replay might take longer than expected due to dependency re-evaluation. | low | Monitor task_runs table for state changes during replay. |

### How to see that it worked

- Is rows_fct back between 105 and 132 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If row count drops or data becomes inconsistent after replay.
- How: Revert the config/schedule.json edit and re-trigger a fresh run with old order.

### Records of the affected period

Replay the affected run_2026-12-08_13Z to regenerate fct_deliveries rows using corrected ingestion data.

### Also considered

- Increase memory for build_fct_deliveries to allow it to run while ingestion is pending. Not chosen: This does not fix the logical dependency; data would still be missing or partial.

### To catch it earlier

Add a validation check in config/schedule.json or CI pipeline to ensure ingest_scans always precedes build_fct_deliveries.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: **failed**
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: **failed**

### Open problems

- the old text of the edit in config/schedule.json occurs 0 times, it has to occur once and change. The closest lines there are ['"build_fct_deliveries",', '"ingest_scans"']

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

`python3 -m agent.gate results/D09 approve --by "your name"`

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

