#!/usr/bin/env python3
"""内容片段 C：模块 m5（底层执行引擎）、m6（高性能路径）。"""
from refs import R, T, P, S
from common import P_, UL, note, f, pit, mp, cp, module

LG = "langgraph/libs/langgraph/langgraph"
LG_CK = "langgraph/libs/checkpoint/langgraph/checkpoint"
LG_PB = "langgraph/libs/prebuilt/langgraph/prebuilt"
MCP = "mcp/src/mcp"
MCPT = "mcp/src/mcp-types/mcp_types"
AD = "adapters/langchain_mcp_adapters"

# ================================================================ m5 底层执行引擎
m5 = module(
    "m5", "EXECUTION ENGINE", "底层执行引擎：通道（Channel）、任务（Task）与执行器（Executor）",
    "上一节讲“每一回合怎么调度”，这一节拆开三样东西：<b>状态存在哪</b>（Channel 的 6 种实现）、<b>一次执行是什么</b>（PregelExecutableTask + PregelNode 的读写声明）、<b>谁来跑</b>（线程池 BackgroundExecutor / 事件循环 AsyncBackgroundExecutor）。读懂这层，就能解释“为什么同一个字段并行写会报 InvalidUpdateError”“为什么 reducer 能合并写入”。",
    "把图想成<b>办公室的白板墙</b>：墙上每块白板就是一个 Channel。有的白板只允许<b>贴一张便利贴</b>（LastValue，谁贴第二张就报错）；有的白板是<b>磁吸板</b>，新便利贴自动吸到已有内容上（BinaryOperatorAggregate，也就是 reducer）；有的是<b>公告栏</b>，贴上去过一会儿会被清掉（EphemeralValue）；有的是<b>签到表</b>，要等到指定的一批人都签了才宣布“到齐”（NamedBarrierValue）。<br>"
    "工位（PregelNode）事先声明“我读哪几块白板、我往哪几块贴”。每回合管理员把要上的工位做成工单（PregelExecutableTask），交给<b>车间</b>（Executor）去跑：同步图用固定人数的工作组（线程池），异步图用协程车道（event loop）。",
    "执行引擎由三部分组成：<code>BaseChannel</code> 定义通道的 update / get / checkpoint / from_checkpoint / consume / finish 协议，<code>PregelNode</code> 声明节点的 triggers（触发订阅）、channels（读取）与 writers（写入），<code>PregelExecutableTask</code> 是一次具体执行（含 id、path、input、proc、writes、config、retry_policy、cache_key 等字段）；真正跑任务的是 <code>PregelRunner</code>，它通过 <code>BackgroundExecutor</code>（ThreadPoolExecutor）或 <code>AsyncBackgroundExecutor</code>（asyncio + 可选 Semaphore）提交任务。",
    [
        note("src", "<code>BaseChannel</code> 是通道协议：update 接收本步写入序列返回是否有变化；get 读值（空则抛 EmptyChannelError）；checkpoint / from_checkpoint 负责与存盘格式互转；is_available / consume / finish 控制“这一步能不能被触发”。", R(f"{LG}/channels/base.py:BaseChannel")),
        note("comment", "LastValue 的 docstring 原话：“Stores the last value received, can receive at most one value per step.”", R(f"{LG}/channels/last_value.py:LastValue")),
        note("src", "LastValue.update 收到超过 1 个值直接抛 InvalidUpdateError，报错文案“Can receive only one value per step. Use an Annotated key to handle multiple values.”——这就是并行分支写同一字段报错的来源。", R(f"{LG}/channels/last_value.py:LastValue.update")),
        note("src", "<code>BinaryOperatorAggregate</code>（reducer 通道）持有 operator（如 <code>operator.add</code>），把当前值与新值逐个合并；<code>Annotated[list, add]</code> 在 StateGraph 里映射到它。", R(f"{LG}/channels/binop.py:BinaryOperatorAggregate")),
        note("comment", "Topic 的 docstring 原话：“A configurable PubSub Topic.”，参数 accumulate 为 False 时每步结束后清空。", R(f"{LG}/channels/topic.py:Topic")),
        note("src", "<code>NamedBarrierValue</code> 的类注释：“A channel that waits until all named values are received before making the value available.”——用于“等所有上游分支到齐再继续”。", R(f"{LG}/channels/named_barrier_value.py:NamedBarrierValue")),
        note("comment", "EphemeralValue 的 docstring 原话：“Stores the value received in the step immediately preceding, clears after.”", R(f"{LG}/channels/ephemeral_value.py:EphemeralValue")),
        note("comment", "DeltaChannel docstring 的警告原话：“`DeltaChannel` is in beta. The API and on-disk representation may change in future releases.”，并说明它“stores only a sentinel in checkpoint blobs and reconstructs state by replaying ancestor writes through the reducer”。", R(f"{LG}/channels/delta.py:DeltaChannel")),
        note("src", "<code>PregelNode</code> 是节点声明：triggers（订阅哪些通道以被唤醒）、channels（读哪些通道）、writers（写到哪些通道，通常是 ChannelWrite 链）、bound（实际执行的 Runnable/函数）等字段。", R(f"{LG}/pregel/_read.py:PregelNode")),
        note("src", "<code>PregelExecutableTask</code> 是一次运行的不可变工单：name / input / proc / writes / config / triggers / retry_policy / cache_key / id / path / writers / subgraphs；<code>path</code> 是祖先节点名元组，<code>id</code> 是稳定任务号。", R(f"{LG}/types.py:PregelExecutableTask")),
        note("src", "节点结果不是直接改状态：任务把结果追加进 <code>task.writes</code>，<code>PregelRunner.commit</code> 再调用 <code>put_writes(task.id, task.writes)</code> 暂存为 pending writes；空写入的控制类任务会补一条 <code>(NO_WRITES, None)</code> 以标记“已完成但无输出”。", R(f"{LG}/pregel/_runner.py:PregelRunner.commit")),
        note("src", "同步执行器 <code>BackgroundExecutor</code> 用 <code>get_executor_for_config(config)</code> 进入线程池，submit 时用 <code>copy_context()</code> 捕获当前 contextvars 再在子线程里 <code>ctx.run(fn, ...)</code>——所以你在节点里读到的 contextvar 与调度时一致；<code>__next_tick__=True</code> 的提交会先跑 <code>next_tick</code>（内部 <code>time.sleep(0)</code>）让出一次调度权。", R(f"{LG}/pregel/_executor.py:BackgroundExecutor.submit")),
        note("src", "<code>BackgroundExecutor.__exit__</code> 的顺序：先 cancel 标记了 <code>__cancel_on_exit__</code> 的任务，再 <code>concurrent.futures.wait</code> 等未完成任务，最后关闭线程池，并在没有外部异常时重抛第一个任务异常（跳过 <code>SKIP_RERAISE_SET</code>）。", R(f"{LG}/pregel/_executor.py:BackgroundExecutor.__exit__")),
        note("src", "异步执行器 <code>AsyncBackgroundExecutor</code>：<code>config.get(\"max_concurrency\")</code> 非空时创建 <code>asyncio.Semaphore(max_concurrency)</code>，submit 时 <code>coro = gated(self.semaphore, coro)</code>，再用 <code>run_coroutine_threadsafe(..., lazy=__next_tick__)</code> 投递到事件循环。", R(f"{LG}/pregel/_executor.py:AsyncBackgroundExecutor.submit")),
        note("src", "<code>gated</code> 就三行：<code>async with semaphore: return await coro</code>——max_concurrency 的限流是在“协程开始跑之前”排队，不是拒绝。", R(f"{LG}/pregel/_executor.py:gated")),
        note("src", "<code>run_with_retry</code> 是单个任务的“重试 + 超时”外衣：按 retry_policy 决定是否重试、等待多久，超时由 TimeoutPolicy 的 run_timeout / idle_timeout 控制。", R(f"{LG}/pregel/_retry.py:run_with_retry")),
        note("src", "默认重试判定 <code>default_retry_on</code>：ConnectionError、httpx 的 5xx、requests 的 5xx 返回 True；ValueError 等典型编程错误返回 False；其余默认 True。", R(f"{LG}/_internal/_retry.py:default_retry_on")),
    ],
    [
        f(R(f"{LG}/channels/base.py:BaseChannel"), "通道协议：update / get / checkpoint / from_checkpoint / consume / finish"),
        f(R(f"{LG}/channels/last_value.py:LastValue.update"), "默认字段通道：同一步多于 1 个写入 → InvalidUpdateError"),
        f(R(f"{LG}/channels/binop.py:BinaryOperatorAggregate.update"), "reducer 通道：逐个合并写入"),
        f(R(f"{LG}/pregel/_read.py:PregelNode"), "节点声明：triggers / channels / writers / bound"),
        f(R(f"{LG}/pregel/_executor.py:BackgroundExecutor.submit"), "同步：线程池 + copy_context()"),
        f(R(f"{LG}/pregel/_executor.py:AsyncBackgroundExecutor.submit"), "异步：event loop + Semaphore + gated"),
        f(R(f"{LG}/pregel/_retry.py:run_with_retry"), "单任务重试/超时外衣"),
    ],
    [
        mp("lg.delta.snapshot_frequency", "DeltaChannel 每累计 N 次更新写一次完整快照；也是 <code>DeltaChannel(snapshot_frequency=...)</code> 的默认值"),
        mp("lg.delta.max_supersteps", "距上次快照超过这么多 superstep 就强制写快照，给“再也不更新的通道”兜底重放深度"),
        mp("lg.retry.max_attempts", "RetryPolicy 默认最多尝试 3 次（含首次）"),
        mp("lg.retry.initial_interval", "首次重试前等待 0.5 秒"),
        mp("lg.retry.backoff_factor", "每次重试等待时间乘以 2.0"),
        mp("lg.retry.max_interval", "单次等待上限 128.0 秒"),
        mp("lg.retry.jitter", "默认加抖动，避免大量任务同时重试形成尖峰"),
        mp("lg.retry.retry_on", "默认 default_retry_on，按异常类型决定是否重试"),
    ],
    [
        dict(n=1, phase="输入", actor="通道", title="state schema → Channel 实例表",
             io="StateGraph 的字段注解 → LastValue / BinaryOperatorAggregate / EphemeralValue / Topic / DeltaChannel",
             why="字段名就是白板名；注解决定白板类型（不写 reducer 就是 LastValue）", loc=R(f"{LG}/graph/state.py:StateGraph.__init__")),
        dict(n=2, phase="输入", actor="PregelNode", title="节点声明读/写与触发订阅",
             io="add_node(fn) → PregelNode(triggers=[...], channels=[...], writers=[ChannelWrite(...)])",
             why="调度器只认声明，不读节点源码；节点不知道别人写什么", loc=R(f"{LG}/pregel/_read.py:PregelNode")),
        dict(n=3, phase="处理", actor="prepare_single_task", title="生成 PregelExecutableTask",
             io="(PULL, name) / (PUSH, idx) → task{id, name, input, proc, writes=[], config, triggers, retry_policy, cache_key}",
             why="一次执行的全部上下文被打包成一张工单", loc=R(f"{LG}/pregel/_algo.py:prepare_single_task")),
        dict(n=4, phase="处理", actor="Executor", title="提交到线程池或事件循环",
             io="submit(run_with_retry, task, retry_policy, configurable={CONFIG_KEY_CALL: ...}) → Future",
             why="同步/异步共用同一层抽象的两种实现", loc=R(f"{LG}/pregel/_executor.py:BackgroundExecutor.submit")),
        dict(n=5, phase="处理", actor="run_with_retry", title="执行 proc 并按需重试/超时",
             io="task.proc.invoke(input, config, runtime) → 写入 task.writes",
             why="重试发生在“单个任务”粒度，不影响同一步其他任务", loc=R(f"{LG}/pregel/_retry.py:run_with_retry")),
        dict(n=6, phase="输出", actor="PregelRunner.commit", title="把 writes 记为 pending writes",
             io="task → put_writes(task.id, task.writes) → checkpointer 的 pending writes 表",
             why="先落盘再合并：进程中途崩了，恢复时还能靠 pending writes 补齐", loc=R(f"{LG}/pregel/_runner.py:PregelRunner.commit")),
    ],
    [
        dict(t="为什么“写入”要攒到 step 末尾才合并？", x="main.py 的注释明说通道在一个 step 内保持不可变，所有更新只在 step 之间应用（“channels are guaranteed to be immutable for the duration of the step”）。这样做的好处是：同一 step 内所有任务看到的输入一致（确定性），且每个任务的写入可以按 task id 记录、重放，便于 checkpoint 与断点恢复。", loc=T(f"{LG}/pregel/main.py", "are guaranteed to be immutable for the duration of the step")),
        dict(t="为什么 reducer 通道天生适合并行分支？", x="LastValue 每步只收 1 个值，并行分支各写一次就会冲突报错；BinaryOperatorAggregate 的 update 接受 Sequence 并逐个折叠，因此 N 个并行分支写同一字段是合法的——前提是 operator 满足结合律。", loc=R(f"{LG}/channels/binop.py:BinaryOperatorAggregate.update")),
        dict(t="为什么要自己实现线程池/事件循环两套执行器？", x="同步节点如果在事件循环里直接跑会阻塞协程；异步节点放进线程池又要额外搬运 future。两个 Executor 让 runner 只面向 submit(...) 返回 Future 的接口，tick/atick 两套代码形状一致。", loc=R(f"{LG}/pregel/_runner.py:PregelRunner")),
        dict(t="为什么要有 DeltaChannel？", x="普通通道每次 checkpoint 都写整份值；DeltaChannel 在 checkpoint blob 里“只存一个 sentinel”，完整值靠按顺序重放祖先写入重建。代价是需要 reducer 满足“批处理不变性”：docstring 明确要求 reducer(reducer(state, xs), ys) == reducer(state, xs + ys)。", loc=R(f"{LG}/channels/delta.py:DeltaChannel")),
    ],
    [
        pit("多个并行节点 return 同一个非 Annotated 字段没关系，框架会取最后一个", "LastValue 一步只能收一个值，两个并行节点都写同一字段会直接抛 InvalidUpdateError；要么加 reducer（Annotated[list, operator.add]），要么各自写不同字段", R(f"{LG}/channels/last_value.py:LastValue.update")),
        pit("节点的 return 会立即进入 state，后面的节点能读到", "写入先存进 task.writes 并作为 pending writes 落盘，在 after_tick → apply_writes 之后才更新 channels；本 step 内的其他节点读不到这次写入", R(f"{LG}/pregel/_runner.py:PregelRunner.commit")),
        pit("同步节点跑在多个线程里，所以一定不受 GIL 限制", "确实用线程池并发（get_executor_for_config），但纯 Python 的 CPU 密集节点仍受 GIL 制约——这一点是 CPython 的通用行为，不是 LangGraph 源码机制，属于通用知识推断", R(f"{LG}/pregel/_executor.py:BackgroundExecutor.submit")),
        pit("max_concurrency 会拒绝超出并发的任务", "异步路径用 <code>Semaphore</code> + <code>gated()</code>，协程只是先 await 排队，不会失败；同步路径是否同样生效要看你传入的 config 对应实现，本仓库里同步执行器直接交给 get_executor_for_config(config)，未在源码中确认其 max_concurrency 行为", R(f"{LG}/pregel/_executor.py:AsyncBackgroundExecutor.__init__")),
        pit("DeltaChannel 可以放心用在生产状态里", "它的 docstring 明确标注 Beta：API 与落盘表示都可能变化；只有 reducer 满足确定性 + 批处理不变性时才可使用", R(f"{LG}/channels/delta.py:DeltaChannel")),
        pit("Topic 会和 LastValue 一样只保留最后一个值", "Topic 是 PubSub 语义，内部是 list，accumulate=False 时每步结束清空；是否累积看你构造时传入的参数", R(f"{LG}/channels/topic.py:Topic")),
    ],
)

