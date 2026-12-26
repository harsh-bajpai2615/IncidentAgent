# H03: incident

**Signal:** rows_fct is 64, allowed range 85.4 to 183.0

**Root cause:** The upstream source began sending weight values with commas (e.g., '0,75') instead of dots. The ingestion parser failed to convert these strings to floats, quarantining the records and preventing them from reaching the final table.

**Where:** data_quality  
**Path:** upstream_source > landing_scans > fct_deliveries > rows_fct  
**Class:** data_quality  
**Severity:** high  
**Confidence:** high (100 of 100)

## Recommendation

**Instruct carrier-integrations to send weight_kg as a number with dots (e.g., 0.75) instead of commas.**

The parser fails on commas; fixing the source format allows ingestion and restores rows_fct to ~122.

**Action:** fix_at_source  
**The agent suggests to:** approve

### Steps for the engineer

1. Notify carrier-integrations team at 2026-12-08T14:30Z to fix their payload generator immediately.
   Undo: No undo needed; they must change their system permanently.
2. Wait for the next upstream batch containing 'weight_kg' with dots, expected within 60 minutes.
   Undo: N/A
3. Replay the quarantined records from run_2026-12-08_13Z once valid data arrives.
   Undo: Delete replayed rows if new bad data appears.

### Impact

- Measured: rows_fct is 69 at the last reading, usual 122 (109 to 136). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Restores data flow to ops_dashboard and eta_model; rows_fct returns to normal range.
- While it is made: Temporary delay in metric recovery until upstream fixes their format.
- If nobody acts: rows_fct remains below threshold, causing false alerts for eta_model and ops_dashboard.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| If carrier-integrations sends mixed formats, the parser may still fail on commas. | high | Monitor logs/ingest_scans.log for new ValueError entries. |

### How to see that it worked

- Is rows_fct back between 109 and 136 for three readings in a row? Now 69, which fails, as it should before the fix.

### Rollback

- When: If logs show new ValueError: could not convert string to float after the fix.
- How: Revert to previous upstream configuration or escalate to vendor support.

### Records of the affected period

Replay quarantined records from run_2026-12-08_13Z once valid data is received; avoid double-loading by checking run_id.

### Also considered

- Update the parser to accept both dots and commas. Not chosen: This hides upstream data quality issues and violates the contract requiring standard numbers.

### To catch it earlier

Add a schema validation step in ingest_scans that rejects commas before parsing.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Upstream data contains non-standard decimal separators ('0,75') causing ingestion errors and record quarantine.
   `2026-12-08T13:00:20Z WARN run=run_2026-12-08_13Z quarantined 59 records, last error ValueError: could not convert string to float: '0,75'` [E4]
2. The ingestion failure prevented valid rows from being loaded into the intermediate table.
   `landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P542932451", "scan_ts": "2026-12-08T18:46:21+05:30", "` [E6]
