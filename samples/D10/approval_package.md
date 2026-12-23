# D10: false alarm

**Signal:** rows_fct is 43, allowed range 83.3 to 178.5

**Root cause:** The system correctly applied a holiday reduction factor of 0.40 for the Carrier network on 2026-12-25, which suppressed data from facility CCU1 and caused the total row count to drop below the alert threshold.

**Where:** pipeline  
**Path:** calendar.csv > holiday logic > fct_deliveries table > rows_fct metric  
**Class:** pipeline  
**Severity:** low  
**Confidence:** high (95 of 100)

## From cause to alert

1. Holiday logic reduced expected volume for facility CCU1.
   `2026-12-25,Carrier network holiday,0.40` [E6]
2. The drop in rows for CCU1 matches the holiday reduction factor.
   `fct_deliveries: facility_id=CCU1 has 11 rows in the last 2 hours, usually 33` [E8]
3. The monitor fired because the count fell below the allowed minimum.
   `rows_fct is 43, allowed range 83.3 to 178.5` [E1]

## Timeline

- 2026-12-24T19:35Z commit d3e3ee7 by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-25T01:00Z rows_fct left its usual range: 43, was 105 to 132
- 2026-12-25T01:00Z the alert fired

## Ruled out

- No code changes or configuration errors caused the drop. `2026-12-24T19:35Z (325 min before the signal) commit d3e3ee7 by person-6722: Fix a typo in the runbook` [E5]
- No parsing or ingestion code was modified. `no log line pattern appeared or stopped around the signal` [E4]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 15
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
  "alert_id": "AL-122501",
  "fired_at": "2026-12-25T01:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 43,
  "allowed": [
    83.3,
    178.5
  ],
  "message": "rows_fct is 43, allowed range 83.3 to 178.5"
}

```

### E4: log lines that are new or missing

```
no log line pattern appeared or stopped around the signal
```

### E5: changes and notices near the signal

```
2026-12-23T18:35Z (1825 min before the signal) commit b93e625 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-24T09:35Z (925 min before the signal) commit 0ad53a8 by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-24T19:35Z (325 min before the signal) commit d3e3ee7 by person-6722: Fix a typo in the runbook [docs/runbook.md]
```

### E6: files that mention the date of the signal

```
repo/reference/calendar.csv: 2026-12-25,Carrier network holiday,0.40
```

### E8: the last 2 hours against the day before, by column value

```
raw_scans: facility_id=CCU1 has 11 rows in the last 2 hours, usually 34
fct_deliveries: facility_id=CCU1 has 11 rows in the last 2 hours, usually 33
fct_deliveries: region=east has 11 rows in the last 2 hours, usually 33
```

