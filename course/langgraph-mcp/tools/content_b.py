#!/usr/bin/env python3
"""内容片段 B：模块 m2（主流程）、m3（持久化）、m4（协议栈）。"""
from refs import R, T, P, S
from common import P_, UL, note, f, pit, mp, cp, module

LG = "langgraph/libs/langgraph/langgraph"
LG_CK = "langgraph/libs/checkpoint/langgraph/checkpoint"
LG_PB = "langgraph/libs/prebuilt/langgraph/prebuilt"
MCP = "mcp/src/mcp"
MCPT = "mcp/src/mcp-types/mcp_types"
AD = "adapters/langchain_mcp_adapters"

# ================================================================ m2 主流程
m2 = module(
    "m2", "MAIN FLOW", "主流程：一次 invoke 的 superstep 循环 + 一次 tools/call 的 JSON-RPC 旅程",
    "全课最重要的一节，篇幅加倍。上半段走 LangGraph 的 17 步：invoke → tick 计划 → runner 执行 → after_tick 归并 → checkpoint；下半段走 MCP 的 19 步：连接 → 握手 → tools/list → tools/call → 结果回填进 Agent。动画里的“场景按钮”会过滤不属于该路径的步骤，“快速”只缩短播放间隔。",
    "LangGraph 主流程像<b>回合制流水线</b>：每回合（superstep）开始，管理员看白板上哪些格子被改过，决定这回合叫哪些工位；工位并行干完，把结果条先揣进自己兜里（task.writes）；回合结束管理员一次性把结果条贴回白板（apply_writes）并拍一张照（checkpoint），再开下一回合。<br>"
    "MCP 主流程像<b>点外卖</b>：你下单（tools/call）→ 平台给单号（JSON-RPC id）→ 骑手送到店里（transport）→ 后厨按单做菜（handler）→ 平台凭单号把餐交到你手上（_resolve_pending）。",
    "LangGraph 的主流程是 BSP superstep 循环：<code>while loop.tick()</code> 每一轮先由 <code>prepare_next_tasks</code> 依据通道版本决定跑哪些任务，再由 <code>PregelRunner.tick</code> 并发执行任务，最后由 <code>after_tick → apply_writes</code> 把本步写入一次性合并进 channels 并保存 checkpoint。"
    "MCP 的主流程是 JSON-RPC 请求-响应：<code>ClientSession.call_tool</code> 生成 <code>CallToolRequest</code>，<code>JSONRPCDispatcher</code> 分配自增 id 并登记等待者，消息经 transport 到 server，server 的 dispatcher 按 method 路由到 handler，结果以同一 id 的 <code>JSONRPCResponse</code> 返回。",
    [
        note("comment", "main.py 里的注释原话：“Similarly to Bulk Synchronous Parallel / Pregel model”，并强调 step N 的通道更新只在 step N+1 可见、通道在一个 step 内保持不变、更新只在 step 之间应用。", T(f"{LG}/pregel/main.py", "Similarly to Bulk Synchronous Parallel")),
        note("src", "invoke() 内部调用 self.stream(...) 收集结果——没有第二套执行逻辑；invoke 的 version 默认 \"v1\"，传 \"v2\" 才返回 StreamPart 形状。", R(f"{LG}/pregel/main.py:Pregel.invoke")),
        note("src", "同步驱动循环就是三行：<code>while loop.tick(): for _ in runner.tick(...): yield from _output(...); loop.after_tick()</code>。", R(f"{LG}/pregel/main.py:Pregel.stream")),
        note("src", "tick() 只做计划与断点：步数超限或没有任务时返回 False；interrupt_before 命中会在这里 raise GraphInterrupt。", R(f"{LG}/pregel/_loop.py:PregelLoop.tick")),
        note("src", "after_tick() 才归并：apply_writes 更新 channels 与 channel_versions，随后发 values、清 pending writes、保存 source=\"loop\" 的 checkpoint。", R(f"{LG}/pregel/_loop.py:PregelLoop.after_tick")),
        note("src", "动态中断 interrupt() 在节点内抛 GraphInterrupt；恢复靠 <code>_first</code> 识别 Command(resume=...) 并要求 checkpointer，否则 RuntimeError。", R(f"{LG}/types.py:interrupt")),
        note("src", "MCP 客户端 call_tool() 组 CallToolRequest → send_request → dispatcher.send_raw_request；默认 validate_tool_results=True 时还会按 outputSchema 校验结果。", R(f"{MCP}/client/session.py:ClientSession.call_tool")),
        note("src", "客户端 dispatcher 收消息时按四种 JSON-RPC 类型分发：Request / Notification / Response / Error；Response/Error 通过 _resolve_pending 按 id 唤醒等待者。", R(f"{MCP}/shared/jsonrpc_dispatcher.py:JSONRPCDispatcher._dispatch")),
        note("comment", "server 端 dispatcher 的 _dispatch 注释：除 inline_methods 与 on_stream_exception 外不做 await，避免阻塞读循环（head-of-line blocking）。", T(f"{MCP}/shared/jsonrpc_dispatcher.py", "would head-of-line block the read loop")),
        note("src", "MCPServer._handle_call_tool 捕获异常后返回 CallToolResult(content=[TextContent(text=str(exc))], is_error=True)，而不是抛 JSON-RPC error。", R(f"{MCP}/server/mcpserver/server.py:MCPServer._handle_call_tool")),
        note("warn", "Envoy/HTTP 层（uvicorn、Starlette 路由匹配）的内部实现不在本仓库内；HTTP 路径只讲到 SDK 创建的 ASGI 应用与 transport 的 handle_request 边界。"),
    ],
    [
        f(R(f"{LG}/pregel/main.py:Pregel.invoke"), "入口：收集 stream 输出"),
        f(R(f"{LG}/pregel/main.py:Pregel.stream"), "驱动循环：loop + runner"),
        f(R(f"{LG}/pregel/_loop.py:PregelLoop.tick"), "计划阶段：步数上限、断点、prepare_next_tasks"),
        f(R(f"{LG}/pregel/_algo.py:prepare_next_tasks"), "PUSH(Send) + PULL 候选筛选"),
        f(R(f"{LG}/pregel/_algo.py:prepare_single_task"), "触发判定、task_id、输入读取、任务构造"),
        f(R(f"{LG}/pregel/_runner.py:PregelRunner.tick"), "执行阶段：快路径 / 并发提交 / 流式 yield"),
        f(R(f"{LG}/pregel/_loop.py:PregelLoop.after_tick"), "归并阶段：apply_writes / 输出 / 保存 checkpoint"),
        f(R(f"{LG}/types.py:interrupt"), "动态中断：GraphInterrupt + resume 匹配"),
        f(R(f"{MCP}/client/session.py:ClientSession.call_tool"), "MCP 客户端入口：tools/call"),
        f(R(f"{MCP}/shared/jsonrpc_dispatcher.py:JSONRPCDispatcher.send_raw_request"), "分配 id、登记 pending、写流"),
        f(R(f"{MCP}/shared/jsonrpc_dispatcher.py:JSONRPCDispatcher._handle_request"), "服务端统一出口：结果/错误回写"),
        f(R(f"{MCP}/server/mcpserver/server.py:MCPServer._handle_call_tool"), "服务端工具执行与结果包装"),
        f(R(f"{AD}/tools.py:load_mcp_tools"), "适配器：tools/list → LangChain 工具"),
        f(R(f"{AD}/tools.py:_convert_call_tool_result"), "适配器：CallToolResult → LangChain content"),
    ],
    [
        mp("lg.pregel.stream_mode", "默认输出模式 \"values\"（每步后的完整状态）；stream()/astream() 可覆盖"),
        mp("lg.pregel.durability", "\"sync\" / \"async\" / \"exit\"；默认从 config 取，取不到为 \"async\""),
        mp("lg.retry.max_attempts", "节点默认重试策略的总尝试次数（含首次）"),
        mp("lg.recursion_limit", "默认步数上限 10007（可用环境变量 LANGGRAPH_DEFAULT_RECURSION_LIMIT 覆盖）"),
        mp("lg.compile.interrupt_before", "静态断点：执行这些节点前停下"),
        mp("mcp.client.read_timeout", "ClientSession 默认读超时，None 表示不设"),
        mp("mcp.client.validate_tool_results", "call_tool 成功后是否按 outputSchema 校验，默认 True"),
        mp("adapter.tool_name_prefix", "多 server 工具名是否加 server 前缀，默认 False"),
    ],
    [
        "LangGraph：invoke 进入 → 读/建 checkpoint → _first 写入输入并可保存 input checkpoint",
        "LangGraph：tick 生成任务（Send 产生的 PUSH + 通道触发的 PULL），无任务即 done",
        "LangGraph：runner 执行任务；单任务走内联快路径，多任务并发并边完成边 yield",
        "LangGraph：after_tick 用 apply_writes 归并写入、输出 values、保存 loop checkpoint",
        "MCP：建立传输（子进程管道 / HTTP）与会话，协商协议版本（initialize 或 discover）",
        "MCP：tools/list 拉取工具并转成 LangChain StructuredTool；模型发 tool_calls 后由 ToolNode 执行",
        "MCP：call_tool 生成请求 → 分配 id → 写入流 → server 读循环路由到 handler → 同 id 返回",
        "MCP：客户端按 id 唤醒等待者，校验结果并转成 ToolMessage，写回图状态进入下一 superstep",
    ],
    [
        note("src", "BSP 的直接收益：通道在一个 step 内不可变，因此并行任务读到的输入彼此一致，不用担心读写竞态（这是注释里明确写的 guarantee）。", T(f"{LG}/pregel/main.py", "channels are guaranteed to be immutable")),
        note("src", "apply_writes 先按 task path 排序再合并，并记录每个节点读过的 channel_versions（versions_seen），这样重放与增量触发都能得到确定结果。", R(f"{LG}/pregel/_algo.py:apply_writes")),
        note("infer", "把“任务执行”和“状态归并”分开，使 checkpoint 只需在 superstep 边界拍一次快照；中断可以精确停在任务边界而不是执行一半。"),
        note("src", "server 端每个请求 spawn 成独立任务而不是串行处理，避免一个慢工具阻塞同一连接上的其它请求；但 initialize 特意 inline（注释：避免客户端流水线发 initialize + 下一条请求时看到未初始化状态）。", R(f"{MCP}/shared/jsonrpc_dispatcher.py:JSONRPCDispatcher.run")),
    ],
    [
        pit("invoke() 和 stream() 是两套执行引擎", "invoke 内部就是调用 stream() 收集结果；version 默认 v1。", R(f"{LG}/pregel/main.py:Pregel.invoke")),
        pit("节点返回值会立刻修改图状态，其它并行节点马上能读到", "返回值先写入任务私有的 writes deque，after_tick 的 apply_writes 才提交到 channels；同一 superstep 内其它节点看不到。", R(f"{LG}/pregel/_loop.py:PregelLoop.after_tick")),
        pit("interrupt() 后恢复会从下一行代码继续", "恢复时节点从头重跑，第二次调用 interrupt() 才拿到 resume 值；副作用代码要放在 interrupt 前或做成幂等。", T(f"{LG}/types.py", "The graph resumes from the start of the node")),
        pit("MCP 的 tools/call 失败应返回 JSON-RPC error", "工具自身错误放在 CallToolResult.is_error 里交还给模型；JSON-RPC error 留给找不到工具、参数不合法、协议层问题。", T(f"{MCPT}/_types.py", "Errors that originate from the tool SHOULD be reported inside the result")),
        pit("get_tools() 拿到的工具会一直复用一个会话", "get_tools 的文档写明：每个工具调用都会新建一次会话（除非你显式用 client.session() 持有会话再 load_mcp_tools）。", T(f"{AD}/client.py", "A new session will be created for each tool call")),
    ],
)

