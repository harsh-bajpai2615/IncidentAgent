# K03: incident

**Signal:** orders_enriched_rows is 0 for the last hour, usual is about 5000

**Root cause:** Secret version courier-api/versions/7 was disabled at 06:35Z. The extraction task failed immediately after because it required this specific secret version, which caused the downstream build to write zero rows.

**Where:** auth_or_connectivity  
**Path:** secret manager > extract_shipments task > build_orders_enriched task > orders_enriched metric  
**Class:** auth_or_connectivity  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Re-enable secret version courier-api/versions/7 in projects/orders-prod/secrets/courier-api.**

The extraction task failed because it required this specific disabled secret version. Re-enabling it restores connectivity.

**Action:** renew_credential  
**The agent suggests to:** approve

### Steps for the engineer

1. Call the secret manager API to enable version 7 of courier-api in projects/orders-prod/secrets/courier-api.
   Undo: Call the same API with 'disable' if re-enabled by mistake.
2. Wait for the next scheduled run of task_id=extract_shipments at 07:10Z or trigger it manually.
   Undo: N/A
3. Verify mart.orders_enriched rows return to ~4884 by querying max(rows) in the last hour.
   Undo: N/A

### Impact

- Measured: orders_enriched_rows is 0 at the last reading, usual 4884 (4611 to 5378). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: Restores data flow to mart.orders_enriched, fixing delivery_promise_model and finance_report.
- While it is made: None; this is a configuration change outside the code repository.
- If nobody acts: The extraction task will continue failing, leaving mart.orders_enriched empty and breaking downstream reports.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Enabling an old secret version might reintroduce a vulnerability if version 7 was disabled for security reasons. | low | Confirm with the owner of courier-api that version 7 is safe to use before enabling. |

### How to see that it worked

- Is orders_enriched_rows back between 4611 and 5378 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If the extraction task fails again immediately after enabling version 7.
- How: Disable version 7 again via secretmanager.versions.disable and investigate why it was re-enabled.

### Records of the affected period

Replay the affected period (2026-11-18T07:10Z to 09:10Z) by re-running task_id=extract_shipments once access is restored.

### Also considered

- Create a new secret version and update the task to use it. Not chosen: This takes longer than re-enabling the existing required version; unnecessary if version 7 is safe.

### To catch it earlier

Add an alert on secret version state changes in projects/orders-prod/secrets/courier-api.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: not needed
- rollback restores every byte: not needed
- changed files are still valid: not needed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Secret version courier-api/versions/7 was disabled at 06:35Z.
   `2026-11-18T06:35Z (35 min before the signal) observability/audit.ndjson: {"timestamp": "2026-11-18T06:35:00Z", "methodName": "secretmanager.versions.disable", "` [E5]
2. The extraction task failed because the disabled secret version was required.
   `NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:01:00Z ERROR task_id=extract_shipments FAILED_PRECONDITION: secret version courier` [E4]
3. The build task could not run because the extraction failed, resulting in zero rows.
   `orders_enriched_rows: usual 4884 (min 4611, max 5378 over 24 points); latest 2026-11-18T06:10Z = 5227, 2026-11-18T07:10Z = 0, 2026-11-18T08:10Z = 0` [E3]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T06:35Z observability/audit.ndjson: {"timestamp": "2026-11-18T06:35:00Z", "methodName": "secretmanager.versions.disable", "principalEmail": "[masked-email]", "resourceName": "projects/orders-prod/sec
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 0, was 4611 to 5378
- 2026-11-18T07:10Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/K03 approve --by "your name"`

## Evidence

### E3: metric history

```
orders_enriched_rows: usual 4884 (min 4611, max 5378 over 24 points); latest 2026-11-18T06:10Z = 5227, 2026-11-18T07:10Z = 0, 2026-11-18T08:10Z = 0, 2026-11-18T09:10Z = 0
```

### E4: log lines that are new or missing

```
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:01:00Z ERROR task_id=extract_shipments FAILED_PRECONDITION: secret version courier-api/versions/7 is in DISABLED state
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=extract_shipments Fetched # shipments in # requests
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=build_orders_enriched Query job finished, # rows written to mart.orders_enriched
```

### E5: changes and notices near the signal

```
2026-11-17T22:00Z (550 min before the signal) commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
2026-11-18T06:35Z (35 min before the signal) observability/audit.ndjson: {"timestamp": "2026-11-18T06:35:00Z", "methodName": "secretmanager.versions.disable", "principalEmail": "[masked-email]", "resourceName": "projects/orders-prod/secrets/courier-api/versions/7", "detail": "version 7 disabled, no newer version exists"}
```

