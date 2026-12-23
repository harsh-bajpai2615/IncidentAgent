# D03: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The IAM policy for loader@parcel-lake was updated at 12:42Z to revoke the warehouse.dataEditor permission. This caused the ingest task to fail with a 403 Access Denied error starting at 13:00Z, stopping data loading into raw_scans and subsequently fct_deliveries.

**Where:** auth_or_connectivity  
**Path:** iam_policy > loader@parcel-lake > ingest_scans task > landing_scans table > raw_scans table (implied stoppage of flow to fct_deliveries)  
**Class:** auth_or_connectivity  
**Severity:** high  
**Confidence:** high (95 of 100)

## From cause to alert

1. IAM policy change revoked warehouse.dataEditor on loader@parcel-lake
   `cloud/audit.jsonl: {"ts": "2026-12-08T12:42:00Z", "actor": "terraform-prod", "method": "SetIamPolicy", "resource": "loader@parcel-lake", "detail": "revoke wareh` [E5]
2. Loader lost permission to update data, causing ingest failure
   `logs/ingest_scans.log: 2026-12-08T13:00:10Z ERROR run=run_2026-12-08_13Z load landing_scans 403 Access Denied: loader@parcel-lake lacks warehouse.tables.update` [E4]
3. Ingest task failed, stopping data flow to fct_deliveries
   `logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed` [E4]
4. Rows in fct_deliveries dropped to zero, triggering alert
   `message: "rows_fct is 0, allowed range 83.3 to 178.5"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z cloud/audit.jsonl: {"ts": "2026-12-08T12:42:00Z", "actor": "terraform-prod", "method": "SetIamPolicy", "resource": "loader@parcel-lake", "detail": "revoke warehouse.dataEditor (quarterly access review
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 105 to 132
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
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:10Z ERROR run=run_2026-12-08_13Z load landing_scans 403 Access Denied: loader@parcel-lake lacks warehouse.tables.updateData on dataset parcel_lake
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

### E5: changes and notices near the signal

```
2026-12-07T06:35Z (1825 min before the signal) commit a87d165 by person-6722: Update on-call rota in the runbook [docs/runbook.md]
2026-12-07T21:35Z (925 min before the signal) commit d3b2f2c by person-d922: Change colour of the ops dashboard header [dashboards/ops.json]
2026-12-08T07:35Z (325 min before the signal) commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
2026-12-08T12:42Z (18 min before the signal) cloud/audit.jsonl: {"ts": "2026-12-08T12:42:00Z", "actor": "terraform-prod", "method": "SetIamPolicy", "resource": "loader@parcel-lake", "detail": "revoke warehouse.dataEditor (quarterly access review)"}
```

