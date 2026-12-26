"""A local page for the engineer: start a run, read the package, decide. Listens on this machine only."""
import argparse
import json
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from agent import gate
from agent.evidence import mask
from agent.report import signal_text

HERE = Path(__file__).parent
KEY = secrets.token_urlsafe(24)


class Desk:
    def __init__(self, workspaces, results):
        self.workspaces, self.results = Path(workspaces), Path(results)
        self.running, self.lines, self.lock = None, [], threading.Lock()

    def names(self):
        found = {p.parent.name for p in self.workspaces.glob("*/alert.json")} | {p.parent.name for p in self.workspaces.glob("*/signal.json")}
        return sorted(found | {p.parent.name for p in self.results.glob("*/approval_package.json")})

    def listing(self):
        out = []
        for n in self.names():
            p, row = self.results / n / "approval_package.json", {"id": n, "runnable": (self.workspaces / n).is_dir(), "alert": self.alert(n)}
            if p.exists():
                d = json.loads(p.read_text())
                done = [x for x in gate.decisions(p.parent) if x["package"] == gate.seal(p.parent)]
                row |= {"verdict": d["verdict"], "severity": d["diagnosis"]["severity"], "status": done[0]["decision"] if done else "waiting"}
            out.append(row)
        return {"incidents": out, "running": self.running}

    def alert(self, name):
        for file in ("alert.json", "signal.json"):
            p = self.workspaces / name / file
            if p.exists():
                try:
                    return mask(signal_text(json.loads(p.read_text())))[:90]
                except ValueError:
                    return None

    def read(self, name):
        folder = self.results / name
        if name not in self.names() or not (folder / "approval_package.json").exists():
            return None
        return {"package": json.loads((folder / "approval_package.json").read_text()), "seal": gate.seal(folder), "decisions": gate.decisions(folder)}

    def start(self, name):
        with self.lock:
            if self.running or name not in self.names() or not (self.workspaces / name).is_dir():
                return False
            self.running, self.lines = name, []
        threading.Thread(target=self._run, args=(name,), daemon=True).start()
        return True

    def _run(self, name):
        try:
            with subprocess.Popen([sys.executable, "-u", "-m", "agent", str(self.workspaces / name), "--out", str(self.results)], cwd=HERE.parent,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as p:
                for line in p.stdout:
                    self.lines.append(line.rstrip())
            if p.returncode:
                self.lines.append(f"The run stopped with code {p.returncode}.")
        finally:
            self.running = None


def handler(desk, port):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, code, body, kind="application/json"):
            body = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            for k, v in (("Content-Type", f"{kind}; charset=utf-8"), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                         ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src data:"),
                         ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") not in hosts:
                return self.send(403, {"error": "wrong host"})
            if self.path == "/":
                return self.send(200, (HERE / "desk.html").read_bytes().replace(b"%KEY%", KEY.encode()), "text/html")
            if self.path == "/api/incidents":
                return self.send(200, desk.listing())
            if self.path == "/api/log":
                return self.send(200, {"running": desk.running, "lines": desk.lines[-200:]})
            found = desk.read(self.path.rsplit("/", 1)[1]) if self.path.startswith("/api/incident/") else None
            return self.send(200, found) if found else self.send(404, {"error": "not found"})

        def do_POST(self):
            if self.headers.get("Host") not in hosts or not secrets.compare_digest(self.headers.get("X-Desk-Key", ""), KEY):
                return self.send(403, {"error": "open the page again"})
            try:
                body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20_000)))
                name = str(body["id"])
                if self.path == "/api/run":
                    return self.send(202, {}) if desk.start(name) else self.send(409, {"error": "another run is going on, or the workspace is missing"})
                if self.path == "/api/decide" and desk.read(name):
                    return self.send(200, gate.decide(desk.results / name, str(body["decision"]), str(body["by"]), str(body.get("note", "")),
                                                      str(body["seal"]), bool(body.get("override"))))
            except gate.Closed as e:
                return self.send(409, {"error": str(e)})
            except (ValueError, KeyError, TypeError):
                return self.send(400, {"error": "bad request"})
            return self.send(404, {"error": "not found"})

    return Handler


if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="python3 -m agent.desk")
    ap.add_argument("--workspaces", default="workspaces")
    ap.add_argument("--results", default="results")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    print(f"Open http://127.0.0.1:{a.port}")
    ThreadingHTTPServer(("127.0.0.1", a.port), handler(Desk(a.workspaces, a.results), a.port)).serve_forever()
