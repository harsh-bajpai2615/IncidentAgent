# H01: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The ingest_scans task failed because the external API returned a 401 error with the message 'token_expired', cutting off data ingestion at 2026-12-08T13:00.

**Where:** auth_or_connectivity  
**Path:** ingest_scans task > external API (GET /v2/events) > raw_scans table > fct_deliveries table > rows_fct metric  
**Class:** auth_or_connectivity  
**Severity:** high  
**Confidence:** high (95 of 100)

## From cause to alert

1. The ingest_scans task failed due to an expired authentication token (401 error) at 2026-12-08T13:00:
   `NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:01Z ERROR run=run_2026-12-08_13Z GET /v2/events 401 token_expired authorization='Bearer [` [E4]
2. The ingest_scans task failed because of the error.
   `NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed` [E4]
3. The failed ingest task prevented data from being loaded into raw_scans.
   `STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #` [E4]
4. The missing data caused the fct_deliveries table to have zero rows.
   `rows_fct: usual 118 (min 104, max 130 over 24 points); latest 2026-12-08T11:00Z = 121, 2026-12-08T12:00Z = 130, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0` [E3]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T13:00Z rows_fct left its usual range: 0, was 104 to 130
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

### E3: metric history

```
avg_weight_kg: usual 2.48115 (min 2.2529, max 2.7018 over 24 points); latest 2026-12-08T09:00Z = 2.3955, 2026-12-08T10:00Z = 2.4256, 2026-12-08T11:00Z = 2.4221, 2026-12-08T12:00Z = 2.6375
duplicate_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T09:00Z = 0, 2026-12-08T10:00Z = 0, 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0
null_scan_ts_rate: usual 0 (min 0, max 0 over 24 points); latest 2026-12-08T09:00Z = 0, 2026-12-08T10:00Z = 0, 2026-12-08T11:00Z = 0, 2026-12-08T12:00Z = 0
rows_fct: usual 118 (min 104, max 130 over 24 points); latest 2026-12-08T11:00Z = 121, 2026-12-08T12:00Z = 130, 2026-12-08T13:00Z = 0, 2026-12-08T14:00Z = 0
scan_lag_minutes: usual 30.5268 (min 26.9223, max 33.8008 over 24 points); latest 2026-12-08T09:00Z = 30.6124, 2026-12-08T10:00Z = 31.7889, 2026-12-08T11:00Z = 30.4503, 2026-12-08T12:00Z = 28.0445
```

### E4: log lines that are new or missing

```
NEW since the signal, 2 times, logs/ingest_scans.log: 2026-12-08T13:00:01Z ERROR run=run_2026-12-08_13Z GET /v2/events 401 token_expired authorization='Bearer [masked-token]'
NEW since the signal, 2 times, logs/scheduler.log: 2026-12-08T13:00:00Z ERROR run=run_2026-12-08_13Z task=ingest_scans state=failed
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# fetched # records in # calls
STOPPED since the signal, was 24 times, logs/ingest_scans.log: INFO run=# loaded # rows into raw_scans in #
STOPPED since the signal, was 24 times, logs/scheduler.log: INFO run=# task=ingest_scans state=success
```

