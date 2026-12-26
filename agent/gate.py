"""The human approval gate. It records a decision and hands over the change. It never applies anything."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from agent.triage import stamp

CHOICES = ["approve", "reject", "send back"]


class Closed(Exception):
    pass


def seal(folder):
    return hashlib.sha256((Path(folder) / "approval_package.json").read_bytes()).hexdigest()


def decisions(folder):
    p = Path(folder) / "decisions.jsonl"
    return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []


def decide(folder, choice, by, note="", seen=None, override=False):
    """seen is the seal of the package that the person had on the screen."""
    folder = Path(folder)
    rec = json.loads((folder / "approval_package.json").read_text())["recommendation"]
    now = seal(folder)
    if choice not in CHOICES:
        raise Closed(f"the choice is one of {', '.join(CHOICES)}")
    if not by.strip():
        raise Closed("a decision needs the name of a person")
    if seen and seen != now:
        raise Closed("the package changed after it was opened. Read it again")
    if any(d["package"] == now for d in decisions(folder)):
        raise Closed("this package is already decided")
    if choice != "approve" and not note.strip():
        raise Closed(f"to {choice} a package, say why, so that the next look can use it")
    failed = [k for k, ok in rec.get("gates", {}).items() if ok is False]
    if choice == "approve" and rec["action"] == "hold":
        raise Closed("there is no change to approve, the cause has not been shown")
    if choice == "approve" and failed and not (override and note.strip()):
        raise Closed(f"these checks failed: {', '.join(failed)}. Approving anyway needs --override and a note")
    entry = {"at": stamp(), "decision": choice, "by": by.strip(), "note": note.strip(), "package": now, "overridden": failed if choice == "approve" else []}
    with open(folder / "decisions.jsonl", "a") as f:
        f.write(json.dumps(entry) + "\n")
    change = rec.get("change") or {}
    if choice == "approve" and change.get("patch"):
        (folder / "change.patch").write_text(change["patch"])
        (folder / "rollback.patch").write_text(change["rollback"])
    return entry


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python3 -m agent.gate", description="Record a person's decision on an approval package.")
    ap.add_argument("folder", help="for example results/D05")
    ap.add_argument("decision", nargs="+", help="approve, reject or send back")
    ap.add_argument("--by", required=True)
    ap.add_argument("--note", default="")
    ap.add_argument("--override", action="store_true")
    a = ap.parse_args()
    try:
        done = decide(a.folder, " ".join(a.decision), a.by, a.note, override=a.override)
    except Closed as e:
        sys.exit(f"Not recorded: {e}")
    print(f"Recorded: {done['decision']} by {done['by']}. Nothing has been applied.")
    if (Path(a.folder) / "change.patch").exists() and done["decision"] == "approve":
        print(f"The engineer applies {a.folder}/change.patch with git apply, and {a.folder}/rollback.patch takes it back.")
    if done["decision"] == "send back":
        print("Run the agent again on the same workspace. It reads the note as an open question.")
