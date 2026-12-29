#!/usr/bin/env python3
"""Build Qwen4 course facts from pinned online sources.

No repository clone and no model-binary download. GitHub files are read through
jsDelivr at an immutable commit; ModelScope reads are limited to the Hub API and
small allow-listed text/JSON artifacts. All line numbers and defaults are derived
at build time.
"""
from __future__ import annotations

import ast
import collections
import concurrent.futures
import datetime as dt
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
ASSETS_DIR = ROOT / "assets"
CACHE_DIR = ROOT / "tools" / ".cache"
MODEL_ID = "Qwen/Qwen4-35B-A3B"
MODEL_REV = "be841953a262e728c8cee0ce171d052a070ad512"
MS_API = "https://www.modelscope.cn/api/v1/models/Qwen/Qwen4-35B-A3B/repo/files"
MS_RESOLVE = f"https://www.modelscope.cn/models/{MODEL_ID}/resolve/{MODEL_REV}/"

BASELINES = {
    "modelscope": {
        "repo": "modelscope/modelscope",
        "version": "v1.40.3",
        "commit": "53525f503f795e6d7d941b42c075b48824b497d9",
    },
    "modelscope_hub": {
        "repo": "modelscope/modelscope_hub",
        "version": "v0.7.3",
        "commit": "e14ebbd785c2862198a05120821b948ff1d086de",
    },
    "transformers": {
        "repo": "huggingface/transformers",
        "version": "v5.27.1",
        "commit": "7c10499824af65dad91c0f7e0122ab6282d5994c",
    },
    "safetensors": {
        "repo": "safetensors/safetensors",
        "version": "v0.8.0",
        "commit": "a406ca3e7a90598be0cd05a50069cb9bf5ef6ba6",
    },
}

GH_FILES = {
    "ms_snapshot": (
        "modelscope",
        "modelscope/hub/snapshot_download.py",
    ),
    "hub_snapshot": (
        "modelscope_hub",
        "src/modelscope_hub/compat/snapshot_download.py",
    ),
    "auto_config": (
        "transformers",
        "src/transformers/models/auto/configuration_auto.py",
    ),
    "auto_tokenizer": (
        "transformers",
        "src/transformers/models/auto/tokenization_auto.py",
    ),
    "auto_processor": (
        "transformers",
        "src/transformers/models/auto/processing_auto.py",
    ),
    "auto_mappings": (
        "transformers",
        "src/transformers/models/auto/auto_mappings.py",
    ),
    "modeling_auto": (
        "transformers",
        "src/transformers/models/auto/modeling_auto.py",
    ),
    "modeling_utils": (
        "transformers",
        "src/transformers/modeling_utils.py",
    ),
    "dynamic_module": (
        "transformers",
        "src/transformers/dynamic_module_utils.py",
    ),
    "generation_config": (
        "transformers",
        "src/transformers/generation/configuration_utils.py",
    ),
    "generation_utils": (
        "transformers",
        "src/transformers/generation/utils.py",
    ),
    "qwen_config": (
        "transformers",
        "src/transformers/models/qwen4_moe/configuration_qwen4_moe.py",
    ),
    "qwen_model": (
        "transformers",
        "src/transformers/models/qwen4_moe/modeling_qwen4_moe.py",
    ),
    "safe_tensor": (
        "safetensors",
        "safetensors/src/tensor.rs",
    ),
}

MODEL_TEXT_FILES = [
    "README.md",
    "README-tokenizer.md",
    "config.json",
    "configuration.json",
    "generation_config.json",
    "preprocessor_config.json",
    "processor_config.json",
    "video_preprocessor_config.json",
    "tokenizer_config.json",
    "tokenizer-compat/tokenizer_config.json",
    "model.safetensors.index.json",
    "tokenization_qwen4.py",
    "encoding_qwen4.py",
    "processing_qwen4.py",
    "qwen4_detector.py",
]

JSON_MODEL_FILES = {
    "config.json",
    "configuration.json",
    "generation_config.json",
    "preprocessor_config.json",
    "processor_config.json",
    "video_preprocessor_config.json",
    "tokenizer_config.json",
    "tokenizer-compat/tokenizer_config.json",
    "model.safetensors.index.json",
}


