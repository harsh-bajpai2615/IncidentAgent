# H04: incident

**Signal:** rows_fct is 0, allowed range 81.2 to 174.0

**Root cause:** A configuration change reduced the API timeout for the ingest task from 60 seconds to 5 seconds. This caused the load job in the asia-south1 region to fail with a DeadlineExceeded error before it could complete.

**Where:** infrastructure_or_config  
**Path:** config/ingest.json > timeout_seconds > ingest_scans task > landing_scans table > fct_deliveries metric  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (95 of 100)

## From cause to alert

1. Commit 2add2f7 reduced the API timeout from 60s to 5s.
   `- "timeout_seconds": 60, + "timeout_seconds": 5,` [E9]
2. The ingest task failed with a DeadlineExceeded error after 5 seconds.
   `2026-12-08T13:00:05Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 5s region=asia-south1` [E4]
3. The ingest task state changed to failed and produced zero rows.
   `STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success` [E4]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "europe-west1", "service": "warehouse", "state": "DEGRADED", "note": "Elevated load job latency in europe-west1 only"}
- 2026-12-08T12:42Z commit 2add2f7 by person-67c9: Fail fast on slow loads [config/ingest.json]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 108 to 127
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert was not a false alarm caused by a monitor change. `monitor: rows_fct, table: fct_deliveries, value: 0` [E1]
- Data quality issues or source errors are not the cause as values were normal before. `no column value stands out in volume, average or empty share` [E7]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 15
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
  "value": 0,
  "allowed": [
    81.2,
    174.0
  ],
  "message": "rows_fct is 0, allowed range 81.2 to 174.0"
}

```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:05Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 5s region=asia-south1
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

### E7: the last 2 hours against the day before, by column value

```
no column value stands out in volume, average or empty share
```

### E9: show_commit(sha='2add2f7')

```
commit 2add2f7
author person-67c9
date 2026-12-08T12:42:00Z
message Fail fast on slow loads

diff --git a/config/ingest.json b/config/ingest.json
index c89b34a..74a59e4 100644
--- a/config/ingest.json
+++ b/config/ingest.json
@@ -1,7 +1,7 @@
 {
   "endpoint": "https://scans.carrier.example/v2/events",
   "page_size": 50,
-  "timeout_seconds": 60,
+  "timeout_seconds": 5,
   "api_token": "[masked-token]",
   "fields": {
     "parcel_id": "parcel_id",
```

