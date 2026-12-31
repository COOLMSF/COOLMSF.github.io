#!/usr/bin/env python3
"""装配脚本：facts.json（扫描事实）+ content.py（讲解与引用）→ assets/data.js / data/course.json。

所有引用在装配期由 refs.py 回读原文件校验锚文本；任何锚点不匹配都会让本脚本失败。
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
COURSE = HERE.parent
sys.path.insert(0, str(HERE))

from refs import Ctx  # noqa: E402
import content  # noqa: E402


def main() -> int:
    facts_path = COURSE / "data" / "facts.json"
    facts = json.loads(facts_path.read_text(encoding="utf-8"))
    C = Ctx(facts)

    flows = content.build_flows(C)
    structs = content.build_structs(C)
    params = content.build_params(C)
    scanned = content.build_scanned_params(C)
    modules = content.build_modules(C)
    glossary = content.build_glossary(C)
    checks = content.build_checks(C)
    repos = content.build_repos(facts)

    param_names = {p["name"] for p in params}
    missing = {}
    for m in modules:
        bad = [n for n in m.get("paramNames", []) if n not in param_names]
        if bad:
            missing[m["id"]] = bad
    if missing:
        raise SystemExit(f"module paramNames not found in params: {missing}")

    courses = {
        "p0": "p0", "p10": "p10", "p11": "p11", "p12": "p12", "p13": "p13",
    }
    pages = [
        {"id": "p0", "kind": "home", "label": "全景地图", "short": "地图"},
        *[{"id": m["id"], "kind": "module", "label": f'{m["n"]} · {m["title"]}', "short": m["n"]} for m in modules],
        {"id": "p10", "kind": "structs", "label": "结构体浏览器", "short": "结构"},
        {"id": "p11", "kind": "params", "label": "参数手册", "short": "参数"},
        {"id": "p12", "kind": "glossary", "label": "术语表", "short": "术语"},
        {"id": "p13", "kind": "audit", "label": "源码基线与自检", "short": "自检"},
    ]

    verdict_counts: dict[str, int] = {}
    for c in checks:
        verdict_counts[c["verdict"]] = verdict_counts.get(c["verdict"], 0) + 1

    ref_total = C.ref_count
    data = {
        "meta": {
            "title": "Pwn 溢出课：栈溢出与堆溢出全景",
            "subtitle": "从 x86-64 栈帧到 glibc 2.35 ptmalloc2：用源码与真实汇编建立心智模型",
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "factsGeneratedAt": facts.get("generatedAt"),
            "counts": {
                "modules": len(modules), "flows": len(flows),
                "flowModes": sum(len(f["modes"]) for f in flows),
                "flowSteps": sum(len(md["steps"]) for f in flows for md in f["modes"]),
                "structs": len(structs), "params": len(params), "scannedParams": len(scanned),
                "glossary": len(glossary), "checks": len(checks), "repos": len(repos),
                "refs": ref_total, "factsConstants": len(facts.get("constants", [])),
                "h2hReadmeRows": len(facts.get("how2heap", {}).get("readme", [])),
                "h2hFiles": len(facts.get("how2heap", {}).get("files", [])),
            },
            "verdicts": verdict_counts,
        },
        "pages": pages,
        "criteria": content.PARAM_CRITERIA,
        "modules": modules,
        "flows": flows,
        "structs": structs,
        "params": params,
        "scannedParams": scanned,
        "glossary": glossary,
        "checks": checks,
        "repos": repos,
        "facts": {
            "generatedAt": facts.get("generatedAt"),
            "sources": facts.get("sources"),
            "constants": facts.get("constants", []),
            "functions": facts.get("functions", []),
            "asm": facts.get("asm", {}),
            "how2heap": {
                "commit": facts.get("how2heap", {}).get("commit"),
                "readme": facts.get("how2heap", {}).get("readme", []),
                "files": facts.get("how2heap", {}).get("files", []),
            },
            "diffChecks": facts.get("diffChecks", {}),
        },
    }

    course_json = COURSE / "data" / "course.json"
    course_json.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    js = "/* 由 tools/build_data.py 自动生成；请勿手改。数据源：data/facts.json + tools/content.py */\n"
    js += "window.PWN_COURSE = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (COURSE / "assets" / "data.js").write_text(js, encoding="utf-8")

    print("modules:", len(modules), "flows:", len(flows), "modes:", data["meta"]["counts"]["flowModes"],
          "steps:", data["meta"]["counts"]["flowSteps"])
    print("structs:", len(structs), "params:", len(params), "+", len(scanned), "scanned")
    print("glossary:", len(glossary), "checks:", len(checks), verdict_counts, "refs:", ref_total)
    print("wrote:", course_json, "and assets/data.js")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