3. The missing rows in the intermediate table caused the final aggregation metric to drop below the allowed threshold.
   `rows_fct: usual 122 (min 109, max 136 over 24 points); latest 2026-12-08T11:00Z = 124, 2026-12-08T12:00Z = 114, 2026-12-08T13:00Z = 64` [E3]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z rows_fct left its usual range: 64, was 109 to 136
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not caused by a recent code change or configuration update. `2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]` [E5]
- The alert was not caused by a recent dashboard or documentation change. `diff --git a/docs/runbook.md b/docs/runbook.md index 5133ebd..1fc77b7 100644 --- a/docs/runbook.md +++ b/docs/runbook.md @@ -1 +1 @@ -revision 6 +revision 31` [E8]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/H03 approve --by "your name"`

## Evidence

### E3: metric history

```
avg_weight_kg: usual 2.49045 (min 2.2993, max 2.6317 over 24 points); latest 2026-12-08T11:00Z = 2.3759, 2026-12-08T12:00Z = 2.3736, 2026-12-08T13:00Z = 2.5555, 2026-12-08T14:00Z = 2.5778
duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0
null_scan_ts_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0
rows_fct: usual 122 (min 109, max 136 over 24 points); latest 2026-12-08T11:00Z = 124, 2026-12-08T12:00Z = 114, 2026-12-08T13:00Z = 64, 2026-12-08T14:00Z = 69
scan_lag_minutes: usual 30.7376 (min 27.3987, max 33.2751 over 24 points); latest 2026-12-08T11:00Z = 28.3897, 2026-12-08T12:00Z = 31.5276, 2026-12-08T13:00Z = 36.5732, 2026-12-08T14:00Z = 32.6744
```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:20Z WARN run=run_2026-12-08_13Z quarantined 59 records, last error ValueError: could not convert string to float: '0,75'
```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
```

### E6: sample rows, older and latest

```
landing_scans older: run_id=run_2026-12-07_20Z, received_at=2026-12-07T20:00:00Z, payload={"parcel_id": "P670729149", "scan_ts": "2026-12-08T00:52:25+05:30", "facility_id": "BOM1", "weight_kg": 1.79}
landing_scans older: run_id=run_2026-12-07_20Z, received_at=2026-12-07T20:00:00Z, payload={"parcel_id": "P403377934", "scan_ts": "2026-12-08T00:45:38+05:30", "facility_id": "BLR1", "weight_kg": 2.39}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P542932451", "scan_ts": "2026-12-08T18:46:21+05:30", "facility_id": "DEL2", "weight_kg": "2,81"}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P082465007", "scan_ts": "2026-12-08T18:35:55+05:30", "facility_id": "BOM1", "weight_kg": "3,23"}
raw_scans older: parcel_id=P785924881, scan_ts=2026-12-07T18:06:08Z, facility_id=DEL2, weight_kg=3.69, run_id=run_2026-12-07_19Z
raw_scans older: parcel_id=P739588376, scan_ts=2026-12-07T18:46:08Z, facility_id=BOM1, weight_kg=1.71, run_id=run_2026-12-07_19Z
raw_scans latest: parcel_id=P515082877, scan_ts=2026-12-08T13:22:25Z, facility_id=BLR1, weight_kg=2.43, run_id=run_2026-12-08_14Z
raw_scans latest: parcel_id=P078250295, scan_ts=2026-12-08T13:14:04Z, facility_id=BLR1, weight_kg=2.49, run_id=run_2026-12-08_14Z
fct_deliveries older: parcel_id=P699463643, scan_ts=2026-12-07T18:24:15Z, facility_id=MAA3, region=south, weight_kg=2.84, run_id=run_2026-12-07_19Z
fct_deliveries older: parcel_id=P187368193, scan_ts=2026-12-07T18:37:20Z, facility_id=CCU1, region=east, weight_kg=3.68, run_id=run_2026-12-07_19Z
fct_deliveries latest: parcel_id=P515082877, scan_ts=2026-12-08T13:22:25Z, facility_id=BLR1, region=south, weight_kg=2.43, run_id=run_2026-12-08_14Z
fct_deliveries latest: parcel_id=P078250295, scan_ts=2026-12-08T13:14:04Z, facility_id=BLR1, region=south, weight_kg=2.49, run_id=run_2026-12-08_14Z
task_runs older: run_id=run_2026-12-07_20Z, task=ingest_scans, started_at=2026-12-07T20:00:00Z, seconds=35.5, state=success, rows_out=127
task_runs older: run_id=run_2026-12-07_20Z, task=build_fct_deliveries, started_at=2026-12-07T20:04:00Z, seconds=34.5, state=success, rows_out=125
task_runs latest: run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=25.1, state=success, rows_out=73
task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=20.8, state=success, rows_out=69
```

### E8: show_commit(sha='8b361dd')

```
commit 8b361dd
author person-6722
date 2026-12-08T07:35:00Z
message Fix a typo in the runbook

diff --git a/docs/runbook.md b/docs/runbook.md
index 5133ebd..1fc77b7 100644
--- a/docs/runbook.md
+++ b/docs/runbook.md
@@ -1 +1 @@
-revision 6
+revision 31
```

