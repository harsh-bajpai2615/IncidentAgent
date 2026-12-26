# C02: incident

**Signal:** orders_enriched_rows is 940 for the last hour, usual is about 5000

**Root cause:** The external API `api.courier.example` enforced a new rate limit of 120 requests per minute at 07:00 UTC, down from the previous 600. Our pipeline task `extract_shipments`, configured for 600 requests per minute, hit this new limit and failed to fetch the remaining shipments.

**Where:** api_or_rate_limit  
**Path:** external API api.courier.example > pipeline config max_requests_per_minute > task extract_shipments > table orders_enriched  
**Class:** api_or_rate_limit  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Change partner.max_requests_per_minute from 600 to 120 in orders-platform/config/pipeline.yaml.**

This aligns our pipeline with the new API limit of 120 requests per minute enforced at 07:00 UTC, preventing HTTP 429 errors.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit orders-platform/config/pipeline.yaml to set max_requests_per_minute to 120 and commit.
   Undo: Revert the commit or manually change the value back to 600.
2. Deploy the updated configuration to the pipeline runner.
   Undo: Redeploy the previous configuration version.
3. Trigger a replay of the affected period (2026-11-18T07:10Z to 09:10Z) to fetch missing shipments.
   Undo: Cancel the replay job if it fails or produces incorrect data.

### Exact change

```diff
--- a/config/pipeline.yaml
+++ b/config/pipeline.yaml
@@ -1,6 +1,6 @@
 partner:
   base_url: https://api.courier.example/v3
-  max_requests_per_minute: 600
+  max_requests_per_minute: 120
   page_size: 200
   retries: 3
 warehouse:
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: orders_enriched_rows is 940 at the last reading, usual 5088.5 (4600 to 5391). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: Data ingestion resumes successfully without hitting API limits, restoring accurate metrics for delivery_promise_model and finance_report.
- While it is made: Pipeline throughput decreases temporarily until the backlog is cleared.
- If nobody acts: The pipeline will continue to fail with HTTP 429 errors, leaving orders_enriched_rows stuck at 940.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| The pipeline may run slower due to fewer concurrent requests. | high | Monitor pipeline duration; ensure SLAs are still met with the new rate. |

### How to see that it worked

- Is orders_enriched_rows back between 4600 and 5391 for three readings in a row? Now 940, which fails, as it should before the fix.

### Rollback

- When: If the pipeline fails with a different error (e.g., connection timeout) or data quality checks fail.
- How: Revert the commit and redeploy the previous configuration with max_requests_per_minute: 600.

### Records of the affected period

Replay the affected period to fetch missing shipments; avoid double-loading by checking placed_at timestamps before inserting.

### Also considered

- Increase page_size or optimize query logic to reduce request count. Not chosen: The root cause is the external rate limit; reducing our own request volume via configuration is the direct fix. Optimizing queries does not guarantee staying under the new hard limit if the API enforces it per second.

### To catch it earlier

Add a webhook or scheduled check to monitor partner.notice audit logs for API limit changes.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. The API limit for api.courier.example was reduced from 600 to 120 requests per minute at 2026-11-18T07:00Z
   `From 18 November 07:00 UTC the limit for every client is 120 requests per minute, before 600` [E5]
2. The pipeline task extract_shipments hit this new limit and stopped fetching after retries
   `WARNING task_id=extract_shipments HTTP 429 from api.courier.example, limit 120 per minute` [E4]
3. The task gave up after 3 retries, leaving only the partial batch of 940 shipments
   `INFO task_id=extract_shipments Gave up after 3 retries with 940 shipments` [E4]
4. The metric orders_enriched_rows dropped to 940 and stayed low because no new data arrived
   `2026-11-18T07:10Z = 940, 2026-11-18T08:10Z = 940, 2026-11-18T09:10Z = 940` [E3]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T03:40Z observability/audit.ndjson: {"timestamp": "2026-11-18T03:40:00Z", "methodName": "partner.notice", "principalEmail": "[masked-email]", "resourceName": "api.courier.example", "detail": "From 18
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 940, was 4600 to 5391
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

`python3 -m agent.gate results/C02 approve --by "your name"`

## Evidence

### E3: metric history

```
orders_enriched_rows: usual 5088.5 (min 4600, max 5391 over 24 points); latest 2026-11-18T06:10Z = 4807, 2026-11-18T07:10Z = 940, 2026-11-18T08:10Z = 940, 2026-11-18T09:10Z = 940
```

### E4: log lines that are new or missing

```
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:01:00Z WARNING task_id=extract_shipments HTTP 429 from api.courier.example, limit 120 per minute, our setting max_requests_per_minute is 600
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:02:00Z INFO task_id=extract_shipments Gave up after 3 retries with 940 shipments
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=extract_shipments Fetched # shipments in # requests
```

### E5: changes and notices near the signal

```
2026-11-17T22:00Z (550 min before the signal) commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
2026-11-18T03:40Z (210 min before the signal) observability/audit.ndjson: {"timestamp": "2026-11-18T03:40:00Z", "methodName": "partner.notice", "principalEmail": "[masked-email]", "resourceName": "api.courier.example", "detail": "From 18 November 07:00 UTC the limit for every client is 120 requests per minute, before 600"}
```

