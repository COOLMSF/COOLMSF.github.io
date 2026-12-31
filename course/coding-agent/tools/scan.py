#!/usr/bin/env python3
"""静态扫描 Coding Agent 的三个固定仓库（OpenHands software-agent-sdk / SWE-agent / Aider），
生成课程所需的全部结构性事实（符号行号、参数默认值、结构体字段、工具与编辑格式清单）。
不执行被扫描仓库的代码，不手抄行号或默认值。输出 data/facts.json。
"""
import ast
import json
import os
import re
import subprocess
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
GITROOT = {
    "ohsdk": HOME / "git" / "software-agent-sdk",
    "swe": HOME / "git" / "swe-agent",
    "aider": HOME / "git" / "aider",
}
# 路径前缀 -> 实际源码根目录
REPOS = {
    "sdk": GITROOT["ohsdk"] / "openhands-sdk" / "openhands" / "sdk",
    "tools": GITROOT["ohsdk"] / "openhands-tools" / "openhands" / "tools",
    "ws": GITROOT["ohsdk"] / "openhands-workspace" / "openhands" / "workspace",
    "server": GITROOT["ohsdk"] / "openhands-agent-server" / "openhands" / "agent_server",
    "swe": GITROOT["swe"] / "sweagent",
    "swetools": GITROOT["swe"] / "tools",
    "sweconfig": GITROOT["swe"] / "config",
    "aider": GITROOT["aider"] / "aider",
}
OUT = Path(__file__).resolve().parents[1] / "data" / "facts.json"


def sh(repo, *args):
    return subprocess.check_output(["git", "-C", str(GITROOT[repo]), *args], text=True).strip()


def read(repo, rel):
    p = REPOS[repo] / rel
    return p.read_text(encoding="utf-8", errors="replace")


def line_at(text, pos):
    return text.count("\n", 0, pos) + 1


# ---------------------------------------------------------------- symbols
SYMBOL_FILES = [
    # ---- OpenHands SDK
    "sdk/conversation/impl/local_conversation.py",
    "sdk/conversation/impl/remote_conversation.py",
    "sdk/conversation/base.py",
    "sdk/conversation/state.py",
    "sdk/conversation/event_store.py",
    "sdk/conversation/request.py",
    "sdk/conversation/types.py",
    "sdk/conversation/stuck_detector.py",
    "sdk/conversation/condensation.py",
    "sdk/conversation/secret_registry.py",
    "sdk/conversation/conversation.py",
    "sdk/agent/agent.py",
    "sdk/agent/base.py",
    "sdk/agent/parallel_executor.py",
    "sdk/agent/response_dispatch.py",
    "sdk/agent/stream_context.py",
    "sdk/event/base.py",
    "sdk/event/llm_convertible/action.py",
    "sdk/event/llm_convertible/observation.py",
    "sdk/event/llm_convertible/message.py",
    "sdk/event/llm_convertible/system.py",
    "sdk/event/security.py",
    "sdk/event/confirmation.py",
    "sdk/event/condenser.py",
    "sdk/event/message_edit.py",
    "sdk/security/confirmation_policy.py",
    "sdk/security/analyzer.py",
    "sdk/security/risk.py",
    "sdk/security/shell_parser.py",
    "sdk/security/_shell_ast.py",
    "sdk/security/ensemble.py",
    "sdk/security/llm_analyzer.py",
    "sdk/context/condenser/base.py",
    "sdk/context/condenser/llm_summarizing_condenser.py",
    "sdk/llm/llm.py",
    "sdk/tool/tool.py",
    "sdk/tool/schema.py",
    "sdk/workspace/base.py",
    "sdk/workspace/local.py",
    "sdk/trajectory/capture.py",
    "sdk/trajectory/journal.py",
    # ---- OpenHands tools
    "tools/file_editor/definition.py",
    "tools/file_editor/impl.py",
    "tools/file_editor/editor.py",
    "tools/terminal/definition.py",
    "tools/terminal/impl.py",
    "tools/terminal/terminal/tmux_terminal.py",
    "tools/terminal/terminal/subprocess_terminal.py",
    "tools/terminal/terminal/factory.py",
    "tools/terminal/terminal/terminal_session.py",
    "tools/apply_patch/definition.py",
    "tools/apply_patch/core.py",
    "tools/grep/impl.py",
    "tools/glob/impl.py",
    # ---- OpenHands workspace / server
    "ws/docker/workspace.py",
    "server/api.py",
    "server/conversation_router.py",
    "server/conversation_service.py",
    "server/event_router.py",
    "server/sockets.py",
    # ---- SWE-agent
    "swe/agent/agents.py",
    "swe/agent/models.py",
    "swe/agent/reviewer.py",
    "swe/agent/history_processors.py",
    "swe/agent/action_sampler.py",
    "swe/agent/problem_statement.py",
    "swe/tools/tools.py",
    "swe/tools/parsing.py",
    "swe/tools/commands.py",
    "swe/tools/bundle.py",
    "swe/tools/utils.py",
    "swe/environment/swe_env.py",
    "swe/environment/repo.py",
    "swe/run/run.py",
    "swe/run/run_single.py",
    "swe/run/run_batch.py",
    "swe/run/run_replay.py",
    "swe/run/run_shell.py",
    "swe/run/inspector_cli.py",
    # ---- Aider
    "aider/coders/base_coder.py",
    "aider/coders/editblock_coder.py",
    "aider/coders/udiff_coder.py",
    "aider/coders/wholefile_coder.py",
    "aider/coders/patch_coder.py",
    "aider/coders/search_replace.py",
    "aider/coders/architect_coder.py",
    "aider/coders/ask_coder.py",
    "aider/coders/context_coder.py",
    "aider/repomap.py",
    "aider/models.py",
    "aider/io.py",
    "aider/linter.py",
    "aider/repo.py",
    "aider/main.py",
    "aider/commands.py",
    "aider/args.py",
    "aider/history.py",
    "aider/watch.py",
    "aider/mdstream.py",
    "aider/reasoning_tags.py",
    "aider/diffs.py",
]


