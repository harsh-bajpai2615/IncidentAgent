import sys
from pathlib import Path

from testbed.incidents import ALL, build

for name in sys.argv[1:] or ALL:
    alert = build(name, Path("workspaces") / name)
    print(name, alert["message"] if alert else "NO ALERT")
