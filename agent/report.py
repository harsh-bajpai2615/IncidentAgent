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
        "signal": result["signal"], "alert": signal_text(result["signal"]),
        "diagnosis": {k: d[k] for k in ("failure_class", "severity", "component", "path", "root_cause", "timeline", "causal_chain", "ruled_out", "missing", "confidence", "review")},
        "recommendation": result["recommendation"], "revision": result.get("revision", 1), "sent_back_with": result.get("question"),
        "evidence": [i for i in result["evidence"] if i["id"] in cited],
        "instruction_like_evidence": result["instruction_like_evidence"],
        "approval": {"status": "waiting for a human", "choices": ["approve", "reject", "send back"], "decided_by": None, "note": None},
        "read_only_check": {"sha256_before": before, "sha256_after": after, "unchanged": before == after},
        "usage": {"model": model.name, "model_digest": model.digest(), "seed": model.seed, "temperature": 0, **model.usage,
                  "tool_calls": sum(t["type"] == "read" for t in result["trace"]), "external_services": []},
    }


def one_line(text):
    return " ".join(text.replace("`", "").split())


def recommendation(r):
    """The part of the package that the engineer decides on."""
    out = ["## Recommendation", "", f"**{r['summary']}**", "", r["why"], "", f"**Action:** {r['action']}  ",
           f"**The agent suggests to:** {r['suggested_decision']}", "", "### Steps for the engineer", ""]
    for n, s in enumerate(r["steps"], 1):
        out += [f"{n}. {s['do']}", f"   Undo: {s['undo']}"]
    change = r.get("change")
    if change and change["patch"]:
        out += ["", "### Exact change", "", "```diff", change["patch"].rstrip(), "```", "", "The rollback patch is in the JSON file. Both were tried on a scratch copy."]
    elif change:
        out += ["", "### Exact change", "", f"{', '.join(change['files'])}: {change['note']}"]
    out += ["", "### Impact", ""] + [f"- Measured: {m}" for m in r["impact"]["measured"]]
    for k, label in (("benefit", "If it is made"), ("disturbs", "While it is made"), ("if_not_done", "If nobody acts")):
        if r["impact"].get(k):
            out.append(f"- {label}: {r['impact'][k]}")
    if r.get("risks"):
        out += ["", "### Risks", "", "| Risk | Likelihood | How to notice or prevent it |", "|---|---|---|"]
        out += [f"| {x['risk']} | {x['likelihood']} | {x['guard']} |".replace("\n", " ") for x in r["risks"]]
    if r["checks"]:
        out += ["", "### How to see that it worked", ""]
        for c in r["checks"]:
            out.append(f"- {c['question']} Now {c['now']:g}, " + ("which fails, as it should before the fix." if c["fails_now"] else "which already passes."))
            if c.get("sql"):
                out.append(f"  `{one_line(c['sql'])}` has to return {c['low']:g} to {c['high']:g}")
    if r.get("rollback"):
        out += ["", "### Rollback", "", f"- When: {r['rollback']['when']}", f"- How: {r['rollback']['how']}", "", "### Records of the affected period", "", r["repair_data"],
                "", "### Also considered", "", f"- {r['alternative']['option']} Not chosen: {r['alternative']['why_not']}", "", "### To catch it earlier", "", r["prevent"]]
    if r.get("gates"):
        out += ["", "### Checks on this recommendation", ""] + [f"- {k}: {'not needed' if v is None else 'passed' if v else '**failed**'}" for k, v in r["gates"].items()]
    if r.get("open_problems"):
        out += ["", "### Open problems", ""] + [f"- {x}" for x in r["open_problems"]]
    return out


def signal_text(signal):
    if isinstance(signal, dict):
        return next((str(signal[k]) for k in ("message", "summary", "description", "title", "text", "name") if signal.get(k)), json.dumps(signal)[:300])
    return str(signal)[:300]


def markdown(p):
    d, c = p["diagnosis"], p["diagnosis"]["confidence"]
    signal = signal_text(p["signal"])
    out = [f"# {p['incident_id']}: {p['verdict']}", "", f"**Signal:** {signal}", "", f"**Root cause:** {d['root_cause']}", "",
           f"**Where:** {d['component']}  ", f"**Path:** {' > '.join(d['path'])}  ", f"**Class:** {d['failure_class']}  ", f"**Severity:** {d['severity']}  ",
           f"**Confidence:** {c['level']} ({c['score']} of 100)", "", *recommendation(p["recommendation"]), "", "## From cause to alert", ""]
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
    out += ["", "## Decision", "", "Waiting for a human: approve, reject or send back. Nothing has been changed.", "",
            f"`python3 -m agent.gate results/{p['incident_id']} approve --by \"your name\"`", "", "## Evidence", ""]
    for i in p["evidence"]:
        out += [f"### {i['id']}: {i['call']}", "", "```", i["text"].replace("```", "'''"), "```", ""]
    return "\n".join(out)


def save(folder, name, result, model, before, after):
    folder = Path(folder) / name
    folder.mkdir(parents=True, exist_ok=True)
    p = package(name, result, model, before, after)
    old = folder / "approval_package.json"
    if p["revision"] > 1 and old.exists():
        old.replace(folder / f"approval_package.revision{p['revision'] - 1}.json")
    (folder / "approval_package.json").write_text(json.dumps(p, indent=2) + "\n")
    (folder / "approval_package.md").write_text(markdown(p) + "\n")
    with open(folder / "trace.jsonl", "w") as f:
        f.writelines(json.dumps(t) + "\n" for t in result["trace"])
    return p
