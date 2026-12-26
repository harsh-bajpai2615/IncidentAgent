# H01: incident

**Signal:** rows_fct is 0, allowed range 83.3 to 178.5

**Root cause:** The ingest_scans task failed because the external API returned a 401 error with the message 'token_expired', cutting off data ingestion at 2026-12-08T13:00.

**Where:** auth_or_connectivity  
**Path:** ingest_scans task > external API (GET /v2/events) > raw_scans table > fct_deliveries table > rows_fct metric  
**Class:** auth_or_connectivity  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Issue a new authentication token for the ingest_scans task and store it where the code reads it.**

The root cause is an expired token causing a 401 error. A new token restores API access, allowing data ingestion to resume.

**Action:** renew_credential  
**The agent suggests to:** approve

### Steps for the engineer

1. Generate a fresh bearer token for the external API and update the configuration or environment variable used by ingest_scans.
   Undo: Revoke the new token if it is compromised; restore the old token only if the expiration was temporary.
2. Trigger a manual run of the ingest_scans task to fetch data from 2026-12-08T13:00Z onwards.
   Undo: Cancel the manual run if the new token fails validation immediately.
3. Verify that rows_fct returns a value greater than 0 for the current hour in the metrics table.
   Undo: If rows_fct remains 0, investigate network connectivity or API rate limits before retrying.

### Impact

- Measured: rows_fct is 0 at the last reading, usual 118 (104 to 130). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Data ingestion resumes, restoring data flow to fct_deliveries, eta_model, and ops_dashboard.
- While it is made: A brief pause while the new token is issued and the task is re-triggered.
- If nobody acts: The ingest_scans task will continue to fail with a 401 error, leaving fct_deliveries empty.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| The new token might have a shorter expiration time than the previous one. | low | Monitor logs/ingest_scans.log for any new 401 errors within the next hour. |

### How to see that it worked

- Is rows_fct back between 104 and 130 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: The new token is rejected by the API with a 401 error.
- How: Revert to the previous token if it was stored in a version-controlled config file, or contact the security team for a fresh rotation.

### Records of the affected period

Replay the ingestion task for the affected period (2026-12-08T13:00Z onwards) using the new token. No data rebuild is needed as raw_scans will be populated correctly on retry.

### Also considered

- Wait for the token to auto-renew if supported by the provider. Not chosen: The evidence shows the task has already failed and stopped; waiting will result in further data loss until the next scheduled run.

### To catch it earlier

Configure the ingest_scans task to automatically refresh the authentication token before expiration.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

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

`python3 -m agent.gate results/H01 approve --by "your name"`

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

