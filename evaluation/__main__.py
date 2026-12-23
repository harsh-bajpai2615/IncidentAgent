"""Scores saved approval packages against the answer key. The agent never imports the answer key."""
import argparse
import json
from pathlib import Path

from evaluation.score import score
from testbed.incidents import ALL, DEV, HELD_OUT, truth


ap = argparse.ArgumentParser(prog="python3 -m evaluation")
ap.add_argument("--results", default="results")
ap.add_argument("--set", choices=["dev", "held_out", "all"], default="all")
a = ap.parse_args()
names = {"dev": DEV, "held_out": HELD_OUT, "all": ALL}[a.set]
total, right = {"verdict": 0, "cause": 0, "class": 0}, 0
done = [n for n in names if (Path(a.results) / n / "approval_package.json").exists()]
print("| Incident | Verdict | Cause named | Class | Confidence | Seconds |\n|---|---|---|---|---|---|")
for n in done:
    p = json.loads((Path(a.results) / n / "approval_package.json").read_text())
    s = score(p, truth(n))
    for k, ok in s.items():
        total[k] += ok
    right += s["verdict"] and s["cause"]
    mark = lambda ok: "yes" if ok else "NO"
    c = p["diagnosis"]["confidence"]
    print(f"| {n} | {p['verdict']}: {mark(s['verdict'])} | {mark(s['cause'])} | {p['diagnosis']['failure_class']}: {mark(s['class'])} "
          f"| {c['level']} {c['score']} | {p['usage']['seconds']:.0f} |")
print(f"\n{right} of {len(done)} fully right (verdict and cause). Verdict {total['verdict']}, cause {total['cause']}, "
      f"class {total['class']}. {len(names) - len(done)} not run.")
