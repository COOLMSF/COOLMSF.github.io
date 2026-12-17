#!/usr/bin/env python3
"""固定提交扫描 Dense/MoE 课程事实。

行号、字段声明值、结构体字段、条件分支和 NVIDIA 官方引文均由此脚本生成。
网页与 build_data.py 不得手抄这些结构性事实。
"""
import ast
import json
import re
import subprocess
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = Path.home() / "git"
REPOS = {
    "vllm": {
        "dir": "vllm",
        "commit": "f07ca06331e194be6b7ef56504f38a0f258535ee",
        "url": "https://github.com/vllm-project/vllm",
    }
}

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

ANCHORS = {
    P["layer"]: {},
    P["policy"]: {},
    P["llama"]: {
        "dense_gate_up": r"^        x, _ = self\.gate_up_proj\(x\)$",
        "dense_act": r"^        x = maybe_fused_act_quant\(self\.act_fn, x, self\.down_proj\)$",
        "dense_down": r"^        x, _ = self\.down_proj\(x\)$",
    },
    P["mixtral"]: {
        "router_logits": r"^        router_logits, _ = self\.gate\(hidden_states\)$",
        "experts_call": r"^        final_hidden_states = self\.experts\(hidden_states, router_logits\)$",
    },
    P["modular"]: {
        "pipeline": r"^# \[Router\].*\[Combine\]$",
        "modular_goal": r"^# The goal is to be able to utilize different communication mechanisms with$",
        "type_checking": r"^if TYPE_CHECKING:$",
        "workspace_reuse": r"^        # Reuse workspace13 for the output since there is only one chunk\.$",
        "empty_rank": r"M_full == 0",
    },
    P["align"]: {
        "padding_doc": r"^    This function pads the number of tokens that each expert needs to process$",
        "padding_example": r"^    - As block_size is 4, we pad 1 token for each expert\.$",
        "max_padding": r"^    max_num_tokens_padded = topk_ids\.numel\(\) \+ num_experts \* \(block_size - 1\)$",
        "align_op": r"^    ops\.moe_align_block_size\($",
    },
    P["fused"]: {
        "expert_weight_doc": r"block\. It determines which expert matrix from B should be used for",
        "expert_load": r"^    off_experts = tl\.load\(expert_ids_ptr \+ pid_m\)\.to\(tl\.int64\)$",
        "moe_sum": r"ops\.moe_sum\(",
    },
    P["a2a"]: {
        "fixed_capacity": r"over fixed-capacity all_to_all_single collectives",
        "prepare_a2a": r"^        recv_x = comm\.all_to_all_single\(",
        "finalize_a2a": r"^        send_out = comm\.all_to_all_single\(",
        "combine_sum": r"^        # Sum each token's per-rank partials\.$",
    },
    P["moecfg"]: {
        "all2all_gate": r"^        return self\.use_ep and \($",
        "ep_weight_layout": r"^        # In EP, each device owns a set of experts fully\. There is no tensor$",
        "ep_tp_one": r"^            tp_size=1,$",
        "ep_size": r"^        ep_size = tp_size$",
    },
    P["parallel"]: {
        "auto_condition": r"^        if not _prefers_one_sided_all2all\(config\):$",
        "auto_fallback": r"^            return \"allgather_reducescatter\"$",
        "backend_type": r"^All2AllBackend = Literal\[$",
    },
    P["eplb"]: {
        "logical_expert": r"^- \*\*Logical Expert\*\*:",
        "redundant_expert": r"^- \*\*Redundant Expert\*\*:",
        "busiest_rank": r"^    Each MoE layer waits for its busiest rank,",
        "load_window": r"^    A sliding window of expert load\.$",
    },
    P["perf"]: {
        "dense_flops": r"^            flops\[\"dense_ffn\"\] = 2 \* D \* 3 \* DI \* T \* Ld$",
        "moe_flops": r"^            flops\[\"routed_ffn\"\] = 2 \* D \* 3 \* MI \* num_activated_tokens \* Lm$",
        "shared_flops": r"^            flops\[\"shared_ffn\"\] = 2 \* D \* 3 \* MI \* S \* T \* Lm$",
        "perfect_balance": r"^                # FIXME: Assume perfect load balancing for now\.$",
        "activated_experts": r"^                num_activated_experts = min\(num_activated_tokens, num_experts\)$",
    },
    P["worker"]: {
        "profile_run": r"^            self\.model_runner\.profile_run\(randomize_inputs=self\.randomize_dummy_inputs\)$",
        "cudagraph_zero": r"^        cudagraph_memory_estimate = 0$",
        "available_kv": r"^        self\.available_kv_cache_memory_bytes = \($",
        "non_kv": r"^            - profile_result\.non_kv_cache_memory$",
        "graph_kv": r"^            - cudagraph_memory_estimate$",
    },
    P["scheduler"]: {
        "testing_default": r"^    The default value here is mainly for convenience when testing\.$",
        "budget_relation": r"^        if self\.max_num_batched_tokens < self\.max_num_seqs:$",
    },
    P["cache"]: {
        "memory_resolution_doc": r"^    If unspecified, 1\.0 with the extensible KV cache",
        "resolved_extensible": r"^            return 1\.0$",
        "resolved_default": r"^        return self\.DEFAULT_GPU_MEMORY_UTILIZATION$",
    },
    P["args"]: {
        "hardware_default": r"^        # Use different default values for different hardware\.$",
        "large_gpu": r"^        if device_memory >= 160 \* GiB_bytes:$",
        "dp_default": r"^            if parallel_config\.use_batched_dp_moe:$",
        "throughput_mode": r"^        if self\.performance_mode == \"throughput\":$",
        "model_len_cap": r"^            self\.max_num_batched_tokens = min\($",
        "seq_cap": r"^            self\.max_num_seqs = min\(self\.max_num_seqs, self\.max_num_batched_tokens\)$",
    },
    P["loggers"]: {
        "kv_metric": r"name=\"vllm:kv_cache_usage_perc\"",
        "iteration_metric": r"name=\"vllm:iteration_tokens_total\"",
        "ttft_metric": r"name=\"vllm:time_to_first_token_seconds\"",
        "itl_metric": r"name=\"vllm:inter_token_latency_seconds\"",
        "tpot_metric": r"name=\"vllm:request_time_per_output_token_seconds\"",
        "queue_metric": r"name=\"vllm:request_queue_time_seconds\"",
        "prefill_metric": r"name=\"vllm:request_prefill_time_seconds\"",
        "decode_metric": r"name=\"vllm:request_decode_time_seconds\"",
    },
    P["timing"]: {
        "timing_scope": r"^including host submission gaps\.$",
        "cuda_events": r"^An iteration is timed between two CUDA events",
    },
    P["bench"]: {
        "profiler_doc": r"^`torch\.profiler` after timing",
        "perfetto_doc": r"^summary \(`<case>\.rank<r>\.kernels\.json`\): per-kernel time per forward, sorted\.$",
        "nsys_doc": r"^`nsys profile --capture-range=cudaProfilerApi",
        "torch_profile": r"^    with torch\.profiler\.profile\(activities=activities\) as prof:$",
    },
    P["routing"]: {
        "distributions": r"^    distributions for testing different routing patterns\.$",
        "uniform_sampling": r"^        if self\.distribution == \"uniform\":$",
        "normal_sampling": r"^        elif self\.distribution == \"normal\":$",
    },
    P["capture"]: {
        "capture_hook": r"^    Layer-level hooks call `capture` inside the forward pass\.",
        "capture_method": r"^    def capture\(self, layer_id: int, topk_ids: torch\.Tensor\) -> None:$",
    },
    P["api"]: {
        "chat_route": r"^    \"/v1/chat/completions\",$",
        "sse_response": r"^    return StreamingResponse\($",
        "sse_media": r"^        media_type=\"text/event-stream\",$",
    },
}

