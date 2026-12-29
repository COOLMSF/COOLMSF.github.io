#!/usr/bin/env python3
"""Generate DeepZero structural facts from source without importing the project."""
import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

from content import ANCHORS, AUDIT, FAST_STEPS, FULL_STEPS, GLOSSARY, MODULES, PARAMETERS, STRUCTURES

ROOT = Path(__file__).resolve().parents[1]
REPO = Path.home() / "git" / "DeepZero"
COMMIT = "d31be0a793bcdb6eb1152b9f2dbb65741d26d046"
ORIGIN = "https://github.com/416rehman/DeepZero"
YAML_PATH = "pipelines/loldrivers/pipeline.yaml"
SOURCE_FILES = sorted({value[0] for value in ANCHORS.values()} | {entry[6][0] for entry in PARAMETERS if isinstance(entry[6], tuple)} | {s[1] for s in STRUCTURES} | {"src/deepzero/cli.py", "src/deepzero/engine/types.py"})


def text(path):
    return (REPO / path).read_text(encoding="utf-8")


def tree(path):
    return ast.parse(text(path))


def ref(path, line, symbol, confidence="源码支撑", quote=None):
    lines = text(path).splitlines()
    assert 1 <= line <= len(lines), (path, line)
    assert path != YAML_PATH or not symbol.startswith("synthetic"), (path, symbol)
    result = {
        "file": path, "line": line, "loc": f"{path}:{line}", "symbol": symbol,
        "confidence": confidence, "excerpt": quote if quote is not None else lines[line - 1].strip(),
        "url": f"{ORIGIN}/blob/{COMMIT}/{path}#L{line}",
    }
    if confidence == "注释说明" and path.endswith(".py"):
        parsed = tree(path)
        containers = [n for n in ast.walk(parsed) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= line <= n.end_lineno]
        quote_lines = []
        if containers:
            node = min(containers, key=lambda n: n.end_lineno - n.lineno)
            if node.lineno != line and ast.get_docstring(node, clean=False):
                body = node.body
                while isinstance(body, list) and body:
                    statement = body[0]
                    if (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
                            and isinstance(statement.value.value, str) and body[1:]):
                        statement = body[1]
                    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        body = statement.body
                        continue
                    quote_lines = lines[statement.lineno:statement.end_lineno]
                    quote_lines = [raw.strip()[1:].strip() for raw in quote_lines if raw.strip().startswith("#")]
                    break
            if not quote_lines:
                doc = ast.get_docstring(node, clean=False)
                if doc:
                    quote_lines = doc.strip().splitlines()
        if not quote_lines:
            start = next((n.lineno for n in ast.walk(parsed) if isinstance(n, ast.ClassDef) and n.lineno == line), line)
            for i in range(line - 2, -1, -1):
                stripped = lines[i].strip()
                if stripped.startswith("#"):
                    quote_lines.insert(0, stripped[1:].strip())
                elif not stripped and quote_lines:
                    continue
                else:
                    break
        if not quote_lines and start < len(lines):
            for raw_line in lines[start:]:
                stripped = raw_line.strip()
                if stripped.startswith("#"):
                    quote_lines.append(stripped[1:].strip())
                elif not stripped and quote_lines:
                    continue
                else:
                    break
        assert quote_lines, (path, line, "未找到注释原话")
        result["commentOriginal"] = "\n".join(quote_lines)
    return result


def walk_scope(path, name):
    nodes = ast.walk(tree(path))
    parts = name.split(".")
    current = list(nodes)
    found = None
    for part in parts:
        found = next((n for scope in current for n in ast.iter_child_nodes(scope)
                      if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == part), None)
        assert found is not None, (path, name, part)
        current = [found]
    return found


def yaml_doc():
    raw = subprocess.check_output(
        ["ruby", "-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.safe_load(File.read(ARGV[0]), aliases: true))", str(REPO / YAML_PATH)],
        text=True,
    )
    return json.loads(raw)


