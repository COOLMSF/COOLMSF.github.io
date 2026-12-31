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
from refs import FACTS, lines  # noqa: E402
import content_a as A  # noqa: E402
import content_b as B  # noqa: E402
import content_c as C  # noqa: E402
import content_d as D  # noqa: E402

ROOT = os.path.dirname(HERE)
ALLOWED_MODES = {"oh", "swe", "aider", "confirm"}
ALLOWED_KINDS = {"src", "comment", "infer", "warn"}
ALLOWED_CHECK = {"src", "comment", "infer", "unknown"}
errors = []

# 人工评分：I 影响大(1-3) / F 常调(1-3) / T 易误解(bool)。只评值得讲的参数，其余留空（页面上显示 —）。
RATINGS = {
    "oh.conversation.max_iteration_per_run": (3, 3, True),
    "oh.state.max_budget_per_run": (2, 2, False), "oh.state.stuck_detection": (2, 2, True),
    "oh.config.worktree": (3, 2, True), "oh.config.initial_message": (1, 2, False),
    "oh.stuck.max_events": (1, 1, False), "oh.stuck.action_observation": (2, 1, True),
    "oh.stuck.action_error": (2, 1, False), "oh.stuck.monologue": (2, 1, False),
    "oh.stuck.alternating_pattern": (1, 1, False),
    "oh.confirm.threshold": (3, 3, True), "oh.confirm.confirm_unknown": (3, 2, True),
    "oh.agent.include_security_risk_prediction": (2, 2, True), "oh.agent.include_action_summary": (1, 1, False),
    "oh.agent.tool_concurrency_limit": (3, 2, True),
    "oh.condenser.max_size": (3, 3, True), "oh.condenser.keep_first": (2, 2, True),
    "oh.condenser.max_tokens": (2, 2, False),
    "oh.llm.num_retries": (2, 2, False), "oh.llm.retry_multiplier": (1, 1, False),
    "oh.llm.retry_min_wait": (1, 2, False), "oh.llm.retry_max_wait": (1, 2, False),
    "oh.llm.timeout": (2, 2, True), "oh.llm.timeout_default": (2, 2, False),
    "oh.llm.stream_idle_timeout": (2, 2, True), "oh.llm.max_message_chars": (3, 2, True),
    "oh.llm.stream": (2, 3, True), "oh.llm.native_tool_calling": (2, 2, True),
    "oh.llm.caching_prompt": (1, 2, False),
    "oh.terminal.max_cmd_output_size": (3, 2, True), "oh.terminal.no_change_timeout": (3, 2, True),
    "oh.terminal.history_limit": (2, 1, False), "oh.terminal.poll_interval": (1, 1, False),
    "oh.terminal.min_poll_interval": (1, 1, False), "oh.terminal.tmux_width": (1, 1, False),
    "oh.terminal.tmux_height": (1, 1, False),
    "swe.agent.max_requeries": (3, 3, False),
    "swe.tools.execution_timeout": (3, 3, False), "swe.tools.install_timeout": (2, 2, False),
    "swe.tools.total_execution_timeout": (3, 2, False),
    "swe.tools.max_consecutive_execution_timeouts": (2, 1, False),
    "swe.tools.submit_command": (2, 1, False), "swe.tools.enable_bash_tool": (2, 1, True),
    "swe.env.post_startup_command_timeout": (2, 1, False), "swe.env.default_image": (2, 3, False),
    "swe.env.communicate_timeout": (2, 2, False),
    "swe.hist.polling": (2, 2, True), "swe.model.temperature": (2, 2, True),
    "swe.model.retries": (1, 1, False), "swe.model.min_wait": (1, 1, False),
    "swe.model.max_wait": (1, 1, False), "swe.model.delay": (1, 1, False),
    "swe.actionsampler.n_samples": (2, 2, False), "swe.actionsampler.min_n_samples": (1, 1, False),
    "swe.actionsampler.max_n_samples": (1, 1, False),
    "aider.coder.max_reflections": (3, 3, False), "aider.coder.auto_lint": (2, 2, False),
    "aider.coder.auto_test": (2, 2, True), "aider.model.retry_timeout": (1, 1, False),
    "aider.model.max_chat_history_tokens": (2, 2, True), "aider.model.map_tokens_floor": (2, 2, True),
    "aider.model.map_tokens_cap": (2, 2, True), "aider.model.map_tokens_divisor": (1, 1, False),
    "aider.model.edit_format_default": (3, 3, True), "aider.model.use_repo_map": (2, 3, True),
    "aider.model.streaming": (2, 3, False),
    "aider.args.stream": (2, 2, False), "aider.args.auto_commits": (2, 3, False),
    "aider.args.dirty_commits": (2, 2, True), "aider.args.auto_lint": (2, 2, False),
    "aider.args.auto_test": (2, 2, False), "aider.args.cache_prompts": (2, 2, True),
    "aider.args.map_tokens": (3, 3, True), "aider.args.map_refresh": (2, 2, False),
    "aider.args.map_multiplier_no_files": (2, 2, False), "aider.args.watch_files": (2, 1, False),
    "aider.args.check_update": (1, 2, False), "aider.history.max_tokens": (2, 2, False),
}


