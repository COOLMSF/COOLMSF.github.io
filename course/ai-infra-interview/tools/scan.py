#!/usr/bin/env python3
"""扫描本地仓库，生成 AI Infra 面试课的结构性事实（facts.json）。

只做三件事：
1. 记录每个仓库的固定提交（git rev-parse HEAD）；
2. 用正则 / AST 定位「文件:行号」锚点，并回读该行做自校验；
3. 用 AST 提取 dataclass / msgspec 字段的声明默认值，用逐行解析提取
   SGLang `A[...]` 风格字段声明（默认值可能是 None，运行时由 hook 解析）。

所有下游文件（course.json / data.js / 页面）都只消费 facts.json，不手抄行号。
用法：python3 tools/scan.py
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta

GIT_ROOT = os.path.expanduser("~/git")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "facts.json")

REPOS = {
    "vllm": "vllm",
    "sglang": "sglang-tar",
    "nccl": "nccl",
    "mooncake": "Mooncake",
    "hami": "HAMi",
    "ascend": "vllm-ascend",
    "pluginfl": "vllm-plugin-FL",
    "flagtree": "FlagTree",
    "higress": "higress",
    "kubernetes": "kubernetes",
}

# kind: class | def | gofunc | text
ANCHORS = [
    # ---------------- vLLM：主流程与调度 ----------------
    ("vllm.serving.chat", "vllm", "vllm/entrypoints/openai/chat_completion/serving.py", "create_chat_completion", "def"),
    ("vllm.async_llm", "vllm", "vllm/v1/engine/async_llm.py", "AsyncLLM", "class"),
    ("vllm.engine_core", "vllm", "vllm/v1/engine/core.py", "EngineCore", "class"),
    ("vllm.engine_core.step", "vllm", "vllm/v1/engine/core.py", "step", "def"),
    ("vllm.scheduler", "vllm", "vllm/v1/core/sched/scheduler.py", "Scheduler", "class"),
    ("vllm.scheduler.schedule", "vllm", "vllm/v1/core/sched/scheduler.py", "schedule", "def"),
    ("vllm.scheduler.update", "vllm", "vllm/v1/core/sched/scheduler.py", "update_from_output", "def"),
    ("vllm.scheduler.preempt", "vllm", "vllm/v1/core/sched/scheduler.py", "_preempt_request", "def"),
    ("vllm.scheduler.reorder", "vllm", "vllm/v1/core/sched/scheduler.py", "_reorder_waiting_by_cached_prefix", "def"),
    ("vllm.scheduler.add_request", "vllm", "vllm/v1/core/sched/scheduler.py", "add_request", "def"),
    ("vllm.kv_manager", "vllm", "vllm/v1/core/kv_cache_manager.py", "KVCacheManager", "class"),
    ("vllm.kv_manager.alloc", "vllm", "vllm/v1/core/kv_cache_manager.py", "allocate_slots", "def"),
    ("vllm.kv_manager.computed", "vllm", "vllm/v1/core/kv_cache_manager.py", "get_computed_blocks", "def"),
    ("vllm.kv_manager.cache", "vllm", "vllm/v1/core/kv_cache_manager.py", "cache_blocks", "def"),
    ("vllm.kv_manager.free", "vllm", "vllm/v1/core/kv_cache_manager.py", "free", "def"),
    ("vllm.block_pool", "vllm", "vllm/v1/core/block_pool.py", "BlockPool", "class"),
    ("vllm.block_pool.cached", "vllm", "vllm/v1/core/block_pool.py", "get_cached_block", "def"),
    ("vllm.block_pool.cache_full", "vllm", "vllm/v1/core/block_pool.py", "cache_full_blocks", "def"),
    ("vllm.block_pool.new_blocks", "vllm", "vllm/v1/core/block_pool.py", "get_new_blocks", "def"),
    ("vllm.block_pool.touch", "vllm", "vllm/v1/core/block_pool.py", "touch", "def"),
    ("vllm.block_pool.evict", "vllm", "vllm/v1/core/block_pool.py", "_maybe_evict_cached_block", "def"),
    ("vllm.kv_block", "vllm", "vllm/v1/core/kv_cache_utils.py", "KVCacheBlock", "class"),
    ("vllm.scheduler_output", "vllm", "vllm/v1/core/sched/output.py", "SchedulerOutput", "class"),
    ("vllm.new_request_data", "vllm", "vllm/v1/core/sched/output.py", "NewRequestData", "class"),
    ("vllm.gpu_runner", "vllm", "vllm/v1/worker/gpu/model_runner.py", "GPUModelRunner", "class"),
    ("vllm.gpu_runner.execute", "vllm", "vllm/v1/worker/gpu/model_runner.py", "execute_model", "def"),
    ("vllm.gpu_worker", "vllm", "vllm/v1/worker/gpu_worker.py", "Worker", "class"),
    ("vllm.gpu_worker.mem", "vllm", "vllm/v1/worker/gpu_worker.py", "determine_available_memory", "def"),
    ("vllm.config.vllm", "vllm", "vllm/config/vllm.py", "VllmConfig", "class"),
    ("vllm.config.model", "vllm", "vllm/config/model.py", "ModelConfig", "class"),
    ("vllm.config.scheduler", "vllm", "vllm/config/scheduler.py", "SchedulerConfig", "class"),
    ("vllm.config.cache", "vllm", "vllm/config/cache.py", "CacheConfig", "class"),
    ("vllm.config.parallel", "vllm", "vllm/config/parallel.py", "ParallelConfig", "class"),
    ("vllm.config.compilation", "vllm", "vllm/config/compilation.py", "CompilationConfig", "class"),
    ("vllm.config.cudagraph_mode", "vllm", "vllm/config/compilation.py", "CUDAGraphMode", "class"),
    ("vllm.config.speculative", "vllm", "vllm/config/speculative.py", "SpeculativeConfig", "class"),
    ("vllm.config.kv_transfer", "vllm", "vllm/config/kv_transfer.py", "KVTransferConfig", "class"),
    ("vllm.envs.dict", "vllm", "vllm/envs.py", "environment_variables: dict[str, Callable[[], Any]] = {", "text"),
    ("vllm.perf_stats", "vllm", "vllm/v1/metrics/perf.py", "PerfStats", "class"),
    ("vllm.exec_context", "vllm", "vllm/v1/metrics/perf.py", "ExecutionContext", "class"),
    ("vllm.cache.block_default", "vllm", "vllm/config/cache.py", "_apply_block_size_default", "def"),
    ("vllm.cache.gpu_mem_resolved", "vllm", "vllm/config/cache.py", "resolved_gpu_memory_utilization", "def"),
    ("vllm.const.block", "vllm", "vllm/config/cache.py", "DEFAULT_BLOCK_SIZE: ClassVar[int] = 64", "text"),
    ("vllm.const.gpu_mem", "vllm", "vllm/config/cache.py", "DEFAULT_GPU_MEMORY_UTILIZATION: ClassVar[float] = 0.92", "text"),
    ("vllm.const.batched_tokens", "vllm", "vllm/config/scheduler.py", "DEFAULT_MAX_NUM_BATCHED_TOKENS: ClassVar[int] = 2048", "text"),
    ("vllm.const.seqs", "vllm", "vllm/config/scheduler.py", "DEFAULT_MAX_NUM_SEQS: ClassVar[int] = 128", "text"),

    ("vllm.scheduler.no_phase", "vllm", "vllm/v1/core/sched/scheduler.py", "There's no \"decoding phase\" nor \"prefill phase\" in the scheduler.", "text"),
    ("vllm.preempt_recompute", "vllm", "vllm/v1/core/sched/scheduler.py", "request.num_computed_tokens = 0", "text"),
    ("vllm.kv.recompute_last", "vllm", "vllm/v1/core/kv_cache_manager.py", "we must recompute the last token", "text"),
    ("vllm.runner.prepare", "vllm", "vllm/v1/worker/gpu/model_runner.py", "prepare_inputs", "def"),
    ("vllm.runner.execute", "vllm", "vllm/v1/worker/gpu/model_runner.py", "execute_model", "def"),
    ("vllm.runner.sample", "vllm", "vllm/v1/worker/gpu/model_runner.py", "sample", "def"),
    ("vllm.runner.sample_tokens", "vllm", "vllm/v1/worker/gpu/model_runner.py", "sample_tokens", "def"),
    # ---------------- SGLang ----------------
    ("sglang.server_args", "sglang", "python/sglang/srt/server_args.py", "ServerArgs", "class"),
    ("sglang.fields.schedule", "sglang", "python/sglang/srt/arg_groups/fields/schedule.py", "Schedule", "class"),
    ("sglang.radix_cache", "sglang", "python/sglang/srt/mem_cache/radix_cache.py", "RadixCache", "class"),
    ("sglang.radix_cache.match", "sglang", "python/sglang/srt/mem_cache/radix_cache.py", "match_prefix", "def"),
    ("sglang.radix_cache.insert", "sglang", "python/sglang/srt/mem_cache/radix_cache.py", "insert", "def"),
    ("sglang.scheduler", "sglang", "python/sglang/srt/managers/scheduler.py", "Scheduler", "class"),
    ("sglang.parallel_fields", "sglang", "python/sglang/srt/arg_groups/fields/parallel.py", "Parallel", "class"),
    ("sglang.disagg_fields", "sglang", "python/sglang/srt/arg_groups/fields/disagg.py", "Disagg", "class"),
    ("sglang.memory_doc", "sglang", "python/sglang/srt/arg_groups/memory_hook.py", "The argument mem_fraction_static is defined as", "text"),
    ("sglang.chunk_2k", "sglang", "python/sglang/srt/arg_groups/memory_hook.py", "chunked_prefill_size=2048,", "text"),
    ("sglang.chunk_4k", "sglang", "python/sglang/srt/arg_groups/memory_hook.py", "chunked_prefill_size=4096,", "text"),
    ("sglang.chunk_8k", "sglang", "python/sglang/srt/arg_groups/memory_hook.py", "chunked_prefill_size=8192,", "text"),
    ("sglang.mem_fraction_formula", "sglang", "python/sglang/srt/arg_groups/memory_hook.py", "mem_fraction_static = (", "text"),

    # ---------------- NCCL ----------------
    ("nccl.topo_compute", "nccl", "src/graph/search.cc", "ncclResult_t ncclTopoCompute(ncclTopoSystem* system, struct ncclTopoGraph* graph)", "text"),
    ("nccl.param_macro", "nccl", "src/include/param.h", "define NCCL_PARAM(name, env, deftVal)", "text"),

    # ---------------- Mooncake ----------------
    ("mooncake.transfer_engine", "mooncake", "mooncake-transfer-engine/include/transfer_engine.h", "class TransferEngine {", "text"),
    ("mooncake.init", "mooncake", "mooncake-transfer-engine/src/transfer_engine.cpp", "TransferEngine::init", "text"),
    ("mooncake.rdma", "mooncake", "mooncake-transfer-engine/include/transport/rdma_transport/rdma_transport.h", "class RdmaTransport : public Transport {", "text"),
    ("mooncake.multi_transport", "mooncake", "mooncake-transfer-engine/include/multi_transport.h", "class MultiTransport {", "text"),
    ("mooncake.transport", "mooncake", "mooncake-transfer-engine/include/transport/transport.h", "class Transport {", "text"),

    # ---------------- HAMi ----------------
    ("hami.scheduler", "hami", "pkg/scheduler/scheduler.go", "type Scheduler struct", "text"),
    ("hami.new_scheduler", "hami", "pkg/scheduler/scheduler.go", "func NewScheduler() *Scheduler {", "text"),

    # ---------------- vLLM-Ascend ----------------
    ("ascend.platform", "ascend", "vllm_ascend/platform.py", "class NPUPlatform", "text"),
    ("ascend.runner", "ascend", "vllm_ascend/worker/v2/model_runner.py", "NPUModelRunner", "class"),
    ("ascend.runner.capture", "ascend", "vllm_ascend/worker/v2/model_runner.py", "capture_model", "def"),
    ("ascend.runner.execute", "ascend", "vllm_ascend/worker/v2/model_runner.py", "execute_model", "def"),
    ("ascend.aclgraph", "ascend", "vllm_ascend/worker/v2/aclgraph_utils.py", "class ModelAclGraphManager", "text"),

    # ---------------- vLLM-plugin-FL / FlagTree ----------------
    ("pluginfl.entry", "pluginfl", "pyproject.toml", 'vllm.platform_plugins', "text"),
    ("pluginfl.discovery", "pluginfl", "vllm_fl/dispatch/discovery.py", "discover_from_entry_points", "def"),
    ("pluginfl.registry", "pluginfl", "vllm_fl/dispatch/registry.py", "OpRegistry", "class"),
    ("flagtree.backends", "flagtree", "python/triton/backends/__init__.py", "", "probe"),
    ("flagtree.readme", "flagtree", "README_cn.md", "FlagTree 是 [FlagOS](https://flagos.io/) 的一部分。", "text"),

    # ---------------- Higress ----------------
    ("higress.ai_proxy", "higress", "plugins/wasm-go/extensions/ai-proxy/main.go", "func init() {", "text"),
    ("higress.model_router", "higress", "plugins/wasm-go/extensions/model-router/main.go", "func init() {", "text"),

    # ---------------- Kubernetes ----------------
    ("k8s.schedule_one", "kubernetes", "pkg/scheduler/schedule_one.go", "func (sched *Scheduler) scheduleOnePod(", "text"),
]

# 需要逐字段提取的结构体（AST）
STRUCT_SPECS = [
    ("vllm", "SchedulerConfig", "vllm/config/scheduler.py"),
    ("vllm", "CacheConfig", "vllm/config/cache.py"),
    ("vllm", "ParallelConfig", "vllm/config/parallel.py"),
    ("vllm", "CompilationConfig", "vllm/config/compilation.py"),
    ("vllm", "ModelConfig", "vllm/config/model.py"),
    ("vllm", "SpeculativeConfig", "vllm/config/speculative.py"),
    ("vllm", "KVTransferConfig", "vllm/config/kv_transfer.py"),
    ("vllm", "SchedulerOutput", "vllm/v1/core/sched/output.py"),
    ("vllm", "NewRequestData", "vllm/v1/core/sched/output.py"),
    ("vllm", "KVCacheBlock", "vllm/v1/core/kv_cache_utils.py"),
]

# SGLang 字段（位于 arg_groups/fields/*.py），按白名单挑
SGLANG_FIELDS = [
    "mem_fraction_static", "max_running_requests", "max_queued_requests", "max_total_tokens",
    "chunked_prefill_size", "max_prefill_tokens", "schedule_policy", "schedule_conservativeness",
    "page_size", "enable_mixed_chunk", "disable_radix_cache", "tp_size", "dp_size", "pp_size",
    "load_balance_method", "attention_backend", "disable_cuda_graph", "cuda_graph_max_bs_decode",
    "enable_torch_compile", "stream_interval", "context_length", "quantization", "kv_cache_dtype",
    "speculative_algorithm",
    "disaggregation_mode", "disaggregation_transfer_backend",
    "disaggregation_bootstrap_port", "disaggregation_ib_device",
]


def sh(cwd, *args):
    try:
        return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return ""


def repo_meta():
    out = {}
    for key, d in REPOS.items():
        p = os.path.join(GIT_ROOT, d)
        if not os.path.isdir(p):
            out[key] = {"dir": d, "exists": False}
            continue
        commit = sh(p, "git", "rev-parse", "--short=12", "HEAD")
        date = sh(p, "git", "log", "-1", "--format=%ad", "--date=short")
        subject = sh(p, "git", "log", "-1", "--format=%s")
        if not commit:
            # 非 git 仓库（例如解压的 tarball）：用目录名兜底，不伪造提交号
            commit = "tarball"
            date = datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d")
            subject = "本地解压目录（非 git 仓库，无提交号）"
        out[key] = {"dir": d, "exists": True, "commit": commit or "unknown",
                    "date": date or "unknown", "subject": subject}
    return out


def find_line(path, symbol, kind):
    """返回 (line_no, snippet)；找不到返回 (None, '')。行号从 1 开始。"""
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return None, ""
    if kind == "class":
        pat = re.compile(r"^class\s+" + re.escape(symbol) + r"\b")
    elif kind == "def":
        pat = re.compile(r"^\s*(async\s+)?def\s+" + re.escape(symbol) + r"\s*\(")
    elif kind == "gofunc":
        pat = re.compile(r"^func\s+(\([^)]*\)\s+)?" + re.escape(symbol) + r"\b")
    else:  # text
        for i, l in enumerate(lines, 1):
            if symbol in l:
                return i, l.strip()[:200]
        return None, ""
    for i, l in enumerate(lines, 1):
        if pat.search(l):
            return i, l.strip()[:200]
    return None, ""


def scan_anchors():
    out = []
    for aid, rkey, rel, symbol, kind in ANCHORS:
        repo_dir = os.path.join(GIT_ROOT, REPOS[rkey])
        path = os.path.join(repo_dir, rel)
        if kind == "probe":
            # 目录/文件存在性探针：symbol 为空时只返回文件是否存在
            exists = os.path.exists(path)
            out.append({"id": aid, "repo": rkey, "path": rel, "symbol": symbol, "kind": kind,
                        "line": 1 if exists else None, "snippet": "", "found": exists})
            continue
        line, snippet = find_line(path, symbol, kind)
        out.append({"id": aid, "repo": rkey, "path": rel, "symbol": symbol, "kind": kind,
                    "line": line, "snippet": snippet, "found": line is not None})
    return out


def _doc_above(lines, lineno):
    """取字段声明上方紧邻的注释行（最多 2 行）。"""
    out = []
    i = lineno - 2
    while i >= 0 and len(out) < 2:
        s = lines[i].strip()
        if s.startswith("#"):
            out.insert(0, s.lstrip("#").strip())
            i -= 1
        else:
            break
    return " ".join(out)[:240]


def _default_str(node):
    if node is None:
        return None
    try:
        s = ast.unparse(node)
    except Exception:
        return None
    return s if len(s) <= 120 else s[:117] + "..."


def extract_structs():
    out = {}
    for rkey, cls, rel in STRUCT_SPECS:
        path = os.path.join(GIT_ROOT, REPOS[rkey], rel)
        if not os.path.exists(path):
            out[cls] = {"file": rel, "repo": rkey, "error": "file not found", "fields": []}
            continue
        src = open(path, encoding="utf-8", errors="replace").read()
        lines = src.splitlines()
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            out[cls] = {"file": rel, "repo": rkey, "error": f"syntax error: {e}", "fields": []}
            continue
        found = None
        for n in ast.walk(tree):
            if isinstance(n, ast.ClassDef) and n.name == cls:
                found = n
                break
        if not found:
            out[cls] = {"file": rel, "repo": rkey, "error": "class not found", "fields": []}
            continue
        fields = []
        for st in found.body:
            if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                name = st.target.id
                if name.startswith("_"):
                    continue
                fields.append({
                    "name": name,
                    "type": (_default_str(st.annotation) or "")[:100],
                    "default": _default_str(st.value),
                    "line": st.lineno,
                    "doc": _doc_above(lines, st.lineno),
                })
        out[cls] = {
            "file": rel, "repo": rkey, "line": found.lineno,
            "doc": (ast.get_docstring(found) or "").strip()[:300],
            "fields": fields,
        }
    return out


def extract_sglang_fields():
    base = os.path.join(GIT_ROOT, REPOS["sglang"], "python/sglang/srt/arg_groups/fields")
    want = set(SGLANG_FIELDS)
    out = []
    if not os.path.isdir(base):
        return out
    for fn in sorted(os.listdir(base)):
        if not fn.endswith(".py"):
            continue
        rel = "python/sglang/srt/arg_groups/fields/" + fn
        lines = open(os.path.join(base, fn), encoding="utf-8", errors="replace").read().splitlines()
        i = 0
        while i < len(lines):
            m = re.match(r"^    (\w+): A\[", lines[i])
            if not m:
                i += 1
                continue
            name = m.group(1)
            start = i
            depth = 0
            annotation = []
            default = None
            j = i
            while j < len(lines):
                seg = lines[j]
                annotation.append(seg)
                depth += seg.count("[") - seg.count("]")
                if depth <= 0:
                    mt = re.search(r"\]\s*=\s*(.+)$", seg)
                    if mt:
                        default = mt.group(1).strip()
                    break
                j += 1
            if name in want:
                text = "\n".join(annotation)
                help_m = re.search(r'["\']([^"\']{8,})["\']', text)
                out.append({
                    "name": name, "file": rel, "line": start + 1,
                    "default": default, "doc": (help_m.group(1) if help_m else "")[:240],
                })
            i = j + 1
    return out


def main():
    facts = {
        "generated_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S %z"),
        "repos": repo_meta(),
        "anchors": scan_anchors(),
        "structs": extract_structs(),
        "sglang_fields": extract_sglang_fields(),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)

    missing = [a for a in facts["anchors"] if not a["found"]]
    print(f"repos      : {sum(1 for r in facts['repos'].values() if r.get('exists'))}/{len(facts['repos'])}")
    print(f"anchors    : {len(facts['anchors']) - len(missing)}/{len(facts['anchors'])} found")
    for a in missing:
        print("  MISSING anchor:", a["id"], a["repo"], a["path"], "::", a["symbol"])
    for cls, s in facts["structs"].items():
        print(f"struct {cls:18s}: {len(s.get('fields', []))} fields" + (f" [{s.get('error')}]" if s.get("error") else ""))
    print(f"sglang fields: {len(facts['sglang_fields'])}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
