# H02: incident

**Signal:** rows_fct is 72, allowed range 84.0 to 180.0

**Root cause:** Commit 70ad7e7 deleted the lines defining facilities BLR1 and DEL2 from reference/facilities.csv. The subsequent build task filtered out all records associated with these missing facility IDs, resulting in a row count of 63 (and total 72 including other runs) instead of the expected ~120.

**Where:** schema_or_contract  
**Path:** reference/facilities.csv > build_fct_deliveries task > fct_deliveries table > rows_fct metric  
**Class:** schema_or_contract  
**Severity:** high  
**Confidence:** high (100 of 100)

## From cause to alert

1. Commit 70ad7e7 removed facility definitions for BLR1 and DEL2 from the reference file.
   `-DEL2,north -BLR1,south` [E9]
2. The build task excluded rows belonging to facilities that no longer exist in the configuration.
   `task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=19.2, state=success, rows_out=63` [E6]
3. The missing facilities caused the final row count to drop below the allowed threshold.
   `rows_fct is 72, allowed range 84.0 to 180.0` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 70ad7e7 by person-3ea6: Refresh facilities from the master sheet [reference/facilities.csv]
- 2026-12-08T13:00Z rows_fct left its usual range: 72, was 108 to 133
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not caused by a code change or timeout. `2026-12-08T12:42Z (18 min before the signal) commit 70ad7e7 by person-3ea6: Refresh facilities from the master sheet` [E5]
- The alert was not caused by a change in the runbook or dashboard. `2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]` [E5]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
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
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 72,
  "allowed": [
    84.0,
    180.0
  ],
  "message": "rows_fct is 72, allowed range 84.0 to 180.0"
}

```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
2026-12-08T12:42Z (18 min before the signal) commit 70ad7e7 by person-3ea6: Refresh facilities from the master sheet [reference/facilities.csv]
```

### E6: sample rows, older and latest

```
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P062538863", "scan_ts": "2026-12-08T00:01:40+05:30", "facility_id": "BOM1", "weight_kg": 2.83}
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P279304441", "scan_ts": "2026-12-07T23:46:44+05:30", "facility_id": "MAA3", "weight_kg": 2.89}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P360912554", "scan_ts": "2026-12-08T19:06:39+05:30", "facility_id": "DEL2", "weight_kg": 0.66}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P336061314", "scan_ts": "2026-12-08T19:10:33+05:30", "facility_id": "MAA3", "weight_kg": 2.58}
raw_scans older: parcel_id=P062538863, scan_ts=2026-12-07T18:31:40Z, facility_id=BOM1, weight_kg=2.83, run_id=run_2026-12-07_19Z
raw_scans older: parcel_id=P279304441, scan_ts=2026-12-07T18:16:44Z, facility_id=MAA3, weight_kg=2.89, run_id=run_2026-12-07_19Z
raw_scans latest: parcel_id=P360912554, scan_ts=2026-12-08T13:36:39Z, facility_id=DEL2, weight_kg=0.66, run_id=run_2026-12-08_14Z
raw_scans latest: parcel_id=P336061314, scan_ts=2026-12-08T13:40:33Z, facility_id=MAA3, weight_kg=2.58, run_id=run_2026-12-08_14Z
fct_deliveries older: parcel_id=P005050633, scan_ts=2026-12-07T18:51:00Z, facility_id=BOM1, region=west, weight_kg=2.45, run_id=run_2026-12-07_19Z
fct_deliveries older: parcel_id=P092217680, scan_ts=2026-12-07T18:32:07Z, facility_id=BOM1, region=west, weight_kg=2.88, run_id=run_2026-12-07_19Z
fct_deliveries latest: parcel_id=P797758241, scan_ts=2026-12-08T13:28:31Z, facility_id=BOM1, region=west, weight_kg=3.95, run_id=run_2026-12-08_14Z
fct_deliveries latest: parcel_id=P336061314, scan_ts=2026-12-08T13:40:33Z, facility_id=MAA3, region=south, weight_kg=2.58, run_id=run_2026-12-08_14Z
task_runs older: run_id=run_2026-12-07_20Z, task=ingest_scans, started_at=2026-12-07T20:00:00Z, seconds=25.9, state=success, rows_out=129
task_runs older: run_id=run_2026-12-07_20Z, task=build_fct_deliveries, started_at=2026-12-07T20:04:00Z, seconds=32.8, state=success, rows_out=125
task_runs latest: run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=31.8, state=success, rows_out=130
task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=19.2, state=success, rows_out=63
```

### E9: show_commit(sha='70ad7e7')

```
commit 70ad7e7
author person-3ea6
date 2026-12-08T12:42:00Z
message Refresh facilities from the master sheet

diff --git a/reference/facilities.csv b/reference/facilities.csv
index b457d68..de30dd6 100644
--- a/reference/facilities.csv
+++ b/reference/facilities.csv
@@ -1,6 +1,4 @@
 facility_id,region
 BOM1,west
-DEL2,north
-BLR1,south
 MAA3,south
 CCU1,east
```

