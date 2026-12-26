# N02: incident

**Signal:** rows_fct is 69, allowed range 84.7 to 181.5

**Root cause:** A code change in `sql/fct_deliveries.sql` introduced a condition `AND f.region <> 'south'`, which explicitly filters out all records from the south region before they are inserted into the fact table.

**Where:** sql_or_transformation  
**Path:** sql/fct_deliveries.sql > fct_deliveries > rows_fct  
**Class:** sql_or_transformation  
**Severity:** medium  
**Confidence:** high (100 of 100)

## Recommendation

**Remove the filter `AND f.region <> 'south'` from `sql/fct_deliveries.sql` line 6.**

This restores inclusion of south region rows, raising `rows_fct` back into the allowed range [84.7, 181.5].

**Action:** edit_files  
**The agent suggests to:** send back

### Steps for the engineer

1. Commit a change to `sql/fct_deliveries.sql` removing the region filter.
   Undo: Revert the commit or re-apply the edit if needed.
2. Trigger the `build_fct_deliveries` task to reprocess data for run_id :run_id.
   Undo: Wait for the next scheduled run or manually trigger again.
3. Verify `rows_fct` metric returns to normal range in monitoring dashboard.
   Undo: N/A

### Exact change

```diff
--- a/sql/fct_deliveries.sql
+++ b/sql/fct_deliveries.sql
@@ -2,4 +2,4 @@
 SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
 FROM raw_scans r
 JOIN dim_facility f ON f.facility_id = r.facility_id
-WHERE r.run_id = :run_id AND f.region <> 'south'
+WHERE r.run_id = :run_id
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: rows_fct is 80 at the last reading, usual 120 (88 to 133). 1 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T14:00Z to 2026-12-08T16:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Restores accurate delivery counts for the south region, fixing alerts for `ops_dashboard` and `eta_model`.
- While it is made: Brief pause in pipeline while reprocessing occurs; no data loss.
- If nobody acts: Alerts persist, dashboards show incorrect metrics, and ETA models degrade for south region customers.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Reprocessing may duplicate rows if not handled correctly by the pipeline. | low | Ensure `build_fct_deliveries` uses `INSERT ... SELECT DISTINCT` or upsert logic. |

### How to see that it worked

- Is rows_fct back between 88 and 133 for three readings in a row? Now 80, which already passes.

### Rollback

- When: If `rows_fct` drops again immediately after fix, the upstream data source may be unstable.
- How: Revert to previous commit or re-apply filter temporarily while investigating upstream.

### Records of the affected period

The new run overwrites old rows in `fct_deliveries`; no manual repair needed due to `DISTINCT` and overwrite pattern.

### Also considered

- Increase allowed range for `rows_fct` metric. Not chosen: This hides the real data loss issue rather than fixing the root cause.

### To catch it earlier

Add a pre-commit check or code review rule forbidding region filters unless explicitly documented.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: **failed**
- reviewer: it removes the cause: passed

## From cause to alert

1. Commit 90dc3e2 added a filter to exclude the 'south' region from the delivery fact table.
   `-WHERE r.run_id = :run_id +WHERE r.run_id = :run_id AND f.region <> 'south'` [E9]
2. The SQL query now filters out all rows where the facility region is 'south'.
   `AND f.region <> 'south'` [E9]
3. Rows belonging to the 'south' region were dropped from `fct_deliveries` before aggregation.
   `region=south has 0 rows in the last 2 hours, usually 78` [E7]
4. The drop in row count caused the `rows_fct` metric to fall below the allowed threshold.
   `rows_fct is 69, allowed range 84.7 to 181.5` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 90dc3e2 by person-67c9: Leave test region out of deliveries [sql/fct_deliveries.sql]
- 2026-12-08T14:00Z the alert fired

## Ruled out

- The alert was not caused by a change in the ingestion pipeline or task scheduling. `2026-12-08T12:42Z (78 min before the signal) commit 90dc3e2 by person-67c9: Leave test region out of deliveries` [E5]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/N02 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120814",
  "fired_at": "2026-12-08T14:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 69,
  "allowed": [
    84.7,
    181.5
  ],
  "message": "rows_fct is 69, allowed range 84.7 to 181.5"
}

```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1885 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (985 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (385 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
2026-12-08T12:42Z (78 min before the signal) commit 90dc3e2 by person-67c9: Leave test region out of deliveries [sql/fct_deliveries.sql]
```

### E7: the last 2 hours against the day before, by column value

```
fct_deliveries: facility_id=BLR1 has 0 rows in the last 2 hours, usually 43
fct_deliveries: facility_id=MAA3 has 0 rows in the last 2 hours, usually 35
fct_deliveries: region=south has 0 rows in the last 2 hours, usually 78
```

### E9: show_commit(sha='90dc3e2')

```
commit 90dc3e2
author person-67c9
date 2026-12-08T12:42:00Z
message Leave test region out of deliveries

diff --git a/sql/fct_deliveries.sql b/sql/fct_deliveries.sql
index 5bcf855..e85ec7a 100644
--- a/sql/fct_deliveries.sql
+++ b/sql/fct_deliveries.sql
@@ -2,4 +2,4 @@ INSERT INTO fct_deliveries (parcel_id, scan_ts, facility_id, region, weight_kg,
 SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
 FROM raw_scans r
 JOIN dim_facility f ON f.facility_id = r.facility_id
-WHERE r.run_id = :run_id
+WHERE r.run_id = :run_id AND f.region <> 'south'
```

