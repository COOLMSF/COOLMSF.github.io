#!/usr/bin/env python3
"""Validate pinned DeepZero evidence, parsed values, course structure and local UI checks."""
import ast
import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
REPO = Path(F["repo"]["folder"])
count = 0


def check(condition, message):
    global count
    if not condition:
        raise AssertionError(message)
    count += 1


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def verify_ref(ref):
    path = REPO / ref["file"]
    check(path.is_file(), ref)
    lines = path.read_text(encoding="utf-8").splitlines()
    check(isinstance(ref["line"], int) and 1 <= ref["line"] <= len(lines), ref)
    check(ref["loc"] == f"{ref['file']}:{ref['line']}", ref)
    check(ref["excerpt"] in lines[ref["line"] - 1], (ref, lines[ref["line"] - 1]))
    check(ref["url"] == f"{F['repo']['url']}/blob/{F['repo']['commit']}/{ref['file']}#L{ref['line']}", ref)
    if ref.get("confidence") == "注释说明":
        check(ref.get("commentOriginal", "").strip(), ("必须保留注释英文原话", ref))
    if ref["file"] == F["pipeline"]["path"] and ref["symbol"].startswith("stages."):
        key = ref["symbol"].split(".")[-1]
        check(re.match(rf"^\s*{re.escape(key)}:", lines[ref["line"] - 1]), ("YAML 行必须含目标 key", ref))


class Inspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.assets = []
        self.remote_assets = []
        self.tags = {}

    def handle_starttag(self, tag, attrs):
        self.tags[tag] = self.tags.get(tag, 0) + 1
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        for attr in ["src", "href"]:
            value = values.get(attr, "")
            if value.startswith("assets/"):
                self.assets.append(value)
            if value.startswith(("https://", "http://")) and re.search(r"\.(?:js|css)(?:\?|$)", value):
                self.remote_assets.append(value)


actual = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
check(actual == F["repo"]["commit"] == "d31be0a793bcdb6eb1152b9f2dbb65741d26d046", actual)
check(not subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True).strip(), "DeepZero 工作树必须保持未修改")
for path, digest in F["hashes"].items():
    check(hashlib.sha256((REPO / path).read_bytes()).hexdigest() == digest, path)
for anchor in F["anchors"].values():
    check(anchor["needle"] in (REPO / anchor["path"]).read_text(encoding="utf-8").splitlines()[anchor["ref"]["line"] - 1], anchor)
    verify_ref(anchor["ref"])
for item in walk(F):
    if all(key in item for key in ["file", "line", "loc", "excerpt", "url"]):
        verify_ref(item)

check(len(F["pipeline"]["stages"]) == len(F["pipeline"]["stagesRaw"]) == 7, "七阶段")
check([s["name"] for s in F["pipeline"]["stages"]] == ["discover", "kernel_filter", "loldrivers_filter", "decompile", "semgrep_scanner", "rank_by_findings", "assess"], "主流程顺序")
check([s["name"] for s in F["pipeline"]["stagesRaw"]] == F["negativeEvidence"]["real_poc_stage"]["observedStages"], "PoC 否定证据范围")
check(len(F["parameters"]) == 40 and len({p["id"] for p in F["parameters"]}) == 40, "40 个不重复参数")
check(all(p["criterion"] in ["影响大", "常调", "易误解"] for p in F["parameters"]), "筛选标签")
check(all(p["layer"] and p["note"] and p["ref"] for p in F["parameters"]), "参数层与说明")
params = {p["id"]: p for p in F["parameters"]}
check(params["pe-id"]["declared"] == 'meta.get("sha256", "")[:16] or f.stem', params["pe-id"])
for key, expected in [("yaml-decompile-parallel", 0), ("yaml-decompile-timeout", 600), ("ghidra-max-functions", 60),
                      ("ghidra-max-depth", 4), ("semgrep-batch", 200), ("semgrep-min", 1), ("topk-effective", 0),
                      ("assess-parallel", 4), ("llm-budget", 900000), ("llm-retries", 3)]:
    check(params[key]["effective"] == expected, (key, params[key]["effective"]))
