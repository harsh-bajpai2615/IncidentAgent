# K04: false alarm

**Signal:** orders_enriched_rows is 0 for the last hour, usual is about 5000

**Root cause:** A scheduled maintenance window paused the courier shipment feed starting at 2026-11-18T07:00:00Z. The data pipeline correctly processed zero incoming shipments during this pause, resulting in a metric value of zero.

**Where:** pipeline  
**Path:** courier_feed > orders_enriched_table > orders_enriched_rows_metric  
**Class:** data_quality  
**Severity:** low  
**Confidence:** high (95 of 100)

## Recommendation

**No changes required; zero rows are expected due to scheduled courier maintenance.**

The feed pause is planned in CHG-412.md; the metric correctly reflects zero incoming data.

**Action:** no_change  
**The agent suggests to:** approve

### Steps for the engineer

1. Acknowledge the alert as a false alarm caused by CHG-412 maintenance.
   Undo: None required.
2. Wait for the 11:00 UTC run to receive held shipments and restore normal metrics.
   Undo: None required.

### Impact

- Measured: orders_enriched_rows is 0 at the last reading, usual 4988 (4631 to 5380). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: Prevents unnecessary investigation and avoids accidental disruption of the planned maintenance window.
- While it is made: None.
- If nobody acts: Unnecessary work on a known, scheduled event.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Engineers might incorrectly edit CHG-412.md or change pipeline settings. | low | Do not modify approved change tickets or data sources. |

### Rollback

- When: 
- How: 

### Records of the affected period

Nothing to repair; data will arrive with the next run.

### Also considered

- Adjusting the alert threshold to allow zero rows temporarily. Not chosen: This hides real outages during future unplanned maintenance and violates the no-change rule.

### To catch it earlier

Add 'maintenance' tags to alert rules or exclude known change windows from thresholds.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: not needed
- reviewer: it removes the cause: passed

## From cause to alert

1. Scheduled courier maintenance window starting at 2026-11-18T07:00:00Z
   `The courier pauses its shipment feed from 07:00 to 11:00 UTC on 2026-11-18.` [E8]
2. Zero shipments are expected in this window, causing the enriched row count to drop to zero.
   `Zero shipments are expected in this window. Held shipments arrive with the 11:00 run.` [E6]
3. The metric recorded zero rows at 07:10Z, matching the maintenance start time.
   `2026-11-18T07:10Z = 0` [E3]
4. The alert triggered because the metric value (0) deviated from the usual baseline.
   `orders_enriched_rows is 0 for the last hour, usual is about 5000` [E1]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T07:00Z changes/CHG-412.md: # CHG-412: Courier maintenance window
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 0, was 4631 to 5380
- 2026-11-18T07:10Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/K04 approve --by "your name"`

## Evidence

### E1: signal.json

```
{
 "policy": "orders_enriched freshness",
 "severity": "WARNING",
 "summary": "orders_enriched_rows is 0 for the last hour, usual is about 5000",
 "started_at": "2026-11-18T07:10:00Z"
}

```

### E3: metric history

```
orders_enriched_rows: usual 4988 (min 4631, max 5380 over 24 points); latest 2026-11-18T06:10Z = 4969, 2026-11-18T07:10Z = 0, 2026-11-18T08:10Z = 0, 2026-11-18T09:10Z = 0
```

### E6: files that mention the date of the signal

```
changes/CHG-412.md: scheduled: 2026-11-18T07:00:00Z
changes/CHG-412.md: The courier pauses its shipment feed from 07:00 to 11:00 UTC on 2026-11-18. Zero shipments are expected in this window. Held shipments arrive with the 11:00 run. No action needed.
observability/metrics.csv: 2026-11-18T00:10:00Z,orders_enriched_rows,5330
observability/metrics.csv: 2026-11-18T01:10:00Z,orders_enriched_rows,5380
observability/metrics.csv: 2026-11-18T02:10:00Z,orders_enriched_rows,4695
observability/metrics.csv: 2026-11-18T03:10:00Z,orders_enriched_rows,5007
observability/metrics.csv: 2026-11-18T04:10:00Z,orders_enriched_rows,5322
observability/metrics.csv: 2026-11-18T05:10:00Z,orders_enriched_rows,5090
observability/metrics.csv: 2026-11-18T06:10:00Z,orders_enriched_rows,4969
observability/metrics.csv: 2026-11-18T07:10:00Z,orders_enriched_rows,0
observability/metrics.csv: 2026-11-18T08:10:00Z,orders_enriched_rows,0
observability/metrics.csv: 2026-11-18T09:10:00Z,orders_enriched_rows,0
```

### E8: read_file(file='changes/CHG-412.md', start=0)

```
1: # CHG-412: Courier maintenance window
2: scheduled: 2026-11-18T07:00:00Z
3: status: approved
4: 
5: The courier pauses its shipment feed from 07:00 to 11:00 UTC on 2026-11-18. Zero shipments are expected in this window. Held shipments arrive with the 11:00 run. No action needed.
```

