"""What the incident has touched so far, worked out from records, and the first check that tells whether a fix worked."""
import json
import re
from statistics import median

from agent import triage


def words(text):
    return set(re.findall(r"[A-Za-z][\w.\-]*\w", text.lower()))


def dependencies(src):
    """Every JSON file that maps names to lists of names, for example a lineage catalogue."""
    out = {}
    for p in src.files:
        if p.suffix != ".json" or p.stat().st_size > 500_000:
            continue
        try:
            data = json.loads(p.read_text(errors="replace"))
        except ValueError:
            continue
        if isinstance(data, dict) and len(data) > 1 and all(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in data.values()):
            keys = {k.lower() for k in data}
            if any(x.lower() in keys for v in data.values() for x in v):
                for k, v in data.items():
                    out.setdefault(k, set()).update(v)
    return out


def downstream(src, start):
    graph, found, todo = dependencies(src), [], sorted(start)
    names = {k.lower(): k for k in graph}
    while todo:
        node = todo.pop(0)
        for child in sorted(graph.get(names.get(node.lower(), node), ())):
            if child not in found and child.lower() not in {s.lower() for s in start}:
                found.append(child)
                todo.append(child)
    return found


def measure(src, fired, signal):
    text = json.dumps(signal).lower() if not isinstance(signal, str) else signal.lower()
    out = {"metrics": [], "downstream": [], "since": None, "last_good": None}
    for name, points in triage.metrics(src).items():
        past = [v for t, v in points if t < fired][-24:]
        after = [(t, v) for t, v in points if t >= fired]
        if name.lower() not in text or len(past) < 6 or not after:
            continue
        low, high, room = min(past), max(past), max(max(past) - min(past), abs(median(past)) * 0.02, 1e-9)
        bad = [(t, v) for t, v in after if not low - room / 4 <= v <= high + room / 4]
        out["metrics"].append({"metric": name, "usual": median(past), "low": round(low, 4), "high": round(high, 4), "now": after[-1][1],
                               "points_outside": len(bad), "points_since": len(after), "outside_now": bool(bad) and bad[-1][0] == after[-1][0]})
        if bad:
            out["last_good"] = f"{max(t for t, _ in points if t < bad[0][0]):%Y-%m-%dT%H:%MZ}"
            out["since"] = min(out["since"] or "9", f"{bad[0][0]:%Y-%m-%dT%H:%MZ}")
    graph = dependencies(src)
    known = set(graph) | {x for v in graph.values() for x in v}
    out["downstream"] = downstream(src, {k for k in known if re.search(rf"(?<!\w){re.escape(k.lower().split('.')[-1])}(?!\w)", text)})
    out["last_record"] = f"{max((p[-1][0] for p in triage.metrics(src).values() if p), default=fired):%Y-%m-%dT%H:%MZ}"
    return out


def in_words(m):
    lines = [f"{x['metric']} is {x['now']:g} at the last reading, usual {x['usual']:g} ({x['low']:g} to {x['high']:g}). "
             f"{x['points_outside']} of {x['points_since']} readings since the alert are outside that range." for x in m["metrics"]]
    if m["since"]:
        lines.append(f"Affected period so far: {m['since']} to {m['last_record']}.")
    if m["downstream"]:
        lines.append("Fed by the affected table: " + ", ".join(m["downstream"]) + ".")
    return lines or ["No metric in the workspace carries the name of the signal, so the size could not be measured."]


def metric_checks(m):
    return [{"question": f"Is {x['metric']} back between {x['low']:g} and {x['high']:g} for three readings in a row?",
             "source": "metric history", "now": x["now"], "low": x["low"], "high": x["high"],
             "fails_now": x["outside_now"]} for x in m["metrics"]]
