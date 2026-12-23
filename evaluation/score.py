"""Compares a saved approval package with the answer key. The agent never imports either."""


def score(p, t):
    d = p["diagnosis"]
    words = " ".join([d["root_cause"], d["component"], *(s["claim"] + " " + s["quote"] for s in d["causal_chain"])]).lower()
    named = all(any(k in words for k in group) for group in t["keywords"])
    if not t["conclusive"]:
        return {"verdict": p["verdict"] == "inconclusive", "cause": named, "class": d["failure_class"] in t["class"]}
    want = "incident" if t["incident"] else "false alarm"
    return {"verdict": p["verdict"] == want, "cause": named, "class": d["failure_class"] in t["class"]}
