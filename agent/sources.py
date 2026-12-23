"""Read-only access to a workspace. Nothing in this file can write to the system under investigation."""
import fnmatch
import os
import re
import sqlite3
import subprocess
import time
from pathlib import Path

TEXT = {".log", ".json", ".jsonl", ".csv", ".md", ".txt", ".yaml", ".yml", ".sql", ".py", ".toml", ".ini", ".cfg", ".conf"}
READ_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
GIT = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "--no-pager"]


class Refused(Exception):
    pass


class Sources:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise SystemExit(f"{root} is not a folder")
        self.files, self.databases, self.repos = [], [], []
        for folder, dirs, names in os.walk(self.root):
            here = Path(folder)
            if ".git" in dirs or ".git" in names:
                self.repos.append(here)
            dirs[:] = sorted(d for d in dirs if d != ".git" and not (here / d).is_symlink())
            for name in sorted(names):
                p = here / name
                if p.is_symlink():
                    continue
                if p.suffix in {".db", ".sqlite", ".sqlite3"}:
                    self.databases.append(p)
                elif p.suffix in TEXT:
                    self.files.append(p)
        self.tools = {"search": self.search, "read_file": self.read_file, "query": self.query,
                      "list_commits": self.list_commits, "show_commit": self.show_commit}

    def name(self, p):
        return p.relative_to(self.root).as_posix()

    def match(self, pattern):
        return [p for p in self.files if fnmatch.fnmatch(self.name(p), pattern) or self.name(p) == pattern or p.name == pattern]

    def overview(self):
        lines = ["files: " + ", ".join(self.name(p) for p in self.files)]
        for db in self.databases:
            lines.append(f"database {self.name(db)}:")
            for name, sql in self._sql(db, "SELECT name, sql FROM sqlite_master WHERE type IN ('table', 'view')")[1]:
                lines.append("  " + re.sub(r"\s+", " ", sql or name))
        lines += [f"git repository: {self.name(r)}" for r in self.repos]
        return "\n".join(lines)

    def search(self, pattern, files="*"):
        try:
            rx = re.compile(pattern, re.I)
        except re.error as e:
            raise Refused(f"bad pattern: {e}")
        hits = []
        for p in self.match(files or "*"):
            for n, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
                if rx.search(line):
                    hits.append(f"{self.name(p)}:{n}: {line[:300]}")
        if not hits:
            return "no matches"
        return f"{len(hits)} matches, last {min(len(hits), 25)} shown\n" + "\n".join(hits[-25:])

    def read_file(self, file, start=0):
        found = self.match(file)
        if not found:
            raise Refused(f"no such file: {file}")
        lines = found[0].read_text(errors="replace").splitlines()
        start = int(start) or max(1, len(lines) - 59)
        return "\n".join(f"{n}: {l[:300]}" for n, l in enumerate(lines[start - 1:start + 59], start))

    def _sql(self, db, sql, limit=40, seconds=5):
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        try:
            con.execute("PRAGMA query_only = ON")
            con.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in READ_ACTIONS else sqlite3.SQLITE_DENY)
            stop = time.monotonic() + seconds
            con.set_progress_handler(lambda: time.monotonic() > stop, 10000)
            cur = con.execute(sql)
            return [c[0] for c in cur.description or []], cur.fetchmany(limit)
        except (sqlite3.Error, sqlite3.Warning) as e:
            raise Refused(f"query refused: {e}")
        finally:
            con.close()

    def query(self, sql):
        if not self.databases:
            raise Refused("no database in this workspace")
        cols, rows = self._sql(self.databases[0], sql)
        return " | ".join(cols) + "\n" + ("\n".join(" | ".join(str(v)[:200] for v in r) for r in rows) or "no rows")

    def _git(self, repo, *args):
        env = {"PATH": os.environ["PATH"], "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
               "GIT_OPTIONAL_LOCKS": "0", "TZ": "UTC"}
        r = subprocess.run([*GIT, "-C", str(repo), *args], capture_output=True, text=True, env=env, timeout=20)
        if r.returncode:
            raise Refused(f"git refused: {r.stderr.strip()[:200]}")
        return r.stdout.strip()

    def commits(self, limit=30):
        out = []
        for repo in self.repos:
            text = self._git(repo, "log", f"-{limit}", "--date=format-local:%Y-%m-%dT%H:%M:%SZ", "--format=%x01%h|%ad|%an|%s", "--name-only")
            for block in filter(None, text.split("\x01")):
                head, *files = block.strip().splitlines()
                sha, when, author, subject = head.split("|", 3)
                out.append({"sha": sha, "when": when, "author": author, "subject": subject, "files": [f for f in files if f]})
        return sorted(out, key=lambda c: c["when"])

    def people(self):
        names = {n for r in self.repos for n in self._git(r, "log", "--format=%an%n%cn").splitlines()}
        return sorted((n for n in names if len(n) > 3), key=len, reverse=True)

    def list_commits(self, limit=15):
        rows = [f"{c['when']} {c['sha']} {c['author']}: {c['subject']} [{', '.join(c['files'][:6])}]" for c in self.commits(int(limit) or 15)]
        return "\n".join(rows) or "no commits"

    def show_commit(self, sha):
        if not re.fullmatch(r"[0-9a-f]{6,40}", sha):
            raise Refused("a commit id is 6 to 40 hex characters")
        for repo in self.repos:
            try:
                return self._git(repo, "show", "--no-ext-diff", "--no-textconv", "--date=format-local:%Y-%m-%dT%H:%M:%SZ",
                                 "--format=commit %h%nauthor %an%ndate %ad%nmessage %s", sha)
            except Refused as e:
                error = e
        raise error if self.repos else Refused("no git repository in this workspace")
