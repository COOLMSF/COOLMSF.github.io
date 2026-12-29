#!/usr/bin/env python3
"""把高级课的内容文件与 facts.json 装配成 data/course.json 和 assets/data.js。

与中级课的差别：
- 除本地源码锚点 {C('anchor')} 外，支持外部资料引用 {R('ref_id')}（论文 / 官方文档 / 开源仓库 / 工程博客）；
- 外部引用的链接、机构、年份来自 tools/content_refs.py，不手抄进正文；
- 构建期校验：所有锚点 id、ref id、模块 / 步骤 / 题目结构与计数。
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import content_refs as CR  # noqa: E402
import content_flow as CF  # noqa: E402
import content_modules_a as MA  # noqa: E402
import content_modules_b as MB  # noqa: E402
import content_params as CP  # noqa: E402
import content_calc as CC  # noqa: E402
import content_tips as CT  # noqa: E402
import content_qbank as CQ  # noqa: E402
import content_glossary as CG  # noqa: E402

FACTS = json.load(open(os.path.join(ROOT, "data", "facts.json"), encoding="utf-8"))
ANCHORS = {a["id"]: a for a in FACTS["anchors"]}
REPOS = FACTS["repos"]
REF_BY_ID = {r["id"]: r for r in CR.REFS}

CREDIBILITY = [
    {"id": "source", "name": "源码明确实现", "desc": "该行代码直接实现所述行为；行号由 tools/scan.py 定位并由 tools/check_course.py 回读校验。"},
    {"id": "comment", "name": "注释/文档字符串说明", "desc": "源码注释或 docstring 的原话，需与实现一起看。"},
    {"id": "docs", "name": "官方文档 / 公开资料", "desc": "来自官方文档、论文或公开博客的事实；外链可查，不冒充本仓库源码结论。"},
    {"id": "infer", "name": "推断", "desc": "由源码机制或通用公式推导（如 roofline、MFU、投机加速比），文中会标「推断」。"},
    {"id": "unconfirmed", "name": "未在源码中确认", "desc": "本次扫描无法从源码确认，只作为面试讨论项，不能当结论背。"},
]


def display(aid: str) -> str:
    a = ANCHORS[aid]
    line = a.get("line")
    return f"{a['path']}:{line}" if line else a["path"]


def cite(*aids: str) -> str:
    """返回可行内联的源码引用 chip（HTML）。"""
    out = []
    for aid in aids:
        if aid not in ANCHORS:
            raise KeyError(f"unknown anchor id: {aid}")
        a = ANCHORS[aid]
        out.append(
            f'<span class="cite" data-a="{aid}" tabindex="0">{display(aid)}'
            f'<em>{html.escape(a["symbol"] or a["path"])}</em></span>'
        )
    return " ".join(out)


def ref(*rids: str) -> str:
    """返回外链 chip（HTML）：论文 / 文档 / 仓库 / 博客，新窗口打开。"""
    out = []
    for rid in rids:
        r = REF_BY_ID.get(rid)
        if not r:
            raise KeyError(f"unknown ref id: {rid}")
        kind = CR.KIND_LABEL.get(r["kind"], r["kind"])
        label = r.get("label") or kind
        out.append(
            f'<a class="refchip" href="{html.escape(r["url"], quote=True)}" target="_blank" rel="noopener" '
            f'title="{html.escape(r["title"], quote=True)}">{html.escape(kind)} · {html.escape(r["org"])} · '
            f'{html.escape(label)}<em>{html.escape(r["title"])}</em></a>'
        )
    return " ".join(out)


# 允许 content 文件里用 {C('id1','id2')} / {R('rid')} 写引用
SAFE_GLOBALS = {"C": cite, "R": ref, "A": display}

RE_C = re.compile(r"\{C\(([^}]*)\)\}")
RE_R = re.compile(r"\{R\(([^}]*)\)\}")


def render(obj):
    """递归把字符串里 {C(...)} 与 {R(...)} 渲染成引用 chip。"""
    if isinstance(obj, str):
        if "{C(" in obj:
            def repl_c(m):
                args = [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
                return cite(*args)
            obj = RE_C.sub(repl_c, obj)
        if "{R(" in obj:
            def repl_r(m):
                args = [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
                return ref(*args)
            obj = RE_R.sub(repl_r, obj)
        return obj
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
            cls = "Schedule/ServerArgs 字段"
        else:
            f = vllm_fields.get(tuple(src))
            if not f:
                errors.append(f"param {name}: vllm field {src} not scanned")
                continue
            project, file, line, default = "vLLM", f["file"], f["line"], f["default"]
            doc = f["doc"]
            cls = src[0]
        resolved = extra.get("resolved")
        resolved_anchor = extra.get("resolved_anchor")
        if resolved_anchor and resolved_anchor not in ANCHORS:
            errors.append(f"param {name}: resolved_anchor {resolved_anchor} not found")
            continue
        params.append({
            "id": f"p{i:02d}", "name": name, "project": project, "cls": cls,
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


def build_refs():
    out = []
    for r in CR.REFS:
        out.append({
            "id": r["id"], "kind": r["kind"],
            "kindLabel": CR.KIND_LABEL.get(r["kind"], r["kind"]),
            "title": r["title"], "org": r["org"], "year": r.get("year", ""),
            "url": r["url"], "label": r.get("label") or "打开 ↗",
            "note": r.get("note", ""),
        })
    return out


def validate(module_list, steps, fast_steps, qbank, params, glossary, checks, tips, calcs):
    errs = []
    # 模块
    if len(module_list) != 10:
        errs.append(f"modules expected 10 got {len(module_list)}")
    need_m = ["id", "num", "title", "en", "tagline", "analogy", "definition", "role",
              "files", "paramNotes", "dataflow", "why", "pitfalls", "interview", "anchorIds", "cred"]
    for m in module_list:
        for k in need_m:
            if k not in m:
                errs.append(f"module {m.get('id')} missing {k}")
        for aid in m.get("anchorIds", []):
            if aid not in ANCHORS:
                errs.append(f"module {m.get('id')} unknown anchor {aid}")
        for f in m.get("files", []):
            if f["id"] not in ANCHORS:
                errs.append(f"module {m.get('id')} file unknown anchor {f['id']}")
    # 步骤
    for name, arr, want in (("steps", steps, 18), ("fastSteps", fast_steps, 8)):
        if len(arr) != want:
            errs.append(f"{name} expected {want} got {len(arr)}")
        for s in arr:
            for k in ("id", "title", "en", "input", "process", "output", "anchors", "ask", "answer", "trap", "cred"):
                if k not in s:
                    errs.append(f"{name} {s.get('id')} missing {k}")
            for aid in s.get("anchors", []):
                if aid not in ANCHORS:
                    errs.append(f"{name} {s.get('id')} unknown anchor {aid}")
    # 题库
    cats = set(CQ.QBANK_META["categories"])
    types = set(CQ.QBANK_META["types"])
    diffs = set(CQ.QBANK_META["diffs"])
    for q in qbank:
        if q["cat"] not in cats:
            errs.append(f"qbank {q['id']} bad cat {q['cat']}")
        if q["type"] not in types:
            errs.append(f"qbank {q['id']} bad type {q['type']}")
        if q["diff"] not in diffs:
            errs.append(f"qbank {q['id']} bad diff {q['diff']}")
        for aid in q.get("anchorIds", []):
            if aid not in ANCHORS:
                errs.append(f"qbank {q['id']} unknown anchor {aid}")
    # 术语 / 自检
    if len(glossary) < 80:
        errs.append(f"glossary too short: {len(glossary)}")
    ok_status = {"源码明确实现", "注释说明", "官方文档", "推断", "未确认"}
    for x in checks:
        if x.get("status") not in ok_status:
            errs.append(f"check bad status: {x.get('status')} :: {x.get('t', '')[:30]}")
    # 提示卡
    for k in ("profile", "rounds", "intro", "star", "frameworks", "followups", "coding",
              "askBack", "salary", "redFlags", "postmortem", "systemDesign", "judgment",
              "deepDive", "leveling"):
        if k not in tips:
            errs.append(f"tips missing {k}")
    # 计算器
    if len(calcs) != 6:
        errs.append(f"calculators expected 6 got {len(calcs)}")
    ids = [c["id"] for c in calcs]
    for want in ("roofline", "mfu", "pd", "spec", "xfer", "moe"):
        if want not in ids:
            errs.append(f"calculator missing {want}")
    if errs:
        raise SystemExit("build validation failed:\n  " + "\n  ".join(errs))


def main():
    anchors = build_anchors()
    structs = build_structs()
    params = build_params()
    refs = build_refs()

    module_list = render(MA.MODULES_A + MB.MODULES_B)
    for m in module_list:
        m["files"] = [dict(anchors[aid], note=note) for aid, note in m.get("fileNotes", [])]
        # 删除内部字段，避免体积
        m.pop("fileNotes", None)

    steps = render(CF.build_steps(cite, ref))
    fast_steps = render(CF.build_fast_steps(cite, ref))

    qbank = render(CQ.QBANK)
    for q in qbank:
        q["anchors"] = [anchors[a] for a in q.get("anchorIds", [])]

    checks = render(CG.CHECKS)
    tips = render(CT.TIPS)
    glossary = render(CG.GLOSSARY)
    calcs = render(CC.CALCULATORS)

    validate(module_list, steps, fast_steps, qbank, params, glossary, checks, tips, calcs)

    meta = {
        "slug": "ai-infra-interview-senior",
        "eyebrow": CF.EYEBROW,
        "title": "AI Infra 高级工程师面试通关课",
        "subtitle": "50W+ 档位 · 架构取舍 × 容量推演 × 系统设计",
        "description": "面向 AI Infra 高级岗（年薪 50W+ 档位）的交互式面试备考课程：六层技术栈全景图（36 个节点可点击）、一次推理的 18 步冷路径 / 8 步热循环动画、十大知识模块、66 道高频与压轴题、56 个源码级参数、6 个容量与性能计算器（roofline / MFU / PD 分离 / 投机解码 / KV 传输 / MoE 带宽）、102 条术语与 57 条可信度自检。源码锚点来自本地 10 个仓库固定提交，行号与默认值由脚本扫描并回读校验；论文、官方文档与工程博客以外部参考外链引用。",
        "version": "v1.0",
        "generated_at": FACTS["generated_at"],
        "howto": CF.HOWTO,
        "roadmapTitle": CF.ROADMAP_TITLE,
        "anchors": anchors,
        "refs": refs,
        "credibility": CREDIBILITY,
        "repos": [
            {"key": k, **{kk: vv for kk, vv in v.items() if kk != "dir"}}
            for k, v in REPOS.items()
        ],
        "counts": {
            "anchors": len(anchors), "refs": len(refs), "modules": len(module_list),
            "steps": len(steps), "fastSteps": len(fast_steps), "questions": len(qbank),
            "params": len(params), "structs": len(structs),
            "structFields": sum(len(s["fields"]) for s in structs.values()),
            "glossary": len(glossary), "checks": len(checks),
            "sglangFields": len(FACTS["sglang_fields"]), "calculators": len(calcs),
        },
    }

    nav = [
        {"id": "overview", "label": "全景图", "en": "Overview"},
        {"id": "tips", "label": "面试作战室", "en": "Interview Playbook"},
        {"id": "flow", "label": "主流程动画", "en": "Request Flow"},
        {"id": "modules", "label": "十大知识模块", "en": "Modules"},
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
        "arch": render(CF.ARCH),
        "steps": steps,
        "fastPath": {"label": "热循环 · 零开销调度 overlap + CUDA Graph 回放 + 投机校验", "steps": fast_steps},
        "slowPath": {"label": "冷路径 · 首次请求 + 长 prompt 分块 + 抢占与 KV 传输", "steps": steps},
        "paths": CF.PATHS,
        "modules": module_list,
        "params": params,
        "structs": structs,
        "glossary": glossary,
        "qbank": qbank,
        "qbankMeta": CQ.QBANK_META,
        "checks": checks,
        "tips": tips,
        "calculators": calcs,
        "roadmap": CF.ROADMAP,
    }

    # 校验所有 cite 的 data-a 都能在 anchors 里找到
    blob = json.dumps(course, ensure_ascii=False)
    used_anchors = set(re.findall(r'data-a=\\?"([^"\\]+)', blob))
    missing = sorted(a for a in used_anchors if a not in anchors)
    if missing:
        raise SystemExit("unknown anchor ids in content: " + ", ".join(missing))
    used_refs = set(re.findall(r'class=\\?"refchip\\?" href=\\?"([^"\\]+)', blob))
    ref_urls = {r["url"] for r in refs}
    missing_refs = sorted(u for u in used_refs if u not in ref_urls)
    if missing_refs:
        raise SystemExit("unknown ref urls in content: " + ", ".join(missing_refs))
    # 未渲染占位符检查
    left = re.findall(r"\{[CR]\('[^']*'\)\}", blob)
    if left:
        raise SystemExit("unrendered placeholders: " + ", ".join(sorted(set(left))[:10]))

    with open(os.path.join(ROOT, "data", "course.json"), "w", encoding="utf-8") as f:
        json.dump(course, f, ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, "assets", "data.js"), "w", encoding="utf-8") as f:
        f.write("/* 自动生成：tools/build_data.py，请勿手改 */\n")
        f.write("window.COURSE = ")
        json.dump(course, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    print("course.json + data.js written")
    print("counts:", meta["counts"])
    print("citations used:", len(used_anchors), "/ anchors:", len(anchors),
          "; ref links used:", len(used_refs), "/ refs:", len(refs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
