#!/usr/bin/env python3
"""引用校验层：讲解内容里的源码引用必须经过这里。
- A(repo, file, key)：锚点必须在 scan.py 的 anchors 里且已解析出行号
- AJ(repo, file, *keys)：多锚点拼接
- L(repo, path, line, expect)：读真实文件确认该行包含预期文本
- MG/CE/NG 快捷方式
任一失败抛异常，构建失败。"""
import json
import os

HOME = os.path.expanduser("~")
REPOS = {
    "mg": os.path.join(HOME, "git/micrograd"),
    "ce": os.path.join(HOME, "git/cnn-explainer"),
    "ng": os.path.join(HOME, "git/nanoGPT"),
}
FACTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "facts.json"), encoding="utf-8"))
_cache = {}
REPO_KEY = {"mg": "micrograd", "ce": "cnn-explainer", "ng": "nanoGPT"}


def A(repo, file, key):
    anchors = FACTS["repos"][REPO_KEY[repo]]["anchors"][file]
    if key not in anchors:
        raise KeyError(f"anchor not scanned: {repo}/{file}:{key}")
    v = anchors[key]
    if not v:
        raise ValueError(f"anchor unresolved: {repo}/{file}:{key}")
    return f"{file}:{v['line']}"


def AJ(repo, file, *keys):
    return " · ".join(A(repo, file, k) for k in keys)


def L(repo, path, line, expect):
    ck = (repo, path)
    if ck not in _cache:
        with open(os.path.join(REPOS[repo], path), encoding="utf-8") as f:
            _cache[ck] = f.read().splitlines()
    ls = _cache[ck]
    if not (1 <= line <= len(ls)):
        raise ValueError(f"{repo}/{path}:{line} out of range")
    if expect not in ls[line - 1]:
        raise ValueError(f"{repo}/{path}:{line} does not contain {expect!r}; actual: {ls[line-1]!r}")
    return f"{path}:{line}"


def global_default(repo, name):
    key = {"ce": "vgg_globals", "ng": "gptconfig_fields"}[repo]
    hits = [g for g in FACTS["repos"][REPO_KEY[repo]][key] if g["name"] == name]
    if not hits:
        raise KeyError(f"{repo} global not scanned: {name}")
    return hits[0]