def split_prefix(path):
    repo, _, rel = path.partition("/")
    if repo not in REPOS:
        raise ValueError(f"unknown repo prefix: {path}")
    return repo, rel


def scan_symbols():
    symbols = {}
    for full in SYMBOL_FILES:
        repo, rel = split_prefix(full)
        text = read(repo, rel)
        try:
            tree = ast.parse(text)
        except SyntaxError as e:
            raise SystemExit(f"AST parse failed for {full}: {e}")
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols[f"{full}:{node.name}"] = f"{full}:{node.lineno}"
            elif isinstance(node, ast.ClassDef):
                symbols[f"{full}:{node.name}"] = f"{full}:{node.lineno}"
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols[f"{full}:{node.name}.{sub.name}"] = f"{full}:{sub.lineno}"
    return symbols


# ---------------------------------------------------------------- params
def P(name, full, pattern, group=1, flags=re.M | re.S):
    return dict(name=name, path=full, pattern=pattern, group=group, flags=flags)


# 默认值必须由正则从源码抓取；正则找不到则构建失败。
PARAM_SPECS = [
    # ---- OpenHands：会话循环与状态
    P("oh.conversation.max_iteration_per_run", "sdk/conversation/impl/local_conversation.py",
      r"max_iteration_per_run: int = (\d+)"),
    P("oh.state.max_iterations", "sdk/conversation/state.py",
      r"max_iterations: int = Field\(\s*default=(\d+),"),
    P("oh.state.max_budget_per_run", "sdk/conversation/state.py",
      r"max_budget_per_run: float \| None = Field\(\s*default=(\w+),"),
    P("oh.state.stuck_detection", "sdk/conversation/state.py",
      r"stuck_detection: bool = Field\(\s*default=(\w+),"),
    P("oh.config.max_iterations", "sdk/conversation/request.py",
      r"max_iterations: int = Field\(\s*default=(\d+),"),
    P("oh.config.worktree", "sdk/conversation/request.py",
      r"worktree: bool = Field\(\s*default=(\w+),"),
    P("oh.config.initial_message", "sdk/conversation/request.py",
      r"initial_message: SendMessageRequest \| None = Field\(\s*default=(\w+),"),
    # ---- OpenHands：卡死检测
    P("oh.stuck.max_events", "sdk/conversation/stuck_detector.py",
      r"MAX_EVENTS_TO_SCAN_FOR_STUCK_DETECTION: int = (\d+)"),
    P("oh.stuck.action_observation", "sdk/conversation/types.py",
      r"action_observation: int = Field\(\s*default=(\d+),"),
    P("oh.stuck.action_error", "sdk/conversation/types.py",
      r"action_error: int = Field\(\s*default=(\d+),"),
    P("oh.stuck.monologue", "sdk/conversation/types.py",
      r"monologue: int = Field\(\s*default=(\d+),"),
    P("oh.stuck.alternating_pattern", "sdk/conversation/types.py",
      r"alternating_pattern: int = Field\(\s*default=(\d+),"),
    # ---- OpenHands：确认与安全
    P("oh.confirm.threshold", "sdk/security/confirmation_policy.py",
      r"threshold: SecurityRisk = (SecurityRisk\.\w+)"),
    P("oh.confirm.confirm_unknown", "sdk/security/confirmation_policy.py",
      r"confirm_unknown: bool = (\w+)"),
    P("oh.agent.include_security_risk_prediction", "sdk/agent/agent.py",
      r"include_security_risk_prediction: bool = Field\(\s*default=(\w+),"),
    P("oh.agent.include_action_summary", "sdk/agent/agent.py",
      r"include_action_summary: bool = Field\(\s*default=(\w+),"),
    P("oh.agent.tool_concurrency_limit", "sdk/agent/base.py",
      r"tool_concurrency_limit: int = Field\(\s*default=(\d+),"),
    # ---- OpenHands：上下文压缩
    P("oh.condenser.max_size", "sdk/context/condenser/llm_summarizing_condenser.py",
      r"max_size: int = Field\(default=(\d+), gt=0\)"),
    P("oh.condenser.keep_first", "sdk/context/condenser/llm_summarizing_condenser.py",
      r"keep_first: int = Field\(default=(\d+), ge=0\)"),
    P("oh.condenser.max_tokens", "sdk/context/condenser/llm_summarizing_condenser.py",
      r"max_tokens: int \| None = (\w+)"),
    # ---- OpenHands：LLM 调用
    P("oh.llm.num_retries", "sdk/llm/llm.py",
      r"num_retries: int = Field\(default=(\d+), ge=0"),
    P("oh.llm.retry_multiplier", "sdk/llm/llm.py",
      r"retry_multiplier: float = Field\(default=([\d.]+), ge=0"),
    P("oh.llm.retry_min_wait", "sdk/llm/llm.py",
      r"retry_min_wait: int = Field\(default=(\d+), ge=0"),
    P("oh.llm.retry_max_wait", "sdk/llm/llm.py",
      r"retry_max_wait: int = Field\(\s*default=(\d+),"),
    P("oh.llm.timeout", "sdk/llm/llm.py",
      r"timeout: int \| None = Field\(\s*default=(\w+),"),
    P("oh.llm.timeout_default", "sdk/llm/llm.py",
      r"DEFAULT_LLM_TIMEOUT_SECONDS: Final\[int\] = (\d+)"),
    P("oh.llm.stream_idle_timeout", "sdk/llm/llm.py",
      r"stream_idle_timeout: float \| None = Field\(\s*default=(\d+),"),
    P("oh.llm.max_message_chars", "sdk/llm/llm.py",
      r"max_message_chars: int = Field\(\s*default=([\d_]+),"),
    P("oh.llm.stream", "sdk/llm/llm.py",
      r"\n    stream: bool = Field\(\s*default=(\w+),"),
    P("oh.llm.native_tool_calling", "sdk/llm/llm.py",
      r"native_tool_calling: bool = Field\(\s*default=(\w+),"),
    P("oh.llm.caching_prompt", "sdk/llm/llm.py",
      r"caching_prompt: bool = Field\(\s*default=(\w+),"),
    # ---- OpenHands：终端工具
    P("oh.terminal.max_cmd_output_size", "tools/terminal/constants.py",
      r"MAX_CMD_OUTPUT_SIZE: Final\[int\] = (\d+)"),
    P("oh.terminal.no_change_timeout", "tools/terminal/constants.py",
      r"NO_CHANGE_TIMEOUT_SECONDS: Final\[int\] = (\d+)"),
    P("oh.terminal.history_limit", "tools/terminal/constants.py",
      r"HISTORY_LIMIT: Final\[int\] = ([\d_]+)"),
    P("oh.terminal.poll_interval", "tools/terminal/constants.py",
      r"POLL_INTERVAL: Final\[float\] = ([\d.]+)"),
    P("oh.terminal.min_poll_interval", "tools/terminal/constants.py",
      r"MIN_POLL_INTERVAL: Final\[float\] = ([\d.]+)"),
    P("oh.terminal.tmux_width", "tools/terminal/constants.py",
      r"TMUX_SESSION_WIDTH: Final\[int\] = (\d+)"),
    P("oh.terminal.tmux_height", "tools/terminal/constants.py",
      r"TMUX_SESSION_HEIGHT: Final\[int\] = (\d+)"),
    # ---- SWE-agent：Agent 与工具
    P("swe.agent.max_requeries", "swe/agent/agents.py",
      r"max_requeries: int = (\d+)"),
    P("swe.tools.execution_timeout", "swe/tools/tools.py",
      r"execution_timeout: int = (\d+)"),
    P("swe.tools.install_timeout", "swe/tools/tools.py",
      r"install_timeout: int = (\d+)"),
    P("swe.tools.total_execution_timeout", "swe/tools/tools.py",
      r"total_execution_timeout: int = (\d+)"),
    P("swe.tools.max_consecutive_execution_timeouts", "swe/tools/tools.py",
      r"max_consecutive_execution_timeouts: int = (\d+)"),
    P("swe.tools.submit_command", "swe/tools/tools.py",
      r'submit_command: str = ("\w+")'),
    P("swe.tools.enable_bash_tool", "swe/tools/tools.py",
      r"enable_bash_tool: bool = (\w+)"),
    P("swe.filter.blocklist_error_template", "swe/tools/tools.py",
      r'blocklist_error_template: str = ("[^"]+")'),
    # ---- SWE-agent：环境
    P("swe.env.post_startup_command_timeout", "swe/environment/swe_env.py",
      r"post_startup_command_timeout: int = (\d+)"),
    P("swe.env.default_image", "swe/environment/swe_env.py",
      r'DockerDeploymentConfig\(image="([^"]+)"'),
    P("swe.env.communicate_timeout", "swe/environment/swe_env.py",
      r"timeout: int \| float = (\d+)"),
    # ---- SWE-agent：历史处理器
    P("swe.hist.polling", "swe/agent/history_processors.py",
      r"polling: int = (\d+)"),
    # ---- SWE-agent：模型与动作采样
    P("swe.model.temperature", "swe/agent/models.py",
      r"temperature: float = ([\d.]+)"),
    P("swe.model.retries", "swe/agent/models.py",
      r"retries: int = (\d+)"),
    P("swe.model.min_wait", "swe/agent/models.py",
      r"min_wait: float = (\d+)"),
    P("swe.model.max_wait", "swe/agent/models.py",
      r"max_wait: float = (\d+)"),
    P("swe.model.delay", "swe/agent/models.py",
      r"delay: float = ([\d.]+)"),
    P("swe.actionsampler.n_samples", "swe/agent/action_sampler.py",
      r"n_samples: int = (\d+)"),
    P("swe.actionsampler.min_n_samples", "swe/agent/action_sampler.py",
      r"min_n_samples: int = (\d+)"),
    P("swe.actionsampler.max_n_samples", "swe/agent/action_sampler.py",
      r"max_n_samples: int = (\d+)"),
    # ---- Aider：Coder 与命令参数
    P("aider.coder.max_reflections", "aider/coders/base_coder.py",
      r"max_reflections = (\d+)"),
    P("aider.coder.auto_lint", "aider/coders/base_coder.py",
      r"auto_lint = (\w+)"),
    P("aider.coder.auto_test", "aider/coders/base_coder.py",
      r"auto_test = (\w+)"),
    P("aider.model.retry_timeout", "aider/models.py",
      r"RETRY_TIMEOUT = (\d+)"),
    P("aider.model.max_chat_history_tokens", "aider/models.py",
      r"max_chat_history_tokens = (\d+)"),
    P("aider.model.map_tokens_floor", "aider/models.py",
      r"map_tokens = (\d+)"),
    P("aider.model.map_tokens_cap", "aider/models.py",
      r"map_tokens = min\(map_tokens, (\d+)\)"),
    P("aider.model.map_tokens_divisor", "aider/models.py",
      r"map_tokens = max_inp_tokens / (\d+)"),
    P("aider.model.edit_format_default", "aider/models.py",
      r'edit_format: str = ("\w+")'),
    P("aider.model.use_repo_map", "aider/models.py",
      r"use_repo_map: bool = (\w+)"),
    P("aider.model.streaming", "aider/models.py",
      r"streaming: bool = (\w+)"),
    P("aider.args.stream", "aider/args.py",
      r'"--stream",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.auto_commits", "aider/args.py",
      r'"--auto-commits",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.dirty_commits", "aider/args.py",
      r'"--dirty-commits",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.auto_lint", "aider/args.py",
      r'"--auto-lint",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.auto_test", "aider/args.py",
      r'"--auto-test",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.cache_prompts", "aider/args.py",
      r'"--cache-prompts",[\s\S]{0,140}?default=(\w+)'),
    P("aider.args.map_tokens", "aider/args.py",
      r'"--map-tokens",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.map_refresh", "aider/args.py",
      r'"--map-refresh",[\s\S]{0,200}?default=("auto")'),
    P("aider.args.map_multiplier_no_files", "aider/args.py",
      r'"--map-multiplier-no-files",[\s\S]{0,80}?default=(\d+)'),
    P("aider.args.watch_files", "aider/args.py",
      r'"--watch-files",[\s\S]{0,120}?default=(\w+)'),
    P("aider.args.check_update", "aider/args.py",
      r'"--check-update",[\s\S]{0,140}?default=(\w+)'),
    P("aider.history.max_tokens", "aider/history.py",
      r"max_tokens=(\d+)"),
]


