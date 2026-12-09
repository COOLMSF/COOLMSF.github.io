#!/usr/bin/env python3
"""引用校验层：讲解内容里的源码引用必须经过这里。
- N(key)：nanoGPT model.py 锚点，必须在 facts 里
- C(key)：ch03 notebook 锚点 → "ch03.ipynb cell#i:line"
- L(file, line, expect)：读真实文件确认该行包含预期文本
- GC(name)：GPTConfig 字段（默认值不手抄）
- NUM(key)：数值事实
任一失败抛异常，构建失败。"""
import json
import os

HERE = os.path.dirname(__file__)
FACTS = json.load(open(os.path.join(HERE, "..", "data", "facts.json"), encoding="utf-8"))
HOME = os.path.expanduser("~")
REPOS = {
    "nanoGPT": f"{HOME}/git/nanoGPT",
    "LLMs-from-scratch": f"{HOME}/git/LLMs-from-scratch",
    "flash-attention": f"{HOME}/git/flash-attention",
    "llama.cpp": f"{HOME}/git/llama.cpp",
}
_cache = {}


def _A(section, file, key):
    anchors = FACTS[section]["anchors"][file]
    if key not in anchors:
        raise KeyError(f"anchor not scanned: {section}/{file}:{key}")
    v = anchors[key]
    if not v:
        raise ValueError(f"anchor unresolved: {file}:{key}")
    return v


def N(key):
    return f"model.py:{_A('nanoGPT', 'model.py', key)['line']}"


def NJ(*keys):
    return " · ".join(N(k) for k in keys)


def C(key):
    a = FACTS["ch03"]["anchors"][key]
    return f"ch03.ipynb cell#{a['cell']}:{a['line']}"


def CJ(*keys):
    return " · ".join(C(k) for k in keys)


def F(file, key):
    return f"{file}:{_A('flash', file, key)['line']}"


def Q(file, key):
    return f"{file}:{_A('quants', file, key)['line']}"


def LO(file, key):
    return f"{file}:{_A('lora', file, key)['line']}"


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


def GC(name):
    hits = [g for g in FACTS["nanoGPT"]["gptconfig"] if g["name"] == name]
    if not hits:
        raise KeyError(f"GPTConfig field not scanned: {name}")
    return hits[0]


def NUM(key):
    return FACTS["numeric"][key]


def CLS(name):
    hits = [c for c in FACTS["nanoGPT"]["classes"] if c["name"] == name]
    if not hits:
        raise KeyError(f"class not scanned: {name}")
    return hits[0]


def BLOCK(name):
    hits = [b for b in FACTS["quants"]["blocks"] if b["name"] == name]
    if not hits:
        raise KeyError(f"block not scanned: {name}")
    return hits[0]


def TRAIT(name):
    hits = [t for t in FACTS["quants"]["type_traits"] if t["type_name"] == name]
    if not hits:
        raise KeyError(f"trait not scanned: {name}")
    return hits[0]