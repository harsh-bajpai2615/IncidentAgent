# H07: false alarm

**Signal:** rows_fct is 235, allowed range 83.3 to 178.5

**Root cause:** A planned backfill job processed historical scan data that arrived late, causing the `fct_deliveries` table row count to double its usual volume.

**Where:** pipeline  
**Path:** landing_scans > ingest_scans > build_fct_deliveries > rows_fct  
**Class:** pipeline  
**Severity:** low  
**Confidence:** high (100 of 100)

## Recommendation

**No code or setting changes required; the alert is a false alarm due to a planned backfill.**

The row count increase matches the approved change request CHG-88 for processing late scans.

**Action:** no_change  
**The agent suggests to:** approve

### Steps for the engineer

1. Acknowledge that rows_fct=253 is expected per ticket CHG-88 opened at 12:42Z.
   Undo: None; the data remains valid.
2. Close alert AL-120813 as a false alarm and notify stakeholders that the backfill is complete.
   Undo: Reopen alert if new data deviates from CHG-88 expectations.

### Impact

- Measured: rows_fct is 253 at the last reading, usual 119 (105 to 129). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Prevents unnecessary investigation and maintains trust in the platform's integrity.
- While it is made: None; no system changes are made.
- If nobody acts: Unnecessary engineering time spent investigating a known, approved event.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Stakeholders may think the pipeline broke because row counts doubled. | high | Communicate clearly that this is a planned event per CHG-88. |

### Rollback

- When: 
- How: 

### Records of the affected period

No repair needed; data is correct per the backfill plan.

### Also considered

- Adjusting the alert threshold to allow higher row counts. Not chosen: Incorrect; the system behavior is valid, and thresholds should reflect normal operations, not temporary backfills.

### To catch it earlier

Ensure all planned data volume changes are documented in tickets before execution.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: not needed
- reviewer: it removes the cause: passed

## From cause to alert

1. A change request was opened to process a backfill of late scans.
   `The carrier resends held scans from the weekend during this window. Expect about twice the usual rows in fct_deliveries.` [E11]
2. The ingestion task processed these scans, resulting in double the usual row count.
   `run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 29.4 | success | 246` [E10]
3. The build task produced a row count that exceeded the allowed threshold.
   `rows_fct is 235, allowed range 83.3 to 178.5` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z tickets/CHG-88.md: # CHG-88: Planned backfill of late scans
- 2026-12-08T13:00Z rows_fct left its usual range: 235, was 105 to 129
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert is not a false alarm caused by a monitor configuration change or typo fix. `run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 11.5 | success | 235` [E10]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/H07 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 235,
  "allowed": [
    83.3,
    178.5
  ],
  "message": "rows_fct is 235, allowed range 83.3 to 178.5"
}

```

### E10: query(sql='SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs WHERE run_id IN (SELECT DISTINCT run_id FROM landing_scans) ORDER BY started_at DESC LIMIT 10;')

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 13.4 | success | 253
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 36.0 | success | 260
run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 11.5 | success | 235
run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 29.4 | success | 246
run_2026-12-08_12Z | build_fct_deliveries | 2026-12-08T12:04:00Z | 15.3 | success | 124
run_2026-12-08_12Z | ingest_scans | 2026-12-08T12:00:00Z | 23.5 | success | 126
run_2026-12-08_11Z | build_fct_deliveries | 2026-12-08T11:04:00Z | 24.4 | success | 119
run_2026-12-08_11Z | ingest_scans | 2026-12-08T11:00:00Z | 35.0 | success | 127
run_2026-12-08_10Z | build_fct_deliveries | 2026-12-08T10:04:00Z | 21.4 | success | 105
run_2026-12-08_10Z | ingest_scans | 2026-12-08T10:00:00Z | 36.8 | success | 108
```

### E11: read_file(file='tickets/CHG-88.md', start=0)

```
1: # CHG-88: Planned backfill of late scans
2: opened: 2026-12-08T12:42:00Z
3: 
4: The carrier resends held scans from the weekend during this window. Expect about twice the usual rows in fct_deliveries. Approved by person-02e8.
```

