# C01: incident

**Signal:** orders_enriched_rows is 0 for the last hour, usual is about 5000

**Root cause:** Commit a5c1262 changed the BigQuery reservation slot capacity from 200 to 20. This reduction caused the hourly build task to be cancelled due to pending units exceeding the available slots, resulting in zero rows written.

**Where:** infrastructure_or_config  
**Path:** infra/main.tf > google_bigquery_reservation.batch.slot_capacity > task build_orders_enriched > metric orders_enriched_rows  
**Class:** infrastructure_or_config  
**Severity:** high  
**Confidence:** high (88 of 100)

## Recommendation

**Change infra/main.tf line 4 slot_capacity from 20 to 200.**

Restoring 200 slots prevents query cancellation caused by insufficient reservation capacity.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit infra/main.tf, set slot_capacity back to 200, then commit and deploy.
   Undo: Revert the commit or manually change the file back to 20.
2. Wait for the next scheduled run of task_id=build_orders_enriched to complete successfully.
   Undo: N/A

### Exact change

```diff
--- a/infra/main.tf
+++ b/infra/main.tf
@@ -1,7 +1,7 @@
 resource "google_bigquery_reservation" "batch" {
   name          = "orders-batch"
   location      = "asia-south1"
-  slot_capacity = 20
+  slot_capacity = 200
 }
 
 resource "google_compute_router_nat" "egress" {
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: orders_enriched_rows is 0 at the last reading, usual 4929.5 (4633 to 5375). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: The build_orders_enriched task will complete, restoring data flow to delivery_promise_model and finance_report.
- While it is made: A brief window of higher resource consumption while the fix is applied.
- If nobody acts: The hourly build task continues to fail, leaving orders_enriched empty for downstream consumers.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Higher slot usage may increase cost or hit other limits if traffic spikes. | low | Monitor billing and job queue depth during the next hour. |

### How to see that it worked

- Is orders_enriched_rows back between 4633 and 5375 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If slot_capacity=200 causes new errors or exceeds budget limits.
- How: Revert the edit in infra/main.tf to set slot_capacity back to 20.

### Records of the affected period

Replay the affected period (2026-11-18T07:10Z to 09:10Z) by re-running the build task once capacity is restored.

### Also considered

- Increase BigQuery project quota instead of reservation slots. Not chosen: The root cause is the reservation limit itself; increasing the global quota does not fix the reserved capacity constraint.

### To catch it earlier

Add a pre-commit check or CI gate that rejects changes reducing slot_capacity below a threshold.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. Commit a5c1262 reduced BigQuery reservation slot capacity from 200 to 20 slots.
   `- slot_capacity = 200 + slot_capacity = 20` [E8]
2. The query job was cancelled due to insufficient reservation slots after the capacity change.
   `ERROR task_id=build_orders_enriched Query job bqjob_r41 cancelled after 900 s: pending units 5400, reservation orders-batch has 20 slots` [E4]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T06:25Z commit a5c1262 by person-c9b4: Trim batch capacity [infra/main.tf]
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 0, was 4633 to 5375
- 2026-11-18T07:10Z the alert fired

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 13
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 0

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/C01 approve --by "your name"`

## Evidence

### E4: log lines that are new or missing

```
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:17:00Z ERROR task_id=build_orders_enriched Query job bqjob_r41 cancelled after 900 s: pending units 5400, reservation orders-batch has 20 slots
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=build_orders_enriched Query job finished, # rows written to mart.orders_enriched
```

### E8: show_commit(sha='a5c1262')

```
commit a5c1262
author person-c9b4
date 2026-11-18T06:25:00Z
message Trim batch capacity

diff --git a/infra/main.tf b/infra/main.tf
index 25c810b..0bd36a8 100644
--- a/infra/main.tf
+++ b/infra/main.tf
@@ -1,7 +1,7 @@
 resource "google_bigquery_reservation" "batch" {
   name          = "orders-batch"
   location      = "asia-south1"
-  slot_capacity = 200
+  slot_capacity = 20
 }
 
 resource "google_compute_router_nat" "egress" {
```