# ================================================================ m3 持久化
m3 = module(
    "m3", "PERSISTENCE", "持久化与配置存储层：LangGraph 的 Checkpoint 存档，MCP 的会话与请求状态",
    "LangGraph 的持久化单位是 checkpoint（某一步的完整状态快照），由 checkpointer 按 thread_id / checkpoint_ns / checkpoint_id 三层坐标存取；MCP 的持久化单位是传输层会话（mcp-session-id）与请求内的 request_state，两者不可混淆。",
    "LangGraph checkpointer 像游戏的<b>逐回合存档</b>：thread_id 是存档槽，checkpoint_id 是回合号，channel_values 是角色属性，versions_seen 是“每个 NPC 已经读到第几版对话”。<br>"
    "MCP 的 mcp-session-id 像<b>奶茶店取餐号</b>：只在当前这家店（一次 HTTP 会话）有效，换店或超时就作废；无状态模式（stateless）连取餐号都没有，每单独立。",
    "Checkpoint 是一个 TypedDict：<code>v、id、ts、channel_values、channel_versions、versions_seen、updated_channels</code>；<code>CheckpointTuple</code> 再带上 <code>config、metadata、parent_config、pending_writes</code>。"
    "<code>BaseCheckpointSaver</code> 定义 <code>get_tuple / list / put / put_writes / delete_thread</code> 等抽象方法，内置 <code>InMemorySaver</code>；MCP 侧 <code>StreamableHTTPSessionManager</code> 管理有状态 HTTP 会话，<code>StreamableHTTPServerTransport</code> 负责单个会话，<code>EventStore</code> 提供断线重放（resumability）。",
    [
        note("src", "Checkpoint 的字段由脚本从 TypedDict 提取：v / id / ts / channel_values / channel_versions / versions_seen / updated_channels（前 7 项见结构浏览器）。", S(f"{LG_CK}/base/__init__.py:Checkpoint")["loc"]),
        note("src", "CheckpointMetadata.source 只有四种：input / loop / update / fork；step 从 -1（首个 input）到 0（首个 loop）递增。", S(f"{LG_CK}/base/__init__.py:CheckpointMetadata")["loc"]),
        note("src", "BaseCheckpointSaver 的写接口是 put(config, checkpoint, metadata, new_versions) 与 put_writes(config, writes, task_id, task_path)——checkpoint 与中间写入分开存，支持中断后恢复。", R(f"{LG_CK}/base/__init__.py:BaseCheckpointSaver")),
        note("src", "InMemorySaver 用多层 defaultdict：thread → checkpoint_ns → checkpoint_id → checkpoint；另有 writes、blobs、transcripts 三张表。", R(f"{LG_CK}/memory/__init__.py:InMemorySaver")),
        note("comment", "InMemorySaver 文档原话：“Only use `InMemorySaver` for debugging or testing purposes.” 生产推荐 langgraph-checkpoint-postgres。", T(f"{LG_CK}/memory/__init__.py", "Only use `InMemorySaver` for debugging or testing purposes.")),
        note("src", "durability 三档（sync / async / exit）定义在 types.py；stream() 里从 config 的 CONFIG_KEY_DURABILITY 取，默认 \"async\"。", T(f"{LG}/types.py", 'Durability = Literal["sync", "async", "exit"]')),
        note("src", "时间旅行靠 get_state_history(config, filter, before, limit) 迭代 StateSnapshot；update_state 生成 source=\"update\" 的新 checkpoint 并 fork 出新分支。", R(f"{LG}/pregel/main.py:Pregel.get_state_history")),
        note("src", "StreamableHTTPSessionManager 维护 _server_instances 与 _session_owners（会话必须由同一凭据访问）；session_idle_timeout 默认 30*60 秒、max_sessions 默认 10_000，超限返回 503、空闲会话被回收后其 id 返回 404（docstring）。", R(f"{MCP}/server/streamable_http_manager.py:StreamableHTTPSessionManager.__init__")),
        note("src", "StreamableHTTPServerTransport 的 idle_timeout 默认 None（不自动过期），与 manager 的 session_idle_timeout 是两层不同参数；event_store 传入后才开启 resumability。", R(f"{MCP}/server/streamable_http.py:StreamableHTTPServerTransport.__init__")),
        note("comment", "MCPServer 的 request_state_security 文档：默认每个 MCPServer 实例自己生成 key，多 worker 部署要传共享 key。", T(f"{MCP}/server/mcpserver/server.py", "default each `MCPServer` instance generates its own key")),
        note("warn", "PostgresSaver / SqliteSaver 实现位于独立子包 libs/checkpoint-postgres 与 libs/checkpoint-sqlite，本课只分析核心接口与内存实现，不展开 SQL 细节。"),
    ],
    [
        f(R(f"{LG_CK}/base/__init__.py:Checkpoint"), "状态快照的数据结构"),
        f(R(f"{LG_CK}/base/__init__.py:CheckpointMetadata"), "checkpoint 元信息（source/step/parents/run_id）"),
        f(R(f"{LG_CK}/base/__init__.py:BaseCheckpointSaver"), "存档器抽象接口"),
        f(R(f"{LG_CK}/memory/__init__.py:InMemorySaver"), "内置内存实现（调试/测试）"),
        f(R(f"{LG_CK}/memory/__init__.py:InMemorySaver.put"), "写入 checkpoint"),
        f(R(f"{LG_CK}/memory/__init__.py:InMemorySaver.put_writes"), "写入中间 pending writes"),
        f(R(f"{LG}/pregel/main.py:Pregel.get_state"), "读取当前 StateSnapshot"),
        f(R(f"{LG}/pregel/main.py:Pregel.get_state_history"), "按 thread 列出历史 checkpoint"),
        f(R(f"{LG}/pregel/main.py:Pregel.update_state"), "人工更新状态并 fork"),
        f(R(f"{MCP}/server/streamable_http_manager.py:StreamableHTTPSessionManager"), "有状态 HTTP 会话表"),
        f(R(f"{MCP}/server/streamable_http.py:StreamableHTTPServerTransport"), "单会话传输：event_store / idle_timeout"),
    ],
    [
        mp("lg.compile.checkpointer", "存档器：None 不持久化；False 不继承；也可传 BaseCheckpointSaver 实例"),
        mp("lg.compile.store", "跨 thread 的长期存储（BaseStore），与 checkpointer 并列"),
        mp("lg.compile.cache", "节点级缓存后端（BaseCache），不是对话记忆"),
        mp("lg.checkpoint.version", "checkpoint 格式版本常量 LATEST_VERSION（当前源码为 2）"),
        mp("lg.pregel.durability", "落盘时机：sync 每步等待 / async 后台写（默认）/ exit 仅在退出时写"),
        mp("mcp.http.session_idle_timeout", "有状态 HTTP 会话空闲超时（秒），默认 1800"),
        mp("mcp.http.max_sessions", "并发有状态会话上限，默认 10_000，超出返回 503"),
        mp("mcp.transport.idle_timeout", "单个 transport 自身的空闲超时，默认 None（不过期）"),
        mp("mcp.http.session_id_header", "HTTP 传输携带会话 id 的响应/请求头名"),
        mp("mcp.http.stateless", "无状态模式：每个请求新建 transport，不跟踪会话（仅 POST）"),
    ],
    [
        "编译时传 checkpointer；运行时 config.configurable.thread_id 决定读写哪个 thread 的存档",
        "每次 superstep 结束 after_tick 调 _put_checkpoint：create_checkpoint 序列化 channel_values/versions、递增 channel_versions",
        "checkpointer.put / put_writes 按 (thread_id, checkpoint_ns, checkpoint_id) 写入存储，可带 task_path",
        "中断/异常时：已成功任务的 writes 可恢复（_reapply_writes_to_succeeded_nodes），未完成任务重跑",
        "get_state/get_state_history 读出 StateSnapshot；update_state 生成 fork checkpoint 修改历史",
        "MCP：HTTP 首个 initialize 请求创建会话 → 返回 mcp-session-id 响应头 → 后续请求必须带同一头；空闲超时/达到上限时回收",
    ],
    [
        note("src", "把 checkpoint 与 pending writes 分开存，目的是支持“中断后恢复”：runner 对已完成任务重放其写、对未完成任务重跑，而不用重新执行整张图。", R(f"{LG}/pregel/_loop.py:PregelLoop._reapply_writes_to_succeeded_nodes")),
        note("src", "checkpoint 里保存 versions_seen（每个节点读到过的通道版本），触发判定只需版本比较而不需要重放历史——这是增量调度的基础。", S(f"{LG_CK}/base/__init__.py:Checkpoint")["loc"]),
        note("infer", "MCP 把会话状态放在 manager 而不是全局：session 归属凭据 _session_owners 与空闲回收都挂在 manager 上，便于多副本部署时按会话隔离；in-process 内存实现意味着多 worker 需要共享存储或启用 stateless。"),
    ],
    [
        pit("checkpointer 只是“聊天记忆”", "它存的是图执行状态快照（channels、versions_seen、pending writes、元数据）；interrupt/resume、时间旅行、断点重放都依赖它。", R(f"{LG_CK}/base/__init__.py:Checkpoint")),
        pit("thread_id 可以省", "compile 的文档写明：启用 checkpointer 时应在 config 里传 thread_id；没有它 get_tuple 找不到对应存档。", T(f"{LG}/graph/state.py", "you should pass a `thread_id`")),
        pit("Command(resume=...) 没有 checkpointer 也能用", "源码直接抛 RuntimeError(\"Cannot use Command(resume=...) without checkpointer\")。", T(f"{LG}/pregel/_loop.py", "Cannot use Command(resume=...) without checkpointer")),
        pit("InMemorySaver 可以直接上生产", "文档原话只建议调试/测试；生产用 PostgresSaver 等持久实现。", T(f"{LG_CK}/memory/__init__.py", "Only use `InMemorySaver` for debugging or testing purposes.")),
        pit("mcp-session-id 是用户登录态", "它只是传输层的会话标识；无状态模式下不存在；鉴权由 auth / token_verifier 等独立配置负责。", R(f"{MCP}/server/streamable_http_manager.py:StreamableHTTPSessionManager.__init__")),
        pit("durability=\"async\" 意味着绝不丢最新一步", "async 是“后台异步写、不阻塞下一步”，进程崩溃时最后一步 checkpoint 可能还没落盘；要强一致用 sync（推断，依据 durability 文档描述）。", P("lg.pregel.durability")["loc"]),
        pit("Checkpoint 格式版本是 1", "TypedDict 的旧 docstring 仍写 “Currently `1`”，但源码常量 LATEST_VERSION = 2——以常量为准。", T(f"{LG_CK}/base/__init__.py", "LATEST_VERSION = 2")),
    ],
)

