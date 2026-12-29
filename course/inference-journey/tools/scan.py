#!/usr/bin/env python3
"""固定提交扫描：源码引用、参数默认值、结构体字段、条件编译。
网页不得手写行号、源码行文本、参数默认值或结构体字段位置。
"""
import ast
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = Path.home() / "git"
REPOS = {
    "vllm": {"dir": "vllm", "commit": "f07ca06331e194be6b7ef56504f38a0f258535ee", "url": "https://github.com/vllm-project/vllm"},
    "llamacpp": {"dir": "llama.cpp", "commit": "422534bd7ed6b7647f650e2673c8a3518178ce6d", "url": "https://github.com/ggml-org/llama.cpp"},
    "nanogpt": {"dir": "nanoGPT", "commit": "3adf61e154c3fe3fca428ad6bc3818b27a3b8291", "url": "https://github.com/karpathy/nanoGPT"},
}

V = "vllm/v1/"
ANCHORS = {
    "vllm": {
        V + "core/sched/scheduler.py": {
            "phase_note": r"# There's no \"decoding phase\" nor \"prefill phase\"",
            "token_budget": r"^        token_budget = self\.max_num_scheduled_tokens$",
            "num_new_tokens": r"^            num_new_tokens = min\($",
            "computed_advance": r"request\.num_computed_tokens \+= num_scheduled_token$",
            "is_prefill_chunk": r"request\.is_prefill_chunk = request\.num_computed_tokens < \($",
            "output_stop_check": r"# Check for stop and update request status\.$",
            "delayed_free_comment": r"return to the block$",
        },
        V + "core/block_pool.py": {
            "block_pool_class": r"^class BlockPool:$",
            "touch_ref": r"block\.ref_cnt \+= 1$",
            "free_ref": r"block\.ref_cnt -= 1$",
        },
        V + "core/kv_cache_manager.py": {
            "recompute_last": r"# NOTE: When all tokens hit the cache, we must recompute the last token$",
        },
        V + "worker/gpu_worker.py": {
            "dummy_profile_comment": r"# Execute a forward pass with dummy inputs to profile the memory usage$",
            "profile_run": r"self\.model_runner\.profile_run\(randomize_inputs=self\.randomize_dummy_inputs\)$",
            "available_memory": r"self\.available_kv_cache_memory_bytes = \($",
            "kernel_warmup": r"^        kernel_warmup\(self\)$",
        },
        "vllm/entrypoints/openai/chat_completion/api_router.py": {
            "chat_route": r"^    \"/v1/chat/completions\",$",
            "sse_response": r"^    return StreamingResponse\($",
            "sse_media": r"^        media_type=\"text/event-stream\",$",
        },
        "vllm/entrypoints/openai/chat_completion/serving.py": {
            "render_call": r"return await self\.online_renderer\.render_chat\($",
            "max_tokens": r"^            max_tokens = get_max_tokens\($",
            "engine_generate": r"generator = self\.engine_client\.generate\($",
        },
        V + "engine/core.py": {
            "schedule_call": r"scheduler_output = self\.scheduler\.schedule\(self\._should_throttle_prefills\(\)\)$",
            "execute_call": r"future = self\.model_executor\.execute_model\(scheduler_output, non_block=True\)$",
            "sample_call": r"model_output = self\.model_executor\.sample_tokens\(grammar_output\)$",
            "output_call": r"engine_core_outputs = self\.scheduler\.update_from_output\($",
        },
        V + "engine/output_processor.py": {
            "detokenize_call": r"stop_string = req_state\.detokenizer\.update\($",
            "stop_string": r"^                if stop_string:$",
        },
        "vllm/renderers/online_renderer.py": {
            "preprocess_call": r"conversation, engine_inputs = await self\.preprocess_chat\($",
        },
        "vllm/renderers/base.py": {
            "token_ids": r"tokenized = self\._tokenize_prompt\(prompt, params\)$",
        },
        "vllm/entrypoints/serve/utils/api_utils.py": {
            "disconnect_wait": r"cancellation_task = asyncio\.create_task\(listen_for_disconnect\(request\)\)$",
        },
        "vllm/config/scheduler.py": {
            "testing_default": r"The default value here is mainly for convenience when testing\.$",
        },
        "vllm/config/cache.py": {
            "block_size_none": r"^    block_size: int = Field\(default=None, gt=0\)",
        },
        "vllm/config/model.py": {
            "max_model_len_none": r"^    max_model_len: int = Field\(default=None, ge=-1\)",
        },
    },
    "llamacpp": {
        "common/common.cpp": {
            "warmup_if": r"^    if \(params\.warmup\) \{$",
            "warmup_tokens": r"tmp\.push_back\(bos\);$",
            "warmup_decode": r"llama_process\(lctx, LLAMA_PROCESS_TYPE_DECODE, batch\.get\(\)\);$",
            "warmup_clear": r"llama_memory_clear\(llama_get_memory\(lctx\), true\);$",
            "warmup_sync": r"llama_synchronize\(lctx\);$",
            "warmup_perf_reset": r"llama_perf_context_reset\(lctx\);$",
            "warmup_sampler_reset": r"res->reset_samplers\(\);$",
        },
        "tools/server/server-context.cpp": {
            "debug_commented": r"^// #define DEBUG_TIMINGS$",
            "debug_ifdef": r"^#ifdef DEBUG_TIMINGS$",
            "debug_else": r"^#else$",
            "debug_endif": r"^#endif$",
            "empty_timer": r"scoped_timer\(int64_t &, int64_t &\) \{\}$",
            "render_batch": r"batch\.render\(off, n_tokens\);$",
        },
        "common/arg.cpp": {
            "no_warmup_flag": r"^        \{\"--no-warmup\"\},$",
            "warmup_assignment": r"params\.warmup = value;$",
            "n_ctx_assignment": r"params\.n_ctx = value;$",
            "top_k_assignment": r"params\.sampling\.top_k = value;$",
            "top_p_assignment": r"params\.sampling\.top_p = std::stof\(value\);$",
        },
    },
    "nanogpt": {
        "model.py": {
            "embedding": r"tok_emb = self\.transformer\.wte\(idx\)",
            "blocks": r"^        for block in self\.transformer\.h:$",
            "last_logits": r"logits = self\.lm_head\(x\[:, \[-1\], :\]\)",
            "forward_generate": r"logits, _ = self\(idx_cond\)$",
            "sample": r"idx_next = torch\.multinomial\(probs, num_samples=1\)$",
            "append": r"idx = torch\.cat\(\(idx, idx_next\), dim=1\)$",
        },
    },
}

