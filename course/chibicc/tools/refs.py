#!/usr/bin/env python3
"""引用校验层：讲解内容里的源码引用必须经过这里。
- R(symbol_key)：符号必须在 scan.py 的 symbols 里且已解析出行号
- RJ(*keys)：多个符号引用用 " · " 连接
- L(path, line, expect)：读真实文件，确认该行包含预期文本
- E(kind, name)：tokenKinds/nodeKinds/typeKinds/keywords/puncts 里的枚举项
- CLI(flag)：CLI 选项必须在扫描结果里（返回第一条）
- CONST(name)：常量必须在扫描结果里
任一项失败抛异常，构建失败。"""
import json
import os

REPO = os.path.expanduser("~/git/chibicc")
FACTS = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "facts.json"), encoding="utf-8"))
_cache = {}


def R(key):
    if key not in FACTS["symbols"]:
        raise KeyError(f"symbol not scanned: {key}")
    loc = FACTS["symbols"][key]
    if not loc:
        raise ValueError(f"symbol unresolved: {key}")
    return loc


def RJ(*keys):
    return " · ".join(R(k) for k in keys)


def L(path, line, expect):
    if path not in _cache:
        with open(os.path.join(REPO, path), encoding="utf-8") as f:
            _cache[path] = f.read().splitlines()
    ls = _cache[path]
    if not (1 <= line <= len(ls)):
        raise ValueError(f"{path}:{line} out of range (file has {len(ls)} lines)")
    if expect not in ls[line - 1]:
        raise ValueError(f"{path}:{line} does not contain {expect!r}; actual: {ls[line-1]!r}")
    return f"{path}:{line}"


def E(kind, name):
    table = {"token": "tokenKinds", "node": "nodeKinds", "type": "typeKinds",
             "kw": "keywords", "punct": "puncts"}[kind]
    for it in FACTS[table]:
        if it["name"] == name:
            return f"chibicc.h:{it['line']}" if kind in ("token", "node", "type") else f"tokenize.c:{it['line']}"
    raise KeyError(f"{kind} not scanned: {name}")


def CLI(flag):
    for it in FACTS["cliOptions"]:
        if it["flag"] == flag:
            return it
    raise KeyError(f"CLI option not scanned: {flag}")


def CONST(name):
    for it in FACTS["constants"]:
        if it["name"] == name:
            return it
    raise KeyError(f"constant not scanned: {name}")