def scan_params():
    out = {}
    for spec in PARAM_SPECS:
        repo, rel = split_prefix(spec["path"])
        text = read(repo, rel)
        m = re.search(spec["pattern"], text, spec["flags"])
        if not m:
            raise SystemExit(f"param regex not found: {spec['name']} in {spec['path']}")
        raw = m.group(spec["group"]) if spec["group"] else m.group(0)
        raw = raw.strip()
        line = line_at(text, m.start(spec["group"]) if spec["group"] else m.start())
        out[spec["name"]] = {"name": spec["name"], "default": raw, "raw": raw,
                             "loc": f"{spec['path']}:{line}"}
    return out


# ---------------------------------------------------------------- structs
STRUCT_TARGETS = [
    # OpenHands 事件与状态
    "sdk/event/base.py:Event",
    "sdk/event/llm_convertible/action.py:ActionEvent",
    "sdk/event/llm_convertible/observation.py:ObservationEvent",
    "sdk/event/llm_convertible/observation.py:AgentErrorEvent",
    "sdk/event/llm_convertible/observation.py:UserRejectObservation",
    "sdk/event/llm_convertible/message.py:MessageEvent",
    "sdk/event/llm_convertible/system.py:SystemPromptEvent",
    "sdk/event/security.py:SecurityAnalysisEvent",
    "sdk/event/confirmation.py:ConfirmationDecisionEvent",
    "sdk/event/condenser.py:Condensation",
    "sdk/event/message_edit.py:MessageEditEvent",
    "sdk/conversation/state.py:ConversationState",
    "sdk/conversation/request.py:ConversationConfig",
    "sdk/conversation/types.py:StuckDetectionThresholds",
    "sdk/conversation/conversation_stats.py:ConversationStats",
    "sdk/security/confirmation_policy.py:ConfirmRisky",
    "sdk/security/analyzer.py:SecurityAnalysis",
    "sdk/context/condenser/llm_summarizing_condenser.py:LLMSummarizingCondenser",
    "sdk/tool/tool.py:ToolAnnotations",
    "sdk/agent/base.py:AgentBase",
    "sdk/agent/agent.py:Agent",
    "tools/file_editor/definition.py:FileEditorAction",
    "tools/file_editor/definition.py:FileEditorObservation",
    "tools/terminal/definition.py:TerminalAction",
    "tools/terminal/definition.py:TerminalObservation",
    "ws/docker/workspace.py:DockerWorkspace",
    # SWE-agent
    "swe/types.py:StepOutput",
    "swe/agent/agents.py:DefaultAgentConfig",
    "swe/tools/tools.py:ToolConfig",
    "swe/tools/tools.py:ToolFilterConfig",
    "swe/tools/commands.py:Command",
    "swe/tools/commands.py:Argument",
    "swe/environment/swe_env.py:EnvironmentConfig",
    "swe/agent/history_processors.py:LastNObservations",
    "swe/agent/models.py:GenericAPIModelConfig",
    "swe/agent/models.py:RetryConfig",
    # Aider
    "aider/models.py:ModelSettings",
    "aider/linter.py:LintResult",
]


