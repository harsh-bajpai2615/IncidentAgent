# D06: incident

**Signal:** rows_fct is 49, allowed range 83.3 to 178.5

**Root cause:** Commit 212963b changed the configuration to use a page size of 5 instead of 50 for the scan API. This caused the ingest job to hit rate limits (429 errors) and stop fetching records early, leaving the downstream build task with only 50 rows instead of the usual ~120.

**Where:** infrastructure_or_config  
**Path:** config/ingest.json > task:ingest_scans > table:raw_scans > task:build_fct_deliveries > metric:rows_fct  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (100 of 100)

## Recommendation

**Change config/ingest.json page_size from 5 to 50.**

Restoring the original page size reduces API calls, preventing rate limit hits and ensuring full data ingestion.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit config/ingest.json to set page_size back to 50.
   Undo: Revert the edit or re-apply the commit that changed it.
2. Restart the ingest_scans task for run_2026-12-08_13Z.
   Undo: Stop and restart the task again if needed.
3. Wait for the next scheduled run at 14:00 to complete normally.
   Undo: N/A

### Exact change

```diff
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -2,3 +2,3 @@
   "endpoint": "https://scans.carrier.example/v2/events",
-  "page_size": 5,
+  "page_size": 50,
   "timeout_seconds": 60,
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: rows_fct is 48 at the last reading, usual 118 (105 to 132). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: The ingest job will fetch all records, restoring row counts to normal levels (~120).
- While it is made: A brief restart of the ingest task is required.
- If nobody acts: The downstream build tasks will continue to receive insufficient data, affecting ops_dashboard and eta_model.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Increased API calls might temporarily raise latency. | low | Monitor logs for new 429 errors after the change. |

### How to see that it worked

- Is rows_fct back between 105 and 132 for three readings in a row? Now 48, which fails, as it should before the fix.

### Rollback

- When: If new 429 errors appear in logs/ingest_scans.log after the change.
- How: Revert the edit to config/ingest.json and restart the task.

### Records of the affected period

Replay the affected period (13:00-14:00) by re-running the ingest_scans task for run_2026-12-08_13Z.

### Also considered

- Increase API rate limit quota. Not chosen: The root cause is our configuration using too small a page size, not the provider's limits. Fixing config is smaller and safer.

### To catch it earlier

Add a pre-commit check to ensure page_size does not drop below 50.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Commit 212963b reduced the API page size from 50 to 5.
   `- "page_size": 50, + "page_size": 5,` [E9]
2. The ingest job hit rate limits because it made many more calls with the smaller page size.
   `2026-12-08T13:00:11Z WARN run=run_2026-12-08_13Z GET /v2/events page=11 429 Too Many Requests limit=10/run retry-after=3600` [E4]
3. The ingest job stopped fetching new records after exhausting retries, leaving the downstream build task with insufficient data.
   `2026-12-08T13:00:16Z WARN run=run_2026-12-08_13Z retries exhausted, continuing with 50 records` [E4]
4. The build task processed only the limited available data, resulting in a row count below the allowed threshold.
   `run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 11.9 | success | 50` [E11]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit 212963b by person-3ea6: Use smaller pages when reading the scan API [config/ingest.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 49, was 105 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not caused by a change in the runbook or dashboard. `2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook` [E5]
- The alert was not caused by a change to the dashboard header. `2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json` [E5]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D06 approve --by "your name"`

## Evidence

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:11Z WARN run=run_2026-12-08_13Z GET /v2/events page=11 429 Too Many Requests limit=10/run retry-after=3600
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:16Z WARN run=run_2026-12-08_13Z retries exhausted, continuing with 50 records
```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
2026-12-08T12:42Z (18 min before the signal) commit 212963b by person-3ea6: Use smaller pages when reading the scan API [config/ingest.json]
```

### E9: show_commit(sha='212963b')

```
commit 212963b
author person-3ea6
date 2026-12-08T12:42:00Z
message Use smaller pages when reading the scan API

diff --git a/config/ingest.json b/config/ingest.json
index c89b34a..720d0f6 100644
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -1,6 +1,6 @@
 {
   "endpoint": "https://scans.carrier.example/v2/events",
-  "page_size": 50,
+  "page_size": 5,
   "timeout_seconds": 60,
   "api_token": "[masked-token]",
   "fields": {
```