def yaml_ref(path):
    needle = None
    if path == "model":
        needle = "model:"
    elif path == "settings.max_workers":
        needle = "max_workers:"
    else:
        match = re.fullmatch(r"stages\.([^.]+)\.(?:(config)\.)?(.+)", path)
        assert match, path
        stage, config, key = match.groups()
        lines = text(YAML_PATH).splitlines()
        stage_start = next(i for i, line in enumerate(lines, 1) if line.strip() == f"- name: {stage}")
        following = lines[stage_start:]
        next_stage = next((i for i, line in enumerate(following, 1) if re.match(r"  - name:", line)), len(following) + 1)
        block = following[:next_stage - 1]
        pattern = rf"^ {{{6 if config else 4}}}{re.escape(key)}:"
        matches = [i for i, line in enumerate(block) if re.match(pattern, line)]
        assert matches, (path, repr(pattern), stage_start, block)
        offset = matches[0]
        line = stage_start + offset + 1
        assert key in text(YAML_PATH).splitlines()[line - 1], (path, line, text(YAML_PATH).splitlines()[line - 1])
        return ref(YAML_PATH, line, path)
    line = next(i for i, line in enumerate(text(YAML_PATH).splitlines(), 1) if line.strip().startswith(needle))
    return ref(YAML_PATH, line, path)


def get_path(doc, dotted):
    value = doc
    for part in dotted.split("."):
        if part == "stages":
            value = value["stages"]
            continue
        if isinstance(value, list):
            value = next(stage for stage in value if stage["name"] == part)
            continue
        assert isinstance(value, dict) and part in value, (dotted, part)
        value = value[part]
    return value


def value(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "field":
        keywords = {kw.arg: kw.value for kw in node.keywords}
        if "default_factory" in keywords:
            return ast.unparse(keywords["default_factory"]) + "()"
        if "default" in keywords:
            return ast.literal_eval(keywords["default"])
    try:
        return ast.literal_eval(node)
    except (ValueError, TypeError):
        return ast.unparse(node).replace("'", '\"')


def function_default(path, scope, argument):
    fn = walk_scope(path, scope)
    args = fn.args.args + fn.args.kwonlyargs
    defaults = [None] * (len(fn.args.args) - len(fn.args.defaults)) + list(fn.args.defaults) + list(fn.args.kw_defaults)
    for arg, default in zip(args, defaults):
        if arg.arg == argument:
            assert default is not None, (path, scope, argument)
            return value(default), default.lineno
    raise AssertionError((path, scope, argument))


def config_default(path, scope, key):
    fn = walk_scope(path, scope)
    for node in ast.walk(fn):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != "get":
            continue
        if not node.args or not isinstance(node.args[0], ast.Constant) or node.args[0].value != key:
            continue
        if len(node.args) >= 2:
            return value(node.args[1]), node.args[1].lineno
        return None, node.lineno
    raise AssertionError((path, scope, key))


def field_default(path, scope, key):
    cls = walk_scope(path, scope)
    for node in cls.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == key:
            assert node.value is not None, (path, scope, key)
            return value(node.value), node.lineno
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == key for t in node.targets):
            return value(node.value), node.lineno
    raise AssertionError((path, scope, key))


