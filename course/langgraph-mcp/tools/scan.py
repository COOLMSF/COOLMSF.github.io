#!/usr/bin/env python3
"""静态扫描 LangGraph / MCP Python SDK / langchain-mcp-adapters 三个固定仓库，
生成课程所需的全部结构性事实（符号行号、参数默认值、结构体字段、协议方法矩阵）。
不执行被扫描仓库的代码，不手抄行号或默认值。输出 data/facts.json。
"""
import ast
import json
import os
import re
import subprocess
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
REPOS = {
    "langgraph": HOME / "git" / "langgraph",
    "mcp": HOME / "git" / "modelcontextprotocol-python-sdk",
    "adapters": HOME / "git" / "langchain-mcp-adapters",
}
OUT = Path(__file__).resolve().parents[1] / "data" / "facts.json"


def sh(repo, *args):
    return subprocess.check_output(["git", "-C", str(REPOS[repo]), *args], text=True).strip()


def read(repo, rel):
    p = REPOS[repo] / rel
    return p.read_text(encoding="utf-8", errors="replace")


def line_at(text, pos):
    return text.count("\n", 0, pos) + 1


# ---------------------------------------------------------------- symbols
SYMBOL_FILES = [
    "langgraph/libs/langgraph/langgraph/graph/state.py",
    "langgraph/libs/langgraph/langgraph/pregel/main.py",
    "langgraph/libs/langgraph/langgraph/pregel/_loop.py",
    "langgraph/libs/langgraph/langgraph/pregel/_algo.py",
    "langgraph/libs/langgraph/langgraph/pregel/_runner.py",
    "langgraph/libs/langgraph/langgraph/pregel/_read.py",
    "langgraph/libs/langgraph/langgraph/pregel/_write.py",
    "langgraph/libs/langgraph/langgraph/pregel/_retry.py",
    "langgraph/libs/langgraph/langgraph/pregel/_checkpoint.py",
    "langgraph/libs/langgraph/langgraph/pregel/_executor.py",
    "langgraph/libs/langgraph/langgraph/types.py",
    "langgraph/libs/langgraph/langgraph/constants.py",
    "langgraph/libs/langgraph/langgraph/_internal/_constants.py",
    "langgraph/libs/langgraph/langgraph/_internal/_config.py",
    "langgraph/libs/langgraph/langgraph/_internal/_retry.py",
    "langgraph/libs/langgraph/langgraph/func/__init__.py",
    "langgraph/libs/langgraph/langgraph/channels/base.py",
    "langgraph/libs/langgraph/langgraph/channels/last_value.py",
    "langgraph/libs/langgraph/langgraph/channels/binop.py",
    "langgraph/libs/langgraph/langgraph/channels/topic.py",
    "langgraph/libs/langgraph/langgraph/channels/named_barrier_value.py",
    "langgraph/libs/langgraph/langgraph/channels/ephemeral_value.py",
    "langgraph/libs/langgraph/langgraph/channels/delta.py",
    "langgraph/libs/langgraph/langgraph/channels/any_value.py",
    "langgraph/libs/langgraph/langgraph/channels/untracked_value.py",
    "langgraph/libs/checkpoint/langgraph/checkpoint/base/__init__.py",
    "langgraph/libs/checkpoint/langgraph/checkpoint/memory/__init__.py",
    "langgraph/libs/prebuilt/langgraph/prebuilt/tool_node.py",
    "langgraph/libs/prebuilt/langgraph/prebuilt/chat_agent_executor.py",
    "langgraph/libs/cli/langgraph_cli/cli.py",
    "langgraph/libs/cli/langgraph_cli/config.py",
    "langgraph/libs/cli/langgraph_cli/constants.py",
    "mcp/src/mcp/client/session.py",
    "mcp/src/mcp/client/client.py",
    "mcp/src/mcp/client/stdio.py",
    "mcp/src/mcp/client/streamable_http.py",
    "mcp/src/mcp/client/sse.py",
    "mcp/src/mcp/server/session.py",
    "mcp/src/mcp/server/stdio.py",
    "mcp/src/mcp/server/streamable_http.py",
    "mcp/src/mcp/server/streamable_http_manager.py",
    "mcp/src/mcp/server/sse.py",
    "mcp/src/mcp/server/lowlevel/server.py",
    "mcp/src/mcp/server/mcpserver/server.py",
    "mcp/src/mcp/server/runner.py",
    "mcp/src/mcp/server/transport_security.py",
    "mcp/src/mcp/shared/jsonrpc_dispatcher.py",
    "mcp/src/mcp/shared/inbound.py",
    "mcp/src/mcp/shared/message.py",
    "mcp/src/mcp/shared/dispatcher.py",
    "mcp/src/mcp/shared/peer.py",
    "mcp/src/mcp/shared/direct_dispatcher.py",
    "mcp/src/mcp/cli/cli.py",
    "mcp/src/mcp-types/mcp_types/version.py",
    "mcp/src/mcp-types/mcp_types/jsonrpc.py",
    "mcp/src/mcp-types/mcp_types/methods.py",
    "mcp/src/mcp-types/mcp_types/_types.py",
    "adapters/langchain_mcp_adapters/client.py",
    "adapters/langchain_mcp_adapters/tools.py",
    "adapters/langchain_mcp_adapters/sessions.py",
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
def P(name, full, pattern, group=1, flags=re.M | re.S, eval_expr=False, label=None):
    return dict(name=name, path=full, pattern=pattern, group=group, flags=flags,
                eval_expr=eval_expr, label=label)


# 默认值必须由正则从源码抓取；正则找不到则构建失败。
PARAM_SPECS = [
    # ---- LangGraph：编译与图入口
    P("lg.compile.checkpointer", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"def compile\(\s*self,\s*checkpointer: Checkpointer = (\w+)"),
    P("lg.compile.cache", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"def compile\([\s\S]{0,200}?cache: BaseCache \| None = (\w+)"),
    P("lg.compile.store", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"def compile\([\s\S]{0,240}?store: BaseStore \| None = (\w+)"),
    P("lg.compile.interrupt_before", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"interrupt_before: All \| list\[str\] \| None = (\w+)"),
    P("lg.compile.interrupt_after", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"interrupt_after: All \| list\[str\] \| None = (\w+)"),
    P("lg.compile.debug", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"debug: bool = (\w+)"),
    P("lg.compile.name", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"name: str \| None = (\w+)"),
    P("lg.state.context_schema", "langgraph/libs/langgraph/langgraph/graph/state.py",
      r"context_schema: type\[ContextT\] \| None = (\w+)"),
    # ---- LangGraph：Pregel 运行器
    P("lg.pregel.stream_mode", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,900}?stream_mode: StreamMode = (\"\w+\")"),
    P("lg.pregel.step_timeout", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,1200}?step_timeout: float \| None = (\w+)"),
    P("lg.pregel.name", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,1800}?name: str = (\"\w+\")"),
    P("lg.pregel.retry_policy", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,1200}?retry_policy: RetryPolicy \| Sequence\[RetryPolicy\] = (\(\))"),
    P("lg.pregel.cache_policy", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,1400}?cache_policy: CachePolicy \| None = (\w+)"),
    P("lg.pregel.durability", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r'durability = config\.get\(CONF, \{\}\)\.get\(CONFIG_KEY_DURABILITY, (\"\w+\")\)'),
    P("lg.invoke.version", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r'def invoke\([\s\S]{0,1800}?version: Literal\["v1", "v2"\] = (\"\w+\")'),
    # ---- LangGraph：策略对象
    P("lg.retry.initial_interval", "langgraph/libs/langgraph/langgraph/types.py",
      r"initial_interval: float = ([\d.]+)"),
    P("lg.retry.backoff_factor", "langgraph/libs/langgraph/langgraph/types.py",
      r"backoff_factor: float = ([\d.]+)"),
    P("lg.retry.max_interval", "langgraph/libs/langgraph/langgraph/types.py",
      r"max_interval: float = ([\d.]+)"),
    P("lg.retry.max_attempts", "langgraph/libs/langgraph/langgraph/types.py",
      r"max_attempts: int = (\d+)"),
    P("lg.retry.jitter", "langgraph/libs/langgraph/langgraph/types.py",
      r"jitter: bool = (\w+)"),
    P("lg.retry.retry_on", "langgraph/libs/langgraph/langgraph/types.py",
      r"= (default_retry_on)\b"),
    P("lg.cache.ttl", "langgraph/libs/langgraph/langgraph/types.py",
      r"ttl: int \| None = (\w+)"),
    P("lg.timeout.run_timeout", "langgraph/libs/langgraph/langgraph/types.py",
      r"class TimeoutPolicy:[\s\S]{0,900}?run_timeout: float \| timedelta \| None = (\w+)"),
    P("lg.timeout.idle_timeout", "langgraph/libs/langgraph/langgraph/types.py",
      r"class TimeoutPolicy:[\s\S]{0,1000}?idle_timeout: float \| timedelta \| None = (\w+)"),
    P("lg.timeout.refresh_on", "langgraph/libs/langgraph/langgraph/types.py",
      r'refresh_on: Literal\["auto", "heartbeat"\] = (\"\w+\")'),
    # ---- LangGraph：prebuilt / 默认限制
    P("lg.toolnode.name", "langgraph/libs/prebuilt/langgraph/prebuilt/tool_node.py",
      r"class ToolNode\(RunnableCallable\):[\s\S]{0,16000}?def __init__\([\s\S]{0,400}?name: str = (\"\w+\")"),
    P("lg.toolnode.messages_key", "langgraph/libs/prebuilt/langgraph/prebuilt/tool_node.py",
      r"class ToolNode\(RunnableCallable\):[\s\S]{0,16000}?def __init__\([\s\S]{0,600}?messages_key: str = (\"\w+\")"),
    P("lg.toolnode.handle_tool_errors", "langgraph/libs/prebuilt/langgraph/prebuilt/tool_node.py",
      r"def __init__\([\s\S]{0,600}?= (_default_handle_tool_errors)"),
    P("lg.react.version", "langgraph/libs/prebuilt/langgraph/prebuilt/chat_agent_executor.py",
      r'version: Literal\["v1", "v2"\] = (\"\w+\")'),
    P("lg.react.debug", "langgraph/libs/prebuilt/langgraph/prebuilt/chat_agent_executor.py",
      r"def create_react_agent\([\s\S]{0,2600}?debug: bool = (\w+)"),
    P("lg.recursion_limit", "langgraph/libs/langgraph/langgraph/_internal/_config.py",
      r'getenv\("LANGGRAPH_DEFAULT_RECURSION_LIMIT", "(\d+)"\)'),
    P("lg.delta.max_supersteps", "langgraph/libs/langgraph/langgraph/_internal/_config.py",
      r'getenv\("LANGGRAPH_DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT", "(\d+)"\)'),
    P("lg.checkpoint.version", "langgraph/libs/checkpoint/langgraph/checkpoint/base/__init__.py",
      r"^LATEST_VERSION = (\d+)$"),
    P("lg.pregel.stream_eager", "langgraph/libs/langgraph/langgraph/pregel/main.py",
      r"def __init__\([\s\S]{0,900}?stream_eager: bool = (\w+)"),
    P("lg.delta.snapshot_frequency", "langgraph/libs/langgraph/langgraph/channels/delta.py",
      r"snapshot_frequency: int = (\d+)"),
    # ---- MCP：版本与客户端
    P("mcp.protocol.default_negotiated", "mcp/src/mcp-types/mcp_types/_types.py",
      r'DEFAULT_NEGOTIATED_VERSION: Final\[str\] = ("[\d-]+")'),
    P("mcp.client.read_timeout", "mcp/src/mcp/client/session.py",
      r"def __init__\([\s\S]{0,400}?read_timeout_seconds: float \| None = (\w+)"),
    P("mcp.client.validate_tool_results", "mcp/src/mcp/client/session.py",
      r"validate_tool_results: bool = (\w+)"),
    P("mcp.client.default_client_name", "mcp/src/mcp/client/session.py",
      r'DEFAULT_CLIENT_INFO = types\.Implementation\(name="([^"]+)"'),
    P("mcp.client.default_client_version", "mcp/src/mcp/client/session.py",
      r'DEFAULT_CLIENT_INFO = types\.Implementation\(name="[^"]+", version="([^"]+)"\)'),
    # ---- MCP：stdio
    P("mcp.stdio.encoding", "mcp/src/mcp/client/stdio.py", r'encoding: str = ("[^"]+")'),
    P("mcp.stdio.encoding_error_handler", "mcp/src/mcp/client/stdio.py",
      r'encoding_error_handler: Literal\["strict", "ignore", "replace"\] = ("\w+")'),
    P("mcp.stdio.process_termination_timeout", "mcp/src/mcp/client/stdio.py",
      r"PROCESS_TERMINATION_TIMEOUT = ([\d.]+)"),
    P("mcp.stdio.force_kill_timeout", "mcp/src/mcp/client/stdio.py",
      r"FORCE_KILL_TIMEOUT = ([\d.]+)"),
    # ---- MCP：Streamable HTTP
    P("mcp.http.session_idle_timeout", "mcp/src/mcp/server/streamable_http_manager.py",
      r"DEFAULT_SESSION_IDLE_TIMEOUT: Final = (30 \* 60)", eval_expr=True),
    P("mcp.http.max_sessions", "mcp/src/mcp/server/streamable_http_manager.py",
      r"DEFAULT_MAX_SESSIONS: Final = ([\d_]+)"),
    P("mcp.http.max_request_body_size", "mcp/src/mcp/server/transport_security.py",
      r"DEFAULT_MAX_REQUEST_BODY_SIZE: Final = (4 \* 1024 \* 1024)", eval_expr=True),
    P("mcp.http.json_response", "mcp/src/mcp/server/streamable_http_manager.py",
      r"def __init__\([\s\S]{0,900}?json_response: bool = (\w+)"),
    P("mcp.http.stateless", "mcp/src/mcp/server/streamable_http_manager.py",
      r"def __init__\([\s\S]{0,900}?stateless: bool = (\w+)"),
    P("mcp.http.retry_interval", "mcp/src/mcp/server/streamable_http_manager.py",
      r"def __init__\([\s\S]{0,900}?retry_interval: int \| None = (\w+)"),
    P("mcp.http.json_cancel_on_disconnect", "mcp/src/mcp/server/streamable_http_manager.py",
      r"json_cancel_on_disconnect: bool = (\w+)"),
    P("mcp.transport.idle_timeout", "mcp/src/mcp/server/streamable_http.py",
      r"class StreamableHTTPServerTransport:[\s\S]{0,3000}?idle_timeout: float \| None = (\w+)"),
    P("mcp.http.session_id_header", "mcp/src/mcp/server/streamable_http.py",
      r'MCP_SESSION_ID_HEADER = ("[^"]+")'),
    P("mcp.client.reconnection_delay_ms", "mcp/src/mcp/client/streamable_http.py",
      r"DEFAULT_RECONNECTION_DELAY_MS = (\d+)"),
    P("mcp.client.max_reconnection_attempts", "mcp/src/mcp/client/streamable_http.py",
      r"MAX_RECONNECTION_ATTEMPTS = (\d+)"),
    P("mcp.client.max_sse_event_size", "mcp/src/mcp/client/streamable_http.py",
      r"DEFAULT_MAX_SSE_EVENT_SIZE = (1024 \* 1024)", eval_expr=True),
    # ---- MCP：服务端默认值
    P("mcp.server.name", "mcp/src/mcp/server/mcpserver/server.py",
      r"class MCPServer\(Generic\[LifespanResultT\]\):[\s\S]{0,9000}?def __init__\([\s\S]{0,400}?name: str \| None = (\w+)"),
    P("mcp.server.version", "mcp/src/mcp/server/mcpserver/server.py",
      r'class MCPServer\(Generic\[LifespanResultT\]\):[\s\S]{0,9000}?def __init__\([\s\S]{0,400}?version: str = ("")'),
    P("mcp.server.log_level", "mcp/src/mcp/server/mcpserver/server.py",
      r'log_level: Literal\["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"\] \| None = ("\w+")'),
    P("mcp.server.debug", "mcp/src/mcp/server/mcpserver/server.py",
      r"class MCPServer\(Generic\[LifespanResultT\]\):[\s\S]{0,9000}?def __init__\([\s\S]{0,600}?debug: bool = (\w+)"),
    P("mcp.server.warn_duplicate_tools", "mcp/src/mcp/server/mcpserver/server.py",
      r"warn_on_duplicate_tools: bool = (\w+)"),
    P("mcp.lowlevel.raise_exceptions", "mcp/src/mcp/server/lowlevel/server.py",
      r"async def run\([\s\S]{0,1500}?raise_exceptions: bool = (\w+)"),
    P("mcp.http_app.path", "mcp/src/mcp/server/lowlevel/server.py",
      r'streamable_http_path: str = ("[^"]+")'),
    P("mcp.http_app.host", "mcp/src/mcp/server/lowlevel/server.py",
      r'host: str = ("[^"]+")'),
    P("mcp.http_app.stateless_http", "mcp/src/mcp/server/lowlevel/server.py",
      r"stateless_http: bool = (\w+)"),
    P("mcp.http_app.json_response", "mcp/src/mcp/server/lowlevel/server.py",
      r"json_response: bool = (\w+)"),
    # ---- MCP：JSON-RPC 错误码
    P("mcp.err.connection_closed", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^CONNECTION_CLOSED = (-?\d+)", flags=re.M),
    P("mcp.err.request_timeout", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^REQUEST_TIMEOUT = (-?\d+)", flags=re.M),
    P("mcp.err.parse_error", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^PARSE_ERROR = (-?\d+)", flags=re.M),
    P("mcp.err.invalid_request", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^INVALID_REQUEST = (-?\d+)", flags=re.M),
    P("mcp.err.method_not_found", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^METHOD_NOT_FOUND = (-?\d+)", flags=re.M),
    P("mcp.err.invalid_params", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^INVALID_PARAMS = (-?\d+)", flags=re.M),
    P("mcp.err.internal_error", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^INTERNAL_ERROR = (-?\d+)", flags=re.M),
    P("mcp.err.header_mismatch", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^HEADER_MISMATCH = (-?\d+)", flags=re.M),
    P("mcp.err.missing_client_capability", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^MISSING_REQUIRED_CLIENT_CAPABILITY = (-?\d+)", flags=re.M),
    P("mcp.err.unsupported_protocol_version", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^UNSUPPORTED_PROTOCOL_VERSION = (-?\d+)", flags=re.M),
    P("mcp.err.url_elicitation_required", "mcp/src/mcp-types/mcp_types/jsonrpc.py", r"^URL_ELICITATION_REQUIRED = (-?\d+)", flags=re.M),
    # ---- 适配器
    P("mcp.client.mode", "mcp/src/mcp/client/client.py",
      r'mode: ConnectMode = ("\w+")'),
    P("mcp.stdio.default_env_vars", "mcp/src/mcp/client/stdio.py",
      r'else (\["HOME", "LOGNAME", "PATH", "SHELL", "TERM", "USER"\])'),
    P("adapter.tool_name_prefix", "adapters/langchain_mcp_adapters/client.py",
      r"def __init__\([\s\S]{0,300}?tool_name_prefix: bool = (\w+)"),
    P("adapter.handle_tool_errors", "adapters/langchain_mcp_adapters/client.py",
      r"def __init__\([\s\S]{0,400}?handle_tool_errors: bool = (\w+)"),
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
        default = raw
        if spec["eval_expr"]:
            try:
                node = ast.parse(raw.replace("_", ""), mode="eval").body
                default = str(eval(compile(ast.Expression(node), "<expr>", "eval"), {"__builtins__": {}}, {}))
            except Exception:
                default = raw
        else:
            default = default.strip('"') if spec["name"] not in ("mcp.http.session_id_header", "mcp.http_app.path") and False else default
        line = line_at(text, m.start(spec["group"]) if spec["group"] else m.start())
        out[spec["name"]] = {"name": spec["name"], "default": default, "raw": raw,
                             "loc": f"{spec['path']}:{line}"}
    return out


# ---------------------------------------------------------------- structs
STRUCT_TARGETS = [
    "langgraph/libs/langgraph/langgraph/types.py:RetryPolicy",
    "langgraph/libs/langgraph/langgraph/types.py:TimeoutPolicy",
    "langgraph/libs/langgraph/langgraph/types.py:CachePolicy",
    "langgraph/libs/langgraph/langgraph/types.py:Interrupt",
    "langgraph/libs/langgraph/langgraph/types.py:Send",
    "langgraph/libs/langgraph/langgraph/types.py:Command",
    "langgraph/libs/langgraph/langgraph/types.py:StateSnapshot",
    "langgraph/libs/langgraph/langgraph/types.py:PregelTask",
    "langgraph/libs/langgraph/langgraph/types.py:PregelExecutableTask",
    "langgraph/libs/langgraph/langgraph/types.py:CacheKey",
    "langgraph/libs/langgraph/langgraph/pregel/_algo.py:PregelTaskWrites",
    "langgraph/libs/langgraph/langgraph/pregel/_read.py:PregelNode",
    "langgraph/libs/checkpoint/langgraph/checkpoint/base/__init__.py:Checkpoint",
    "langgraph/libs/checkpoint/langgraph/checkpoint/base/__init__.py:CheckpointMetadata",
    "langgraph/libs/checkpoint/langgraph/checkpoint/base/__init__.py:CheckpointTuple",
    "mcp/src/mcp-types/mcp_types/jsonrpc.py:JSONRPCRequest",
    "mcp/src/mcp-types/mcp_types/jsonrpc.py:JSONRPCNotification",
    "mcp/src/mcp-types/mcp_types/jsonrpc.py:JSONRPCResponse",
    "mcp/src/mcp-types/mcp_types/jsonrpc.py:JSONRPCError",
    "mcp/src/mcp-types/mcp_types/_types.py:Implementation",
    "mcp/src/mcp-types/mcp_types/_types.py:InitializeRequestParams",
    "mcp/src/mcp-types/mcp_types/_types.py:InitializeResult",
    "mcp/src/mcp-types/mcp_types/_types.py:Tool",
    "mcp/src/mcp-types/mcp_types/_types.py:ListToolsResult",
    "mcp/src/mcp-types/mcp_types/_types.py:CallToolRequestParams",
    "mcp/src/mcp-types/mcp_types/_types.py:CallToolResult",
    "mcp/src/mcp-types/mcp_types/_types.py:InputRequiredResult",
    "mcp/src/mcp-types/mcp_types/_types.py:TextContent",
    "mcp/src/mcp-types/mcp_types/_types.py:ServerCapabilities",
    "mcp/src/mcp-types/mcp_types/_types.py:ClientCapabilities",
    "adapters/langchain_mcp_adapters/sessions.py:StdioConnection",
    "adapters/langchain_mcp_adapters/sessions.py:StreamableHttpConnection",
]


def _doc_of(node):
    if (node.body and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)):
        return " ".join(node.body[0].value.value.strip().split("\n")[0].split())
    return ""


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


# ---------------------------------------------------------------- MCP methods & versions
def scan_mcp_methods():
    rel = "src/mcp-types/mcp_types/methods.py"
    text = read("mcp", rel)
    tree = ast.parse(text)
    out = {}
    names = {"CLIENT_REQUESTS", "CLIENT_NOTIFICATIONS", "SERVER_REQUESTS", "SERVER_NOTIFICATIONS"}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id in names:
            call = node.value
            if not (isinstance(call, ast.Call) and call.args and isinstance(call.args[0], ast.Dict)):
                continue
            rows = []
            for k, v in zip(call.args[0].keys, call.args[0].values):
                if isinstance(k, ast.Tuple) and len(k.elts) == 2 and all(isinstance(e, ast.Constant) for e in k.elts):
                    rows.append({"method": k.elts[0].value, "version": k.elts[1].value,
                                 "type": ast.unparse(v)})
            out[node.target.id] = {"loc": f"{rel}:{node.lineno}", "rows": rows}
    # 汇总方法 -> 版本
    summary = []
    for key in ["CLIENT_REQUESTS", "SERVER_REQUESTS", "CLIENT_NOTIFICATIONS", "SERVER_NOTIFICATIONS"]:
        rows = out.get(key, {}).get("rows", [])
        by_method = {}
        for r in rows:
            by_method.setdefault(r["method"], {"method": r["method"], "versions": [], "type": r["type"]})
            by_method[r["method"]]["versions"].append(r["version"])
        for item in by_method.values():
            item["direction"] = key
            item["versions"] = sorted(set(item["versions"]))
            summary.append(item)
    return {"maps": out, "summary": summary}


def scan_protocol_versions():
    rel = "src/mcp-types/mcp_types/version.py"
    text = read("mcp", rel)
    tree = ast.parse(text)
    vals = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            try:
                if isinstance(node.value, ast.Tuple):
                    vals[node.target.id] = [e.value for e in node.value.elts]
            except Exception:
                pass
    known = vals.get("KNOWN_PROTOCOL_VERSIONS", [])
    handshake = vals.get("HANDSHAKE_PROTOCOL_VERSIONS", [])
    modern = vals.get("MODERN_PROTOCOL_VERSIONS", [])
    lines = {}
    for key in ["KNOWN_PROTOCOL_VERSIONS", "HANDSHAKE_PROTOCOL_VERSIONS", "MODERN_PROTOCOL_VERSIONS",
                "LATEST_PROTOCOL_VERSION", "LATEST_HANDSHAKE_VERSION", "LATEST_MODERN_VERSION",
                "OLDEST_SUPPORTED_VERSION"]:
        for i, line in enumerate(text.splitlines(), 1):
            if line.startswith(key):
                lines[key] = f"{rel}:{i}"
                break
    return {"known": known, "handshake": handshake, "modern": modern,
            "latest": known[-1] if known else "", "latest_handshake": handshake[-1] if handshake else "",
            "latest_modern": modern[-1] if modern else "",
            "oldest": handshake[0] if handshake else "", "lines": lines}


# ---------------------------------------------------------------- meta
def count_py(repo, subdirs):
    files = lines = 0
    for sd in subdirs:
        base = REPOS[repo] / sd
        for p in base.rglob("*.py"):
            if "__pycache__" in p.parts:
                continue
            files += 1
            with open(p, "rb") as f:
                lines += f.read().count(b"\n")
    return files, lines


def scan_meta(facts):
    meta = {}
    for repo in ["langgraph", "mcp", "adapters"]:
        meta[f"{repo}_commit"] = sh(repo, "rev-parse", "--short", "HEAD")
        meta[f"{repo}_full_commit"] = sh(repo, "rev-parse", "HEAD")
        meta[f"{repo}_date"] = sh(repo, "log", "-1", "--format=%cd", "--date=short")
        meta[f"{repo}_branch"] = sh(repo, "rev-parse", "--abbrev-ref", "HEAD")
    lg_files, lg_lines = count_py("langgraph", ["libs/langgraph/langgraph"])
    ck_files, ck_lines = count_py("langgraph", ["libs/checkpoint/langgraph/checkpoint"])
    pb_files, pb_lines = count_py("langgraph", ["libs/prebuilt/langgraph/prebuilt"])
    mcp_files, mcp_lines = count_py("mcp", ["src/mcp"])
    typ_files, typ_lines = count_py("mcp", ["src/mcp-types/mcp_types"])
    ad_files, ad_lines = count_py("adapters", ["langchain_mcp_adapters"])
    meta.update({
        "lgFiles": lg_files, "lgLines": lg_lines,
        "ckFiles": ck_files, "ckLines": ck_lines,
        "pbFiles": pb_files, "pbLines": pb_lines,
        "mcpFiles": mcp_files, "mcpLines": mcp_lines,
        "typFiles": typ_files, "typLines": typ_lines,
        "adFiles": ad_files, "adLines": ad_lines,
        "symbolCount": len(facts["symbols"]),
        "paramCount": len(facts["params"]),
        "structCount": len(facts["structs"]),
        "structFieldCount": sum(len(s["fields"]) for s in facts["structs"]),
        "methodCount": len(facts["mcpMethods"]["summary"]),
    })
    return meta


def main():
    facts = {
        "symbols": scan_symbols(),
        "params": scan_params(),
        "structs": scan_structs(),
        "mcpMethods": scan_mcp_methods(),
        "protocol": scan_protocol_versions(),
    }
    facts["meta"] = scan_meta(facts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    m = facts["meta"]
    print(f"facts.json written: {len(facts['symbols'])} symbols, {len(facts['params'])} params, "
          f"{len(facts['structs'])} structs ({m['structFieldCount']} fields), "
          f"{m['methodCount']} MCP methods")
    print("commits:", {k: m[k] for k in m if k.endswith("_commit")})


if __name__ == "__main__":
    main()