def _doc_of(node):
    if (node.body and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)):
        return " ".join(node.body[0].value.value.strip().split("\n")[0].split())
    return ""


def _is_classvar(annotation):
    txt = ast.unparse(annotation) if annotation is not None else ""
    return "ClassVar" in txt


def scan_structs():
    out = []
    for full in STRUCT_TARGETS:
        path, _, cls_name = full.rpartition(":")
        repo, rel = split_prefix(path)
        text = read(repo, rel)
        tree = ast.parse(text)
        node = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls_name), None)
        if node is None:
            raise SystemExit(f"struct class not found: {full}")
        fields = []
        body = node.body
        for i, stmt in enumerate(body):
            if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                if _is_classvar(stmt.annotation):
                    continue
                name = stmt.target.id
                typ = ast.unparse(stmt.annotation)
                default = ast.unparse(stmt.value) if stmt.value is not None else ""
                doc = ""
                if i + 1 < len(body):
                    nxt = body[i + 1]
                    if (isinstance(nxt, ast.Expr) and isinstance(nxt.value, ast.Constant)
                            and isinstance(nxt.value.value, str)):
                        doc = " ".join(nxt.value.value.strip().split("\n")[0].split())
                fields.append({"name": name, "type": typ, "default": default,
                               "doc": doc, "line": stmt.lineno})
        bases = [ast.unparse(b) for b in node.bases]
        out.append({"key": full, "cls": cls_name, "loc": f"{full}:{node.lineno}",
                    "kind": type(node).__name__, "bases": bases,
                    "doc": _doc_of(node), "fields": fields})
    return out