# project, file, class, field, category, selection, meaning, caveat
PARAMETERS = [
    ("vllm", P["parallel"], "ParallelConfig", "enable_expert_parallel", "并行", "影响大", "MoE 层用 EP 替代 TP 的入口", "False 不表示模型不是 MoE；单卡也不会仅因 MoE 自动产生跨卡通信。"),
    ("vllm", P["parallel"], "ParallelConfig", "enable_eplb", "均衡", "影响大", "专家并行负载均衡开关", "开启后仍有统计、复制和迁移成本，不等于负载自动完美均匀。"),
    ("vllm", P["parallel"], "ParallelConfig", "all2all_backend", "通信", "易误解", "EP Dispatch/Combine 后端", "auto 是待解析值；多数不满足特定 NVLink 条件的环境回退到 allgather_reducescatter。"),
    ("vllm", P["parallel"], "ParallelConfig", "expert_placement_strategy", "并行", "常调", "逻辑专家的初始放置策略", "linear 与 round_robin 是布局策略，不是 Router 的 Token 选择算法。"),
    ("vllm", P["parallel"], "ParallelConfig", "tensor_parallel_size", "并行", "影响大", "张量并行组大小", "MoE 开启 EP 后其内部权重布局会改变，不能把外层 TP 数字直接当成每个专家的 TP 切分。"),
    ("vllm", P["parallel"], "ParallelConfig", "data_parallel_size", "并行", "影响大", "数据并行组数量", "MoE 的 EP 规模还与其他并行维度组合，需读 FusedMoEParallelConfig.make。"),
    ("vllm", P["parallel"], "EPLBConfig", "window_size", "均衡", "常调", "专家负载统计滑动窗口", "单位是调度步记录，不是秒；窗口大不等于实时性高。"),
    ("vllm", P["parallel"], "EPLBConfig", "step_interval", "均衡", "影响大", "专家重排间隔", "间隔影响迁移频率；异步模式从上一次提交完成后重新计时。"),
    ("vllm", P["parallel"], "EPLBConfig", "num_redundant_experts", "显存", "影响大", "冗余专家槽位数量", "None 会自动求满足 EP 整除的最小有效值；冗余副本会占权重空间。"),
    ("vllm", P["parallel"], "EPLBConfig", "log_balancedness", "观测", "常调", "记录专家均衡度", "字段注释明确提示通信开销，不适合无成本高频打开的理解。"),
    ("vllm", P["parallel"], "EPLBConfig", "use_async", "均衡", "易误解", "异步 EPLB 策略计算与迁移", "异步不代表零开销；配置注释说明有持久 CPU 子进程和可序列化要求。"),
    ("vllm", P["scheduler"], "SchedulerConfig", "max_num_batched_tokens", "调度", "影响大", "单迭代 Token 工作量上限入口", "字段默认主要便于测试；CLI/EngineArgs 会按硬件与场景重新推导。"),
    ("vllm", P["scheduler"], "SchedulerConfig", "max_num_seqs", "调度", "影响大", "单迭代序列容量入口", "不是固定服务并发数；运行默认还受 Token 预算约束。"),
    ("vllm", P["cache"], "CacheConfig", "gpu_memory_utilization", "显存", "影响大", "单实例设备内存预算比例", "字段为 None；未指定时依 KV sizing 模式解析为 1.0 或默认常量。"),
    ("vllm", P["cache"], "CacheConfig", "kv_cache_memory_bytes", "显存", "易误解", "每 GPU 的 KV Cache 显式字节数", "非 None 时绕过 gpu_memory_utilization 的自动 sizing 语义。"),
    ("vllm", P["cache"], "CacheConfig", "cache_dtype", "显存", "常调", "KV Cache 元素数据类型", "auto 通常随模型 dtype；不能脱离模型结构用同一公式计算所有 KV。"),
    ("vllm", P["observability"], "ObservabilityConfig", "enable_mfu_metrics", "观测", "常调", "启用 MFU 指标", "MFU 是模型 FLOPs 口径，不是 NVML 的 GPU-Util，也不包含所有等待成本。"),
    ("vllm", P["observability"], "ObservabilityConfig", "enable_logging_iteration_details", "观测", "常调", "记录迭代请求与 Token 详情", "帮助把工作量与时间线对应；不是逐 Kernel Profiler。"),
    ("vllm", P["observability"], "ObservabilityConfig", "collect_detailed_traces", "观测", "易误解", "OpenTelemetry 详细追踪模块", "需要同时设置 OTLP endpoint；注释明确可能有昂贵或阻塞操作。"),
    ("vllm", P["observability"], "ObservabilityConfig", "otlp_traces_endpoint", "观测", "常调", "OpenTelemetry Trace 目标", "仅配置 endpoint 不等于已经获得 GPU Kernel 级指标。"),
    ("vllm", P["observability"], "ObservabilityConfig", "kv_cache_metrics", "观测", "常调", "KV 驻留、空闲与复用指标", "使用采样且要求启用 log stats；不是 KV 容量公式本身。"),
    ("vllm", P["profiler"], "ProfilerConfig", "profiler", "调试", "常调", "Profiler 类型", "None 表示未选择；torch、cuda、proton 的用途与配置要求不同。"),
    ("vllm", P["profiler"], "ProfilerConfig", "torch_profiler_dir", "调试", "常调", "Torch Trace 输出目录", "选择 torch 时必须设置；生产采集要考虑开销。"),
    ("vllm", P["profiler"], "ProfilerConfig", "torch_profiler_with_flops", "调试", "易误解", "Torch Profiler FLOPs 统计", "默认关闭；统计口径与 vLLM 解析式 MFU 不应混为一个数。"),
    ("vllm", P["profiler"], "ProfilerConfig", "torch_profiler_record_shapes", "调试", "常调", "记录算子输入形状", "默认关闭；有助于判断小矩阵，但增加 Trace 信息与开销。"),
    ("vllm", P["profiler"], "ProfilerConfig", "delay_iterations", "调试", "常调", "开始 Profiling 前跳过的迭代数", "0 表示收到开始请求后立即采集，不是延迟多少秒。"),
    ("vllm", P["profiler"], "ProfilerConfig", "max_iterations", "调试", "常调", "单次 Profiling 的最大迭代数", "0 表示不限制；配合 delay 控制采集窗口。"),
    ("vllm", P["profiler"], "ProfilerConfig", "active_iterations", "调试", "易误解", "Profiler schedule 的有效采集迭代数", "只有启用 schedule 时才有意义，不是服务批大小。"),
]