# ================================================================ m6 高性能路径
m6 = module(
    "m6", "PERF PATHS", "高性能路径：快路径、缓存、增量与流式（只说机制，不说空话）",
    "这一节不写“性能高”这种形容词，只列源码里真实存在的加速/低延迟机制，并逐条说明它在什么条件下生效、代价是什么。共五类：单任务内联快路径、步骤级缓存、Delta 增量落盘、流式输出（stream_eager / 多 stream_mode / eager waiter）、以及传输层与工具并发（MCP 的 JSON 响应 / SSE、ToolNode 并发执行多个 tool call）。",
    "就像去<b>小饭馆</b>吃饭：<br>只点一碗面，老板自己下厨端上来，不喊服务员排班——这就是<b>单任务内联快路径</b>；<br>昨天有人点了同一碗面，老板留了成品——这是<b>步骤级缓存</b>（前提是菜谱和食材完全一样）；<br>大锅菜不再每做一步都把整锅端给你看，只给你“这步加了什么”——这是 <b>DeltaChannel</b> 增量落盘；<br>堂食的人每隔几秒能听到老板报一句“面好了”——这是<b>流式输出</b>；<br>后厨同时开几口灶一起炒同一个订单的几道菜——这是 <b>ToolNode 并发执行多个 tool call</b>。",
    "LangGraph 的高性能来源可以精确到源码位置：<code>PregelRunner.tick</code> 对“恰好 1 个任务且 timeout/get_waiter 都为空”走内联执行；<code>PregelLoop.match_cached_writes</code> 用 <code>cache.get((ns, key), ...)</code> 命中后直接把缓存值写入 task.writes；<code>DeltaChannel</code> 以 sentinel + 重放重建状态；<code>stream()</code> 的同步驱动循环每完成一个任务就 yield 输出，开启 <code>stream_eager</code>/messages/custom/tools/subgraphs 时额外挂一个 waiter future 以并发吐流。",
    [
        note("src", "快路径条件写得很直白：<code>if len(tasks) == 0: return</code>，<code>elif len(tasks) == 1 and timeout is None and get_waiter is None:</code> 直接 <code>run_with_retry(...)</code> 再 <code>self.commit(t, None)</code>——不提交到线程池、不建 Future 字典、不等 <code>FIRST_COMPLETED</code>。", R(f"{LG}/pregel/_runner.py:PregelRunner.tick")),
        note("src", "非快路径才会为每个任务 <code>self.submit()(run_with_retry, ...)</code> 并用 <code>concurrent.futures.wait(..., return_when=FIRST_COMPLETED)</code> 循环收割：谁先完成先 yield 谁的结果。", T(f"{LG}/pregel/_runner.py", "return_when=concurrent.futures.FIRST_COMPLETED")),
        note("comment", "<code>stream_eager</code> 的字段注释原话：“Whether to force emitting stream events eagerly, automatically turned on for stream_mode \"messages\", \"custom\" and \"tools\".”", T(f"{LG}/pregel/main.py", "Whether to force emitting stream events eagerly")),
        note("src", "会使 runner 挂 waiter 的条件：<code>self.stream_eager or subgraphs or \"messages\" in stream_modes or \"custom\" in stream_modes or \"tools\" in stream_modes</code>。注意：一旦 <code>get_waiter</code> 非 None，上面那条单任务内联快路径就不满足了——低延迟吐流与内联快路径在这份源码里是互斥的。", T(f"{LG}/pregel/main.py", "enable concurrent streaming")),
        note("comment", "waiter 的注释原话：“resolved by the stream, so it never occupies a task worker”——它只是个用于唤醒流循环的 future，不占执行器。", T(f"{LG}/pregel/main.py", "resolved by the stream, so it never occupies a task worker")),
        note("src", "步骤级缓存命中：<code>match_cached_writes</code> 对“有 cache_key 且尚无 writes”的任务查 <code>self.cache.get(tuple(cached))</code>，命中就把缓存值 <code>task.writes.extend(values)</code> 并返回匹配到的任务——这些任务不再真正执行。", R(f"{LG}/pregel/_loop.py:PregelLoop.match_cached_writes")),
        note("src", "缓存键在任务里是 <code>CacheKey(ns, key)</code>，默认由 <code>CachePolicy.key_func=default_cache_key</code> 生成；缓存本身通过 <code>compile(cache=...)</code> 注入，默认 <code>cache=None</code> 即不启用。", R(f"{LG}/types.py:CacheKey")),
        note("src", "DeltaChannel 的 update 与 checkpoint：docstring 说明它“stores only a sentinel in checkpoint blobs and reconstructs state by replaying ancestor writes through the reducer”，并由“每通道更新次数达到 snapshot_frequency”或“superstep 数达到 DELTA_MAX_SUPERSTEPS_SINCE_SNAPSHOT（默认 5000）”任一条件触发全量快照。", R(f"{LG}/channels/delta.py:DeltaChannel")),
        note("src", "输出侧：同步驱动循环是 <code>for _ in runner.tick(...): yield from _output(...)</code>，即 runner 每完成一个任务（或每命中一次缓存）就产出一批输出；<code>loop.after_tick()</code> 之后再产出 step 级输出。", R(f"{LG}/pregel/main.py:Pregel.stream")),
        note("src", "ToolNode 对同一个 AIMessage 里的多个 tool_calls 是并发执行的：同步 <code>_func</code> 用 <code>with get_executor_for_config(config) as executor: executor.map(self._run_one, ...)</code>，异步 <code>_afunc</code> 用 <code>await asyncio.gather(*coros)</code>。", R(f"{LG_PB}/tool_node.py:ToolNode._afunc")),
        note("src", "MCP 服务端 dispatcher 只对 <code>inline_methods</code> 内联等待，其余请求 <code>_spawn</code> 成独立任务；注释原话：“Only `inline_methods` requests and the `on_stream_exception` observer are awaited; any other `await` would head-of-line block the read loop.”", T(f"{MCP}/shared/jsonrpc_dispatcher.py", "would head-of-line block the read loop")),
        note("src", "Streamable HTTP 的服务端默认 <code>json_response=False</code>（即走 SSE 流式响应），设为 True 时文档说明会移除请求级 back-channel；无状态模式由 <code>stateless</code> 开关控制。", R(f"{MCP}/server/streamable_http.py:StreamableHTTPServerTransport.__init__")),
        note("src", "客户端 <code>StreamableHTTPTransport</code> 的断线重连：<code>DEFAULT_RECONNECTION_DELAY_MS = 1000</code>、<code>MAX_RECONNECTION_ATTEMPTS = 2</code>、<code>DEFAULT_MAX_SSE_EVENT_SIZE = 1024 * 1024</code>；GET 流支持按 <code>Last-Event-ID</code> 续传（EventStore.replay_events_after）。", R(f"{MCP}/client/streamable_http.py:StreamableHTTPTransport")),
    ],
    [
        f(R(f"{LG}/pregel/_runner.py:PregelRunner.tick"), "单任务 + 无 timeout + 无 waiter → 内联执行"),
        f(T(f"{LG}/pregel/main.py", "enable concurrent streaming"), "eager 吐流条件：挂 waiter future，不再走内联快路径"),
        f(R(f"{LG}/pregel/_loop.py:PregelLoop.match_cached_writes"), "缓存命中 → 直接写 task.writes，不执行节点"),
        f(R(f"{LG}/channels/delta.py:DeltaChannel"), "DeltaChannel：sentinel + 重放，按 snapshot_frequency 全量快照"),
        f(R(f"{LG_PB}/tool_node.py:ToolNode._afunc"), "ToolNode 并发执行同一条 AIMessage 的多个 tool_calls"),
        f(T(f"{MCP}/shared/jsonrpc_dispatcher.py", "would head-of-line block the read loop"), "MCP dispatcher：非 inline 请求 spawn，避免阻塞读循环"),
        f(R(f"{MCP}/server/streamable_http.py:StreamableHTTPServerTransport.__init__"), "SSE / JSON 响应模式切换"),
    ],
    [
        mp("lg.pregel.stream_eager", "默认 False；即使不改它，stream_mode 含 messages / custom / tools 时也会自动开启 eager 吐流"),
        mp("lg.cache.ttl", "CachePolicy 默认 ttl=None（由缓存实现决定是否过期），要缓存必须同时传 compile(cache=...)"),
        mp("lg.compile.cache", "默认 None；不传就不启用步骤级缓存，match_cached_writes 直接返回空元组"),
        mp("lg.pregel.stream_mode", "默认 \"values\"：每步产出完整 state，而不是增量 updates"),
        mp("lg.delta.snapshot_frequency", "每 100 次更新写一次全量快照（DeltaChannel 默认值）"),
        mp("lg.delta.max_supersteps", "默认 5000：距上次快照最多重放这么多步"),
        mp("mcp.http.json_response", "默认 False（SSE）；True 时单次 JSON 响应，服务端文档说明会去掉请求级 back-channel"),
        mp("mcp.http.stateless", "默认 False（有状态，带 mcp-session-id）；True 时每个请求独立、不建会话"),
        mp("adapter.tool_name_prefix", "默认 False：false 时工具名就是 MCP 工具原名，true 时加服务器名前缀避免重名"),
    ],
    [
        dict(n=1, phase="输入", actor="tick", title="拿到本 step 的 tasks",
             io="prepare_next_tasks(...) → list[PregelExecutableTask]", why="任务数决定走哪条路径", loc=R(f"{LG}/pregel/_runner.py:PregelRunner.tick")),
        dict(n=2, phase="判断", actor="PregelRunner.tick", title="三路分支：0 / 1(无 timeout 无 waiter) / 多个",
             io="len(tasks)==0 → return；len==1 且 timeout is None 且 get_waiter is None → run_with_retry 内联；否则 submit + wait(FIRST_COMPLETED)",
             why="最常见的单链图（一个节点接一个节点）恰好每步 1 个任务，省掉线程池调度与 Future 管理", loc=R(f"{LG}/pregel/_runner.py:PregelRunner.tick")),
        dict(n=3, phase="处理", actor="PregelLoop.match_cached_writes", title="缓存命中直接出结果",
             io="cache.get((ns, key)) → task.writes.extend(values) → put_writes(cached=True)", why="同一 (节点, 输入) 只算一次", loc=R(f"{LG}/pregel/_loop.py:PregelLoop.match_cached_writes")),
        dict(n=4, phase="处理", actor="Channel.checkpoint / DeltaChannel", title="落盘时做增量（仅在用 DeltaChannel 时）",
             io="普通通道写完整值；DeltaChannel 写 sentinel，累计到 snapshot_frequency 或 max supersteps 才写全量快照", why="减少每次 checkpoint 的 blob 大小，代价是恢复时要重放", loc=R(f"{LG}/channels/delta.py:DeltaChannel.checkpoint")),
        dict(n=5, phase="输出", actor="stream 循环", title="任务一完成就 yield",
             io="for _ in runner.tick(...): yield from _output(...)", why="不必等整个 step 结束才看到中间输出", loc=R(f"{LG}/pregel/main.py:Pregel.stream")),
        dict(n=6, phase="输出", actor="waiter future", title="eager 模式下并发吐流",
             io="stream_eager 或 messages/custom/tools/subgraphs → get_waiter() 把唤醒 future 加入 futures 字典", why="流事件不必等 tick 返回；代价是快路径失效（get_waiter 非 None）", loc=T(f"{LG}/pregel/main.py", "enable concurrent streaming")),
    ],
    [
        dict(t="为什么“默认不 eager”是合理的默认值？", x="文档字段说明里写的默认是 stream_eager=False，只有用 messages/custom/tools 这类需要实时吐出的模式才自动打开。不开 eager 时，单任务步骤能走内联快路径（少一次线程池提交、少一个 Future）；开了 eager 就要挂 waiter，快路径条件不成立。这是明确的源码取舍，不是猜测。", loc=T(f"{LG}/pregel/main.py", "Whether to force emitting stream events eagerly")),
        dict(t="缓存能省多少？取决于你有没有设 cache", x="compile(cache=...) 默认 None，match_cached_writes 第一行就是 if self.cache is None: return ()。所以“LangGraph 有缓存”这句在默认配置下不成立；真正生效需要显式接入 CachePolicy / 缓存后端。", loc=R(f"{LG}/pregel/_loop.py:PregelLoop.match_cached_writes")),
        dict(t="为什么 DeltaChannel 的 reducer 必须满足批处理不变性？", x="因为恢复时重放会把原本分开的多次写入合并成一批再喂给 reducer（docstring 给了等式 reducer(reducer(state, xs), ys) == reducer(state, xs + ys)）。如果 reducer 依赖批次边界（比如带时间戳去重），重放结果就会和原状态不一致。", loc=R(f"{LG}/channels/delta.py:DeltaChannel")),
        dict(t="为什么 MCP 的 dispatcher 不能对每个请求都 await？", x="读循环是单协程顺序读取入站消息的；如果某个 handler 在循环里被 await，后续所有消息（包括其他请求的响应）都排在它后面——注释把这种风险称为 head-of-line block。因此默认 inline 的只有 initialize 这类极短的握手方法。", loc=T(f"{MCP}/shared/jsonrpc_dispatcher.py", "would head-of-line block the read loop")),
    ],
    [
        pit("LangGraph 默认就会缓存重复的节点调用", "compile(cache=None) 是默认值，没接缓存后端就不会命中；要显式传 cache= 并给节点配 CachePolicy", R(f"{LG}/graph/state.py:StateGraph.compile")),
        pit("开了流式输出只会让输出更快", "开启 eager（或 messages/custom/tools）会挂 waiter future，使单任务内联快路径失效，任务要走 submit + wait；这是吞吐与首字节延迟之间的取舍", T(f"{LG}/pregel/main.py", "enable concurrent streaming")),
        pit("Streamable HTTP 默认返回 application/json", "服务端 <code>is_json_response_enabled</code> 默认 False，即默认是 SSE 流；客户端需按 Content-Type 处理", R(f"{MCP}/server/streamable_http.py:StreamableHTTPServerTransport.__init__")),
        pit("ToolNode 里的多个 tool call 是一个接一个跑的", "同步用 executor.map、异步用 asyncio.gather，是同一步内并发执行的", R(f"{LG_PB}/tool_node.py:ToolNode._afunc")),
        pit("stream_mode=\"values\" 每步吐的是增量", "values 每步给完整状态；要增量用 updates，要看逐 token 用 messages", P("lg.pregel.stream_mode")["loc"]),
    ],
)
