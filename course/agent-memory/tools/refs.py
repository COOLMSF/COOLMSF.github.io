#!/usr/bin/env python3
"""Agent 记忆与上下文工程课程引用校验：所有结构化引用必须来自扫描结果或实时源码定位。"""
import json
import os
import re

HOME = os.path.expanduser("~")
REPOS = {
    "letta": os.path.join(HOME, "git", "letta", "letta"),
    "lettaroot": os.path.join(HOME, "git", "letta"),
    "mem0": os.path.join(HOME, "git", "mem0", "mem0"),
    "mem0root": os.path.join(HOME, "git", "mem0"),
    "mem0server": os.path.join(HOME, "git", "mem0", "server"),
    "mem0cli": os.path.join(HOME, "git", "mem0", "cli", "python", "src", "mem0_cli"),
    "graphiti": os.path.join(HOME, "git", "graphiti", "graphiti_core"),
    "graphitipro": os.path.join(HOME, "git", "graphiti"),
    "graphitimcp": os.path.join(HOME, "git", "graphiti", "mcp_server", "src"),
    "graphitiserver": os.path.join(HOME, "git", "graphiti", "server", "graph_service"),
}
FACTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "facts.json"), encoding="utf-8"))
_cache = {}


def _full(path):
    repo, _, rel = path.partition("/")
    if repo not in REPOS:
        raise ValueError(f"unknown repo prefix in path: {path}")
    return os.path.join(REPOS[repo], rel)


def lines(path):
    if path not in _cache:
        with open(_full(path), encoding="utf-8", errors="replace") as f:
            _cache[path] = f.read().splitlines()
    return _cache[path]


def R(key):
    """按扫描到的符号名定位 路径:行号。找不到就让构建失败。"""
    if key not in FACTS["symbols"]:
        raise KeyError(f"symbol not scanned: {key}")
    return FACTS["symbols"][key]


def T(path, needle, occurrence=1):
    """按源码文本定位行号；occurrence 从 1 开始。找不到就让构建失败。"""
    hits = [i for i, line in enumerate(lines(path), 1) if needle in line]
    if len(hits) < occurrence:
        raise ValueError(f"{path}: missing occurrence {occurrence} of {needle!r}")
    return f"{path}:{hits[occurrence - 1]}"


def RX(path, pattern, group=0):
    """按正则从源码提取文本并同时返回定位。"""
    rx = re.compile(pattern)
    for i, line in enumerate(lines(path), 1):
        m = rx.search(line)
        if m:
            return m.group(group), f"{path}:{i}"
    raise ValueError(f"{path}: regex not found: {pattern}")


def P(name):
    if name not in FACTS["params"]:
        raise KeyError(f"parameter not scanned: {name}")
    return FACTS["params"][name]


def S(key):
    hits = [s for s in FACTS["structs"] if s["key"] == key]
    if not hits:
        raise KeyError(f"struct not scanned: {key}")
    return hits[0]