# ---------------------------------------------------------------- Aider 编辑格式
def scan_aider_formats():
    base = REPOS["aider"] / "coders"
    rows = []
    for p in sorted(base.glob("*.py")):
        rel = f"aider/coders/{p.name}"
        try:
            tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            fmt = None
            fmt_line = None
            for stmt in node.body:
                if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                        and isinstance(stmt.targets[0], ast.Name) and stmt.targets[0].id == "edit_format"
                        and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str)):
                    fmt = stmt.value.value
                    fmt_line = stmt.lineno
            if fmt:
                rows.append({"cls": node.name, "format": fmt, "loc": f"{rel}:{fmt_line}",
                             "file": rel, "base": [ast.unparse(b) for b in node.bases],
                             "classes": [ast.unparse(b) for b in node.bases]})
    return rows


# ---------------------------------------------------------------- OpenHands 工具目录
def scan_oh_tools():
    base = REPOS["tools"]
    rows = []
    for d in sorted(p for p in base.iterdir() if p.is_dir()):
        files = [p for p in d.rglob("*.py") if "__pycache__" not in p.parts]
        if not files:
            continue
        lines = sum(p.read_bytes().count(b"\n") for p in files)
        defs = []
        for p in files:
            if p.name != "definition.py":
                continue
            rel = "tools/" + p.relative_to(base).as_posix()
            try:
                tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
            except SyntaxError:
                continue
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    bases = [ast.unparse(b) for b in node.bases]
                    if any("ToolDefinition" in b for b in bases):
                        defs.append({"cls": node.name, "loc": f"{rel}:{node.lineno}"})
        rows.append({"name": d.name, "files": len(files), "lines": lines, "toolClasses": defs,
                     "hasDefinition": any(p.name == "definition.py" for p in files)})
    return rows


