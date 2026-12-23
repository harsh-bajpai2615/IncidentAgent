# D02: incident

**Signal:** duplicate_rate is 0.019, allowed range None to 0.01

**Root cause:** The commit 857696f removed the DISTINCT keyword from the INSERT query in sql/fct_deliveries.sql, allowing duplicate rows to be written to the fct_deliveries table.

**Where:** sql_or_transformation  
**Path:** sql/fct_deliveries.sql > fct_deliveries > duplicate_rate  
**Class:** sql_or_transformation  
**Severity:** medium  
**Confidence:** high (95 of 100)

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