# ================================================================ m4 协议栈
m4 = module(
    "m4", "PROTOCOL STACK", "对外协议栈：LangGraph 的流式/命令协议，MCP 的 JSON-RPC、双时代版本与两种传输",
    "从外到内看接口：LangGraph 对外是 invoke/stream 的输入输出协议（stream_mode、Command、Send、Interrupt）；MCP 对外是 JSON-RPC 2.0 消息 + 协议版本 + 传输层（stdio NDJSON / Streamable HTTP）。",
    "LangGraph 对外像<b>餐厅点单系统</b>：单点（invoke）或边吃边上（stream_mode），加菜/买单/暂停都用固定单据（Command / Send / Interrupt）。<br>"
    "MCP 对外像<b>国际快递面单</b>：信封固定（JSON-RPC 2.0：jsonrpc / id / method / params / result / error），面单上印版本号（protocolVersion），运输方式两种——只走一条管道（stdio NDJSON）或走公路加分拣中心（Streamable HTTP：POST 请求、SSE 流式响应）。",
    "JSON-RPC 2.0 有四种消息：Request（带 id，要回应）、Notification（无 id，不回应）、Response（id + result）、Error（id + error{code,message,data}）。"
    "MCP 在它之上定义方法表（initialize、tools/list、tools/call、resources/*、prompts/*、notifications/* 等）与两个协议时代：握手时代（≤2025-11-25，用 initialize）与 2026-07-28 时代（每请求 _meta 信封 + server/discover，无握手）。"
    "传输层：stdio 用换行分隔的 JSON（NDJSON）；Streamable HTTP 用 POST 发 JSON-RPC，响应为 application/json 或 text/event-stream（SSE）。",
    [
        note("src", "JSON-RPC 四种消息的字段由脚本从 jsonrpc.py 的 pydantic 模型提取；jsonrpc 固定为 \"2.0\"。", S(f"{MCPT}/jsonrpc.py:JSONRPCRequest")["loc"]),
        note("src", "错误码表：标准 JSON-RPC（-32700/-32600/-32601/-32602/-32603）+ MCP 扩展（-32000 连接关闭、-32001 超时、-32020 头不匹配、-32021 缺客户端能力、-32022 不支持的协议版本、-32042 URL elicitation）。", T(f"{MCPT}/jsonrpc.py", "HEADER_MISMATCH = -32020")),
        note("src", "协议版本注册表：KNOWN_PROTOCOL_VERSIONS = (2024-11-05, 2025-03-26, 2025-06-18, 2025-11-25, 2026-07-28)；前四个是 HANDSHAKE_PROTOCOL_VERSIONS，最后一个是 MODERN_PROTOCOL_VERSIONS。", T(f"{MCPT}/version.py", "HANDSHAKE_PROTOCOL_VERSIONS: Final")),
        note("src", "方法按 (method, version) 注册在 CLIENT_REQUESTS / CLIENT_NOTIFICATIONS / SERVER_REQUESTS / SERVER_NOTIFICATIONS 四张表里；同一方法可出现在多个版本。", T(f"{MCPT}/methods.py", "CLIENT_REQUESTS: Final")),
        note("src", "initialize() 发送 LATEST_HANDSHAKE_VERSION 的 InitializeRequest，校验响应版本属于 HANDSHAKE_PROTOCOL_VERSIONS，随后发 InitializedNotification。", R(f"{MCP}/client/session.py:ClientSession.initialize")),
        note("src", "discover() 走 server/discover + _meta 信封（io.modelcontextprotocol/protocolVersion）；在 2026-07-28 时代 initialize 不再存在。", R(f"{MCP}/client/session.py:ClientSession.discover")),
        note("comment", "server 端 serve_dual_era_loop 文档：客户端第一个请求决定连接属于哪个协议时代，之后另一时代的请求会被拒绝（modern 连接上的 initialize 得到 -32022，legacy 连接上的信封请求得到 -32600/INVALID_REQUEST）。", R(f"{MCP}/server/runner.py:serve_dual_era_loop")),
        note("src", "LangGraph 的 stream_mode 是一组 Literal：values / updates / checkpoints / tasks / debug / messages / custom / tools；可传单个字符串或序列。", T(f"{LG}/types.py", "StreamMode = Literal[")),
        note("src", "Command 的字段是 graph / update / resume / goto：resume 与 interrupt() 配对，goto 可带节点名、Send 或它们的序列。", S(f"{LG}/types.py:Command")["loc"]),
        note("src", "LangGraph 会话之外的“对外参数”：interrupt 返回给调用方的值是 Interrupt(value, id, response_schema)，可以从 StateSnapshot.interrupts 或流事件里读到。", S(f"{LG}/types.py:Interrupt")["loc"]),
        note("src", "Streamable HTTP 用 mcp-session-id 头传会话、last-event-id 头做重放；Content-Type 区分 application/json 与 text/event-stream。", T(f"{MCP}/server/streamable_http.py", 'MCP_SESSION_ID_HEADER = "mcp-session-id"')),
        note("src", "2026-07-28 新增：工具 inputSchema 里标了 x-mcp-header 的参数，在 tools/call 时会被镜像成 Mcp-Param-* 请求头（mcp_param_headers）。", R(f"{MCP}/shared/inbound.py:mcp_param_headers")),
        note("warn", "MCP 资源（resources）与提示（prompts）方法与 tools 共用同一套 JSON-RPC 与传输；本课重点是 tools，resources/prompts 只在方法矩阵里列全。"),
    ],
    [
        f(R(f"{MCPT}/jsonrpc.py:JSONRPCRequest"), "JSON-RPC Request（id/method/params）"),
        f(R(f"{MCPT}/jsonrpc.py:JSONRPCError"), "JSON-RPC Error（id/error）"),
        f(R(f"{MCP}/server/lowlevel/server.py:Server.create_initialization_options"), "握手响应里 server 侧声明名、版本、能力、instructions"),
        f(R(f"{MCP}/client/session.py:ClientSession.initialize"), "客户端 initialize 握手"),
        f(R(f"{MCP}/client/session.py:ClientSession.discover"), "2026-07-28 server/discover 探测"),
        f(R(f"{MCP}/server/runner.py:serve_dual_era_loop"), "server 端双时代路由入口"),
        f(R(f"{MCP}/shared/inbound.py:classify_inbound_request"), "modern 请求信封分类与拒绝"),
        f(R(f"{MCP}/shared/inbound.py:mcp_param_headers"), "x-mcp-header → Mcp-Param-* 头"),
        f(R(f"{LG}/types.py:Command"), "LangGraph 命令对象"),
        f(R(f"{LG}/types.py:Send"), "LangGraph 动态派发对象"),
    ],
    [
        mp("mcp.protocol.default_negotiated", "客户端未带协议版本时 server 假定按哪个版本处理（2025-03-26）"),
        mp("mcp.client.default_client_name", "客户端默认 clientInfo.name（\"mcp\"）"),
        mp("mcp.http_app.path", "streamable_http_app 默认挂载路径 \"/mcp\""),
        mp("mcp.http_app.json_response", "True 时每个请求回单个 JSON，不再开 SSE 流（同时失去请求级回程通道）"),
        mp("lg.pregel.stream_mode", "默认流模式 \"values\""),
        mp("lg.invoke.version", "invoke 默认流格式版本 \"v1\"；\"v2\" 返回 StreamPart 形状"),
        mp("mcp.client.validate_tool_results", "是否按 outputSchema 校验 tools/call 的结果"),
        mp("mcp.http.session_id_header", "HTTP 会话标识头 mcp-session-id"),
    ],
    [
        "客户端构造 JSONRPCMessage（Request/Notification）→ transport 序列化",
        "stdio：一行 JSON + \\n 写管道；HTTP：POST /mcp（可带 mcp-session-id、Mcp-Protocol-Version 头）",
        "服务端 transport 还原 SessionMessage → dispatcher 读循环分类：Request / Notification / Response / Error",
        "请求按 method 路由到 handler（JSON-RPC 方法表决定合法版本与类型）",
        "响应以同一 id 写回 JSONRPCResponse；错误写 JSONRPCError{code,message,data}",
        "客户端按 id 唤醒等待者；LangGraph 侧把结果写入 channels 并通过 stream_mode 暴露给调用方",
    ],
    [
        note("infer", "MCP 把“协议版本”做成枚举集合而不是有序字符串比较（version.py 注释原话说明：未来版本标识不保证是日期形状，未知对端要保守比较），避免版本号字符串大小比较误判。"),
        note("src", "两个协议时代并存是兼容策略：旧客户端继续用 initialize，新客户端用无状态的每请求信封；server 端由首个请求决定 era，并在错误码上明确区分（-32022 / -32600）。", R(f"{MCP}/server/runner.py:serve_dual_era_loop")),
        note("src", "HTTP 返回 JSON 还是 SSE 由 is_json_response_enabled 决定；文档写明开启 JSON 响应会移除 request-scoped back-channel：与本次调用绑定的 server-initiated request 会抛 NoBackChannelError、通知被丢弃。", T(f"{MCP}/server/streamable_http.py", "removes")),
    ],
    [
        pit("MCP 只有 initialize 握手一种开局", "此 SDK 同时支持 2026-07-28 的每请求信封（先 server/discover，无 initialize）；两种时代在同一 server 入口按首个请求分流。", R(f"{MCP}/server/runner.py:serve_dual_era_loop")),
        pit("JSON-RPC 的 result 可以是任意标量", "协议模型的 result 是对象（JSONRPCResponse.result: dict）；工具返回的文本在 CallToolResult.content 数组里。", S(f"{MCPT}/jsonrpc.py:JSONRPCResponse")["loc"]),
        pit("tools/call 失败会返回 JSON-RPC error", "工具内部错误放在 CallToolResult.is_error 交还给模型自我修正；协议错误才走 error。", T(f"{MCPT}/_types.py", "Errors that originate from the tool SHOULD be reported inside the result")),
        pit("stream_mode=\"values\" 和 \"updates\" 是一回事", "values 每步发整份状态，updates 只发节点/任务的增量；debug = checkpoints + tasks。", T(f"{LG}/types.py", "StreamMode = Literal[")),
        pit("HTTP 响应永远是 SSE 流", "json_response=True 时是单次 application/json 响应；且请求级回程通道随之消失。", T(f"{MCP}/server/streamable_http.py", "removes")),
        pit("所有 MCP 方法在所有协议版本都长一样", "方法表按 (method, version) 注册；initialize 在 2026-07-28 已移除，roots 能力在该版本被标记 deprecated（SEP-2577）。", T(f"{MCP}/client/session.py", "The roots capability is deprecated as of 2026-07-28")),
    ],
)
