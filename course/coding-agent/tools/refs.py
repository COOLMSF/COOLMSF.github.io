#!/usr/bin/env python3
"""Coding Agent 架构课程引用校验：所有结构化引用必须来自扫描结果或实时源码定位。"""
import json
import os
import re

HOME = os.path.expanduser("~")
SDK_ROOT = os.path.join(HOME, "git", "software-agent-sdk")
REPOS = {
    "sdk": os.path.join(SDK_ROOT, "openhands-sdk", "openhands", "sdk"),
    "tools": os.path.join(SDK_ROOT, "openhands-tools", "openhands", "tools"),
    "ws": os.path.join(SDK_ROOT, "openhands-workspace", "openhands", "workspace"),
    "server": os.path.join(SDK_ROOT, "openhands-agent-server", "openhands", "agent_server"),
    "swe": os.path.join(HOME, "git", "swe-agent", "sweagent"),
    "swetools": os.path.join(HOME, "git", "swe-agent", "tools"),
    "sweconfig": os.path.join(HOME, "git", "swe-agent", "config"),
    "aider": os.path.join(HOME, "git", "aider", "aider"),
    "ohroot": SDK_ROOT,
    "sweroot": os.path.join(HOME, "git", "swe-agent"),
    "aiderroot": os.path.join(HOME, "git", "aider"),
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
