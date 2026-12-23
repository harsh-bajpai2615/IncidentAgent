# D07: incident

**Signal:** avg_weight_kg is 373.325, allowed range 1.5 to 3.5

**Root cause:** The upstream source for facility MAA3 began sending weight values that are approximately 1000 times larger than expected (e.g., 2765 instead of 2.6), indicating a unit conversion error or data corruption at the source.

**Where:** data_quality  
**Path:** source_data > raw_scans > fct_deliveries > avg_weight_kg  
**Class:** data_quality  
**Severity:** high  
**Confidence:** medium (75 of 100)

## From cause to alert

1. The source data for facility MAA3 suddenly reports weights around 2765 kg instead of ~2.6 kg.
   `raw_scans: weight_kg where facility_id=MAA3 has median 2765 in the last 2 hours, was 2.62, 1,055 times as large` [E7]
2. The transformation layer `fct_deliveries` propagated these inflated weights to the final metric.
   `fct_deliveries: weight_kg where facility_id=MAA3 has median 2680 in the last 2 hours, was 2.61` [E7]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z avg_weight_kg left its usual range: 373.325, was 2.2764 to 2.7197
- 2026-12-08T13:00Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 10
- independent kinds of evidence: 10
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

## Evidence

### E7: the last 2 hours against the day before, by column value

```
raw_scans: weight_kg where facility_id=MAA3 has median 2765 in the last 2 hours, was 2.62, 1,055 times as large, close to 1000, which is what a changed unit looks like
fct_deliveries: weight_kg where facility_id=MAA3 has median 2680 in the last 2 hours, was 2.61, 1,027 times as large, close to 1000, which is what a changed unit looks like
```

