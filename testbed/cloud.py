"""A second platform with other habits: JSON logs, Terraform, YAML, CSV metrics and no database.

It does not run. The records are written from templates, so here only the reading and the advice are tested, not the fix."""
import json
import os
import random
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

MAIN_TF = '''resource "google_bigquery_reservation" "batch" {
  name          = "orders-batch"
  location      = "asia-south1"
  slot_capacity = 200
}

resource "google_compute_router_nat" "egress" {
  name                               = "orders-egress"
  router                             = "orders-router"
  nat_ip_allocate_option             = "MANUAL_ONLY"
  nat_ips                            = ["orders-egress-1"]
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
}
'''
PARTNER = '''partner:
  base_url: https://api.courier.example/v3
  max_requests_per_minute: 600
  page_size: 200
  retries: 3
warehouse:
  project: orders-prod
  dataset: mart
  job_timeout_seconds: 900
'''
DAG = '''import pandas as pd


def combine(pages):
    frame = pd.DataFrame()
    for page in pages:
        frame = frame.append(pd.DataFrame(page))
    return frame.reset_index(drop=True)
'''
SQL = '''CREATE OR REPLACE TABLE mart.orders_enriched AS
SELECT o.order_id, o.placed_at, c.city, s.status
FROM raw.orders o
LEFT JOIN raw.customers c USING (customer_id)
LEFT JOIN raw.shipments s USING (order_id)
'''
DEPS = {"raw.shipments": ["mart.orders_enriched"], "raw.orders": ["mart.orders_enriched"], "mart.orders_enriched": ["finance_report", "delivery_promise_model"]}


