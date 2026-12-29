#!/usr/bin/env python3
"""把 content_modules.py / content_pack.py 与 facts.json 装配成 course.json 和 assets/data.js。

- 所有引用来自 facts.json 的锚点，不手抄行号；
- 结构体浏览器、参数手册的默认值/文件/行号直接取自 facts.json；
- 输出 course.json（供校验）与 data.js（供页面 window.COURSE 使用）。
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import content_modules as CM  # noqa: E402
import content_pack as CP  # noqa: E402

FACTS = json.load(open(os.path.join(ROOT, "data", "facts.json"), encoding="utf-8"))
ANCHORS = {a["id"]: a for a in FACTS["anchors"]}
REPOS = FACTS["repos"]

CREDIBILITY = [
    {"id": "source", "name": "源码明确实现", "desc": "该行代码直接实现所述行为；行号由 tools/scan.py 定位并回读校验。"},
    {"id": "comment", "name": "注释/文档字符串说明", "desc": "源码注释或 docstring 的原话，需与实现一起看。"},
    {"id": "docs", "name": "官方文档/公开资料", "desc": "来自官方文档或公开资料的通用事实，不依赖本仓库行号。"},
    {"id": "infer", "name": "推断", "desc": "由源码机制或通用公式推导，不是代码直接保证；文中会标「推断」。"},
    {"id": "unconfirmed", "name": "未在源码中确认", "desc": "本次扫描无法从源码确认，只作为面试讨论项，不能当结论背。"},
]


def display(aid: str) -> str:
    a = ANCHORS[aid]
    line = a.get("line")
    return f"{a['path']}:{line}" if line else a["path"]


def cite(*aids: str) -> str:
    """返回可行内联的引用 chip（HTML）。"""
    out = []
    for aid in aids:
        if aid not in ANCHORS:
            raise KeyError(f"unknown anchor id: {aid}")
        a = ANCHORS[aid]
        out.append(
            f'<span class="cite" data-a="{aid}" tabindex="0">{display(aid)}'
            f'<em>{a["symbol"] or a["path"]}</em></span>'
        )
    return " ".join(out)


# 允许 content 文件里用 {C('id1','id2')} 写引用
SAFE_GLOBALS = {"C": cite, "A": display}


def render(obj):
    """递归把字符串里 {C(...)} 替换成引用 chip。"""
    if isinstance(obj, str):
        if "{C(" not in obj:
            return obj

        def repl(m):
            args = [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
            return cite(*args)

        return re.sub(r"\{C\(([^}]*)\)\}", repl, obj)
    if isinstance(obj, list):
        return [render(x) for x in obj]
    if isinstance(obj, dict):
        return {k: render(v) for k, v in obj.items()}
    return obj


def build_anchors():
    out = {}
    for aid, a in ANCHORS.items():
        r = REPOS.get(a["repo"], {})
        out[aid] = {
            "id": aid, "repo": a["repo"], "repoDir": r.get("dir", ""),
            "commit": r.get("commit", ""), "datetime": r.get("date", ""),
            "path": a["path"], "line": a.get("line"), "symbol": a.get("symbol", ""),
            "kind": a["kind"], "snippet": a.get("snippet", ""), "display": display(aid),
        }
    return out


def build_structs():
    out = {}
    for cls, s in FACTS["structs"].items():
        out[cls] = {
            "name": cls, "file": s.get("file", ""), "repo": s.get("repo", ""),
            "line": s.get("line"), "doc": s.get("doc", ""), "error": s.get("error"),
            "fields": [
                {"name": f["name"], "type": f["type"], "default": f["default"],
                 "line": f["line"], "doc": f["doc"]}
                for f in s.get("fields", [])
            ],
        }
    return out


def build_params():
    """参数手册：默认值一律来自 facts.json；人工只写讲解与标签。"""
    vllm_fields = {}
    for cls, s in FACTS["structs"].items():
        for f in s.get("fields", []):
            vllm_fields[(cls, f["name"])] = dict(f, file=s["file"], cls=cls)
    sg_fields = {f["name"]: f for f in FACTS["sglang_fields"]}

    params, errors = [], []
    for i, spec in enumerate(CP.PARAM_SPECS, 1):
        name, src, tags, impact, summary, interview, trap = spec[:7]
        extra = spec[7] if len(spec) > 7 and spec[7] else {}
        if src[0] == "sglang":
            f = sg_fields.get(src[1])
            if not f:
                errors.append(f"param {name}: sglang field {src[1]} not scanned")
                continue
            project, file, line, default = "SGLang", f["file"], f["line"], f["default"]
            doc = f["doc"]
        else:
            f = vllm_fields.get(tuple(src))
            if not f:
                errors.append(f"param {name}: vllm field {src} not scanned")
                continue
            project, file, line, default = "vLLM", f["file"], f["line"], f["default"]
            doc = f["doc"]
        resolved = extra.get("resolved")
        resolved_anchor = extra.get("resolved_anchor")
        params.append({
            "id": f"p{i:02d}", "name": name, "project": project, "cls": src[0] if src[0] != "sglang" else "Schedule/ServerArgs 字段",
            "file": file, "line": line, "default": default, "resolved": resolved,
            "resolved_display": display(resolved_anchor) if resolved_anchor else None,
            "resolved_snippet": ANCHORS[resolved_anchor]["snippet"] if resolved_anchor else None,
            "doc": doc, "tags": tags, "impact": impact,
            "summary": summary, "interview": interview, "trap": trap,
            "credibility": "source",
        })
    if errors:
        raise SystemExit("\n".join(errors))
    return params


def main():
    anchors = build_anchors()
    structs = build_structs()
    params = build_params()

    modules = render(CM.MODULES)
    steps = render(CM.build_steps(cite))
    fast_steps = render(CM.build_fast_steps(cite))

    # 给模块补上关键文件（锚点对象），让页面直接展示文件名/行号/原话
    for m in modules:
        m["files"] = [
            dict(anchors[aid], note=note) for aid, note in m.get("fileNotes", [])
        ]

    qbank = render(CP.QBANK)
    for q in qbank:
        q["anchors"] = [anchors[a] for a in q.get("anchorIds", [])]

    checks = render(CP.CHECKS)

    meta = {
        "slug": "ai-infra-interview",
        "title": "AI Infra 中级工程师面试通关课",
        "subtitle": "30W 档位 · 知识地图 × 高频追问 × 答题技巧",
        "description": "面向 AI Infra 中级岗（约 30 万/年）的交互式面试备考课程：可点击技术栈全景图、一次推理请求 16 步慢路径 / 8 步热路径动画、9 个知识模块、60 道高频题、52 个源码级参数、10 个结构体浏览器（365 个字段）、4 个面试计算器、69 条术语与 42 条可信度自检。基于本地 10 个仓库固定提交，行号与默认值由脚本扫描并校验。",
        "version": "v1.0",
        "generated_at": FACTS["generated_at"],
        "anchors": anchors,
        "credibility": CREDIBILITY,
        "repos": [
            {"key": k, **{kk: vv for kk, vv in v.items() if kk != "dir"}}
            for k, v in REPOS.items()
        ],
        "counts": {
            "anchors": len(anchors), "modules": len(modules), "steps": len(steps),
            "fastSteps": len(fast_steps), "questions": len(qbank), "params": len(params),
            "structs": len(structs), "structFields": sum(len(s["fields"]) for s in structs.values()),
            "glossary": len(CP.GLOSSARY), "checks": len(checks),
            "sglangFields": len(FACTS["sglang_fields"]), "calculators": len(CP.CALCULATORS),
        },
    }

    nav = [
        {"id": "overview", "label": "全景图", "en": "Overview"},
        {"id": "tips", "label": "面试作战室", "en": "Interview Playbook"},
        {"id": "flow", "label": "主流程动画", "en": "Request Flow"},
        {"id": "modules", "label": "九大知识模块", "en": "Modules"},
        {"id": "tools", "label": "面试计算器", "en": "Calculators"},
        {"id": "params", "label": "参数手册", "en": "Parameters"},
        {"id": "structs", "label": "结构体浏览器", "en": "Structures"},
        {"id": "qbank", "label": "高频题库", "en": "Question Bank"},
        {"id": "glossary", "label": "术语表", "en": "Glossary"},
        {"id": "checks", "label": "自检清单", "en": "Checks"},
    ]

    course = {
        "meta": meta,
        "nav": nav,
        "arch": render(CM.ARCH),
        "steps": steps,
        "fastPath": {"label": "热路径 · 前缀命中 + CUDA Graph 回放", "steps": fast_steps},
        "slowPath": {"label": "冷路径 · 首次请求 + chunked prefill", "steps": steps},
        "paths": CM.PATHS,
        "modules": modules,
        "params": params,
        "structs": structs,
        "glossary": CP.GLOSSARY,
        "qbank": qbank,
        "qbankMeta": CP.QBANK_META,
        "checks": checks,
        "tips": render(CP.TIPS),
        "calculators": CP.CALCULATORS,
        "roadmap": CM.ROADMAP,
    }

    # 校验所有 cite 的 data-a 都能在 anchors 里找到
    blob = json.dumps(course, ensure_ascii=False)
    used = set(re.findall(r'data-a=\\?"([^"\\]+)', blob))
    missing = sorted(a for a in used if a not in anchors)
    if missing:
        raise SystemExit("unknown anchor ids in content: " + ", ".join(missing))

    with open(os.path.join(ROOT, "data", "course.json"), "w", encoding="utf-8") as f:
        json.dump(course, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "assets", "data.js"), "w", encoding="utf-8") as f:
        f.write("/* 自动生成：tools/build_data.py，请勿手改 */\n")
        f.write("window.COURSE = ")
        json.dump(course, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    print("course.json + data.js written")
    print("counts:", course["meta"]["counts"])
    print("citations used:", len(used), "/ anchors:", len(anchors))
    return 0


if __name__ == "__main__":
    sys.exit(main())