def fetch(url: str) -> str:
    if ".safetensors" in url and not url.endswith("model.safetensors.index.json"):
        raise RuntimeError(f"Refusing model weight download: {url}")
    if url.endswith("tiktoken.model") or url.endswith("tokenizer.json"):
        raise RuntimeError(f"Refusing binary/large tokenizer download: {url}")

    # Every URL contains an immutable model revision or source commit. Cache only
    # these small text responses so a transient proxy failure does not discard a
    # whole batch of successful reads. The cache is never used for model binary.
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / (hashlib.sha256(url.encode("utf-8")).hexdigest() + ".txt")
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")

    req = urllib.request.Request(url, headers={"User-Agent": "qwen4-course-fact-builder/1.0"})
    errors = []
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                text = response.read().decode("utf-8")
            cache_path.write_text(text, encoding="utf-8")
            return text
        except (urllib.error.URLError, TimeoutError, UnicodeDecodeError) as exc:
            errors.append(f"attempt {attempt}: {exc}")
    raise RuntimeError(f"Failed to read pinned text source {url}: " + " | ".join(errors))


def gh_url(source_key: str) -> str:
    baseline_key, path = GH_FILES[source_key]
    baseline = BASELINES[baseline_key]
    return f"https://cdn.jsdelivr.net/gh/{baseline['repo']}@{baseline['commit']}/{path}"


def line_of(text: str, needle: str, occurrence: int = 1) -> int:
    start = -1
    for _ in range(occurrence):
        start = text.find(needle, start + 1)
        if start < 0:
            raise ValueError(f"Cannot find {needle!r} occurrence {occurrence}")
    return text.count("\n", 0, start) + 1


def symbol_node(text: str, symbol: str):
    tree = ast.parse(text)
    if "." in symbol:
        class_name, method_name = symbol.split(".", 1)
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name == class_name:
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name == method_name:
                        return child
        raise ValueError(f"Cannot find method {symbol}")
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == symbol:
            return node
    raise ValueError(f"Cannot find symbol {symbol}")


def class_defaults(text: str, class_name: str) -> dict:
    tree = ast.parse(text)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            result = {}
            for child in node.body:
                if isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
                    try:
                        result[child.target.id] = ast.literal_eval(child.value)
                    except (ValueError, TypeError):
                        result[child.target.id] = ast.get_source_segment(text, child.value)
            return result
    raise ValueError(f"No config class {class_name}")


def instance_defaults(text: str, class_name: str) -> dict:
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            for method in node.body:
                if isinstance(method, ast.FunctionDef) and method.name == "__init__":
                    result = {}
                    for child in ast.walk(method):
                        if isinstance(child, ast.Assign):
                            for target in child.targets:
                                if (
                                    isinstance(target, ast.Attribute)
                                    and isinstance(target.value, ast.Name)
                                    and target.value.id == "self"
                                ):
                                    value_node = child.value
                                    if (
                                        isinstance(value_node, ast.Call)
                                        and isinstance(value_node.func, ast.Attribute)
                                        and value_node.func.attr == "pop"
                                        and len(value_node.args) >= 2
                                    ):
                                        value_node = value_node.args[1]
                                    try:
                                        result[target.attr] = ast.literal_eval(value_node)
                                    except (ValueError, TypeError):
                                        pass
                    return result
    raise ValueError(f"No instance defaults for {class_name}")


def return_dict_defaults(text: str, function_name: str) -> dict:
    node = symbol_node(text, function_name)
    for child in ast.walk(node):
        if isinstance(child, ast.Return) and isinstance(child.value, ast.Dict):
            try:
                return ast.literal_eval(child.value)
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Defaults in {function_name} are not literal") from exc
    raise ValueError(f"No literal return dict in {function_name}")


def function_defaults(text: str, function_name: str) -> dict:
    node = symbol_node(text, function_name)
    args = node.args.args
    defaults = [None] * (len(args) - len(node.args.defaults)) + list(node.args.defaults)
    result = {}
    for arg, default in zip(args, defaults):
        if arg.arg == "self":
            continue
        if default is None:
            result[arg.arg] = "__required__"
        else:
            try:
                result[arg.arg] = ast.literal_eval(default)
            except (ValueError, TypeError):
                result[arg.arg] = ast.get_source_segment(text, default)
    for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults):
        if default is None:
            result[arg.arg] = "__required__"
        else:
            try:
                result[arg.arg] = ast.literal_eval(default)
            except (ValueError, TypeError):
                result[arg.arg] = ast.get_source_segment(text, default)
    return result


def nested_get(obj, path):
    cur = obj
    for part in path:
        cur = cur[part]
    return cur


