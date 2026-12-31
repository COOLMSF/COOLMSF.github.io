#!/usr/bin/env python3
"""静态扫描 Agent 记忆课程的三个固定仓库（Letta 0.16.8 / mem0 2.2.1 / Graphiti 1.0.1），
生成课程所需的全部结构性事实（符号行号、参数默认值、结构体字段、记忆工具清单）。
不执行被扫描仓库的代码，不手抄行号或默认值。输出 data/facts.json。
"""
import ast
import json
import os
import re
from pathlib import Path

HOME = Path(os.path.expanduser("~"))
GITROOT = {
    "letta": HOME / "git" / "letta",
    "mem0": HOME / "git" / "mem0",
    "graphiti": HOME / "git" / "graphiti",
}
# 路径前缀 -> 实际源码根目录
REPOS = {
    "letta": GITROOT["letta"] / "letta",
    "lettaroot": GITROOT["letta"],
    "mem0": GITROOT["mem0"] / "mem0",
    "mem0root": GITROOT["mem0"],
    "mem0server": GITROOT["mem0"] / "server",
    "mem0cli": GITROOT["mem0"] / "cli" / "python" / "src" / "mem0_cli",
    "graphiti": GITROOT["graphiti"] / "graphiti_core",
    "graphitipro": GITROOT["graphiti"],
    "graphitimcp": GITROOT["graphiti"] / "mcp_server" / "src",
    "graphitiserver": GITROOT["graphiti"] / "server" / "graph_service",
}
OUT = Path(__file__).resolve().parents[1] / "data" / "facts.json"

# 仓库基线：Letta 取 tag 0.16.8（2026-10-18 的 main tarball 只含文档，无源码）；
# mem0 / graphiti 取 2026-12-31 下载时的默认分支 HEAD。数值与 ~/git/_dl/shas.txt 及 GitHub API 一致。
BASELINE = {
    "letta": {
        "commit": "1131535", "full_commit": "1131535716e8a31c9a437f8695e25ac98f203a24",
        "date": "2026-05-14", "ref": "tag 0.16.8",
    },
    "mem0": {
        "commit": "01e7109", "full_commit": "01e71093f862b7a76d83384433f7be3a955da06e",
        "date": "2026-12-16", "ref": "main",
    },
    "graphiti": {
        "commit": "2ad73f9", "full_commit": "2ad73f9fe5283c38e954e6653fe0c7f8bf77783e",
        "date": "2026-12-31", "ref": "main",
    },
}


def read(repo, rel):
    p = REPOS[repo] / rel
    return p.read_text(encoding="utf-8", errors="replace")


def split_prefix(path):
    repo, _, rel = path.partition("/")
    if repo not in REPOS:
        raise ValueError(f"unknown repo prefix: {path}")
    return repo, rel


