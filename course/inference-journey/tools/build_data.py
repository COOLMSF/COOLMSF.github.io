#!/usr/bin/env python3
"""把已扫描事实装配成页面数据；所有源码行号和默认值由 scan.py 提供。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
S = F["anchors"]


def R(project, file, key):
    row = S[f"{project}:{file}"][key]
    spec = F["repos"][project]
    return {**row, "loc": f"{row['file']}:{row['line']}", "url": f"{spec['url']}/blob/{spec['commit']}/{row['file']}#L{row['line']}"}


def T(project, file, symbol):
    row = F["symbols"][f"{project}:{file}"][symbol]
    spec = F["repos"][project]
    return {"project": project, "file": file, "line": row["line"], "loc": f"{file}:{symbol}", "url": f"{spec['url']}/blob/{spec['commit']}/{file}#L{row['line']}", "text": f"{symbol}（{row['kind']}）"}


VS = "vllm/v1/core/sched/scheduler.py"
VK = "vllm/v1/core/kv_cache_manager.py"
VB = "vllm/v1/core/block_pool.py"
VG = "vllm/v1/worker/gpu_worker.py"
VC = "vllm/v1/engine/core.py"
VR = "vllm/v1/request.py"
LC = "common/common.cpp"
LS = "tools/server/server-context.cpp"
NM = "model.py"


def step(id, phase, title, actor, input, process, output, analogy, refs, fast=False, metric=""):
    return {"id": id, "phase": phase, "title": title, "actor": actor, "input": input, "process": process, "output": output, "analogy": analogy, "refs": refs, "fast": fast, "metric": metric}


STEPS = [
    step(0, "启动", "服务尚未接单：先把厨房搭好", "服务进程 / 设备", "模型文件、设备与配置", "加载模型并准备执行环境；此时还没有用户的 Prompt。", "可被调用的模型与初始运行环境", "餐厅开门前把灶台点着，但还没给任何客人做菜。", [T("vllm", VG, "load_model")], metric="尚未产生 TTFT；计时从具体请求到达开始"),
    step(1, "启动", "Warmup：用临时输入让路径先走一遍", "llama.cpp common_init_from_params", "少量 BOS / EOS 临时 Token", "执行临时 encode/decode，可能触发内核初始化；它不是当前用户的 Prompt。", "一次不计入用户回答的 dummy 前向", "试烧一口锅，不代表给下一位客人预留了菜。", [R("llamacpp", LC, "warmup_if"), R("llamacpp", LC, "warmup_tokens"), R("llamacpp", LC, "warmup_decode")]),
    step(2, "启动", "量显存、备内核：不同引擎做不同准备", "vLLM GPUWorker", "dummy 输入、显存预算与配置", "profile_run 画像显存；再走编译尺寸、dummy run、kernel warmup。CUDA Graph 与编译依配置启用。", "可供 KV 使用的预算估计与预热后的执行路径", "不仅试火，还测量储物间能放多少餐盒。", [R("vllm", VG, "profile_run"), R("vllm", VG, "available_memory"), R("vllm", VG, "kernel_warmup")], fast=True),
    step(3, "启动", "清掉演练痕迹：正式服务从干净状态开始", "llama.cpp 初始化收尾", "Warmup 产生的临时记忆与计时", "清模型记忆、同步设备、重置性能统计和采样器。", "不把 dummy 状态留给真实请求", "倒掉试做的菜、擦净案板，再接第一张订单。", [R("llamacpp", LC, "warmup_clear"), R("llamacpp", LC, "warmup_sync"), R("llamacpp", LC, "warmup_perf_reset"), R("llamacpp", LC, "warmup_sampler_reset")]),
    step(4, "接入", "HTTP 请求抵达：先听懂客人的话", "API 服务", "messages、stream、采样参数等", "路由接收 Chat Completions 请求；断连取消装饰器也挂在这里。", "经过协议校验的请求对象", "服务员先确认点了什么，而不是直接把所有话丢进厨房。", [R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "chat_route"), T("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "create_chat_completion")], metric="请求到达：TTFT 计时的起点"),
    step(5, "接入", "Chat Template：对话变成模型认识的文本", "vLLM Renderer / Tokenizer", "多轮消息与模板选项", "按模型模板拼接角色、特殊标记与工具信息，再经 Tokenizer 变成 Token ID。", "Prompt Token IDs；不是最终回答", "把“顾客想吃什么”翻译成后厨统一订单。", [R("vllm", "vllm/renderers/online_renderer.py", "preprocess_call"), R("vllm", "vllm/renderers/base.py", "token_ids")], metric="Prompt 越长，通常需要准备的状态越多"),
    step(6, "接入", "登记请求：Token、采样与身份信息一起入队", "vLLM EngineCore / Scheduler", "引擎输入、SamplingParams、request_id", "构造请求记录，保存输入、输出列表、完成进度与缓存相关信息。", "等待调度的 Request", "订单贴上编号、口味和桌号，进入待处理队列。", [R("vllm", "vllm/entrypoints/openai/chat_completion/serving.py", "engine_generate"), T("vllm", VS, "add_request"), T("vllm", VR, "Request")], fast=True),
    step(7, "调度", "Token 预算：这一步最多处理多少工作？", "vLLM Scheduler.schedule", "等待/运行请求与剩余预算", "每步按 max_num_scheduled_tokens 限制新处理量；长输入可能拆成多个 chunk。", "本步的调度清单，而不是一整篇回答", "后厨一轮只安排固定工位，不让一张长订单独占所有灶台。", [R("vllm", VS, "token_budget"), R("vllm", VS, "num_new_tokens")], metric="预算决定这一步能推进多少，不等于生成上限"),
    step(8, "存储", "查前缀缓存：哪些已经算过？", "KVCacheManager", "请求的块哈希与允许复用边界", "找最长可复用前缀；若全部命中，至少仍需重算最后位置来取得 Logits，块对齐还可能扩大重算范围。", "复用前缀 + 必须重算的后缀", "翻到以前读过的页码，但最后一句仍要读完才能续写。", [R("vllm", VK, "recompute_last"), T("vllm", VK, "get_computed_blocks")], metric="冷 Prefill：复用 0；前缀命中：只减少可复用部分"),
    step(9, "Prefill", "真实 Prompt 的冷 / 热 Prefill", "模型执行器 + Attention", "待计算 Token 与复用 KV", "对未计算部分做前向，建立/追加 KV。分块场景要经多轮调度，不能把所有引擎都想成只跑一次。", "覆盖 Prompt 的 KV 状态；最后一个位置的隐藏状态供 Logits 使用", "从头通读是冷启动；接着熟悉章节继续读是前缀命中。", [R("vllm", VS, "computed_advance"), R("vllm", VS, "is_prefill_chunk")], metric="这一阶段常显著影响 TTFT；冷 Prefill 通常比命中时工作更多"),
    step(10, "执行", "前向到底：Embedding → Attention → FFN", "Transformer 模型", "Token IDs、位置与已缓存 KV", "嵌入后逐层变换，Attention 读取历史 K/V；实际 Kernel、分页和图执行由具体引擎选择。", "当前位置的隐藏状态", "每层楼都参考之前笔记，更新对当前语境的理解。", [R("nanogpt", NM, "embedding"), R("nanogpt", NM, "blocks"), T("nanogpt", NM, "CausalSelfAttention")], fast=True),
    step(11, "采样", "Logits → 概率 → 第一个输出 Token", "LM Head / Sampler", "最后位置的隐藏状态与采样参数", "只对最后位置算输出 Logits（nanoGPT 教学路径），经温度、候选集和随机采样得到新 Token。", "第一个输出 Token ID", "读完题意，从候选答案里按规则挑一个字。", [R("nanogpt", NM, "last_logits"), R("nanogpt", NM, "sample"), R("vllm", VC, "sample_call")], metric="第一个 Token 产生：TTFT 的主要终点"),
    step(12, "Decode", "把新 Token 接回上下文，进入自回归循环", "引擎循环 / 模型", "上一步 Token + 已有 KV", "生产引擎通常增量读取 KV，无需每轮重算整个 Prompt；nanoGPT 的 generate 为教学简洁，每轮重新前向整个条件序列。", "下一个 Token；随后重复调度和前向", "写下一个字，再依据已经写下的全文继续。", [R("nanogpt", NM, "forward_generate"), R("nanogpt", NM, "append"), T("vllm", VC, "step")], metric="后续 Token 的速度通常看 TPOT / ITL"),
    step(13, "返回", "增量 Detokenize：Token ID 逐段变成文字", "OutputProcessor / Detokenizer", "新 Token ID 与解码器状态", "更新增量文本，同时检查停止字符串；流式与一次性响应共用后续输出路径。", "本次可发送的文本增量", "后厨每出一小勺，前台就端到桌上，不必等整锅。", [R("vllm", "vllm/v1/engine/output_processor.py", "detokenize_call"), R("vllm", "vllm/v1/engine/output_processor.py", "stop_string")]),
    step(14, "返回", "SSE：把每个片段沿同一条连接送回", "StreamingResponse / 浏览器", "连续生成的文本片段", "流式响应使用 text/event-stream；网络何时真正显示还受缓冲和客户端实现影响。", "一串 data 事件，最后是完成标记", "传送带持续送菜，不是最后一次性抬出。", [R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "sse_response"), R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "sse_media")], metric="TTFT 不只含模型计算，也含排队、前后处理与发送"),
    step(15, "停止", "EOS、长度上限、停止字符串或用户取消", "调度器 / 输出处理器 / API 服务", "新 Token、当前输出长度与连接状态", "命中停止条件后记录结束原因；客户端断开也会触发取消路径。", "完成、长度截断、取消或错误等状态", "客人说“够了”、达到份量上限，或客人离席。", [R("vllm", VS, "output_stop_check"), R("vllm", "vllm/entrypoints/serve/utils/api_utils.py", "disconnect_wait"), T("vllm", VS, "_update_request_with_output")]),
    step(16, "回收", "释放的是引用，不一定立刻抹掉缓存内容", "Scheduler / BlockPool", "已完成请求的 KV 块列表", "请求退出调度表，KV 块引用计数递减；有哈希的零引用块可进入空闲队列等待复用或驱逐。", "可被后续请求复用/重分配的块", "收回餐牌，不一定马上把柜中记录全部销毁。", [T("vllm", VS, "_free_request_blocks"), T("vllm", VB, "free_blocks"), T("vllm", VB, "touch")]),
    step(17, "回收", "下一轮：同一引擎又接一张新订单", "完整服务闭环", "已准备模型、缓存池与新 Prompt", "缓存命中取决于匹配前缀、配置与淘汰情况；新请求仍要走自己的接入、调度和停止链路。", "稳定的逐 Token 服务循环", "厨房一直开着，每位客人都重新下单；能复用的是已备好的公共部分。", [R("vllm", VC, "schedule_call"), R("vllm", VC, "output_call"), T("vllm", VS, "finish_requests")]),
]

MODULES = [
    {"id": "m1", "nav": "整体架构：三种角色", "title": "先分层：协议、引擎、模型不是一回事", "analogy": "餐厅前台负责接单与端菜，后厨负责排程与出菜，菜谱与锅具负责真正的烹饪。把三者混成“模型服务器”，就容易把 HTTP 延迟当成 Attention 慢。", "definition": "通用请求链路是：API/序列化 → 调度/KV 管理 → 模型执行/采样 → 增量输出/资源回收。Warmup 位于服务启动期，Prefill/Decode 位于真实请求期。", "keys": ["前台：HTTP、Chat Template、Tokenize、Detokenize、SSE。", "引擎：队列、Token 预算、KV 块、批处理、停止与回收。", "模型：Embedding、Attention、FFN、LM Head 与 Logits。"], "files": [T("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "create_chat_completion"), T("vllm", VC, "step"), T("nanogpt", NM, "GPT")], "why": "把职责分开，才能分别解释“排队久”“长 Prompt 慢”“后续字慢”和“显存不够”。", "pitfall": "误区：Prefill、Decode、Warmup 是三个平级的模型计算阶段。纠正：Warmup 是启动准备行为，可能包含 dummy 前向；前两者描述真实请求进度。"},
    {"id": "m2", "nav": "主流程：18 步旅程", "title": "让一张请求从启动走到回收", "analogy": "先看一镜到底的送餐过程，再拆厨房里的每一步。快速路径隐藏中间工序；冷/热切换只看缓存复用差异。", "definition": "播放器展示输入、处理、输出和证据。它的 18 个编号是教学顺序，不代表所有引擎都有 18 个函数。", "keys": ["完整/快速：是否展开模型内部与中间登记等步骤。", "冷 Prefill/前缀命中：复用 Token 数与仍需重算位置不同。", "自动播放是概念演示，不是运行时延基准。"], "files": [T("vllm", VS, "schedule"), T("vllm", VC, "step"), R("vllm", VK, "recompute_last")], "why": "先建立全局时间轴，再进模块，能避免会背名词却串不起流程。", "pitfall": "误区：Prefix Cache 命中意味着 Prefill 为零、直接吐 Token。纠正：至少最后位置需要重新获得 Logits；还可能因块对齐重算整块。"},
    {"id": "m3", "nav": "配置与 KV 存储", "title": "KV Cache 是模型续写的短期笔记", "analogy": "每读入一个词，就为各层记下 Key 和 Value。分块像把笔记放进固定大小的格子；引用计数像有多少人正在共用同一页笔记。", "definition": "Attention 需要历史位置的 K/V；缓存避免 Decode 时重新计算这些历史表示。vLLM 用块哈希、块表和空闲队列管理复用。", "keys": ["block_size 是 Token 粒度，不是字节数。", "ref_cnt=0 的已缓存块可以仍在空闲队列里，之后复用或驱逐。", "KV 大小计算器只演示公式：不是实测显存，不含分配器、对齐、图和其他状态。"], "files": [T("vllm", VB, "BlockPool"), T("vllm", "vllm/v1/core/kv_cache_utils.py", "KVCacheBlock"), T("vllm", VB, "free_blocks")], "why": "KV 随序列和并发增长；分页和复用面向的是显存管理与重复计算问题。", "pitfall": "误区：回答结束后 KV Cache 一定立刻清空。纠正：请求释放引用；已缓存块可作为驱逐候选保留，异步写入时还可能延后释放。"},
    {"id": "m4", "nav": "协议：从对话到流式文本", "title": "进来是 JSON，出去是 SSE 片段", "analogy": "前台先把自然语言点餐翻译成内部订单，出菜后把后厨的编号翻译回顾客看到的菜名。模型不直接阅读 HTTP JSON。", "definition": "Chat Template 组织消息；Tokenizer 映射为 Token ID；输出端增量 Detokenize，再以 text/event-stream 发送流式片段。", "keys": ["HTTP 的 stream=true 只是请求使用流式响应，不决定模型如何计算。", "Token 与字符/汉字不是一一对应。", "停止字符串检查在输出路径；客户端断开另有取消链路。"], "files": [R("vllm", "vllm/renderers/base.py", "token_ids"), R("vllm", "vllm/v1/engine/output_processor.py", "detokenize_call"), R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "sse_media")], "why": "协议层解释了为什么输入长度与字符数不同，也解释了为什么屏幕可以逐字出现。", "pitfall": "误区：模型每生成一个汉字就发一个 Token。纠正：分词单位与文字显示单位不同；具体分片还受增量解码和网络缓冲影响。"},
    {"id": "m5", "nav": "执行引擎：模型怎样出字", "title": "Logits 不是文字，是候选 Token 的打分", "analogy": "模型给词表中每个候选打分，采样器像按规则抽签；选中的一个进入上下文，下一轮继续。", "definition": "nanoGPT 清晰展示 Embedding、Transformer Block、最后位置 LM Head、Softmax 和 multinomial。它只承担模型数学教学，不证明生产引擎的 KV/调度实现。", "keys": ["Prefill 的目标是建立输入上下文并获得可生成第一个 Token 的状态。", "Decode 是自回归重复：新 Token 加入历史，再预测下一个。", "生产引擎通常复用 KV；nanoGPT 教学 generate 会重算整个条件序列。"], "files": [R("nanogpt", NM, "last_logits"), R("nanogpt", NM, "sample"), R("nanogpt", NM, "append"), R("vllm", VC, "sample_call")], "why": "分开“模型计算”与“引擎调度”，才能正确迁移知识到不同框架。", "pitfall": "误区：vLLM Scheduler 有独立 Prefill 阶段与 Decode 阶段两类队列。纠正：此基线注释明确否认，统一用已计算 Token 数追赶目标。"},
    {"id": "m6", "nav": "加速：少算、合批、少走冤枉路", "title": "优化不是一句“用 GPU 更快”", "analogy": "能复用公共笔记就少抄，长订单切片能给别人留工位，固定工序可提前排练。每种优化解决的是不同瓶颈。", "definition": "前缀缓存减少重复前缀计算；Chunked Prefill 限制单步工作量；连续批处理组合不同请求；Warmup/图准备降低首次执行的额外准备。", "keys": ["Chunked Prefill 改变 Prefill 的调度粒度，不改变最终要表达的输入。", "缓存命中仍要计算后缀和最后位置，不能把它当免费答案缓存。", "CUDA Graph、编译与 Kernel Warmup 依引擎和配置；本课不声称默认全部开启。"], "files": [R("vllm", VS, "num_new_tokens"), R("vllm", VK, "recompute_last"), R("vllm", VG, "kernel_warmup")], "why": "性能结论要落到具体机制：省了什么计算、让出了什么资源、增加了什么开销。", "pitfall": "误区：Chunk 越小、Cache 越大就一定越快。纠正：前者有调度/Kernel 粒度代价，后者占用显存并受命中率影响；本课不提供无实测的推荐值。"},
    {"id": "m7", "nav": "调度、停止与公平", "title": "第一个 Token 之前，也可能在排队", "analogy": "餐厅不是谁先坐下就立刻出菜：厨房有工位、订单长度、正在处理的菜和离席顾客。TTFT 包含了这些，而不只是“读 Prompt”的时间。", "definition": "调度器按 Token 预算与序列容量推进请求；停止可能来自 EOS、长度、停止字符串、取消或错误；结束后释放请求资源。", "keys": ["TTFT = 到达至首 Token 可见的用户侧时间；服务端细分口径需看具体监控。", "TPOT/ITL 关注后续 Token 间隔，不等于 TTFT。", "抢占/异步传输可能让资源释放延迟；不要只看最后一条 HTTP 消息。"], "files": [R("vllm", VS, "token_budget"), T("vllm", VS, "finish_requests"), T("vllm", VS, "_free_request_blocks")], "why": "观测值必须与请求阶段对应，才能定位“排队、Prefill、Decode、发送”中的瓶颈。", "pitfall": "误区：首 Token 慢就等于 Prefill 慢。纠正：接入、模板、排队、执行、采样、发送都可能贡献；本课不把通用归因写成某次实测结论。"},
    {"id": "m8", "nav": "运维：指标、参数与观测", "title": "看数字之前，先问它的分母和边界", "analogy": "“上菜快”要问从下单还是开火计时、每盘还是整桌。同理，吞吐、延迟、缓存命中率必须结合请求长度与并发看。", "definition": "参数手册展示固定提交的字段初值和解析状态；数值实验用可调假设演示 KV 公式，不冒充实测性能。", "keys": ["max_num_batched_tokens 控制单步预算，不是 Prompt 最大长度。", "max_model_len 包含 Prompt 与生成文本；声明 None 后还要推导。", "同名字段在不同引擎默认值不同：top_p 就是直观例子。"], "files": [R("vllm", "vllm/config/scheduler.py", "testing_default"), R("vllm", "vllm/config/cache.py", "block_size_none"), R("vllm", "vllm/config/model.py", "max_model_len_none")], "why": "把声明值、解析值、运行时观测分开，是读配置源码和排查线上问题的基本功。", "pitfall": "误区：将某个教程的默认值当成所有版本的运行时默认。纠正：先看版本、字段声明、配置推导，再实际打印解析后的配置。"},
    {"id": "m9", "nav": "构建、调试与证据边界", "title": "知道证据能证明什么，也知道不能证明什么", "analogy": "像调试餐厅流程：先确定观察的是前台、后厨还是菜谱，再打开对应日志；不要拿别家餐厅的制度当本店事实。", "definition": "扫描器检查三份仓库的固定提交，AST/正则提取字段和行号。本页没有把静态阅读冒充实机性能测试，也没有声称跨引擎共享内部实现。", "keys": ["llama.cpp 的 DEBUG_TIMINGS 定义被注释；默认展开到 #else 的空计时器。", "nanoGPT 用于数学教学；没有用它证明 KV Cache、SSE 或连续调度。", "未在本课验证的实际吞吐、特定模型显存、特定硬件 Kernel 选择，明确标为未确认。"], "files": [R("llamacpp", LS, "debug_commented"), R("llamacpp", LS, "empty_timer"), T("vllm", VS, "schedule"), T("llamacpp", LS, "update_slots")], "why": "证据边界是避免“每个名词都对、连起来却错了”的最后一道防线。", "pitfall": "误区：读了一个实现就能给所有推理引擎下实现级结论。纠正：通用概念可迁移；具体默认值、函数与优化开关必须回到目标版本。"},
]

GLOSSARY = [
    ("Token", "词元", "Tokenizer 处理文本的基本编号单位；与字、词、字符都不恒等。"),
    ("Tokenize", "分词", "文本/模板结果到 Token ID 序列的转换。"),
    ("Detokenize", "增量解码", "把新 Token ID 与解码器状态转换成可显示文本。"),
    ("Prompt", "提示词", "提供给模型的输入上下文；请求中还可带采样与停止参数。"),
    ("Warmup", "预热", "服务启动/准备行为，可含 dummy 前向、显存测量、内核准备。"),
    ("Dummy forward", "临时前向", "用于准备或测量的人工输入计算，不等于真实请求 Prefill。"),
    ("Prefill", "预填充", "真实请求处理 Prompt 未计算部分、建立 KV 并取得生成条件的阶段。"),
    ("Cold Prefill", "冷预填充", "没有可复用前缀时的 Prefill；仍需结合引擎缓存配置理解。"),
    ("Prefix caching", "前缀缓存", "按已计算前缀复用 KV；不代表回答文本缓存。"),
    ("Decode", "解码/续写", "自回归地逐 Token 生成；引擎内部不必有同名独立调度阶段。"),
    ("KV Cache", "键值缓存", "Attention 历史位置的 Key/Value 状态，供后续计算复用。"),
    ("KV block", "KV 块", "固定 Token 粒度的显存管理单元；具体布局依引擎/后端。"),
    ("Block table", "块表", "把序列逻辑位置映射到物理 KV 块的元数据。"),
    ("ref_cnt", "引用计数", "正在引用块的请求/路径计数；为 0 时可成为复用/驱逐候选。"),
    ("Chunked Prefill", "分块预填充", "把长 Prompt 的未算部分拆进多个调度步骤。"),
    ("Token budget", "Token 预算", "一次调度步可处理的 Token 工作量约束。"),
    ("Continuous batching", "连续批处理", "在迭代间动态组合请求，不要求整批同时开始/结束。"),
    ("Embedding", "嵌入", "Token ID 到模型向量表示的映射，并加入位置等信息。"),
    ("Attention", "注意力", "当前位置按模型结构读取历史表示的计算。"),
    ("FFN", "前馈网络", "Transformer Block 中逐位置的非线性变换部分。"),
    ("LM Head", "语言模型输出头", "隐藏状态映射到词表大小的 Logits。"),
    ("Logits", " logits/打分", "采样前的候选 Token 分数；不是最终文字。"),
    ("Sampling", "采样", "依据温度、Top-K/Top-P 等规则从分布选下一个 Token。"),
    ("EOS", "序列结束标记", "表示停止生成的特殊 Token；可被配置改变处理。"),
    ("SSE", "服务器发送事件", "HTTP 上以 text/event-stream 逐事件发送的响应形式。"),
    ("TTFT", "首 Token 时间", "Time To First Token；明确起点和可见终点后才能比较。"),
    ("TPOT / ITL", "后续 Token 时间/间隔", "Time Per Output Token / Inter-Token Latency；不是首 Token 指标。"),
    ("Throughput", "吞吐量", "单位时间处理量；需明确 Token/请求口径及输入输出构成。"),
    ("CUDA Graph", "CUDA 图", "把可捕获的 GPU 操作记录后回放；是否启用取决于引擎与配置。"),
    ("Autoregressive", "自回归", "新 Token 加入条件序列，继续预测后续 Token。"),
]

CHECKS = [
    ("Warmup 与真实 Prefill 分层，dummy 不返回用户", "源码支撑", [R("llamacpp", LC, "warmup_if"), R("llamacpp", LC, "warmup_clear")]),
    ("Warmup 默认开启及 --no-warmup 入口仅指此 llama.cpp 基线", "源码支撑", [R("llamacpp", "common/arg.cpp", "no_warmup_flag")]),
    ("Warmup 后清记忆、同步、重置性能与采样器", "源码支撑", [R("llamacpp", LC, "warmup_sync"), R("llamacpp", LC, "warmup_sampler_reset")]),
    ("vLLM dummy profile 用于显存画像，而非真实前缀缓存", "源码支撑", [R("vllm", VG, "profile_run"), R("vllm", VG, "available_memory")]),
    ("编译、Kernel Warmup、图准备不是无条件全启用", "未确认", [R("vllm", VG, "kernel_warmup")]),
    ("HTTP 路由和 SSE 媒体类型已定位", "源码支撑", [R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "chat_route"), R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "sse_media")]),
    ("Chat Template/Tokenize 属真实接入路径", "源码支撑", [R("vllm", "vllm/renderers/online_renderer.py", "preprocess_call"), R("vllm", "vllm/renderers/base.py", "token_ids")]),
    ("不同 Tokenizer 的 Token/字符映射不在本课具体测量", "未确认", [R("vllm", "vllm/renderers/base.py", "token_ids")]),
    ("Scheduler 不以内置两个独立阶段表达所有请求", "注释说明", [R("vllm", VS, "phase_note")]),
    ("单步 Token 预算有明确代码位置", "源码支撑", [R("vllm", VS, "token_budget")]),
    ("长 Prompt 可通过 num_new_tokens 受预算限制", "源码支撑", [R("vllm", VS, "num_new_tokens")]),
    ("全部前缀命中仍重算最后位置获得 Logits", "注释说明", [R("vllm", VK, "recompute_last")]),
    ("块对齐可能让重算范围扩大", "注释说明", [R("vllm", VK, "recompute_last")]),
    ("所有引擎都按块哈希复用 KV 不是通用结论", "推断", [T("vllm", VK, "get_computed_blocks")]),
    ("真实 Prefill 的进度由 num_computed_tokens 推进", "源码支撑", [R("vllm", VS, "computed_advance")]),
    ("nanoGPT 只用于模型数学参考", "源码支撑", [R("nanogpt", NM, "embedding"), R("nanogpt", NM, "blocks")]),
    ("推理时只将最后位置送入 LM Head（nanoGPT）", "源码支撑", [R("nanogpt", NM, "last_logits")]),
    ("nanoGPT 用 multinomial 采样并拼回 Token", "源码支撑", [R("nanogpt", NM, "sample"), R("nanogpt", NM, "append")]),
    ("nanoGPT generate 不代表现代引擎 KV 优化", "源码支撑", [R("nanogpt", NM, "forward_generate")]),
    ("vLLM 执行与采样是不同调用", "源码支撑", [R("vllm", VC, "execute_call"), R("vllm", VC, "sample_call")]),
    ("输出处理器做增量解码并检查停止字符串", "源码支撑", [R("vllm", "vllm/v1/engine/output_processor.py", "detokenize_call"), R("vllm", "vllm/v1/engine/output_processor.py", "stop_string")]),
    ("客户端断连有独立取消监听路径", "源码支撑", [R("vllm", "vllm/entrypoints/serve/utils/api_utils.py", "disconnect_wait")]),
    ("请求取消会进入 Scheduler.finish_requests", "源码支撑", [T("vllm", VS, "finish_requests")]),
    ("结束释放 KV 引用，而不是必然立即清缓存", "源码支撑", [T("vllm", VB, "free_blocks")]),
    ("GPU 在途写入时释放可能延迟", "注释说明", [R("vllm", VS, "delayed_free_comment")]),
    ("块引用共享时 touch 增加引用计数", "源码支撑", [T("vllm", VB, "touch")]),
    ("参数默认值都由脚本 AST/C++ 字段扫描", "源码支撑", []),
    ("vLLM 调度类字段默认主要方便测试", "注释说明", [R("vllm", "vllm/config/scheduler.py", "testing_default")]),
    ("max_model_len 与 block_size 的声明初值为 None", "源码支撑", [R("vllm", "vllm/config/model.py", "max_model_len_none"), R("vllm", "vllm/config/cache.py", "block_size_none")]),
    ("跨引擎 top_p 等默认值不可混用", "源码支撑", []),
    ("DEBUG_TIMINGS 默认未启用，空计时器分支生效", "源码支撑", [R("llamacpp", LS, "debug_commented"), R("llamacpp", LS, "empty_timer")]),
    ("KV 计算器是教学公式推导，不是实测", "推断", []),
    ("冷 Prefill 通常工作更多，但未宣称固定加速倍数", "推断", [R("vllm", VK, "recompute_last")]),
    ("TTFT 包含的不只是模型计算", "推断", [R("vllm", VS, "token_budget"), R("vllm", "vllm/entrypoints/openai/chat_completion/api_router.py", "sse_response")]),
    ("未进行特定模型/硬件的吞吐和显存实测", "未确认", []),
    ("三份源码提交均固定且来自 ~/git", "源码支撑", []),
]


def main():
    for p in F["parameters"]:
        spec = F["repos"][p["project"]]
        p["loc"] = f"{p['file']}:{p['line']}"
        p["url"] = f"{spec['url']}/blob/{spec['commit']}/{p['file']}#L{p['line']}"
    for s in F["structures"]:
        for p in s["fields"]:
            spec = F["repos"][p["project"]]
            p["loc"] = f"{p['file']}:{p['line']}"
            p["url"] = f"{spec['url']}/blob/{spec['commit']}/{p['file']}#L{p['line']}"
    data = {"meta": {"title": "一次请求的完整旅程", "subtitle": "从 Warmup、Prefill 到 Decode", "stepCount": len(STEPS), "moduleCount": len(MODULES), "anchorCount": sum(len(x) for x in S.values()), "fieldCount": sum(len(x["fields"]) for x in F["structures"]), "repos": F["repos"]},
        "steps": STEPS, "modules": MODULES, "parameters": F["parameters"], "constants": F["constants"], "structures": F["structures"], "conditionals": F["conditionals"],
        "glossary": [{"en": a, "zh": b, "text": c} for a, b, c in GLOSSARY], "checks": [{"claim": c, "confidence": k, "refs": r} for c, k, r in CHECKS]}
    for conditional in data["conditionals"]:
        for row in conditional["refs"]:
            spec = F["repos"][row["project"]]
            row["loc"] = f"{row['file']}:{row['line']}"
            row["url"] = f"{spec['url']}/blob/{spec['commit']}/{row['file']}#L{row['line']}"
    (ROOT / "assets/data.js").write_text("window.INFERENCE_COURSE = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (ROOT / "data/course.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"steps": len(STEPS), "modules": len(MODULES), "parameters": len(F["parameters"]), "fields": data["meta"]["fieldCount"], "glossary": len(GLOSSARY), "checks": len(CHECKS)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