def short_value(value, limit=120):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def file_role(path: str) -> dict:
    name = path.rsplit("/", 1)[-1]
    if path.startswith("tokenizer-compat/"):
        roles = {
            "tokenizer.json": ("兼容分词", "TokenizersBackend 的序列化分词器", "AutoTokenizer(subfolder='tokenizer-compat')"),
            "vocab.json": ("兼容分词", "BPE token→ID 词表", "慢速/兼容分词加载路径"),
            "merges.txt": ("兼容分词", "BPE 合并规则及优先级", "BPE 构造过程"),
            "tokenizer_config.json": ("兼容分词", "TokenizersBackend 配置、特殊 token、响应模板", "AutoTokenizer(subfolder=...)"),
            "chat_template.jinja": ("兼容分词", "Jinja 对话模板；只保证文本兼容", "apply_chat_template"),
        }
        category, purpose, reader = roles.get(name, ("兼容分词", "兼容文件", "兼容加载路径"))
        return {"category": category, "purpose": purpose, "reader": reader, "risk": "与参考分词器的 token IDs 可能不同", "cite": "model_card_tokenizer"}
    if name.endswith(".safetensors") and name.startswith("model-"):
        return {"category": "权重数据", "purpose": "一个物理权重分片；内部含 JSON Header 与连续张量字节区", "reader": "Transformers 分片加载 + Safetensors", "risk": "只改文件名不会改写 index 或张量名", "cite": "safe_read_metadata"}
    if name == "model.safetensors.index.json":
        return {"category": "权重索引", "purpose": "weight_map 将逻辑张量名路由到物理分片；metadata 记录总张量字节数", "reader": "_get_resolved_checkpoint_files / 分片加载", "risk": "它不是权重，也不包含每个张量的 shape/dtype 表", "cite": "checkpoint_files"}
    fixed = {
        "config.json": ("模型结构", "多模态顶层配置 + text_config + vision_config", "AutoConfig.from_pretrained", "库类默认值会被这里的显式值覆盖", "auto_config"),
        "configuration.json": ("平台元数据", "本样本只声明 task=image-text-to-text", "ModelScope 平台元数据；不是 AutoConfig 的 CONFIG_NAME", "不要与 config.json 混用", "model_configuration"),
        "generation_config.json": ("生成默认", "采样与停止 token 的仓库默认值", "GenerationConfig.from_pretrained / generate", "请求或 generate 参数仍可覆盖", "generation_from"),
        "tokenizer_config.json": ("参考分词", "Qwen4Tokenizer 声明、特殊 token、auto_map", "AutoTokenizer.from_pretrained", "auto_map 指向仓库 Python；需审慎处理 trust_remote_code", "auto_tokenizer"),
        "tiktoken.model": ("参考分词", "原始 BPE  ranks 数据；本教程只读取在线元数据，不读取二进制内容", "tokenization_qwen4 / tiktoken", "不是 tokenizer.json", "custom_tokenizer"),
        "tokenization_qwen4.py": ("参考分词", "Qwen4Tokenizer 的 Transformers 适配层", "AutoTokenizer 动态模块加载", "可执行 Python，属于信任边界", "custom_tokenizer"),
        "encoding_qwen4.py": ("参考分词", "消息编码、控制 token 与解析协议", "tokenization_qwen4 调用", "协议逻辑不是权重", "custom_encoding"),
        "qwen4_detector.py": ("参考分词", "编码协议辅助检测/解析代码", "encoding_qwen4 调用", "可执行 Python，属于信任边界", "custom_detector"),
        "processor_config.json": ("多模态处理", "声明 Qwen4VLProcessor 与 AutoProcessor auto_map", "AutoProcessor.from_pretrained 首先检查 PROCESSOR_NAME", "会进入动态代码分支", "auto_processor_remote"),
        "preprocessor_config.json": ("多模态处理", "图像 resize、patch、归一化与图像处理器类型", "AutoProcessor / 图像处理器", "size 是面积约束配置，不是直接固定宽高", "auto_processor"),
        "video_preprocessor_config.json": ("多模态处理", "视频帧处理的尺寸、patch 与视频处理器类型", "AutoProcessor / 视频处理器", "图片与视频的 size 实际值不同", "auto_processor"),
        "processing_qwen4.py": ("多模态处理", "Qwen4VLProcessor 参考实现", "AutoProcessor 动态模块加载", "可执行 Python，属于信任边界", "auto_processor_remote"),
        "README-tokenizer.md": ("文档", "参考分词协议、Processor 和兼容模式说明", "读者/运维", "兼容模式不是 bit-level 等价", "model_card_tokenizer"),
        "README.md": ("文档", "模型卡、架构参数、部署与采样建议", "读者/运维", "建议采样值与 generation_config 默认值不是同一概念", "model_card_overview"),
        "LICENSE": ("许可", "Apache-2.0 许可文本", "读者/法务", "权重可用不等于可省略许可证义务", "model_files_api"),
        ".gitattributes": ("仓库元数据", "Git/LFS 与文本属性", "Git 客户端", "不是模型结构配置", "model_files_api"),
    }
    if name in fixed:
        category, purpose, reader, risk, cite = fixed[name]
        return {"category": category, "purpose": purpose, "reader": reader, "risk": risk, "cite": cite}
    return {"category": "其他", "purpose": "仓库文件", "reader": "未在源码中确认", "risk": "未在源码中确认", "cite": "model_files_api"}


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    jobs = {f"gh:{key}": gh_url(key) for key in GH_FILES}
    jobs.update({f"model:{name}": MS_RESOLVE + name for name in MODEL_TEXT_FILES})
    jobs["api:root"] = MS_API + "?" + urllib.parse.urlencode({"Revision": MODEL_REV, "Root": ""})
    jobs["api:compat"] = MS_API + "?" + urllib.parse.urlencode({"Revision": MODEL_REV, "Root": "tokenizer-compat"})

    fetched = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        future_map = {pool.submit(fetch, url): key for key, url in jobs.items()}
        for future in concurrent.futures.as_completed(future_map):
            key = future_map[future]
            fetched[key] = future.result()
            print(f"read {key}: {len(fetched[key])} chars")

    gh = {key: fetched[f"gh:{key}"] for key in GH_FILES}
    model_text = {name: fetched[f"model:{name}"] for name in MODEL_TEXT_FILES}
    model_json = {name: json.loads(model_text[name]) for name in JSON_MODEL_FILES}
    root_api = json.loads(fetched["api:root"])
    compat_api = json.loads(fetched["api:compat"])
    if not root_api.get("Success") or not compat_api.get("Success"):
        raise RuntimeError("ModelScope file API failed")

    citations = {}

    def add_gh_citation(key, source_key, needle=None, symbol=None, occurrence=1):
        baseline_key, path = GH_FILES[source_key]
        baseline = BASELINES[baseline_key]
        text = gh[source_key]
        if symbol:
            line = symbol_node(text, symbol).lineno
            label = symbol
        elif needle:
            line = line_of(text, needle, occurrence)
            label = needle.strip()
        else:
            raise ValueError("needle or symbol required")
        quote = text.splitlines()[line - 1].strip()
        citations[key] = {
            "kind": "源码明确实现" if source_key not in {"qwen_config"} else "源码明确实现/文档注释",
            "path": path,
            "line": line,
            "symbol": label,
            "loc": f"{path}:{line}",
            "quote": quote,
            "url": f"https://github.com/{baseline['repo']}/blob/{baseline['commit']}/{path}#L{line}",
            "commit": baseline["commit"],
        }

    def add_model_citation(key, path, needle, occurrence=1, kind="模型文件明确内容"):
        text = model_text[path]
        line = line_of(text, needle, occurrence)
        citations[key] = {
            "kind": kind,
            "path": path,
            "line": line,
            "symbol": needle.strip(),
            "loc": f"{path}:{line}",
            "quote": text.splitlines()[line - 1].strip(),
            "url": MS_RESOLVE + path,
            "commit": MODEL_REV,
        }

    citations["model_files_api"] = {
        "kind": "ModelScope API 明确返回",
        "path": "ModelScope API",
        "line": None,
        "symbol": "Data.Files",
        "loc": "ModelScope API:Data.Files",
        "quote": f"Revision={MODEL_REV}",
        "url": jobs["api:root"],
        "commit": MODEL_REV,
    }

    add_gh_citation("ms_snapshot", "ms_snapshot", symbol="snapshot_download")
    add_gh_citation("ms_workers", "ms_snapshot", needle="max_workers=max_workers if max_workers is not None else 4")
    add_gh_citation("ms_delegates", "ms_snapshot", needle="return _compat_snapshot_download(")
    add_gh_citation("hub_patterns", "hub_snapshot", needle="include = _normalize_pattern(allow_patterns)")
    add_gh_citation("hub_download", "hub_snapshot", needle="result = api.download_repo(")
    add_gh_citation("hub_offline", "hub_snapshot", symbol="_offline_snapshot")
    add_gh_citation("auto_config", "auto_config", symbol="AutoConfig.from_pretrained")
    add_gh_citation("auto_config_dict", "auto_config", needle="config_dict, unused_kwargs = PreTrainedConfig.get_config_dict")
    add_gh_citation("auto_config_mapping", "auto_config", needle="config_class = CONFIG_MAPPING[config_dict")
    add_gh_citation("auto_tokenizer", "auto_tokenizer", symbol="AutoTokenizer.from_pretrained")
    add_gh_citation("auto_processor", "auto_processor", needle="processor_config_file = cached_file")
    add_gh_citation("auto_processor_remote", "auto_processor", needle="if has_remote_code and trust_remote_code and not explicit_local_code:")
    add_gh_citation("dynamic_module", "dynamic_module", symbol="get_class_from_dynamic_module")
    add_gh_citation("trust_remote", "dynamic_module", symbol="resolve_trust_remote_code")
    add_gh_citation("model_from", "modeling_utils", symbol="PreTrainedModel.from_pretrained")
    add_gh_citation("checkpoint_files", "modeling_utils", symbol="_get_resolved_checkpoint_files")
    add_gh_citation("load_state", "modeling_utils", symbol="load_state_dict")
    add_gh_citation("generation_from", "generation_config", symbol="GenerationConfig.from_pretrained")
    add_gh_citation("generation_fallback", "generation_config", symbol="GenerationConfig._get_default_generation_params")
    add_gh_citation("generate", "generation_utils", symbol="GenerationMixin.generate")
    add_gh_citation("full_attention_norm", "qwen_config", needle='"indexed_attention" if layer == "full_attention" else layer')
    add_gh_citation("mtp_compat", "qwen_config", needle='self.num_mtp_layers = kwargs.get("mtp_num_hidden_layers")')
    add_gh_citation("split_ngram_doc", "qwen_config", needle="Loading concatenates the shards into a")
    add_gh_citation("qwen_decoder", "qwen_model", symbol="Qwen4MoeTextDecoderLayer.forward")
    add_gh_citation("qwen_text_forward", "qwen_model", symbol="Qwen4MoeTextModel.forward")
    add_gh_citation("gdn", "qwen_model", symbol="Qwen4MoeTextGatedDeltaNet.forward")
    add_gh_citation("gdn_decode", "qwen_model", needle="core_attn_out, last_recurrent_state = torch_recurrent_gated_delta_rule(")
    add_gh_citation("gdn_prefill", "qwen_model", needle="chunked_attn_out, chunked_last_recurrent_state = torch_chunk_gated_delta_rule(")
    add_gh_citation("qsa_indexer", "qwen_model", symbol="Qwen4MoeTextQSAIndexer.forward")
    add_gh_citation("qsa_compress", "qwen_model", needle="k = self.k_layernorm(keys.float().mean(dim=2).to(k.dtype))")
    add_gh_citation("qsa_select", "qwen_model", needle="return select_compression_indices(scores, attention_mask, self.token_budget")
    add_gh_citation("qsa_mask", "qwen_model", needle="attention_mask = build_attention_mask_from_topk(")
    add_gh_citation("moe_router", "qwen_model", symbol="Qwen4MoeTextTopKRouter.forward")
    add_gh_citation("moe_shared", "qwen_model", needle="expert_output = expert_output + shared_expert_output")
    add_gh_citation("ngram_init", "qwen_model", symbol="Qwen4MoeTextNGramEmbedding.__init__")
    add_gh_citation("ngram_forward", "qwen_model", symbol="Qwen4MoeTextNGramEmbedding.forward")
    add_gh_citation("ngram_device", "qwen_model", needle="execution_device = (")
    add_gh_citation("ple", "qwen_model", symbol="Qwen4MoeTextPLELayer.forward")
    add_gh_citation("residual", "qwen_model", symbol="Qwen4MoeTextGatedResidual.forward")
    add_gh_citation("multimodal", "qwen_model", symbol="Qwen4MoeForConditionalGeneration.forward")
    add_gh_citation("safe_read_metadata", "safe_tensor", needle="pub fn read_metadata(buffer:")
    add_gh_citation("safe_header_limit", "safe_tensor", needle="const MAX_HEADER_SIZE")
    add_gh_citation("safe_validate", "safe_tensor", needle="fn validate(&self)")
    add_gh_citation("safe_offsets", "safe_tensor", needle="return Err(SafeTensorError::InvalidOffset")
    add_gh_citation("safe_deserialize", "safe_tensor", needle="pub fn deserialize(buffer:")

    add_model_citation("model_card_overview", "README.md", "Number of Parameters: 35B with 3B activated")
    add_model_citation("model_card_layout", "README.md", "Hidden Layout: 10 ×")
    add_model_citation("model_card_experts", "README.md", "Number of Activated Experts: 8 Routed + 1 Shared")
    add_model_citation("model_card_tokenizer", "README.md", "resulting token IDs can be different")
    add_model_citation("model_card_trust", "README.md", "trust_remote_code=True")
    add_model_citation("model_card_sampling", "README.md", "Thinking Mode: `temperature=1.0`")
    add_model_citation("model_configuration", "configuration.json", '"task"')
    add_model_citation("custom_tokenizer", "tokenization_qwen4.py", "class Qwen4Tokenizer")
    add_model_citation("custom_encoding", "encoding_qwen4.py", "class Qwen4ChatEncoder")
    add_model_citation("custom_detector", "qwen4_detector.py", "class ")

    config = model_json["config.json"]
    generation = model_json["generation_config.json"]
    qwen_defaults = class_defaults(gh["qwen_config"], "Qwen4MoeTextConfig")
    generation_defaults = instance_defaults(gh["generation_config"], "GenerationConfig")
    generation_defaults.update(return_dict_defaults(gh["generation_config"], "GenerationConfig._get_default_generation_params"))
    ms_defaults = function_defaults(gh["ms_snapshot"], "snapshot_download")
    hub_defaults = function_defaults(gh["hub_snapshot"], "snapshot_download")

    parameters = []

    def add_arch_param(name, path, flags, why, mistake):
        field = path[-1]
        actual = nested_get(config, path)
        lib_default = qwen_defaults.get(field, "未在源码中确认")
        default_line = None
        try:
            default_line = symbol_node(gh["qwen_config"], "Qwen4MoeTextConfig").lineno
            default_line = line_of(gh["qwen_config"], f"{field}:", 1)
        except ValueError:
            pass
        actual_line = line_of(model_text["config.json"], f'"{field}":')
        parameters.append({
            "name": ".".join(path),
            "scope": "模型结构",
            "library_default": short_value(lib_default),
            "actual": short_value(actual),
            "flags": flags,
            "why": why,
            "mistake": mistake,
            "loc": f"configuration_qwen4_moe.py:{default_line or 'Qwen4MoeTextConfig'} + config.json:{actual_line}",
            "url": citations["full_attention_norm"]["url"] if field == "layer_types" else MS_RESOLVE + "config.json",
        })

    arch_specs = [
        (("text_config", "num_hidden_layers"), ["影响大"], "决定 Decoder Layer 数量；本样本 40 层。", "不能只按名字中的 35B 反推层数。"),
        (("text_config", "max_position_embeddings"), ["影响大", "易误解"], "位置配置上界；本样本为 1,048,576。", "库默认 32768 不是本模型实际上限，也不代表任何硬件都能跑百万上下文。"),
        (("text_config", "num_experts"), ["影响大", "易误解"], "每层路由专家总数；本样本 256。", "库默认 512 会被仓库覆盖。"),
        (("text_config", "num_experts_per_tok"), ["影响大", "常调"], "每 token 选择的 routed experts 数；本样本 8，另有 shared expert。", "8 不包含 shared expert，不能写成总共只激活 8 个。"),
        (("text_config", "hc_count"), ["影响大"], "门控残差的分支数；本样本 4。", "不是 attention head 数。"),
        (("text_config", "hc_lowrank"), ["易误解"], "门控残差输入混合器的瓶颈秩；本样本 256。", "库默认 320 与仓库实际值不同。"),
        (("text_config", "indexer_budget"), ["影响大", "易误解"], "QSA 选择预算；本样本 2048 tokens，配合 compress_ratio=4 得 512 blocks。", "不是普通 KV cache 长度上限。"),
        (("text_config", "indexer_compress_ratio"), ["影响大"], "QSA 每个压缩 block 的连续 key 数。", "不是量化压缩率。"),
        (("text_config", "ngram_size"), ["易误解"], "最大 n-gram 阶数；3 表示 bigram + trigram。", "不是只查三元组。"),
        (("text_config", "heads_per_ngram"), ["影响大"], "每个 n-gram 阶数的独立 hash heads 数。", "与 self-attention heads 不是一回事。"),
        (("text_config", "ngram_vocab_size_base"), ["影响大", "易误解"], "派生各 hash head 质数词表的基数；本样本 10,000,000。", "库默认 20,000,000，且最终每 head 大小还要经质数与 padding 计算。"),
        (("text_config", "split_ngram_parts"), ["易误解"], "每个 PLE N-gram embedding 在 checkpoint 中的逻辑 shard 数。", "128 个逻辑张量不等于 128 个物理文件。"),
        (("text_config", "ple_layer_ids"), ["易误解"], "使用 PLE 的 1-based Decoder Layer 列表；本样本只有第 2 层。", "不是 0-based Python 下标。"),
        (("text_config", "mtp_num_hidden_layers"), ["易误解"], "旧配置键，经 __post_init__ 映射到 num_mtp_layers。", "新类字段名与仓库旧键不同。"),
    ]
    for path, flags, why, mistake in arch_specs:
        add_arch_param(path[-1], path, flags, why, mistake)

    for field in ["do_sample", "temperature", "top_p", "top_k", "eos_token_id", "pad_token_id"]:
        actual = generation.get(field, "未在仓库中设置")
        lib_default = generation_defaults.get(field, "未在源码中确认")
        actual_line = line_of(model_text["generation_config.json"], f'"{field}":')
        flags = ["常调"] if field in {"do_sample", "temperature", "top_p", "top_k"} else ["影响大", "易误解"]
        parameters.append({
            "name": field,
            "scope": "生成默认",
            "library_default": short_value(lib_default),
            "actual": short_value(actual),
            "flags": flags,
            "why": "仓库级 generate 默认；调用方显式参数优先。库列展示 v5.27.1 的生成循环回退值。",
            "mistake": "v5.27.1 未显式设置的字段先为 None，再在生成阶段应用回退默认；官方推荐值也不等于仓库 JSON 默认值。",
            "loc": f"generation/configuration_utils.py:{citations['generation_fallback']['line']} + generation_config.json:{actual_line}",
            "url": citations["generation_fallback"]["url"],
        })

    for field in ["revision", "local_dir", "cache_dir", "local_files_only", "allow_patterns", "ignore_patterns", "max_workers"]:
        declared = ms_defaults.get(field, "未在源码中确认")
        effective = hub_defaults.get(field, declared)
        if field == "max_workers":
            effective = 4
        parameters.append({
            "name": field,
            "scope": "ModelScope 下载",
            "library_default": short_value(declared),
            "actual": short_value(effective),
            "flags": ["影响大"] if field in {"revision", "local_files_only", "max_workers"} else ["常调"],
            "why": "snapshot_download 公共包装层保留旧签名，再委托 modelscope-hub。",
            "mistake": "revision=None 不是内容固定；生产与复现实验应固定 commit。allow_patterns 优先于旧别名。",
            "loc": citations["ms_workers"]["loc"] if field == "max_workers" else citations["ms_snapshot"]["loc"],
            "url": citations["ms_workers"]["url"] if field == "max_workers" else citations["ms_snapshot"]["url"],
        })

    recommendations = {}
    readme = model_text["README.md"]
    for mode, marker in [("thinking", "Thinking Mode:"), ("non_thinking", "Non-thinking Mode:")]:
        line = next(x for x in readme.splitlines() if marker in x and "temperature=" in x)
        values = {}
        for key, value in re.findall(r"`([a-z_]+)=([0-9.]+)`", line):
            values[key] = float(value) if "." in value else int(value)
        recommendations[mode] = values

    files = []
    for item in root_api["Data"]["Files"] + compat_api["Data"]["Files"]:
        if item.get("Type") != "blob":
            continue
        entry = {
            "path": item["Path"],
            "size": int(item["Size"]),
            "sha256": item.get("Sha256", ""),
            "revision": item.get("Revision", ""),
            "is_lfs": bool(item.get("IsLFS")),
        }
        entry.update(file_role(item["Path"]))
        files.append(entry)
    files.sort(key=lambda x: x["path"])

    index = model_json["model.safetensors.index.json"]
    weight_map = index["weight_map"]
    weight_files = [f for f in files if f["path"].startswith("model-") and f["path"].endswith(".safetensors")]
    physical_weight_bytes = sum(f["size"] for f in weight_files)
    ngram_keys = [k for k in weight_map if ".ngram_embedding.shard_" in k]
    mtp_keys = [k for k in weight_map if k.startswith("mtp.")]
    visual_keys = [k for k in weight_map if ".visual." in k or k.startswith("visual.")]
    shard_counts = collections.Counter(weight_map.values())
    layer_types_raw = config["text_config"]["layer_types"]
    ple_layers = set(config["text_config"]["ple_layer_ids"])
    layers = []
    for i, raw in enumerate(layer_types_raw, 1):
        effective = "indexed_attention" if raw == "full_attention" else raw
        layers.append({"layer": i, "raw": raw, "effective": effective, "ple": i in ple_layers})

    sample_patterns = {
        "GDN": "model.language_model.layers.0.linear_attn",
        "QSA": "model.language_model.layers.3.self_attn",
        "MoE": "model.language_model.layers.0.mlp",
        "PLE/N-gram": "model.language_model.layers.1.ple",
        "Vision": "model.visual",
        "MTP": "mtp.",
    }
    tensor_samples = []
    for label, prefix in sample_patterns.items():
        match = next(((k, v) for k, v in weight_map.items() if k.startswith(prefix)), None)
        if match:
            tensor_samples.append({"group": label, "tensor": match[0], "shard": match[1]})

    config_browser = {
        name: model_json[name]
        for name in [
            "config.json",
            "configuration.json",
            "generation_config.json",
            "preprocessor_config.json",
            "processor_config.json",
            "video_preprocessor_config.json",
            "tokenizer_config.json",
            "tokenizer-compat/tokenizer_config.json",
        ]
    }

    facts = {
        "meta": {
            "title": "Qwen4 模型包解剖课",
            "subtitle": "从 ModelScope 文件树到 GDN + QSA + MoE 的一次完整加载",
            "model_id": MODEL_ID,
            "model_revision": MODEL_REV,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "method": "在线固定版本读取；AST/JSON 脚本生成；未下载权重、未克隆仓库",
            "baselines": BASELINES,
            "reader": "会 C 与 Linux 命令行，但未接触过模型仓库格式、Transformers 自动加载、MoE、混合注意力与多模态 Processor 的读者",
            "selection_criteria": "影响大=改变结构、资源或正确性；常调=下载/生成时经常覆盖；易误解=库默认与仓库实际不同、名称相似或逻辑/物理边界易混淆。",
        },
        "summary": {
            "file_count": len(files),
            "weight_file_count": len(weight_files),
            "physical_weight_bytes": physical_weight_bytes,
            "physical_weight_gb": round(physical_weight_bytes / 1e9, 3),
            "physical_weight_gib": round(physical_weight_bytes / (1024 ** 3), 3),
            "index_total_size": int(index["metadata"]["total_size"]),
            "index_total_gb": round(index["metadata"]["total_size"] / 1e9, 3),
            "tensor_count": len(weight_map),
            "ngram_logical_shards": len(ngram_keys),
            "mtp_tensors": len(mtp_keys),
            "visual_tensors": len(visual_keys),
            "linear_layers": sum(x["effective"] == "linear_attention" for x in layers),
            "qsa_layers": sum(x["effective"] == "indexed_attention" for x in layers),
            "ple_layers": sorted(ple_layers),
            "index_header_overhead_bytes": physical_weight_bytes - int(index["metadata"]["total_size"]),
        },
        "files": files,
        "parameters": parameters,
        "recommendations": recommendations,
        "config_browser": config_browser,
        "layers": layers,
        "tensor_samples": tensor_samples,
        "shard_counts": dict(sorted(shard_counts.items())),
        "citations": citations,
        "source_manifest": [
            {
                "key": key,
                "repo": BASELINES[baseline_key]["repo"],
                "commit": BASELINES[baseline_key]["commit"],
                "path": path,
                "retrieved_from": gh_url(key),
            }
            for key, (baseline_key, path) in GH_FILES.items()
        ],
        "unconfirmed": [
            "未在源码中确认：仅凭目录无法推出 vLLM/SGLang 的进程、线程、QoS 或生产限流模型。",
            "未在源码中确认：未读取 33 个 Safetensors 的实体 Header，因此不报告逐张量 shape/dtype；页面中的张量名和物理位置来自 index.json。",
            "推断：physical_weight_bytes - index.metadata.total_size 包含各分片 Header 等物理封装差异，不能全部等同为某一种固定开销。",
            "未在源码中确认：configuration.json 在此样本只有 task 字段；本教程不声称 Transformers AutoConfig 会读取它。",
        ],
    }

    out = json.dumps(facts, ensure_ascii=False, indent=2)
    (DATA_DIR / "facts.json").write_text(out + "\n", encoding="utf-8")
    (ASSETS_DIR / "data.js").write_text("window.QWEN4_FACTS = " + out + ";\n", encoding="utf-8")
    print(json.dumps(facts["summary"], ensure_ascii=False, indent=2))
    print(f"parameters={len(parameters)} files={len(files)} citations={len(citations)}")
    print(f"wrote {DATA_DIR / 'facts.json'}")
    print(f"wrote {ASSETS_DIR / 'data.js'}")


if __name__ == "__main__":
    main()
