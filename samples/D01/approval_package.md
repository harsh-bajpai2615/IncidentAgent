# D01: incident

**Signal:** null_scan_ts_rate is 1.0, allowed range None to 0.05

**Root cause:** The upstream data source changed its payload schema, replacing the 'scan_ts' field with 'scanned_at'. This caused the ingestion pipeline to load records with a null 'scan_ts' value into the warehouse.

**Where:** schema_or_contract  
**Path:** landing_scans.payload.scanned_at > raw_scans.scan_ts > fct_deliveries.scan_ts > null_scan_ts_rate  
**Class:** schema_or_contract  
**Severity:** medium  
**Confidence:** high (100 of 100)

## From cause to alert

1. The upstream source stopped populating the scan_ts field and started using scanned_at instead.
   `landing_scans.payload: field scan_ts is in 0% of the records of the last 2 hours, 100% in the day before` [E7]
2. The ingestion task loaded these records into raw_scans with a null scan_ts value.
   `raw_scans latest: parcel_id=P535722995, scan_ts=None, facility_id=BLR1, weight_kg=4.35, run_id=run_2026-12-08_14Z` [E6]
3. The build task propagated the null value to fct_deliveries.
   `fct_deliveries latest: parcel_id=P535722995, scan_ts=None, facility_id=BLR1, region=south, weight_kg=4.35, run_id=run_2026-12-08_14Z` [E6]
4. The monitor detected the 100% null rate and fired an alert.
   `null_scan_ts_rate is 1.0, allowed range None to 0.05` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z null_scan_ts_rate left its usual range: 1, was 0 to 0
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The ingestion or build tasks failed or timed out. `run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=23.9, state=success, rows_out=111` [E6]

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
  "monitor": "null_scan_ts_rate",
  "table": "fct_deliveries",
  "value": 1.0,
  "allowed": [
    null,
    0.05
  ],
  "message": "null_scan_ts_rate is 1.0, allowed range None to 0.05"
}

```

### E6: sample rows, older and latest

```
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P503947339", "scan_ts": "2026-12-08T00:27:30+05:30", "facility_id": "BLR1", "weight_kg": 1.77}
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P490986493", "scan_ts": "2026-12-08T00:00:29+05:30", "facility_id": "DEL2", "weight_kg": 4.48}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P535722995", "scanned_at": "2026-12-08T18:54:05+05:30", "facility_id": "BLR1", "weight_kg": 4.35}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P844086938", "scanned_at": "2026-12-08T18:33:30+05:30", "facility_id": "BLR1", "weight_kg": 1.58}
raw_scans older: parcel_id=P503947339, scan_ts=2026-12-07T18:57:30Z, facility_id=BLR1, weight_kg=1.77, run_id=run_2026-12-07_19Z
raw_scans older: parcel_id=P490986493, scan_ts=2026-12-07T18:30:29Z, facility_id=DEL2, weight_kg=4.48, run_id=run_2026-12-07_19Z
raw_scans latest: parcel_id=P535722995, scan_ts=None, facility_id=BLR1, weight_kg=4.35, run_id=run_2026-12-08_14Z
raw_scans latest: parcel_id=P844086938, scan_ts=None, facility_id=BLR1, weight_kg=1.58, run_id=run_2026-12-08_14Z
fct_deliveries older: parcel_id=P300846799, scan_ts=2026-12-07T18:03:10Z, facility_id=CCU1, region=east, weight_kg=2.84, run_id=run_2026-12-07_19Z
fct_deliveries older: parcel_id=P313640280, scan_ts=2026-12-07T18:19:48Z, facility_id=BLR1, region=south, weight_kg=3.84, run_id=run_2026-12-07_19Z
fct_deliveries latest: parcel_id=P535722995, scan_ts=None, facility_id=BLR1, region=south, weight_kg=4.35, run_id=run_2026-12-08_14Z
fct_deliveries latest: parcel_id=P844086938, scan_ts=None, facility_id=BLR1, region=south, weight_kg=1.58, run_id=run_2026-12-08_14Z
task_runs older: run_id=run_2026-12-07_20Z, task=ingest_scans, started_at=2026-12-07T20:00:00Z, seconds=12.4, state=success, rows_out=114
task_runs older: run_id=run_2026-12-07_20Z, task=build_fct_deliveries, started_at=2026-12-07T20:04:00Z, seconds=14.6, state=success, rows_out=113
task_runs latest: run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=23.9, state=success, rows_out=111
task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=22.6, state=success, rows_out=109
```

### E7: the last 2 hours against the day before, by column value

```
landing_scans.payload: field scan_ts is in 0% of the records of the last 2 hours, 100% in the day before
landing_scans.payload: field scanned_at is in 100% of the records of the last 2 hours, 0% in the day before
raw_scans.scan_ts: empty in 46% of the last 2 hours, 0% in the day before
fct_deliveries.scan_ts: empty in 47% of the last 2 hours, 0% in the day before
```

