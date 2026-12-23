import argparse
from pathlib import Path

from agent.investigate import investigate
from agent.llm import Model
from agent.report import fingerprint, save

ap = argparse.ArgumentParser(prog="python3 -m agent", description="Find the root cause behind one alert, read-only.")
ap.add_argument("workspace", nargs="+", help="folder with alert.json and the platform's logs, database, repository and notes")
ap.add_argument("--out", default="results")
ap.add_argument("--model")
ap.add_argument("--rounds", type=int, default=4)
a = ap.parse_args()
try:
    ready = Model(a.model).digest()
except OSError:
    raise SystemExit("Ollama is not running. Start it with: ollama serve")
if not ready:
    raise SystemExit(f"Model not found. Run: ollama pull {Model(a.model).name}")
for folder in a.workspace:
    name = Path(folder).resolve().name
    print(name, flush=True)
    model, before = Model(a.model), fingerprint(folder)
    result = investigate(folder, model, a.rounds, lambda s: print(s, flush=True))
    p = save(a.out, name, result, model, before, fingerprint(folder))
    c = p["diagnosis"]["confidence"]
    print(f"  {p['verdict']}, {c['level']} confidence ({c['score']}): {p['diagnosis']['root_cause']}")
    print(f"  {Path(a.out) / name / 'approval_package.md'}\n", flush=True)
