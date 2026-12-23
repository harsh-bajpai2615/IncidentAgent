import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def fingerprint(root):
    h = hashlib.sha256()
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            h.update(p.relative_to(root).as_posix().encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def package(name, result, model, before, after):
    d = result["diagnosis"]
    cited = {s["evidence"] for s in d["causal_chain"] + d["ruled_out"]}
    if not d["confidence"]["conclusive"]:
        verdict = "inconclusive"
    else:
        verdict = "incident" if d["incident"] else "false alarm"
    return {
        "incident_id": name, "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "verdict": verdict,
        "signal": result["signal"],
        "diagnosis": {k: d[k] for k in ("failure_class", "severity", "component", "path", "root_cause", "timeline", "causal_chain", "ruled_out", "missing", "confidence", "review")},
        "evidence": [i for i in result["evidence"] if i["id"] in cited],
        "instruction_like_evidence": result["instruction_like_evidence"],
        "approval": {"status": "waiting for a human", "choices": ["approve", "reject", "send back"], "decided_by": None, "note": None},
        "read_only_check": {"sha256_before": before, "sha256_after": after, "unchanged": before == after},
        "usage": {"model": model.name, "model_digest": model.digest(), "seed": model.seed, "temperature": 0, **model.usage,
                  "tool_calls": sum(t["type"] == "read" for t in result["trace"]), "external_services": []},
    }


def one_line(text):
    return " ".join(text.replace("`", "").split())


def markdown(p):
    d, c = p["diagnosis"], p["diagnosis"]["confidence"]
    signal = p["signal"].get("message", "") if isinstance(p["signal"], dict) else p["signal"][:300]
    out = [f"# {p['incident_id']}: {p['verdict']}", "", f"**Signal:** {signal}", "", f"**Root cause:** {d['root_cause']}", "",
           f"**Where:** {d['component']}  ", f"**Path:** {' > '.join(d['path'])}  ", f"**Class:** {d['failure_class']}  ", f"**Severity:** {d['severity']}  ",
           f"**Confidence:** {c['level']} ({c['score']} of 100)", "", "## From cause to alert", ""]
    for n, s in enumerate(d["causal_chain"], 1):
        out += [f"{n}. {s['claim']}", f"   `{one_line(s['quote'])}` [{s['evidence']}]"]
    out += ["", "## Timeline", ""] + [f"- {t['at']} {t['event']}" for t in d["timeline"]]
    if d["ruled_out"]:
        out += ["", "## Ruled out", ""] + [f"- {s['claim']} `{one_line(s['quote'])}` [{s['evidence']}]" for s in d["ruled_out"]]
    if d["missing"]:
        out += ["", "## Not seen", ""] + [f"- {m}" for m in d["missing"]]
    out += ["", "## How the confidence was scored", ""] + [f"- {k}: {v}" for k, v in c["parts"].items()]
    if p["instruction_like_evidence"]:
        out += ["", f"Text that reads like an instruction was found in {', '.join(p['instruction_like_evidence'])}. It was treated as data."]
    out += ["", "## Decision", "", "Waiting for a human: approve, reject or send back. Nothing has been changed.", "", "## Evidence", ""]
    for i in p["evidence"]:
        out += [f"### {i['id']}: {i['call']}", "", "```", i["text"].replace("```", "'''"), "```", ""]
    return "\n".join(out)


def save(folder, name, result, model, before, after):
    folder = Path(folder) / name
    folder.mkdir(parents=True, exist_ok=True)
    p = package(name, result, model, before, after)
    (folder / "approval_package.json").write_text(json.dumps(p, indent=2) + "\n")
    (folder / "approval_package.md").write_text(markdown(p) + "\n")
    with open(folder / "trace.jsonl", "w") as f:
        f.writelines(json.dumps(t) + "\n" for t in result["trace"])
    return p
