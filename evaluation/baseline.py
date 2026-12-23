"""No model: blame the change nearest before the signal. Shows how much the investigation adds."""
import re
import sys
from pathlib import Path

from agent import triage
from agent.sources import Sources
from testbed.incidents import ALL, truth

right = 0
names = sys.argv[1:] or list(ALL)
for name in names:
    src = Sources(Path("workspaces") / name)
    fired = triage.signal_time((src.root / "alert.json").read_text())
    near = [l for l in triage.change_timeline(src, fired).splitlines() if " before the signal" in l]
    guess = near[-1] if near else ""
    sha = re.search(r"commit ([0-9a-f]{7,})", guess)
    text = (guess + (src.show_commit(sha[1]) if sha else "")).lower()
    t = truth(name)
    ok = t["incident"] and t["conclusive"] and all(any(k in text for k in g) for g in t["keywords"])
    right += ok
    print(name, "yes" if ok else "no ", guess[:120])
print(f"{right} of {len(names)}")
