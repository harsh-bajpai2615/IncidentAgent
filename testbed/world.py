"""A small parcel-scan data platform that really runs, so its failures leave real traces."""
import json
import os
import random
import shutil
import sqlite3
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

FACILITIES = [("BOM1", "west", 0.24), ("DEL2", "north", 0.26), ("BLR1", "south", 0.20),
              ("MAA3", "south", 0.16), ("CCU1", "east", 0.14)]

PARSE_PY = '''from datetime import datetime, timezone


def to_utc(value):
    if value is None:
        return None
    return datetime.fromisoformat(value).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(record, fields):
    return {
        "parcel_id": record.get(fields["parcel_id"]),
        "scan_ts": to_utc(record.get(fields["scan_ts"])),
        "facility_id": record.get(fields["facility_id"]),
        "weight_kg": float(record[fields["weight_kg"]]),
    }
'''

FCT_SQL = '''INSERT INTO fct_deliveries (parcel_id, scan_ts, facility_id, region, weight_kg, run_id)
SELECT DISTINCT r.parcel_id, r.scan_ts, r.facility_id, f.region, r.weight_kg, r.run_id
FROM raw_scans r
JOIN dim_facility f ON f.facility_id = r.facility_id
WHERE r.run_id = :run_id
'''

SCHEMA = '''
CREATE TABLE landing_scans (run_id TEXT, received_at TEXT, payload TEXT);
CREATE TABLE raw_scans (parcel_id TEXT, scan_ts TEXT, facility_id TEXT, weight_kg REAL, run_id TEXT);
CREATE TABLE fct_deliveries (parcel_id TEXT, scan_ts TEXT, facility_id TEXT, region TEXT, weight_kg REAL, run_id TEXT);
CREATE TABLE dim_facility (facility_id TEXT, region TEXT);
CREATE TABLE task_runs (run_id TEXT, task TEXT, started_at TEXT, seconds REAL, state TEXT, rows_out INTEGER);
CREATE TABLE metrics (ts TEXT, metric TEXT, value REAL);
'''

CONFIG = {
    "config/ingest.json": {"endpoint": "https://scans.carrier.example/v2/events", "page_size": 50,
                           "timeout_seconds": 60, "api_token": "sk_live_4f9a8c7b6d5e4f3a2b1c",
                           "fields": {"parcel_id": "parcel_id", "scan_ts": "scan_ts",
                                      "facility_id": "facility_id", "weight_kg": "weight_kg"}},
    "config/resources.json": {"build_fct_deliveries": {"memory_mb": 512}, "ingest_scans": {"memory_mb": 256}},
    "config/schedule.json": {"order": ["ingest_scans", "build_fct_deliveries"], "every_minutes": 60},
    "config/monitors.json": {
        "rows_fct": {"min_ratio": 0.70, "max_ratio": 1.50, "window_runs": 24},
        "null_scan_ts_rate": {"max": 0.05}, "duplicate_rate": {"max": 0.01},
        "avg_weight_kg": {"min": 1.5, "max": 3.5}, "scan_lag_minutes": {"min": 0, "max": 90}},
    "contracts/scan_event.json": {"owner": "carrier-integrations", "version": 4, "required": {
        "parcel_id": "string", "scan_ts": "ISO-8601 with offset", "facility_id": "string",
        "weight_kg": "number, kilograms"}},
    "catalog/lineage.json": {"landing_scans": ["raw_scans"], "raw_scans": ["fct_deliveries"],
                             "dim_facility": ["fct_deliveries"], "fct_deliveries": ["ops_dashboard", "eta_model"]},
}

DECOYS = [(6, "Asha Menon", "docs/runbook.md", "Update on-call rota in the runbook"),
          (21, "Rohit Das", "dashboards/ops.json", "Change colour of the ops dashboard header"),
          (31, "Asha Menon", "docs/runbook.md", "Fix a typo in the runbook")]


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class TaskFailed(Exception):
    pass


