#!/usr/bin/env python3
"""课程静态自检：检查产物是否齐全、数据结构是否完整、引用是否有原文、页面骨架是否匹配。"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COURSE = HERE.parent


def fail(errors: list[str], msg: str) -> None:
    errors.append(msg)


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    required = ["index.html", "assets/style.css", "assets/app.js", "assets/data.js",
                "data/facts.json", "data/course.json", "tools/scan.py", "tools/refs.py",
                "tools/content.py", "tools/build_data.py", "labs/Makefile",
                "labs/stack_demo.c", "labs/heap_demo.c", "labs/build/stack_demo.s",
                "labs/build/stack_demo_canary.s"]
    for rel in required:
        if not (COURSE / rel).exists():
            fail(errors, f"missing file: {rel}")

    data = json.loads((COURSE / "data" / "course.json").read_text(encoding="utf-8"))
    html = (COURSE / "index.html").read_text(encoding="utf-8")
    js = (COURSE / "assets" / "app.js").read_text(encoding="utf-8")
    data_js = (COURSE / "assets" / "data.js").read_text(encoding="utf-8")

    # 1. data.js 形式
    if not data_js.startswith("/*") or "window.PWN_COURSE = " not in data_js or not data_js.rstrip().endswith(";"):
        fail(errors, "assets/data.js does not look like a generated window.PWN_COURSE bundle")
    if '"__PLACEHOLDER__"' in data_js:
        fail(errors, "template placeholder left in data.js")

    def content_strings(node, skip_code=False):
        if isinstance(node, dict):
            if "loc" in node and "code" in node:
                return
            for k, v in node.items():
                if k == "code":
                    continue
                yield from content_strings(v)
        elif isinstance(node, list):
            for v in node:
                yield from content_strings(v)
        elif isinstance(node, str):
            yield node

    for s in content_strings(data):
        if "{{" in s or "}}" in s:
            fail(errors, f"template placeholder in content: {s[:60]!r}")
            break

    # 2. 页面 id 与数据 pages 对应
    page_ids = [p["id"] for p in data["pages"]]
    for pid in page_ids:
        if f'id="{pid}"' not in html:
            fail(errors, f"index.html missing section #{pid}")
    if page_ids[:1] != ["p0"] or page_ids[-4:] != ["p10", "p11", "p12", "p13"]:
        fail(errors, f"unexpected page order: {page_ids}")

    # 3. 模块六件事
    nmods = 0
    for m in data["modules"]:
        nmods += 1
        for key in ("purpose", "analogy", "definition", "files", "paramNames", "flow", "why", "pitfalls"):
            if not m.get(key):
                fail(errors, f"module {m.get('id')} missing {key}")
        if not m.get("files") or not any(f.get("refs") for f in m["files"]):
            fail(errors, f"module {m['id']} files have no refs")
        if len(m.get("flow", [])) < 4:
            fail(errors, f"module {m['id']} flow too short")
        for s in m["flow"]:
            if not s.get("refs"):
                fail(errors, f"module {m['id']} flow step without refs: {s.get('text','')[:30]}")
        for p in m["pitfalls"]:
            if not p.strip():
                fail(errors, f"module {m['id']} empty pitfall")
    if nmods != 9:
        fail(errors, f"expected 9 modules, got {nmods}")

    # 4. flows
    if len(data["flows"]) < 4:
        fail(errors, "expected at least 4 flow routes")
    kinds = set()
    for f in data["flows"]:
        if len(f["modes"]) < 2:
            fail(errors, f"route {f['id']} should have fast/slow variants")
        for md in f["modes"]:
            kinds.add(md["kind"])
            if len(md["steps"]) < 3:
                fail(errors, f"flow {f['id']}/{md['id']} too short")
            for s in md["steps"]:
                if not s.get("refs"):
                    fail(errors, f"flow step without refs: {f['id']}/{md['id']}/{s['title']}")
    if "fast" not in kinds or "slow" not in kinds:
        fail(errors, f"flow modes missing fast/slow kinds: {kinds}")

    # 5. structs / params
    ids = {s["id"] for s in data["structs"]}
    for need in ("glibc-2.35:malloc_chunk", "glibc-2.35:malloc_state", "glibc-2.35:malloc_par",
                 "glibc-2.35:tcache_entry", "glibc-2.35:tcache_perthread_struct",
                 "glibc-2.31:tcache_entry", "stack_frame_noCanary", "stack_frame_canary"):
        if need not in ids:
            fail(errors, f"missing struct {need}")
    for s in data["structs"]:
        if not s.get("fields"):
            fail(errors, f"struct {s['id']} has no fields")
        for fl in s["fields"]:
            if "offset" not in fl or "size" not in fl:
                fail(errors, f"struct {s['id']} field {fl.get('name')} missing offset/size")
            if not fl.get("ref"):
                fail(errors, f"struct {s['id']} field {fl.get('name')} missing source ref")
    pnames = {p["name"] for p in data["params"]}
    for m in data["modules"]:
        for n in m["paramNames"]:
            if n not in pnames:
                fail(errors, f"module {m['id']} references unknown param {n}")
    for p in data["params"] + data["scannedParams"]:
        if not p.get("refs") and "未在源码中确认" not in (p.get("source") or ""):
            fail(errors, f"param {p['name']} missing refs")
        if p.get("source") is None:
            fail(errors, f"param {p['name']} missing source credibility")
    if len(data["params"]) < 20:
        warnings.append(f"curated params only {len(data['params'])}")

    # 6. glossary / checks / repos
    if len(data["glossary"]) < 25:
        fail(errors, f"glossary too short: {len(data['glossary'])}")
    for g in data["glossary"]:
        if not g.get("term") or not g.get("desc"):
            fail(errors, "glossary item missing term/desc")
    verdicts = set()
    for c in data["checks"]:
        verdicts.add(c["verdict"])
        if not c.get("item") or not c.get("basis"):
            fail(errors, "check item missing item/basis")
    joined = " | ".join(verdicts)
    for need in ("源码明确", "注释说明", "推断", "未确认"):
        if need not in joined:
            fail(errors, f"self-check verdict category missing: {need}")
    if len(data["repos"]) < 4:
        fail(errors, "repos baseline incomplete")

    # 7. 所有引用含 loc 与原文
    def walk_refs(node, path="root"):
        if isinstance(node, dict):
            if "loc" in node and "code" in node and "repo" in node:
                if not node["code"].strip():
                    fail(errors, f"empty code in ref at {path}: {node['loc']}")
                if ":" not in node["loc"]:
                    fail(errors, f"bad loc at {path}: {node['loc']}")
                yield node
                return
            for k, v in node.items():
                yield from walk_refs(v, f"{path}.{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from walk_refs(v, f"{path}[{i}]")

    all_refs = list(walk_refs(data))
    if len(all_refs) < 300:
        warnings.append(f"only {len(all_refs)} refs serialized (duplicates aside)")
    if not any(r["repo"] == "course" for r in all_refs):
        fail(errors, "no course-local refs found")
    if not any(r["repo"] == "how2heap" for r in all_refs):
        fail(errors, "no how2heap refs found")
    for repo in ("glibc-2.35", "glibc-2.31"):
        if not any(r["repo"] == repo for r in all_refs):
            fail(errors, f"no {repo} refs found")

    # 8. HTML/JS 关键功能
    checks_html = [
        ("panorama", "panoSvg"),
        ("flowPanel", "flowPanel"),
        ("sourceDialog", "sourceDialog"),
        ("themeBtn", "themeBtn"),
        ("structs page", "structTabs"),
        ("params search", "paramSearch"),
        ("glossary search", "glossSearch"),
    ]
    for name, needle in checks_html:
        if needle not in html and needle not in js:
            fail(errors, f"feature anchor missing in html/js: {name} ({needle})")
    for needle in ("renderHome", "renderModule", "renderFlow", "renderStructs", "renderParams", "renderGlossary", "renderAudit", "openRef", "showPage"):
        if f"function {needle}" not in js and f"function {needle}(" not in js:
            fail(errors, f"app.js missing function {needle}")
    for needle in ("data-goto", "data-ref", "data-param", "data-route", "data-mode", "data-step"):
        if needle not in js:
            fail(errors, f"app.js missing delegate attribute {needle}")
    if "localStorage" not in js:
        fail(errors, "theme persistence (localStorage) missing")
    if "@media" not in (COURSE / "assets" / "style.css").read_text(encoding="utf-8"):
        fail(errors, "style.css has no responsive media queries")

    # 9. JS syntax check
    node = shutil.which("node")
    if node:
        for f in ("assets/app.js", "assets/data.js"):
            r = subprocess.run([node, "--check", str(COURSE / f)], capture_output=True, text=True)
            if r.returncode != 0:
                fail(errors, f"node --check failed for {f}: {r.stderr.strip()[:300]}")
        r = subprocess.run([node, "-e",
                            "global.window={};require(process.argv[1]);"
                            "const D=window.PWN_COURSE;"
                            "if(!D||!D.modules||D.modules.length!==9)process.exit(3);"
                            "if(!D.flows.every(f=>f.modes.length>=2))process.exit(4);"
                            "console.log('data.js ok:', D.modules.length,'modules', D.meta.counts.refs,'refs');",
                            str(COURSE / "assets" / "data.js")], capture_output=True, text=True)
        if r.returncode != 0:
            fail(errors, f"data.js load check failed: {r.stderr.strip()[:300]} {r.stdout.strip()[:200]}")
        else:
            print(r.stdout.strip())
    else:
        warnings.append("node not found; skipped JS syntax check")

    # 10. 报告
    print(f"course: {COURSE}")
    print(f"pages: {len(page_ids)}  modules: {nmods}  flows: {len(data['flows'])}  "
          f"flowModes: {sum(len(f['modes']) for f in data['flows'])}  "
          f"flowSteps: {sum(len(md['steps']) for f in data['flows'] for md in f['modes'])}")
    print(f"structs: {len(data['structs'])}  params: {len(data['params'])} + {len(data['scannedParams'])} scanned  "
          f"glossary: {len(data['glossary'])}  checks: {len(data['checks'])}  refs(serialized): {len(all_refs)}")
    print(f"checks verdicts: {data['meta']['verdicts']}")
    for w in warnings:
        print("WARN:", w)
    if errors:
        print(f"\nFAILED with {len(errors)} error(s):")
        for e in errors:
            print(" -", e)
        return 1
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