# ---------------------------------------------------------------- SWE-agent 工具包
def _bundle_tools(text):
    names = []
    in_tools = False
    for line in text.splitlines():
        if re.match(r"^tools:\s*$", line):
            in_tools = True
            continue
        if in_tools:
            if line and not line.startswith(" "):
                break
            m = re.match(r"^  ([A-Za-z0-9_\-]+):\s*$", line)
            if m:
                names.append(m.group(1))
    return names


def scan_swe_bundles():
    base = REPOS["swetools"]
    rows = []
    for cfg in sorted(base.glob("*/config.yaml")):
        rel = f"swetools/{cfg.parent.name}/config.yaml"
        text = cfg.read_text(encoding="utf-8", errors="replace")
        state_cmd = None
        state_line = None
        for i, line in enumerate(text.splitlines(), 1):
            m = re.match(r"^state_command:\s*(.+)$", line)
            if m:
                state_cmd = m.group(1).strip().strip('"\'')
                state_line = i
                break
        rows.append({"name": cfg.parent.name, "tools": _bundle_tools(text), "stateCommand": state_cmd,
                     "loc": f"{rel}:1", "stateLoc": f"{rel}:{state_line}" if state_line else None})
    return rows


# ---------------------------------------------------------------- meta
def count_py(repo, subdirs):
    files = lines = 0
    for sd in subdirs:
        base = GITROOT[repo] / sd
        for p in base.rglob("*.py"):
            if "__pycache__" in p.parts:
                continue
            files += 1
            with open(p, "rb") as f:
                lines += f.read().count(b"\n")
    return files, lines