STRUCTURES = [
    (P["modular"], "ExpertTokensMetadata", ["expert_num_tokens", "expert_num_tokens_cpu", "psum_recv_per_rank", "rank_expert_offset", "expert_input_alignment"], "专家收到多少 Token，以及对齐/全局化元数据"),
    (P["moecfg"], "FusedMoEParallelConfig", ["tp_size", "dp_size", "ep_size", "tp_rank", "dp_rank", "ep_rank", "sp_size", "use_ep", "all2all_backend", "enable_eplb"], "MoE 内层并行布局；字段不是外层 CLI 的简单复制"),
    (P["perf"], "ExecutionContext", ["num_prefill_requests", "prefill_num_tokens", "prefill_context_len", "num_decode_requests", "decode_num_tokens", "decode_context_len", "requests"], "解析式 FLOPs/Bytes 模型的批次输入"),
    (P["perf"], "PerfStats", ["num_flops_per_gpu", "num_read_bytes_per_gpu", "num_write_bytes_per_gpu", "debug_stats"], "每 GPU 的解析式统计输出，不是硬件计数器原始值"),
    (P["eplb"], "EplbModelState", ["physical_to_logical_map", "logical_to_physical_map", "logical_replica_count", "expert_load_pass", "expert_load_window", "expert_buffer", "rebalanced"], "EPLB 的专家映射、滑动窗口和迁移状态"),
]

