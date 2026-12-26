# D02: incident

**Signal:** duplicate_rate is 0.019, allowed range None to 0.01

**Root cause:** The commit 857696f removed the DISTINCT keyword from the INSERT query in sql/fct_deliveries.sql, allowing duplicate rows to be written to the fct_deliveries table.

**Where:** sql_or_transformation  
**Path:** sql/fct_deliveries.sql > fct_deliveries > duplicate_rate  
**Class:** sql_or_transformation  
**Severity:** medium  
**Confidence:** high (95 of 100)

## Recommendation

**Add DISTINCT to the SELECT clause in sql/fct_deliveries.sql line 2.**

This removes duplicates inserted since 2026-12-08T13:00Z, bringing duplicate_rate back below 0.01.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit sql/fct_deliveries.sql to add DISTINCT before r.parcel_id.
   Undo: Remove the word DISTINCT from the SELECT clause.
2. Commit the change and trigger a rebuild of fct_deliveries for run 2026-12-08T13:00Z onwards.
   Undo: Revert the commit or manually delete the added DISTINCT keyword.
3. Wait for the next scheduled run at 2026-12-08T15:00Z to complete.
   Undo: N/A

### Exact change

```diff
--- a/sql/fct_deliveries.sql
+++ b/sql/fct_deliveries.sql
@@ -1,5 +1,5 @@
 INSERT INTO fct_deliveries (parcel_id, scan_ts, facility_id, region, weight_kg, run_id)
-SELECT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
+SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
 FROM raw_scans r
 JOIN dim_facility f ON f.facility_id = r.facility_id
 WHERE r.run_id = :run_id
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: duplicate_rate is 0.018 at the last reading, usual 0 (0 to 0). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Data integrity is restored for ops_dashboard and eta_model consumers.
- While it is made: The build task will take slightly longer than usual during the affected period.
- If nobody acts: Duplicate rows continue to accumulate, corrupting analytics until the query is fixed.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Slight performance overhead due to DISTINCT sorting. | low | Monitor scan_lag_minutes; it should stay under 35 minutes. |

### How to see that it worked

- Is duplicate_rate back between 0 and 0 for three readings in a row? Now 0.018, which fails, as it should before the fix.

### Rollback

- When: If duplicate_rate spikes again immediately after the rebuild.
- How: Revert to the commit without DISTINCT and manually deduplicate the table if needed.

### Records of the affected period

The next build will overwrite duplicates with distinct rows; no manual cleanup required.

### Also considered

- Manually delete duplicate rows from fct_deliveries. Not chosen: This is temporary; duplicates will reappear on the next run without fixing the query.

### To catch it earlier

Add a pre-commit hook or CI check that runs the SQL against a test dataset to verify row counts match input.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. The SQL query was modified to remove the DISTINCT keyword.
   `-SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id +SELECT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r` [E9]
2. The query now inserts duplicate rows into the fact table.
   `"duplicate_rate is 0.019, allowed range None to 0.01"` [E1]
3. The alert fired because the calculated duplicate rate exceeded the limit.
   `duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0, 2026-12-08T13:00Z = 0.019, 2026-12-08T14:00Z = 0.018` [E3]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 857696f by person-3ea6: Speed up fct_deliveries build [sql/fct_deliveries.sql]
- 2026-12-08T13:00Z duplicate_rate left its usual range: 0.019, was 0 to 0
- 2026-12-08T13:00Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D02 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "duplicate_rate",
  "table": "fct_deliveries",
  "value": 0.019,
  "allowed": [
    null,
    0.01
  ],
  "message": "duplicate_rate is 0.019, allowed range None to 0.01"
}

```

### E3: metric history

```
avg_weight_kg: usual 2.5047 (min 2.2764, max 2.7197 over 24 points); latest 2026-12-08T11:00Z = 2.5504, 2026-12-08T12:00Z = 2.7011, 2026-12-08T13:00Z = 2.4466, 2026-12-08T14:00Z = 2.5259
duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0, 2026-12-08T13:00Z = 0.019, 2026-12-08T14:00Z = 0.018
null_scan_ts_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0
rows_fct: usual 118 (min 105, max 132 over 24 points); latest 2026-12-08T11:00Z = 110, 2026-12-08T12:00Z = 132, 2026-12-08T13:00Z = 105, 2026-12-08T14:00Z = 111
scan_lag_minutes: usual 29.8804 (min 28.2487, max 34.4248 over 24 points); latest 2026-12-08T11:00Z = 28.3176, 2026-12-08T12:00Z = 29.703, 2026-12-08T13:00Z = 31.4868, 2026-12-08T14:00Z = 27.373
```

### E9: show_commit(sha='857696f')

```
commit 857696f
author person-3ea6
date 2026-12-08T12:42:00Z
message Speed up fct_deliveries build

diff --git a/sql/fct_deliveries.sql b/sql/fct_deliveries.sql
index 5bcf855..161eb37 100644
--- a/sql/fct_deliveries.sql
+++ b/sql/fct_deliveries.sql
@@ -1,5 +1,5 @@
 INSERT INTO fct_deliveries (parcel_id, scan_ts, facility_id, region, weight_kg, run_id)
-SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
+SELECT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
 FROM raw_scans r
 JOIN dim_facility f ON f.facility_id = r.facility_id
 WHERE r.run_id = :run_id
```

