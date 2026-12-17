#!/usr/bin/env python3
"""无 GPU 的课程检查：源码证据、官方引文、课程结构与前端静态资源。"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
D = json.loads((ROOT / "data/course.json").read_text(encoding="utf-8"))
CONFIDENCE = {"源码支撑", "源码明确实现", "注释说明", "官方文档", "推断", "未确认"}
source_lines = {}
verified_refs = 0


def lines_for(project, rel):
    key = (project, rel)
    if key not in source_lines:
        spec = F["repos"][project]
        repo = Path(spec["folder"]).resolve()
        path = (repo / rel).resolve()
        assert repo == path or repo in path.parents, (project, rel)
        source_lines[key] = path.read_text(encoding="utf-8").splitlines()
    return source_lines[key]


def verify_ref(ref):
    """验证一个课程引用；官方文档与本地固定提交采用不同口径。"""
    global verified_refs
    project = ref["project"]
    if project == "nvidia":
        official = next(x for x in F["official"] if x["url"] == ref["url"])
        assert ref["line"] == 0, ref
        assert ref["loc"] == official["section"], ref
        assert ref["text"] in official["quotes"].values(), ref
        verified_refs += 1
        return

    spec = F["repos"][project]
    rel, marker = ref["loc"].rsplit(":", 1)
    assert rel == ref["file"], ref
    line = ref["line"]
    assert isinstance(line, int) and line > 0, ref
    source = lines_for(project, rel)
    assert line <= len(source), ref
    actual = source[line - 1]
    if marker.isdigit():
        assert int(marker) == line, ref
    else:
        assert marker in actual, (ref, actual)
    if ref.get("text") and "（" not in ref["text"]:
        assert ref["text"] in actual.strip(), (ref, actual)
    expected = f"{spec['url']}/blob/{spec['commit']}/{rel}#L{line}"
    assert ref["url"] == expected, ref
    verified_refs += 1


def walk_refs(value):
    if isinstance(value, dict):
        if {"project", "file", "line", "loc", "url"} <= value.keys():
            verify_ref(value)
        for child in value.values():
            walk_refs(child)
    elif isinstance(value, list):
        for child in value:
            walk_refs(child)


# 固定源码基线与扫描锚点。
for project, spec in F["repos"].items():
    actual = subprocess.check_output(
        ["git", "-C", spec["folder"], "rev-parse", "HEAD"], text=True
    ).strip()
    assert actual == spec["commit"], (project, actual, spec["commit"])
for key, anchors in F["anchors"].items():
    project, rel = key.split(":", 1)
    spec = F["repos"][project]
    for row in anchors.values():
        verify_ref({
            **row,
            "loc": f"{rel}:{row['line']}",
            "url": f"{spec['url']}/blob/{spec['commit']}/{rel}#L{row['line']}",
        })

# 课程规模与九个模块的六项必备内容。
assert len(D["steps"]) == 18
assert [x["id"] for x in D["steps"]] == list(range(18))
assert {x["path"] for x in D["steps"]} == {"both", "dense", "moe"}
assert any(x["quick"] for x in D["steps"])
assert len(D["modules"]) == 9
assert [m["id"] for m in D["modules"]] == [f"m{i}" for i in range(1, 10)]
assert len(D["parameters"]) == 28
assert len(D["structures"]) == 5
assert sum(len(s["fields"]) for s in D["structures"]) == D["meta"]["fieldCount"] == 33
assert len(D["glossary"]) == 45
assert len(D["checks"]) == 40
assert len(D["conditionals"]) == 1 and D["conditionals"][0]["enabled"] is False
assert len(D["meta"]["official"]) == 2
assert D["meta"]["anchorCount"] == sum(len(x) for x in F["anchors"].values())
for step in D["steps"]:
    assert step["path"] in {"both", "dense", "moe"}
    assert isinstance(step["quick"], bool)
    assert step["confidence"] in CONFIDENCE
    for key in ("title", "actor", "input", "process", "output", "analogy"):
        assert step[key], (step["id"], key)
    assert step["refs"], step["id"]
for module in D["modules"]:
    for key in (
        "analogy", "definition", "claims", "files", "params", "flow",
        "why", "whyRefs", "pitfall", "pitfallRefs",
    ):
        assert module[key], (module["id"], key)
    for claim in module["claims"]:
        assert claim["confidence"] in CONFIDENCE and claim["refs"], claim
for check in D["checks"]:
    assert check["confidence"] in CONFIDENCE and check["claim"]
    if check["confidence"] != "未确认":
        assert check["refs"], check

# 参数、常量与结构字段必须仍位于扫描得到的源码行。
for row in D["parameters"] + D["constants"]:
    actual = lines_for(row["project"], row["file"])[row["line"] - 1]
    assert row["name"] in actual, (row["name"], actual)
    assert isinstance(row["default"], str) and row["default"], row
for structure in D["structures"]:
    actual = lines_for(structure["project"], structure["file"])[structure["line"] - 1]
    assert structure["name"] in actual, (structure["name"], actual)
    for field in structure["fields"]:
        actual = lines_for(field["project"], field["file"])[field["line"] - 1]
        assert field["name"] in actual, (field["name"], actual)
        assert isinstance(field["default"], str) and field["default"], field

# 官方文档元数据与引文必须来自扫描结果，而不是正文另写一份。
assert D["meta"]["official"] == F["official"]
for doc in F["official"]:
    assert doc["url"].startswith("https://docs.nvidia.com/")
    assert len(doc["quotes"]) >= 3
    assert all(isinstance(q, str) and len(q) > 30 for q in doc["quotes"].values())

# 所有引用递归走同一验证器，覆盖步骤、模块、诊断数据所引用的 checks 等。
walk_refs(D["steps"])
walk_refs(D["modules"])
walk_refs(D["parameters"])
walk_refs(D["constants"])
walk_refs(D["structures"])
walk_refs(D["conditionals"])
walk_refs(D["checks"])

# data.js 必须与 course.json 完全一致；页面不依赖任何外部 JS/CSS。
js = (ROOT / "assets/data.js").read_text(encoding="utf-8")
prefix = "window.DENSE_MOE_COURSE = "
assert js.startswith(prefix) and js.endswith(";\n")
assert json.loads(js.removeprefix(prefix).removesuffix(";\n")) == D
html = (ROOT / "index.html").read_text(encoding="utf-8")
for asset in ("assets/style.css", "assets/data.js", "assets/app.js"):
    assert asset in html and (ROOT / asset).is_file(), asset
assert not re.search(r"(?:src|href)=[\"']https?://[^\"']+\.(?:js|css)(?:\?[^\"']*)?[\"']", html)
app = (ROOT / "assets/app.js").read_text(encoding="utf-8")
for token in (
    "function archSVG", "function renderPlayer", "function routeModel",
    "function updateFlops", "function updateMemory", "function renderDiagnosis",
    "function renderParams", "function renderTerms", "function renderChecks",
    "function initTheme", "prefers-color-scheme", "hashchange",
):
    assert token in app, token
css = (ROOT / "assets/style.css").read_text(encoding="utf-8")
for token in ('[data-theme="dark"]', "@media (max-width: 980px)", "@media (max-width: 560px)", "prefers-reduced-motion"):
    assert token in css, token
subprocess.run(["node", "--check", str(ROOT / "assets/data.js")], check=True)
subprocess.run(["node", "--check", str(ROOT / "assets/app.js")], check=True)
subprocess.run(["node", "--check", str(ROOT / "tools/check_ui.js")], check=True)
subprocess.run(["node", str(ROOT / "tools/check_ui.js")], check=True)

print(json.dumps({
    "status": "PASS",
    "repos": len(F["repos"]),
    "anchors": D["meta"]["anchorCount"],
    "verified_refs": verified_refs,
    "steps": len(D["steps"]),
    "modules": len(D["modules"]),
    "parameters": len(D["parameters"]),
    "structures": len(D["structures"]),
    "fields": D["meta"]["fieldCount"],
    "glossary": len(D["glossary"]),
    "checks": len(D["checks"]),
    "official_documents": len(F["official"]),
    "javascript": "syntax OK",
    "ui": "18 routes and interactions PASS",
    "external_assets": 0,
}, ensure_ascii=False))
