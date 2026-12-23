# D04: inconclusive

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The ingest_scans task in the asia-south1 region exceeded its 60-second time limit and failed before loading data into raw_scans.

**Where:** infrastructure_or_config  
**Path:** ingest_scans_task > landing_scans_table > raw_scans_table > fct_deliveries_table > rows_fct_metric  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** low (40 of 100)

## From cause to alert

1. The ingest_scans task failed due to a timeout in asia-south1.
   `2026-12-08T13:01:00Z ERROR run=run_2026-12-08_13Z load landing_scans DeadlineExceeded after 60s region=asia-south1` [E4]
2. The scheduler recorded the ingest_scans task as failed.
   `2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed` [E4]
3. No rows were loaded into raw_scans, causing the downstream fct_deliveries table to have 0 rows.
   `STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #` [E4]
4. The monitor 'rows_fct' detected the value dropped to 0, triggering alert AL-120813.
   `rows_fct is 0, allowed range 83.3 to 178.5` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "asia-south1", "service": "warehouse", "state": "DEGRADED", "note": "Elevated load job latency, engineers investigating"}
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 105 to 132
- 2026-12-08T13:00Z the alert fired

## Ruled out

- A code change or configuration update caused the failure. `2026-12-08T12:42Z (18 min before the signal) cloud/status.jsonl: {"ts": "2026-12-08T12:42:00Z", "region": "asia-south1", "service": "warehouse", "state": "DEGRA` [E5]
- The alert is a false alarm because the monitor logic changed. `Fix a typo in the runbook` [E8]

## Not seen

- a record of the cause itself: the evidence read so far shows the symptom only

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 0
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
    83.3,
    178.5
  ],
  "message": "rows_fct is 0, allowed range 83.3 to 178.5"
}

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