OFFICIAL = [
    {
        "id": "nvml_util",
        "title": "NVIDIA NVML · nvmlUtilization_t",
        "url": "https://docs.nvidia.com/deploy/archive/R510/nvml-api/structnvmlUtilization__t.html",
        "section": "Device Structs / Public Variables",
        "needles": [
            "Percent of time over the past sample period during which one or more kernels was executing on the GPU.",
            "Percent of time over the past sample period during which global (device) memory was being read or written.",
            "Each sample period may be between 1 second and 1/6 second, depending on the product being queried.",
        ],
        "labels": ["gpu", "memory", "sample_period"],
    },
    {
        "id": "dcgm_profiling",
        "title": "NVIDIA DCGM · Profiling Metrics",
        "url": "https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/profiling.html",
        "section": "Profiling / Metrics / When profiling metrics are useful",
        "needles": [
            "The fraction of time at least one warp was active on a multiprocessor, averaged over all multiprocessors.",
            "Note that “active” does not necessarily mean a warp is actively computing.",
            "The fraction of cycles the tensor (HMMA / IMMA) pipe was active.",
            "The fraction of cycles where data was sent to or received from device memory.",
            "A high value in one field does not alone prove that the application is compute- or memory-bound; compare several related metrics over a representative interval and correlate them with application throughput.",
            "These metrics are interval averages, not a kernel trace.",
        ],
        "labels": ["sm_activity", "active_caveat", "tensor_activity", "dram_activity", "bound_caveat", "interval_caveat"],
    },
]


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def official_documents():
    rows = []
    for spec in OFFICIAL:
        req = urllib.request.Request(spec["url"], headers={"User-Agent": "CourseFactScanner/1.0"})
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read().decode("utf-8", "replace")
        parser = TextExtractor()
        parser.feed(raw)
        text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
        quotes = {}
        for label, needle in zip(spec["labels"], spec["needles"]):
            assert needle in text, f"Official quote missing: {spec['id']}/{label}"
            quotes[label] = needle
        rows.append({k: v for k, v in spec.items() if k not in ("needles", "labels")} | {"quotes": quotes})
    return rows


