#!/usr/bin/env python3
"""Higress 课程引用校验：所有结构化引用必须来自扫描结果或实时源码定位。"""
import json
import os
import re

REPO = os.path.expanduser("~/git/higress")
CONSOLE_REPO = os.path.expanduser("~/git/higress-console")
CONSOLE_PREFIX = "higress-console/"
FACTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "facts.json"), encoding="utf-8"))
_cache = {}


def lines(path):
    if path not in _cache:
        if path.startswith(CONSOLE_PREFIX):
            full = os.path.join(CONSOLE_REPO, path[len(CONSOLE_PREFIX):])
        else:
            full = os.path.join(REPO, path)
        with open(full, encoding="utf-8") as f:
            _cache[path] = f.read().splitlines()
    return _cache[path]


def C(path):
    """把 Console 仓库相对路径变成 facts.json 使用的带仓库前缀路径。"""
    return CONSOLE_PREFIX + path


def R(key):
    if key not in FACTS["symbols"]:
        raise KeyError(f"symbol not scanned: {key}")
    loc = FACTS["symbols"][key]
    if not loc:
        raise ValueError(f"symbol unresolved: {key}")
    return loc


def T(path, needle, occurrence=1):
    """按源码文本定位行号；occurrence 从 1 开始。找不到就让构建失败。"""
    hits = [i for i, line in enumerate(lines(path), 1) if needle in line]
    if len(hits) < occurrence:
        raise ValueError(f"{path}: missing occurrence {occurrence} of {needle!r}")
    return f"{path}:{hits[occurrence - 1]}"


def RX(path, pattern, group=0):
    """按正则从源码提取文本并同时返回定位，避免手抄默认值。"""
    rx = re.compile(pattern)
    for i, line in enumerate(lines(path), 1):
        m = rx.search(line)
        if m:
            return m.group(group), f"{path}:{i}"
    raise ValueError(f"{path}: regex not found: {pattern}")


def P(name):
    hits = [p for p in FACTS["parameters"] if p["name"] == name]
    if not hits:
        raise KeyError(f"parameter not scanned: {name}")
    return hits[0]


def S(path, name):
    key = f"{path}:{name}"
    hits = [s for s in FACTS["structs"] if s["key"] == key]
    if not hits:
        raise KeyError(f"struct not scanned: {key}")
    return hits[0]
