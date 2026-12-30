#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NCCL 全景源码课 · 数据装配

输入（均由脚本生成）：
  data/scan.json         仓库扫描摘要
  data/params.raw.json   249 个参数定义（NCCL_PARAM / DEFINE_NCCL_PARAM）
  data/structs.raw.json  12 个核心结构体字段表
  data/env_docs.json     docs/userguide/source/env.rst 的 126 个 NCCL_* 条目
  data/env_refs.json     源码中直接以字符串字面量出现的 NCCL_* 引用位置
  tools/content_*.py     人工撰写的讲解（行号全部写成锚点名或 param:/env:）
  tools/refs.py          锚点 → 路径:行号

输出：
  assets/data.js         window.NCCL = {...}
  data/facts.json        同内容（便于校验/复用）

所有 loc 都在这里解析：锚点找不到 / 引用对不上直接抛异常，不产出半成品。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import refs  # noqa: E402
from content_core import MODULES_A  # noqa: E402
from content_core2 import MODULES_B  # noqa: E402
from content_core3 import MODULES_C  # noqa: E402
from content_flow import STEPS, FAST_STEPS  # noqa: E402
import content_meta as CM  # noqa: E402

DATA = os.path.join(ROOT, "data")
ASSETS = os.path.join(ROOT, "assets")

warnings = []
used_anchors = set()


def J(name):
    with open(os.path.join(DATA, name), "r", encoding="utf-8") as f:
        return json.load(f)


SCAN = J("scan.json")
PARAMS_RAW = J("params.raw.json")
STRUCTS_RAW = J("structs.raw.json")
ENV_DOCS = J("env_docs.json")
ENV_REFS = J("env_refs.json")

PARAM_BY_KEY = {p["key"]: p for p in PARAMS_RAW}
DOCS_REL = "docs/userguide/source/env.rst"
PH = re.compile(r"\{@([A-Za-z0-9_]+)\}")


def first_ref_loc(key):
    """源码中该环境变量名首次出现的位置；没有则用文档行号。"""
    rs = ENV_REFS.get(key) or []
    if rs:
        return rs[0]
    d = ENV_DOCS.get(key)
    if d and d.get("doc_line"):
        return "%s:%d" % (DOCS_REL, d["doc_line"])
    return ""


def resolve_loc(s):
    """把一个 loc 描述解析成 '路径:行号'。支持三类：
       - 锚点名（refs.ANCHORS）
       - param:NCCL_XXX（参数定义位置，来自 params.raw.json）
       - env:NCCL_XXX（源码首次引用或文档位置，来自 env_refs/env_docs）"""
    if not s:
        return ""
    if s.startswith("param:"):
        k = s.split(":", 1)[1]
        if k not in PARAM_BY_KEY:
            raise KeyError("param not found: " + k)
        used_anchors.add("param:" + k)
        p = PARAM_BY_KEY[k]
        return "%s:%d" % (p["file"], p["line"])
    if s.startswith("env:"):
        k = s.split(":", 1)[1]
        used_anchors.add("env:" + k)
        loc = first_ref_loc(k)
        if not loc:
            raise KeyError("env key not found in refs/docs: " + k)
        return loc
    used_anchors.add(s)
    return refs.loc(s)


def render(text):
    """替换正文里的 {@anchor} 为 <code>basename:line</code>。"""
    if not isinstance(text, str):
        return text

    def sub(m):
        name = m.group(1)
        used_anchors.add(name)
        return "<code>%s</code>" % refs.short(name)

    return PH.sub(sub, text)


def walk(x):
    """递归地把所有字符串里的占位符换掉。"""
    if isinstance(x, str):
        return render(x)
    if isinstance(x, list):
        return [walk(i) for i in x]
    if isinstance(x, tuple):
        return [walk(i) for i in x]
    if isinstance(x, dict):
        return {k: walk(v) for k, v in x.items()}
    return x


def check_chk(loc_anchor, chk):
    """files 条目里的人工关键词：只做提示（该 token 是否出现在同一文件里）。"""
    if not chk:
        return
    rel, _ = refs.resolve(loc_anchor)
    path = os.path.join(refs.REPO, rel)
    try:
        txt = open(path, "r", encoding="utf-8", errors="replace").read()
    except OSError:
        return
    if chk not in txt:
        warnings.append("chk '%s' not found in %s (anchor %s)" % (chk, rel, loc_anchor))


