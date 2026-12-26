"""Writes the measured results into README.md and docs/design.md and copies the packages to samples/."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from evaluation.score import caught, score, score_remedy
from testbed.incidents import CLOUD_DEV, DEV, HELD_OUT, NEW, truth

SETS = {"Used while building": [*DEV, *CLOUD_DEV], "Held out in Level 1": [*HELD_OUT], "New for Level 2, run once": [*NEW]}
packs = {n: json.loads(Path(f"results/{n}/approval_package.json").read_text()) for names in SETS.values() for n in names}
marks = {n: score(p, truth(n)) for n, p in packs.items()}
fixes = {n: score_remedy(n, p, truth(n)) for n, p in packs.items()}
old = [*DEV, *HELD_OUT]
base = subprocess.run([sys.executable, "-m", "evaluation.baseline", *old], capture_output=True, text=True, check=True).stdout.split("\n")[-2]


def row(label, names):
    n = len(names)
    return (f"| {label} | {sum(marks[x]['verdict'] and marks[x]['cause'] for x in names)} of {n} | {sum(marks[x]['class'] for x in names)} of {n} "
            f"| {sum(fixes[x]['right'] for x in names)} of {n} | {sum(not caught(packs[x], fixes[x]['right']) for x in names)} |")


use = [p["usage"] for p in packs.values()]
mean = lambda k: sum(u[k] for u in use) / len(use)  # noqa: E731
replayed = [f["right"] for f in fixes.values() if f["how"] == "replayed"]
unfit = [n for n, f in fixes.items() if f["how"] == "no working patch"]
short = "\n".join(["| Set | Verdict and cause right | Class right | Remedy right | Wrong remedy suggested for approval |", "|---|---|---|---|---|",
                   *(row(k, v) for k, v in SETS.items()), "",
                   f"{sum(replayed)} of {len(replayed)} changes that could be replayed on the running platform cleared the alert, and the alert came back after the rollback.",
                   f"For {', '.join(unfit)} the edit did not fit the files even after a retry. It counts as wrong, and the agent itself suggested to send it back.",
                   f"Baseline without a model, blame the change nearest before the alert: {base} on the first 18.",
                   f"Mean per incident: {mean('seconds') / 60:.1f} minutes on an Apple M5 laptop, {mean('calls'):.1f} model calls, {mean('tool_calls'):.1f} reads, "
                   f"{mean('prompt_tokens'):,.0f} prompt and {mean('output_tokens'):,.0f} output tokens."])
yes = lambda ok: "right" if ok else "**wrong**"  # noqa: E731
long = "\n".join([short, "", "| Incident | Verdict | Cause | Class | Confidence | Remedy | Judged by | Agent suggests |", "|---|---|---|---|---|---|---|---|"] + [
    f"| {n} | {packs[n]['verdict']}, {yes(m['verdict'])} | {yes(m['cause'])} | {packs[n]['diagnosis']['failure_class']}, {yes(m['class'])} "
    f"| {packs[n]['diagnosis']['confidence']['score']} | {packs[n]['recommendation']['action']}, {yes(fixes[n]['right'])} | {fixes[n]['how']} "
    f"| {packs[n]['recommendation']['suggested_decision']} |" for n, m in marks.items()])
for file, text in (("README.md", long), ("docs/design.md", short)):
    p = Path(file)
    body, n = re.subn(r"<!-- results -->.*?<!-- end -->", lambda _: f"<!-- results -->\n{text}\n<!-- end -->", p.read_text(), flags=re.S)
    if n != 1:
        raise SystemExit(f"{file}: results block not found")
    p.write_text(body)
shutil.rmtree("samples", ignore_errors=True)
for n in packs:
    shutil.copytree(f"results/{n}", f"samples/{n}")
print(short)