def ast_literal(node):
    if node is None:
        return "(无声明初值)"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Field":
        for kw in node.keywords:
            if kw.arg == "default":
                return ast_literal(kw.value)
        if any(kw.arg == "default_factory" for kw in node.keywords):
            return "default_factory=" + next(ast.unparse(kw.value) for kw in node.keywords if kw.arg == "default_factory")
        return "(Field 未指定 default)"
    if isinstance(node, ast.Name):
        return node.id
    try:
        return repr(ast.literal_eval(node))
    except (ValueError, TypeError):
        return ast.unparse(node)


def field_doc(cls, node):
    idx = cls.body.index(node)
    if idx + 1 < len(cls.body):
        nxt = cls.body[idx + 1]
        if isinstance(nxt, ast.Expr) and isinstance(nxt.value, ast.Constant) and isinstance(nxt.value.value, str):
            return nxt.value.value.strip()
    return ""


def class_fields(path, class_name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == class_name)
    result = {}
    for node in cls.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name = node.target.id
            annotation = ast.unparse(node.annotation)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            annotation = ""
        else:
            continue
        result[name] = {
            "name": name,
            "default": ast_literal(node.value),
            "type": annotation,
            "line": node.lineno,
            "doc": field_doc(cls, node),
        }
    return result


def symbols_for(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            # 重载函数保留最后一个真实实现；类与常规函数名称在本课程文件中可唯一定位。
            result[node.name] = {"line": node.lineno, "end": node.end_lineno, "kind": type(node).__name__}
    return result


def main():
    facts = {"schema": 1, "repos": {}, "anchors": {}, "symbols": {}, "parameters": [], "structures": [], "conditionals": [], "official": []}
    for project, spec in REPOS.items():
        repo = GIT / spec["dir"]
        commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        assert commit == spec["commit"], f"{project} HEAD {commit} != {spec['commit']}"
        facts["repos"][project] = {
            **spec,
            "folder": str(repo),
            "date": subprocess.check_output(["git", "-C", str(repo), "log", "-1", "--format=%cs"], text=True).strip(),
        }

    for rel, items in ANCHORS.items():
        path = GIT / "vllm" / rel
        text = path.read_text(encoding="utf-8")
        facts["symbols"][f"vllm:{rel}"] = symbols_for(path)
        facts["anchors"][f"vllm:{rel}"] = {}
        for key, pattern in items.items():
            matches = list(re.finditer(pattern, text, re.M))
            assert matches, f"Missing anchor: {rel}/{key}"
            match = matches[0]
            line = text[:match.start()].count("\n") + 1
            facts["anchors"][f"vllm:{rel}"][key] = {
                "project": "vllm", "file": rel, "line": line,
                "text": text.splitlines()[line - 1].strip(),
            }

    # 所有参数/结构所在文件也建立符号索引。
    for rel in {x[1] for x in PARAMETERS} | {x[0] for x in STRUCTURES}:
        facts["symbols"].setdefault(f"vllm:{rel}", symbols_for(GIT / "vllm" / rel))

    field_cache = {}
    for project, rel, cls, name, category, selection, meaning, note in PARAMETERS:
        key = (rel, cls)
        if key not in field_cache:
            field_cache[key] = class_fields(GIT / "vllm" / rel, cls)
        assert name in field_cache[key], (rel, cls, name)
        row = dict(field_cache[key][name])
        row.update({"project": project, "file": rel, "class": cls, "category": category, "selection": selection, "meaning": meaning, "note": note})
        facts["parameters"].append(row)

    for rel, cls, names, description in STRUCTURES:
        fields = class_fields(GIT / "vllm" / rel, cls)
        selected = []
        for name in names:
            assert name in fields, (rel, cls, name)
            row = dict(fields[name])
            row.update({"project": "vllm", "file": rel})
            selected.append(row)
        facts["structures"].append({"project": "vllm", "name": cls, "file": rel, "description": description, "fields": selected})

    # Python 条件不是 C 预处理宏：这里只陈述扫描到的分支，不假装展开硬件相关代码。
    mod = (GIT / "vllm" / P["modular"]).read_text(encoding="utf-8")
    assert re.search(r"^if TYPE_CHECKING:\n    pass$", mod, re.M)
    facts["conditionals"].append({
        "macro": "TYPE_CHECKING",
        "kind": "Python typing 条件，非 C 宏",
        "enabled": False,
        "basis": "typing.TYPE_CHECKING 在运行时通常为 False；此分支体为 pass。硬件和后端 if 分支不作静态展开。",
        "refs": [facts["anchors"][f"vllm:{P['modular']}"]["type_checking"]],
    })

    facts["official"] = official_documents()
    facts["constants"] = []
    for rel, cls, name, note in [
        (P["scheduler"], "SchedulerConfig", "DEFAULT_MAX_NUM_BATCHED_TOKENS", "测试友好的类常量，真实服务需继续推导"),
        (P["scheduler"], "SchedulerConfig", "DEFAULT_MAX_NUM_BATCHED_TOKENS_FOR_BATCHED_DP", "Batched DP MoE 的专门默认分支"),
        (P["scheduler"], "SchedulerConfig", "DEFAULT_MAX_NUM_SEQS", "测试友好的类常量，真实服务需继续推导"),
        (P["cache"], "CacheConfig", "DEFAULT_GPU_MEMORY_UTILIZATION", "非 Extensible KV sizing 路径的默认常量"),
    ]:
        row = class_fields(GIT / "vllm" / rel, cls)[name]
        row.update({"project": "vllm", "file": rel, "class": cls, "note": note})
        facts["constants"].append(row)

    out = ROOT / "data/facts.json"
    out.write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "repos": len(facts["repos"]),
        "anchors": sum(map(len, facts["anchors"].values())),
        "parameters": len(facts["parameters"]),
        "structures": len(facts["structures"]),
        "fields": sum(len(x["fields"]) for x in facts["structures"]),
        "official_quotes": sum(len(x["quotes"]) for x in facts["official"]),
        "output": str(out),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