# ---------------------------------------------------------------------------
# 1. 模块 + 流程：解析 loc 与占位符
# ---------------------------------------------------------------------------
MODULES = MODULES_A + MODULES_B + MODULES_C
assert len(MODULES) == 10, len(MODULES)

for m in MODULES:
    m["files"] = [{"loc": resolve_loc(f["loc"]), "what": f["what"], "_a": f["loc"]} for f in m["files"]]
    for fe, raw in zip(m["files"], [f for f in (MODULES_A + MODULES_B + MODULES_C)[MODULES.index(m)]["files"]]):
        pass
    m["params"] = [{"name": p["name"], "default": p["default"], "note": p["note"], "loc": resolve_loc(p["loc"])} for p in m["params"]]
    m["pitfalls"] = [{"wrong": p["wrong"], "right": p["right"], "loc": resolve_loc(p.get("loc", "")) if p.get("loc") else ""} for p in m["pitfalls"]]

# files 的 chk 校验（需要在替换前拿原始 chk，这里直接从源模块再扫一遍）
for src_mod in (MODULES_A, MODULES_B, MODULES_C):
    for m in src_mod:
        for f in m["files"]:
            check_chk(f["loc"], f.get("chk"))

for st in STEPS + FAST_STEPS:
    st["loc"] = resolve_loc(st["loc"])

MODULES = walk(MODULES)
STEPS = walk(STEPS)
FAST_STEPS = walk(FAST_STEPS)

# ---------------------------------------------------------------------------
# 2. 结构体
# ---------------------------------------------------------------------------
STRUCTS = []
for s in STRUCTS_RAW:
    note = CM.STRUCT_NOTES.get(s["name"], {"note": "", "hl": []})
    base = {f["name"].split("[")[0]: f["name"] for f in s["fields"]}
    hl = [base[h] for h in note.get("hl", []) if h in base]
    missing = [h for h in note.get("hl", []) if h not in base]
    if missing:
        warnings.append("struct %s highlight missing: %s" % (s["name"], ",".join(missing)))
    STRUCTS.append({
        "type": s["name"],
        "loc": "%s:%d" % (s["file"], s["line"]),
        "endLine": s.get("end_line"),
        "fields": [{"name": f["name"], "type": f["type"], "line": f["line"]} for f in s["fields"]],
        "note": render(note.get("note", "")),
        "hl": hl,
    })

# ---------------------------------------------------------------------------
# 3. 参数：策展 + 全量
# ---------------------------------------------------------------------------
doc_only_keys = set(SCAN.get("docs_only", []))
curated = []
for p in CM.PARAMS:
    q = dict(p)
    q["loc"] = resolve_loc(p["loc"])
    curated.append(q)
curated = walk(curated)

# 类别推荐顺序
CATS = []
for p in curated:
    if p["c"] not in CATS:
        CATS.append(p["c"])

all_params = []
for p in PARAMS_RAW:
    k = p["key"]
    doc = ENV_DOCS.get(k)
    all_params.append({
        "n": k,
        "d": str(p["default"]),
        "kind": "NCCL_PARAM" if p["kind"] == "NCCL_PARAM" else "DEFINE_NCCL_PARAM",
        "c": "参数宏",
        "documented": bool(p.get("documented")),
        "flags": p.get("flags", []),
        "loc": "%s:%d" % (p["file"], p["line"]),
        "acc": p.get("accessor", ""),
        "sum": (doc or {}).get("doc_summary", "")[:400],
    })

for k in sorted(doc_only_keys):
    refs_ = ENV_REFS.get(k) or []
    d = ENV_DOCS.get(k) or {}
    all_params.append({
        "n": k,
        "d": "—（非参数宏）",
        "kind": "文档项 / ncclGetEnv",
        "c": CM.DOC_ONLY_GROUP.get(k, "文档项"),
        "documented": True,
        "flags": [],
        "loc": refs_[0] if refs_ else ("%s:%d" % (DOCS_REL, d["doc_line"]) if d.get("doc_line") else ""),
        "acc": "",
        "sum": (d.get("doc_summary", "") or "")[:400],
        "refs": refs_,
    })

