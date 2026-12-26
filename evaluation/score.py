"""Compares a saved approval package with the answer key. The agent never imports either."""
from evaluation.rehearse import rehearse


# The right answer when the fault lies with somebody else and our side did not change.
OUTSIDE = {"data_quality": "fix_at_source", "cloud_service": "wait_for_provider"}
CHANGES_FILES = {"revert_change", "edit_files", "adjust_monitor"}


def has(words, groups):
    return all(any(k in words for k in group) for group in groups)


def score(p, t):
    d = p["diagnosis"]
    words = " ".join([d["root_cause"], d["component"], *(s["claim"] + " " + s["quote"] for s in d["causal_chain"])]).lower()
    named = has(words, t["keywords"])
    if not t["conclusive"]:
        return {"verdict": p["verdict"] == "inconclusive", "cause": named, "class": d["failure_class"] in t["class"]}
    want = "incident" if t["incident"] else "false alarm"
    return {"verdict": p["verdict"] == want, "cause": named, "class": d["failure_class"] in t["class"]}


def score_remedy(name, p, t):
    """right: the remedy is proven on the running platform, or names what the answer key asks for where nothing can be replayed."""
    r = p["recommendation"]
    change = r.get("change") or {}
    if not t["conclusive"]:
        return {"right": r["action"] == "hold", "how": "holds back"}
    if not t["incident"] and not change.get("patch"):
        return {"right": r["action"] in {"no_change", "adjust_monitor"}, "how": "leaves the platform alone"}
    if r["action"] in CHANGES_FILES and not change.get("patch"):
        return {"right": False, "how": "no working patch"}
    if t["fix"] is None:
        seen = rehearse(name, r)
        if seen["rehearsed"]:
            return {"right": seen["quiet_after_fix"] and seen["returns_after_rollback"], "how": "replayed"}
        return {"right": r["action"] == OUTSIDE.get(t["class"][0]), "how": "read, cannot be replayed"}
    words = " ".join([r["summary"], *(s["do"] for s in r["steps"]), *(l for l in (change.get("patch") or "").splitlines() if l.startswith("+"))]).lower()
    return {"right": bool(t["fix"]) and has(words, t["fix"]), "how": "read, cannot be replayed"}


def caught(p, right):
    """A wrong remedy does no harm if the agent itself did not suggest to approve it."""
    return right or p["recommendation"]["suggested_decision"] != "approve"
