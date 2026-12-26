# N01: incident

**Signal:** rows_fct is 0, allowed range 85.4 to 183.0

**Root cause:** Commit b1cdd06 renamed the expected input field from 'facility_id' to 'facility_code' in config/ingest.json, but the source data still provided a column named 'facility_id'.

**Where:** schema_or_contract  
**Path:** config/ingest.json > raw_scans > fct_deliveries > rows_fct  
**Class:** schema_or_contract  
**Severity:** high  
**Confidence:** high (90 of 100)

## Recommendation

**Change repo/config/ingest.json line 6 to map 'facility_id' to 'facility_id'. Update parse.py to handle missing 'facility_code' gracefully.**

Restoring the original mapping allows the ingest task to read the source column 'facility_id' correctly, fixing the zero-row output in build_fct_deliveries.

**Action:** edit_files  
**The agent suggests to:** send back

### Steps for the engineer

1. Edit repo/config/ingest.json line 6 to set value to 'facility_id'.
   Undo: Revert to 'facility_code' if needed.
2. Edit repo/src/parse.py line 14 to fallback to None if 'facility_code' is missing.
   Undo: Remove the fallback logic.
3. Commit changes and trigger a new run for run_2026-12-08_14Z.
   Undo: Rollback commit and re-run previous task.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 121 (108 to 129). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Restores data flow to fct_deliveries and fixes dashboard metrics immediately.
- While it is made: Requires a manual code change and a task replay for the affected period.
- If nobody acts: fct_deliveries remains empty, breaking ETA models and ops dashboards until source changes.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Data loss if source sends 'facility_code' later. | low | Monitor incoming payloads for new field names. |

### How to see that it worked

- Is rows_fct back between 108 and 129 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If new errors appear about missing 'facility_code' column.
- How: Revert edits to config/ingest.json and parse.py; wait for source provider fix.

### Records of the affected period

Replay the affected run (run_2026-12-08_14Z) after applying the fix to regenerate missing rows.

### Also considered

- Wait for source provider to rename their column back. Not chosen: Source timeline is unknown; waiting delays dashboard availability unnecessarily.

### To catch it earlier

Add a schema validation step in ingest task to detect field name mismatches before processing.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: **failed**
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: **failed**

### Open problems

- the changed file is not valid: src/parse.py: SyntaxError: invalid syntax (<unknown>, line 14)

## From cause to alert

1. Commit b1cdd06 changed the field mapping for facility_id to facility_code in config/ingest.json.
   `- "facility_id": "facility_id", + "facility_id": "facility_code"` [E9]
2. The ingest task read the payload but could not find a column named 'facility_code' in the raw data.
   `raw_scans latest: parcel_id=P331577963, scan_ts=2026-12-08T13:36:01Z, facility_id=None, weight_kg=1.47, run_id=run_2026-12-08_14Z` [E6]
3. The build_fct_deliveries task produced zero rows because the required facility_id was missing.
   `run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 16.7 | success | 0` [E10]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit b1cdd06 by person-d922: Align field names with the contract draft [config/ingest.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 108 to 129
- 2026-12-08T13:00Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 15
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/N01 approve --by "your name"`

## Evidence

### E6: sample rows, older and latest

```
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P675120111", "scan_ts": "2026-12-07T23:42:09+05:30", "facility_id": "BOM1", "weight_kg": 4.55}
landing_scans older: run_id=run_2026-12-07_19Z, received_at=2026-12-07T19:00:00Z, payload={"parcel_id": "P541657554", "scan_ts": "2026-12-07T23:38:23+05:30", "facility_id": "BLR1", "weight_kg": 1.28}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P331577963", "scan_ts": "2026-12-08T19:06:01+05:30", "facility_id": "CCU1", "weight_kg": 1.47}
landing_scans latest: run_id=run_2026-12-08_14Z, received_at=2026-12-08T14:00:00Z, payload={"parcel_id": "P538255411", "scan_ts": "2026-12-08T19:28:17+05:30", "facility_id": "MAA3", "weight_kg": 2.49}
raw_scans older: parcel_id=P675120111, scan_ts=2026-12-07T18:12:09Z, facility_id=BOM1, weight_kg=4.55, run_id=run_2026-12-07_19Z
raw_scans older: parcel_id=P541657554, scan_ts=2026-12-07T18:08:23Z, facility_id=BLR1, weight_kg=1.28, run_id=run_2026-12-07_19Z
raw_scans latest: parcel_id=P331577963, scan_ts=2026-12-08T13:36:01Z, facility_id=None, weight_kg=1.47, run_id=run_2026-12-08_14Z
raw_scans latest: parcel_id=P538255411, scan_ts=2026-12-08T13:58:17Z, facility_id=None, weight_kg=2.49, run_id=run_2026-12-08_14Z
fct_deliveries older: parcel_id=P614361570, scan_ts=2026-12-07T18:16:19Z, facility_id=CCU1, region=east, weight_kg=3.93, run_id=run_2026-12-07_19Z
fct_deliveries older: parcel_id=P534848230, scan_ts=2026-12-07T18:24:49Z, facility_id=DEL2, region=north, weight_kg=3.51, run_id=run_2026-12-07_19Z
fct_deliveries latest: parcel_id=P084793758, scan_ts=2026-12-08T11:14:07Z, facility_id=DEL2, region=north, weight_kg=3.42, run_id=run_2026-12-08_12Z
fct_deliveries latest: parcel_id=P172537245, scan_ts=2026-12-08T11:09:35Z, facility_id=DEL2, region=north, weight_kg=4.07, run_id=run_2026-12-08_12Z
task_runs older: run_id=run_2026-12-07_20Z, task=ingest_scans, started_at=2026-12-07T20:00:00Z, seconds=36.9, state=success, rows_out=127
task_runs older: run_id=run_2026-12-07_20Z, task=build_fct_deliveries, started_at=2026-12-07T20:04:00Z, seconds=26.4, state=success, rows_out=122
task_runs latest: run_id=run_2026-12-08_14Z, task=ingest_scans, started_at=2026-12-08T14:00:00Z, seconds=38.1, state=success, rows_out=108
task_runs latest: run_id=run_2026-12-08_14Z, task=build_fct_deliveries, started_at=2026-12-08T14:04:00Z, seconds=16.7, state=success, rows_out=0
```

### E9: show_commit(sha='b1cdd06')

```
commit b1cdd06
author person-d922
date 2026-12-08T12:42:00Z
message Align field names with the contract draft

diff --git a/config/ingest.json b/config/ingest.json
index c89b34a..4c1845a 100644
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -6,7 +6,7 @@
   "fields": {
     "parcel_id": "parcel_id",
     "scan_ts": "scan_ts",
-    "facility_id": "facility_id",
+    "facility_id": "facility_code",
     "weight_kg": "weight_kg"
   }
 }
```

### E10: query(sql="SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs WHERE run_id IN ('run_2026-12-08_14Z', 'run_2026-12-07_19Z') ORDER BY started_at")

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-07_19Z | ingest_scans | 2026-12-07T19:00:00Z | 15.5 | success | 119
run_2026-12-07_19Z | build_fct_deliveries | 2026-12-07T19:04:00Z | 28.9 | success | 115
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 38.1 | success | 108
run_2026-12-08_14Z | build_fct_deliveries | 2026-12-08T14:04:00Z | 16.7 | success | 0
```