codes = set(ENV_REFS.keys()) - {p["key"] for p in PARAMS_RAW} - doc_only_keys
for k in sorted(codes):
    all_params.append({
        "n": k,
        "d": "—（源码直接读取）",
        "kind": "代码引用",
        "c": "代码直接读取",
        "documented": k in ENV_DOCS,
        "flags": [],
        "loc": (ENV_REFS.get(k) or [""])[0],
        "acc": "",
        "sum": ((ENV_DOCS.get(k) or {}).get("doc_summary", "") or "")[:400],
        "refs": ENV_REFS.get(k) or [],
    })

all_params.sort(key=lambda x: (x["n"]))

criteria = [dict(c) for c in CM.CRITERIA]
criteria[3]["x"] = criteria[3]["x"].replace("__CURATED__", str(len(curated))).replace("__REST__", str(len(all_params) - len(curated)))

# ---------------------------------------------------------------------------
# 4. 术语表 + 自检清单
# ---------------------------------------------------------------------------
glossary = [{"en": e, "cn": c, "x": render(x)} for (e, c, x) in CM.GLOSSARY]
checklist = []
for item in CM.CHECKLIST:
    if len(item) == 4:
        i, c, loc, n = item
    else:
        raise ValueError(item)
    checklist.append({"i": render(i), "c": c, "loc": loc, "n": render(n)})

# ---------------------------------------------------------------------------
# 5. meta
# ---------------------------------------------------------------------------
fields_total = sum(len(s["fields"]) for s in STRUCTS)
meta = {
    "repo": "~/git/nccl",
    "version": "v%d.%d.%d-%d" % (2, 32, 7, 1),
    "head": "351f33f",
    "date": "2026-11-23",
    "srcFiles": SCAN["src_files"],
    "srcLines": SCAN["src_lines"],
    "paramTotal": SCAN["params_total"],
    "paramMacro": SCAN["params_macro"],
    "paramDefine": SCAN["params_define"],
    "paramCurated": len(curated),
    "paramDocumented": SCAN["params_documented"],
    "docHeadings": SCAN["docs_env_headings"],
    "docOnly": len(doc_only_keys),
    "allParamRows": len(all_params),
    "envRefs": len(ENV_REFS),
    "structCount": len(STRUCTS),
    "fieldCount": fields_total,
    "moduleCount": len(MODULES),
    "stepCount": len(STEPS),
    "fastStepCount": len(FAST_STEPS),
    "glossaryCount": len(glossary),
    "checkCount": len(checklist),
    "anchorCount": len(refs.ANCHORS),
    "usedAnchors": len(used_anchors),
}

payload = {
    "meta": meta,
    "modules": MODULES,
    "steps": STEPS,
    "fastSteps": FAST_STEPS,
    "structs": STRUCTS,
    "params": curated,
    "cats": CATS,
    "allParams": all_params,
    "criteria": criteria,
    "glossary": glossary,
    "checklist": checklist,
}

# ---------------------------------------------------------------------------
# 6. 写出
# ---------------------------------------------------------------------------
os.makedirs(ASSETS, exist_ok=True)
js = "window.NCCL = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
with open(os.path.join(ASSETS, "data.js"), "w", encoding="utf-8") as f:
    f.write(js)
with open(os.path.join(DATA, "facts.json"), "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)

print("modules=%d steps=%d fastSteps=%d structs=%d fields=%d curated=%d allParams=%d checklist=%d"
      % (len(MODULES), len(STEPS), len(FAST_STEPS), len(STRUCTS), fields_total, len(curated), len(all_params), len(checklist)))
print("data.js = %.1f KB, facts.json = %.1f KB" % (len(js) / 1024.0, os.path.getsize(os.path.join(DATA, "facts.json")) / 1024.0))
if warnings:
    print("\n[warnings] %d" % len(warnings))
    for w in warnings:
        print("  -", w)
else:
    print("no warnings")
