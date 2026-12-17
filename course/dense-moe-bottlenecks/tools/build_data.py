#!/usr/bin/env python3
"""将 scan.py 的事实装配成课程数据；正文不得手抄行号和字段默认值。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
A = F["anchors"]


def R(file, key):
    row = A[f"vllm:{file}"][key]
    spec = F["repos"]["vllm"]
    return {**row, "loc": f"{file}:{row['line']}", "url": f"{spec['url']}/blob/{spec['commit']}/{file}#L{row['line']}"}


def T(file, symbol):
    row = F["symbols"][f"vllm:{file}"][symbol]
    spec = F["repos"]["vllm"]
    return {"project": "vllm", "file": file, "line": row["line"], "loc": f"{file}:{symbol}", "url": f"{spec['url']}/blob/{spec['commit']}/{file}#L{row['line']}", "text": f"{symbol}（{row['kind']}）"}


def O(doc, quote):
    row = next(x for x in F["official"] if x["id"] == doc)
    return {"project": "nvidia", "file": row["title"], "line": 0, "loc": row["section"], "url": row["url"], "text": row["quotes"][quote], "kind": "官方文档"}


P = {
    "llama": "vllm/model_executor/models/llama.py",
    "mixtral": "vllm/model_executor/models/mixtral.py",
    "layer": "vllm/model_executor/layers/fused_moe/layer.py",
    "modular": "vllm/model_executor/layers/fused_moe/modular_kernel.py",
    "align": "vllm/model_executor/layers/fused_moe/moe_align_block_size.py",
    "fused": "vllm/model_executor/layers/fused_moe/fused_moe.py",
    "a2a": "vllm/model_executor/layers/fused_moe/prepare_finalize/alltoall_batched.py",
    "moecfg": "vllm/model_executor/layers/fused_moe/config.py",
    "parallel": "vllm/config/parallel.py",
    "eplb": "vllm/distributed/eplb/eplb_state.py",
    "policy": "vllm/distributed/eplb/policy/default.py",
    "perf": "vllm/v1/metrics/perf.py",
    "worker": "vllm/v1/worker/gpu_worker.py",
    "scheduler": "vllm/config/scheduler.py",
    "cache": "vllm/config/cache.py",
    "args": "vllm/engine/arg_utils.py",
    "loggers": "vllm/v1/metrics/loggers.py",
    "timing": "vllm/v1/worker/iteration_timing.py",
    "observability": "vllm/config/observability.py",
    "profiler": "vllm/config/profiler.py",
    "bench": "vllm/benchmarks/forward/profile.py",
    "routing": "vllm/model_executor/layers/fused_moe/router/routing_simulator_router.py",
    "capture": "vllm/model_executor/layers/fused_moe/routed_experts_capturer.py",
    "api": "vllm/entrypoints/openai/chat_completion/api_router.py",
}


def step(i, path, phase, title, actor, inp, process, out, analogy, refs, confidence="源码明确实现", quick=False, metric=""):
    return {"id": i, "path": path, "phase": phase, "title": title, "actor": actor, "input": inp, "process": process, "output": out, "analogy": analogy, "refs": refs, "confidence": confidence, "quick": quick, "metric": metric}


STEPS = [
    step(0, "both", "先定量", "同一个 GPU-Util，还不能讲出完整故事", "监控与请求画像", "采样窗口、Batch、输入/输出长度、并行拓扑", "先记录指标口径和 workload，再讨论瓶颈；不把 GPU-Util 直接翻译成 FLOPs 饱和度。", "可比较的服务指标与硬件观察窗口", "两只温度计都显示 36℃，不能据此判断两个人谁刚跑完步。", [O("nvml_util", "gpu"), O("dcgm_profiling", "bound_caveat")], "官方文档", True, "先问：这个百分比的分母、采样窗口和硬件计数器是什么？"),
    step(1, "both", "调度", "Batch 不是请求数：它是一次迭代的 Token 工作量", "Scheduler / EngineArgs", "等待请求、运行请求、Token 与序列预算", "调度器形成本轮工作；字段声明值经 CLI 与 EngineArgs 推导，最终值依硬件和场景。", "本轮 Token/序列清单", "餐厅一轮能做多少菜，既受工位数也受总食材处理量限制。", [R(P["scheduler"], "testing_default"), R(P["args"], "hardware_default"), R(P["args"], "seq_cap")], "源码明确实现", True, "Batch 增大可能提高矩阵规模，也可能增加排队；不能只看一个方向的收益。"),
    step(2, "both", "共享前端", "Attention 与 KV：Dense/MoE 并不是两份完全不同的模型", "Transformer Block / KV Cache", "Token hidden states、位置、历史 K/V", "Attention 为当前 Token 建立上下文表示；FFN 之前，KV 的布局和容量由模型结构及配置决定。", "送入 FFN 的 hidden states", "两位厨师都先读同一本笔记，差别发生在接下来的配菜方式。", [T(P["perf"], "ExecutionContext"), R(P["loggers"], "kv_metric")], "源码明确实现", True, "不要脱离 GQA/MHA/MLA、层数、KV dtype 与 TP 布局比较 KV 大小。"),
    step(3, "both", "分岔", "来到 FFN：共用一套权重，还是按 Token 选专家？", "LlamaMLP / MixtralMoE", "hidden states", "Dense 路径进入同一 MLP；MoE 路径先计算 Router Logits，再把 hidden states 与 Logits 交给专家执行器。", "Dense 或 MoE 的 FFN 分支", "所有人去同一个大厨房，或先由分诊台把每份订单派给不同专厨。", [T(P["llama"], "LlamaMLP"), T(P["mixtral"], "MixtralMoE"), R(P["modular"], "pipeline")], "源码明确实现", True),
    step(4, "dense", "Dense · 1", "Gate/Up：整批 Token 共用一组投影权重", "LlamaMLP.gate_up_proj", "[T, D] hidden states", "执行合并的 Gate/Up 线性投影，矩阵行数直接对应当前 Token 工作量。", "两组中间投影", "所有订单进入同一条标准化流水线，订单越多，单次流水线越有规模。", [R(P["llama"], "dense_gate_up")], "源码明确实现", True, "小 Batch 时矩阵可能太小；是否 compute-bound 仍需硬件计数器。"),
    step(5, "dense", "Dense · 2", "激活与 Down：没有按专家拆成更小的 Token 分组", "LlamaMLP.act_fn / down_proj", "Gate/Up 中间结果", "执行激活（可能与量化融合），再用 Down 投影回到 hidden size。", "[T, D] FFN 输出", "同一条流水线完成调味和装盘，不经过按菜系分拣。", [R(P["llama"], "dense_act"), R(P["llama"], "dense_down")], "源码明确实现", True),
    step(6, "dense", "Dense · 3", "统一输出：具体 TP 通信要回到实际 Linear 后端", "Dense FFN / 并行配置", "FFN 输出与并行布局", "Dense 路径恢复统一 Token 输出。若开启 TP，集合通信由具体投影实现与配置决定；本课不在 LlamaMLP.forward 里虚构一个 AllReduce 调用。", "后续 Transformer Block 的输入", "流水线结束后再看是否跨厨房汇总，不能凭“多卡”两个字指定某个函数。", [T(P["llama"], "LlamaMLP"), T(P["parallel"], "ParallelConfig")], "推断", False, "具体 AllReduce 调用点和耗时：未在本课固定源码范围内展开确认。"),
    step(7, "moe", "MoE · 1", "Router：每个 Token 得到一组专家打分", "MixtralMoE.gate", "[T, D] hidden states", "Gate 产生 [T, 专家数] 的 Router Logits；随后选择 Top-K 及权重的具体规则依模型/Router 实现。", "Router Logits 与后续 Top-K 输入", "分诊台给每位病人各科室的匹配分，不是随机抽一个科室。", [R(P["mixtral"], "router_logits"), T(P["routing"], "DistributionBasedRouting")], "源码明确实现", True, "课程实验的均匀/偏斜路由是教学模拟；不是线上模型真实 Logits。"),
    step(8, "moe", "MoE · 2", "Top-K：激活参数少于总参数，但路由项变成 T × K", "Router / RoutingStrategy", "Router Logits、Top-K 配置", "每个 Token 选择 K 个专家；后续工作量按 Token-Expert 路由项展开，而不是只按原始 Token 数。", "topk_ids 与 topk_weights", "一张订单可分给两位专厨，总订单没翻倍，但工序票据变成两份。", [R(P["perf"], "moe_flops"), T(P["routing"], "RoutingSimulator")], "源码明确实现", False, "总参数、激活参数、路由项数是三本不同的账。"),
    step(9, "moe", "MoE · 3", "Dispatch：只有具体后端才能决定通信长什么样", "Prepare/Finalize Backend", "hidden states、Top-K、专家放置", "EP 后端准备并发送激活及元数据。auto 会按部署条件解析；alltoall_batched 只是其中一种固定容量 all_to_all_single 实现。", "目标 Rank 可消费的专家输入", "分拣后的包裹走哪种运输线，要看实际选择的物流系统。", [R(P["parallel"], "auto_condition"), R(P["parallel"], "auto_fallback"), R(P["a2a"], "fixed_capacity"), R(P["a2a"], "prepare_a2a")], "源码明确实现", True, "不是所有 MoE 都有跨卡 All-to-All；单卡、TP-MoE、passthrough 与其他后端必须分开。"),
    step(10, "moe", "MoE · 4", "Permute 与块对齐：零碎专家工作量会被补齐", "moe_align_block_size", "topk_ids、block_size、专家映射", "按专家整理 Token，并把每个专家的工作量补齐到矩阵块大小的倍数；非本 Rank 专家块可被标记跳过。", "sorted_token_ids、expert_ids、Padding 边界", "每辆货车按固定箱格装货；只有两件货也可能占一个四格箱位。", [R(P["align"], "padding_doc"), R(P["align"], "padding_example"), R(P["align"], "max_padding"), R(P["align"], "align_op")], "源码明确实现", True, "Padding 比例可由教学模型计算，但真实耗时比例必须 Profile。"),
    step(11, "moe", "MoE · 5", "Grouped GEMM：每个矩阵块按 expert_ids 选权重", "Fused Experts / Triton Kernel", "排序后的 Token、专家权重、expert_ids", "专家 Kernel 对对应块执行两次专家 GEMM 与中间激活；不同专家的矩阵规模随路由分布变化。", "每个 Token-Expert 路由项的专家输出", "各专厨按自己的食谱做分给自己的订单，不再共用一张大流水线。", [R(P["fused"], "expert_weight_doc"), R(P["fused"], "expert_load"), T(P["fused"], "fused_experts_impl")], "源码明确实现", True, "FLOPs 变少不保证 Kernel、权重读取、通信和同步的总时间更短。"),
    step(12, "moe", "MoE · 6", "Combine：恢复原 Token 顺序并归约专家输出", "Finalize / TopKWeightAndReduce", "专家输出、Top-K 权重、路由元数据", "Finalize 执行输出返回、权重应用与归约；alltoall_batched 后端会对每个 Token 的跨 Rank 部分求和。", "[T, D] MoE 输出", "几位专厨的菜按原订单重新拼回一桌，而不是按厨师分别端给客户。", [R(P["modular"], "pipeline"), R(P["a2a"], "finalize_a2a"), R(P["a2a"], "combine_sum"), R(P["fused"], "moe_sum")], "源码明确实现", True),
    step(13, "moe", "MoE · 7", "最忙 Rank：平均负载可以掩盖一层里的空等", "EP Ranks / EPLB", "各专家与各 Rank 的 Token 负载", "EPLB 注释按每层最忙 Rank 跟踪 MoE 时间；不同层的热点不能先在时间上求平均再取最大。", "层间同步后的输出与负载统计", "每道菜必须等最慢的那位厨师；报告只看全厨房平均忙碌会漏掉排队。", [R(P["eplb"], "busiest_rank"), T(P["eplb"], "_rank_load_imbalance"), R(P["eplb"], "load_window")], "注释说明", True, "要按 Rank、按层看时间线；平均 GPU-Util 可能看起来并不差。"),
    step(14, "both", "回到服务", "FFN 只是请求的一环：吞吐和延迟必须分层看", "Engine / Metrics", "模型输出、调度与请求进度", "首个 Token、后续 Token、排队和每步 Token 数分别进入服务指标；不能用单个 Kernel 时间替代端到端体验。", "TTFT、ITL/TPOT、吞吐与队列观测", "总上菜时间还包括等位、配菜和传送，不只是厨师挥勺的几分钟。", [R(P["loggers"], "ttft_metric"), R(P["loggers"], "itl_metric"), R(P["loggers"], "queue_metric"), R(P["loggers"], "iteration_metric")], "源码明确实现", True),
    step(15, "both", "硬件取证", "把服务指标与 GPU Trace 对齐", "NVML / DCGM / Profiler", "SM、Tensor、DRAM 指标与 Kernel/通信时间线", "NVML/DCGM 是区间口径；Profiler 进一步回答哪个 Kernel、哪段空隙、哪个通信操作贡献时间。", "可以支撑或排除假设的证据组合", "先看全城交通热力，再看某一路口的行车记录仪。", [O("dcgm_profiling", "interval_caveat"), R(P["timing"], "timing_scope"), R(P["bench"], "torch_profile"), R(P["bench"], "nsys_doc")], "官方文档", True),
    step(16, "both", "容量账", "权重、Workspace、Graph 与 KV 分账，而不是只看激活参数", "v1 Worker / Memory Profiler", "显存预算、dummy profile、非 KV 占用与 CUDA Graph 估计", "vLLM 从请求预算中减去非 KV 画像和 Graph 估计来得到可用 KV；总参数权重可能挤压 KV 容量。", "KV 可用量估计与并发容量约束", "仓库先放机器和周转箱，剩余空间才能放订单档案。", [R(P["worker"], "profile_run"), R(P["worker"], "available_kv"), R(P["worker"], "non_kv"), R(P["worker"], "graph_kv")], "源码明确实现", False, "本课程容量计算器是简化分账；具体模型必须实测或使用真实配置画像。"),
    step(17, "both", "做结论", "瓶颈结论必须能被下一次实验推翻或确认", "工程师", "请求画像、Rank 负载、硬件指标、Trace、显存账", "形成假设 → 固定模型/硬件/版本/输入 → 改一个变量 → 对比服务与硬件指标。MoE 不天然更差，Dense 也不天然更稳。", "可复现的诊断结论，而非口号", "修车不是听一句“声音不对”就换发动机，而是按证据逐项排查。", [O("dcgm_profiling", "bound_caveat"), R(P["eplb"], "busiest_rank"), R(P["perf"], "perfect_balance")], "推断", True, "本页没有执行真实 GPU Benchmark；不给出 Dense/MoE 的固定加速比。"),
]


def claim(text, refs, confidence="源码明确实现"):
    return {"text": text, "refs": refs, "confidence": confidence}


MODULES = [
    {
        "id": "m1", "nav": "整体架构与并行角色", "title": "先分层：请求、模型、专家和设备不是一回事",
        "analogy": "一家餐厅有前台、总厨、专厨和分店。前台忙碌、总厨忙碌、某个专厨排队，是三种不同的问题。",
        "definition": "本课把系统拆成服务层、Transformer 执行层、MoE 路由/专家层和硬件观测层。图中的一条链路不承诺对应唯一进程或线程；实际 Rank 数由并行配置与启动方式决定。",
        "claims": [
            claim("Dense FFN 对当前 Token 使用同一组 MLP 权重；MoE 先经 Router，再进入专家执行器。", [T(P["llama"], "LlamaMLP"), R(P["mixtral"], "router_logits"), R(P["mixtral"], "experts_call")]),
            claim("MoE 内层并行配置独立描述 TP/DP/EP；开启 EP 时设备拥有完整本地专家集合，MoE 内部对应 tp_size=1。", [R(P["moecfg"], "ep_weight_layout"), R(P["moecfg"], "ep_tp_one"), R(P["moecfg"], "ep_size")]),
            claim("将架构框图当作固定进程/线程数量是教学外推；本课未在源码中确认一个适用于所有部署的进程模型。", [T(P["parallel"], "ParallelConfig")], "未确认"),
        ],
        "files": [T(P["worker"], "Worker"), T(P["modular"], "FusedMoEKernelModularImpl"), T(P["moecfg"], "FusedMoEParallelConfig")],
        "params": ["tensor_parallel_size", "data_parallel_size", "enable_expert_parallel"],
        "flow": "HTTP/请求 → Scheduler → Attention/KV → Dense FFN 或 Router+Experts → Sampler/输出；Profiler 横跨这些层。",
        "why": "职责与并行角色分开，才能避免把“某 Rank 等通信”误写成“所有 GPU 算力不够”。",
        "whyRefs": [T(P["moecfg"], "FusedMoEParallelConfig"), O("dcgm_profiling", "interval_caveat")],
        "pitfall": "误区：MoE 就等于 EP，EP 就等于每张卡都运行同一个专家。纠正：模型稀疏结构与并行布局是两个维度，本地专家集合由配置决定。",
        "pitfallRefs": [R(P["moecfg"], "ep_weight_layout"), R(P["parallel"], "backend_type")],
    },
    {
        "id": "m2", "nav": "主流程：Dense / MoE 双路径", "title": "从同一个 Batch，走到两种完全不同的 FFN 时间线",
        "analogy": "一条标准化流水线与多个专厨工作台，都能完成订单；但订单少、订单分布倾斜或运输慢时，浪费时间的位置不同。",
        "definition": "18 个教学步骤按当前分支动态显示。Dense 看见统一投影；MoE 看见 Router、Top-K、Dispatch、Permute、Grouped GEMM、Combine 与最忙 Rank。",
        "claims": [
            claim("vLLM 模块化 MoE 注释将链路写为 Router → Quantize-Dispatch → Permute-Experts-Unpermute → Combine。", [R(P["modular"], "pipeline"), R(P["modular"], "modular_goal")], "注释说明"),
            claim("Dense LlamaMLP.forward 直接执行 Gate/Up、激活与 Down 投影。", [R(P["llama"], "dense_gate_up"), R(P["llama"], "dense_act"), R(P["llama"], "dense_down")]),
            claim("MoE 的稀疏计算节省的是指定结构下的计算量；端到端快慢还需加入路由、通信、Padding、权重读取与同步，因此本课不给固定快慢结论。", [R(P["perf"], "moe_flops"), R(P["align"], "padding_doc"), R(P["a2a"], "prepare_a2a")], "推断"),
        ],
        "files": [T(P["modular"], "FusedMoEKernelModularImpl"), T(P["fused"], "fused_experts_impl"), T(P["llama"], "LlamaMLP")],
        "params": ["all2all_backend", "max_num_batched_tokens"],
        "flow": "播放器逐步显示输入 → 处理 → 输出；快速路径只减少教学步骤，不代表真实引擎切换到另一套算法。",
        "why": "模块化把通信 Prepare/Finalize 与专家 Kernel 分离，允许组合不同后端，避免每种通信×每种专家 Kernel 都写一份完整实现。",
        "whyRefs": [R(P["modular"], "modular_goal"), T(P["modular"], "FusedMoEKernelModularImpl")],
        "pitfall": "误区：MoE 的 FLOPs 少，所以小 Batch 也一定更快。纠正：小 Batch 还可能让专家分组更碎、Padding 更显眼；真实结论需要 Kernel 和通信 Trace。",
        "pitfallRefs": [R(P["align"], "padding_example"), O("dcgm_profiling", "bound_caveat")],
    },
    {
        "id": "m3", "nav": "配置、显存与 KV 存储", "title": "总参数权重与可用 KV，是一本必须分开的容量账",
        "analogy": "一间仓库里，机器本体、周转箱、临时操作台和档案柜都占地方。只计算当前用了多少工具，无法推出还能放多少档案。",
        "definition": "权重容量主要由总参数和实际布局决定；稀疏激活减少每 Token 参与计算的专家，不等于未激活权重凭空消失。KV 可用量还受激活、Workspace、Graph、通信 Buffer 与预算策略影响。",
        "claims": [
            claim("v1 Worker（gpu_worker.py）通过 dummy forward 画像，并用 requested_memory − non_kv_cache_memory − cudagraph_memory_estimate 计算可用 KV。", [R(P["worker"], "profile_run"), R(P["worker"], "available_kv"), R(P["worker"], "non_kv"), R(P["worker"], "graph_kv")]),
            claim("CacheConfig 字段 gpu_memory_utilization 声明为 None；未指定时按 Extensible KV sizing 路径解析为 1.0 或类默认常量。", [R(P["cache"], "memory_resolution_doc"), R(P["cache"], "resolved_extensible"), R(P["cache"], "resolved_default")]),
            claim("权重更大可能减少 KV 容量从而降低可驻留请求量，但具体少多少依赖模型结构、量化、并行与运行配置，本课不把经验数字当事实。", [R(P["worker"], "available_kv"), R(P["loggers"], "kv_metric")], "推断"),
        ],
        "files": [T(P["worker"], "Worker"), T(P["cache"], "CacheConfig"), T(P["modular"], "ExpertTokensMetadata")],
        "params": ["gpu_memory_utilization", "kv_cache_memory_bytes", "cache_dtype", "num_redundant_experts"],
        "flow": "模型加载/dummy profile → 统计非 KV 占用与 Graph 估计 → 求 KV 预算 → 由 KV 块容量约束请求调度。",
        "why": "先画像再分配 KV，可以把模型与执行期占用纳入同一预算，而不是只按剩余显存的瞬时读数猜测。",
        "whyRefs": [T(P["worker"], "determine_available_memory"), R(P["worker"], "profile_run")],
        "pitfall": "误区：每个 Token 只激活两个专家，所以显存只按两个专家计算。纠正：路由稀疏与权重驻留/分片是不同问题；冗余专家还会增加物理副本。",
        "pitfallRefs": [R(P["eplb"], "redundant_expert"), R(P["moecfg"], "ep_weight_layout")],
    },
    {
        "id": "m4", "nav": "对外协议与观测接口", "title": "用户看到 SSE，运维看到 Prometheus，开发者还需要 Trace",
        "analogy": "顾客收到逐道上菜，店长看每小时订单报表，厨师长则查看每道工序录像；三种视图解决三种问题。",
        "definition": "Chat Completions 请求经流式响应返回文本；服务指标描述请求阶段；OpenTelemetry 与 GPU Profiler 提供更细的调用和 Kernel 证据。它们不是可以互相替代的同一种数据。",
        "claims": [
            claim("Chat Completions 路由与 text/event-stream 媒体类型在 API 源码中明确出现。", [R(P["api"], "chat_route"), R(P["api"], "sse_response"), R(P["api"], "sse_media")]),
            claim("vLLM 暴露 TTFT、ITL、TPOT、Queue、Prefill、Decode 和 KV 使用等 Prometheus 指标。", [R(P["loggers"], "ttft_metric"), R(P["loggers"], "itl_metric"), R(P["loggers"], "tpot_metric"), R(P["loggers"], "queue_metric"), R(P["loggers"], "prefill_metric"), R(P["loggers"], "decode_metric")]),
            claim("详细 Trace 可能引入昂贵或阻塞操作；Profiler 的采集窗口需要单独控制。", [T(P["observability"], "ObservabilityConfig"), T(P["profiler"], "ProfilerConfig")], "注释说明"),
        ],
        "files": [T(P["api"], "create_chat_completion"), T(P["observability"], "ObservabilityConfig"), T(P["profiler"], "ProfilerConfig")],
        "params": ["otlp_traces_endpoint", "collect_detailed_traces", "kv_cache_metrics", "profiler", "delay_iterations", "max_iterations"],
        "flow": "JSON 请求 → 模型/引擎 → Token 输出 → SSE；并行地，请求指标进入 Prometheus，详细调用进入 Trace，GPU 活动进入 Profiler。",
        "why": "分层观测能防止用端到端延迟猜 Kernel，也防止用 Kernel 总时长解释所有排队与网络时间。",
        "whyRefs": [R(P["loggers"], "queue_metric"), O("dcgm_profiling", "interval_caveat")],
        "pitfall": "误区：打开 Metrics 就能看到每个专家 Kernel 的耗时。纠正：服务 Histogram 与 GPU Kernel Trace 的粒度不同。",
        "pitfallRefs": [R(P["bench"], "perfetto_doc"), R(P["loggers"], "iteration_metric")],
    },
    {
        "id": "m5", "nav": "底层执行引擎", "title": "真正改变小 Batch 行为的，是矩阵形状与专家工作分配",
        "analogy": "大流水线一次处理一百份订单容易形成规模；十个专厨各收到一两份订单时，准备和装箱工作占比可能更突出。",
        "definition": "Dense GEMM 的 M 维直接对应整批 Token；MoE 先展开 T×K 路由项，再按专家分组、排序与块对齐，专家 Kernel 用 expert_ids 选择对应权重。",
        "claims": [
            claim("moe_align_block_size 为每个专家 Padding 到 block_size 的倍数，并输出 sorted_token_ids、expert_ids 与 Padding 边界。", [R(P["align"], "padding_doc"), T(P["align"], "moe_align_block_size")]),
            claim("Triton MoE Kernel 从 expert_ids_ptr 读取当前块的专家编号，再选择对应专家矩阵。", [R(P["fused"], "expert_weight_doc"), R(P["fused"], "expert_load")]),
            claim("小 Batch 下专家填不满是合理机制推断，但具体吞吐损失百分比未在本课源码或实机 Benchmark 中确认。", [R(P["align"], "padding_example"), T(P["fused"], "fused_experts_impl")], "未确认"),
        ],
        "files": [T(P["align"], "moe_align_block_size"), T(P["fused"], "fused_experts_impl"), T(P["modular"], "ExpertTokensMetadata")],
        "params": ["max_num_batched_tokens", "all2all_backend"],
        "flow": "T 个 Token → Top-K 后 T×K 路由项 → 每专家计数 → 块对齐 → 按 expert_ids 执行两组专家 GEMM → 归约。",
        "why": "排序与对齐让同一矩阵块使用同一专家权重，并满足块矩阵计算的尺寸要求；这同时引入了需要量化的 Padding 成本。",
        "whyRefs": [R(P["align"], "padding_doc"), R(P["fused"], "expert_weight_doc")],
        "pitfall": "误区：Padding 行就是额外真实 Token，会改变模型输出。纠正：文档明确这些是非存在的占位，后续矩阵计算应忽略或安全丢弃。",
        "pitfallRefs": [R(P["align"], "padding_example"), T(P["modular"], "FusedMoEActivationFormat")],
    },
    {
        "id": "m6", "nav": "高性能路径与加速技术", "title": "优化不是一句“融合”：要说清省了哪一步、付出什么",
        "analogy": "合单能减少重复跑腿，标准箱能提高装卸效率，增设热门窗口能减少排队；每种优化都有适用场景和额外成本。",
        "definition": "本课关注四类机制：融合专家 GEMM、模块化 Dispatch/Combine、Workspace 复用、EPLB 热点复制与重打包。它们分别优化计算、组合扩展、临时显存和负载倾斜。",
        "claims": [
            claim("fused_experts_impl 组织专家中间 Cache、两次专家计算和最终 moe_sum，而不是为每个 Token 单独运行一个完整 Python 专家模型。", [T(P["fused"], "fused_experts_impl"), R(P["fused"], "moe_sum")]),
            claim("模块化注释说明 Workspace13 可在单 Chunk 输出中复用；具体 Shape 由专家实现提供。", [R(P["modular"], "workspace_reuse"), T(P["modular"], "FusedMoEKernelModularImpl")], "注释说明"),
            claim("EPLB 用滑动窗口记录专家负载，物理专家可映射到逻辑专家并形成冗余副本；其收益需要扣除复制与迁移成本。", [R(P["eplb"], "load_window"), R(P["eplb"], "redundant_expert"), T(P["policy"], "replicate_experts"), T(P["policy"], "balanced_packing")]),
        ],
        "files": [T(P["fused"], "fused_experts_impl"), T(P["policy"], "preserve_intragpu_slots"), T(P["modular"], "FusedMoEKernelModularImpl")],
        "params": ["enable_eplb", "window_size", "step_interval", "num_redundant_experts", "use_async"],
        "flow": "观测路由负载 → 选择热点逻辑专家 → 复制物理专家 → 平衡打包到 Rank → 保留可保留槽位 → 提交新映射。",
        "why": "把热点专家复制并重新打包，目标是降低每层最忙 Rank 的负载，而不是提高所有专家的平均 FLOPs。",
        "whyRefs": [R(P["eplb"], "busiest_rank"), T(P["policy"], "balanced_packing")],
        "pitfall": "误区：EPLB 是免费开启的胜率按钮。纠正：它需要额外统计、通信、权重副本和重排；日志均衡度本身也有通信开销。",
        "pitfallRefs": [T(P["parallel"], "EPLBConfig"), R(P["eplb"], "redundant_expert")],
    },
    {
        "id": "m7", "nav": "QoS、限流与调度", "title": "GPU 没跑满，也可能是请求没被组织成足够大的工作",
        "analogy": "厨房产能不仅取决于灶台，还取决于客人是否到齐、每轮能接多少订单、长订单是否挡住别人。",
        "definition": "max_num_batched_tokens 与 max_num_seqs 约束单迭代工作；实际默认由 EngineArgs 按硬件、使用场景、Batched DP、吞吐模式和模型长度继续推导。",
        "claims": [
            claim("SchedulerConfig 注释明确：2048/128 这类字段默认主要便于测试，真实使用应由 EngineArgs.create_engine_config 设置。", [R(P["scheduler"], "testing_default")], "注释说明"),
            claim("EngineArgs 针对硬件能力选择不同默认，并处理 Batched DP MoE、吞吐模式与 max_model_len 等条件。", [R(P["args"], "hardware_default"), R(P["args"], "large_gpu"), R(P["args"], "dp_default"), R(P["args"], "throughput_mode"), R(P["args"], "model_len_cap")]),
            claim("增大批量不保证 TTFT 与 TPOT 同时改善；调度、排队和每步 Token 数应与服务指标联合分析。", [R(P["loggers"], "queue_metric"), R(P["loggers"], "ttft_metric"), R(P["loggers"], "iteration_metric")], "推断"),
        ],
        "files": [T(P["args"], "EngineArgs"), T(P["scheduler"], "SchedulerConfig"), T(P["perf"], "ExecutionContext")],
        "params": ["max_num_batched_tokens", "max_num_seqs"],
        "flow": "CLI None → 硬件/场景默认 → Batched DP/性能模式修正 → 模型长度与多模态约束 → max_num_seqs ≤ max_num_batched_tokens。",
        "why": "运行时推导让不同显存和计算能力的设备采用不同工作规模，避免把单一常量当成通用最佳配置。",
        "whyRefs": [R(P["args"], "hardware_default"), R(P["args"], "seq_cap")],
        "pitfall": "误区：max_num_seqs 就是系统允许的全部并发连接数，max_num_batched_tokens 就是最大上下文。纠正：它们是迭代调度预算入口。",
        "pitfallRefs": [T(P["scheduler"], "SchedulerConfig"), R(P["scheduler"], "budget_relation")],
    },
    {
        "id": "m8", "nav": "CLI 与运维入口", "title": "运维不是盯一个百分比，而是维护一张证据矩阵",
        "analogy": "飞机驾驶舱不会只用“发动机有声音”判断状态；推理服务也需要把负载、容量、延迟、硬件和通信放在同一张表里。",
        "definition": "参数手册筛选影响大、常调、易误解三类字段。指标按服务层、设备层、Kernel/通信层组织，且每条结论标清是源码、注释、官方文档、推断还是未确认。",
        "claims": [
            claim("NVML gpu 是采样期有一个或多个 Kernel 执行的时间百分比；memory 也是活动/时间口径，不是直接的字节带宽。", [O("nvml_util", "gpu"), O("nvml_util", "memory"), O("nvml_util", "sample_period")], "官方文档"),
            claim("DCGM SM Activity 中等待内存的 Warp 也算 active；高 Tensor/DRAM 指标仍需与其他指标和吞吐关联。", [O("dcgm_profiling", "sm_activity"), O("dcgm_profiling", "active_caveat"), O("dcgm_profiling", "tensor_activity"), O("dcgm_profiling", "dram_activity"), O("dcgm_profiling", "bound_caveat")], "官方文档"),
            claim("IterationTimer 的 CUDA Event 区间包括 forward、sampling、speculative drafting 和 host submission gaps，可帮助观察主机提交空隙。", [R(P["timing"], "cuda_events"), R(P["timing"], "timing_scope")], "注释说明"),
        ],
        "files": [T(P["observability"], "ObservabilityConfig"), T(P["timing"], "IterationTimer"), T(P["loggers"], "PrometheusStatLogger")],
        "params": ["enable_mfu_metrics", "enable_logging_iteration_details", "torch_profiler_record_shapes", "torch_profiler_with_flops"],
        "flow": "先固定 workload → 看 TTFT/ITL/Queue/KV → 看每 Rank SM/Tensor/DRAM/通信 → 用 Trace 定位 Kernel 与空隙 → 回到服务指标验证改动。",
        "why": "同一利用率数字可能来自不同时间分布与资源占用，多指标交叉才能避免“数字相同，瓶颈也相同”的误判。",
        "whyRefs": [O("dcgm_profiling", "bound_caveat"), R(P["timing"], "timing_scope")],
        "pitfall": "误区：GPU-Util 100% 就是 Tensor Core 100%，低于 100% 就不是 compute-bound。两种推断都超出该指标定义。",
        "pitfallRefs": [O("nvml_util", "gpu"), O("dcgm_profiling", "tensor_activity"), O("dcgm_profiling", "bound_caveat")],
    },
    {
        "id": "m9", "nav": "构建、测试与调试", "title": "先让事实可复现，再让性能结论可复现",
        "analogy": "实验报告既要记录器材型号和步骤，也要区分测量值与推算值；否则换一个环境就无法复核。",
        "definition": "扫描器固定 vLLM commit，AST/正则提取符号、行号、字段和默认值，并抓取 NVIDIA 官方定义。构建检查源码锚点、引用 URL、双路径步骤、参数表和 JavaScript 语法。",
        "claims": [
            claim("vllm bench forward 的 Profiling 工具可用 torch.profiler 写 Perfetto Trace 与每 Forward Kernel Summary，并提供 Nsight Systems 捕获入口。", [R(P["bench"], "profiler_doc"), R(P["bench"], "perfetto_doc"), R(P["bench"], "nsys_doc"), R(P["bench"], "torch_profile")], "注释说明"),
            claim("RoutingSimulator 支持 uniform 与 normal 等路由分布；RoutedExpertsCapturer 在前向中捕获 Top-K 专家 ID，可用于真实路由分析。", [R(P["routing"], "distributions"), T(P["routing"], "RoutingSimulator"), R(P["capture"], "capture_hook"), R(P["capture"], "capture_method")]),
            claim("本课程没有运行 GPU Benchmark，也没有验证特定模型在特定硬件上的吞吐、显存和固定加速比。", [R(P["perf"], "perfect_balance"), O("dcgm_profiling", "bound_caveat")], "未确认"),
        ],
        "files": [T(P["bench"], "profile_graph"), T(P["routing"], "RoutingSimulator"), T(P["capture"], "RoutedExpertsCapturer")],
        "params": ["profiler", "torch_profiler_dir", "delay_iterations", "max_iterations", "active_iterations"],
        "flow": "scan.py → facts.json → build_data.py → course.json/assets/data.js → check_course.py → Hexo generate → 线上页面核验。",
        "why": "把事实扫描与性能测量分开，能防止文档中的公式被误当实测，也能在源码变化时尽早暴露过期引用。",
        "whyRefs": [R(P["perf"], "perfect_balance"), R(P["bench"], "perfetto_doc")],
        "pitfall": "误区：教学模拟器出现的偏斜与 Padding 数字就是 vLLM 在某个模型上的实测。纠正：模拟只演示公式和趋势，真实路由需捕获，真实耗时需 Profiling。",
        "pitfallRefs": [T(P["routing"], "RoutingSimulator"), R(P["capture"], "capture_method"), R(P["bench"], "torch_profile")],
    },
]

GLOSSARY = [
    ("Dense FFN", "稠密前馈网络", "当前 Token 都使用同一组 FFN 权重；本课以 LlamaMLP 为源码对照。"),
    ("MoE", "混合专家", "Mixture of Experts；Router 为 Token 选择部分专家，而非必然执行全部专家。"),
    ("GPU Utilization", "GPU 利用率", "必须说明工具与口径；NVML 常见 gpu 字段主要是有 Kernel 执行的时间比例。"),
    ("Compute-bound", "计算受限", "数学运算资源是主要限制的判断，需要计算管线和时间证据，不能只看 GPU-Util。"),
    ("Memory-bound", "显存/内存受限", "数据搬运或带宽是主要限制；需结合 DRAM、Cache、读写量和 Trace。"),
    ("Latency-bound", "延迟受限", "工作量太小、依赖、启动、同步或通信延迟无法被隐藏。"),
    ("SM", "流式多处理器", "Streaming Multiprocessor；SM Activity 仍不等于数学单元满吞吐。"),
    ("Tensor Core", "张量核心", "执行矩阵/张量指令的硬件单元；应看 Tensor Activity 等专门指标。"),
    ("FLOPs", "浮点运算次数", "静态计算量口径；不等于实际达到的 FLOP/s，也不含全部系统开销。"),
    ("MFU", "模型 FLOPs 利用率", "Model FLOPs Utilization；模型 FLOPs 与理论能力比较的一类指标。"),
    ("Arithmetic Intensity", "算术强度", "计算量与数据搬运量的比值；必须明确 Bytes 的统计边界。"),
    ("Batch", "批次", "服务语境需区分请求数、序列数与一次迭代的 Token 工作量。"),
    ("Concurrency", "并发", "同时进行请求的规模；受调度、KV、显存与服务目标共同约束。"),
    ("Prefill", "预填充", "处理 Prompt 未计算部分并建立 KV 的阶段，通常更影响 TTFT。"),
    ("Decode", "解码", "自回归逐 Token 生成；后续速度常看 ITL/TPOT。"),
    ("KV Cache", "键值缓存", "Attention 历史 K/V 状态；大小依模型结构与并行/数据类型。"),
    ("Router", "路由器", "根据 hidden states 产生专家打分并执行模型特定路由规则。"),
    ("Router Logits", "路由打分", "每个 Token 对各专家的未归一化分数，不等于最终选择结果。"),
    ("Top-K", "每 Token 选 K 个专家", "Top-K 路由会产生 T×K 个 Token-Expert 路由项。"),
    ("Total Parameters", "总参数量", "模型所有参数的规模口径，与每 Token 激活参数不同。"),
    ("Activated Parameters", "激活参数量", "每 Token 实际参与指定前向计算的参数量口径，不等于权重驻留量。"),
    ("Logical Expert", "逻辑专家", "模型逻辑结构中的专家；可有一个或多个物理副本。"),
    ("Physical Expert", "物理专家", "在具体设备上实例化的逻辑专家副本。"),
    ("Redundant Expert", "冗余专家", "为负载均衡增加的物理专家副本，会占额外权重空间。"),
    ("Local Expert", "本地专家", "当前 Rank 上持有并负责计算的物理专家。"),
    ("Permute", "重排", "按专家整理 Token/路由项，使专家计算能按块执行。"),
    ("Padding", "补齐", "把专家工作量补齐到块大小等边界；占位不是新真实 Token。"),
    ("Dispatch", "分发", "将激活和路由元数据准备并送到拥有目标专家的执行位置。"),
    ("Combine", "合并", "将专家输出按 Token 与权重归约并恢复原顺序。"),
    ("All-to-All", "全到全集合通信", "各 Rank 向其他 Rank 交换数据的一类集合通信；具体后端不一定直接调用同名原语。"),
    ("AllGather / ReduceScatter", "全收集 / 归约分散", "某些 EP 后端用这两种集合操作组合实现 Dispatch/Combine。"),
    ("TP", "张量并行", "Tensor Parallelism；切分矩阵等张量计算，具体通信由层实现决定。"),
    ("EP", "专家并行", "Expert Parallelism；将专家分布到不同 Rank，并处理 Token 路由。"),
    ("DP", "数据并行", "Data Parallelism；不同请求/数据分片在多个副本或组上处理。"),
    ("Rank", "并行秩", "集合通信/并行组中的一个参与者；可按 TP/DP/EP 组分别理解。"),
    ("AllReduce", "全归约", "将各 Rank 值归约并分发结果的集合操作；本课未把它塞进每个 Dense FFN。"),
    ("EPLB", "专家并行负载均衡", "Expert Parallelism Load Balancing；统计负载并复制/重排专家。"),
    ("Grouped GEMM", "分组矩阵乘", "多个工作块可使用不同专家权重的矩阵计算组织方式。"),
    ("Workspace", "临时工作区", "专家 GEMM、激活、通信等使用的临时缓冲区，需要进入显存账。"),
    ("CUDA Graph", "CUDA 图", "记录后可回放的一组 GPU 操作；捕获和执行也会涉及显存与形状约束。"),
    ("TTFT", "首 Token 时间", "Time To First Token；包含哪些服务阶段必须看指标定义。"),
    ("ITL", "Token 间延迟", "Inter-Token Latency；相邻输出 Token 的时间间隔。"),
    ("TPOT", "每输出 Token 时间", "Time Per Output Token；与 ITL 相关但统计口径可能不同。"),
    ("Throughput", "吞吐量", "单位时间处理量，必须注明输入/输出 Token 或请求口径。"),
    ("Profiling", "性能剖析", "采集时间线、硬件计数器或 Kernel 统计以验证瓶颈假设。"),
]

CHECKS = [
    ("GPU-Util 低于 100% 不能直接证明不是 compute-bound", "官方文档", [O("nvml_util", "gpu"), O("dcgm_profiling", "bound_caveat")]),
    ("GPU-Util 达到 100% 也不能证明 Tensor Core 已打满", "官方文档", [O("nvml_util", "gpu"), O("dcgm_profiling", "tensor_activity")]),
    ("NVML memory 百分比不是直接的字节带宽", "官方文档", [O("nvml_util", "memory")]),
    ("SM Active 中等待内存的 Warp 也算 active", "官方文档", [O("dcgm_profiling", "active_caveat")]),
    ("Dense LlamaMLP 使用统一 Gate/Up、激活和 Down 路径", "源码支撑", [R(P["llama"], "dense_gate_up"), R(P["llama"], "dense_down")]),
    ("MoE Router Logits 与专家执行器入口已定位", "源码支撑", [R(P["mixtral"], "router_logits"), R(P["mixtral"], "experts_call")]),
    ("模块化 MoE 主链路由源码注释明确给出", "注释说明", [R(P["modular"], "pipeline")]),
    ("MoE 稀疏激活减少 FLOPs 不等于必然降低端到端延迟", "推断", [R(P["perf"], "moe_flops"), R(P["a2a"], "prepare_a2a")]),
    ("所有 MoE 都执行两次字面 All-to-All 是错误推广", "源码支撑", [R(P["parallel"], "auto_fallback"), T(P["moecfg"], "FusedMoEParallelConfig")]),
    ("alltoall_batched 后端确实使用 all_to_all_single", "源码支撑", [R(P["a2a"], "prepare_a2a"), R(P["a2a"], "finalize_a2a")]),
    ("auto 在多数不满足特定 NVLink 条件下回退 AG/RS", "源码支撑", [R(P["parallel"], "auto_condition"), R(P["parallel"], "auto_fallback")]),
    ("单机单卡 MoE 不会仅因模型类型自动产生跨卡 EP", "源码支撑", [T(P["moecfg"], "FusedMoEParallelConfig"), R(P["moecfg"], "all2all_gate")]),
    ("EP 开启时 MoE 内部 tp_size=1 且每设备持有本地专家", "源码支撑", [R(P["moecfg"], "ep_tp_one"), R(P["moecfg"], "ep_weight_layout")]),
    ("专家 Token 按块大小补齐有直接源码依据", "源码支撑", [R(P["align"], "padding_doc"), R(P["align"], "max_padding")]),
    ("小 Batch 的 Padding 比例可在教学模型中计算", "推断", [R(P["align"], "padding_example")]),
    ("Padding 对真实 Kernel 时间的固定影响百分比未确认", "未确认", [R(P["align"], "padding_doc")]),
    ("expert_ids 决定矩阵块使用哪个专家权重", "注释说明", [R(P["fused"], "expert_weight_doc")]),
    ("专家计算包含两次 GEMM、激活和归约", "源码支撑", [T(P["fused"], "fused_experts_impl"), R(P["fused"], "moe_sum")]),
    ("每层 MoE 更接近受最忙 Rank 限制", "注释说明", [R(P["eplb"], "busiest_rank")]),
    ("平均 GPU 利用率可能掩盖 Rank 间不均衡", "推断", [R(P["eplb"], "busiest_rank"), O("dcgm_profiling", "interval_caveat")]),
    ("EPLB 逻辑/物理/冗余专家概念有源码术语定义", "注释说明", [R(P["eplb"], "logical_expert"), R(P["eplb"], "redundant_expert")]),
    ("EPLB 复制热点并平衡打包不是无成本优化", "推断", [T(P["policy"], "replicate_experts"), T(P["policy"], "balanced_packing"), R(P["eplb"], "redundant_expert")]),
    ("Dense FFN FLOPs 公式来自 vLLM perf.py", "源码支撑", [R(P["perf"], "dense_flops")]),
    ("MoE Routed/Shared FFN FLOPs 分开计算", "源码支撑", [R(P["perf"], "moe_flops"), R(P["perf"], "shared_flops")]),
    ("MoE 权重读取模型使用激活专家并集的简化估计", "源码支撑", [R(P["perf"], "activated_experts")]),
    ("该权重读取模型明确假设完美负载均衡", "注释说明", [R(P["perf"], "perfect_balance")]),
    ("浏览器 FLOPs/Bytes 实验不是实测 Benchmark", "推断", [R(P["perf"], "perfect_balance")]),
    ("总参数大可能挤压 KV 容量，但具体数量未实测", "推断", [R(P["worker"], "available_kv")]),
    ("KV 可用量扣除非 KV 画像与 CUDA Graph 估计", "源码支撑", [R(P["worker"], "available_kv"), R(P["worker"], "graph_kv")]),
    ("gpu_memory_utilization 字段声明 None 后再解析", "源码支撑", [R(P["cache"], "resolved_extensible"), R(P["cache"], "resolved_default")]),
    ("2048/128 不是所有服务的无条件运行时默认", "注释说明", [R(P["scheduler"], "testing_default"), R(P["args"], "hardware_default")]),
    ("EngineArgs 还会处理 Batched DP、吞吐模式与模型长度", "源码支撑", [R(P["args"], "dp_default"), R(P["args"], "throughput_mode"), R(P["args"], "model_len_cap")]),
    ("TTFT/ITL/TPOT/Queue/Prefill/Decode 指标名称已定位", "源码支撑", [R(P["loggers"], "ttft_metric"), R(P["loggers"], "itl_metric"), R(P["loggers"], "tpot_metric"), R(P["loggers"], "queue_metric")]),
    ("IterationTimer 区间包括 host submission gaps", "注释说明", [R(P["timing"], "timing_scope")]),
    ("Torch Profiler/Perfetto/Kernel Summary/Nsight 入口有源码依据", "注释说明", [R(P["bench"], "profiler_doc"), R(P["bench"], "perfetto_doc"), R(P["bench"], "nsys_doc")]),
    ("路由模拟支持 uniform/normal，不代表真实模型路由", "源码支撑", [R(P["routing"], "distributions")]),
    ("真实 Top-K 专家 ID 可由 Capturer 在前向捕获", "源码支撑", [R(P["capture"], "capture_hook"), R(P["capture"], "capture_method")]),
    ("TYPE_CHECKING 是 Python 条件而非 C 宏，运行时不执行 pass 分支", "源码支撑", [R(P["modular"], "type_checking")]),
    ("具体模型质量、284B/552B、M5 Ultra 与 150GB+ 未在本课确认", "未确认", []),
    ("特定 Dense/MoE 的吞吐、延迟和固定加速比未在本课实测", "未确认", [O("dcgm_profiling", "bound_caveat")]),
]


def main():
    for p in F["parameters"]:
        spec = F["repos"][p["project"]]
        p["loc"] = f"{p['file']}:{p['line']}"
        p["url"] = f"{spec['url']}/blob/{spec['commit']}/{p['file']}#L{p['line']}"
    for s in F["structures"]:
        spec = F["repos"][s["project"]]
        s["line"] = F["symbols"][f"{s['project']}:{s['file']}"][s["name"]]["line"]
        s["loc"] = f"{s['file']}:{s['name']}"
        s["url"] = f"{spec['url']}/blob/{spec['commit']}/{s['file']}#L{s['line']}"
        for p in s["fields"]:
            p["loc"] = f"{p['file']}:{p['line']}"
            p["url"] = f"{spec['url']}/blob/{spec['commit']}/{p['file']}#L{p['line']}"
    for c in F["conditionals"]:
        for row in c["refs"]:
            spec = F["repos"][row["project"]]
            row["loc"] = f"{row['file']}:{row['line']}"
            row["url"] = f"{spec['url']}/blob/{spec['commit']}/{row['file']}#L{row['line']}"
    for c in F["constants"]:
        spec = F["repos"][c["project"]]
        c["loc"] = f"{c['file']}:{c['line']}"
        c["url"] = f"{spec['url']}/blob/{spec['commit']}/{c['file']}#L{c['line']}"

    data = {
        "meta": {
            "title": "GPU 没到 100%：Dense 与 MoE 的推理瓶颈并不一样",
            "shortTitle": "Dense vs MoE 全景课",
            "subtitle": "指标怎么读 · Token 怎么走 · 瓶颈怎么定位 · 显存怎么算",
            "stepCount": len(STEPS), "moduleCount": len(MODULES),
            "anchorCount": sum(len(x) for x in A.values()),
            "fieldCount": sum(len(x["fields"]) for x in F["structures"]),
            "repos": F["repos"], "official": F["official"],
        },
        "steps": STEPS, "modules": MODULES, "parameters": F["parameters"],
        "constants": F["constants"], "structures": F["structures"],
        "conditionals": F["conditionals"],
        "glossary": [{"en": a, "zh": b, "text": c} for a, b, c in GLOSSARY],
        "checks": [{"claim": c, "confidence": k, "refs": r} for c, k, r in CHECKS],
    }
    (ROOT / "assets/data.js").write_text("window.DENSE_MOE_COURSE = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (ROOT / "data/course.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"steps": len(STEPS), "modules": len(MODULES), "parameters": len(F["parameters"]), "fields": data["meta"]["fieldCount"], "glossary": len(GLOSSARY), "checks": len(CHECKS), "official": len(F["official"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
