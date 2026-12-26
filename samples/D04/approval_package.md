# D04: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The warehouse service in the asia-south1 region entered a DEGRADED state with elevated load latency at 12:42 UTC, which caused subsequent ingestion tasks to time out.

**Where:** infrastructure_or_config  
**Path:** warehouse_service > ingest_scans_task > raw_scans_table > fct_deliveries_table > rows_fct_metric  
**Class:** cloud_service  
**Severity:** high  
**Confidence:** high (100 of 100)

## Recommendation

**Wait for the asia-south1 warehouse service to recover from DEGRADED state before replaying.**

The root cause is external cloud latency, not a code or config error. Changing settings would be unnecessary and risky.

**Action:** wait_for_provider  
**The agent suggests to:** approve

### Steps for the engineer

1. Monitor the cloud status feed for asia-south1 warehouse recovery.
   Undo: None required while waiting.
2. Once healthy, replay the failed run_2026-12-08_13Z task to reload rows into fct_deliveries.
   Undo: If replay fails, re-run the ingest_scans task manually after confirming warehouse health.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 118 (105 to 132). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Restores data flow to eta_model and ops_dashboard once the external outage ends.
- While it is made: None; we only wait and then manually trigger a safe replay.
- If nobody acts: The alert persists until the warehouse service recovers naturally or is manually restarted by the provider.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Replaying while the service is still slow may cause another timeout. | high | Check cloud/status.jsonl for state=HEALTHY before replaying. |

### How to see that it worked

- Is rows_fct back between 105 and 132 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If rows_fct drops again immediately after replay, the warehouse may still be unstable.
- How: Wait longer for the provider to confirm stability before another replay attempt.

### Records of the affected period

Replay the failed run_2026-12-08_13Z task; avoid double-loading by checking task_runs.state before re-running.

### Also considered

- Increase memory_mb or deadline in config/resources.json and config/schedule.json Not chosen: The root cause is external latency, not resource exhaustion. Increasing limits would not prevent timeouts during an outage.

### To catch it earlier

Add a circuit breaker in ingest_scans that skips execution if cloud/status.jsonl shows DEGRADED for asia-south1.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. The warehouse service in asia-south1 entered a DEGRADED state due to elevated load.
   `2026-12-08T12:42Z (18 min before the signal) cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "asia-south1", "service": "warehouse", "state": "DEGRA` [E5]
2. The degraded state caused the ingest_scans task to exceed its 60s deadline.
   `NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:01:00Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 60s region=as` [E4]
3. The failed ingest task resulted in zero rows being loaded into raw_scans and subsequently fct_deliveries.
   `STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #` [E4]
4. The monitor detected that rows_fct dropped to 0, triggering alert AL-120813.
   `rows_fct is 0, allowed range 83.3 to 178.5` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "asia-south1", "service": "warehouse", "state": "DEGRADED", "note": "Elevated load job latency, engineers investigating"}
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 105 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- A code change or configuration update caused the failure. `Fix a typo in the runbook` [E8]
- The alert is a false alarm because data quality metrics were normal before the crash. `duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T09:00Z = 0, 2026-12-08T10:00Z = 0, 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0` [E3]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D04 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "rows_fct",
  "table": "fct_deliveries",
  "value": 0,
  "allowed": [
    83.3,
    178.5
  ],
  "message": "rows_fct is 0, allowed range 83.3 to 178.5"
}

```

### E3: metric history

```
avg_weight_kg: usual 2.5047 (min 2.2764, max 2.7197 over 24 points); latest 2026-12-08T09:00Z = 2.4957, 2026-12-08T10:00Z = 2.4973, 2026-12-08T11:00Z = 2.5504, 2026-12-08T12:00Z = 2.7011
duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T09:00Z = 0, 2026-12-08T10:00Z = 0, 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0
null_scan_ts_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T09:00Z = 0, 2026-12-08T10:00Z = 0, 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0
rows_fct: usual 118 (min 105, max 132 over 24 points); latest 2026-12-08T11:00Z = 110, 2026-12-08T12:00Z = 132, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0
scan_lag_minutes: usual 29.8804 (min 28.2487, max 34.4248 over 24 points); latest 2026-12-08T09:00Z = 29.3587, 2026-12-08T10:00Z = 34.4248, 2026-12-08T11:00Z = 28.3176, 2026-12-08T12:00Z = 29.703
```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:01:00Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 60s region=asia-south1
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
2026-12-08T12:42Z (18 min before the signal) cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "asia-south1", "service": "warehouse", "state": "DEGRADED", "note": "Elevated load job latency, engineers investigating"}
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

