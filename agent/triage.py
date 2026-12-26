"""Facts worked out in plain code before the model is asked anything."""
import csv
import json
import re
from collections import Counter
from datetime import datetime, timedelta
from statistics import median

STAMP = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?")


def stamp():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def parse_time(text):
    m = STAMP.search(text or "")
    if not m:
        return None
    t = datetime.fromisoformat(m[0].replace("Z", "+00:00"))
    return t.replace(tzinfo=None) - t.utcoffset() if t.tzinfo else t


def template(line):
    line = STAMP.sub("", line)
    line = re.sub(r"\b\w*\d[\w:.\-]*", "#", line)
    return re.sub(r"\s+", " ", line).strip()


def signal_time(text):
    return max((parse_time(m[0]) for m in STAMP.finditer(text)), default=None)


TIMES = {"ts", "time", "timestamp", "recorded_at", "date", "datetime"}
LEVELS = ("severity", "level", "levelname", "log_level")
MESSAGES = ("message", "msg", "textPayload", "text", "event", "error")


def json_rows(p):
    for n, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            yield n, line, row


def flat(value, path=""):
    if isinstance(value, dict):
        return [x for k, v in value.items() for x in flat(v, f"{path}.{k}" if path else k)]
    return [(path, value)] if isinstance(value, (str, int, float)) else []


def log_lines(src):
    """Text logs line by line, and JSON logs as one line of time, level, message and labels."""
    for p in src.files:
        if p.suffix == ".log":
            for line in p.read_text(errors="replace").splitlines():
                yield src.name(p), line
        elif p.suffix in {".jsonl", ".ndjson"}:
            for _, line, row in json_rows(p):
                if any(k in row for k in LEVELS):
                    parts = flat(row)
                    when = next((v for k, v in parts if k.split(".")[-1].lower() in TIMES and parse_time(str(v))), "")
                    level = next(str(row[k]) for k in LEVELS if k in row)
                    said = [str(v) for k, v in parts if k.split(".")[-1] in MESSAGES]
                    labels = [f"{k.split('.')[-1]}={v}" for k, v in parts if "labels." in k]
                    yield src.name(p), " ".join([str(when), level, *labels, *said])


def csv_metrics(src):
    for p in src.files:
        if p.suffix != ".csv" or p.stat().st_size > 20_000_000:
            continue
        with open(p, newline="", errors="replace") as f:
            rows = csv.DictReader(f)
            cols = {c.lower(): c for c in rows.fieldnames or [] if c}
            when = next((cols[c] for c in cols if c in TIMES), None)
            if not when:
                continue
            for r in rows:
                t = parse_time(r[when])
                pairs = [(r[cols["metric"]], r[cols["value"]])] if {"metric", "value"} <= set(cols) else [(c, v) for c, v in r.items() if c != when]
                for name, v in pairs:
                    try:
                        yield name, t, float(v)
                    except (TypeError, ValueError):
                        continue


def metrics(src):
    out = {}
    for name, t, v in csv_metrics(src):
        if t:
            out.setdefault(name, []).append((t, v))
    for db in src.databases:
        for (table,) in src._sql(db, "SELECT name FROM sqlite_master WHERE type = 'table'")[1]:
            cols = src._sql(db, f'SELECT * FROM "{table}"', limit=1)[0]
            when = next((c for c in cols if c.lower() in TIMES), None)
            if not when or not {"metric", "value"} <= {c.lower() for c in cols}:
                continue
            for name, t, v in src._sql(db, f'SELECT metric, "{when}", value FROM "{table}" ORDER BY "{when}"', limit=20000)[1]:
                if isinstance(v, (int, float)) and parse_time(t):
                    out.setdefault(name, []).append((parse_time(t), v))
    return {k: sorted(v) for k, v in sorted(out.items())}


def metric_history(src, fired):
    out = []
    for name, pts in metrics(src).items():
        past = [v for t, v in pts if t < fired][-24:]
        if len(past) >= 6:
            out.append(f"{name}: usual {median(past):g} (min {min(past):g}, max {max(past):g} over {len(past)} points); "
                       "latest " + ", ".join(f"{t:%Y-%m-%dT%H:%MZ} = {v:g}" for t, v in pts[-4:]))
    return "\n".join(out)


