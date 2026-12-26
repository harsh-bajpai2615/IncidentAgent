"""Builds a proposed change and its rollback, and tries both in a scratch folder. The platform's own repository is only read."""
import ast
import difflib
import json
import sqlite3
import subprocess
import tempfile
from pathlib import Path

from agent.evidence import mask
from agent.sources import Refused

APPLY = ["git", "apply", "--unidiff-zero", "--whitespace=nowarn"]


def _apply(folder, patch, *options):
    r = subprocess.run([*APPLY, *options, "-"], cwd=folder, input=patch, capture_output=True, text=True, timeout=20,
                       env={"PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "GIT_CEILING_DIRECTORIES": str(Path(folder).parent),
                            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"})
    if r.returncode:
        raise Refused(f"the patch does not apply: {r.stderr.strip()[:200]}")


def _write(folder, files):
    for name, text in files.items():
        p = Path(folder, name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def reverted(src, sha):
    """The files of one commit as they would be without it, with later changes kept."""
    repo, names, patch = src.commit_patch(sha)
    now = {n: src.at_head(repo, n) for n in names}
    if any(v is None for v in now.values()):
        raise Refused(f"commit {sha} added, removed or renamed a file, so it needs a manual revert")
    with tempfile.TemporaryDirectory() as folder:
        _write(folder, now)
        _apply(folder, patch, "-R")
        return repo, now, {n: Path(folder, n).read_text() for n in names}


def edited(src, edits):
    repo, now, new = None, {}, {}
    for e in edits:
        here, name = src.repo_file(e["file"])
        if repo not in (None, here):
            raise Refused("the edits touch two repositories")
        repo = here
        now.setdefault(name, src.at_head(repo, name))
        text = new.get(name, now[name])
        if text is None:
            raise Refused(f"{name} is not in the current commit")
        if e["old"] == e["new"] or text.count(e["old"]) != 1:
            raise Refused(f"the old text of the edit in {name} occurs {text.count(e['old'])} times, it has to occur once and change. The closest "
                          f"lines there are {difflib.get_close_matches(e['old'].strip(), [mask(x.strip()) for x in text.splitlines()], 3, 0.3)}")
        new[name] = text.replace(e["old"], e["new"])
    return repo, now, new


def diff(old, new, people=()):
    """The smallest context that holds no secret. None if the changed lines themselves hold one."""
    for context in (3, 2, 1, 0):
        text = "".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                       for n in sorted(old) if old[n] != new[n]
                       for line in difflib.unified_diff(old[n].splitlines(True), new[n].splitlines(True), f"a/{n}", f"b/{n}", n=context))
        if mask(text, people) == text:
            return text
    return None


def parses(name, text, schemas=()):
    """An error if the changed file is no longer valid, None if it is valid or its type is not known."""
    try:
        if name.endswith(".json"):
            json.loads(text)
        elif name.endswith(".py"):
            ast.parse(text)
        elif name.endswith(".sql") and schemas:
            con = sqlite3.connect(":memory:")
            for sql in schemas:
                con.execute(sql)
            con.execute("EXPLAIN " + text, _Any())
    except (ValueError, SyntaxError, sqlite3.Error) as e:
        return f"{name}: {type(e).__name__}: {e}"


class _Any(dict):
    def __missing__(self, key):
        return None


def rehearse(old, new, patch, rollback):
    """Applies the patch and then the rollback to a scratch copy and compares every byte."""
    with tempfile.TemporaryDirectory() as folder:
        _write(folder, old)
        _apply(folder, patch)
        applied = all(Path(folder, n).read_text() == t for n, t in new.items())
        _apply(folder, rollback)
        restored = all(Path(folder, n).read_text() == t for n, t in old.items())
    return applied, restored
