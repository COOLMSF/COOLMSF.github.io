#!/usr/bin/env python3
"""组装课程数据：合并内容片段 + 扫描结果，逐条校验引用，输出 assets/data.js。

校验失败会直接抛出异常并以非零退出码结束，保证页面上不出现“查不到出处”的引用。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import refs  # noqa: E402
from refs import FACTS, REPOS, lines  # noqa: E402
import content_a as A  # noqa: E402
import content_b as B  # noqa: E402
import content_c as C  # noqa: E402
import content_d as D  # noqa: E402

ROOT = os.path.dirname(HERE)
ALLOWED_MODES = {"stream", "interrupt", "stdio", "http", "bridge"}
ALLOWED_KINDS = {"src", "comment", "infer", "warn"}
ALLOWED_CHECK = {"src", "comment", "infer", "unknown"}
errors = []

# 人工评分：I 影响大(1-3) / F 常调(1-3) / T 易误解(bool)。只评值得讲的参数，其余留空（页面上显示 —）。
RATINGS = {
    "lg.compile.checkpointer": (3, 3, True), "lg.compile.cache": (2, 2, True), "lg.compile.store": (2, 1, False),
    "lg.compile.interrupt_before": (3, 2, True), "lg.compile.interrupt_after": (3, 1, False),
    "lg.compile.debug": (1, 1, False), "lg.compile.name": (1, 1, False), "lg.state.context_schema": (2, 1, False),
    "lg.pregel.stream_mode": (3, 3, True), "lg.pregel.step_timeout": (2, 1, True), "lg.pregel.name": (1, 1, False),
    "lg.pregel.retry_policy": (2, 1, False), "lg.pregel.cache_policy": (1, 2, False),
    "lg.pregel.durability": (3, 3, True), "lg.pregel.stream_eager": (2, 2, True),
    "lg.invoke.version": (1, 1, True), "lg.checkpoint.version": (1, 1, True),
    "lg.retry.max_attempts": (2, 3, False), "lg.retry.initial_interval": (1, 2, False),
    "lg.retry.backoff_factor": (1, 2, False), "lg.retry.max_interval": (1, 2, False), "lg.retry.jitter": (1, 1, False),
    "lg.retry.retry_on": (2, 2, True), "lg.cache.ttl": (1, 2, False),
    "lg.timeout.run_timeout": (3, 2, False), "lg.timeout.idle_timeout": (3, 2, True), "lg.timeout.refresh_on": (1, 1, False),
    "lg.toolnode.name": (2, 2, True), "lg.toolnode.messages_key": (2, 2, False), "lg.toolnode.handle_tool_errors": (2, 2, False),
    "lg.react.version": (1, 1, True), "lg.react.debug": (1, 1, False),
    "lg.recursion_limit": (3, 3, True), "lg.delta.max_supersteps": (1, 1, False), "lg.delta.snapshot_frequency": (1, 1, False),
    "mcp.protocol.default_negotiated": (1, 1, True),
    "mcp.client.read_timeout": (3, 3, True), "mcp.client.validate_tool_results": (2, 2, False),
    "mcp.client.default_client_name": (1, 1, False), "mcp.client.default_client_version": (1, 1, False),
    "mcp.client.mode": (2, 2, True), "mcp.client.reconnection_delay_ms": (1, 1, False),
    "mcp.client.max_reconnection_attempts": (1, 1, False), "mcp.client.max_sse_event_size": (1, 1, False),
    "mcp.http.max_sessions": (3, 3, False), "mcp.http.session_idle_timeout": (3, 3, True),
    "mcp.http.max_request_body_size": (3, 2, False), "mcp.http.stateless": (3, 2, True),
    "mcp.http.json_response": (3, 3, True), "mcp.http.session_id_header": (1, 1, False),
    "mcp.http.retry_interval": (2, 2, False), "mcp.http.json_cancel_on_disconnect": (1, 1, False),
    "mcp.transport.idle_timeout": (1, 1, False),
    "mcp.stdio.process_termination_timeout": (1, 1, False), "mcp.stdio.force_kill_timeout": (1, 1, False),
    "mcp.stdio.default_env_vars": (2, 2, True), "mcp.stdio.encoding": (1, 1, False), "mcp.stdio.encoding_error_handler": (1, 1, False),
    "mcp.lowlevel.raise_exceptions": (2, 2, True), "mcp.server.log_level": (1, 3, False), "mcp.server.debug": (1, 2, False),
    "mcp.server.warn_duplicate_tools": (1, 1, False), "mcp.server.name": (1, 2, False), "mcp.server.version": (1, 2, False),
    "mcp.http_app.path": (2, 3, False), "mcp.http_app.host": (3, 3, True), "mcp.http_app.stateless_http": (2, 2, False),
    "mcp.http_app.json_response": (2, 2, False),
    "adapter.tool_name_prefix": (2, 3, False), "adapter.handle_tool_errors": (2, 2, True),
}


def norm_path(path):
    """mcpMethods 的 loc 是相对 mcp 仓库根（src/...），统一成带仓库前缀的路径。"""
    if path.startswith("src/"):
        return "mcp/" + path
    return path


def check_loc(loc, where):
    if not loc or not isinstance(loc, str):
        errors.append(f"{where}: 缺少 loc")
        return
    if loc in FACTS["symbols"]:
        return
    m = re.match(r"^(.+\.(?:py|toml)):(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        try:
            n = len(lines(path))
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
            return
        if not 1 <= ln <= n:
            errors.append(f"{where}: loc 行号越界 {loc} (文件共 {n} 行)")
        return
    m = re.match(r"^(.+\.py):[A-Za-z_][\w.]*:(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        if not 1 <= ln <= len(lines(path)):
            errors.append(f"{where}: loc 行号越界 {loc}")
        return
    errors.append(f"{where}: 无法解析的 loc {loc}")


EMBED_LOC = re.compile(r"<code>([^<>\s]+?)\.(?:py|toml):[\w.]+(?::\d+)?</code>")


def check_embedded(x, where):
    """正文里用 <code>路径:行号</code> 或 <code>路径:符号</code> 形式嵌入的引用也要能校验。"""
    for m in EMBED_LOC.finditer(x or ""):
        loc = m.group(1)
        raw = m.group(0)[len("<code>"):-len("</code>")]
        if raw in FACTS["symbols"]:
            continue
        mm = re.match(r"^(.+\.(?:py|toml)):(\d+)$", raw)
        if mm:
            try:
                if not 1 <= int(mm.group(2)) <= len(lines(mm.group(1))):
                    errors.append(f"{where}: 嵌入引用行号越界 {raw}")
            except FileNotFoundError:
                errors.append(f"{where}: 嵌入引用文件不存在 {raw}")
            continue
        if re.match(r"^(.+\.py):[A-Za-z_][\w.]*:\d+$", raw):
            continue
        errors.append(f"{where}: 无法解析的嵌入引用 {raw}")


def check_note(n, where):
    if n["t"] == "p":
        if not n.get("x"):
            errors.append(f"{where}: 段落为空")
        check_embedded(n.get("x"), where)
        return
    if n["t"] == "ul":
        if not n.get("x"):
            errors.append(f"{where}: 列表为空")
        return
    if n["t"] == "note":
        if n.get("kind") not in ALLOWED_KINDS:
            errors.append(f"{where}: note kind 非法 {n.get('kind')}")
        if not n.get("x"):
            errors.append(f"{where}: note 文本为空")
        if "loc" in n:
            check_loc(n["loc"], where)
        check_embedded(n.get("x"), where)
        return
    errors.append(f"{where}: 未知块类型 {n['t']}")


# ---------------------------------------------------------------- 组装
modules = [A.m1, B.m2, B.m3, B.m4, C.m5, C.m6, D.m7, D.m8, D.m9]
mod_ids = [m["id"] for m in modules]
if mod_ids != [f"m{i}" for i in range(1, 10)]:
    errors.append(f"模块 id 不连续: {mod_ids}")

param_notes = {}
param_mods = {}
param_rated = {}

for m in modules:
    mid = m["id"]
    for key in ("lead", "analogy", "def"):
        if not m.get(key):
            errors.append(f"{mid}: 缺少 {key}")
    for n in m["purpose"]:
        check_note(n, f"{mid}.purpose")
    if not any(n["t"] == "note" for n in m["purpose"]):
        errors.append(f"{mid}: purpose 里没有任何 note")
    if not m["files"]:
        errors.append(f"{mid}: files 为空")
    for it in m["files"]:
        check_loc(it["loc"], f"{mid}.files")
        if not it.get("what"):
            errors.append(f"{mid}.files: what 为空")
    for p in m["params"]:
        if p["name"] not in FACTS["params"]:
            errors.append(f"{mid}.params: 未扫描到的参数 {p['name']}")
            continue
        param_notes.setdefault(p["name"], p["note"])
        param_mods.setdefault(p["name"], [])
        if mid not in param_mods[p["name"]]:
            param_mods[p["name"]].append(mid)
        if p["name"] in RATINGS:
            i_, f_, t_ = RATINGS[p["name"]]
            param_rated[p["name"]] = dict(I=i_, F=f_, T=t_)
            p["rated"] = param_rated[p["name"]]
    if len(m["flow"]) < 4:
        errors.append(f"{mid}: flow 少于 4 步")
    for i, st in enumerate(m["flow"]):
        if isinstance(st, str):
            if not st.strip():
                errors.append(f"{mid}.flow#{i + 1}: 文本为空")
            continue
        check_loc(st["loc"], f"{mid}.flow#{st['n']}")
        for k in ("phase", "actor", "title", "io", "why"):
            if not st.get(k):
                errors.append(f"{mid}.flow#{st['n']}: 缺少 {k}")
    if len(m["why"]) < 3:
        errors.append(f"{mid}: why 少于 3 条")
    for w in m["why"]:
        if "kind" in w:
            if w["kind"] not in ALLOWED_KINDS:
                errors.append(f"{mid}.why: 非法 kind {w['kind']}")
            if not w.get("x"):
                errors.append(f"{mid}.why: 文本为空")
            check_embedded(w.get("x"), f"{mid}.why")
        else:
            if not w.get("t") or not w.get("x"):
                errors.append(f"{mid}.why: 缺 t 或 x")
            check_loc(w.get("loc"), f"{mid}.why")
    if len(m["pitfalls"]) < 4:
        errors.append(f"{mid}: pitfalls 少于 4 条")
    for pt in m["pitfalls"]:
        check_loc(pt["loc"], f"{mid}.pitfalls")

# 规范化 flow：字符串条目转成 {t:"txt", x}，对象条目加 t:"step"
for m in modules:
    m["flow"] = [(dict(t="txt", x=st) if isinstance(st, str) else dict(t="step", **st)) for st in m["flow"]]

# steps
for name, steps in (("steps", A.STEPS), ("mcpSteps", A.MCP_STEPS)):
    nums = [s["n"] for s in steps]
    if nums != list(range(1, len(steps) + 1)):
        errors.append(f"{name}: 编号不连续 {nums}")
    for s in steps:
        for k in ("phase", "actor", "title", "io", "why"):
            if not s.get(k):
                errors.append(f"{name}#{s['n']}: 缺少 {k}")
        for md in s["modes"]:
            if md not in ALLOWED_MODES:
                errors.append(f"{name}#{s['n']}: 非法 mode {md}")
        check_loc(s["loc"], f"{name}#{s['n']}")

# structs
STRUCT_NOTES = {
    "RetryPolicy": "节点/图级重试策略（NamedTuple），默认 3 次、指数退避 0.5s 起、封顶 128s、开抖动。",
    "TimeoutPolicy": "单次尝试的超时策略：run_timeout 总时长、idle_timeout 无进展时长、refresh_on 决定何时刷新计时。",
    "CachePolicy": "步骤级缓存策略：key_func 生成 CacheKey、ttl 控制过期；缓存后端由 compile(cache=...) 注入。",
    "Interrupt": "一次中断记录：value（interrupt() 的参数）、resumable、ns、when 等。",
    "Send": "动态扇出指令：node + arg，调度器把它变成下一 superstep 的 PUSH 任务。",
    "Command": "节点返回值里的控制指令：update / goto / resume / graph 等，可同时改状态与决定下一步。",
    "StateSnapshot": "get_state() 返回的状态快照：values / next / config / metadata / created_at / parent_config / tasks 等。",
    "PregelTask": "对外暴露的任务视图（id/name/path/error/interrupts/state/result），常见于 get_state() 与 stream_mode=tasks。",
    "PregelExecutableTask": "引擎内部的工单：name/input/proc/writes/config/triggers/retry_policy/cache_key/id/path/writers/subgraphs。",
    "CacheKey": "缓存键 (ns, key)：ns 是节点命名空间，key 默认由输入哈希生成。",
    "PregelTaskWrites": "任务写入的聚合视图：用于 apply_writes 时同时给出 path/name/writes/triggers。",
    "PregelNode": "节点声明：channels(读)、triggers(触发订阅)、writers(写)、bound(实际函数/Runnable)、retry_policy、cache_policy 等。",
    "Checkpoint": "检查点主体：v(版本号)/id/ts/channel_values/channel_versions/versions_seen/updated_channels。",
    "CheckpointMetadata": "检查点元信息：source(input/loop/update/fork)、step、parents、run_id、counters_since_delta_snapshot。",
    "CheckpointTuple": "存储层返回的一条检查点记录：config、checkpoint、metadata、parent_config、pending_writes。",
    "JSONRPCRequest": "JSON-RPC 2.0 请求：jsonrpc=\"2.0\"、id、method、params。",
    "JSONRPCNotification": "JSON-RPC 2.0 通知：没有 id，不需要响应。",
    "JSONRPCResponse": "JSON-RPC 2.0 成功响应：jsonrpc、id、result。",
    "JSONRPCError": "JSON-RPC 2.0 错误响应：jsonrpc、id、error{code, message, data}。",
    "Implementation": "客户端/服务端实现描述：name、version，以及可选 title/websiteUrl/icons。",
    "InitializeRequestParams": "legacy 握手参数：protocolVersion、capabilities、clientInfo。",
    "InitializeResult": "握手响应：protocolVersion、capabilities、serverInfo、instructions。",
    "Tool": "工具定义：name、description、inputSchema、outputSchema、annotations 等。",
    "ListToolsResult": "tools/list 的返回：tools 列表（以及 nextCursor 分页字段）。",
    "CallToolRequestParams": "tools/call 参数：name、arguments（及 _meta 等扩展字段）。",
    "CallToolResult": "tools/call 返回：content、isError、structuredContent；工具级错误放在 result 内而非协议错误。",
    "InputRequiredResult": "2026 现代时代的多轮输入请求结果（服务端需要用户补充信息时返回）。",
    "TextContent": "最常用的内容块：type=\"text\" + text。",
    "ServerCapabilities": "服务端能力声明：tools/resources/prompts/logging/completions 等。",
    "ClientCapabilities": "客户端能力声明：roots/sampling/elicitation/experimental 等。",
    "StdioConnection": "langchain-mcp-adapters 的连接配置：command/args/env/cwd/encoding/session_kwargs 等。",
    "StreamableHttpConnection": "适配器的 Streamable HTTP 连接配置：url/headers/timeout/sse_read_timeout/terminate_on_close 等。",
}

structs = []
for s in FACTS["structs"]:
    note_txt = STRUCT_NOTES.get(s["cls"])
    if not note_txt:
        errors.append(f"struct {s['cls']}: 缺少说明 STRUCT_NOTES")
    spath = s["key"].rsplit(":", 1)[0]
    flds = []
    for fl in s["fields"]:
        fl2 = dict(fl)
        if fl.get("line"):
            fl2["loc"] = f"{spath}:{fl['line']}"
        flds.append(fl2)
    structs.append(dict(key=s["key"], cls=s["cls"], loc=s["loc"], kind=s["kind"], bases=s.get("bases", []),
                        doc=s.get("doc", ""), fields=flds, note=note_txt or ""))

# params（全量 81）
params = []
for name, q in FACTS["params"].items():
    repo = {"lg": "lg", "mcp": "mcp", "adapter": "adapters"}.get(name.split(".")[0], name.split(".")[0])
    group = ".".join(name.split(".")[:2])
    note = param_notes.get(name)
    auto = note is None
    if auto:
        note = f"自动扫描，未附人工讲解：默认值 {q['default']}，定义位置 {q['loc']}。"
    r_ = param_rated.get(name)
    params.append(dict(n=name, d=q["default"], loc=q["loc"], repo=repo, group=group, note=note, auto=auto,
                       mods=param_mods.get(name, []), rated=r_, I=(r_ or {}).get("I", 0),
                       F=(r_ or {}).get("F", 0), T=(r_ or {}).get("T", False)))

# glossary
glossary = []
for item in D.GLOSSARY:
    if len(item) != 3:
        errors.append(f"glossary 项格式错误: {item}")
        continue
    t, d, loc = item
    check_loc(loc, f"glossary:{t}")
    glossary.append(dict(t=t, d=d, loc=loc))

# checklist
checklist = []
for c in D.CHECKLIST:
    if c["s"] not in ALLOWED_CHECK:
        errors.append(f"checklist {c['k']}: 非法状态 {c['s']}")
    if c.get("loc"):
        check_loc(c["loc"], f"checklist:{c['k']}")
    checklist.append(dict(k=c["k"], s=c["s"], d=c["d"], loc=c.get("loc")))

# methods / versions（mcp 方法矩阵）
methods = json.loads(json.dumps(FACTS["mcpMethods"]))
for map_name, mp in methods["maps"].items():
    try:
        check_loc(norm_path(mp["loc"]), f"mcpMethods.{map_name}")
    except Exception as exc:  # pragma: no cover
        errors.append(f"mcpMethods.{map_name}: {exc}")
    for row in mp["rows"]:
        for k in ("method", "version", "type"):
            if not row.get(k):
                errors.append(f"mcpMethods.{map_name}: 行缺字段 {row}")
protocol = json.loads(json.dumps(FACTS["protocol"]))
plines = protocol.get("lines", {})
plines = plines.values() if isinstance(plines, dict) else plines
for ln in plines:
    check_loc(norm_path(ln if isinstance(ln, str) else ln.get("loc", "")), "protocol.lines")

for k in RATINGS:
    if k not in FACTS["params"]:
        errors.append(f"RATINGS 中的参数不存在: {k}")

if errors:
    print(f"VALIDATION FAILED: {len(errors)} 个问题", file=sys.stderr)
    for e in errors[:80]:
        print("  -", e, file=sys.stderr)
    sys.exit(1)

data = dict(
    meta=dict(FACTS["meta"], modules=[dict(id=m["id"], tag=m["tag"], title=m["title"], lead=m["lead"]) for m in modules],
              paramTotal=len(params), paramAnnotated=sum(1 for p in params if not p["auto"]),
              structTotal=len(structs), glossaryTotal=len(glossary), checklistTotal=len(checklist),
              paramRated=sum(1 for p in params if p["rated"]),
              stepTotal=len(A.STEPS), mcpStepTotal=len(A.MCP_STEPS),
              methodDistinct=len(set(r["method"] for mp in FACTS["mcpMethods"]["maps"].values() for r in mp["rows"])),
              methodRows=sum(len(mp["rows"]) for mp in FACTS["mcpMethods"]["maps"].values())),
    steps=A.STEPS, mcpSteps=A.MCP_STEPS, modules=modules, structs=structs, params=params,
    methods=methods, protocol=protocol, glossary=glossary, checklist=checklist, criteria=D.CRITERIA,
)

out_dir = os.path.join(ROOT, "assets")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(ROOT, "data", "report.json"), "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=1)
with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as fh:
    fh.write("/* 本文件由 tools/build_data.py 自动生成，请勿手工编辑。 */\n")
    fh.write("window.LANGGRAPH_MCP = ")
    json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(";\n")

notes_total = sum(len(m["purpose"]) for m in modules)
print("OK  modules=%d steps=%d mcpSteps=%d structs=%d params=%d (annotated %d) methods=%d glossary=%d checklist=%d notes=%d"
      % (len(modules), len(A.STEPS), len(A.MCP_STEPS), len(structs), len(params),
         sum(1 for p in params if not p["auto"]),
         sum(len(v["rows"]) for v in methods["maps"].values()), len(glossary), len(checklist), notes_total))