def log_changes(src, fired, window=timedelta(hours=24)):
    before, after, sample = Counter(), Counter(), {}
    edge = fired - timedelta(minutes=30)
    for file, line in log_lines(src):
        t = parse_time(line)
        if t is None or t < fired - window:
            continue
        key = (file, template(line))
        (after if t >= edge else before)[key] += 1
        if t >= edge:
            sample.setdefault(key, line[:300])
    new = [f"NEW since the signal, {after[k]} times, {k[0]}: {sample[k]}" for k in after if k not in before]
    gone = [f"STOPPED since the signal, was {before[k]} times, {k[0]}: {k[1][:200]}" for k in before if k not in after and before[k] >= 6]
    return "\n".join(new + gone) or "no log line pattern appeared or stopped around the signal"


def changes(src, fired, window):
    rows = [(c["when"], f"commit {c['sha']} by {c['author']}: {c['subject']} [{', '.join(c['files'][:6])}]") for c in src.commits(60)]
    for p in src.files:
        if p.suffix in {".jsonl", ".ndjson"}:
            for _, line, row in json_rows(p):
                if STAMP.search(line) and not any(k in row for k in LEVELS):
                    rows.append((STAMP.search(line)[0], f"{src.name(p)}: {line[:300]}"))
        elif p.suffix in {".md", ".txt"} and STAMP.search(p.read_text(errors="replace")[:600]):
            text = p.read_text(errors="replace")
            rows.append((STAMP.search(text)[0], f"{src.name(p)}: {text.splitlines()[0][:200]}"))
    return sorted((parse_time(t), text) for t, text in rows if fired - window <= parse_time(t) <= fired + timedelta(hours=6))


def change_timeline(src, fired, window=timedelta(hours=48)):
    lines = []
    for t, text in changes(src, fired, window):
        gap = (fired - t).total_seconds() / 60
        lines.append(f"{t:%Y-%m-%dT%H:%MZ} ({abs(gap):.0f} min {'before' if gap >= 0 else 'after'} the signal) {text}")
    return "\n".join(lines) or "no recorded change in the 48 hours before the signal"


def timeline(src, fired):
    """Changes of the last 12 hours, the first value of each metric outside its usual range, and the signal."""
    events = [(t, text[:200]) for t, text in changes(src, fired, timedelta(hours=12))]
    for name, pts in metrics(src).items():
        for k in range(12, len(pts)):
            t, v = pts[k]
            past = [x for _, x in pts[max(0, k - 24):k]]
            low, high = min(past), max(past)
            room = max(high - low, 1e-9)
            if t >= fired - timedelta(hours=12) and not low - room <= v <= high + room:
                events.append((t, f"{name} left its usual range: {v:g}, was {low:g} to {high:g}"))
                break
    events.append((fired, "the alert fired"))
    return [(f"{t:%Y-%m-%dT%H:%MZ}", e) for t, e in sorted(events, key=lambda x: x[0])]


def date_mentions(src, fired, most=12):
    """Calendars, plans and reference files with an entry for the day of the signal."""
    day, out = f"{fired:%Y-%m-%d}", []
    for p in src.files:
        if p.suffix not in {".log", ".jsonl", ".ndjson"} and not (p.suffix == ".csv" and p.stat().st_size > 20_000) and p.name not in {"alert.json", "signal.json"}:
            out += [f"{src.name(p)}: {line.strip()[:200]}" for line in p.read_text(errors="replace").splitlines() if day in line]
    return "\n".join(out[:most])


def suspect_diffs(src, fired, window=timedelta(hours=12), most=3):
    near = [c for c in src.commits(60) if fired - window <= parse_time(c["when"]) <= fired]
    return [(c["sha"], src.show_commit(c["sha"])) for c in near[-most:]]


