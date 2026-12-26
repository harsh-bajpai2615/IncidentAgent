import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path

from agent import desk, gate


class Page(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        folder = self.root / "results/X1"
        folder.mkdir(parents=True)
        (folder / "approval_package.json").write_text(json.dumps({"verdict": "incident", "diagnosis": {"severity": "high"}, "recommendation": {"action": "edit_files", "gates": {}}}))
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), None)
        self.port = self.server.server_address[1]
        self.server.RequestHandlerClass = desk.handler(desk.Desk(self.root / "workspaces", self.root / "results"), self.port)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None, **headers):
        con = HTTPConnection("127.0.0.1", self.port, timeout=5)
        con.request(method, path, json.dumps(body) if body else None, {k.replace("_", "-"): v for k, v in headers.items()})
        r = con.getresponse()
        return r.status, r.read()

    def test_a_decision_needs_the_key_of_the_open_page_and_its_seal(self):
        seal = gate.seal(self.root / "results/X1")
        vote = {"id": "X1", "decision": "approve", "by": "Harsh", "seal": seal}
        self.assertEqual(self.call("POST", "/api/decide", vote)[0], 403)
        self.assertEqual(self.call("POST", "/api/decide", vote, X_Desk_Key="guess")[0], 403)
        self.assertEqual(self.call("POST", "/api/decide", vote, X_Desk_Key=desk.KEY, Host="evil.example")[0], 403)
        self.assertEqual(self.call("POST", "/api/decide", vote | {"seal": "old"}, X_Desk_Key=desk.KEY)[0], 409)
        self.assertEqual(gate.decisions(self.root / "results/X1"), [])
        self.assertEqual(self.call("POST", "/api/decide", vote, X_Desk_Key=desk.KEY)[0], 200)
        self.assertEqual(gate.decisions(self.root / "results/X1")[0]["by"], "Harsh")

    def test_names_cannot_leave_the_folders(self):
        for name in ("..", "../../etc", "X1/../X1", "nope"):
            with self.subTest(name):
                self.assertEqual(self.call("GET", f"/api/incident/{name}")[0], 404 if name != "X1/../X1" else 200)
                self.assertIn(self.call("POST", "/api/run", {"id": name}, X_Desk_Key=desk.KEY)[0], (404, 409))


if __name__ == "__main__":
    unittest.main()
