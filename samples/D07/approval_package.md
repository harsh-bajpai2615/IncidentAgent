# D07: incident

**Signal:** avg_weight_kg is 373.325, allowed range 1.5 to 3.5

**Root cause:** The upstream source for facility MAA3 began sending weight values that are approximately 1000 times larger than expected (e.g., 2765 instead of 2.6), indicating a unit conversion error or data corruption at the source.

**Where:** data_quality  
**Path:** source_data > raw_scans > fct_deliveries > avg_weight_kg  
**Class:** data_quality  
**Severity:** high  
**Confidence:** medium (75 of 100)

## Recommendation

**Instruct carrier-integrations to divide weight_kg by 1000 for facility MAA3 starting 2026-12-08T13:00Z.**

This stops the source from sending inflated values, preventing propagation to fct_deliveries and downstream consumers.

**Action:** fix_at_source  
**The agent suggests to:** approve

### Steps for the engineer

1. Contact carrier-integrations owner. Request they fix unit conversion for facility MAA3 immediately.
   Undo: They revert their code or configuration change causing the 1000x multiplier.
2. Wait for confirmation that the upstream source sends correct ~2.6 kg values again.
   Undo: N/A
3. Replay data ingestion for period 2026-12-08T13:00Z to 2026-12-08T14:00Z once source is fixed.
   Undo: Skip replay if new data arrives correctly; existing bad rows remain until overwritten.

### Impact

- Measured: avg_weight_kg is 404.763 at the last reading, usual 2.5047 (2.2764 to 2.7197). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: ops_dashboard and eta_model receive accurate weights once the source corrects its unit error.
- While it is made: No changes to our repository or pipeline code are required.
- If nobody acts: Inflated weights continue flowing, causing incorrect ETA predictions and dashboard metrics.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Downstream consumers (ops_dashboard, eta_model) continue seeing wrong data until source fixes it. | high | Monitor raw_scans median weight_kg for facility MAA3; alert if value exceeds 10 kg. |

### How to see that it worked

- Is avg_weight_kg back between 2.2764 and 2.7197 for three readings in a row? Now 404.763, which fails, as it should before the fix.

### Rollback

- When: If median weight_kg for facility MAA3 remains near 2765 after source confirmation.
- How: Escalate to carrier-integrations leadership; do not manually alter our pipeline to divide values.

### Records of the affected period

Replay the affected period (2026-12-08T13:00Z to 2026-12-08T14:00Z) once the source emits correct data. Avoid replaying twice by checking raw_scans median before ingestion.

### Also considered

- Manually divide weight_kg by 1000 in our pipeline (fct_deliveries.sql). Not chosen: This hides the root cause and risks breaking if the source fixes itself or changes format again.

### To catch it earlier

Add a validation rule in fct_deliveries.sql to reject weight_kg values > 10 kg for facility MAA3.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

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

`python3 -m agent.gate results/D07 approve --by "your name"`

## Evidence

### E7: the last 2 hours against the day before, by column value

```
raw_scans: weight_kg where facility_id=MAA3 has median 2765 in the last 2 hours, was 2.62, 1,055 times as large, close to 1000, which is what a changed unit looks like
fct_deliveries: weight_kg where facility_id=MAA3 has median 2680 in the last 2 hours, was 2.61, 1,027 times as large, close to 1000, which is what a changed unit looks like
```