check(params["stage-parallel"]["declared"] == 0 and params["stage-parallel"]["effective"] == 4, "两层并行默认")
check(params["llm-budget"]["computed"]["characters"] == 3600000, "字符预算")
for key, raw_path in [("yaml-decompile-parallel", "parallel"), ("yaml-decompile-timeout", "timeout"),
                      ("ghidra-max-functions", "max_functions"), ("ghidra-max-depth", "max_depth"),
                      ("semgrep-batch", "batch_size"), ("semgrep-min", "min_findings"), ("topk-effective", "keep_top"),
                      ("assess-parallel", "parallel"), ("llm-budget", "max_context_tokens"), ("llm-retries", "max_retries")]:
    symbol = params[key]["ref"]["symbol"]
    stage = next(s for s in F["pipeline"]["stagesRaw"] if s["name"] == symbol.split(".")[1])
    actual_value = stage.get("config", {}).get(raw_path) if raw_path not in stage else stage[raw_path]
    check(actual_value == params[key]["effective"], (key, actual_value))

check(len(F["cliOptions"]) == 27, "Click 选项")
for option in F["cliOptions"]:
    source = (REPO / option["ref"]["file"]).read_text(encoding="utf-8")
    check(all(declaration in source for declaration in option["declarations"]), option)
check(len(F["structures"]) == 11 and sum(len(s["fields"]) for s in F["structures"]) == 75, "结构字段")
for structure in F["structures"]:
    parsed = ast.parse((REPO / structure["path"]).read_text(encoding="utf-8"))
    names = [n.name for n in ast.walk(parsed) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))]
    check(structure["scope"].split(".")[-1] in names, structure)
    check(structure["fields"] and len({f["name"] for f in structure["fields"]}) == len(structure["fields"]), structure)
    for field in structure["fields"]:
        check(field["name"] and field["type"] and "default" in field, field)

check(len(F["modules"]) == 9 and [m["number"] for m in F["modules"]] == list(range(1, 10)), "九模块")
expected_sections = ["作用", "关键文件", "关键参数", "调用链", "为什么", "常见误区"]
for module in F["modules"]:
    check(module["analogy"] and module["definition"] and len(module["sections"]) == 6, module["title"])
    check(all(any(word in sec["title"] for word in [expected]) for sec, expected in zip(module["sections"], expected_sections)), module["title"])
    check(all(sec["items"] for sec in module["sections"]), module["title"])
check(len(F["steps"]["fast"]) == 8 and len(F["steps"]["full"]) == 18, "快慢路径")
for route in F["steps"].values():
    check([s["number"] for s in route] == list(range(1, len(route) + 1)), "步骤编号")
    check(all(s["input"] and s["process"] and s["output"] and s["note"] for s in route), "输入处理输出")
check(len(F["glossary"]) == 36 and len({g["term"] for g in F["glossary"]}) == 36, "术语")
check(len(F["audit"]) == 22, "自检")
check(all(a["confidence"] in ["源码支撑", "注释说明", "推断", "未确认"] for a in F["audit"]), "证据层级")
check(F["negativeEvidence"]["ghidra_limits_not_consumed"]["observedKeys"] == ["DEEPZERO_OUTPUT_DIR"], "Jython 环境键")
check(F["testRun"]["status"] != "pending", "测试结果不能仍为 pending")
check((ROOT / "data/test-run.json").is_file() and (ROOT / "data/pytest-output.txt").is_file(), "保留原始测试记录")
recorded = json.loads((ROOT / "data/test-run.json").read_text(encoding="utf-8"))
check(all(F["testRun"][key] == recorded[key] for key in ["status", "detail", "scope", "failures", "counts", "seconds"]), "网页数据与真实测试报告一致")
check(recorded["outputTail"] in (ROOT / "data/pytest-output.txt").read_text(encoding="utf-8"), "测试输出可追溯")
check(F["testRun"]["counts"]["passed"] + F["testRun"]["counts"]["failed"] > 0, "真实测试数量")
check(len(F["testRun"]["failures"]) == F["testRun"]["counts"]["failed"], "失败明细完整")
if F["testRun"]["status"] == "failed":
    check(F["testRun"]["counts"]["failed"] > 0 and any("recycled_pid" in f for f in F["testRun"]["failures"]), "保留 macOS PID 复用失败")
    check(len(F["testRun"].get("failureNotes", [])) >= 1, "失败背景必须可追溯")