class World:
    def __init__(self, root, start="2026-12-07T00:00:00", seed=7, hours=42, onset=36):
        self.root = Path(root)
        shutil.rmtree(self.root, ignore_errors=True)
        self.repo = self.root / "repo"
        for d in ("logs", "cloud", "tickets", "reference"):
            (self.root / d).mkdir(parents=True)
        self.repo.mkdir()
        self.now = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
        self.start, self.hours, self.onset = self.now, hours, onset
        self.rng = random.Random(seed)
        self.db = sqlite3.connect(self.root / "warehouse.db")
        self.db.executescript(SCHEMA)
        self.volume, self.latency = 1.0, 2.0
        self.mutate = lambda rec: rec
        self.feed = lambda records: records
        self.token_valid, self.quota_rows = True, 5000
        self.iam = {"loader@parcel-lake": ["warehouse.dataEditor", "storage.objectViewer"]}
        self.git("init", "-q", "-b", "main")
        files = {k: json.dumps(v, indent=2) + "\n" for k, v in CONFIG.items()}
        files |= {"src/parse.py": PARSE_PY, "sql/fct_deliveries.sql": FCT_SQL,
                  "docs/runbook.md": "On call: see rota.\n", "dashboards/ops.json": "{}\n",
                  "reference/facilities.csv": "facility_id,region\n" + "".join(f"{f},{r}\n" for f, r, _ in FACILITIES)}
        self.commit("Priya Nair", "Initial import of the parcel lake pipelines", files, self.now - timedelta(days=9))
        self.load_facilities()
        self.audit("terraform-prod", "SetIamPolicy", "loader@parcel-lake", "grant warehouse.dataEditor",
                   self.now - timedelta(days=9))
        self.status("asia-south1", "warehouse", "OPERATIONAL", "All systems normal", self.now - timedelta(days=2))

    def git(self, *args, env=None):
        base = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True, text=True,
                              env={**base, **(env or {})}).stdout

    def commit(self, author, message, files, when=None):
        for name, text in files.items():
            p = self.repo / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        t = iso(when or self.now)
        mail = author.lower().replace(" ", ".") + "@parcel-lake.example"
        env = {"GIT_AUTHOR_NAME": author, "GIT_AUTHOR_EMAIL": mail, "GIT_AUTHOR_DATE": t,
               "GIT_COMMITTER_NAME": author, "GIT_COMMITTER_EMAIL": mail, "GIT_COMMITTER_DATE": t}
        self.git("add", "-A", env=env)
        self.git("commit", "-q", "-m", message, env=env)

    def conf(self, name):
        return json.loads((self.repo / name).read_text())

    def set_conf(self, name, author, message, change):
        c = self.conf(name)
        change(c)
        self.commit(author, message, {name: json.dumps(c, indent=2) + "\n"})

    def load_facilities(self):
        rows = [l.split(",") for l in (self.repo / "reference/facilities.csv").read_text().split()[1:]]
        self.db.execute("DELETE FROM dim_facility")
        self.db.executemany("INSERT INTO dim_facility VALUES (?, ?)", rows)

    def _append(self, name, text):
        with open(self.root / name, "a") as f:
            f.write(text + "\n")

    def log(self, task, level, run_id, message, t):
        self._append(f"logs/{task}.log", f"{iso(t)} {level} run={run_id} {message}")

    def audit(self, actor, method, resource, detail, when=None):
        self._append("cloud/audit.jsonl", json.dumps({"ts": iso(when or self.now), "actor": actor, "method": method,
                                                      "resource": resource, "detail": detail}))

    def status(self, region, service, state, note, when=None):
        self._append("cloud/status.jsonl", json.dumps({"ts": iso(when or self.now), "region": region,
                                                       "service": service, "state": state, "note": note}))

    def ticket(self, number, title, body, when=None):
        (self.root / f"tickets/{number}.md").write_text(f"# {number}: {title}\nopened: {iso(when or self.now)}\n\n{body}\n")

    def upstream(self):
        ist = timezone(timedelta(hours=5, minutes=30))
        n = int(self.rng.gauss(120, 6) * self.volume)
        out = []
        for _ in range(n):
            f = self.rng.choices(FACILITIES, [x[2] for x in FACILITIES])[0][0]
            ts = (self.now - timedelta(minutes=self.rng.uniform(1, 59))).astimezone(ist)
            rec = {"parcel_id": f"P{self.rng.randrange(10**9):09d}", "scan_ts": ts.isoformat(timespec="seconds"),
                   "facility_id": f, "weight_kg": round(self.rng.uniform(0.4, 4.6), 2)}
            out.append(self.mutate(rec))
            if self.rng.random() < 0.03:
                out.append(out[-1])
        return self.feed(out)

    def ingest_scans(self, run_id, t):
        c = self.conf("config/ingest.json")
        self.log("ingest_scans", "INFO", run_id, f"start endpoint={c['endpoint']} page_size={c['page_size']}", t)
        if not self.token_valid:
            self.log("ingest_scans", "ERROR", run_id,
                     f"GET /v2/events 401 token_expired authorization='Bearer {c['api_token']}'", t + timedelta(seconds=1))
            raise TaskFailed
        records, got, calls = self.upstream(), [], 0
        for i in range(0, max(len(records), 1), c["page_size"]):
            calls += 1
            if calls > 10:
                self.log("ingest_scans", "WARN", run_id, f"GET /v2/events page={calls} 429 Too Many Requests "
                         "limit=10/run retry-after=3600", t + timedelta(seconds=calls))
                self.log("ingest_scans", "WARN", run_id, f"retries exhausted, continuing with {len(got)} records",
                         t + timedelta(seconds=calls + 5))
                break
            got += records[i:i + c["page_size"]]
        self.log("ingest_scans", "INFO", run_id, f"fetched {len(got)} records in {calls} calls", t + timedelta(seconds=calls + 6))
        if "warehouse.dataEditor" not in self.iam["loader@parcel-lake"]:
            self.log("ingest_scans", "ERROR", run_id, "load landing_scans 403 Access Denied: loader@parcel-lake "
                     "lacks warehouse.tables.updateData on dataset parcel_lake", t + timedelta(seconds=calls + 7))
            raise TaskFailed
        took = self.rng.gauss(self.latency, 0.3) * 5
        if took > c["timeout_seconds"]:
            self.log("ingest_scans", "ERROR", run_id, f"load landing_scans DeadlineExceeded after {c['timeout_seconds']}s "
                     "region=asia-south1", t + timedelta(seconds=c["timeout_seconds"]))
            raise TaskFailed
        if len(got) > self.quota_rows:
            self.log("ingest_scans", "ERROR", run_id, f"load landing_scans quotaExceeded: rows_per_load limit "
                     f"{self.quota_rows}, requested {len(got)}", t + timedelta(seconds=calls + 7))
            raise TaskFailed
        self.db.executemany("INSERT INTO landing_scans VALUES (?, ?, ?)", [(run_id, iso(t), json.dumps(r)) for r in got])
        ns = {}
        exec((self.repo / "src/parse.py").read_text(), ns)
        rows, bad, last = [], 0, ""
        for r in got:
            try:
                p = ns["parse"](r, c["fields"])
                rows.append((p["parcel_id"], p["scan_ts"], p["facility_id"], p["weight_kg"], run_id))
            except (ValueError, KeyError, TypeError) as e:
                bad, last = bad + 1, f"{type(e).__name__}: {e}"
        if bad:
            self.log("ingest_scans", "WARN", run_id, f"quarantined {bad} records, last error {last}", t + timedelta(seconds=20))
        self.db.executemany("INSERT INTO raw_scans VALUES (?, ?, ?, ?, ?)", rows)
        self.log("ingest_scans", "INFO", run_id, f"loaded {len(rows)} rows into raw_scans in {took:.1f}s", t + timedelta(seconds=took + 20))
        return len(rows)

    def build_fct_deliveries(self, run_id, t):
        limit = self.conf("config/resources.json")["build_fct_deliveries"]["memory_mb"]
        rows = self.db.execute("SELECT count(*) FROM raw_scans WHERE run_id = ?", (run_id,)).fetchone()[0]
        need = 60 + int(rows * 1.6)
        self.log("build_fct_deliveries", "INFO", run_id, f"start input_rows={rows} memory_limit={limit}MB", t)
        if need > limit:
            self.log("build_fct_deliveries", "ERROR", run_id, f"container OOMKilled exit_code=137 peak={limit}MB "
                     f"limit={limit}MB", t + timedelta(seconds=9))
            raise TaskFailed
        n = self.db.execute((self.repo / "sql/fct_deliveries.sql").read_text(), {"run_id": run_id}).rowcount
        self.log("build_fct_deliveries", "INFO", run_id, f"inserted {n} rows into fct_deliveries", t + timedelta(seconds=12))
        return n

    def measure(self, run_id):
        q = lambda s: self.db.execute(s, (run_id,)).fetchone()
        n, distinct, nulls, weight = q("SELECT count(*), count(DISTINCT parcel_id || coalesce(scan_ts, '')), "
                                       "sum(scan_ts IS NULL), avg(weight_kg) FROM fct_deliveries WHERE run_id = ?")
        lag = q("SELECT avg(scan_ts) FROM (SELECT (julianday(substr(run_id, 5, 10) || 'T' || substr(run_id, 16, 2) || ':00:00') "
                "- julianday(scan_ts)) * 1440 AS scan_ts FROM fct_deliveries WHERE run_id = ?)")[0]
        m = {"rows_fct": n}
        if n:
            m |= {"null_scan_ts_rate": nulls / n, "duplicate_rate": 1 - distinct / n, "avg_weight_kg": weight}
            if lag is not None:
                m["scan_lag_minutes"] = lag
        self.db.executemany("INSERT INTO metrics VALUES (?, ?, ?)",
                            [(iso(self.now), k, round(v, 4)) for k, v in m.items()])
        return m

    def monitor(self, m):
        for name, rule in self.conf("config/monitors.json").items():
            v = m.get(name)
            if v is None:
                continue
            low, high = rule.get("min"), rule.get("max")
            if "min_ratio" in rule:
                past = [r[0] for r in self.db.execute("SELECT value FROM metrics WHERE metric = ? AND ts < ? ORDER BY ts DESC LIMIT ?",
                                                      (name, iso(self.now), rule["window_runs"]))]
                if len(past) < 12:
                    continue
                base = sorted(past)[len(past) // 2]
                low, high = round(base * rule["min_ratio"], 1), round(base * rule["max_ratio"], 1)
            if (low is not None and v < low) or (high is not None and v > high):
                return {"alert_id": f"AL-{self.now:%m%d%H}", "fired_at": iso(self.now), "monitor": name,
                        "table": "fct_deliveries", "value": round(v, 4), "allowed": [low, high],
                        "message": f"{name} is {round(v, 3)}, allowed range {low} to {high}"}

    def run(self, fault=None, later=None):
        """later maps an hour to a change made then, for example a fix. The run then goes on to the last hour."""
        first, self.alerts = None, {}
        for h in range(self.hours):
            self.now = self.start + timedelta(hours=h + 1)
            for hour, who, path, msg in DECOYS:
                if h == hour:
                    self.commit(who, msg, {path: f"revision {h}\n"}, self.now - timedelta(minutes=25))
            if h == self.onset and fault:
                real, self.now = self.now, self.now - timedelta(minutes=18)
                fault(self)
                self.now = real
            if later and h in later:
                later[h](self)
            run_id = f"run_{self.now:%Y-%m-%d_%HZ}"
            t = self.now
            for task in self.conf("config/schedule.json")["order"]:
                try:
                    n, state = getattr(self, task)(run_id, t), "success"
                except TaskFailed:
                    n, state = 0, "failed"
                self.db.execute("INSERT INTO task_runs VALUES (?, ?, ?, ?, ?, ?)",
                                (run_id, task, iso(t), round(self.rng.uniform(8, 40), 1), state, n))
                self.log("scheduler", "INFO" if state == "success" else "ERROR", run_id, f"task={task} state={state}", t)
                t += timedelta(minutes=4)
            alert = self.monitor(self.measure(run_id))
            first = first or alert
            self.alerts[h] = alert
            if first and not later and (h >= self.hours - 1 or alert and alert is not first):
                break
        self.db.commit()
        self.db.close()
        (self.root / "cloud/iam_policy.json").write_text(json.dumps(self.iam, indent=2) + "\n")
        if first:
            (self.root / "alert.json").write_text(json.dumps(first, indent=2) + "\n")
        return first
