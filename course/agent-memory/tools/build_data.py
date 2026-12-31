#!/usr/bin/env python3
"""组装课程数据：合并内容片段 + 扫描结果，逐条校验引用，输出 assets/data.js。

校验失败会直接抛出异常并以非零退出码结束，保证页面上不出现“查不到出处”的引用。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import refs  # noqa: E402
from refs import FACTS, lines  # noqa: E402
import content_a as A  # noqa: E402
import content_b as B  # noqa: E402
import content_c as C  # noqa: E402
import content_d as D  # noqa: E402

ROOT = os.path.dirname(HERE)
ALLOWED_MODES = {"letta", "mem0", "graphiti", "compact"}
ALLOWED_KINDS = {"src", "comment", "infer", "warn"}
ALLOWED_CHECK = {"src", "comment", "infer", "unknown"}
errors = []

# 人工评分：I 影响大(1-3) / F 常调(1-3) / T 易误解(bool)。只评值得讲的参数，其余留空。
RATINGS = {
    "letta.max_steps": (3, 3, True),
    "letta.summarization_trigger_multiplier": (3, 3, True),
    "letta.core_memory_block_char_limit": (2, 2, True),
    "letta.retrieval_page_size": (2, 1, False),
    "letta.agent.summary_block_label": (2, 1, True),
    "letta.summarizer.mode": (3, 3, True),
    "letta.summarizer.message_buffer_limit": (3, 3, True),
    "letta.summarizer.message_buffer_min": (3, 2, True),
    "letta.summarizer.enable_summarization": (2, 2, True),
    "letta.summarizer.max_summarization_retries": (1, 1, False),
    "letta.summarizer.partial_evict_percentage": (3, 3, True),
    "letta.summarizer.evict_all_messages": (1, 1, False),
    "letta.summarizer.memory_warning_threshold": (2, 1, False),
    "letta.summarizer.desired_memory_token_pressure": (1, 1, True),
    "letta.summarizer.keep_last_n_messages": (1, 1, False),
    "letta.settings.keepalive_interval": (1, 2, False),
    "letta.settings.enable_keepalive": (1, 1, False),
    "letta.settings.pg_pool_size": (2, 2, False),
    "letta.settings.pg_max_overflow": (1, 2, False),
    "letta.settings.pg_pool_timeout": (1, 1, False),
    "letta.settings.pg_pool_recycle": (1, 1, False),
    "letta.compaction.model": (2, 2, True),
    "letta.compaction.prompt_acknowledgement": (1, 2, False),
    "letta.compaction.clip_chars": (2, 2, True),
    "letta.compaction.mode": (3, 3, True),
    "mem0.vector_store.provider": (3, 3, False),
    "mem0.qdrant.collection_name": (2, 2, False),
    "mem0.qdrant.embedding_model_dims": (3, 2, True),
    "mem0.qdrant.path": (2, 2, False),
    "mem0.qdrant.on_disk": (2, 2, True),
    "mem0.llm.provider": (3, 3, False),
    "mem0.embedder.provider": (3, 3, False),
    "mem0.config.version": (1, 1, False),
    "mem0.reranker.provider": (2, 2, False),
    "mem0.llm.openai_default_model": (2, 1, True),
    "mem0.embed.openai_default_model": (2, 1, False),
    "mem0.search.top_k": (3, 3, True),
    "mem0.search.threshold": (3, 3, True),
    "mem0.search.rerank": (2, 2, True),
    "mem0.search.show_expired": (2, 2, True),
    "mem0.add.infer": (3, 3, True),
    "mem0.scoring.entity_boost_weight": (2, 2, True),
    "mem0.scoring.bm25_short_midpoint": (2, 2, False),
    "mem0.scoring.bm25_short_steepness": (2, 2, False),
    "mem0.scoring.bm25_long_midpoint": (2, 2, False),
    "mem0.hybrid.internal_limit_factor": (2, 1, False),
    "mem0.hybrid.internal_limit_floor": (2, 1, False),
    "mem0.entity_boost.min_similarity": (2, 1, False),
    "mem0.entity_boost.search_top_k": (1, 1, False),
    "mem0.entity_boost.max_workers": (1, 1, False),
    "mem0.entity_link.semantic_threshold": (2, 1, False),
    "graphiti.search.limit": (3, 3, False),
    "graphiti.search.default_scope": (3, 3, True),
    "graphiti.search.default_reranker": (3, 2, True),
    "graphiti.search.mmr_lambda": (2, 2, True),
    "graphiti.search.bfs_max_depth": (2, 2, False),
    "graphiti.search.min_score": (2, 2, False),
    "graphiti.search.relevant_schema_limit": (2, 1, False),
    "graphiti.embedding_dim": (2, 2, True),
    "graphiti.semaphore_limit": (2, 3, True),
    "graphiti.rrf.rank_const": (2, 1, True),
    "graphiti.max_saga_episodes": (1, 1, False),
    "graphiti.concurrent.lease_seconds": (2, 2, False),
    "graphiti.concurrent.write_margin_seconds": (1, 2, False),
    "graphiti.concurrent.poll_interval_seconds": (1, 1, False),
    "graphiti.concurrent.index_lag_seconds": (1, 1, False),
    "graphiti.concurrent.max_apply_attempts": (1, 1, False),
    "graphiti.mcp.semaphore_limit": (2, 3, True),
}


def check_loc(loc, where):
    if not loc or not isinstance(loc, str):
        errors.append(f"{where}: 缺少 loc")
        return
    if loc in FACTS["symbols"]:
        return
    m = re.match(r"^(.+\.(?:py|toml|yaml|md)):(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        try:
            n = len(lines(path))
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
            return
        if not 1 <= ln <= n:
            errors.append(f"{where}: loc 行号越界 {loc} (文件共 {n} 行)")
        return
    m = re.match(r"^(.+\.py):[A-Za-z_][\w.]*:(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        try:
            if not 1 <= ln <= len(lines(path)):
                errors.append(f"{where}: loc 行号越界 {loc}")
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
        return
    m = re.match(r"^(.+):(\d+)$", loc)
    if m:
        path, ln = m.group(1), int(m.group(2))
        try:
            if not 1 <= ln <= len(lines(path)):
                errors.append(f"{where}: loc 行号越界 {loc}")
        except FileNotFoundError:
            errors.append(f"{where}: loc 文件不存在 {loc}")
        return
    errors.append(f"{where}: 无法解析的 loc {loc}")


EMBED_LOC = re.compile(r"<code>([^<>\s]+?)\.(?:py|toml|yaml):([\w.]+)(?::(\d+))?</code>")


def check_embedded(x, where):
    """正文里用 <code>路径:行号</code> 或 <code>路径:符号</code> 形式嵌入的引用也要能校验。"""
    for m in EMBED_LOC.finditer(x or ""):
        raw = m.group(0)[len("<code>"):-len("</code>")]
        if raw in FACTS["symbols"]:
            continue
        mm = re.match(r"^(.+\.(?:py|toml|yaml)):(\d+)$", raw)
        if mm:
            try:
                if not 1 <= int(mm.group(2)) <= len(lines(mm.group(1))):
                    errors.append(f"{where}: 嵌入引用行号越界 {raw}")
            except FileNotFoundError:
                errors.append(f"{where}: 嵌入引用文件不存在 {raw}")
            continue
        if re.match(r"^(.+\.py):[A-Za-z_][\w.]*:\d+$", raw):
            continue
        errors.append(f"{where}: 无法解析的嵌入引用 {raw}")


def check_note(n, where):
    if n["t"] == "p":
        if not n.get("x"):
            errors.append(f"{where}: 段落为空")
        check_embedded(n.get("x"), where)
        return
    if n["t"] == "ul":
        if not n.get("x"):
            errors.append(f"{where}: 列表为空")
        return
    if n["t"] == "note":
        if n.get("kind") not in ALLOWED_KINDS:
            errors.append(f"{where}: note kind 非法 {n.get('kind')}")
        if not n.get("x"):
            errors.append(f"{where}: note 文本为空")
        if "loc" in n and n["loc"]:
            check_loc(n["loc"], where)
        check_embedded(n.get("x"), where)
        return
    errors.append(f"{where}: 未知块类型 {n['t']}")


# ---------------------------------------------------------------- 组装
modules = [A.m1, B.m2, B.m3, B.m4, C.m5, C.m6, D.m7, D.m8, D.m9]
mod_ids = [m["id"] for m in modules]
if mod_ids != [f"m{i}" for i in range(1, 10)]:
    errors.append(f"模块 id 不连续: {mod_ids}")

param_notes = {}
param_mods = {}
param_rated = {}

for m in modules:
    mid = m["id"]
    for key in ("lead", "analogy", "def"):
        if not m.get(key):
            errors.append(f"{mid}: 缺少 {key}")
    for n in m["purpose"]:
        check_note(n, f"{mid}.purpose")
    if not any(n["t"] == "note" for n in m["purpose"]):
        errors.append(f"{mid}: purpose 里没有任何 note")
    if not m["files"]:
        errors.append(f"{mid}: files 为空")
    for it in m["files"]:
        check_loc(it["loc"], f"{mid}.files")
        if not it.get("what"):
            errors.append(f"{mid}.files: what 为空")
    for p in m["params"]:
        if p["name"] not in FACTS["params"]:
            errors.append(f"{mid}.params: 未扫描到的参数 {p['name']}")
            continue
        param_notes.setdefault(p["name"], p["note"])
        param_mods.setdefault(p["name"], [])
        if mid not in param_mods[p["name"]]:
            param_mods[p["name"]].append(mid)
        if p["name"] in RATINGS:
            i_, f_, t_ = RATINGS[p["name"]]
            param_rated[p["name"]] = dict(I=i_, F=f_, T=t_)
            p["rated"] = param_rated[p["name"]]
    if len(m["flow"]) < 4:
        errors.append(f"{mid}: flow 少于 4 步")
    for i, st in enumerate(m["flow"]):
        if isinstance(st, str):
            if not st.strip():
                errors.append(f"{mid}.flow#{i + 1}: 文本为空")
            continue
        check_loc(st["loc"], f"{mid}.flow#{st['n']}")
        for k in ("phase", "actor", "title", "io", "why"):
            if not st.get(k):
                errors.append(f"{mid}.flow#{st['n']}: 缺少 {k}")
    if len(m["why"]) < 3:
        errors.append(f"{mid}: why 少于 3 条")
    for w in m["why"]:
        if "kind" in w:
            if w["kind"] not in ALLOWED_KINDS:
                errors.append(f"{mid}.why: 非法 kind {w['kind']}")
            if not w.get("x"):
                errors.append(f"{mid}.why: 文本为空")
            if w.get("loc"):
                check_loc(w["loc"], f"{mid}.why")
            check_embedded(w.get("x"), f"{mid}.why")
        else:
            if not w.get("t") or not w.get("x"):
                errors.append(f"{mid}.why: 缺 t 或 x")
            check_loc(w.get("loc"), f"{mid}.why")
            check_embedded(w.get("x"), f"{mid}.why")
    if len(m["pitfalls"]) < 4:
        errors.append(f"{mid}: pitfalls 少于 4 条")
    for pt in m["pitfalls"]:
        check_loc(pt["loc"], f"{mid}.pitfalls")
        check_embedded(pt.get("wrong"), f"{mid}.pitfalls")
        check_embedded(pt.get("right"), f"{mid}.pitfalls")

# 规范化 flow：字符串条目转成 {t:"txt", x}，对象条目加 t:"step"
for m in modules:
    m["flow"] = [(dict(t="txt", x=st) if isinstance(st, str) else dict(t="step", **st)) for st in m["flow"]]

# steps
nums = [s["n"] for s in A.STEPS]
if nums != list(range(1, len(A.STEPS) + 1)):
    errors.append(f"steps: 编号不连续 {nums}")
for s in A.STEPS:
    for k in ("phase", "actor", "title", "io", "why"):
        if not s.get(k):
            errors.append(f"steps#{s['n']}: 缺少 {k}")
    if not s["modes"]:
        errors.append(f"steps#{s['n']}: 缺少 modes")
    for md in s["modes"]:
        if md not in ALLOWED_MODES:
            errors.append(f"steps#{s['n']}: 非法 mode {md}")
    check_loc(s["loc"], f"steps#{s['n']}")
    check_embedded(s.get("fastNote") or "", f"steps#{s['n']}")

# structs
STRUCT_NOTES = {
    # Letta
    "ContextWindowOverview": "上下文窗口的“体检报告”：系统提示、core memory、文件系统、工具规则、目录、摘要、消息、工具定义各占多少 token，以及总量与上限。",
    "Memory": "Letta 的 in-context 记忆（原 Core Memory）：一组 Block 加上编译成提示词的方法；git_enabled 打开后由 _render_memory_blocks_git 负责渲染。",
    "BasicBlockMemory": "只含 blocks、不带文件块与目录渲染的最小 Memory 子类，供早期 agent 或简化路径使用。",
    "BaseBlock": "所有记忆块的基类：value（文本）、limit（字符上限，默认 100000）、label、read_only、description、hidden 等；改 value 时触发校验。",
    "Block": "持久化到数据库的命名记忆块（如 human / persona），带 id、tags 与时间戳；是 core memory 的存储单位。",
    "FileBlock": "指向外部文件的记忆块：file_id、is_open、last_accessed_at，让文件内容可以作为核心记忆的一部分被渲染。",
    "SummarizerSettings": "总结器环境变量配置（前缀 letta_summarizer_）：模式、消息缓冲上下限、部分驱逐比例、警告阈值与保留条数。",
    "CompactionSettings": "API / agent 级压缩设置：指定总结模型、提示词、clip_chars、四种 mode 以及 sliding_window_percentage。",
    "CompactResult": "独立压缩函数的返回：summary_message、被压缩消息列表、摘要文本与估算 token 数。",
    # mem0
    "MemoryItem": "mem0 检索结果的标准形状：id、memory 文本、hash、metadata、score、created_at、updated_at。",
    "MemoryConfig": "mem0 的顶层配置对象：vector_store / llm / embedder / reranker / history_db_path / version / custom_instructions。",
    "VectorStoreConfig": "向量库选择器：provider 默认 qdrant，config 为具体 provider 的配置字典；内部维护 26 个 provider 到配置类的映射。",
    "QdrantConfig": "Qdrant 向量库配置：collection_name=mem0、embedding_model_dims=1536、默认本地路径 /tmp/qdrant、on_disk=False，并校验 host/port/path/url 组合。",
    "LlmConfig": "LLM 提供方配置：provider 默认 openai，config 字典由各 provider 的基类校验可接受字段。",
    "EmbedderConfig": "嵌入模型提供方配置：provider 默认 openai，config 字典按 provider 白名单校验。",
    "BaseRerankerConfig": "重排器通用配置：provider、model、api_key、top_k；默认不启用 reranker（MemoryConfig.reranker=None）。",
    # Graphiti
    "Node": "图中所有节点的基类：uuid、name、group_id、labels、created_at；带 validate_assignment，标签有统一校验。",
    "EpisodicNode": "一条“剧情”（episode）：source、source_description、原始 content、valid_at（事件发生时间）与 episode_metadata；是图谱的证据来源。",
    "EntityNode": "实体节点：name_embedding（名称向量）、summary（邻域摘要）、attributes（按标签自定义）；例如人、产品、地点。",
    "CommunityNode": "社区节点：一组紧密相连实体的聚类，带 name_embedding 与 region summary，用于全局问答。",
    "SagaNode": "传奇（saga）节点：把一串连续 episode 串成故事线，记录首末 episode、最后总结时间与摘要；由 HAS_EPISODE / NEXT_EPISODE 边连接。",
    "Edge": "边的基类：uuid、group_id、source_node_uuid、target_node_uuid、created_at。",
    "EntityEdge": "一条事实边（RELATES_TO）：name、fact、fact_embedding、episodes、valid_at/invalid_at（事实生效区间）与 expired_at（系统标记失效的时间）。",
    "EpisodicEdge": "MENTIONS 边：把 episode 与其提到的实体节点连起来，本身不承载事实文本。",
    "CommunityEdge": "HAS_MEMBER 边：社区节点到成员实体节点。",
    "HasEpisodeEdge": "HAS_EPISODE 边：Saga 节点到 episode。",
    "NextEpisodeEdge": "NEXT_EPISODE 边：Saga 内相邻 episode 的顺序链。",
    "SearchConfig": "一次检索的全局配置：四个 scope 各自的 layer config、limit 与 reranker_min_score；frozen 不可变。",
    "EdgeSearchConfig": "边检索层配置：允许的 search_methods（bm25 / cosine_similarity / bfs）、reranker、sim_min_score、mmr_lambda、bfs_max_depth。",
    "SearchFilters": "检索过滤条件：node_labels、edge_types、valid_at / invalid_at / created_at / expired_at 的时间区间过滤，以及边端点 UUID 过滤。",
    "ConcurrentIngestionConfig": "Graphiti 并发摄取配置：window 并发单元数、租约/写入余量/轮询/索引延迟/重试次数，以及状态存储与钩子。",
    "ChangeSet": "一次摄取分析产出的“变更集”：节点补丁、边新增/结束/改属性、saga 链接等；可按字节序列化并在提交前修复。",
    "AdmittedUnit": "被接纳的一个摄取单元：group_id、unit_id、序号 seq、episodes 及其 previous_episodes 上下文。",
    "CommitResult": "一次提交的结果：最终 change_set、被创建或修改的 edges、以及计数字典 report。",
    "AddEpisodeResults": "add_episode 的返回：episode、episodic_edges、nodes、edges、communities、community_edges。",
    "AddBulkEpisodeResults": "add_episode_bulk 的返回：episodes 列表与对应的边 / 节点 / 社区。",
    "AddTripletResults": "add_triplet 的返回：直接写入的 nodes 与 edges（不经 LLM 抽取的“人工三元组”路径）。",
    "RawEpisode": "批量摄取用的原始输入：name、uuid、content、source_description、source、reference_time。",
}

structs = []
for s in FACTS["structs"]:
    note_txt = STRUCT_NOTES.get(s["cls"])
    if not note_txt:
        errors.append(f"struct {s['cls']}: 缺少说明 STRUCT_NOTES")
    spath = s["key"].rsplit(":", 1)[0]
    flds = []
    for fl in s["fields"]:
        fl2 = dict(fl)
        if fl.get("line"):
            fl2["loc"] = f"{spath}:{fl['line']}"
        flds.append(fl2)
    structs.append(dict(key=s["key"], cls=s["cls"], loc=s["loc"], kind=s["kind"], bases=s.get("bases", []),
                        doc=s.get("doc", ""), fields=flds, note=note_txt or ""))

# params（全量）
params = []
for name, q in FACTS["params"].items():
    prefix = name.split(".")[0]
    repo = {"letta": "letta", "mem0": "mem0", "graphiti": "graphiti"}.get(prefix, prefix)
    group = ".".join(name.split(".")[:2])
    note = param_notes.get(name)
    auto = note is None
    if auto:
        note = f"自动扫描，未附人工讲解：默认值 {q['default']}，定义位置 {q['loc']}。"
    r_ = param_rated.get(name)
    params.append(dict(n=name, d=q["default"], loc=q["loc"], repo=repo, group=group, note=note, auto=auto,
                       mods=param_mods.get(name, []), rated=r_, I=(r_ or {}).get("I", 0),
                       F=(r_ or {}).get("F", 0), T=(r_ or {}).get("T", False)))

# glossary
glossary = []
for item in D.GLOSSARY:
    if len(item) != 3:
        errors.append(f"glossary 项格式错误: {item}")
        continue
    t, d, loc = item
    check_loc(loc, f"glossary:{t}")
    glossary.append(dict(t=t, d=d, loc=loc))

# checklist
checklist = []
for c in D.CHECKLIST:
    if c["s"] not in ALLOWED_CHECK:
        errors.append(f"checklist {c['k']}: 非法状态 {c['s']}")
    if c.get("loc"):
        check_loc(c["loc"], f"checklist:{c['k']}")
    checklist.append(dict(k=c["k"], s=c["s"], d=c["d"], loc=c.get("loc")))

# 三项目对照
compare = []
for row in D.COMPARE:
    for k in ("dim", "letta", "mem0", "graphiti"):
        if not row.get(k):
            errors.append(f"compare 行缺少 {k}: {row}")
    compare.append(dict(dim=row["dim"], letta=row["letta"], mem0=row["mem0"], graphiti=row["graphiti"]))

# 工具清单（来自扫描）
for t in FACTS["lettaTools"]:
    check_loc(t["loc"], f"lettaTools:{t['name']}")
for t in FACTS["mem0Ops"]:
    check_loc(t["loc"], f"mem0Ops:{t['name']}")
for t in FACTS["mcpTools"]:
    check_loc(t["loc"], f"mcpTools:{t['name']}")

for k in RATINGS:
    if k not in FACTS["params"]:
        errors.append(f"RATINGS 中的参数不存在: {k}")

if errors:
    print(f"VALIDATION FAILED: {len(errors)} 个问题", file=sys.stderr)
    for e in errors[:100]:
        print("  -", e, file=sys.stderr)
    sys.exit(1)

data = dict(
    meta=dict(FACTS["meta"], modules=[dict(id=m["id"], tag=m["tag"], title=m["title"], lead=m["lead"]) for m in modules],
              paramTotal=len(params), paramAnnotated=sum(1 for p in params if not p["auto"]),
              structTotal=len(structs), glossaryTotal=len(glossary), checklistTotal=len(checklist),
              paramRated=sum(1 for p in params if p["rated"]),
              stepTotal=len(A.STEPS),
              lettaToolCount=len(FACTS["lettaTools"]), mem0OpCount=len(FACTS["mem0Ops"]),
              mcpToolCount=len(FACTS["mcpTools"]),
              modCount=len(modules)),
    steps=A.STEPS, modules=modules, structs=structs, params=params,
    compare=compare, lettaTools=FACTS["lettaTools"], mem0Ops=FACTS["mem0Ops"], mcpTools=FACTS["mcpTools"],
    glossary=glossary, checklist=checklist, criteria=D.CRITERIA,
)

out_dir = os.path.join(ROOT, "assets")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(ROOT, "data", "report.json"), "w", encoding="utf-8") as fh:
    json.dump(data, fh, ensure_ascii=False, indent=1)
with open(os.path.join(out_dir, "data.js"), "w", encoding="utf-8") as fh:
    fh.write("/* 本文件由 tools/build_data.py 自动生成，请勿手工编辑。 */\n")
    fh.write("window.AGENT_MEMORY = ")
    json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    fh.write(";\n")

notes_total = sum(len(m["purpose"]) for m in modules)
print("OK  modules=%d steps=%d structs=%d params=%d (annotated %d, rated %d) lettaTools=%d mem0Ops=%d mcpTools=%d glossary=%d checklist=%d notes=%d"
      % (len(modules), len(A.STEPS), len(structs), len(params),
         sum(1 for p in params if not p["auto"]), sum(1 for p in params if p["rated"]),
         len(FACTS["lettaTools"]), len(FACTS["mem0Ops"]), len(FACTS["mcpTools"]),
         len(glossary), len(checklist), notes_total))