def cli_options():
    result = []
    for node in tree("src/deepzero/cli.py").body:
        if not isinstance(node, ast.FunctionDef):
            continue
        command = node.name
        arguments = {arg.arg for arg in node.args.args}
        for deco in node.decorator_list:
            if not isinstance(deco, ast.Call):
                continue
            if isinstance(deco.func, ast.Attribute) and deco.func.attr == "command":
                if deco.args and isinstance(deco.args[0], ast.Constant):
                    command = deco.args[0].value
            if not (isinstance(deco.func, ast.Attribute) and deco.func.attr == "option"):
                continue
            declarations = [ast.literal_eval(a) for a in deco.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            named = next((d for d in declarations if d.startswith("--")), declarations[0])
            param_dests = [d.lstrip("-").replace("-", "_") for d in declarations if not d.startswith("-")]
            param_name = param_dests[0] if param_dests else named.lstrip("-").replace("-", "_")
            if param_name not in arguments and len(declarations) > 1 and declarations[-1] in arguments:
                param_name = declarations[-1]
            keywords = {kw.arg: kw.value for kw in deco.keywords}
            default = value(keywords["default"]) if "default" in keywords else (False if "is_flag" in keywords else "未显式声明（由 Click 决定）")
            if "multiple" in keywords and "default" not in keywords:
                default = "空元组（Click multiple）"
            help_text = value(keywords["help"]) if "help" in keywords else ""
            result.append({
                "name": named, "command": command, "parameter": param_name, "declarations": declarations,
                "default": default, "help": help_text, "declaredDefault": "default" in keywords,
                "flag": "is_flag" in keywords, "multiple": "multiple" in keywords,
                "ref": ref("src/deepzero/cli.py", deco.lineno, f"{command}.{param_name}"),
            })
    return result


def make_parameter(key, name, group, criterion, note, kind, spec, yaml_data, cli, anchors):
    p = {"id": key, "name": name, "group": group, "criterion": criterion, "note": note,
         "confidence": "源码支撑", "declared": None, "effective": None}
    if kind == "yaml":
        p["effective"] = get_path(yaml_data, spec)
        p["ref"] = yaml_ref(spec)
        p["layer"] = "内置 YAML 覆盖值"
    elif kind == "field":
        path, scope, field = spec
        p["declared"], line = field_default(path, scope, field)
        p["ref"] = ref(path, line, f"{scope}.{field}")
        p["layer"] = "dataclass 声明默认"
    elif kind == "argument":
        path, scope, argument = spec
        p["declared"], line = function_default(path, scope, argument)
        p["ref"] = ref(path, line, f"{scope}({argument})")
        p["layer"] = "函数签名默认"
    elif kind == "constant":
        path, constant = spec
        module_tree = tree(path)
        candidates = list(module_tree.body) + [item for cls in module_tree.body if isinstance(cls, ast.ClassDef) for item in cls.body]
        matches = [n for n in candidates if isinstance(n, (ast.Assign, ast.AnnAssign)) and any(isinstance(t, ast.Name) and t.id == constant for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))]
        assert len(matches) == 1, (path, constant, len(matches))
        node = matches[0]
        p["declared"] = value(node.value)
        p["ref"] = ref(path, node.lineno, constant)
        p["layer"] = "模块常量"
    elif kind == "config":
        path, scope, config_key = spec
        p["declared"], line = config_default(path, scope, config_key)
        p["ref"] = ref(path, line, f"{scope}.config.{config_key}")
        p["layer"] = "config.get 默认"
    elif kind == "assign":
        path, scope, variable = spec
        fn = walk_scope(path, scope)
        node = next(n for n in ast.walk(fn) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == variable for t in n.targets))
        p["declared"] = p["effective"] = value(node.value)
        p["ref"] = ref(path, node.lineno, f"{scope}.{variable}")
        p["layer"] = "实际局部赋值"
    elif kind in ("compare", "return"):
        path, scope, needle = spec
        fn = walk_scope(path, scope)
        node = next(n for n in ast.walk(fn) if isinstance(n, (ast.Compare if kind == "compare" else ast.Return)) and needle in ast.unparse(n))
        p["declared"] = p["effective"] = ast.unparse(node)
        p["ref"] = ref(path, node.lineno, f"{scope}.{needle}")
        p["layer"] = "实际表达式"
    elif kind == "call":
        path, scope, call_name, occurrence = spec
        fn = walk_scope(path, scope)
        calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and ast.unparse(n.func) == call_name]
        node = sorted(calls, key=lambda n: n.lineno)[occurrence]
        p["declared"] = p["effective"] = ast.unparse(node)
        p["ref"] = ref(path, node.lineno, f"{scope}.{call_name}")
        p["layer"] = "实际调用表达式"
    elif kind == "kwarg":
        path, scope, kwarg = spec
        fn = walk_scope(path, scope)
        node = next(n for n in ast.walk(fn) if isinstance(n, ast.Call) and any(k.arg == kwarg for k in n.keywords))
        kw = next(k for k in node.keywords if k.arg == kwarg)
        p["declared"] = value(kw.value)
        p["ref"] = ref(path, kw.value.lineno, f"{scope}.{kwarg}")
        p["layer"] = "kwargs 回退值"
    elif kind == "cli":
        command, option = spec.split(".")
        option_data = next(o for o in cli if o["command"] == command and o["parameter"] == option)
        p.update({"declared": option_data["default"], "ref": option_data["ref"], "layer": "Click 装饰器默认"})
    else:
        raise AssertionError(kind)
    if key == "stage-parallel":
        p["effective"] = 4
        p["effectiveRef"] = anchors["yaml_parallel"]["ref"]
        p["effectiveNote"] = "YAML 未写 parallel 时由加载器补 4；内置 decompile 与 assess 则分别覆盖为 0 与 4。"
    if key == "llm-budget":
        p["computed"] = {"formula": "max_context_tokens * 4", "characters": p["effective"] * 4, "unit": "Python characters, not tokens"}
    return p


