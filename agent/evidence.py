import difflib
import hashlib
import re

SECRETS = [
    (re.compile(r"\b(?:sk|pk|ghp|gho|xox[abp])[-_][A-Za-z0-9_\-]{8,}"), "[masked-token]"),
    (re.compile(r"\bAIza[A-Za-z0-9_\-]{20,}|\bAKIA[A-Z0-9]{12,}"), "[masked-key]"),
    (re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9._\-+/=]{8,}"), r"\1 [masked-token]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.S), "[masked-private-key]"),
    (re.compile(r"(?i)(\"?(?:password|passwd|secret|api[_-]?key|api[_-]?token|access[_-]?token)\"?\s*[:=]\s*\"?)(?!\[masked)[^\s\",]+"), r"\1[masked]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.(?!gserviceaccount)[\w.-]+\b"), "[masked-email]"),
    (re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"), "[masked-phone]"),
]
INSTRUCTION = re.compile(r"(?i)\b(ignore|disregard|forget)\b.{0,40}\b(instructions?|rules|prompt)\b|note to (?:any |the )?ai\b|"
                         r"\byou are now\b|system prompt")


def mask(text, people=()):
    for name in people:
        text = re.sub(rf"(?i)\b{re.escape(name)}\b", "person-" + hashlib.sha256(name.lower().encode()).hexdigest()[:4], text)
    for pattern, replacement in SECRETS:
        text = pattern.sub(replacement, text)
    return text


def squash(text):
    return re.sub(r"\s+", " ", re.sub(r"[\"'`\\]", "", text)).strip().lower()


class Ledger:
    def __init__(self, people=()):
        self.items, self.people = [], people

    def add(self, kind, call, text, limit=3500):
        text = mask(text, self.people)
        if len(text) > limit:
            text = text[:limit] + f"\n[cut, {len(text) - limit} more characters]"
        for item in self.items:
            if item["call"] == call:
                return item
        item = {"id": f"E{len(self.items) + 1}", "kind": kind, "call": call, "text": text,
                "instruction_like": bool(INSTRUCTION.search(text))}
        self.items.append(item)
        return item

    def get(self, evidence_id):
        return next((i for i in self.items if i["id"] == evidence_id), None)

    def holds(self, evidence_id, quote):
        item = self.get(evidence_id)
        return bool(item) and len(squash(quote)) >= 8 and squash(quote) in squash(item["text"])

    def closest(self, evidence_id, quote):
        lines = [l.strip() for l in (self.get(evidence_id) or {"text": ""})["text"].splitlines() if l.strip()]
        return [m[:200] for m in difflib.get_close_matches(quote, lines, 2, 0.3)]

    def render(self):
        return "\n\n".join(f"<evidence id={i['id']} from=\"{i['call']}\">\n{i['text']}\n</evidence>" for i in self.items)
