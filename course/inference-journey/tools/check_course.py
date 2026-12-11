#!/usr/bin/env python3
"""无 GPU 的课程检查：固定提交、源码行内容、引用、结构与脚本语法。"""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
D = json.loads((ROOT / "data/course.json").read_text(encoding="utf-8"))


def verify_ref(ref):
    spec = F["repos"][ref["project"]]
    repo = Path(spec["folder"])
    if "loc" in ref:
        file, symbol = ref["loc"].rsplit(":", 1)
        line = str(ref["line"])
        assert line.isdigit(), ref
        lines = (repo / file).read_text(encoding="utf-8").splitlines()
        assert 1 <= int(line) <= len(lines), ref
        if ref.get("text") and "（" not in ref["text"]:
            assert ref["text"] in lines[int(line) - 1], (ref, lines[int(line) - 1])
        if not symbol.isdigit():
            assert symbol in lines[int(line) - 1], (ref, lines[int(line) - 1])
    assert f"{spec['url']}/blob/{spec['commit']}/{ref['file']}#L{ref['line']}" == ref["url"], ref


for project, spec in F["repos"].items():
    actual = subprocess.check_output(["git", "-C", spec["folder"], "rev-parse", "HEAD"], text=True).strip()
    assert actual == spec["commit"], (project, actual)
assert len(D["steps"]) == 18 and [x["id"] for x in D["steps"]] == list(range(18))
assert len(D["modules"]) == 9
assert len([s for s in D["steps"] if s["fast"]]) == 3
assert len(D["parameters"]) == 21 and len(D["structures"]) == 4
assert sum(len(s["fields"]) for s in D["structures"]) == 25
assert len(D["glossary"]) == 30 and len(D["checks"]) == 36
assert len(D["conditionals"]) == 1 and D["conditionals"][0]["enabled"] is False
for p in D["parameters"]:
    verify_ref(p)
    assert p["name"] in (Path(F["repos"][p["project"]]["folder"]) / p["file"]).read_text(encoding="utf-8").splitlines()[p["line"]-1], p["loc"]
for s in D["structures"]:
    for field in s["fields"]:
        verify_ref(field)
        assert field["name"] in (Path(F["repos"][field["project"]]["folder"]) / field["file"]).read_text(encoding="utf-8").splitlines()[field["line"]-1], field
for step in D["steps"]:
    assert step["input"] and step["process"] and step["output"] and step["analogy"]
    for r in step["refs"]:
        verify_ref(r)
for m in D["modules"]:
    for r in m["files"]:
        verify_ref(r)
for c in D["checks"]:
    assert c["confidence"] in ["源码支撑", "注释说明", "推断", "未确认"]
    for r in c["refs"]:
        verify_ref(r)
for c in D["conditionals"]:
    for r in c["refs"]:
        verify_ref(r)
for c in D["constants"]:
    assert isinstance(c["line"], int) and c["default"]
    assert c["name"] in (Path(F["repos"][c["project"]]["folder"]) / c["file"]).read_text(encoding="utf-8").splitlines()[c["line"]-1]
js = (ROOT / "assets/data.js").read_text(encoding="utf-8")
assert js.startswith("window.INFERENCE_COURSE = ") and js.endswith(";\n")
assert json.loads(js.removeprefix("window.INFERENCE_COURSE = ").removesuffix(";\n"))["meta"] == D["meta"]
html = (ROOT / "index.html").read_text(encoding="utf-8")
for asset in ["assets/style.css", "assets/data.js", "assets/app.js"]:
    assert asset in html and (ROOT / asset).is_file()
assert not re.search(r"https?://[^\s\"']+\.(?:js|css)", html)
app = (ROOT / "assets/app.js").read_text(encoding="utf-8")
assert len(re.findall(r"^  function [A-Za-z]", app, re.M)) >= 15
subprocess.run(["node", "--check", str(ROOT / "assets/data.js")], check=True)
subprocess.run(["node", "--check", str(ROOT / "assets/app.js")], check=True)
print(json.dumps({"status":"PASS", "repos":3, "anchors":D["meta"]["anchorCount"], "steps":18, "modules":9, "parameters":21, "fields":25, "glossary":30, "checks":36, "conditionals":1, "javascript":"syntax OK", "external_assets":0}, ensure_ascii=False))
