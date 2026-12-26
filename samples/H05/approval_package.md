# H05: inconclusive

**Signal:** rows_fct is 0, allowed range 84.0 to 180.0

**Root cause:** The ingest_scans and build_fct_deliveries tasks completed successfully but output 0 rows in run_2026-12-08_14Z.

**Where:** pipeline  
**Path:** ingest_scans > build_fct_deliveries > fct_deliveries > rows_fct  
**Class:** pipeline  
**Severity:** high  
**Confidence:** low (40 of 100)

## Recommendation

**No change is recommended, because the cause has not been shown.**

A change made on a guess can add a second fault and hides the traces of the first.

**Action:** hold  
**The agent suggests to:** send back

### Steps for the engineer

1. Get this record: a record of the cause itself: the evidence read so far shows the symptom only
   Undo: nothing to undo, this only reads

### Impact

- Measured: rows_fct is 0 at the last reading, usual 120 (112 to 132). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.

### How to see that it worked

- Is rows_fct back between 112 and 132 for three readings in a row? Now 0, which fails, as it should before the fix.

## From cause to alert

1. The ingest_scans task produced 0 rows in run_2026-12-08_14Z.
   `run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 16.5 | success | 0` [E9]
2. The build_fct_deliveries task produced 0 rows in run_2026-12-08_14Z.
   `run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 38.2 | success | 0` [E9]
3. The alert fired because rows_fct was 0.
   `rows_fct is 0, allowed range 84.0 to 180.0` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 112 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- A code change caused the issue. `2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]` [E5]
- The source data volume changed significantly. `no column value stands out in volume, average or empty share` [E7]

## Not seen

- a record of the cause itself: the evidence read so far shows the symptom only

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 15
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 0
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/H05 approve --by "your name"`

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

### E7: the last 2 hours against the day before, by column value

```
no column value stands out in volume, average or empty share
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