PARAMETERS = [
    ("vllm", "vllm/config/scheduler.py", "SchedulerConfig", "max_num_batched_tokens", "调度", "单步 Token 预算入口", "类字段的默认值主要便于测试；服务启动还会由 EngineArgs 推导。"),
    ("vllm", "vllm/config/scheduler.py", "SchedulerConfig", "max_num_seqs", "调度", "单步序列容量", "类字段的默认值主要便于测试；不是无条件的服务默认并发数。"),
    ("vllm", "vllm/config/scheduler.py", "SchedulerConfig", "long_prefill_token_threshold", "Prefill", "长 Prefill 限额", "0 表示不启用这项额外限额；仍有全局 Token 预算。"),
    ("vllm", "vllm/config/scheduler.py", "SchedulerConfig", "enable_chunked_prefill", "Prefill", "允许分块 Prefill", "类字段默认值主要便于测试；真实服务值由配置链决定。"),
    ("vllm", "vllm/config/cache.py", "CacheConfig", "block_size", "存储", "KV 块的 Token 粒度", "声明是 None；构造后解析为具体整数，默认常量另行扫描。"),
    ("vllm", "vllm/config/cache.py", "CacheConfig", "gpu_memory_utilization", "存储", "显存使用比例入口", "需读取 resolved_gpu_memory_utilization，不能把所有场景说成固定 0.92。"),
    ("vllm", "vllm/config/cache.py", "CacheConfig", "enable_prefix_caching", "存储", "前缀缓存开关", "这是此固定提交的类字段默认；只表示功能开关，不保证每次都命中。"),
    ("vllm", "vllm/config/cache.py", "CacheConfig", "cache_dtype", "存储", "KV 元素的数据类型", "auto 随模型数据类型；影响 KV 大小公式中的 bytes_per_element。"),
    ("vllm", "vllm/config/model.py", "ModelConfig", "max_model_len", "上下文", "Prompt 与输出总长度上限", "声明是 None；依据模型配置与参数推导，不是统一的 4096。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "max_tokens", "停止", "生成 Token 上限", "这里是离线 Python API 的字段默认；HTTP 协议可能另行覆盖。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "temperature", "采样", "Logits 温度", "0 表示贪心；不是生成的 Token 个数。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "top_p", "采样", "累积概率候选集", "候选筛选在 Logits 之后、抽样之前。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "top_k", "采样", "Top-K 候选集", "0 或 -1 表示考虑全部 Token，具体以字段注释为准。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "stop", "停止", "停止字符串", "输出处理器做增量解码时检查；停止字符串不返回。"),
    ("vllm", "vllm/sampling_params.py", "SamplingParams", "ignore_eos", "停止", "忽略 EOS", "会让模型越过 EOS 继续生成，仍受长度等其他条件约束。"),
    ("llamacpp", "common/common.h", "common_params", "warmup", "Warmup", "启动临时前向", "默认 true；--no-warmup 关闭，清理与复位在 common.cpp。"),
    ("llamacpp", "common/common.h", "common_params", "n_predict", "停止", "最大新 Token 数", "-1 表示不设这一层数量上限，仍受上下文等限制。"),
    ("llamacpp", "common/common.h", "common_params", "n_ctx", "上下文", "上下文容量", "0 表示取模型上下文；服务器/模型预设还可能覆盖。"),
    ("llamacpp", "common/common.h", "common_params", "n_parallel", "调度", "并行序列数", "通用参数初始值为 1；服务器选项可设为 -1 自动，另有预设覆盖。"),
    ("llamacpp", "common/common.h", "common_params_sampling", "top_k", "采样", "Top-K 候选集", "与 vLLM 的字段默认值不同；不能跨引擎抄默认值。"),
    ("llamacpp", "common/common.h", "common_params_sampling", "top_p", "采样", "累积概率候选集", "默认 0.95 是这个 llama.cpp 基线的字段值。"),
]

STRUCTURES = [
    ("vllm", V + "request.py", "Request", ["request_id", "status", "max_tokens", "prompt_token_ids", "_output_token_ids", "num_computed_tokens", "cache_salt"], "一个请求的进度与身份"),
    ("vllm", V + "core/kv_cache_utils.py", "KVCacheBlock", ["block_id", "ref_cnt", "block_hash", "prev_free_block", "next_free_block", "is_null"], "一块 KV 的元数据，不是 KV 数值本体"),
    ("vllm", V + "engine/__init__.py", "EngineCoreRequest", ["request_id", "prompt_token_ids", "sampling_params", "cache_salt", "block_hashes"], "前端进入引擎的结构化请求"),
    ("nanogpt", "model.py", "GPTConfig", ["block_size", "vocab_size", "n_layer", "n_head", "n_embd", "dropout", "bias"], "教学模型的形状配置；不代表推理引擎配置"),
]


def ast_literal(node):
    if node is None:
        return None
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Field":
        for kw in node.keywords:
            if kw.arg == "default":
                return ast_literal(kw.value)
        return "(未指定)"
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
            return nxt.value.value.strip().split("\n")[0]
    return ""


def parameters(path, class_name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == class_name)
    result = {}
    for node in cls.body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        target = node.target
        if isinstance(node, ast.AnnAssign) and isinstance(target, ast.Name):
            name = target.id
            annotation = ast.unparse(node.annotation)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(target, ast.Name):
            name = target.id
            annotation = ""
        else:
            continue
        result[name] = {"name": name, "default": ast_literal(node.value), "type": annotation,
                        "line": node.lineno, "doc": field_doc(cls, node)}
    return result


def cpp_fields(path, class_name, selected):
    lines = path.read_text(encoding="utf-8").splitlines()
    starts = [i for i, line in enumerate(lines) if re.match(r"struct " + class_name + r"\b", line)]
    assert len(starts) == 1, (path, class_name, starts)
    start = starts[0]
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("};")), len(lines))
    result = {}
    for name in selected:
        hits = []
        pattern = re.compile(r"\b" + re.escape(name) + r"\s*=\s*([^;]+);(.*)$")
        for i in range(start, end):
            match = pattern.search(lines[i])
            if match:
                hits.append({"name": name, "default": match.group(1).strip(), "line": i + 1,
                             "doc": match.group(2).strip().removeprefix("//").strip()})
        assert len(hits) == 1, (path, class_name, name, hits)
        result[name] = hits[0]
    return result


