#!/usr/bin/env python3
"""源码引用解析器：所有行号引用都在装配期回读原文件并校验锚文本。"""
from __future__ import annotations

from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
GIT = Path.home() / "git"


class Ctx:
    def __init__(self, facts: dict):
        self.facts = facts
        h2h_commit = facts["how2heap"]["commit"]
        self.roots = {
            "glibc-2.35": GIT / "glibc-2.35",
            "glibc-2.31": GIT / "glibc-2.31",
            "how2heap": GIT / "how2heap",
            "course": COURSE,
        }
        self.bases = {
            "glibc-2.35": "https://github.com/bminor/glibc/blob/glibc-2.35/",
            "glibc-2.31": "https://github.com/bminor/glibc/blob/glibc-2.31/",
            "how2heap": f"https://github.com/shellphish/how2heap/blob/{h2h_commit}/",
            "course": "",
        }
        self._cache: dict[tuple[str, str], list[str]] = {}
        self.ref_count = 0

    # ------------------------------------------------------------------ io
    def read(self, repo: str, path: str) -> list[str]:
        key = (repo, path)
        if key not in self._cache:
            full = self.roots[repo] / path
            if not full.exists():
                raise FileNotFoundError(f"source file missing: {repo}/{path} ({full})")
            self._cache[key] = full.read_text(encoding="utf-8", errors="replace").splitlines()
        return self._cache[key]

    def _make(self, repo: str, path: str, start: int, end: int | None, note: str | None) -> dict:
        lines = self.read(repo, path)
        if start < 1 or start > len(lines):
            raise ValueError(f"line out of range: {repo}/{path}:{start} (file has {len(lines)} lines)")
        end = end or start
        if end < start or end > len(lines):
            raise ValueError(f"bad range: {repo}/{path}:{start}-{end}")
        code_lines = [ln.rstrip() for ln in lines[start - 1:end]]
        code = "\n".join(code_lines)
        if len(code) > 12000:
            raise ValueError(f"ref too large: {repo}/{path}:{start}-{end}")
        loc = f"{repo}/{path}:{start}" if end == start else f"{repo}/{path}:{start}-{end}"
        url = f"{self.bases[repo]}{path}#L{start}" + (f"-L{end}" if end != start else "")
        self.ref_count += 1
        ref = {"repo": repo, "path": path, "line": start, "endLine": end,
               "loc": loc, "code": code, "url": url}
        if note:
            ref["note"] = note
        return ref

    # -------------------------------------------------------------- public
    def line(self, repo: str, path: str, n: int, must=None, note: str | None = None) -> dict:
        """取单行，must 为期望包含的子串（可多个）。"""
        lines = self.read(repo, path)
        if n < 1 or n > len(lines):
            raise ValueError(f"line out of range: {repo}/{path}:{n}")
        text = lines[n - 1]
        for m in ([must] if isinstance(must, str) else (must or [])):
            if m not in text:
                raise ValueError(f"anchor mismatch at {repo}/{path}:{n}: {m!r} not in {text!r}")
        return self._make(repo, path, n, None, note)

    def span(self, repo: str, path: str, a: int, b: int, must=None, note: str | None = None) -> dict:
        """取多行；must 的每个子串都必须出现在区间内某一行。"""
        lines = self.read(repo, path)
        block = "\n".join(lines[a - 1:b])
        for m in ([must] if isinstance(must, str) else (must or [])):
            if m not in block:
                raise ValueError(f"anchor mismatch in {repo}/{path}:{a}-{b}: {m!r} not found")
        return self._make(repo, path, a, b, note)

    def find(self, repo: str, path: str, needle: str, start: int = 1,
             must=None, note: str | None = None) -> dict:
        """从 start 行开始找包含 needle 的第一行。"""
        lines = self.read(repo, path)
        for i in range(start - 1, len(lines)):
            if needle in lines[i]:
                return self.line(repo, path, i + 1, must=must or needle, note=note)
        raise ValueError(f"needle not found: {needle!r} in {repo}/{path} from line {start}")

    def course(self, path: str, a: int, b: int | None = None, must=None, note: str | None = None) -> dict:
        if b:
            return self.span("course", path, a, b, must=must, note=note)
        return self.line("course", path, a, must=must, note=note)