def check_loc(loc, where):
    if not loc or not isinstance(loc, str):
        errors.append(f"{where}: 缺少 loc")
        return
    if loc in FACTS["symbols"]:
        return
    m = re.match(r"^(.+\.(?:py|toml|yaml|md)):(\d+)$", loc)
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
        try:
            if not 1 <= ln <= len(lines(path)):
                errors.append(f"{where}: loc 行号越界 {loc}")
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
        return
    m = re.match(r"^(.+):(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        try:
            if not 1 <= ln <= len(lines(path)):
                errors.append(f"{where}: loc 行号越界 {loc}")
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
        return
    errors.append(f"{where}: 无法解析的 loc {loc}")


EMBED_LOC = re.compile(r"<code>([^<>\s]+?)\.(?:py|toml|yaml):([\w.]+)(?::(\d+))?</code>")


def check_embedded(x, where):
    """正文里用 <code>路径:行号</code> 或 <code>路径:符号</code> 形式嵌入的引用也要能校验。"""
    for m in EMBED_LOC.finditer(x or ""):
        raw = m.group(0)[len("<code>"):-len("</code>")]
        if raw in FACTS["symbols"]:
            continue
        path = raw.split(":")[0]
        mm = re.match(r"^(.+\.(?:py|toml|yaml)):(\d+)$", raw)
        if mm:
            try:
                if not 1 <= int(mm.group(2)) <= len(lines(mm.group(1))):
                    errors.append(f"{where}: 嵌入引用行号越界 {raw}")
            except FileNotFoundError:
                errors.append(f"{where}: 嵌入引用文件不存在 {raw}")
            continue
        if re.match(r"^(.+\.py):[A-Za-z_][\w.]*:\d+$", raw):
            continue
        errors.append(f"{where}: 无法解析的嵌入引用 {raw} ({path})")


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
        if "loc" in n and n["loc"]:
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
            if w.get("loc"):
                check_loc(w["loc"], f"{mid}.why")
            check_embedded(w.get("x"), f"{mid}.why")
        else:
            if not w.get("t") or not w.get("x"):
                errors.append(f"{mid}.why: 缺 t 或 x")
            check_loc(w.get("loc"), f"{mid}.why")
            check_embedded(w.get("x"), f"{mid}.why")
    if len(m["pitfalls"]) < 4:
        errors.append(f"{mid}: pitfalls 少于 4 条")
    for pt in m["pitfalls"]:
        check_loc(pt["loc"], f"{mid}.pitfalls")
        check_embedded(pt.get("wrong"), f"{mid}.pitfalls")
        check_embedded(pt.get("right"), f"{mid}.pitfalls")

# 规范化 flow：字符串条目转成 {t:"txt", x}，对象条目加 t:"step"
for m in modules:
    m["flow"] = [(dict(t="txt", x=st) if isinstance(st, str) else dict(t="step", **st)) for st in m["flow"]]

# steps
nums = [s["n"] for s in A.STEPS]
if nums != list(range(1, len(A.STEPS) + 1)):
    errors.append(f"steps: 编号不连续 {nums}")
for s in A.STEPS:
    for k in ("phase", "actor", "title", "io", "why"):
        if not s.get(k):
            errors.append(f"steps#{s['n']}: 缺少 {k}")
    if not s["modes"]:
        errors.append(f"steps#{s['n']}: 缺少 modes")
    for md in s["modes"]:
        if md not in ALLOWED_MODES:
            errors.append(f"steps#{s['n']}: 非法 mode {md}")
    check_loc(s["loc"], f"steps#{s['n']}")
    check_embedded(s.get("fastNote") or "", f"steps#{s['n']}")

# structs
STRUCT_NOTES = {
    "Event": "所有事件的基类：id / timestamp / source / parent_id；frozen 不可变，parent_id 让事件日志成为一棵可按分支回溯的树。",
    "ActionEvent": "Agent 决定调用某个工具时写入的事件：tool_name、tool_call_id、反序列化后的 action、security_risk、summary、thought 等。",
    "ObservationEvent": "工具执行完成后写入的事件：observation（结构化观察）、action_id、tool_name、tool_call_id。",
    "AgentErrorEvent": "工具不存在 / 参数校验失败 / 工具抛 ValueError 等“框架级错误”，source=agent，带 classification 与 validation_errors。",
    "UserRejectObservation": "用户在确认环节拒绝某次工具调用时写入的观察：拒绝原因与来源，作为 LLM 的下一步输入。",
    "MessageEvent": "用户或 Agent 的普通文本消息事件（llm_message、sender、 activated_skills 等），会被转成 LLM 消息。",
    "SystemPromptEvent": "会话开始时写入的系统提示事件：system_prompt 文本 + 当次暴露给 LLM 的 tools 列表 + dynamic_context。",
    "SecurityAnalysisEvent": "一次动作批次的风险分析结果快照：analyzer、policy、每个 action 的 risk 与 details。",
    "ConfirmationDecisionEvent": "调用方对等待确认的动作给出的显式决定（approved / rejected）与覆盖的 action_ids；仅记录，不进入 LLM 视图。",
    "Condensation": "上下文压缩事件：forgotten_event_ids、summary、summary_offset、llm_response_id；View 根据它跳过旧事件。",
    "MessageEditEvent": "对历史消息的编辑记录（target_event_id 等），用于在同批次编辑冲突时给出“第一处编辑生效”的判定。",
    "ConversationState": "一次会话的全部可变状态：agent、workspace、事件日志、执行状态、确认策略、安全分析器、stuck 开关、统计等。",
    "ConversationConfig": "StartConversationRequest 与服务端 StoredConversation 的公共配置：workspace、worktree、confirmation_policy、max_iterations、secrets 等。",
    "StuckDetectionThresholds": "卡死检测的四个阈值：action-observation 复读 4 次、action-error 3 次、独白 3 条、交替模式 6 次。",
    "ConversationStats": "按 usage_id 聚合的 LLM 用量统计（tokens / cost / latency 历史），可快照序列化。",
    "ConfirmRisky": "按风险阈值决定是否要人工确认的策略：阈值默认 HIGH，UNKNOWN 默认也要确认（confirm_unknown=True）。",
    "SecurityAnalysis": "单个动作的风险分析结果：risk + 可选 details（概率、置信度、理由等）。",
    "LLMSummarizingCondenser": "滚动式 LLM 摘要压缩器：保留前 keep_first 个事件，事件数超过 max_size（或 token 超限）时摘要中段。",
    "ToolAnnotations": "工具的 MCP 风格注解：readOnlyHint、destructiveHint、idempotentHint 等，只读工具会跳过风险预测。",
    "AgentBase": "Agent 的公共字段与生命周期：llm、tools、system_prompt 模板、condenser、critic、tool_concurrency_limit 等。",
    "Agent": "OpenHands 的主 Agent 实现：persona、include_security_risk_prediction、include_action_summary 与 _ActionBatch 执行逻辑。",
    "FileEditorAction": "str_replace 风格文件编辑工具的动作：command ∈ view/create/str_replace/insert/undo_edit、path、old_str/new_str 等。",
    "FileEditorObservation": "文件编辑工具的结果：command、path、prev_exist、old_content、new_content，可视化时生成 diff。",
    "TerminalAction": "终端工具动作：command、is_input（是否作为正在运行进程的按键输入）、timeout、reset。",
    "TerminalObservation": "终端工具结果：command、exit_code（-1 表示软超时仍在运行）、timeout、metadata、full_output_save_dir。",
    "DockerWorkspace": "基于 Docker 容器的远程工作区：working_dir、host、server_image、host_port、volumes、forward_env 等。",
    "StepOutput": "SWE-agent 单步结果：query/thought/action/output/observation/done/exit_status/submission/state 等。",
    "DefaultAgentConfig": "SWE-agent 主 Agent 配置：templates、tools、history_processors、model、max_requeries、action_sampler。",
    "ToolConfig": "SWE-agent 工具系统的总配置：filter、bundles、env_variables、submit_command、parse_function、超时与并发等。",
    "ToolFilterConfig": "命令黑名单：blocklist 前缀、blocklist_standalone 精确匹配、block_unless_regex 例外规则。",
    "Command": "SWE-agent 的一个“命令/工具”声明：name、docstring、signature、end_name、arguments 与 invoke_format。",
    "Argument": "Command 的单个参数声明：name、type、required、enum、argument_format（Jinja 模板）。",
    "EnvironmentConfig": "SWE-agent 环境配置：DeploymentConfig、repo、post_startup_commands 与超时。",
    "LastNObservations": "只保留最近 n 条 observations 的历史处理器，可配 polling、remove_output / keep_output 标签。",
    "GenericAPIModelConfig": "SWE-agent 通用模型配置：每实例/总成本上限、temperature、api_base、retry、delay、fallbacks 等。",
    "RetryConfig": "SWE-agent 的 LLM 重试配置：retries=20、min_wait=10、max_wait=120 秒。",
    "ModelSettings": "Aider 的模型级默认设置：edit_format（默认 whole）、use_repo_map、streaming、reasoning_tag 等。",
    "LintResult": "Aider linter 的结果：渲染给模型的文本 text 与需要高亮的行号列表 lines。",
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
    prefix = name.split(".")[0]
    repo = {"oh": "oh", "swe": "swe", "aider": "aider"}.get(prefix, prefix)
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

# 三框架对照
compare = []
for row in D.COMPARE:
    for k in ("dim", "oh", "swe", "aider"):
        if not row.get(k):
            errors.append(f"compare 行缺少 {k}: {row}")
    compare.append(dict(dim=row["dim"], oh=row["oh"], swe=row["swe"], aider=row["aider"]))

# 工具与格式清单（来自扫描）
for r_ in FACTS["aiderFormats"]:
    check_loc(r_["loc"], f"aiderFormats:{r_['cls']}")
for b in FACTS["sweBundles"]:
    check_loc(b["loc"], f"sweBundles:{b['name']}")
    if b.get("stateLoc"):
        check_loc(b["stateLoc"], f"sweBundles:{b['name']}.state")
for t in FACTS["ohTools"]:
    for d in t["toolClasses"]:
        check_loc(d["loc"], f"ohTools:{t['name']}.{d['cls']}")

for k in RATINGS:
    if k not in FACTS["params"]:
        errors.append(f"RATINGS 中的参数不存在: {k}")

if errors:
    print(f"VALIDATION FAILED: {len(errors)} 个问题", file=sys.stderr)
    for e in errors[:100]:
        print("  -", e, file=sys.stderr)
    sys.exit(1)

data = dict(
    meta=dict(FACTS["meta"], modules=[dict(id=m["id"], tag=m["tag"], title=m["title"], lead=m["lead"]) for m in modules],
              paramTotal=len(params), paramAnnotated=sum(1 for p in params if not p["auto"]),
              structTotal=len(structs), glossaryTotal=len(glossary), checklistTotal=len(checklist),
              paramRated=sum(1 for p in params if p["rated"]),
              stepTotal=len(A.STEPS),
              formatCount=len(FACTS["aiderFormats"]), ohToolCount=len(FACTS["ohTools"]),
              sweBundleCount=len(FACTS["sweBundles"]),
              modCount=len(modules)),
    steps=A.STEPS, modules=modules, structs=structs, params=params,
    compare=compare, formatMatrix=FACTS["aiderFormats"], ohTools=FACTS["ohTools"], sweBundles=FACTS["sweBundles"],
    glossary=glossary, checklist=checklist, criteria=D.CRITERIA,
)

out_dir = os.path.join(ROOT, "assets")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(ROOT, "data", "report.json"), "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=1)
with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as fh:
    fh.write("/* 本文件由 tools/build_data.py 自动生成，请勿手工编辑。 */\n")
    fh.write("window.CODING_AGENT = ")
    json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(";\n")

notes_total = sum(len(m["purpose"]) for m in modules)
print("OK  modules=%d steps=%d structs=%d params=%d (annotated %d, rated %d) formats=%d ohTools=%d sweBundles=%d glossary=%d checklist=%d notes=%d"
      % (len(modules), len(A.STEPS), len(structs), len(params),
         sum(1 for p in params if not p["auto"]), sum(1 for p in params if p["rated"]),
         len(FACTS["aiderFormats"]), len(FACTS["ohTools"]), len(FACTS["sweBundles"]),
         len(glossary), len(checklist), notes_total))
