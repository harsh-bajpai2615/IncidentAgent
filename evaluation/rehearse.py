"""Plays the engineer: applies an approved recommendation to a fresh copy of the running test platform and watches what happens.

The incident is replayed, the change is made six hours after it began, and three runs later it is taken back.
A remedy counts as proven if the alert stays quiet after the change and returns after the rollback."""
import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

from testbed.incidents import ALL, build

FIX, BACK, END = 42, 45, 48


def git_apply(w, patch):
    subprocess.run(["git", "apply", "--unidiff-zero", "-"], cwd=w.repo, input=patch, text=True, check=True, capture_output=True)
    w.git("add", "-A")
    w.git("-c", "user.name=Engineer", "-c", "user.email=engineer@parcel-lake.example", "commit", "-q", "-m", "Approved change")
    w.load_facilities()


def outside(rec, w):
    """Changes that live outside the repository, read from the text of the recommendation. None if the platform has no such lever."""
    said = " ".join([rec["summary"], *(s["do"] for s in rec["steps"])])
    if rec["action"] == "renew_credential":
        return lambda: setattr(w, "token_valid", True), lambda: setattr(w, "token_valid", False)
    role = re.search(r"warehouse\.dataEditor", said)
    who = next((k for k in w.iam if k in said), None)
    if role and who and role[0] not in w.iam[who]:
        return lambda: w.iam[who].append(role[0]), lambda: w.iam[who].remove(role[0])
    number = re.search(r"\b(?:to|=)\s*(\d[\d,]*)", rec["summary"])
    if "rows_per_load" in said and number:
        old, new = w.quota_rows, int(number[1].replace(",", ""))
        return lambda: setattr(w, "quota_rows", new), lambda: setattr(w, "quota_rows", old)


def rehearse(name, rec):
    change, seen = rec.get("change") or {}, {}

    def fix(w):
        seen["way"] = outside(rec, w) if not change.get("patch") else (lambda: git_apply(w, change["patch"]), lambda: git_apply(w, change["rollback"]))
        if seen["way"]:
            seen["way"][0]()

    def back(w):
        if seen["way"]:
            seen["way"][1]()

    with tempfile.TemporaryDirectory() as folder:
        w = build(name, Path(folder) / name, {FIX: fix, BACK: back}, hours=END)
    if not seen["way"]:
        return {"rehearsed": False}
    quiet = [w.alerts[h] is None for h in range(FIX, BACK)]
    return {"rehearsed": True, "broken_before": any(w.alerts[h] for h in range(36, FIX)), "quiet_after_fix": all(quiet),
            "returns_after_rollback": any(w.alerts[h] for h in range(BACK, END))}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python3 -m evaluation.rehearse")
    ap.add_argument("--results", default="results")
    ap.add_argument("incident", nargs="*")
    a = ap.parse_args()
    for n in a.incident or ALL:
        p = Path(a.results) / n / "approval_package.json"
        if p.exists():
            print(n, json.dumps(rehearse(n, json.loads(p.read_text())["recommendation"])))