if any("validate_and_process_resolve_the_same_path" in f for f in F["testRun"]["failures"]):
    check(any("/git 与 /Git" in n for n in F["testRun"].get("failureNotes", [])), "路径大小写环境差异说明")

js = (ROOT / "assets/data.js").read_text(encoding="utf-8")
prefix = "/* Generated by tools/scan.py; do not hand-edit structural facts. */\nwindow.DEEPZERO_DATA = "
check(js.startswith(prefix) and js.endswith(";\n"), "data.js 格式")
check(json.loads(js[len(prefix):-2]) == F, "JSON/JS 不一致")
html = (ROOT / "index.html").read_text(encoding="utf-8")
inspector = Inspector()
inspector.feed(html)
check(len(inspector.ids) == len(set(inspector.ids)), "HTML ID 不重复")
for asset in inspector.assets:
    check((ROOT / asset).is_file(), asset)
check(not inspector.remote_assets, "无外部脚本或样式依赖")
for control in ["path-fast", "path-full", "step-prev", "step-next", "step-play", "parameter-search", "parameter-filter",
                "parameter-sort", "glossary-search", "theme-toggle", "menu-toggle", "module-nav", "structure-nav",
                "budget-value", "cpu-value", "ram-value", "worker-value", "test-report"]:
    check(control in inspector.ids, control)
check(inspector.tags.get("svg", 0) >= 2, "SVG 架构与时序图")
css = (ROOT / "assets/style.css").read_text(encoding="utf-8")
check("@media (max-width: 760px)" in css and "@media (prefers-reduced-motion: reduce)" in css, "移动与动画可访问性")
check(not re.search(r"\b(?:fetch|XMLHttpRequest|EventSource|WebSocket)\s*\(", (ROOT / "assets/app.js").read_text(encoding="utf-8")), "无后端请求")
for secret in ["AKIA", "sk-ant-", "sk-proj-", "BEGIN PRIVATE KEY", "BEGIN OPENSSH PRIVATE KEY"]:
    check(secret not in js, f"敏感信息：{secret}")
for script in ["assets/app.js", "assets/data.js", "tools/smoke_test.js"]:
    subprocess.run(["node", "--check", str(ROOT / script)], check=True)
ui = json.loads((ROOT / "data/ui-check.json").read_text(encoding="utf-8"))
check(ui["status"] == "PASS" and ui["passed"] == ui["total"] and ui["total"] >= 35, ui)

validation = {"testRun": F["testRun"], "courseCheck": {"status": "PASS", "assertions": count, "scope": "固定提交、哈希、引用、YAML 值、AST 字段、Click 选项、课程结构与本地资源"},
              "uiCheck": {key: ui[key] for key in ["status", "passed", "total", "scope"]}}
(ROOT / "data/validation.json").write_text(json.dumps(validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
subprocess.run([sys.executable, str(ROOT / "tools/scan.py")], check=True)
print(json.dumps({"status": "PASS", "assertions": count, "parameters": 40, "fields": 75, "ui": ui["status"],
                  "sourceTests": F["testRun"]["status"], "sourceTestCounts": F["testRun"]["counts"], "externalAssets": 0}, ensure_ascii=False))
