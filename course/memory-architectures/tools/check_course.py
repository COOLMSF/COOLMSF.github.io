#!/usr/bin/env python3
"""无 GPU 依赖的交付前检查：固定提交、参数、字段、流程、源码链接与页面资源。"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data" / "facts.json").read_text(encoding="utf-8"))
D = json.loads((ROOT / "assets" / "data.js").read_text(encoding="utf-8").removeprefix("window.MEMORY_COURSE = ").removesuffix(";\n"))
assert len(F["repos"]) == 6
assert len(D["modules"]) == 9
assert set(D["flows"]) == {"knnlm", "ttt", "titans", "mamba", "rwkv"}
assert all(len(f["main"]) == 6 and len(f["alternate"]) == 2 for f in D["flows"].values())
assert len(D["params"]) == 142 and len([p for p in D["params"] if p["category"] != "全量参数"]) == 40
assert len(D["glossary"]) == 26 and len(D["checks"]) == 26
assert sum(len(s["fields"]) for s in D["structures"]) == 33
assert all("/blob/" + F["repos"][p["project"]]["commit"] + "/" in p["url"] for p in D["params"])
for p in D["params"]:
    repo = Path(F["repos"][p["project"]]["folder"])
    file, line = p["loc"].rsplit(":", 1)
    assert p["name"] in (repo / file).read_text(encoding="utf-8").splitlines()[int(line)-1], p["loc"]
for s in D["structures"]:
    repo = Path(F["repos"][s["project"]]["folder"])
    for field in s["fields"]:
        file = field.get("file", "engram_demo_v1.py")
        assert (repo / file).is_file(), (s["id"], file)
for flow in D["flows"].values():
    for steps in flow.values():
        for _, _, ref in steps:
            file, line = ref["loc"].rsplit(":", 1)
            assert ref["code"] in (Path(F["repos"][ref["project"]]["folder"]) / file).read_text(encoding="utf-8").splitlines()[int(line)-1]
for rel in ["assets/style.css", "assets/app.js", "assets/data.js", "index.html"]:
    assert (ROOT / rel).is_file()
subprocess.run(["node", "--check", str(ROOT / "assets/app.js")], check=True)
subprocess.run(["node", "--check", str(ROOT / "assets/data.js")], check=True)
print(json.dumps({"status": "PASS", "repos": 6, "modules": 9, "flowSteps": 30, "parameters": len(D["params"]), "curated": 40, "fields": 33, "glossary": 26, "checks": 26}, ensure_ascii=False))