def scan_meta(facts):
    meta = {}
    for key, repo in (("ohsdk", "ohsdk"), ("swe", "swe"), ("aider", "aider")):
        meta[f"{key}_commit"] = sh(repo, "rev-parse", "--short", "HEAD")
        meta[f"{key}_full_commit"] = sh(repo, "rev-parse", "HEAD")
        meta[f"{key}_date"] = sh(repo, "log", "-1", "--format=%cd", "--date=short")
        meta[f"{key}_branch"] = sh(repo, "rev-parse", "--abbrev-ref", "HEAD")
    sdk_f, sdk_l = count_py("ohsdk", ["openhands-sdk/openhands/sdk"])
    tools_f, tools_l = count_py("ohsdk", ["openhands-tools/openhands/tools"])
    ws_f, ws_l = count_py("ohsdk", ["openhands-workspace/openhands/workspace"])
    srv_f, srv_l = count_py("ohsdk", ["openhands-agent-server/openhands/agent_server"])
    swe_f, swe_l = count_py("swe", ["sweagent"])
    aider_f, aider_l = count_py("aider", ["aider"])
    meta.update({
        "sdkFiles": sdk_f, "sdkLines": sdk_l,
        "toolsFiles": tools_f, "toolsLines": tools_l,
        "wsFiles": ws_f, "wsLines": ws_l,
        "srvFiles": srv_f, "srvLines": srv_l,
        "sweFiles": swe_f, "sweLines": swe_l,
        "aiderFiles": aider_f, "aiderLines": aider_l,
        "symbolCount": len(facts["symbols"]),
        "paramCount": len(facts["params"]),
        "structCount": len(facts["structs"]),
        "structFieldCount": sum(len(s["fields"]) for s in facts["structs"]),
        "aiderFormatCount": len(facts["aiderFormats"]),
        "ohToolCount": len([t for t in facts["ohTools"] if t["hasDefinition"]]),
        "sweBundleCount": len(facts["sweBundles"]),
    })
    return meta


def main():
    facts = {
        "symbols": scan_symbols(),
        "params": scan_params(),
        "structs": scan_structs(),
        "aiderFormats": scan_aider_formats(),
        "ohTools": scan_oh_tools(),
        "sweBundles": scan_swe_bundles(),
    }
    facts["meta"] = scan_meta(facts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    m = facts["meta"]
    print(f"facts.json written: {len(facts['symbols'])} symbols, {len(facts['params'])} params, "
          f"{len(facts['structs'])} structs ({m['structFieldCount']} fields), "
          f"{m['aiderFormatCount']} aider formats, {m['ohToolCount']} oh tools, {m['sweBundleCount']} swe bundles")
    print("commits:", {k: m[k] for k in m if k.endswith("_commit")})


if __name__ == "__main__":
    main()
