# K02: incident

**Signal:** orders_enriched_rows is 0 for the last hour, usual is about 5000

**Root cause:** The infrastructure change in commit 6bd9eb8 replaced the egress IP address from 'orders-egress-1' to 'orders-egress-2'. The external API (api.courier.example) only allows traffic from the old IP, causing the data extraction task to fail with an HTTP 403 error.

**Where:** infra/main.tf  
**Path:** infra/main.tf > extract_shipments task > api.courier.example > orders_enriched metric  
**Class:** auth_or_connectivity  
**Severity:** high  
**Confidence:** high (95 of 100)

## Recommendation

**Change nat_ips in infra/main.tf from orders-egress-2 to orders-egress-1.**

Restoring the original IP allows api.courier.example to accept requests again, stopping the HTTP 403 errors.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Edit infra/main.tf line 12 to set nat_ips back to orders-egress-1.
   Undo: Revert the edit or re-run commit 6bd9eb8 if needed.
2. Apply the Terraform change to update the Google Cloud NAT IP.
   Undo: Run terraform destroy and apply again with the old IP.
3. Wait for the new IP to propagate (usually a few minutes).
   Undo: N/A
4. Trigger a replay of the extract_shipments task for 2026-11-18T07:10Z onwards.
   Undo: Cancel the replay job.

### Exact change

```diff
--- a/infra/main.tf
+++ b/infra/main.tf
@@ -8,6 +8,6 @@
   name                               = "orders-egress"
   router                             = "orders-router"
   nat_ip_allocate_option             = "MANUAL_ONLY"
-  nat_ips                            = ["orders-egress-2"]
+  nat_ips                            = ["orders-egress-1"]
   source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
 }
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: orders_enriched_rows is 0 at the last reading, usual 4987.5 (4609 to 5393). 3 of 3 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-11-18T07:10Z to 2026-11-18T09:10Z.
- Measured: Fed by the affected table: delivery_promise_model, finance_report.
- If it is made: Data extraction resumes, restoring row counts in mart.orders_enriched to normal levels (~5000/hour).
- While it is made: A brief window of potential connectivity issues while the NAT IP updates.
- If nobody acts: The extract_shipments task will continue failing with HTTP 403, keeping orders_enriched_rows at 0.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Traffic may briefly route to orders-egress-2 during propagation if DNS or load balancer caching exists. | low | Monitor observability logs for new HTTP 403 errors immediately after the change. |

### How to see that it worked

- Is orders_enriched_rows back between 4609 and 5393 for three readings in a row? Now 0, which fails, as it should before the fix.

### Rollback

- When: If HTTP 403 errors reappear after the IP change.
- How: Revert the edit in infra/main.tf to orders-egress-2 and apply again.

### Records of the affected period

Replay the extract_shipments task for the affected period (2026-11-18T07:10Z onwards) once connectivity is restored.

### Also considered

- Update the allow list on api.courier.example to include orders-egress-2. Not chosen: This requires external coordination and time; reverting the IP is faster and restores the known-good state immediately.

### To catch it earlier

Add a check in CI/CD to verify that new egress IPs are whitelisted by api.courier.example before merging.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. The egress NAT IP was changed from orders-egress-1 to orders-egress-2 in commit 6bd9eb8.
   `- nat_ips = ["orders-egress-1"] + nat_ips = ["orders-egress-2"]` [E8]
2. The audit log recorded the NAT address change from orders-egress-1 to orders-egress-2.
   `"detail": "NAT addresses changed from orders-egress-1 to orders-egress-2"` [E5]
3. The extract_shipments task failed with HTTP 403 because source address orders-egress-2 is not on the allow list.
   `ERROR task_id=extract_shipments HTTP 403 from api.courier.example: source address orders-egress-2 is not on the allow list` [E4]
4. The build_orders_enriched task received zero rows because extract_shipments failed.
   `"summary": "orders_enriched_rows is 0 for the last hour, usual is about 5000"` [E1]

## Timeline

- 2026-11-17T22:00Z commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
- 2026-11-18T06:25Z commit 6bd9eb8 by person-c9b4: Give egress a second address [infra/main.tf]
- 2026-11-18T06:30Z observability/audit.ndjson: {"timestamp": "2026-11-18T06:30:00Z", "methodName": "compute.routers.patch", "principalEmail": "[masked-email]", "resourceName": "orders-router", "detail": "NAT ad
- 2026-11-18T07:10Z orders_enriched_rows left its usual range: 0, was 4609 to 5393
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

`python3 -m agent.gate results/K02 approve --by "your name"`

## Evidence

### E1: signal.json

```
{
 "policy": "orders_enriched freshness",
 "severity": "ERROR",
 "summary": "orders_enriched_rows is 0 for the last hour, usual is about 5000",
 "started_at": "2026-11-18T07:10:00Z"
}

```

### E4: log lines that are new or missing

```
NEW since the signal, 3 times, observability/composer.ndjson: 2026-11-18T07:02:00Z ERROR task_id=extract_shipments HTTP 403 from api.courier.example: source address orders-egress-2 is not on the allow list
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=extract_shipments Fetched # shipments in # requests
STOPPED since the signal, was 23 times, observability/composer.ndjson: INFO task_id=build_orders_enriched Query job finished, # rows written to mart.orders_enriched
```

### E5: changes and notices near the signal

```
2026-11-17T22:00Z (550 min before the signal) commit 3e1e463 by person-c9b4: Clarify the on-call page [docs/oncall.md]
2026-11-18T06:25Z (45 min before the signal) commit 6bd9eb8 by person-c9b4: Give egress a second address [infra/main.tf]
2026-11-18T06:30Z (40 min before the signal) observability/audit.ndjson: {"timestamp": "2026-11-18T06:30:00Z", "methodName": "compute.routers.patch", "principalEmail": "[masked-email]", "resourceName": "orders-router", "detail": "NAT addresses changed from orders-egress-1 to orders-egress-2"}
```

### E8: show_commit(sha='6bd9eb8')

```
commit 6bd9eb8
author person-c9b4
date 2026-11-18T06:25:00Z
message Give egress a second address

diff --git a/infra/main.tf b/infra/main.tf
index 25c810b..14fab23 100644
--- a/infra/main.tf
+++ b/infra/main.tf
@@ -8,6 +8,6 @@ resource "google_compute_router_nat" "egress" {
   name                               = "orders-egress"
   router                             = "orders-router"
   nat_ip_allocate_option             = "MANUAL_ONLY"
-  nat_ips                            = ["orders-egress-1"]
+  nat_ips                            = ["orders-egress-2"]
   source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
 }
```

