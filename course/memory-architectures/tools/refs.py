#!/usr/bin/env python3
"""唯一引用出口：构造每条链接时重新读取源码并核对锚文本。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FACTS = json.loads((ROOT / "data" / "facts.json").read_text(encoding="utf-8"))
USED = []


def A(project, file, label):
    repo = FACTS["repos"][project]
    a = FACTS["anchors"][project][file][label]
    actual = (Path(repo["folder"]) / file).read_text(encoding="utf-8").splitlines()[a["line"]-1]
    if a["text"] not in actual:
        raise ValueError(f"Stale anchor {project}/{file}:{a['line']} {label}")
    result = {"project": project, "file": file, "line": a["line"],
              "loc": f"{file}:{a['line']}", "symbol": label, "code": a["text"],
              "url": f"{repo['url']}/blob/{repo['commit']}/{file}#L{a['line']}"}
    USED.append(result)
    return result


def S(project, file, symbol):
    repo = FACTS["repos"][project]
    hits = [x for x in FACTS["symbols"][project][file] if x["name"] == symbol]
    if len(hits) != 1:
        raise ValueError(f"Expected one symbol {project}/{file}:{symbol}, got {hits}")
    a = hits[0]
    actual = (Path(repo["folder"]) / file).read_text(encoding="utf-8").splitlines()[a["line"]-1]
    if symbol.split(".")[-1] not in actual:
        raise ValueError(f"Stale symbol {project}/{file}:{symbol}")
    result = {"project": project, "file": file, "line": a["line"], "loc": f"{file}:{a['line']}",
              "symbol": symbol, "code": actual.strip(),
              "url": f"{repo['url']}/blob/{repo['commit']}/{file}#L{a['line']}"}
    USED.append(result)
    return result


def P(project, group, name):
    hits = [x for x in FACTS["parameters"][project][group] if x["name"] == name]
    if len(hits) != 1:
        raise ValueError(f"Expected one parameter {project}/{group}/{name}, got {hits}")
    return hits[0]