### E11: query(sql="SELECT run_id, task, started_at, seconds, state, rows_out FROM task_runs WHERE run_id LIKE 'run_2026-12-08%' ORDER BY started_at;")

```
run_id | task | started_at | seconds | state | rows_out
run_2026-12-08_00Z | ingest_scans | 2026-12-08T00:00:00Z | 9.9 | success | 126
run_2026-12-08_00Z | build_fct_deliveries | 2026-12-08T00:04:00Z | 21.2 | success | 121
run_2026-12-08_01Z | ingest_scans | 2026-12-08T01:00:00Z | 32.8 | success | 122
run_2026-12-08_01Z | build_fct_deliveries | 2026-12-08T01:04:00Z | 38.4 | success | 119
run_2026-12-08_02Z | ingest_scans | 2026-12-08T02:00:00Z | 32.3 | success | 129
run_2026-12-08_02Z | build_fct_deliveries | 2026-12-08T02:04:00Z | 27.5 | success | 123
run_2026-12-08_03Z | ingest_scans | 2026-12-08T03:00:00Z | 27.4 | success | 129
run_2026-12-08_03Z | build_fct_deliveries | 2026-12-08T03:04:00Z | 13.6 | success | 127
run_2026-12-08_04Z | ingest_scans | 2026-12-08T04:00:00Z | 38.6 | success | 120
run_2026-12-08_04Z | build_fct_deliveries | 2026-12-08T04:04:00Z | 13.6 | success | 116
run_2026-12-08_05Z | ingest_scans | 2026-12-08T05:00:00Z | 38.9 | success | 124
run_2026-12-08_05Z | build_fct_deliveries | 2026-12-08T05:04:00Z | 27.5 | success | 122
run_2026-12-08_06Z | ingest_scans | 2026-12-08T06:00:00Z | 22.6 | success | 120
run_2026-12-08_06Z | build_fct_deliveries | 2026-12-08T06:04:00Z | 13.9 | success | 117
run_2026-12-08_07Z | ingest_scans | 2026-12-08T07:00:00Z | 31.5 | success | 125
run_2026-12-08_07Z | build_fct_deliveries | 2026-12-08T07:04:00Z | 34.0 | success | 122
run_2026-12-08_08Z | ingest_scans | 2026-12-08T08:00:00Z | 11.7 | success | 123
run_2026-12-08_08Z | build_fct_deliveries | 2026-12-08T08:04:00Z | 10.2 | success | 117
run_2026-12-08_09Z | ingest_scans | 2026-12-08T09:00:00Z | 39.6 | success | 106
run_2026-12-08_09Z | build_fct_deliveries | 2026-12-08T09:04:00Z | 11.6 | success | 105
run_2026-12-08_10Z | ingest_scans | 2026-12-08T10:00:00Z | 37.3 | success | 115
run_2026-12-08_10Z | build_fct_deliveries | 2026-12-08T10:04:00Z | 32.6 | success | 109
run_2026-12-08_11Z | ingest_scans | 2026-12-08T11:00:00Z | 38.5 | success | 112
run_2026-12-08_11Z | build_fct_deliveries | 2026-12-08T11:04:00Z | 35.0 | success | 110
run_2026-12-08_12Z | ingest_scans | 2026-12-08T12:00:00Z | 34.1 | success | 137
run_2026-12-08_12Z | build_fct_deliveries | 2026-12-08T12:04:00Z | 33.7 | success | 132
run_2026-12-08_13Z | ingest_scans | 2026-12-08T13:00:00Z | 11.9 | success | 50
run_2026-12-08_13Z | build_fct_deliveries | 2026-12-08T13:04:00Z | 27.5 | success | 49
run_2026-12-08_14Z | ingest_scans | 2026-12-08T14:00:00Z | 23.9 | success | 50
run_2026-12-08_1
[cut, 70 more characters]
```

