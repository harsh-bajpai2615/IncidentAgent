"""Scores saved approval packages against the answer key. The agent never imports the answer key."""
import argparse
import json
from pathlib import Path

from evaluation.score import caught, score, score_remedy
from testbed.incidents import ALL, CLOUD_DEV, DEV, HELD_OUT, NEW, truth

SETS = {"dev": DEV | CLOUD_DEV, "held_out": HELD_OUT, "new": NEW, "all": ALL}
ap = argparse.ArgumentParser(prog="python3 -m evaluation")
ap.add_argument("--results", default="results")
ap.add_argument("--set", choices=SETS, default="all")
a = ap.parse_args()
names = SETS[a.set]
done = [n for n in names if (Path(a.results) / n / "approval_package.json").exists()]
mark = lambda ok: "yes" if ok else "NO"  # noqa: E731
total = {"verdict": 0, "cause": 0, "class": 0, "remedy": 0, "caught": 0}
print("| Incident | Verdict | Cause | Class | Confidence | Remedy | Right | How it was judged | Agent suggests | Seconds |\n|" + "---|" * 10)
for n in done:
    p, t = json.loads((Path(a.results) / n / "approval_package.json").read_text()), truth(n)
    s, r = score(p, t), score_remedy(n, p, t)
    for k, ok in s.items():
        total[k] += ok
    total["remedy"] += r["right"]
    total["caught"] += caught(p, r["right"])
    print(f"| {n} | {p['verdict']}: {mark(s['verdict'])} | {mark(s['cause'])} | {p['diagnosis']['failure_class']}: {mark(s['class'])} | {p['diagnosis']['confidence']['score']} "
          f"| {p['recommendation']['action']} | {mark(r['right'])} | {r['how']} | {p['recommendation']['suggested_decision']} | {p['usage']['seconds']:.0f} |")
print(f"\nOf {len(done)}: verdict {total['verdict']}, cause {total['cause']}, class {total['class']}, remedy {total['remedy']}, "
      f"right or not suggested for approval {total['caught']}. {len(names) - len(done)} not run.")