def symbols_for(path):
    if path.suffix == ".py":
        tree = ast.parse(path.read_text(encoding="utf-8"))
        symbols = {}
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                symbols[node.name] = {"line": node.lineno, "end": node.end_lineno, "kind": type(node).__name__}
        return symbols
    if path.name == "server-context.cpp":
        text = path.read_text(encoding="utf-8")
        result = {}
        for name in ["update_slots", "pre_decode"]:
            m = re.search(r"^    void " + name + r"\(\)", text, re.M)
            assert m, (path, name)
            result[name] = {"line": text[:m.start()].count("\n") + 1, "kind": "method"}
        return result
    return {}


def main():
    facts = {"schema": 1, "repos": {}, "anchors": {}, "symbols": {}, "parameters": [], "structures": [], "conditionals": []}
    for project, spec in REPOS.items():
        repo = GIT / spec["dir"]
        commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        assert commit == spec["commit"], f"{project} HEAD {commit} != {spec['commit']}"
        facts["repos"][project] = {**spec, "folder": str(repo),
            "date": subprocess.check_output(["git", "-C", str(repo), "log", "-1", "--format=%cs"], text=True).strip()}
        for rel, items in ANCHORS[project].items():
            path = repo / rel
            text = path.read_text(encoding="utf-8")
            facts["symbols"][f"{project}:{rel}"] = symbols_for(path)
            facts["anchors"][f"{project}:{rel}"] = {}
            for key, pattern in items.items():
                matches = list(re.finditer(pattern, text, re.M))
                assert matches, f"Missing anchor: {project}/{rel}/{key}"
                match = matches[0]
                line = text[:match.start()].count("\n") + 1
                facts["anchors"][f"{project}:{rel}"][key] = {"project": project, "file": rel,
                    "line": line, "text": text.splitlines()[line - 1].strip()}
    cache = {}
    for project, rel, cls, name, category, meaning, note in PARAMETERS:
        path = GIT / REPOS[project]["dir"] / rel
        key = (str(path), cls)
        if key not in cache:
            cache[key] = cpp_fields(path, cls, [x[3] for x in PARAMETERS if x[0] == project and x[1] == rel and x[2] == cls]) if path.suffix == ".h" else parameters(path, cls)
        row = dict(cache[key][name])
        row.update({"project": project, "file": rel, "class": cls, "category": category, "meaning": meaning, "note": note})
        facts["parameters"].append(row)
    for project, rel, cls, names, description in STRUCTURES:
        path = GIT / REPOS[project]["dir"] / rel
        fields = instance_fields(path, cls) if rel.endswith("request.py") else dataclass_fields(path, cls)
        if cls == "EngineCoreRequest":
            fields.update(runtime_fields(path, cls))
        selected = []
        for name in names:
            assert name in fields, (cls, name)
            row = dict(fields[name])
            row.update({"file": rel, "project": project})
            selected.append(row)
        facts["structures"].append({"project": project, "name": cls, "file": rel, "description": description, "fields": selected})
        facts["symbols"].setdefault(f"{project}:{rel}", symbols_for(path))
    for project, rel, cls, name, category, meaning, note in PARAMETERS:
        if rel.endswith(".py"):
            facts["symbols"].setdefault(f"{project}:{rel}", symbols_for(GIT / REPOS[project]["dir"] / rel))
    conditional_path = GIT / "llama.cpp/tools/server/server-context.cpp"
    text = conditional_path.read_text(encoding="utf-8")
    define = re.search(r"^// #define DEBUG_TIMINGS$", text, re.M)
    ifdef = re.search(r"^#ifdef DEBUG_TIMINGS$", text, re.M)
    empty = re.search(r"^        scoped_timer\(int64_t &, int64_t &\) \{\}$", text, re.M)
    facts["conditionals"].append({"macro": "DEBUG_TIMINGS", "enabled": False, "basis": "define 被注释；默认启用 #else 的空 scoped_timer",
        "refs": [facts["anchors"]["llamacpp:tools/server/server-context.cpp"][k] for k in ["debug_commented", "debug_ifdef", "debug_else", "empty_timer", "debug_endif"]]})
    for project, cls, name, note in [
        ("vllm", "SchedulerConfig", "DEFAULT_MAX_NUM_BATCHED_TOKENS", "类常量；服务配置还会推导"),
        ("vllm", "SchedulerConfig", "DEFAULT_MAX_NUM_SEQS", "类常量；服务配置还会推导"),
        ("vllm", "CacheConfig", "DEFAULT_BLOCK_SIZE", "块大小默认常量；实际值需经构造解析"),
        ("vllm", "CacheConfig", "DEFAULT_GPU_MEMORY_UTILIZATION", "默认比例常量；某些扩展场景另取 1.0"),
    ]:
        path = GIT / "vllm/vllm/config" / ("scheduler.py" if cls == "SchedulerConfig" else "cache.py")
        row = parameters(path, cls)[name]
        row.update({"project": project, "file": str(path.relative_to(GIT / "vllm")), "class": cls, "note": note})
        facts.setdefault("constants", []).append(row)
    out = ROOT / "data/facts.json"
    out.write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"repos": len(facts["repos"]), "anchors": sum(map(len, facts["anchors"].values())),
        "parameters": len(facts["parameters"]), "structures": len(facts["structures"]),
        "conditionals": len(facts["conditionals"]), "output": str(out)}, ensure_ascii=False))


def runtime_fields(path, cls_name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == cls_name)
    conditional = next(n for n in cls.body if isinstance(n, ast.If))
    branch = next(n for n in conditional.orelse if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == "prompt_token_ids")
    return {branch.target.id: {"name": branch.target.id, "default": "(运行时声明；输入由引擎构造)",
        "type": ast.unparse(branch.annotation), "line": branch.lineno, "doc": "TYPE_CHECKING 的 else 分支，扫描器不假定条件恒真"}}


def instance_fields(path, cls_name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == cls_name)
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
    result = {}
    for node in ast.walk(fn):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        for target in targets:
            if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                result[target.attr] = {"name": target.attr, "default": ast.unparse(node.value),
                    "type": "instance assignment", "line": node.lineno, "doc": ""}
    return result


def dataclass_fields(path, cls_name):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    cls = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == cls_name)
    return {n.target.id: {"name": n.target.id, "default": ast_literal(n.value), "type": ast.unparse(n.annotation),
            "line": n.lineno, "doc": field_doc(cls, n)} for n in cls.body
            if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}


if __name__ == "__main__":
    main()
