# H05: inconclusive

**Signal:** rows_fct is 0, allowed range 84.0 to 180.0

**Root cause:** The ingest_scans and build_fct_deliveries tasks completed successfully but produced zero output rows in run_2026-12-08_14Z.

**Where:** pipeline  
**Path:** task_runs > ingest_scans > build_fct_deliveries > fct_deliveries > rows_fct  
**Class:** pipeline  
**Severity:** high  
**Confidence:** low (40 of 100)

## From cause to alert

1. The ingest_scans task produced 0 rows in run_2026-12-08_14Z.
   `run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 16.5 | success | 0` [E9]
2. The build_fct_deliveries task produced 0 rows in run_2026-12-08_14Z.
   `run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 38.2 | success | 0` [E9]
3. The rows_fct metric recorded a value of 0 at the alert time.
   `rows_fct is 0, allowed range 84.0 to 180.0` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 112 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- A code change or configuration error caused the failure. `2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]` [E5]
- A recent commit introduced a bug. `Fix a typo in the runbook` [E8]

## Not seen

- a record of the cause itself: the evidence read so far shows the symptom only

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 0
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
    84.0,
    180.0
  ],
  "message": "rows_fct is 0, allowed range 84.0 to 180.0"
}

```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
```

### E8: show_commit(sha='8b361dd')

```
commit 8b361dd
author person-6722
date 2026-12-08T07:35:00Z
message Fix a typo in the runbook

diff --git a/docs/runbook.md b/docs/runbook.md
index 5133ebd..1fc77b7 100644
--- a/docs/runbook.md
+++ b/docs/runbook.md
@@ -1 +1 @@
-revision 6
+revision 31
```

### E9: query(sql='SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs ORDER BY started_at DESC LIMIT 5;')

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 38.2 | success | 0
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 16.5 | success | 0
run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 8.9 | success | 0
run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 20.2 | success | 0
run_2026-12-08_12Z | build_fct_deliveries | 2026-12-08T12:04:00Z | 37.3 | success | 117
```