def resolve_steps(steps, anchors, refs):
    result = []
    for i, (title, input_text, process, output, anchor, note) in enumerate(steps, 1):
        result.append({"number": i, "title": title, "input": input_text, "process": process, "output": output,
                       "note": note, "ref": refs[anchor], "confidence": "源码支撑"})
    return result


def resolve_items(items, anchors, refs):
    result = []
    for entry in items:
        if isinstance(entry, dict):
            entry = (entry["text"], entry["refs"], entry["confidence"])
        assert isinstance(entry, tuple) and len(entry) == 3, repr(entry)
        text_value, anchor_keys, confidence = entry
        assert isinstance(anchor_keys, list), repr(entry)
        for key in anchor_keys:
            assert key in anchors or key in refs, (text_value[:50], key)
        item_refs = [refs[k] for k in anchor_keys if k in refs]
        if confidence == "注释说明":
            for reference in item_refs:
                if "commentOriginal" not in reference:
                    reference = ref(reference["file"], reference["line"], reference["symbol"], confidence)
                reference["confidence"] = confidence
        result.append({"text": text_value, "confidence": confidence,
                       "refs": item_refs,
                       "parameters": [k for k in anchor_keys if k in anchors]})
    return result


def main():
    actual = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    assert actual == COMMIT, actual
    anchors = {}
    for key, (path, needle, occurrence) in ANCHORS.items():
        matches = [(i, line) for i, line in enumerate(text(path).splitlines(), 1) if needle in line]
        assert len(matches) > occurrence, (key, path, needle, matches)
        line, source_line = matches[occurrence]
        scope = key
        if path.endswith(".py"):
            containers = [n for n in ast.walk(tree(path)) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= line <= n.end_lineno]
            if containers:
                nearest = min(containers, key=lambda n: n.end_lineno - n.lineno)
                parents = [n for n in containers if isinstance(n, ast.ClassDef) and n.lineno < nearest.lineno and nearest.end_lineno <= n.end_lineno]
                scope = ".".join([p.name for p in sorted(parents, key=lambda n: n.lineno)] + ([nearest.name] if isinstance(nearest, ast.FunctionDef) else []))
        anchors[key] = {"key": key, "path": path, "needle": needle, "occurrence": occurrence, "scope": scope,
                        "ref": ref(path, line, scope)}
    yaml_data = yaml_doc()
    cli = cli_options()
    parameters = {key: make_parameter(key, name, group, criterion, note, kind, spec, yaml_data, cli, anchors)
                  for key, name, group, criterion, note, kind, spec in PARAMETERS}
    refs = {key: data["ref"] for key, data in anchors.items()}
    refs.update({key: data["ref"] for key, data in parameters.items()})
    structures = []
    for title, path, scope, description in STRUCTURES:
        cls = walk_scope(path, scope)
        fields = []
        for node in cls.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if not isinstance(target, ast.Name) or target.id.startswith("__"):
                    continue
                annotation = ast.unparse(node.annotation) if isinstance(node, ast.AnnAssign) else "未标注"
                default = value(node.value) if node.value is not None else "必填（无默认值）"
                field_ref = ref(path, node.lineno, f"{scope}.{target.id}")
                field_ref.update({"name": target.id, "type": annotation, "default": default})
                fields.append(field_ref)
        structures.append({"name": title, "path": path, "scope": scope, "description": description,
                           "ref": ref(path, cls.lineno, scope), "fields": fields})
    modules = []
    for i, module in enumerate(MODULES):
        result = {k: v for k, v in module.items() if k != "sections"}
        result["number"] = i + 1
        result["sections"] = [{"title": sec["title"], "items": resolve_items(sec["items"], parameters, refs)} for sec in module["sections"]]
        modules.append(result)
    audit = []
    for confidence, claim, detail, keys in AUDIT:
        audit_refs = [refs[k] for k in keys]
        if confidence == "注释说明":
            audit_refs = []
            for reference in [refs[k] for k in keys]:
                reference = ref(reference["file"], reference["line"], reference["symbol"], confidence) if "commentOriginal" not in reference else reference
                reference["confidence"] = confidence
                audit_refs.append(reference)
        audit.append({"confidence": confidence, "claim": claim, "detail": detail, "refs": audit_refs})
    test_files = sorted((REPO / "tests").glob("test_*.py"))
    test_functions = sum(1 for p in test_files for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_"))
    script_env_reads = sorted({n.args[0].value for n in ast.walk(tree("processors/ghidra_decompile/scripts/extract_dispatch.py"))
                              if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get"
                              and isinstance(n.func.value, ast.Attribute) and ast.unparse(n.func.value) == "os.environ"
                              and n.args and isinstance(n.args[0], ast.Constant)})
    assert script_env_reads == ["DEEPZERO_OUTPUT_DIR"], script_env_reads
    stage_pipeline = [{"name": s["name"], "processor": s["processor"], "line": next(i for i, l in enumerate(text(YAML_PATH).splitlines(), 1) if l.strip() == f"- name: {s['name']}")}
                      for s in yaml_data["stages"]]
    validation_path = ROOT / "data" / "validation.json"
    validation = json.loads(validation_path.read_text(encoding="utf-8")) if validation_path.is_file() else {}
    test_path = ROOT / "data" / "test-run.json"
    if test_path.is_file():
        observed = json.loads(test_path.read_text(encoding="utf-8"))
        validation["testRun"] = {k: v for k, v in observed.items() if k != "outputTail"}
    facts = {
        "schema": 1, "course": "一个 Windows 驱动怎样走进 LLM 漏洞评估流水线",
        "repo": {"name": "416rehman/DeepZero", "folder": str(REPO), "commit": COMMIT, "url": ORIGIN, "version": "0.5.1"},
        "pipeline": {"name": yaml_data["name"], "path": YAML_PATH, "model": yaml_data["model"],
                     "settings": yaml_data["settings"], "stages": stage_pipeline,
                     "stagesRaw": yaml_data["stages"]},
        "parameters": list(parameters.values()), "cliOptions": cli, "structures": structures,
        "modules": modules, "steps": {"fast": resolve_steps(FAST_STEPS, anchors, refs), "full": resolve_steps(FULL_STEPS, anchors, refs)},
        "glossary": [{"term": term, "english": english, "description": description} for term, english, description in GLOSSARY],
        "audit": audit, "anchors": anchors, "symbols": {},
        "conditionals": [
            {"name": "环境变量 ${DEEPZERO_MODEL:-claude-code}", "expansion": "变量未设置时展开为 claude-code；无默认的 ${GHIDRA_INSTALL_DIR} 未设置时展开为空字符串。", "refs": [refs["env_expand"], refs["yaml-model"]]},
            {"name": "StageSpec.parallel 的两层默认", "expansion": "直接 dataclass 构造为 0；load_pipeline 对 YAML 缺省值补 4；本 YAML 的 decompile 显式 0，assess 显式 4。", "refs": [parameters["stage-parallel"]["ref"], parameters["stage-parallel"]["effectiveRef"], refs["yaml-decompile-parallel"], refs["assess-parallel"]]},
            {"name": "Ghidra 实际超时", "expansion": "StageSpec.timeout=600>0，所以 active_timeout=600，而不是 Config.timeout=300。", "refs": [refs["ghidra_timeout"], refs["yaml-decompile-timeout"]]},
            {"name": "Windows / POSIX 写锁", "expansion": "os.name == nt 使用 msvcrt.locking；否则 fcntl.flock。本课程只解析分支，不在 Windows 上运行。", "refs": [refs["lock"]]},
            {"name": "Ghidra 可执行文件平台分支", "expansion": "win32 优先 analyzeHeadless.bat，否则 analyzeHeadless；之后还有兼容回退搜索。", "refs": [refs["ghidra"]]},
            {"name": "进程启动令牌", "expansion": "Windows 取进程创建时间，POSIX 读取 /proc/<pid>/stat 第 22 字段；文件不可读返回空串。", "refs": [refs["proc_token"], refs["liveness"]]},
        ],
        "negativeEvidence": {
            "ghidra_limits_not_consumed": {"scope": "processors/ghidra_decompile/scripts/extract_dispatch.py", "method": "AST 枚举 os.environ.get 字符串键", "observedKeys": script_env_reads,
                                           "conclusion": "未发现脚本读取 DEEPZERO_MAX_FUNCTIONS 或 DEEPZERO_MAX_DEPTH；不声称其他脚本也如此。"},
            "real_poc_stage": {"scope": YAML_PATH, "method": "解析内置 loldrivers 阶段列表", "observedStages": [s["name"] for s in yaml_data["stages"]],
                               "conclusion": "七阶段中没有真实机 PoC 阶段；其他仓库或外部系统未确认。"},
            "no_driver_execution": {"scope": "本课程执行边界", "method": "仅 AST/YAML 解析、单元测试与静态网页；不导入驱动、不调用模型", "conclusion": "未验证真实驱动可利用性、真实 Ghidra 端到端结果或模型准确率。"},
        },
        "inventory": {"pythonFiles": len(list(REPO.rglob("*.py"))), "testFiles": len(test_files), "testFunctions": test_functions,
                      "nonGitFiles": len([p for p in REPO.rglob("*") if p.is_file() and ".git" not in p.parts])},
        "testRun": validation.get("testRun", {"status": "pending", "detail": "尚未取得运行测试结果。先运行 tools/record_test_run.py 记录实际结果，不能预写通过。"}),
        "hashes": {path: hashlib.sha256((REPO / path).read_bytes()).hexdigest() for path in SOURCE_FILES},
    }
    for path in SOURCE_FILES:
        if path.endswith(".py"):
            facts["symbols"][path] = {
                ".".join(stack + [n.name]): n.lineno
                for n in ast.walk(tree(path)) if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                for stack in [[]]
            }
    out = ROOT / "data" / "facts.json"
    out.write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    js = "/* Generated by tools/scan.py; do not hand-edit structural facts. */\nwindow.DEEPZERO_DATA = " + json.dumps(facts, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "assets" / "data.js").write_text(js, encoding="utf-8")
    print(json.dumps({"commit": COMMIT, "parameters": len(parameters), "cliOptions": len(cli),
                      "structures": len(structures), "fields": sum(len(s["fields"]) for s in structures),
                      "modules": len(modules), "steps": [len(FAST_STEPS), len(FULL_STEPS)],
                      "glossary": len(GLOSSARY), "audit": len(audit), "anchors": len(anchors),
                      "tests": facts["inventory"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