# ---------------------------------------------------------------- symbols
SYMBOL_FILES = [
    # ---- Letta
    "letta/agents/letta_agent.py",
    "letta/agents/letta_agent_v2.py",
    "letta/agents/letta_agent_v3.py",
    "letta/agents/base_agent.py",
    "letta/agents/agent_loop.py",
    "letta/agents/helpers.py",
    "letta/functions/function_sets/base.py",
    "letta/services/summarizer/summarizer.py",
    "letta/services/summarizer/summarizer_config.py",
    "letta/services/summarizer/thresholds.py",
    "letta/services/summarizer/compact.py",
    "letta/services/summarizer/self_summarizer.py",
    "letta/services/summarizer/summarizer_sliding_window.py",
    "letta/services/summarizer/summarizer_all.py",
    "letta/services/summarizer/enums.py",
    "letta/services/context_window_calculator/context_window_calculator.py",
    "letta/services/context_window_calculator/token_counter.py",
    "letta/services/passage_manager.py",
    "letta/services/archive_manager.py",
    "letta/services/agent_manager.py",
    "letta/services/block_manager.py",
    "letta/services/block_manager_git.py",
    "letta/services/message_manager.py",
    "letta/services/tool_executor/core_tool_executor.py",
    "letta/services/tool_executor/tool_execution_manager.py",
    "letta/services/tool_executor/sandbox_tool_executor.py",
    "letta/services/tool_executor/tool_executor_base.py",
    "letta/schemas/memory.py",
    "letta/schemas/block.py",
    "letta/schemas/enums.py",
    "letta/settings.py",
    "letta/constants.py",
    "letta/groups/sleeptime_multi_agent_v4.py",
    "letta/server/rest_api/app.py",
    "letta/server/rest_api/routers/v1/agents.py",
    "letta/server/rest_api/routers/v1/chat_completions.py",
    "letta/server/rest_api/routers/v1/blocks.py",
    "letta/server/rest_api/routers/v1/messages.py",
    "letta/server/server.py",
    "letta/cli/cli.py",
    "letta/main.py",
    # ---- mem0
    "mem0/memory/main.py",
    "mem0/memory/storage.py",
    "mem0/memory/base.py",
    "mem0/configs/base.py",
    "mem0/configs/prompts.py",
    "mem0/configs/enums.py",
    "mem0/vector_stores/configs.py",
    "mem0/vector_stores/base.py",
    "mem0/vector_stores/qdrant.py",
    "mem0/llms/configs.py",
    "mem0/llms/openai.py",
    "mem0/embeddings/configs.py",
    "mem0/embeddings/openai.py",
    "mem0/reranker/base.py",
    "mem0/utils/scoring.py",
    "mem0/utils/entity_extraction.py",
    "mem0/utils/factory.py",
    "mem0/utils/lemmatization.py",
    "mem0/client/main.py",
    "mem0/client/project.py",
    # ---- Graphiti
    "graphiti/graphiti.py",
    "graphiti/nodes.py",
    "graphiti/edges.py",
    "graphiti/helpers.py",
    "graphiti/graph_queries.py",
    "graphiti/graphiti_types.py",
    "graphiti/search/search.py",
    "graphiti/search/search_config.py",
    "graphiti/search/search_config_recipes.py",
    "graphiti/search/search_filters.py",
    "graphiti/search/search_utils.py",
    "graphiti/search/search_utils_helpers.py",
    "graphiti/utils/bulk_utils.py",
    "graphiti/utils/maintenance/node_operations.py",
    "graphiti/utils/maintenance/edge_operations.py",
    "graphiti/utils/maintenance/community_operations.py",
    "graphiti/utils/maintenance/dedup_helpers.py",
    "graphiti/utils/maintenance/combined_extraction.py",
    "graphiti/utils/maintenance/graph_data_operations.py",
    "graphiti/ingestion/config.py",
    "graphiti/ingestion/scheduler.py",
    "graphiti/ingestion/phases.py",
    "graphiti/ingestion/change_set.py",
    "graphiti/ingestion/state_store.py",
    "graphiti/driver/driver.py",
    "graphiti/driver/neo4j_driver.py",
    "graphiti/llm_client/client.py",
    "graphiti/llm_client/config.py",
    "graphiti/llm_client/llm_runtime.py",
    "graphiti/cross_encoder/client.py",
    "graphiti/cross_encoder/openai_reranker_client.py",
    "graphiti/embedder/client.py",
    "graphiti/embedder/openai.py",
    "graphiti/prompts/extract_edges.py",
    "graphiti/prompts/extract_nodes.py",
    "graphiti/prompts/dedupe_nodes.py",
    "graphiti/prompts/dedupe_edges.py",
    "graphitimcp/graphiti_mcp_server.py",
]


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
    # ---- Letta：常量与 SummarizerSettings
    P("letta.max_steps", "letta/constants.py", r"DEFAULT_MAX_STEPS = (\d+)"),
    P("letta.summarization_trigger_multiplier", "letta/constants.py", r"SUMMARIZATION_TRIGGER_MULTIPLIER = ([\d.]+)"),
    P("letta.core_memory_block_char_limit", "letta/constants.py", r"CORE_MEMORY_BLOCK_CHAR_LIMIT: int = (\d+)"),
    P("letta.retrieval_page_size", "letta/constants.py", r"RETRIEVAL_QUERY_DEFAULT_PAGE_SIZE = (\d+)"),
    P("letta.agent.summary_block_label", "letta/agents/letta_agent.py", r'DEFAULT_SUMMARY_BLOCK_LABEL = "(\w+)"'),
    P("letta.summarizer.mode", "letta/settings.py", r"    mode: SummarizationMode = SummarizationMode\.(\w+)"),
    P("letta.summarizer.message_buffer_limit", "letta/settings.py", r"message_buffer_limit: int = (\d+)"),
    P("letta.summarizer.message_buffer_min", "letta/settings.py", r"message_buffer_min: int = (\d+)"),
    P("letta.summarizer.enable_summarization", "letta/settings.py", r"enable_summarization: bool = (\w+)"),
    P("letta.summarizer.max_summarization_retries", "letta/settings.py", r"max_summarization_retries: int = (\d+)"),
    P("letta.summarizer.partial_evict_percentage", "letta/settings.py", r"partial_evict_summarizer_percentage: float = ([\d.]+)"),
    P("letta.summarizer.evict_all_messages", "letta/settings.py", r"evict_all_messages: bool = (\w+)"),
    P("letta.summarizer.memory_warning_threshold", "letta/settings.py", r"memory_warning_threshold: float = ([\d.]+)"),
    P("letta.summarizer.desired_memory_token_pressure", "letta/settings.py", r"desired_memory_token_pressure: float = ([\d.]+)"),
    P("letta.summarizer.keep_last_n_messages", "letta/settings.py", r"keep_last_n_messages: int = (\d+)"),
    P("letta.settings.keepalive_interval", "letta/settings.py", r"keepalive_interval: float = Field\(([\d.]+)"),
    P("letta.settings.enable_keepalive", "letta/settings.py", r"enable_keepalive: bool = Field\((\w+)"),
    P("letta.settings.pg_pool_size", "letta/settings.py", r"pg_pool_size: int = (\d+)"),
    P("letta.settings.pg_max_overflow", "letta/settings.py", r"pg_max_overflow: int = (\d+)"),
    P("letta.settings.pg_pool_timeout", "letta/settings.py", r"pg_pool_timeout: int = (\d+)"),
    P("letta.settings.pg_pool_recycle", "letta/settings.py", r"pg_pool_recycle: int = (\d+)"),
    # ---- Letta：CompactionSettings
    P("letta.compaction.model", "letta/services/summarizer/summarizer_config.py",
      r"class CompactionSettings[\s\S]*?model: str \| None = Field\(\s*default=(\w+)", group=1),
    P("letta.compaction.prompt_acknowledgement", "letta/services/summarizer/summarizer_config.py",
      r"prompt_acknowledgement: bool = Field\(\s*default=(\w+)"),
    P("letta.compaction.clip_chars", "letta/services/summarizer/summarizer_config.py",
      r"clip_chars: int \| None = Field\(\s*default=(\d+)"),
    P("letta.compaction.mode", "letta/services/summarizer/summarizer_config.py",
      r'mode: Literal\[[^\]]+\] = Field\(\s*default="(\w+)"'),
    # ---- mem0：配置默认值
    P("mem0.vector_store.provider", "mem0/vector_stores/configs.py",
      r'provider: str = Field\(\s*description="Provider of the vector store[^"]*",\s*default="(\w+)"'),
    P("mem0.qdrant.collection_name", "mem0/configs/vector_stores/qdrant.py",
      r'collection_name: str = Field\("(\w+)"'),
    P("mem0.qdrant.embedding_model_dims", "mem0/configs/vector_stores/qdrant.py",
      r"embedding_model_dims: Optional\[int\] = Field\((\d+)"),
    P("mem0.qdrant.path", "mem0/configs/vector_stores/qdrant.py",
      r'path: Optional\[str\] = Field\("([^"]+)"'),
    P("mem0.qdrant.on_disk", "mem0/configs/vector_stores/qdrant.py",
      r"on_disk: Optional\[bool\] = Field\((\w+)"),
    P("mem0.llm.provider", "mem0/llms/configs.py",
      r'provider: str = Field\(description="Provider of the LLM[^"]*", default="(\w+)"\)'),
    P("mem0.embedder.provider", "mem0/embeddings/configs.py",
      r'provider: str = Field\(\s*description="Provider of the embedding model[^"]*",\s*default="(\w+)"'),
    P("mem0.config.version", "mem0/configs/base.py",
      r'version: str = Field\(\s*description="The version of the API",\s*default="([^"]+)"'),
    P("mem0.reranker.provider", "mem0/configs/rerankers/base.py",
      r'provider: Optional\[str\] = Field\(default=(\w+), description="The reranker provider'),
    P("mem0.llm.openai_default_model", "mem0/llms/openai.py", r'self\.config\.model = "([^"]+)"'),
    P("mem0.embed.openai_default_model", "mem0/embeddings/openai.py", r'self\.config\.model = self\.config\.model or "([^"]+)"'),
    # ---- mem0：检索与评分
    P("mem0.search.top_k", "mem0/memory/main.py",
      r"top_k: int = (\d+),\s*filters: Optional\[Dict\[str, Any\]\] = None,\s*threshold: float = [\d.]+,\s*rerank: bool = \w+,\s*explain: bool = \w+,\s*reference_date: Optional\[Any\] = None,\s*show_expired: bool = \w+,"),
    P("mem0.search.threshold", "mem0/memory/main.py",
      r"top_k: int = \d+,\s*filters: Optional\[Dict\[str, Any\]\] = None,\s*threshold: float = ([\d.]+),"),
    P("mem0.search.rerank", "mem0/memory/main.py",
      r"threshold: float = [\d.]+,\s*rerank: bool = (\w+),"),
    P("mem0.search.show_expired", "mem0/memory/main.py",
      r"reference_date: Optional\[Any\] = None,\s*show_expired: bool = (\w+),"),
    P("mem0.add.infer", "mem0/memory/main.py",
      r"expiration_date: Optional\[Any\] = None,\s*infer: bool = (\w+),"),
    P("mem0.scoring.entity_boost_weight", "mem0/utils/scoring.py", r"ENTITY_BOOST_WEIGHT = ([\d.]+)"),
    P("mem0.scoring.bm25_short_midpoint", "mem0/utils/scoring.py",
      r"if num_terms <= 3:\s*return ([\d.]+), [\d.]+"),
    P("mem0.scoring.bm25_short_steepness", "mem0/utils/scoring.py",
      r"if num_terms <= 3:\s*return [\d.]+, ([\d.]+)"),
    P("mem0.scoring.bm25_long_midpoint", "mem0/utils/scoring.py",
      r"else:\s*return ([\d.]+), [\d.]+"),
    P("mem0.hybrid.internal_limit_factor", "mem0/memory/main.py",
      r"internal_limit = max\(limit \* (\d+), \d+\)"),
    P("mem0.hybrid.internal_limit_floor", "mem0/memory/main.py",
      r"internal_limit = max\(limit \* \d+, (\d+)\)"),
    P("mem0.entity_boost.min_similarity", "mem0/memory/main.py", r"if similarity < ([\d.]+):"),
    P("mem0.entity_boost.search_top_k", "mem0/memory/main.py",
      r"entity_store\.search\(\s*query=entity_text, vectors=embedding, top_k=(\d+)"),
    P("mem0.entity_boost.max_workers", "mem0/memory/main.py", r"ThreadPoolExecutor\(max_workers=(\d+)\)"),
    P("mem0.entity_link.semantic_threshold", "mem0/memory/main.py",
      r"semantic_match = matches\[0\] if matches and matches\[0\]\.score >= ([\d.]+)"),
    # ---- Graphiti：检索默认值与常量
    P("graphiti.search.limit", "graphiti/search/search_config.py", r"DEFAULT_SEARCH_LIMIT = (\d+)"),
    P("graphiti.search.default_scope", "graphiti/graphiti.py",
      r"scope: SearchScope \| str \| Sequence\[SearchScope \| str\] = SearchScope\.(\w+)"),
    P("graphiti.search.default_reranker", "graphiti/graphiti.py",
      r"reranker: Reranker \| str = Reranker\.(\w+)"),
    P("graphiti.search.mmr_lambda", "graphiti/search/search_utils.py", r"DEFAULT_MMR_LAMBDA = ([\d.]+)"),
    P("graphiti.search.bfs_max_depth", "graphiti/search/search_utils.py", r"MAX_SEARCH_DEPTH = (\d+)"),
    P("graphiti.search.min_score", "graphiti/search/search_utils_helpers.py", r"DEFAULT_MIN_SCORE = ([\d.]+)"),
    P("graphiti.search.relevant_schema_limit", "graphiti/search/search_utils_helpers.py", r"RELEVANT_SCHEMA_LIMIT = (\d+)"),
    P("graphiti.embedding_dim", "graphiti/embedder/client.py", r"EMBEDDING_DIM = int\(os\.getenv\('EMBEDDING_DIM', (\d+)\)\)"),
    P("graphiti.semaphore_limit", "graphiti/helpers.py", r"DEFAULT_SEMAPHORE_LIMIT = (\d+)"),
    P("graphiti.rrf.rank_const", "graphiti/search/search_utils.py",
      r"def rrf\(\s*results: list\[list\[str\]\], rank_const=(\d+),"),
    P("graphiti.max_saga_episodes", "graphiti/graphiti.py", r"MAX_SAGA_EPISODES_FOR_SUMMARY = (\d+)"),
    # ---- Graphiti：并发摄取配置
    P("graphiti.concurrent.lease_seconds", "graphiti/ingestion/config.py",
      r"lease_seconds: float = Field\(default=([\d.]+), gt=0\)"),
    P("graphiti.concurrent.write_margin_seconds", "graphiti/ingestion/config.py",
      r"write_margin_seconds: float = Field\(default=([\d.]+), ge=0\)"),
    P("graphiti.concurrent.poll_interval_seconds", "graphiti/ingestion/config.py",
      r"poll_interval_seconds: float = Field\(default=([\d.]+), gt=0\)"),
    P("graphiti.concurrent.index_lag_seconds", "graphiti/ingestion/config.py",
      r"index_lag_seconds: float = Field\(default=([\d.]+), ge=0\)"),
    P("graphiti.concurrent.max_apply_attempts", "graphiti/ingestion/config.py",
      r"max_apply_attempts: int = Field\(default=(\d+), ge=1\)"),
    # ---- Graphiti MCP
    P("graphiti.mcp.semaphore_limit", "graphitimcp/graphiti_mcp_server.py",
      r"SEMAPHORE_LIMIT = int\(os\.getenv\('SEMAPHORE_LIMIT', (\d+)\)\)"),
]


