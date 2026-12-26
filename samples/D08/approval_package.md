# D08: incident

**Signal:** scan_lag_minutes is -298.423, allowed range 0 to 90

**Root cause:** The function `to_utc` in `src/parse.py` was modified to truncate the input string to 19 characters before parsing. This truncation likely stripped timezone offset information (e.g., '+05:30'), causing timestamps to be interpreted incorrectly and resulting in a negative lag calculation.

**Where:** framework_or_code  
**Path:** src/parse.py > to_utc function > scan_lag_minutes metric > alert  
**Class:** framework_or_code  
**Severity:** high  
**Confidence:** high (93 of 100)

## Recommendation

**Revert truncation in src/parse.py line 4 to restore full timezone parsing.**

Restoring the original logic prevents stripping timezone offsets, fixing the negative lag calculation.

**Action:** edit_files  
**The agent suggests to:** approve

### Steps for the engineer

1. Apply the edit to src/parse.py and commit.
   Undo: Revert the commit or manually restore the truncated line.
2. Replay data for 2026-12-08T13:00Z to 2026-12-08T14:00Z into fct_deliveries.
   Undo: Delete the replayed rows from fct_deliveries.
3. Re-run the scan_lag_minutes monitor.
   Undo: N/A

### Exact change

```diff
--- a/src/parse.py
+++ b/src/parse.py
@@ -4,7 +4,7 @@
 def to_utc(value):
     if value is None:
         return None
-    return datetime.fromisoformat(value[:19]).strftime("%Y-%m-%dT%H:%M:%SZ")
+    return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
 
 
 def parse(record, fields):
```

The rollback patch is in the JSON file. Both were tried on a scratch copy.

### Impact

- Measured: scan_lag_minutes is -302.858 at the last reading, usual 29.8804 (28.2487 to 34.4248). 2 of 2 readings since the alert are outside that range.
- Measured: Affected period so far: 2026-12-08T13:00Z to 2026-12-08T14:00Z.
- Measured: Fed by the affected table: eta_model, ops_dashboard.
- If it is made: Timestamps parse correctly, restoring accurate lag metrics for ops_dashboard and eta_model.
- While it is made: Brief pause in data ingestion while replaying the affected hour.
- If nobody acts: Alerts will continue firing due to incorrect negative lag values.

### Risks

| Risk | Likelihood | How to notice or prevent it |
|---|---|---|
| Replay may duplicate rows if not filtered correctly. | low | Filter replay by run_id and timestamp range before inserting. |

### How to see that it worked

- Is scan_lag_minutes back between 28.2487 and 34.4248 for three readings in a row? Now -302.858, which fails, as it should before the fix.

### Rollback

- When: Lag metric returns to negative values after replay.
- How: Revert the commit and delete replayed rows from fct_deliveries.

### Records of the affected period

Replay affected records from raw_scans into fct_deliveries using the fixed parser.

### Also considered

- Adjust monitor limits to allow negative values. Not chosen: This hides the root cause and allows data corruption to persist.

### To catch it earlier

Add a unit test for `to_utc` with timezone-aware inputs in CI.

### Checks on this recommendation

- no dangerous step: passed
- change applies to a scratch copy: passed
- rollback restores every byte: passed
- changed files are still valid: passed
- a check is red now and will show the fix: passed
- reviewer: it removes the cause: passed

## From cause to alert

1. A commit changed timestamp parsing to truncate input to 19 characters.
   `+ return datetime.fromisoformat(value[:19]).strftime("%Y-%m-%dT%H:%M:%SZ")` [E9]
2. The alert fired because the metric value was outside the allowed range.
   `message: "scan_lag_minutes is -298.423, allowed range 0 to 90"` [E1]

## Timeline

- 2026-12-08T07:35Z commit 8b361dd by person-6722: Fix a typo in the runbook [docs/runbook.md]
- 2026-12-08T12:42Z commit e86bc9e by person-67c9: Simplify timestamp parsing [src/parse.py]
- 2026-12-08T13:00Z scan_lag_minutes left its usual range: -298.423, was 28.2487 to 34.4248
- 2026-12-08T13:00Z the alert fired

## Ruled out

- The alert is not a false alarm caused by a monitor change or expected event. `message: "scan_lag_minutes is -298.423, allowed range 0 to 90"` [E1]

## How the confidence was scored

- cause step quoted from evidence: 30
- share of chain steps that are quoted: 13
- independent kinds of evidence: 20
- reviewer: first step shows the cause: 15
- reviewer: explains size and timing: 10
- rival explanation ruled out with a quote: 5

## Decision

Waiting for a human: approve, reject or send back. Nothing has been changed.

`python3 -m agent.gate results/D08 approve --by "your name"`

## Evidence

### E1: alert.json

```
{
  "alert_id": "AL-120813",
  "fired_at": "2026-12-08T13:00:00Z",
  "monitor": "scan_lag_minutes",
  "table": "fct_deliveries",
  "value": -298.4228,
  "allowed": [
    0,
    90
  ],
  "message": "scan_lag_minutes is -298.423, allowed range 0 to 90"
}

```

### E9: show_commit(sha='e86bc9e')

```
commit e86bc9e
author person-67c9
date 2026-12-08T12:42:00Z
message Simplify timestamp parsing

diff --git a/src/parse.py b/src/parse.py
index c50dc80..e53fc3c 100644
--- a/src/parse.py
+++ b/src/parse.py
@@ -4,7 +4,7 @@ from datetime import datetime, timezone
 def to_utc(value):
     if value is None:
         return None
-    return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
+    return datetime.fromisoformat(value[:19]).strftime("%Y-%m-%dT%H:%M:%SZ")
 
 
 def parse(record, fields):
```

