"""The metric behind one alert through incident, approved change and rollback, for a chart."""
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

from evaluation.rehearse import BACK, END, FIX, git_apply
from testbed.incidents import build


def series(name, rec, metric):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / name
        build(name, root, {FIX: lambda w: git_apply(w, rec["change"]["patch"]), BACK: lambda w: git_apply(w, rec["change"]["rollback"])}, hours=END)
        con = sqlite3.connect(root / "warehouse.db")
        rows = con.execute("SELECT ts, value FROM metrics WHERE metric = ? ORDER BY ts", (metric,)).fetchall()
        con.close()
    return rows


if __name__ == "__main__":
    package = json.loads(Path(sys.argv[1]).read_text())
    for t, v in series(package["incident_id"], package["recommendation"], package["signal"]["monitor"])[-16:]:
        print(t, v)