class Cloud:
    def __init__(self, root, seed, onset="2026-11-18T07:00:00"):
        self.root, self.rng = Path(root), random.Random(seed)
        shutil.rmtree(self.root, ignore_errors=True)
        self.repo = self.root / "orders-platform"
        self.repo.mkdir(parents=True)
        (self.root / "observability").mkdir()
        self.onset = datetime.fromisoformat(onset).replace(tzinfo=timezone.utc)
        self.logs, self.audit, self.points = [], [], []
        self.git("init", "-q", "-b", "main")
        self.commit("Meera Joshi", "Import orders platform", self.onset - timedelta(days=30), {
            "infra/main.tf": MAIN_TF, "config/pipeline.yaml": PARTNER, "dags/orders_hourly.py": DAG, "models/orders_enriched.sql": SQL,
            "requirements.txt": "pandas==1.5.3\nrequests==2.32.3\n", "docs/dependencies.json": json.dumps(DEPS, indent=1) + "\n", "docs/oncall.md": "See the rota.\n"})
        self.commit("Farhan Ali", "Clarify the on-call page", self.onset - timedelta(hours=9), {"docs/oncall.md": "See the rota in the calendar.\n"})

    def git(self, *args, env=None):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, text=True,
                              env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", **(env or {})}).stdout

    def commit(self, who, message, when, files):
        for name, text in files.items():
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        t, mail = when.isoformat(), who.lower().replace(" ", ".") + "@orders.example"
        env = {f"GIT_{role}_{k}": v for role in ("AUTHOR", "COMMITTER") for k, v in (("NAME", who), ("EMAIL", mail), ("DATE", t))}
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message, env=env)

    def swap(self, who, message, name, old, new, minutes=35):
        text = (self.repo / name).read_text()
        if text.count(old) != 1:
            raise ValueError(f"{name}: {old!r} has to occur once")
        self.commit(who, message, self.onset - timedelta(minutes=minutes), {name: text.replace(old, new)})

    def log(self, t, severity, task, text):
        self.logs.append({"timestamp": f"{t:%Y-%m-%dT%H:%M:%SZ}", "severity": severity, "resource": {"type": "cloud_composer_environment", "labels": {"task_id": task}}, "textPayload": text})

    def note(self, minutes, method, resource, detail):
        self.audit.append({"timestamp": f"{self.onset - timedelta(minutes=minutes):%Y-%m-%dT%H:%M:%SZ}", "methodName": method, "principalEmail": "deployer@orders.example",
                           "resourceName": resource, "detail": detail})

    def hours(self, fail, value, hours=30, after=3):
        """fail(t) writes the log lines of a broken hour and value is the metric in those hours."""
        for h in range(-hours, after):
            t = self.onset + timedelta(hours=h)
            self.log(t, "INFO", "extract_shipments", f"Starting attempt 1 of 3 for scheduled__{t:%Y-%m-%dT%H:00}")
            good = self.rng.randrange(4600, 5400)
            if h < 0 or not fail:
                n = good if h < 0 else value
                self.log(t + timedelta(minutes=2), "INFO", "extract_shipments", f"Fetched {n} shipments in {max(1, n // 200)} requests")
                self.log(t + timedelta(minutes=6), "INFO", "build_orders_enriched", f"Query job finished, {n} rows written to mart.orders_enriched")
            else:
                fail(t)
            self.points.append((t + timedelta(minutes=10), "orders_enriched_rows", good if h < 0 else value))

    def close(self, summary, severity="ERROR"):
        for name, rows in (("composer.ndjson", self.logs), ("audit.ndjson", self.audit)):
            if rows:
                (self.root / "observability" / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
        (self.root / "observability/metrics.csv").write_text("time,metric,value\n" + "".join(f"{t:%Y-%m-%dT%H:%M:%SZ},{m},{v}\n" for t, m, v in self.points))
        signal = {"policy": "orders_enriched freshness", "severity": severity, "summary": summary, "started_at": f"{self.onset + timedelta(minutes=10):%Y-%m-%dT%H:%M:%SZ}"}
        (self.root / "signal.json").write_text(json.dumps(signal, indent=1) + "\n")
        return signal | {"message": summary}


LOW = "orders_enriched_rows is {} for the last hour, usual is about 5000"


def slots(w):
    w.swap("Farhan Ali", "Trim batch capacity", "infra/main.tf", "slot_capacity = 200", "slot_capacity = 20")

    def fail(t):
        w.log(t + timedelta(minutes=2), "INFO", "extract_shipments", "Fetched 5012 shipments in 25 requests")
        w.log(t + timedelta(minutes=17), "ERROR", "build_orders_enriched", "Query job bqjob_r41 cancelled after 900 s: pending units 5400, reservation orders-batch has 20 slots")
    w.hours(fail, 0)
    return w.close(LOW.format(0))


def partner_limit(w):
    w.note(200, "partner.notice", "api.courier.example", "From 18 November 07:00 UTC the limit for every client is 120 requests per minute, before 600")

    def fail(t):
        w.log(t + timedelta(minutes=1), "WARNING", "extract_shipments", "HTTP 429 from api.courier.example, limit 120 per minute, our setting max_requests_per_minute is 600")
        w.log(t + timedelta(minutes=2), "INFO", "extract_shipments", "Gave up after 3 retries with 940 shipments")
        w.log(t + timedelta(minutes=6), "INFO", "build_orders_enriched", "Query job finished, 940 rows written to mart.orders_enriched")
    w.hours(fail, 940)
    return w.close(LOW.format(940))


def library(w):
    w.swap("Meera Joshi", "Bump dependencies", "requirements.txt", "pandas==1.5.3", "pandas==2.2.3")

    def fail(t):
        w.log(t + timedelta(minutes=2), "ERROR", "extract_shipments", "dags/orders_hourly.py line 7 in combine: AttributeError: 'DataFrame' object has no attribute 'append'")
        w.log(t + timedelta(minutes=3), "ERROR", "extract_shipments", "Task failed with exception, marking as UP_FOR_RETRY")
    w.hours(fail, 0)
    return w.close(LOW.format(0))


def egress(w):
    w.swap("Farhan Ali", "Give egress a second address", "infra/main.tf", 'nat_ips                            = ["orders-egress-1"]', 'nat_ips                            = ["orders-egress-2"]')
    w.note(30, "compute.routers.patch", "orders-router", "NAT addresses changed from orders-egress-1 to orders-egress-2")

    def fail(t):
        w.log(t + timedelta(minutes=2), "ERROR", "extract_shipments", "HTTP 403 from api.courier.example: source address orders-egress-2 is not on the allow list")
    w.hours(fail, 0)
    return w.close(LOW.format(0))


def secret(w):
    w.note(25, "secretmanager.versions.disable", "projects/orders-prod/secrets/courier-api/versions/7", "version 7 disabled, no newer version exists")

    def fail(t):
        w.log(t + timedelta(minutes=1), "ERROR", "extract_shipments", "FAILED_PRECONDITION: secret version courier-api/versions/7 is in DISABLED state")
    w.hours(fail, 0)
    return w.close(LOW.format(0))


def freeze(w):
    p = w.root / "changes"
    p.mkdir()
    (p / "CHG-412.md").write_text(f"# CHG-412: Courier maintenance window\nscheduled: {w.onset:%Y-%m-%dT%H:%M:%SZ}\nstatus: approved\n\nThe courier pauses its shipment feed from 07:00 to 11:00 UTC on "
                                  "2026-11-18. Zero shipments are expected in this window. Held shipments arrive with the 11:00 run. No action needed.\n")
    w.hours(None, 0)
    return w.close(LOW.format(0), "WARNING")