def scan_params():
    out = {}
    for spec in PARAM_SPECS:
        repo, rel = split_prefix(spec["path"])
        text = read(repo, rel)
        m = re.search(spec["pattern"], text, spec["flags"])
        if not m:
            raise SystemExit(f"param regex not found: {spec['name']} in {spec['path']}")
        line = text.count("\n", 0, m.start()) + 1
        raw = m.group(spec["group"]).strip()
        out[spec["name"]] = {"name": spec["name"], "default": raw, "raw": raw,
                             "loc": f"{spec['path']}:{line}"}
    return out


# ---------------------------------------------------------------- structs
STRUCT_TARGETS = [
    # Letta
    "letta/schemas/memory.py:ContextWindowOverview",
    "letta/schemas/memory.py:Memory",
    "letta/schemas/memory.py:BasicBlockMemory",
    "letta/schemas/block.py:BaseBlock",
    "letta/schemas/block.py:Block",
    "letta/schemas/block.py:FileBlock",
    "letta/settings.py:SummarizerSettings",
    "letta/services/summarizer/summarizer_config.py:CompactionSettings",
    "letta/services/summarizer/compact.py:CompactResult",
    # mem0
    "mem0/configs/base.py:MemoryItem",
    "mem0/configs/base.py:MemoryConfig",
    "mem0/vector_stores/configs.py:VectorStoreConfig",
    "mem0/configs/vector_stores/qdrant.py:QdrantConfig",
    "mem0/llms/configs.py:LlmConfig",
    "mem0/embeddings/configs.py:EmbedderConfig",
    "mem0/configs/rerankers/base.py:BaseRerankerConfig",
    # Graphiti
    "graphiti/nodes.py:Node",
    "graphiti/nodes.py:EpisodicNode",
    "graphiti/nodes.py:EntityNode",
    "graphiti/nodes.py:CommunityNode",
    "graphiti/nodes.py:SagaNode",
    "graphiti/edges.py:Edge",
    "graphiti/edges.py:EntityEdge",
    "graphiti/edges.py:EpisodicEdge",
    "graphiti/edges.py:CommunityEdge",
    "graphiti/edges.py:HasEpisodeEdge",
    "graphiti/edges.py:NextEpisodeEdge",
    "graphiti/search/search_config.py:SearchConfig",
    "graphiti/search/search_config.py:EdgeSearchConfig",
    "graphiti/search/search_filters.py:SearchFilters",
    "graphiti/ingestion/config.py:ConcurrentIngestionConfig",
    "graphiti/ingestion/change_set.py:ChangeSet",
    "graphiti/ingestion/phases.py:AdmittedUnit",
    "graphiti/ingestion/phases.py:CommitResult",
    "graphiti/graphiti.py:AddEpisodeResults",
    "graphiti/graphiti.py:AddBulkEpisodeResults",
    "graphiti/graphiti.py:AddTripletResults",
    "graphiti/utils/bulk_utils.py:RawEpisode",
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
        node = None
        for n in ast.walk(tree):
            if isinstance(n, ast.ClassDef) and n.name == cls_name:
                node = n
                break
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


# ---------------------------------------------------------------- 记忆工具清单
def _sig_of(node, max_len=120):
    a = node.args
    names = [x.arg for x in a.posonlyargs + a.args]
    if a.vararg:
        names.append("*" + a.vararg.arg)
    names += [x.arg for x in a.kwonlyargs]
    if a.kwarg:
        names.append("**" + a.kwarg.arg)
    if names and names[0] in ("self", "cls"):
        names = names[1:]
    s = "(" + ", ".join(names) + ")"
    return s if len(s) <= max_len else s[:max_len - 4] + "...)"


def scan_letta_tools():
    """Letta 内置记忆工具：letta/functions/function_sets/base.py 的顶层函数。"""
    full = "letta/functions/function_sets/base.py"
    repo, rel = split_prefix(full)
    tree = ast.parse(read(repo, rel))
    rows = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        rows.append({"cls": "BaseToolFunctions", "name": node.name, "sig": _sig_of(node),
                     "doc": _doc_of(node), "loc": f"{full}:{node.lineno}"})
    return rows


def scan_mem0_ops():
    """mem0 Memory 的公开操作（排除 _ 与 dunder 方法）。"""
    full = "mem0/memory/main.py"
    repo, rel = split_prefix(full)
    tree = ast.parse(read(repo, rel))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Memory")
    rows = []
    for node in cls.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name.startswith("_"):
            continue
        if any(isinstance(d, ast.Name) and d.id == "property" for d in node.decorator_list):
            continue
        rows.append({"cls": "Memory", "name": node.name, "sig": _sig_of(node),
                     "doc": _doc_of(node), "loc": f"{full}:{node.lineno}"})
    return rows


def scan_mcp_tools():
    """Graphiti MCP Server 暴露的 @mcp.tool() 工具。"""
    full = "graphitimcp/graphiti_mcp_server.py"
    repo, rel = split_prefix(full)
    tree = ast.parse(read(repo, rel))
    rows = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        ok = False
        for d in node.decorator_list:
            txt = ast.unparse(d)
            if "mcp.tool" in txt:
                ok = True
        if ok:
            rows.append({"name": node.name, "sig": _sig_of(node), "doc": _doc_of(node),
                         "loc": f"{full}:{node.lineno}"})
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
    for key, base in BASELINE.items():
        meta[f"{key}_commit"] = base["commit"]
        meta[f"{key}_full_commit"] = base["full_commit"]
        meta[f"{key}_date"] = base["date"]
        meta[f"{key}_ref"] = base["ref"]
    ll_f, ll_l = count_py("letta", ["letta"])
    m0_f, m0_l = count_py("mem0", ["mem0"])
    gr_f, gr_l = count_py("graphiti", ["graphiti_core"])
    meta.update({
        "lettaFiles": ll_f, "lettaLines": ll_l,
        "mem0Files": m0_f, "mem0Lines": m0_l,
        "graphitiFiles": gr_f, "graphitiLines": gr_l,
        "symbolCount": len(facts["symbols"]),
        "paramCount": len(facts["params"]),
        "structCount": len(facts["structs"]),
        "structFieldCount": sum(len(s["fields"]) for s in facts["structs"]),
        "lettaToolCount": len(facts["lettaTools"]),
        "mem0OpCount": len(facts["mem0Ops"]),
        "mcpToolCount": len(facts["mcpTools"]),
    })
    return meta


def main():
    facts = {
        "symbols": scan_symbols(),
        "params": scan_params(),
        "structs": scan_structs(),
        "lettaTools": scan_letta_tools(),
        "mem0Ops": scan_mem0_ops(),
        "mcpTools": scan_mcp_tools(),
    }
    facts["meta"] = scan_meta(facts)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=2), encoding="utf-8")
    m = facts["meta"]
    print(f"facts.json written: {len(facts['symbols'])} symbols, {len(facts['params'])} params, "
          f"{len(facts['structs'])} structs ({m['structFieldCount']} fields), "
          f"{m['lettaToolCount']} letta tools, {m['mem0OpCount']} mem0 ops, {m['mcpToolCount']} mcp tools")
    print("commits:", {k: m[k] for k in m if k.endswith("_commit")})


if __name__ == "__main__":
    main()