def row_samples(src):
    out = []
    for db in src.databases:
        for (table,) in src._sql(db, "SELECT name FROM sqlite_master WHERE type = 'table'")[1]:
            if table == "metrics":
                continue
            top = src._sql(db, f'SELECT max(rowid) FROM "{table}"')[1][0][0]
            if not top or top < 12:
                continue
            for label, start in (("older", top // 2), ("latest", top - 2)):
                cols, rows = src._sql(db, f'SELECT * FROM "{table}" WHERE rowid > {start} LIMIT 2')
                out += [f"{table} {label}: " + ", ".join(f"{c}={str(v)[:160]}" for c, v in zip(cols, r)) for r in rows]
    return "\n".join(out)


def times(ratio):
    big = max(ratio, 1 / ratio)
    unit = next((u for u in (10, 60, 100, 1000, 3600, 1000000) if abs(big / u - 1) < 0.15), None)
    text = f"{big:,.0f} times as {'large' if ratio > 1 else 'small'}"
    return text + (f", close to {unit}, which is what a changed unit looks like" if unit else "")


def json_fields(value):
    if not isinstance(value, str) or not value.startswith("{"):
        return None
    try:
        return set(json.loads(value))
    except ValueError:
        return None


def breakdown(src, recent=timedelta(hours=2), past=timedelta(hours=24), most=14):
    """Which column values changed in volume, average or empty share in the latest rows of each table."""
    out = []
    for db in src.databases:
        for (table,) in src._sql(db, "SELECT name FROM sqlite_master WHERE type = 'table'")[1]:
            cols, rows = src._sql(db, f'SELECT * FROM "{table}" ORDER BY rowid DESC', limit=20000)
            if "metric" in {c.lower() for c in cols} or len(rows) < 50:
                continue
            some = rows[::max(1, len(rows) // 200)]
            whens = [i for i in range(len(cols)) if sum(parse_time(str(r[i])) is not None for r in some) > len(some) / 2
                     and max(len(str(r[i])) for r in some) < 60]
            if not whens:
                continue
            stamps = [next((t for t in (parse_time(str(r[i])) for i in whens) if t), None) for r in rows]
            for k in range(len(stamps) - 2, -1, -1):
                stamps[k] = stamps[k] or stamps[k + 1]
            end = max(t for t in stamps if t)
            late = [r for r, t in zip(rows, stamps) if t and t > end - recent]
            early = [r for r, t in zip(rows, stamps) if t and end - recent - past < t <= end - recent]
            if len(late) < 10 or len(early) < 50:
                continue
            numbers = [i for i in range(len(cols)) if sum(isinstance(r[i], (int, float)) for r in early) > len(early) / 2]
            for i, col in enumerate(cols):
                a, b = (sum(r[i] in (None, "") for r in part) / len(part) for part in (early, late))
                if abs(a - b) > 0.2:
                    out.append(f"{table}.{col}: empty in {b:.0%} of the last 2 hours, {a:.0%} in the day before")
                fields = [[json_fields(r[i]) for r in part] for part in (early, late)]
                if all(sum(f is not None for f in part) > len(part) / 2 for part in fields):
                    for f in sorted(set().union(*(x for part in fields for x in part if x))):
                        a, b = (sum(f in (x or ()) for x in part) / len(part) for part in fields)
                        if abs(a - b) > 0.2:
                            out.append(f"{table}.{col}: field {f} is in {b:.0%} of the records of the last 2 hours, {a:.0%} in the day before")
            for i, col in enumerate(cols):
                values = {r[i] for r in early + late if isinstance(r[i], str)}
                if i in whens or not 2 <= len(values) <= 20:
                    continue
                for v in sorted(values):
                    old, new = ([r for r in part if r[i] == v] for part in (early, late))
                    usual, now = len(old) / (past / recent), len(new)
                    if max(usual, now) >= 8 and not 0.4 <= (now + 1) / (usual + 1) <= 2.5:
                        out.append(f"{table}: {col}={v} has {now} rows in the last 2 hours, usually {usual:.0f}")
                    for n in numbers:
                        x, y = ([r[n] for r in part if isinstance(r[n], (int, float))] for part in (old, new))
                        if len(x) >= 5 and len(y) >= 5 and median(x) and not 1 / 3 <= median(y) / median(x) <= 3:
                            out.append(f"{table}: {cols[n]} where {col}={v} has median {median(y):g} in the last 2 hours, "
                                       f"was {median(x):g}, {times(median(y) / median(x))}")
    return "\n".join(out[:most]) or "no column value stands out in volume, average or empty share"
