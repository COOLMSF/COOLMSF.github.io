#!/usr/bin/env python3
"""引用校验层：讲解内容里的源码引用必须经过这里（四课共用）。
- G(file, key)：ggml 锚点 → "file:line"
- M(path, key)：micrograd 锚点
- MC(name)：micrograd 类（AST 解析）
- NB(file, key)：notebook 锚点 → "file cell#i:line"
- NUM(key)：数值事实
- L(repo, path, line, expect)：读真实文件确认该行包含预期文本
任一失败抛异常，构建失败。查不到的写「未在源码中确认」，禁止编造。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FACTS = json.load(open(os.path.join(HERE, "..", "data", "facts.json"), encoding="utf-8"))
HOME = os.path.expanduser("~")
REPOS = {"ggml": f"{HOME}/git/ggml", "micrograd": f"{HOME}/git/micrograd"}
_cache = {}


def G(file, key):
    a = FACTS["ggml"]["anchors"][file]
    if key not in a:
        raise KeyError(f"anchor not scanned: {file}:{key}")
    return f"{file}:{a[key]['line']}"


def GJ(file, *keys):
    return " · ".join(G(file, k) for k in keys)


def GT(file, key):
    """锚点原文（注释引用）"""
    return FACTS["ggml"]["anchors"][file][key]["text"]


def M(path, key):
    a = FACTS["micrograd"][path]["anchors"][key]
    return f"{path}:{a['line']}"


def MJ(path, *keys):
    return " · ".join(M(path, k) for k in keys)


def MC(path, name):
    hits = [c for c in FACTS["micrograd"][path]["classes"] if c["name"] == name]
    if not hits:
        raise KeyError(f"class not scanned: {path}:{name}")
    return hits[0]


def MM(path, cls, method):
    c = MC(path, cls)
    hits = [m for m in c["methods"] if m["name"] == method]
    if not hits:
        raise KeyError(f"method not scanned: {path}:{cls}.{method}")
    return f"{path}:{hits[0]['line']}"


def NB(file, key):
    a = FACTS["micrograd"][file][key]
    return f"{file} cell#{a['cell']}:{a['line']}"


def NUM(key):
    return FACTS["numeric"][key]


def L(repo, path, line, expect):
    ck = (repo, path)
    if ck not in _cache:
        with open(os.path.join(REPOS[repo], path), encoding="utf-8") as f:
            _cache[ck] = f.read().splitlines()
    ls = _cache[ck]
    if not (1 <= line <= len(ls)):
        raise ValueError(f"{path}:{line} out of range")
    if expect not in ls[line - 1]:
        raise ValueError(f"{path}:{line} !contains {expect!r}: {ls[line-1]!r}")
    return f"{path}:{line}"


def REPO(name):
    return FACTS["repos"][name]
