# K01: incident

**Signal:** orders_enriched_rows is 0 for the last hour, usual is about 5000

**Root cause:** The dependency upgrade to pandas 2.2.3 removed the deprecated DataFrame.append method. The existing code in orders_hourly.py relied on this method, causing an AttributeError that halted the data pipeline and prevented rows from being written.

**Where:** framework_or_code  
**Path:** requirements.txt > orders_hourly.py > extract_shipments task > orders_enriched table  
**Class:** framework_or_code  
**Severity:** high  
**Confidence:** high (100 of 100)

## Recommendation

**Replace 'frame.append' with 'pd.concat' in orders-platform/dags/orders_hourly.py line 7.**

Pandas 2.2.3 removed 'append'; 'concat' is the supported method to combine DataFrames.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit orders-platform/dags/orders_hourly.py line 7 to use pd.concat.
   Undo: Revert the file edit or restore from a backup before the change.
2. Commit the fix and deploy the updated code to the pipeline environment.
   Undo: Rollback the deployment of the new code version.
3. Trigger a manual retry for the failed extraction task (2026-11-18T07:02:00Z onwards).
   Undo: Cancel the retry job if it fails or produces incorrect data.
4. Verify that orders_enriched_rows returns non-zero values for subsequent timestamps.
   Undo: N/A

### Exact change

```diff
--- a/dags/orders_hourly.py
+++ b/dags/orders_hourly.py
@@ -4,5 +4,5 @@
 def combine(pages):
     frame = pd.DataFrame()
     for page in pages:
-        frame = frame.append(pd.DataFrame(page))
+        frame = pd.concat([frame, pd.DataFrame(page)], ignore_index=True)
     return frame.reset_index(drop=True)
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: orders_enriched_rows is 0 at the last reading, usual 5043 (4619 to 5373). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: Restores data flow to mart.orders_enriched, enabling finance_report and delivery_promise_model.
- While it is made: A brief pause during code deployment and manual retry initiation.
- If nobody acts: The pipeline will continue failing every hour until the dependency is addressed or code is fixed.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| The new code might behave differently if 'page' contains unexpected data types. | low | Run unit tests for the combine function before deploying. |

### How to see that it worked

- Is orders_enriched_rows back between 4619 and 5373 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If the new code introduces new errors or data corruption.
- How: Revert the edit to orders-platform/dags/orders_hourly.py and downgrade pandas if necessary.

### Records of the affected period

Replay the failed extraction tasks for 2026-11-18T07:10Z onwards using the fixed code.

### Also considered

- Downgrade pandas back to 1.5.3 Not chosen: This delays the adoption of security fixes and performance improvements in Pandas 2.x.

### To catch it earlier

Add a pre-commit hook or CI check to ensure deprecated pandas methods are not used.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. The pandas dependency was upgraded from 1.5.3 to 2.2.3 in commit 381c035.
   `-pandas==1.5.3 +pandas==2.2.3` [E8]
2. The code in orders_hourly.py uses the deprecated DataFrame.append method.
   `frame = frame.append(pd.DataFrame(page))` [E9]
3. Pandas 2.x removed the append method, causing an AttributeError that stopped the pipeline.
   `ERROR task_id=extract_shipments dags/orders_hourly.py line 7 in combine: AttributeError: 'DataFrame' object has no attribute 'append'` [E4]
4. The failed extraction task resulted in zero rows being written to the orders_enriched table.
   `2026-11-18T07:10Z = 0, 2026-11-18T08:10Z = 0, 2026-11-18T09:10Z = 0` [E3]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T06:25Z commit 381c035 by person-62bd: Bump dependencies [requirements.txt]
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 0, was 4619 to 5373
- 2026-11-18T07:10Z the alert fired

## Ruled out

- The on-call documentation change did not affect the pipeline execution. `See the rota in the calendar.` [E7]
- The metric drop is not a false alarm caused by a monitor change, as logs show task failures. `Task failed with exception, marking as UP_FOR_RETRY` [E4]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 20
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/K01 approve --by "your name"`

## Evidence

### E3: metric history

```
orders_enriched_rows: usual 5043 (min 4619, max 5373 over 24 points); latest 2026-11-18T06:10Z = 4757, 2026-11-18T07:10Z = 0, 2026-11-18T08:10Z = 0, 2026-11-18T09:10Z = 0
```

### E4: log lines that are new or missing

```
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:02:00Z ERROR task_id=extract_shipments dags/orders_hourly.py line 7 in combine: AttributeError: 'DataFrame' object has no attribute 'append'
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:03:00Z ERROR task_id=extract_shipments Task failed with exception, marking as UP_FOR_RETRY
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=extract_shipments Fetched # shipments in # requests
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=build_orders_enriched Query job finished, # rows written to mart.orders_enriched
```

### E7: show_commit(sha='3e1e463')

```
commit 3e1e463
author person-c9b4
date 2026-11-17T22:00:00Z
message Clarify the on-call page

diff --git a/docs/oncall.md b/docs/oncall.md
index 7e8db5d..f02d13c 100644
--- a/docs/oncall.md
+++ b/docs/oncall.md
@@ -1 +1 @@
-See the rota.
+See the rota in the calendar.
```

### E8: show_commit(sha='381c035')

```
commit 381c035
author person-62bd
date 2026-11-18T06:25:00Z
message Bump dependencies

diff --git a/requirements.txt b/requirements.txt
index 4348878..fa2b6b9 100644
--- a/requirements.txt
+++ b/requirements.txt
@@ -1,2 +1,2 @@
-pandas==1.5.3
+pandas==2.2.3
 requests==2.32.3
```

### E9: read_file(file='orders-platform/dags/orders_hourly.py', start=0)

```
1: import pandas as pd
2: 
3: 
4: def combine(pages):
5:     frame = pd.DataFrame()
6:     for page in pages:
7:         frame = frame.append(pd.DataFrame(page))
8:     return frame.reset_index(drop=True)
```

