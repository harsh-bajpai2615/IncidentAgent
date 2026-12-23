import json
import os
import time
import urllib.request


class Model:
    def __init__(self, name=None, host=None, seed=11, context=24576):
        self.name = name or os.environ.get("INCIDENT_MODEL", "qwen3.5:9b")
        self.host = (host or os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")).rstrip("/")
        self.seed, self.context = seed, context
        self.usage = {"calls": 0, "prompt_tokens": 0, "output_tokens": 0, "seconds": 0.0}
        self.calls = []

    def _post(self, path, body, timeout=600):
        req = urllib.request.Request(self.host + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)

    def digest(self):
        with urllib.request.urlopen(self.host + "/api/tags", timeout=10) as r:
            tags = json.load(r)["models"]
        return next((m["digest"][:12] for m in tags if m["name"] == self.name), None)

    def ask(self, system, user, schema, max_tokens=1500, retried=False):
        begin = time.time()
        body = {"model": self.name, "stream": False, "think": False, "format": schema,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": 0, "seed": self.seed, "num_ctx": self.context, "num_predict": max_tokens}}
        out = self._post("/api/chat", body)
        self.usage["calls"] += 1
        self.usage["prompt_tokens"] += out.get("prompt_eval_count", 0)
        self.usage["output_tokens"] += out.get("eval_count", 0)
        self.usage["seconds"] = round(self.usage["seconds"] + time.time() - begin, 1)
        self.calls.append({"prompt_tokens": out.get("prompt_eval_count", 0), "prompt_seconds": round(out.get("prompt_eval_duration", 0) / 1e9, 1),
                           "output_tokens": out.get("eval_count", 0), "output_seconds": round(out.get("eval_duration", 0) / 1e9, 1),
                           "load_seconds": round(out.get("load_duration", 0) / 1e9, 1)})
        if out.get("done_reason") == "length" and not retried:
            return self.ask(system, user, schema, 2 * max_tokens, retried=True)
        if out.get("done_reason") != "stop":
            raise ValueError(f"model stopped early: {out.get('done_reason')}")
        return json.loads(out["message"]["content"])
