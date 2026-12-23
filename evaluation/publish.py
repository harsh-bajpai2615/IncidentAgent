"""Writes the measured results into README.md and docs/design.md and copies the packages to samples/."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from evaluation.score import score
from testbed.incidents import DEV, HELD_OUT, truth

packs = {n: json.loads(Path(f"results/{n}/approval_package.json").read_text()) for n in [*DEV, *HELD_OUT]}
marks = {n: score(p, truth(n)) for n, p in packs.items()}
base = subprocess.run([sys.executable, "-m", "evaluation.baseline"], capture_output=True, text=True, check=True).stdout.splitlines()
base = {l.split()[0]: l.split()[1] == "yes" for l in base[:-1]}


def row(label, names, m):
    full = sum(m[n]["verdict"] and m[n]["cause"] for n in names)
    return (f"| {label} | {full} of {len(names)} | {sum(m[n]['verdict'] for n in names)} | {sum(m[n]['cause'] for n in names)} "
            f"| {sum(m[n]['class'] for n in names)} | {sum(base[n] for n in names)} of {len(names)} |")


use = [p["usage"] for p in packs.values()]
mean = lambda k: sum(u[k] for u in use) / len(use)  # noqa: E731
short = "\n".join(["| Set | Verdict and cause right | Verdict | Cause | Class | Baseline |", "|---|---|---|---|---|---|",
                   row("Used while building", DEV, marks), row("Held out, run once", HELD_OUT, marks), "",
                   "Baseline: no model, blame the change nearest before the alert.",
                   f"Mean per incident: {mean('seconds') / 60:.1f} minutes on an Apple M5 laptop, {mean('calls'):.1f} model calls, {mean('tool_calls'):.1f} reads, "
                   f"{mean('prompt_tokens'):,.0f} prompt and {mean('output_tokens'):,.0f} output tokens."])
yes = lambda ok: "right" if ok else "**wrong**"  # noqa: E731
long = "\n".join([short, "", "| Incident | Verdict | Cause | Class | Confidence |", "|---|---|---|---|---|"] + [
    f"| {n} | {packs[n]['verdict']}, {yes(m['verdict'])} | {yes(m['cause'])} | {packs[n]['diagnosis']['failure_class']}, {yes(m['class'])} "
    f"| {packs[n]['diagnosis']['confidence']['score']} |" for n, m in marks.items()])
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
