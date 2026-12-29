# -*- coding: utf-8 -*-
"""高级课题库：66 道题，14 个分类，8 种题型，3 个难度档。"""

QBANK_META = {
    "categories": ["架构与选型", "调度与主流程", "KV Cache", "并行与MoE", "性能与量化", "训练系统", "网络与传输", "平台与调度", "网关与可观测", "排障与调优", "系统设计", "成本与容量", "手写代码", "行为与影响力"],
    "types": ["概念", "原理", "场景", "算账", "设计", "排障", "手写", "行为"],
    "diffs": ["进阶", "高级", "压轴"],
    "intro": "先自己答 90 秒，再看要点与追问。高级岗的答题要求：结论带条件、机制带出处、算账带假设、判断带反例。标「推断 / 官方文档」的内容不要冒充源码事实；说不清的边界，直接说「这是推断 / 未确认」，比编一个函数名更安全。",
}

QBANK = [
    # ================================================================ 架构与选型 (5)
    {"id": "q01", "cat": "架构与选型", "type": "概念", "diff": "高级",
     "q": "vLLM V1 为什么把 API server 和 EngineCore 拆成两个进程？这个设计在整个推理架构里意味着什么？",
     "answer": [
         "职责分离：API server 进程（AsyncLLM）负责协议解析、模板、tokenize / detokenize 与流式输出 {C('vllm.serving.chat')} {C('vllm.async_llm')}；EngineCore 进程跑独立 busy loop，只做调度与执行编排 {C('vllm.engine_core')}。",
         "目的：保护调度循环不被 CPU 侧的协议 / tokenize 抖动打断，同时让故障域清晰（API 进程可重启重连，EngineCore 是核心）。官方架构说明见 {R('vllm-v1-blog')}。",
         "架构意义：这是「控制面 / 数据面分离」在单机内的投影；向上与集群侧的网关 / 路由 / PD 分离同构，向下让 Worker 的 GPU 执行可以独立扩展。",
         "代价：IPC 序列化与多一跳、流式路径上有拷贝与队列积压、灰度升级更复杂；所以高级岗要能指出「解耦不是免费的」。",
     ],
     "followups": ["IPC 用什么？", "EngineCore 挂了怎么办？", "流式输出路径上哪里会有额外拷贝？"],
     "anchorIds": ["vllm.serving.chat", "vllm.async_llm", "vllm.engine_core"], "mistake": "答成「为了利用多核 / 多进程加速 tokenize」，没有点出隔离 CPU 噪声与故障域。", "cred": "source"},

    {"id": "q02", "cat": "架构与选型", "type": "原理", "diff": "高级",
     "q": "PD 分离的收益与代价分别是什么？什么场景下是过度设计？",
     "answer": [
         "收益：prefill 偏算力、decode 偏显存与带宽，拆池后可各自选择并行策略、独立扩缩容，且互不抢占资源（长 prompt 不再抖动 decode 的 TPOT）。代表架构见 Mooncake 论文 {R('mooncake-paper')}，vLLM 与 SGLang 的配置入口分别是 KVTransferConfig {C('vllm.config.kv_transfer')} 与 Disagg 字段 {C('sglang.disagg_fields')}。",
         "代价：KV 要跨实例传输（每请求 KV = 输入 token × 每 token KV），引入网络带宽 / 延迟、传输失败处理、两处显存管理与运维复杂度；TTFT 可能不降反升。",
         "量化：用 KV 传输计算器算单请求体积与耗时（如 8K token ≈ 0.55 GB，40 GB/s 下约 14 ms），再对比 prefill 计算耗时与聚合带宽需求。",
         "过度设计条件：短 prompt、低 QPS、单机资源已够、KV 极小、团队无力处理两端故障；判断标准是「收益 > KV 传输 + 复杂度」。",
     ],
     "followups": ["KV 传输失败怎么办？", "P:D 卡数怎么定？", "同机 prefill+decode 算不算 PD 分离？"],
     "anchorIds": ["vllm.config.kv_transfer", "sglang.disagg_fields", "mooncake.transfer_engine"], "mistake": "说「PD 分离总是更快」；没有代价与适用边界的答案拿不到高级岗分。", "cred": "source"},

    {"id": "q03", "cat": "架构与选型", "type": "设计", "diff": "压轴",
     "q": "请你设计一个多模型、多租户、跨机的推理平台，说清分层、数据流与最关键的三个取舍。",
     "answer": [
         "分层：接入与治理（网关：鉴权、租户配额、限流、OpenAI 协议、SSE）→ 路由（模型 / LoRA / 版本 + KV 亲和 + 队列感知）→ 引擎池（单实例配置：TP/PP/DP，是否 PD 分离）→ 缓存与存储（前缀缓存、HiCache / LMCache 分层、外部 KV）→ 平台（K8s 设备插件、队列与配额、弹性与容灾）→ 可观测与发布（指标、Trace、灰度、回滚）。",
         "数据流：请求 → 网关（排队 / 限流）→ 路由到实例（按 KV 亲和）→ prefill（必要时分池）→ KV 传输（若 PD）→ decode → SSE 回传；指标与 token 用量同步回流到计费与 SLO 看板。",
         "取舍 1（隔离 vs 利用率）：核心租户独占池 + 长尾租户共享池，网关按配额隔离；平台层用 Kueue / Volcano 队列与 gang 约束。参考 {R('gateway-inference')} {R('kueue-docs')} {R('llmd-repo')}。",
         "取舍 2（单池 vs PD 分离）：按租户 / 模型的 prompt 长度与 QPS 分档，只对「长 prompt + 高 QPS」池上 PD；其余保持单池降低复杂度。",
         "取舍 3（自建 vs 托管 / 开源组件）：KV 传输用 Mooncake / NIXL 等成熟组件 {R('nixl-repo')} {C('mooncake.transfer_engine')}，平台层复用 K8s 生态，把自研集中在路由与调度策略。",
         "收尾：给观测指标（TTFT/TPOT p99、goodput、KV 命中率、抢占比、单 token 成本）与灰度 / 回滚方案。",
     ],
     "followups": ["路由怎么知道哪个实例 KV 命中？", "跨机 PD 的网络怎么选？", "多租户怎么防止一个租户打爆集群？"],
     "anchorIds": ["higress.model_router", "vllm.config.kv_transfer", "k8s.schedule_one", "hami.scheduler"], "mistake": "一上来画一堆组件（Kafka、Redis、Service Mesh）却不谈容量数字与取舍。", "cred": "docs"},

    {"id": "q04", "cat": "架构与选型", "type": "场景", "diff": "高级",
     "q": "什么情况下你会选择「不拆分」——不上分布式、不做 PD 分离、不分池？",
     "answer": [
         "单机单实例已满足 SLO 且资源利用率健康：架构服务于约束，不是评审加分项。",
         "通信 / 传输代价大于收益：短 prompt、低 QPS、模型小、KV 很小（传得比算得贵）；跨机 TP 被 IB 打爆、PD 的 KV 传输占比高时都不值得。",
         "复杂度没人接：PD / EP / 分层缓存都会引入新故障模式（传输失败、两端配比、生命周期管理），团队没有排障能力时优先简单可运维。",
         "先给上界：用 roofline 与容量计算器证明「单池也能撑住目标 QPS」，然后给出触发拆分的量化条件（如 TTFT p99 > SLO 或 decode 池利用率 > 80% 且波动大）。",
     ],
     "followups": ["你怎么证明单池撑不住？", "什么指标触发扩容 / 拆分？"],
     "anchorIds": ["vllm.config.parallel"], "mistake": "为了显得懂架构而把简单问题复杂化；高级岗敢说「不做」并给量化条件才是加分项。", "cred": "infer"},

    {"id": "q05", "cat": "架构与选型", "type": "概念", "diff": "进阶",
     "q": "vLLM、SGLang、TensorRT-LLM 怎么选？别只背社区热度。",
     "answer": [
         "共性：都做连续批处理、前缀缓存、chunked prefill、投机解码与量化，都是「调度 + KV 管理 + 内核 + 并行」的架构。",
         "差异维度：vLLM 生态与插件面（KV Connector、平台插件、多模型 / 多硬件支持）较全 {R('vllm-v1-blog')}；SGLang 在零开销调度、RadixAttention、DP Attention、HiCache 分层上更激进 {R('sglang-v04-blog')} {R('sglang-hicache')}；TensorRT-LLM 在 NVIDIA 硬件编译期优化与低精度内核更深 {R('trtllm-repo')}。",
         "选型看：芯片与模型是否在支持列表、是否需要 PD / 外部 KV / 自定义量化 / 投机、团队是否能承接对应语言栈（Python 扩展 vs C++ / 编译工具链）。",
         "验证方式：同一套压测脚本（同输入输出分布、同并发、同 SLO 口径）做 A/B，比看博客数字可靠。",
     ],
     "followups": ["为什么 vLLM 生态更广？", "TensorRT-LLM 的代价是什么？", "二次开发成本怎么估？"],
     "anchorIds": ["vllm.async_llm", "sglang.server_args"], "mistake": "只报「vLLM 用户多」「SGLang 更快」；没有维度化比较与验证方法。", "cred": "docs"},

    # ================================================================ 调度与主流程 (6)
    {"id": "q06", "cat": "调度与主流程", "type": "原理", "diff": "高级",
     "q": "请完整讲一条请求从进网关到返回首 token，再到流式输出的链路，并指出每一步的代价。",
     "answer": [
         "接入：网关鉴权 / 限流 / 路由 → API 进程 create_chat_completion 解析协议 {C('vllm.serving.chat')} → 模板 + tokenize → 交给 EngineCore {C('vllm.async_llm')} {C('vllm.engine_core')}。",
         "调度：Scheduler.schedule 每步重排，按 token 预算装 waiting 与 running（无 prefill/decode 阶段之分）{C('vllm.scheduler.schedule')} {C('vllm.scheduler.no_phase')}；KV 不足时抢占 {C('vllm.scheduler.preempt')}。",
         "KV：get_computed_blocks 查前缀命中 {C('vllm.kv_manager.computed')} → allocate_slots 分配块 {C('vllm.kv_manager.alloc')}（全命中仍要重算最后 1 token {C('vllm.kv.recompute_last')}）。",
         "执行：SchedulerOutput 下发 {C('vllm.scheduler_output')} → prepare_inputs {C('vllm.runner.prepare')} → execute_model（注意力 / GEMM / MoE / 图回放）{C('vllm.runner.execute')} → sample_tokens {C('vllm.runner.sample_tokens')}。",
         "记账与返回：update_from_output 追加 token / 判停 / 回收块 {C('vllm.scheduler.update')} → API 进程 detokenize → SSE。每步代价：调度与 prepare 是 CPU 固定开销；execute 受带宽 / 算力约束；采样 / grammar 是同步点。",
     ],
     "followups": ["哪一步最容易成为 CPU 瓶颈？", "PD 分离时哪一步多出 KV 传输？", "冷路径与热循环差在哪？"],
     "anchorIds": ["vllm.scheduler.schedule", "vllm.kv_manager.computed", "vllm.runner.prepare", "vllm.runner.execute", "vllm.scheduler.update"], "mistake": "只背「调度 → 执行 → 采样」三段，说不出每步对应函数与代价。", "cred": "source"},

    {"id": "q07", "cat": "调度与主流程", "type": "原理", "diff": "高级",
     "q": "调度器为什么没有 prefill / decode 阶段之分？token budget 是怎么决定批组成的？",
     "answer": [
         "源码注释原话：There's no \"decoding phase\" nor \"prefill phase\" in the scheduler. {C('vllm.scheduler.no_phase')} 统一成「按 token 预算装批」后，prefill chunk 与 decode 可以在同一批里执行，不需要阶段切换的排空与同步。",
         "预算来源：max_num_batched_tokens（默认常量 2048 {C('vllm.const.batched_tokens')}）与 max_num_seqs（默认 128 {C('vllm.const.seqs')}）；running 请求先各拿增量 token，剩余预算按策略装 waiting（整段或 chunk）。",
         "实现顺序（概念上）：先保证 running 的 decode 不被饿死 → 用剩余预算推进 waiting 的 prefill（长请求切 chunk）→ 装配 SchedulerOutput → 不够块则抢占 {C('vllm.scheduler.preempt')}。",
         "公平性：默认 policy='fcfs'（可选 priority）{C('vllm.config.scheduler')}；防饿死要靠预算上限、chunked prefill 与配额 / 老化策略，而不是靠阶段切换。",
     ],
     "followups": ["chunked prefill 的代价？", "policy=priority 会有什么问题？", "budget 调大调小分别影响什么？"],
     "anchorIds": ["vllm.scheduler.no_phase", "vllm.scheduler.schedule", "vllm.const.batched_tokens", "vllm.const.seqs"], "mistake": "把调度器说成「先算完 prefill 再算 decode」；或者不知道 token budget 与 seq 上限是两个约束。", "cred": "source"},

    {"id": "q08", "cat": "调度与主流程", "type": "概念", "diff": "高级",
     "q": "连续批处理、Chunked Prefill、混合批是什么关系？各自解决什么问题、代价是什么？",
     "answer": [
         "连续批处理（continuous batching / iteration-level scheduling）：每个 step 重排 batch，完成的请求立刻离开、新请求立刻补位，不需要等整批结束；思想源见 Orca {R('orca')}。",
         "Chunked Prefill：把一个长 prompt 的 prefill 切成 chunk 跨步执行，避免它独占 GPU 导致 decode 的 TPOT 抖动；系统化工作见 Sarathi-Serve {R('sarathi')}。",
         "混合批（mixed chunk / mixed batch）：同一步里既有 prefill chunk 又有 decode token（vLLM 默认 enable_chunked_prefill=True 下即有混合能力 {C('vllm.config.scheduler')}；SGLang 需显式 enable_mixed_chunk，默认 False {C('sglang.server_args')}）。",
         "代价：调度步数与形状动态增加 → CPU 开销、块分配与图像捕获复杂；预算调大吞吐好但 TPOT 抖，调小 TPOT 稳但 TTFT 与 CPU 开销升。",
     ],
     "followups": ["为什么说 chunked prefill 不一定降 TTFT？", "混合批对 CUDA Graph 有什么影响？", "SGLang 的 enable_mixed_chunk 为什么默认关？"],
     "anchorIds": ["vllm.scheduler.schedule", "vllm.config.scheduler", "sglang.server_args"], "mistake": "把连续批处理说成「序列拼接 / packing」；或者认为 chunked prefill 一定能降 TTFT。", "cred": "source"},

    {"id": "q09", "cat": "调度与主流程", "type": "原理", "diff": "压轴",
     "q": "零开销（overlap）调度是怎么做的？为什么说它不是绝对的「零开销」，什么情况下会失效？",
     "answer": [
         "核心：CPU 侧调度（schedule / 块分配 / prepare）与 GPU 执行重叠。SGLang v0.4 的 zero-overhead batch scheduler 让 GPU 执行第 N 批时 CPU 已开始准备第 N+1 批的元数据 {R('sglang-v04-blog')}；vLLM V1 用独立的 EngineCore 与异步调度 / 重叠路径做同类优化（async_scheduling 声明 None，docstring 说 False 才禁用）{C('vllm.config.scheduler')} {R('vllm-v1-blog')}。",
         "拆解：CPU-S（调度）+ CPU-L（launch / 处理结果）+ GPU 三段流水；理想情况下 GPU 时间线无空洞，每步延迟收敛到纯 GPU 执行时间。",
         "不是绝对零：调度仍要花 CPU；当 CPU 时间 > GPU 时间（小模型、大 batch、复杂约束）时 GPU 仍要等。依赖上一步结果的环节（grammar mask 推进、投机接受判定）需要同步或占位符 / 提前计算才能重叠。",
         "失效场景：KV 不足触发抢占、需要同步读回采样结果、形状每步剧烈变化、Python / 锁竞争、异步队列深度不够（async_scheduling_depth 默认 2 只重叠 1 步）。",
     ],
     "followups": ["async_scheduling_depth 是什么？", "为什么约束解码难 overlap？", "怎么验证 overlap 生效了？"],
     "anchorIds": ["vllm.config.scheduler", "vllm.scheduler.schedule", "sglang.scheduler"], "mistake": "把 zero-overhead 说成「调度不耗 CPU」；正确说法是「把调度隐藏进 GPU 执行时间」。", "cred": "docs"},

    {"id": "q10", "cat": "调度与主流程", "type": "场景", "diff": "高级",
     "q": "前缀缓存命中率 100% 时，prefill 计算量是 0 吗？冷路径与热循环的关键差别在哪？",
     "answer": [
         "不是 0：命中跳过的是已缓存块的 KV 计算，但采样需要最后一个 prompt 位置的 logits，所以必须重算最后 1 个 token，源码注释原话 we must recompute the last token {C('vllm.kv.recompute_last')}。",
         "只有完整块进缓存：block_size 声明 None → 解析 64 {C('vllm.cache.block_default')} {C('vllm.const.block')}；尾块永远不命中，所以「100% 命中」实际是「除最后不足一块与最后 1 token 外全部命中」。",
         "冷路径：长 prompt 整段 prefill（或 chunk），块分配多、TTFT 由排队 + prefill 主导；热循环：只补尾部 + 1 token，decode 走规整批 + 图回放，TTFT 受缓存与传输 / 调度开销主导。",
         "实际命中率受前缀稳定性影响：共享 system prompt 高；工具输出、历史改写、时间戳会让前缀变化导致 miss。",
     ],
     "followups": ["块大小怎么影响命中？", "前缀哈希怎么算？", "怎么提升线上命中率？"],
     "anchorIds": ["vllm.kv.recompute_last", "vllm.cache.block_default", "vllm.const.block", "vllm.kv_manager.computed"], "mistake": "答「全命中 prefill 为 0」；或者以为所有 token 都缓存。", "cred": "source"},

    {"id": "q11", "cat": "调度与主流程", "type": "排障", "diff": "高级",
     "q": "怀疑 CPU 调度开销让 GPU 出现空洞，你怎么确认？怎么优化？",
     "answer": [
         "确认：对比开 / 关 overlap 与 CUDA Graph 的 step 时间；Nsight Systems 看 GPU 时间线空洞是否与 CPU 段（schedule / prepare / python）对齐；测 schedule 与 prepare 的耗时占比；观察 QPS 上升但 GPU 计算利用率下降。",
         "常见来源：每步重建 python 对象、块表 / 哈希遍历、tokenize / detokenize 抢占、grammar 状态机、结构化输出 mask、日志序列化。",
         "优化：overlap 调度（SGLang zero-overhead / vLLM async scheduling）{R('sglang-v04-blog')}、CUDA Graph 与编译、块大小调大减少块数、限制 max_num_seqs、把日志与统计移出关键路径、用更快的采样 / 分词实现。",
         "验证：优化后同样压测对比 TTFT / TPOT p99 与 GPU 时间线空洞占比；注意区分「GPU 计算变快」与「CPU 等待减少」。",
     ],
     "followups": ["为什么小模型更容易 CPU 瓶颈？", "CUDA Graph 能解决吗？", "max_num_seqs 与预算怎么配合？"],
     "anchorIds": ["vllm.config.scheduler", "vllm.runner.prepare", "vllm.scheduler.schedule"], "mistake": "只看 GPU 利用率就下结论；不会用时间线 / step 分解来证明。", "cred": "source"},

    # ================================================================ KV Cache (6)
    {"id": "q12", "cat": "KV Cache", "type": "概念", "diff": "高级",
     "q": "讲清 KV 块的生命周期：BlockPool、KVCacheBlock、引用计数、缓存与驱逐。",
     "answer": [
         "数据结构：KVCacheBlock 记录 block_id、ref_cnt、block_hash、前后空闲指针等 {C('vllm.kv_block')}；BlockPool 维护空闲块链表与已缓存块哈希表 {C('vllm.block_pool')}。",
         "分配：allocate_slots 为每步新 token 申请块 {C('vllm.kv_manager.alloc')}；空闲不足时 get_new_blocks 从链表取或驱逐 LRU 缓存块 {C('vllm.block_pool.new_blocks')} {C('vllm.block_pool.evict')}。",
         "缓存与共享：完整块通过 cache_full_blocks 登记哈希 {C('vllm.block_pool.cache_full')}；命中查询 get_cached_block {C('vllm.block_pool.cached')}；ref_cnt 表示被多少请求 / 分支共享，释放只减引用，归零后进入可驱逐状态 {C('vllm.kv_manager.free')}。",
         "驱逐是 LRU：被 touch 的块保持热度，空闲见底时从头回收；显存是预分配池，回收的是所有权与哈希状态而不是清零物理显存。",
     ],
     "followups": ["为什么释放不清零？", "ref_cnt 什么时候会大于 1？", "块大小怎么选？"],
     "anchorIds": ["vllm.kv_block", "vllm.block_pool", "vllm.block_pool.evict", "vllm.kv_manager.free"], "mistake": "说「释放就是把显存还给 GPU」；忽略了预分配池、引用计数与缓存状态。", "cred": "source"},

    {"id": "q13", "cat": "KV Cache", "type": "原理", "diff": "高级",
     "q": "前缀缓存为什么只缓存完整块？SGLang 的 RadixTree 与 vLLM 的块哈希有什么不同？",
     "answer": [
         "按块缓存是因为 KV 块是分配与回收的最小单位：只有完整块的 KV 内容才确定且可被任意请求复用；尾块会随生成继续变化，缓存它收益不稳定还可能浪费容量。",
         "vLLM：对完整块按内容计算哈希链（父块哈希 + 本块 token 等），查哈希表 O(1) 命中；只需存哈希与块元数据，结构简单 {C('vllm.block_pool.cached')} {C('vllm.block_pool.cache_full')}。",
         "SGLang：RadixCache 用基数树按前缀组织，match_prefix 做最长前缀匹配、insert 把新前缀挂上去 {C('sglang.radix_cache')} {C('sglang.radix_cache.match')} {C('sglang.radix_cache.insert')}；天然支持不同长度的共享前缀与节点分裂。",
         "两者都要处理：命中块增加引用、未命中重新分配、淘汰 / 驱逐策略（LRU）、完成或抢占后的释放；也都必须重算最后一个 token 取 logits {C('vllm.kv.recompute_last')}。",
     ],
     "followups": ["RadixTree 的复杂度？", "哈希碰撞怎么办？", "为什么块哈希链要包含父块？"],
     "anchorIds": ["sglang.radix_cache", "sglang.radix_cache.match", "sglang.radix_cache.insert", "vllm.block_pool.cache_full"], "mistake": "把 prefix cache 说成「存整条 prompt」，讲不出块粒度与哈希链。", "cred": "source"},

    {"id": "q14", "cat": "KV Cache", "type": "原理", "diff": "压轴",
     "q": "SGLang HiCache 的 L1 / L2 / L3 分别是什么？为什么不能把多台机器的内存凑成一个更大的 L2？",
     "answer": [
         "L1 = GPU HBM（单推理实例）；L2 = 主机 DRAM（实例私有，只在本节点本进程）；L3 = 分布式存储后端（file / Mooncake / 3FS / NIXL 等，可配置成集群共享）{R('sglang-hicache')}。",
         "L2 实例私有是官方文档明确的边界：即使同一节点上两个实例也不会读对方的 L2；跨实例复用只能靠 L3，所以调大 hicache-ratio / hicache-size 只是把私有 L2 变大，不解决跨实例共享。",
         "流程：本地 HiRadixTree 匹配 L1 / L2 → 未命中部分查 L3，命中长度超过阈值（文档默认 256 token）触发预取 → 预填充算完后按写回策略（write_through / write_through_selective / write_back）下沉。",
         "代价：L2 / L3 取回会占 PCIe / 网络带宽并与计算竞争，所以 HiCache 把预取与逐层计算重叠作为关键优化；命中太短或带宽被抢占时预取不划算。",
     ],
     "followups": ["HiCache 与 vLLM KV Connector 的关系？", "write_through 与 write_back 怎么选？", "HiRadixTree 记录了什么元数据？"],
     "anchorIds": ["sglang.radix_cache", "vllm.config.kv_transfer"], "mistake": "把 L2 当成跨实例共享缓存；或认为分层缓存能「免费扩容」并发。", "cred": "docs"},

    {"id": "q15", "cat": "KV Cache", "type": "算账", "diff": "高级",
     "q": "MLA 与 GQA 对 KV Cache 的影响有多大？请用数字说明，并指出这对 decode 意味着什么。",
     "answer": [
         "GQA：每 token KV = 2 × 层数 × KV 头数 × head_dim × 字节。以 70B 级（80 层、8 个 KV 头、head_dim 128、FP16）为例：2×80×8×128×2 = 327,680 B ≈ 320 KB/token。",
         "MLA（DeepSeek-V2/V3 思路）：把 KV 压缩为低秩潜向量 + 解耦 RoPE 分量，KV 维度不再随头数线性增长；相当于每 token 每层几百个元素量级（本课计算器默认 68.6 KB/token，仅作量级示例）{R('deepseek-v3')} {R('flashmla')}。",
         "对 decode：8K 上下文、batch=32 时，GQA 的 KV 读取 ≈ 320 KB × 8192 × 32 ≈ 80 GB，是权重读取（FP16 70B / TP=8 ≈ 17.5 GB/卡）的数倍；MLA 同条件下 KV 读取只有约 17 GB（全模型口径），瓶颈结构完全不同。",
         "结论：decode 受「权重 + KV 读取字节」约束，MLA / GQA / KV 量化都是在压这一项；但 MLA 需要专门内核（FlashMLA）与训练侧配合，不能简单「换个结构」。",
     ],
     "followups": ["MLA 的代价是什么？", "为什么说长上下文 decode 更吃 KV？", "KV 量化能再省多少？"],
     "anchorIds": ["vllm.config.cache"], "mistake": "只会说「MLA 省显存」，不会换算到每 token 字节与 decode 读取带宽。", "cred": "infer"},

    {"id": "q16", "cat": "KV Cache", "type": "场景", "diff": "高级",
     "q": "显存不够时你有哪些手段？请按「对 SLO 的影响 × 实现成本」排序。",
     "answer": [
         "先确认瓶颈是 KV 容量还是调度：如果 KV 使用率长期高且频繁抢占，说明容量不足；如果只是短时峰值，优先背压 / 限流。",
         "提效（改字节）：GQA / MLA、KV 量化（FP8 / INT8 {R('vllm-quant-doc')}）、滑窗 / 稀疏注意力、缩短 max_model_len。",
         "提效（改结构）：TP / PCP / DCP 分摊 KV，DP 副本分流；PD 分离让 decode 池专注 KV。",
         "换空间：分层 KV（HiCache / LMCache / vLLM kv_offloading）{R('sglang-hicache')} {R('lmcache-docs')}；代价是取回延迟与带宽竞争。",
         "接受代价：抢占重算（V1 是释放块 + num_computed_tokens=0 回 waiting 队首）{C('vllm.scheduler.preempt')} {C('vllm.preempt_recompute')}，代价是未来一次完整 prefill，反复抢占会导致抖动。",
     ],
     "followups": ["为什么抢占后放队首而不是队尾？", "kv_offloading 什么时候不划算？", "怎么监控「快被抢占」？"],
     "anchorIds": ["vllm.scheduler.preempt", "vllm.preempt_recompute", "vllm.config.cache", "vllm.config.kv_transfer"], "mistake": "只列手段不排序、不谈代价；或被问「抢占是 swap 吗」时答错。", "cred": "source"},

    {"id": "q17", "cat": "KV Cache", "type": "原理", "diff": "高级",
     "q": "KV Cache 量化（如 FP8）的收益和风险是什么？为什么它对 decode 特别有吸引力？",
     "answer": [
         "收益：把 KV 从 2 字节降到 1 字节，在保持结构不变的前提下直接减半 KV 读取字节与容量，从而降低 decode 步时（访存受限）并提高可承载上下文 / 并发。",
         "实现：vLLM 通过 cache_dtype 配置（'auto' 默认跟随模型 dtype，支持 fp8 等；CUDA 11.8+ 支持 fp8_e4m3 / e5m2）{C('vllm.config.cache')} {R('vllm-quant-doc')}；SGLang 对应 kv_cache_dtype，默认 'auto' {C('sglang.server_args')}。",
         "风险：量化误差会累积到注意力输出，长上下文、低温度、数学 / 代码任务更容易暴露；需要 per-head / per-tensor 缩放因子与校准，缩放本身有开销；不是所有后端 / 内核都支持。",
         "落点：把「权重 / 激活量化」与「KV 量化」分开讲——前者省 GEMM 与权重读取，后者省 KV 读写；decode 的带宽瓶颈往往让 KV 量化收益更直接，但评审必须看精度回归。",
     ],
     "followups": ["缩放因子怎么选？", "为什么 decode 比 prefill 更受益？", "精度掉了怎么评估？"],
     "anchorIds": ["vllm.config.cache", "sglang.server_args"], "mistake": "把 KV 量化与 weight quantization 混为一谈；或者只说省显存不提精度与内核支持。", "cred": "source"},

    # ================================================================ 并行与MoE (6)
    {"id": "q18", "cat": "并行与MoE", "type": "概念", "diff": "高级",
     "q": "TP、PP、DP、EP、CP 各切什么、通信什么、通常放在哪一层？",
     "answer": [
         "TP：按矩阵维度切每层权重，每层 AllReduce；通信最密，适合机内 NVLink 域 {C('vllm.config.parallel')} {R('megatron-tp-pp')}。",
         "PP：按层切阶段，阶段间点对点传激活；可跨机，但需要微批填气泡。",
         "DP：副本并行，扩吞吐；推理里副本间不共享 KV，所以路由要考虑 KV 亲和。",
         "EP：MoE 专家分片，token 经 AllToAll 去对应专家卡再回来；受互联带宽与负载均衡约束，代表通信库 DeepEP {R('deepep')}。",
         "CP / PCP / DCP：切序列或 KV 维度。vLLM 的 prefill_context_parallel_size 切 prefill 序列（扩大 world size 但不增加 KV 分片数），decode_context_parallel_size 分片 decode KV 但不扩 world size {C('vllm.config.parallel')}。",
     ],
     "followups": ["为什么 TP 一般不跨机？", "PP 气泡怎么算？", "DP Attention 和普通 DP 差在哪？"],
     "anchorIds": ["vllm.config.parallel", "sglang.parallel_fields"], "mistake": "把 EP 说成「专家做张量并行」；EP 是按专家切分并伴随 AllToAll。", "cred": "source"},

    {"id": "q19", "cat": "并行与MoE", "type": "算账", "diff": "高级",
     "q": "TP=8 跑一层注意力，权重 / 激活规约的通信量怎么算？什么时候 TP 反而拖慢？",
     "answer": [
         "通信量：Ring AllReduce 每卡约 2(N−1)/N × M（N=8 时 1.75M），AllGather / ReduceScatter 约 (N−1)/N × M（0.875M）；M 是参与规约的数据字节数。",
         "耗时：每卡字节 / 有效带宽 + 同步延迟；机内 NVLink 带宽高，TP=8 通常可接受；跨机 TP 直接撞 IB 上限。",
         "TP 变慢的条件：并行度过大导致每卡矩阵太小、算术强度下降；通信 / 同步在每层叠加；跨机 TP；小 batch 时计算更少、通信占比更高。",
         "组合原则：机内 TP + 跨机 PP / DP；MoE 考虑 EP 的 AllToAll 成本；长上下文再叠加 PCP / DCP。用通信计算器与 roofline 一起判断。",
     ],
     "followups": ["NVLink 与 IB 的带宽差多少？", "AllReduce 与 AllGather 什么时候出现？", "自定义 all-reduce 有什么用？"],
     "anchorIds": ["vllm.config.parallel", "nccl.topo_compute"], "mistake": "只背 2(N−1)/N×M 公式，不会把它折算成耗时或与互联等级挂钩。", "cred": "infer"},

    {"id": "q20", "cat": "并行与MoE", "type": "原理", "diff": "高级",
     "q": "MoE 的专家并行（EP）为什么难？DeepEP 与负载均衡各解决什么？",
     "answer": [
         "显存收益：每卡只存 E/EP 个专家（+ 冗余专家），权重显存约为 1/EP {C('vllm.config.parallel')}；计算收益：每 token 只激活 topk 个专家。",
         "代价：每 token 要 AllToAll 发到对应专家卡再组合回来；流量稀疏、动态、非均匀，解码阶段小包对延迟极敏感；跨机 EP 还要 RDMA 与 GPU 直接发起。",
         "DeepEP：面向高吞吐训练与低延迟推理的 AllToAll 内核，结合 NVLink / RDMA 做 token 分发与组合 {R('deepep')}；vLLM 的 all2all_backend 默认 'auto'，会按硬件、并行布局、精度选不同后端 {C('vllm.config.parallel')}。",
         "负载均衡：热门专家是木桶，enable_eplb（默认 False）与冗余专家做专家放置均衡；DeepSeek-V3 使用无辅助损失负载均衡训练策略 {R('deepseek-v3')}。",
     ],
     "followups": ["EP 度怎么定？", "AllToAll 与 AllReduce 的差别？", "为什么专家负载会不均？"],
     "anchorIds": ["vllm.config.parallel", "mooncake.transfer_engine"], "mistake": "以为 EP 没有通信代价；或把 EPLB 与路由层负载均衡混为一谈。", "cred": "source"},

    {"id": "q21", "cat": "并行与MoE", "type": "概念", "diff": "高级",
     "q": "SGLang 的 DP Attention（数据并行注意力）解决什么问题？和普通 DP 有什么不同？",
     "answer": [
         "普通 DP：每个副本完整独立，KV 不共享，扩吞吐靠副本；但对 MoE 模型，每副本都要存全部专家权重，显存浪费大。",
         "DP Attention：不同 DP rank 各自处理不同请求 / 不同 batch 类型（prefill / decode / extend / idle），attention 部分完全并行，只在 MoE 层前后做必要的同步与 token 路由；这样既扩了 attention 的并行度，又减少 KV 重复存储与 MoE 权重重复。",
         "动机（当时背景）：DeepSeek 类 MLA + MoE 模型在 TP 下 MLA 头数受限、TP 通信重；DP Attention 把序列 / 请求维度摊到更多 rank，提高吞吐 {R('sglang-v04-blog')}。",
         "代价：DP rank 间要同步 MoE 的 token 分发与负载（本质是把 AllToAll / AllGather 放进 MoE 层），实现与调试复杂；需要负载均衡避免部分 rank 空闲。",
     ],
     "followups": ["为什么 MLA 让 TP 变难？", "DP Attention 与 EP 怎么配合？", "空闲 rank 怎么处理？"],
     "anchorIds": ["sglang.parallel_fields", "vllm.config.parallel"], "mistake": "把 DP Attention 说成普通 DP；讲不出「只在 MoE 前后同步」这个关键。", "cred": "docs"},

    {"id": "q22", "cat": "并行与MoE", "type": "原理", "diff": "高级",
     "q": "DP 多副本下 KV 不共享，网关 / 路由层怎么做才能让前缀缓存真正生效？",
     "answer": [
         "问题：轮询 / 随机会把相同前缀的请求打到不同副本，每个副本都要重算，前缀缓存形同虚设，TTFT 与 prefill 算力浪费。",
         "做法：路由键取「前缀哈希 / 会话 ID / 租户 + 模型」，保证同前缀或同会话落同一副本（一致性哈希 + 虚拟节点摊平热点）；同时叠加负载上限，避免热点副本过载。",
         "跨副本共享的补充：靠 L3 缓存（HiCache L3 / LMCache / Mooncake 等外部 KV）实现跨实例复用 {R('sglang-hicache')} {R('lmcache-docs')}；路由与全局缓存互补。",
         "标准与工程：Gateway API Inference Extension 把 KV 感知路由 / 队列感知路由标准化 {R('gateway-inference')}；实现参考 llm-d {R('llmd-repo')} 与 Dynamo {R('dynamo-repo')}。",
     ],
     "followups": ["一致性哈希怎么处理副本增减？", "热点前缀怎么破？", "怎么衡量路由带来的命中率提升？"],
     "anchorIds": ["vllm.kv_manager.computed", "sglang.radix_cache.match"], "mistake": "路由只按连接数 / 轮询；不把「缓存亲和」当成路由的一等目标。", "cred": "docs"},

    {"id": "q23", "cat": "并行与MoE", "type": "场景", "diff": "压轴",
     "q": "MoE 模型一定比同激活参数量的 Dense 模型更省成本吗？",
     "answer": [
         "算力上是省的：每 token 只激活 topk 个专家，FLOPs 远小于总参数量对应的 Dense 模型；但总参数仍要全部装进显存（或分布到多卡）。",
         "通信代价：EP 需要 AllToAll，EP 度越高、跨机越多，AllToAll 的带宽与尾延迟越明显；低 QPS / 小 batch 时通信更难被计算掩盖。",
         "负载不均：热门专家会造成木桶效应，需要 EPLB / 冗余专家 / 路由均衡，增加显存与调度复杂度 {C('vllm.config.parallel')} {R('deepep')}。",
         "结论：用「总成本（卡时 × 单价 + 网络 + 运维）」比较，而不是单 token FLOPs；高并发、节点内 EP、通信优化到位时 MoE 优势大；低负载或网络受限时可能被通信吃回去。",
     ],
     "followups": ["MoE 的显存怎么算？", "EP 度受限怎么办？", "MoE 与量化 / 投机能叠加吗？"],
     "anchorIds": ["vllm.config.parallel"], "mistake": "只比较激活参数量；不提显存、AllToAll 与负载均衡。", "cred": "infer"},

    # ================================================================ 性能与量化 (5)
    {"id": "q24", "cat": "性能与量化", "type": "算账", "diff": "高级",
     "q": "70B、FP16、TP=8、batch=32、8K 上下文，decode 每步时间下限怎么估？瓶颈在哪？",
     "answer": [
         "假设：GQA 320 KB/token（全模型 KV）；权重 FP16 70B × 2 B = 140 GB，TP=8 后每卡 17.5 GB。",
         "每步每卡读取：KV 按 TP 分片，全模型 KV = 320 KB × 8192 × 32 ≈ 80 GB，分片后约 10 GB/卡；合计约 27.5 GB/卡。",
         "带宽下限：27.5 GB / 3350 GB/s ≈ 8.2 ms；算力项 2 × 70e9 × 32 / 8 卡 ≈ 0.56 TFLOPs/卡，相对 989 TFLOPS 峰值只需约 0.6 ms——远小于带宽时间，所以是典型访存受限。",
         "实际 TPOT 还要加：注意力计算、通信、采样、调度 / prepare；结论是「先降 KV 字节（KV 量化 / GQA→MLA）或增大 batch，而不是先换 GEMM」。",
     ],
     "followups": ["batch 多大才变算力受限？", "为什么 KV 项这么大？", "这些数字没算哪些开销？"],
     "anchorIds": [], "mistake": "漏掉 KV 读取只算权重；或者单位换算错（GB vs Gb）。", "cred": "infer"},

    {"id": "q25", "cat": "性能与量化", "type": "概念", "diff": "高级",
     "q": "CUDA Graph 有哪几种模式？PIECEWISE 与 FULL 的区别是什么？什么时候会失效？",
     "answer": [
         "枚举：NONE=0、PIECEWISE=1、FULL=2，以及组合 FULL_DECODE_ONLY=(FULL, NONE)、FULL_AND_PIECEWISE=(FULL, PIECEWISE) {C('vllm.config.cudagraph_mode')}。",
         "PIECEWISE：只把适合入图的片段（如注意力之外的部分）录成图，不兼容的算子留在图外，兼顾灵活性与 launch 开销；docstring 注明 v1 默认 PIECEWISE。FULL：整批全图回放，适合小模型 / 短 prompt，但要求形状固定、对后端有要求。",
         "生效过程：cudagraph_mode 声明 None，进入 resolve_cudagraph_mode_and_sizes 时 None / NONE 会落回 NONE；否则按 attention backend 对 CUDA Graph 的支持等级降级（如降为 FULL_AND_PIECEWISE 或 FULL_DECODE_ONLY）{C('vllm.config.compilation')}。",
         "失效：形状超出 capture 尺寸、投机解码导致 query 长度变化、grammar / 动态控制流、后端不支持、调度频繁变化；enforce_eager=True 会同时关掉 torch.compile 与 CUDA Graph {C('vllm.config.model')}。",
     ],
     "followups": ["capture sizes 怎么选？", "为什么 PIECEWISE 需要编译？", "图捕获占多少显存？"],
     "anchorIds": ["vllm.config.cudagraph_mode", "vllm.config.compilation", "vllm.config.model"], "mistake": "看到声明 None 就答「默认关闭」；或者说「FULL 一定更快」。", "cred": "source"},

    {"id": "q26", "cat": "性能与量化", "type": "原理", "diff": "高级",
     "q": "投机解码的加速比怎么算？α、γ、draft 成本 c 各是什么？EAGLE / Medusa / MTP 有什么不同？",
     "answer": [
         "每轮期望接受 token 数 E = (1 − α^(γ+1)) / (1 − α)（γ 为候选数，α 为单 token 接受率）；每轮耗时 ≈ 1 + γ·c（c 为 draft 单步相对 target 的成本）；加速比 ≈ E / (1 + γ·c){R('spec-decode')}。",
         "α 取决于任务与 draft 质量：代码补全、格式化输出、摘要改写高；开放对话低。c 取决于 draft 模型大小与是否需要额外前向；实际还要算 draft 的 KV 显存与 verify 的大 batch 带宽压力。",
         "EAGLE：在特征层做 draft 的投机方法 {R('eagle')}；Medusa：多个解码头并行预测 {R('medusa')}；MTP（DeepSeek-V3 多 token 预测）：把 draft 头融进主模型训练 {R('deepseek-v3')}。vLLM 支持的方法与配置入口见官方文档 {R('vllm-spec-doc')}。",
         "结论：γ 并非越大越好；α 低于阈值（用计算器算「加速比 = 1 的 α」）时应关掉投机；上线前要同口径对比 TTFT / TPOT 与精度。",
     ],
     "followups": ["为什么 γ 增大会降低 α？", "投机解码与 grammar 冲突吗？", "怎么测 α？"],
     "anchorIds": ["vllm.config.speculative"], "mistake": "说「投机解码固定加速 2-3 倍」；不讲 α、γ、c 与负载依赖。", "cred": "docs"},

    {"id": "q27", "cat": "性能与量化", "type": "概念", "diff": "高级",
     "q": "FP8、INT4、AWQ、GPTQ 有什么区别？KV Cache 量化与它们是一回事吗？",
     "answer": [
         "从对象分：权重量化（W4A16 / W8A8 / FP8）改的是权重与部分激活的存储 / 计算精度；KV Cache 量化（vLLM cache_dtype、SGLang kv_cache_dtype）改的是 KV 存储类型 {C('vllm.config.cache')} {C('vllm.config.model')}。",
         "FP8：8 位浮点，硬件（Hopper 及以后）原生支持 GEMM 加速，训练与推理都能用 {R('transformer-engine')} {R('deepseek-v3')}；收益主要在省权重读取与提算力利用率，需要缩放因子与精度评估。",
         "INT4 类（AWQ / GPTQ）：4 位整数量化权重，显存约为 FP16 的 1/4，decode 带宽收益大；通常需要校准数据集，低比特下精度风险更高，激活仍多保持 FP16。",
         "选择：decode 带宽受限 → 量化收益直接；prefill 算力受限且硬件支持 FP8 → 用 FP8 内核；无论哪种都要看精度回归、算子 / 内核支持与是否与投机解码 / 图捕获兼容 {R('vllm-quant-doc')}。",
     ],
     "followups": ["为什么 decode 更受益于量化？", "AWQ 与 GPTQ 的差别？", "KV 量化精度怎么评估？"],
     "anchorIds": ["vllm.config.model", "vllm.config.cache"], "mistake": "把 weight quantization 与 KV 量化混为一谈；或者不提硬件支持与精度风险。", "cred": "source"},

    {"id": "q28", "cat": "性能与量化", "type": "场景", "diff": "高级",
     "q": "线上发现 GPU 没打满、吞吐上不去，你会按什么假设逐项排除？",
     "answer": [
         "假设 1：CPU 侧是短板——schedule / prepare / tokenize / 日志占用高，GPU 时间线出现空洞；验证：Nsight Systems 看空洞对齐、对比开 / 关 overlap 与 graph。",
         "假设 2：访存受限——batch 小、权重 / KV 读取字节大，算术强度低于拐点；验证：用 roofline 计算器与 ncu 看 HBM 带宽利用率，优化方向是量化 / 大 batch / 降 KV 字节。",
         "假设 3：内核效率差——kernel 未融合、launch 开销大、attention 后端不合适；验证：ncu kernel 级指标、对比不同后端 / 编译配置。",
         "假设 4：通信等待——TP 跨机、PP 气泡、EP AllToAll 不均；验证：NCCL 拓扑与通信时间占比、每卡 step 时间分布。假设 5：负载不均 / 慢节点（straggler）；假设 6：抢占重算、请求长度分布极端、路由热点。每条假设都要落到可观测指标或实验，而不是凭感觉换引擎。",
     ],
     "followups": ["怎么区分 CPU 瓶颈与 GPU 瓶颈？", "ncu 看哪些指标？", "有什么「一分钟能判断」的信号？"],
     "anchorIds": ["vllm.perf_stats", "vllm.runner.prepare"], "mistake": "只回答「调大 batch / 换内核」；没有假设与验证手段。", "cred": "source"},

    # ================================================================ 训练系统 (5)
    {"id": "q29", "cat": "训练系统", "type": "算账", "diff": "高级",
     "q": "70B 模型、混合精度 Adam、ZeRO-0/1/2/3 下每卡静态显存各是多少？DP=64、TP=8 怎么组合？",
     "answer": [
         "全量混合精度 Adam 约 16 B/param：2（权重）+ 2（梯度）+ 12（FP32 主权重 / 一阶 / 二阶矩）；70B × 16 = 1.12 TB。",
         "ZeRO-1：优化器状态按 DP 切分 ≈ 4 + 12/DP B/param；ZeRO-2：梯度也切 ≈ 2 + 14/DP B/param；ZeRO-3 / FSDP：参数也切 ≈ 16/DP B/param {R('zero')} {R('fsdp')}。",
         "以 DP=64 为例：ZeRO-3 每卡约 16/64 × 70 GB ≈ 17.5 GB（未计 TP / 缓冲）；若再 TP=8，TP 组内只存 1/8 的权重 / 激活（同时优化器状态与梯度也随 TP 切分，这里给的是量级估算，面试时说明简化假设）。",
         "剩下显存要放激活（随 batch × 序列长度增长）、通信缓冲与碎片；不够时加重计算 / 序列并行 / offload。",
     ],
     "followups": ["ZeRO-3 通信增了什么？", "激活显存怎么估？", "16 B/param 是谁提出来的？"],
     "anchorIds": ["vllm.config.parallel"], "mistake": "把静态显存公式直接当总显存，忘了激活与缓冲；或记错 ZeRO-1/2/3 各切什么。", "cred": "infer"},

    {"id": "q30", "cat": "训练系统", "type": "原理", "diff": "高级",
     "q": "训练里的 TP、PP、DP、SP / CP 怎么摆？为什么会有气泡？",
     "answer": [
         "TP 放机内（每层都通信，依赖 NVLink）；PP 跨机（只传层间激活），但需要多个微批填充，气泡比例与「微批数 / 阶段数」相关 {R('megatron-tp-pp')}。",
         "DP 扩吞吐，梯度 AllReduce（配 ZeRO 变 ReduceScatter / AllGather）；SP / CP 切序列维度，解决长序列激活显存，需要 attention 侧的通信与重排。",
         "气泡：PP 各阶段互相等待（前向与反向依赖），micro-batch 少时最明显；常用交错调度（interleaved / 1F1B）与更多微批缓解。",
         "落点：先说「放不放得下」（静态 + 激活），再说「通信与气泡」（TP 机内、PP 跨机 + 微批、CP 只在长序列时上），最后说 MFU 与扩展效率 {R('megatron-repo')}。",
     ],
     "followups": ["1F1B 是什么？", "SP 与 TP 的关系？", "为什么 CP 在长上下文训练里必要？"],
     "anchorIds": ["vllm.config.parallel", "nccl.topo_compute"], "mistake": "把 PP 当「跨机 TP」；或完全不知道气泡与微批的关系。", "cred": "docs"},

    {"id": "q31", "cat": "训练系统", "type": "概念", "diff": "高级",
     "q": "MFU 是什么？训练一步的 FLOPs 为什么约等于 6ND？MFU 低一定是坏事吗？",
     "answer": [
         "MFU = 实测有效算力 / 集群峰值算力（Model FLOPs Utilization）；一步训练 FLOPs ≈ 6 × 参数量 N × token 数 D（前向约 2ND、反向约 4ND）{R('zero')}。",
         "影响因素：并行气泡、重计算多算的 FLOPs、padding、通信等待、数据加载、故障重启、低精度 / 算子效率、模型结构（注意力长序列项未含在 6ND 中）。",
         "MFU 低不一定是坏事：长序列 / 小 batch / 重计算多的场景 MFU 天然低，但可能是为显存或收敛必要的；反过来 MFU 高也可能是大量 padding 的无用计算。",
         "落点：还要看「有效吞吐（tokens/s per GPU）、扩展效率、收敛质量与单位 token 成本」；汇报时说清口径与假设。",
     ],
     "followups": ["6ND 的假设是什么？", "怎么提升 MFU？", "MFU 与硬件利用率区别？"],
     "anchorIds": [], "mistake": "只会背公式，不会解释 MFU 低的可能原因与 6ND 的适用假设。", "cred": "infer"},

    {"id": "q32", "cat": "训练系统", "type": "场景", "diff": "高级",
     "q": "长上下文训练（如 128K）显存怎么解？有哪些手段、代价是什么？",
     "answer": [
         "激活是主要矛盾：激活显存随 batch × 序列长度 × 隐藏维 × 层数增长；先定位是权重 / 优化器状态还是激活（用显存快照或估算）。",
         "减激活：activation checkpointing（用约 1/3 额外 FLOPs 换大幅显存下降，系数属经验推断）；selective recompute；序列并行 / 上下文并行（把序列维切到多卡）；offload（CPU 卸载，慢但省）。",
         "提效率：FlashAttention 的 IO 感知避免 N×N 物化 {R('flash-attention')} {R('flash-attention-2')}；融合算子减少中间张量；BF16 / FP8 混合精度 {R('transformer-engine')}。",
         "落点：先给「显存预算表」（静态 / 激活 / 临时缓冲 / 通信），再按「收益 / 额外算力 / 通信」排序；长序列往往必须 SP / CP + 重计算 + FlashAttention 组合。",
     ],
     "followups": ["重计算为什么只多约 1/3 计算？", "CP 的通信是什么？", "offload 值得吗？"],
     "anchorIds": ["vllm.config.parallel"], "mistake": "只说「加重计算」；没有区分静态显存与激活，也没有给顺序。", "cred": "docs"},

    {"id": "q33", "cat": "训练系统", "type": "排障", "diff": "高级",
     "q": "训练 loss 突然 NaN，或者吞吐掉了 30%，你怎么分头排查？",
     "answer": [
         "loss / NaN：先看是否在固定 step / 特定数据出现（数据脏样本），看梯度范数与 loss scale（混合精度溢出），看学习率 warmup 与是否改了模型 / 优化器 / 重计算；FP8 训练还要看缩放因子与量化粒度 {R('transformer-engine')} {R('deepseek-v3')}。",
         "吞吐掉：先确认是全节点还是个别卡 / 节点（straggler）——对比各 rank step 时间；再分阶段计时（数据、forward、backward、通信、optimizer、checkpoint）。",
         "常见原因：某节点降频 / 网络拥塞、checkpoint 写入争抢、数据加载瓶颈、微批或重计算配置被改、并行拓扑变化、其他任务抢占资源。",
         "落点：止损（隔离坏节点 / 回滚配置 / 从最近 checkpoint 恢复），同时保留现场（rank 级指标、NCCL 日志、loss scale 曲线）做根因。",
     ],
     "followups": ["怎么定位 straggler？", "检查点频率怎么权衡？", "如何复现 NaN？"],
     "anchorIds": ["nccl.topo_compute", "vllm.perf_stats"], "mistake": "只说「调小学习率」「加大 batch」；没有分层排查与证据。", "cred": "docs"},

    # ================================================================ 网络与传输 (4)
    {"id": "q34", "cat": "网络与传输", "type": "概念", "diff": "高级",
     "q": "IB 与 RoCE 怎么选？PFC 和 ECN 各解决什么问题？为什么会发生 PFC 风暴？",
     "answer": [
         "IB：原生低延迟无损网络，生态与大模型训练优化成熟，成本高；RoCEv2：以太网上承载 RDMA，成本低、可与业务网融合，但需要在无损 / 拥塞控制上做配置。",
         "PFC（Priority Flow Control）：链路级反压，在缓冲区将满时按优先级暂停对端发送，避免丢包；风险是反压扩散、形成 PFC 风暴 / 死锁（尤其是多跳、共享缓冲配置不当时）。",
         "ECN + DCQCN：端到端拥塞标记与速率调节，让发送端在触发 PFC 之前主动降速，减少 PFC 触发频率；两者通常是组合使用。",
         "落点：能说清「无损是靠反压换来的，反压本身有代价」；调优前先确认拓扑（rail-optimized / fat-tree）与队列规划，再谈参数。",
     ],
     "followups": ["rail-optimized 是什么？", "为什么 RoCE 对丢包敏感？", "怎么观测 PFC 计数？"],
     "anchorIds": ["nccl.topo_compute", "nccl.param_macro"], "mistake": "把 RoCE 当「跑在以太网上的 IB 无需配置」；忽视 PFC / ECN 与拓扑规划。", "cred": "docs"},

    {"id": "q35", "cat": "网络与传输", "type": "算账", "diff": "高级",
     "q": "PD 分离时 KV 传输量怎么估算？8K token 的 MLA 模型在 400G IB 上大概多久？",
     "answer": [
         "公式：KV 体积 = 输入 token 数 × 每 token KV 字节；传输耗时 = KV 体积 / 有效带宽；聚合带宽 = QPS × 每请求 KV 体积。",
         "以 68.6 KB/token 为例：8K 输入 ≈ 0.55 GB；400G IB 理论 50 GB/s，按有效 40 GB/s 算约 14 ms（理论线速下约 11 ms）。",
         "对比：同一请求的 prefill 计算时间取决于单卡 prefill 吞吐（通常几十到上百毫秒），若传输只占 TTFT 的 10%-20% 以内通常可接受；否则考虑 KV 量化 / 同机部署 / 更高带宽 / 前缀复用。",
         "实现：Mooncake 的 TransferEngine 提供统一传输接口 {C('mooncake.transfer_engine')}，RDMA 路径为 RdmaTransport {C('mooncake.rdma')}，多后端由 MultiTransport 组合 {C('mooncake.multi_transport')}；架构见论文 {R('mooncake-paper')}。",
     ],
     "followups": ["QPS=20 时聚合带宽是多少？", "KV 量化传输能省多少？", "为什么说小 KV 传得比算得贵？"],
     "anchorIds": ["mooncake.transfer_engine", "mooncake.rdma", "mooncake.multi_transport", "vllm.config.kv_transfer"], "mistake": "把 Gb/s 当 GB/s；或只算单请求不算聚合带宽。", "cred": "infer"},

    {"id": "q36", "cat": "网络与传输", "type": "原理", "diff": "高级",
     "q": "NCCL 的 Ring 与 Tree 算法分别适合什么？为什么说拓扑决定 NCCL 表现？",
     "answer": [
         "AllReduce 的两类：Ring 按环流水传输，大数据量时带宽利用率高；Tree 分层归约，延迟更低，适合中小消息和多级域拓扑。",
         "拓扑：NCCL 在初始化时调用 ncclTopoCompute 搜索系统拓扑（节点内 NVLink / PCIe、节点间 IB 等），据此选择算法、通道数与路径 {C('nccl.topo_compute')}。",
         "调参：NCCL 环境变量由 NCCL_PARAM 宏统一声明与读取 {C('nccl.param_macro')}；调优前先确认拓扑与消息大小，盲目设参数可能选到更差路径。",
         "落点：训练 / EP 场景里，放置策略（同环 / 同 rail）比调参数更影响结果；看 NCCL 日志的 bus bandwidth 与拓扑图能验证。",
     ],
     "followups": ["怎么验证 NCCL 用了哪个算法？", "跨机 TP 为什么差？", "SHARP 是什么？"],
     "anchorIds": ["nccl.topo_compute", "nccl.param_macro"], "mistake": "把 Ring / Tree 说成「所有 GPU 都走一条路」；不知道 ncclTopoCompute 的作用。", "cred": "source"},

    {"id": "q37", "cat": "网络与传输", "type": "场景", "diff": "高级",
     "q": "PD 分离时 KV 传输失败或拥塞，你怎么设计降级与排障？",
     "answer": [
         "配置层：vLLM 的 kv_load_failure_policy 声明默认 'fail'（立即失败），可设 'recompute'（把请求重新调度去重算失败块）{C('vllm.config.kv_transfer')}；SGLang 侧可通过 transfer_backend 与 ib_device 等配置 {C('sglang.disagg_fields')}。",
         "降级：recompute 会把压力转给 prefill 池，需限流 / 限制重试次数防二次雪崩；也可准备「回退单池」的开关作为兜底。",
         "排障：看传输失败率与耗时 p99、KV 大小与聚合带宽是否超线速、PFC / ECN / 重传计数、两端实例数量是否错配、是否某条 rail / 网卡降速。",
         "架构：用带多后端 / 多路径能力的传输引擎（Mooncake MultiTransport / RdmaTransport {C('mooncake.multi_transport')}；NIXL {R('nixl-repo')}）并做好连接超时与重试预算。",
     ],
     "followups": ["为什么默认是 fail 不是 recompute？", "怎么估 KV 传输的带宽上限？", "如何做到 PD 无状态？"],
     "anchorIds": ["vllm.config.kv_transfer", "sglang.disagg_fields", "mooncake.multi_transport", "mooncake.rdma"], "mistake": "把 recompute 当无副作用；或不知道默认策略是 fail。", "cred": "source"},

    # ================================================================ 平台与调度 (4)
    {"id": "q38", "cat": "平台与调度", "type": "概念", "diff": "高级",
     "q": "一个 GPU Pod 在 Kubernetes 里是怎么被调度到节点并拿到卡的？",
     "answer": [
         "资源发现：Device Plugin 向 kubelet 注册 GPU 资源（数量 / 型号 / 健康），kubelet 上报到 Node 状态，Pod 用 nvidia.com/gpu 等扩展资源申请 {R('k8s-device-plugin')}。",
         "调度：默认调度器对每个 Pod 走调度周期，核心入口 scheduleOnePod（Filter → Score → 假设 / 占位 → 绑定）{C('k8s.schedule_one')}；扩展资源不足、污点 / 亲和 / 拓扑约束不满足都会被过滤。",
         "绑定后：kubelet 拉起容器，Device Plugin 的 Allocate 返回设备 id，运行时挂载设备；HAMi 等方案还会在调度器扩展点做 vGPU 切分与设备分配 {C('hami.scheduler')} {C('hami.new_scheduler')}。",
         "批任务补充：Volcano / Kueue 会在队列层做配额与 gang 准入 {R('kueue-docs')} {R('volcano-site')}，Pod 进入调度前先过队列闸门。",
     ],
     "followups": ["为什么 Pod Pending 但节点有空卡？", "HAMi 是怎么改调度器的？", "gang 调度解决什么？"],
     "anchorIds": ["k8s.schedule_one", "hami.scheduler", "hami.new_scheduler"], "mistake": "以为 K8s 原生认识 GPU；或不知道 Device Plugin 与 Allocate 步骤。", "cred": "source"},

    {"id": "q39", "cat": "平台与调度", "type": "概念", "diff": "高级",
     "q": "MIG、MPS、HAMi vGPU 三者怎么选？隔离性和利用率怎么权衡？",
     "answer": [
         "MIG：NVIDIA 硬件级切分，实例间有独立显存 / 计算 / 故障域，隔离强；规格组合受 GPU 型号限制，不能跨实例聚合显存。",
         "MPS：软件级并发共享，适合单租户多任务 / 小模型高并发；隔离弱（一个进程崩可能影响其他），需要配好算力限制。",
         "HAMi：K8s 生态的异构设备共享方案，在调度层做 vGPU 切分与分配，支持多种卡，Go 实现的调度器入口见 {C('hami.scheduler')} {C('hami.new_scheduler')} {R('hami-repo')}；隔离强度取决于设备插件实现。",
         "选择：多租户强隔离选 MIG；单租户利用率优先选 MPS；平台统一管理与异构卡选 HAMi；最后都要结合推理/训练负载的显存与 SLO 做压测。",
     ],
     "followups": ["能超卖吗？", "怎么防止共享卡的噪声？", "vGPU 对推理 KV 显存有什么影响？"],
     "anchorIds": ["hami.scheduler", "ascend.platform"], "mistake": "把 MIG 与 MPS 当同一种技术；或者忽略隔离性差异。", "cred": "source"},

    {"id": "q40", "cat": "平台与调度", "type": "场景", "diff": "高级",
     "q": "一个 64 卡多机训练任务一直 Pending，你怎么查？如果是因为 gang 与队列配额，怎么改？",
     "answer": [
         "先看事件：Pod describe 的 FailedScheduling 信息（资源不足 / 亲和性 / 污点 / PVC / 配额）。",
         "再分层：节点层是否有足够「同型号 + 同拓扑」的连续卡（碎片）；调度层是否被高优任务占位；队列层（Kueue / Volcano）ClusterQueue 配额与 gang 最小成员是否满足 {R('kueue-docs')} {R('volcano-site')}。",
         "常见原因：队列配额小于任务需求导致 gang 永远凑不齐；拓扑约束（同机 / 同 rail）无法满足；namespace 配额不足；已完成任务未释放占位。",
         "解法：调大队列 / 项目配额、拆小任务或降卡数、换队列 / 借配额、清理僵尸任务、检查 gang 配置与抢占优先级；高级岗补一句「Pending 不占卡，但重试风暴会打爆 apiserver，需要退避」。",
     ],
     "followups": ["怎么做到拓扑感知调度？", "占位（reservation）机制是什么？", "租户配额怎么定？"],
     "anchorIds": ["k8s.schedule_one", "vllm.config.parallel"], "mistake": "只说「加卡」；不区分资源碎片、队列配额与 gang 约束。", "cred": "docs"},

    {"id": "q41", "cat": "平台与调度", "type": "场景", "diff": "高级",
     "q": "推理服务的弹性扩缩容为什么比无状态服务难？你怎么设计？",
     "answer": [
         "难点 1：冷启动慢——加载权重、显存测绘（profile run {C('vllm.gpu_worker.mem')}）、CUDA Graph 捕获、量化加载都要时间；难点 2：有状态——KV 缓存是本地 / 实例私有，缩容丢缓存导致后续前缀 miss {R('sglang-hicache')}。",
         "扩容指标：不要用 CPU；用队列长度、TTFT p99、KV 使用率、running 并发 / max_num_seqs、GPU 计算利用率；配合预测性扩容。",
         "实践：预热池 + 最小副本；缩容按低峰并优雅摘流（网关停止新流量、等在途长请求结束或超时）；PD 分离要两端同步扩缩。",
         "落点：冷启动时间要实测并写进 SLO；KV 的本地性意味着扩缩容后要接受一段缓存重建期，或靠 L3 缓存提前备份。",
     ],
     "followups": ["怎么让冷启动变快？", "缩容时怎么不打断长请求？", "HPA 自定义指标怎么配？"],
     "anchorIds": ["vllm.gpu_worker.mem", "vllm.config.cudagraph_mode"], "mistake": "套用 CPU / QPS 的 HPA 模板；忽略冷启动与 KV 状态。", "cred": "docs"},

    # ================================================================ 网关与可观测 (4)
    {"id": "q42", "cat": "网关与可观测", "type": "概念", "diff": "高级",
     "q": "一个推理网关应该分几层？SSE 流式返回下的重试为什么危险？",
     "answer": [
         "分层：接入（鉴权、租户配额、OpenAI 协议兼容、请求校验）→ 治理（限流按 QPS / token / 并发、排队与 429、超时、熔断）→ 路由（模型 / LoRA / 版本 + KV 亲和 + 队列感知 + 灰度权重）→ 观测（Trace、TTFT / TPOT、token 用量）→ 安全（脱敏、审计）。",
         "引擎侧协议入口：create_chat_completion 解析请求 {C('vllm.serving.chat')}；网关侧插件示例：Higress 的 ai-proxy {C('higress.ai_proxy')} 与 model-router {C('higress.model_router')}；标准化抽象见 Gateway API Inference Extension {R('gateway-inference')}。",
         "SSE 重试危险：一旦已经向客户端发送了部分 delta，重试到另一个实例会导致重复 / 截断输出且无法撤回；流式请求应「首包前可重试、首包后只做错误标记与断流」，并按请求 ID 做幂等。",
         "可观测：网关入口 TTFT 与引擎内部 TTFT 分开记，差值就是排队 + 网络 + 序列化开销；按租户 / 模型 / 输入长度分桶才能定位长尾。",
     ],
     "followups": ["怎么设计限流维度？", "超时应该设在网关还是客户端？", "语义缓存怎么保证正确性？"],
     "anchorIds": ["higress.ai_proxy", "higress.model_router", "vllm.serving.chat", "vllm.async_llm"], "mistake": "对已开始流式输出的请求做自动重试；或只做 L7 转发不理解推理语义。", "cred": "source"},

    {"id": "q43", "cat": "网关与可观测", "type": "原理", "diff": "高级",
     "q": "KV 感知路由和普通负载均衡有什么区别？热点怎么处理？",
     "answer": [
         "普通 LB（轮询 / 随机 / 最少连接）把请求当无状态；KV 感知路由知道「前缀缓存 + 队列 + KV 使用率」，把同前缀或同会话请求送到已缓存 / 低负载实例，提升命中率与 TTFT {R('gateway-inference')}。",
         "实现：路由键 = 模型 + 租户 + 前缀哈希（或会话 ID）；一致性哈希 + 虚拟节点减少副本增减时的抖动；叠加每实例并发 / 队列上限防止热点。",
         "热点：热门 system prompt 会让少数实例过载；解法包括虚拟节点、热点副本（同一前缀做多副本预热）、请求合并 / 语义缓存、以及全局 L3 KV 缓存（Mooncake / HiCache L3 / LMCache）减少对亲和的依赖 {R('lmcache-docs')} {R('sglang-hicache')}。",
         "观测：路由层要能报告「路由命中率（请求落到缓存命中实例的比例）」，否则无法证明路由有效。",
     ],
     "followups": ["路由怎么知道实例的 KV 状态？", "副本扩容时一致性哈希怎么办？", "KV 感知路由和 PD 分离冲突吗？"],
     "anchorIds": ["vllm.kv_manager.computed", "sglang.radix_cache.match"], "mistake": "把「一致哈希」当 KV 感知路由的完整答案；忽略负载 / 队列与热点。", "cred": "docs"},

    {"id": "q44", "cat": "网关与可观测", "type": "算账", "diff": "高级",
     "q": "TTFT、TPOT、ITL、goodput 分别是什么？怎么用 Little's Law 定容量与队列上限？",
     "answer": [
         "TTFT：请求进入到首个 token 返回；TPOT：相邻输出 token 的时间间隔均值；ITL：更通用的 token 间隔（含首 token 前后口径差异，面试时说明口径）；goodput：满足 SLO 约束（如 TTFT p99 < X 且 TPOT p99 < Y）的有效吞吐。",
         "Little's Law：并发（在途请求数）≈ 到达率 × 平均驻留时间；反过来：QPS = 并发 / 单请求平均延迟（排队 + prefill + 输出 decode）。",
         "容量：先由 roofline 算单卡 tokens/s 上界与并行效率，再折算到每请求资源占用（KV 显存、decode 带宽），最后乘冗余；队列上限由目标最大排队时间反推：队列长度 ≈ 可接受额外等待 × 到达率。",
         "队列设太长的后果：TTFT 失真、超时后客户端重试造成放大；太短：GPU 空转、利用率下降。落地用压测找 SLO 拐点。",
     ],
     "followups": ["p99 比均值重要在哪？", "goodput 怎么测？", "队列上限算出来后怎么配？"],
     "anchorIds": ["vllm.perf_stats", "vllm.exec_context"], "mistake": "把 TPOT 与吞吐混用；或只报平均延迟不谈 p99 与排队。", "cred": "infer"},

    {"id": "q45", "cat": "网关与可观测", "type": "场景", "diff": "高级",
     "q": "线上 p99 TTFT 突然从 1.2s 涨到 3s，平均延迟基本不变。你怎么查？",
     "answer": [
         "先画像：按租户 / 模型 / 输入长度 / 实例分桶看 p99，判断是全局还是集中在长 prompt / 某个租户 / 某几个实例。",
         "拆时间：网关入口到首包 vs 引擎内部 TTFT；再看排队时长（队列深度 / max_num_queued_reqs 是否触发 503 {C('vllm.config.scheduler')}）、抢占次数（KV 不足 {C('vllm.scheduler.preempt')}）、prefill 步时（是否长 chunk）。",
         "看依赖与变更：PD 的 KV 传输耗时与失败率 {C('vllm.config.kv_transfer')}、网络 PFC / 重传、NCCL 是否有慢节点、最近是否上线新模型 / 参数 / 量化 / 路由策略、CUDA Graph 是否命中。",
         "止血与根治：先限流 / 隔离长请求 / 回滚变更 / 切流到健康副本；根因可能是长 prompt 租户增长触发排队或抢占、某实例降级、KV 传输拥塞、或路由热点。防复发：加按桶 p99 告警与准入控制。",
     ],
     "followups": ["怎么确认是抢占导致的？", "长 prompt 租户怎么治理？", "为什么不先扩容？"],
     "anchorIds": ["vllm.config.scheduler", "vllm.scheduler.preempt", "vllm.config.kv_transfer", "vllm.perf_stats"], "mistake": "直接扩容而不定位；或者只看平均延迟判断「没问题」。", "cred": "source"},

    # ================================================================ 排障与调优 (5)
    {"id": "q46", "cat": "排障与调优", "type": "排障", "diff": "压轴",
     "q": "一个推理服务实测吞吐只有理论上限的 40%，你怎么一步步归因？",
     "answer": [
         "先建上界：用 roofline 计算器算单卡每 token 读取字节与算力需求 → 理论上界 tokens/s；再乘 batch 效率、TP 并行效率、网络 / PD 开销得到「现实上界」。",
         "量化损失 1（GPU 空洞）：Nsight Systems 看时间线；如果空洞与 CPU 段对齐，查调度 / prepare / 图失效 / 日志。",
         "量化损失 2（执行效率）：ncu 看 HBM 带宽与 Tensor Core 利用率、kernel 时间分布；瓶颈若是访存，看量化 / KV 字节；若是算力 / 内核，换后端或融合。",
         "量化损失 3（通信 / 并行）：TP 跨机、EP AllToAll 不均、PP 气泡、慢节点；看每卡 step 时间与 NCCL 日志。",
         "量化损失 4（负载）：抢占重算比例、长度分布、路由热点、排队丢弃。逐项消融：关投机 / 关量化 / 开 eager / 改并行各测一次，差值就是该项贡献。",
     ],
     "followups": ["哪一项通常最大？", "怎么证明消融结果可信？", "优先优化哪项？"],
     "anchorIds": ["vllm.perf_stats", "vllm.runner.execute"], "mistake": "凭经验直接换内核 / 换引擎；没有先建立上界与损失分解。", "cred": "infer"},

    {"id": "q47", "cat": "排障与调优", "type": "排障", "diff": "高级",
     "q": "GPU 利用率只有 50%，怎么判断是 CPU 瓶颈还是 GPU 本身没活干？",
     "answer": [
         "先明确指标口径：GPU-Util 反映采样窗口内是否有 kernel 在跑，不等于算力 / 带宽打满；要用 ncu 看 SM 占用与 HBM 利用率。",
         "CPU 瓶颈信号：GPU 时间线有规则空洞、step 时间随 QPS 上升但 kernel 时间不增、prepare / schedule 耗时占比高、小模型高并发更明显。",
         "GPU 自身没效率：kernel 时间长但资源利用率低（带宽 / 张量核没打满）、大量小 kernel、未融合算子、attention 后端不合适。",
         "验证：Nsight Systems 对齐 CPU 与 GPU 时间线；对比开 / 关 overlap、CUDA Graph、torch.compile；ncu 抓关键 kernel。",
     ],
     "followups": ["怎么降低 prepare 耗时？", "CUDA Graph 什么时候帮不上？", "为什么小模型更吃 CPU？"],
     "anchorIds": ["vllm.runner.prepare", "vllm.config.cudagraph_mode", "vllm.config.scheduler"], "mistake": "把 GPU-Util 当算力利用率；或只说「加 batch」。", "cred": "source"},

    {"id": "q48", "cat": "排障与调优", "type": "排障", "diff": "高级",
     "q": "抢占重算导致吞吐抖动、TTFT 飙升，有哪些信号？怎么缓解？",
     "answer": [
         "信号：KV 块使用率接近 100%、抢占次数与 preempted_req_ids 上升、同前缀请求反复重算、长上下文请求 TPOT 异常、吞吐随并发先升后降。",
         "机制：抢占时 _preempt_request 释放块、num_computed_tokens=0 并回 waiting 队首 {C('vllm.scheduler.preempt')} {C('vllm.preempt_recompute')}；若请求长，下次要重算整段 prefill，等于一次大 TTFT。",
         "缓解：限制 max_num_seqs / 并发、设 max_num_queued_reqs 背压（超限 503）{C('vllm.config.scheduler')}、调大 chunked prefill 预算让重算更平滑、开启前缀缓存让重算「有命中」、降 max_model_len、或引入分层 KV 卸载 / 提高余量。",
         "根因视角：并发上限超过了显存能支撑的 KV 量；长期要靠容量规划与准入控制，而不是让引擎反复抢占。",
     ],
     "followups": ["为什么回 waiting 队首？", "watermark 有什么用？", "能不能直接不抢占？"],
     "anchorIds": ["vllm.scheduler.preempt", "vllm.preempt_recompute", "vllm.config.scheduler", "vllm.kv_manager.free"], "mistake": "把抢占当正常现象不加处理；或把根因归到「模型慢」。", "cred": "source"},

    {"id": "q49", "cat": "排障与调优", "type": "排障", "diff": "高级",
     "q": "PD 分离后预填充正常，但 decode 的 TTFT 变差、KV 传输耗时 p99 高，你怎么查网络？",
     "answer": [
         "先量化：KV 体积 × 并发 = 聚合带宽；对比有效带宽与网卡线速（400G ≈ 50 GB/s 理论）；看传输耗时 p99 是否集中在部分实例 / 部分网卡。",
         "网络层：交换机 / 网卡 PFC、ECN、丢包与重传计数；是否跨 rail 流量不均衡；是否与业务 / 存储网络混跑；NIC 队列与中断分布。",
         "传输层：Mooncake TransferEngine 的传输后端与设备选择（disaggregation_ib_device / kv_port）{C('sglang.disagg_fields')} {C('mooncake.transfer_engine')}；是否回退到慢路径；NIXL / MultiTransport 的路径选择 {C('mooncake.multi_transport')}。",
         "缓解：KV 量化 / MLA 降体积、同机或同 rail 部署、限制并发传输、提升带宽或做流控；策略层把失败走 recompute 时限制重试避免雪崩 {C('vllm.config.kv_transfer')}。",
     ],
     "followups": ["怎么确认是不是 PFC 风暴？", "为什么只有 p99 高？", "如何做 KV 传输压测？"],
     "anchorIds": ["vllm.config.kv_transfer", "sglang.disagg_fields", "mooncake.transfer_engine", "mooncake.multi_transport"], "mistake": "把 KV 传输问题当成「引擎慢」；不看聚合带宽与网络计数器。", "cred": "source"},

    {"id": "q50", "cat": "排障与调优", "type": "排障", "diff": "高级",
     "q": "上线量化 / KV 量化后精度下降，怎么定位与缓解？",
     "answer": [
         "先复现：固定评测集（任务准确率 / 困惑度 / 输出一致性）+ 抽样人工评审；确认下降是权重还是 KV 量化（分别开关 A/B）。",
         "定位：看是否集中在长上下文、低温度 / 贪心、数学 / 代码任务；检查缩放因子粒度（per-tensor / per-channel / per-block）与校准数据是否覆盖分布 {R('vllm-quant-doc')}。",
         "缓解：换更细粒度缩放、混合精度（敏感层保留高精度）、校准集贴近线上分布、只量化权重不量化 KV（或反之）、降低量化比特的激进程度、必要时回退到 FP16 / BF16 的 A/B 灰度。",
         "落点：把「精度—显存 / 延迟」做成可量化的取舍表交给业务拍板；生产上先灰度、留一键回滚。",
     ],
     "followups": ["KV 量化为什么对长上下文更敏感？", "校准集怎么选？", "怎么量化「精度下降」是否可接受？"],
     "anchorIds": ["vllm.config.model", "vllm.config.cache"], "mistake": "只说「量化有损」；没有分层定位与灰度回滚方案。", "cred": "docs"},

    # ================================================================ 系统设计 (5)
    {"id": "q51", "cat": "系统设计", "type": "设计", "diff": "压轴",
     "q": "请设计一个 128K 长文档问答的在线推理服务。",
     "answer": [
         "容量：128K 上下文 × 每 token KV（MLA ~68.6 KB → 约 8.8 GB/请求）意味着单卡并发很低 → 先上 KV 量化 / MLA / GQA 与上下文准入；前缀缓存复用系统提示词 / 模板。",
         "架构：长 prompt 使 prefill 很重 → 评估 PD 分离，prefill 池独立扩缩容；KV 经 RDMA 传输（估算 8.8 GB 在 40 GB/s 下约 220 ms，需 KV 压缩 / 更高带宽或边算边传 / 分块传输），或先把长文档做成离线预填充 + 缓存（L3 / 前缀缓存）。",
         "调度与 SLO：单请求准入（长度 / 租户并发配额）、chunked prefill 预算保护其他请求 TPOT、超长请求超时与降级（摘要 / 截断 / 分页检索 RAG）。",
         "失败域：KV 传输失败策略、prefill 池过载摘流、长请求中断续跑（利用前缀缓存重入）、模型回滚。",
         "观测：按输入长度分桶的 TTFT / TPOT p99、KV 命中率、抢占比、单请求成本；灰度先 5% 流量并对比答案质量。",
     ],
     "followups": ["长文档为什么可以考虑先离线建缓存？", "PD 分离在 128K 场景下 KV 传输量多大？", "RAG 与长上下文怎么取舍？"],
     "anchorIds": ["vllm.config.kv_transfer", "vllm.kv_manager.computed", "vllm.config.cache"], "mistake": "不谈 KV 体积与 prefill 成本，直接堆「上 PD + 上多机」。", "cred": "infer"},

    {"id": "q52", "cat": "系统设计", "type": "设计", "diff": "高级",
     "q": "设计一个多租户 GPU 推理平台，既要隔离又要利用率，你怎么做？",
     "answer": [
         "资源与配额：K8s namespace + 项目配额；Kueue / Volcano 队列约束训练与批任务 {R('kueue-docs')} {R('volcano-site')}；推理侧核心租户独占池 + 长尾共享池。",
         "共享方式：小模型 / 低负载用 MIG 或 HAMi vGPU 切分（隔离强度不同：MIG 硬件隔离、MPS 软件共享、HAMi 调度层方案 {C('hami.scheduler')} {R('hami-repo')}）；共享池用网关配额与引擎 max_num_seqs 限额。",
         "隔离：网关按租户限流（QPS / token / 并发）、优先级、队列上限；引擎层按租户路由到独立实例或独立 LoRA；日志脱敏与审计。",
         "利用率：预热池、弹性扩缩（按队列 / TTFT）、混部低优任务用抢占与可中断队列、GPU 碎片整理（拓扑感知调度）。",
         "观测与成本：租户级 token 用量、p99、失败率、单 token 成本；定期 review 配额与共享策略。",
     ],
     "followups": ["怎么防止一个租户打爆共享池？", "vGPU 会影响 SLO 吗？", "怎么计费 / 归因？"],
     "anchorIds": ["k8s.schedule_one", "hami.scheduler", "higress.model_router"], "mistake": "只说「namespace 隔离」；忽略 GPU 共享与推理的有状态性。", "cred": "docs"},

    {"id": "q53", "cat": "系统设计", "type": "设计", "diff": "高级",
     "q": "一个客服机器人要抗 1 万 QPS（低延迟），你怎么设计推理集群与成本预算？",
     "answer": [
         "先澄清：1 万 QPS 是峰值还是均值？输入 / 输出长度分布？模型大小？TTFT / TPOT 目标？——先要假设再算。假设 QPS=10k、输入 500 token、输出 100 token、TTFT p99 < 1s。",
         "算账：输出 token 需求 ≈ 10k × 100 = 1M tokens/s；单卡 decode 吞吐按 roofline 与 batch 效率估（如 600-2000 tokens/s 量级），需数百到上千卡；输入 prefill 需求 5M tokens/s 另行估算，通常 PD 分离更合理。",
         "优化杠杆：前缀缓存（客服 system prompt / FAQ 模板高度共享，命中率高）、语义缓存 / 结果缓存（高频问题）、小模型路由（简单意图用小模型，复杂才上大模型）、量化、投机（若输出固定格式）、高并发 DP 副本 + KV 亲和路由 {R('gateway-inference')}。",
         "架构：网关限流与语义缓存 → 路由（按租户 / 意图选模型，KV 亲和）→ 模型池（小模型池 + 大模型池，PD 分离）→ 观测（分桶 TTFT、缓存命中率、单位 token 成本）。",
         "成本：给出「单百万 token 成本 = 卡时成本 / 吞吐」的估算方式与降本清单；说明 QPS 峰值冗余与降级（排队 / 回退小模型 / 静态 FAQ）。",
     ],
     "followups": ["语义缓存命中率低怎么办？", "1 万 QPS 下网关怎么不成为瓶颈？", "为什么小模型路由能省钱？"],
     "anchorIds": ["vllm.config.scheduler", "higress.model_router"], "mistake": "不澄清 QPS 口径直接报卡数；或忽略缓存与小模型路由这两个最大杠杆。", "cred": "infer"},

    {"id": "q54", "cat": "系统设计", "type": "设计", "diff": "高级",
     "q": "模型 / 参数 / 量化 / 投机开关的变更，你怎么设计灰度与回滚体系？",
     "answer": [
         "分层灰度：网关按租户 / 流量比例 / 请求特征（长度、模型）分流；影子流量（不返回给用户，只比对输出与延迟）；canary 实例先承接小流量。",
         "评估维度：业务质量（评测集 + 抽样人工）、延迟（TTFT / TPOT p99）、稳定性（错误码 / 超时 / OOM / 抢占）、成本（token 成本）。",
         "回滚：模型版本与配置版本化（镜像 / 配置中心），保留上一版权重与热切换能力；网关路由权重一键切回；参数变更有审计与审批。",
         "坑：KV 缓存 / 前缀缓存与新模型不兼容需冷启动；流式请求无法无损回滚（在途请求继续旧版本，新请求切新版本）；灰度期间两套实例并存要算容量。",
     ],
     "followups": ["影子流量怎么做？", "缓存不兼容怎么办？", "灰度期间容量怎么算？"],
     "anchorIds": ["higress.model_router", "vllm.config.model"], "mistake": "只谈「按比例分流」；忽略质量评估、在途请求与缓存兼容。", "cred": "docs"},

    {"id": "q55", "cat": "系统设计", "type": "设计", "diff": "高级",
     "q": "设计一个跨实例的 KV 分层缓存系统（L1 / L2 / L3），关键取舍是什么？",
     "answer": [
         "分层：L1 GPU HBM（最快最贵）；L2 主机 DRAM（实例私有，中等）；L3 分布式存储 / 内存池（共享，最慢但可跨实例，如 Mooncake / 3FS / L3 后端）{R('sglang-hicache')}。",
         "元数据：用前缀树（HiRadixTree / RadixTree）记录每段前缀位于哪一层、在 L1 / L2 的精确地址；L3 元数据按需查询后端，避免本地维护全局副本 {C('sglang.radix_cache')} {R('sglang-hicache')}。",
         "策略：本地匹配 → L3 查询与预取（命中长度阈值、预取终止策略 best_effort / wait_complete）→ 写回（write_through / write_through_selective / write_back）；I/O 与计算重叠（逐层预取）以提高命中收益。",
         "取舍：容量 vs 取回延迟 vs 带宽竞争；一致性（多 TP rank 的同步）；失效 / 淘汰（LRU / 引用计数）；安全（多租户隔离，不能让 A 租户命中 B 的私有 KV）。",
         "落地顺序：先 L1 前缀缓存 → 再加 L2 主机内存卸载（vLLM kv_offloading_size 或 HiCache）→ 最后 L3 跨实例共享（Mooncake / LMCache / NIXL）{C('vllm.config.kv_transfer')} {R('lmcache-docs')}。",
     ],
     "followups": ["L3 怎么保证多租户不串数据？", "预取怎么避免把带宽打满？", "如何评估分层缓存的收益？"],
     "anchorIds": ["sglang.radix_cache", "sglang.radix_cache.match", "vllm.config.kv_transfer", "mooncake.transfer_engine"], "mistake": "只说「加一层 CPU 内存」；不谈元数据、预取 / 写回策略与带宽竞争。", "cred": "docs"},

    # ================================================================ 成本与容量 (4)
    {"id": "q56", "cat": "成本与容量", "type": "算账", "diff": "压轴",
     "q": "671B 参数的 MoE 模型（FP8 权重）放到 8×80GB 卡上，能放吗？KV 和并发怎么算？",
     "answer": [
         "权重：FP8 ≈ 1 B/param → 671 GB；8 卡总计 640 GB 显存，光权重就超过总显存（再扣激活 / 通信缓冲）→ 单机 8 卡放不下，需要 PP / 多机 TP / EP，或量化更激进（INT4 约 335 GB 才可能装进）。",
         "提示：面试时先给这个「放不下」的结论与数字，再讨论方案，比直接说「用 TP=8」更显专业；实际还有 MoE 的 EP 方案（专家分片 + 冗余）{C('vllm.config.parallel')}。",
         "假设用 16 卡 80GB（1280 GB）：权重后剩约 600 GB，按 MLA 68.6 KB/token、单请求 4K 上下文 ≈ 0.28 GB → 理论并发约 2000 路（受块对齐 / 碎片 / 激活折损，实际更低），同时受 max_num_seqs 等调度上限约束。",
         "roofline：decode 权重读取（按 TP/EP 分片后每卡）+ KV 读取（batch × 上下文 × 68.6 KB）决定每步下限；长上下文、大 batch 时 KV 项会超过权重项。",
     ],
     "followups": ["INT4 能放下吗？", "EP 和 TP 怎么选？", "max_num_seqs 会不会先卡住？"],
     "anchorIds": ["vllm.config.parallel", "vllm.const.seqs", "vllm.config.cache"], "mistake": "直接说「8 卡 TP=8 就行」；没先算权重是否放得下。", "cred": "infer"},

    {"id": "q57", "cat": "成本与容量", "type": "算账", "diff": "高级",
     "q": "用 512 张卡训练 1T token，大概要多少天？成本怎么估？",
     "answer": [
         "先给公式：FLOPs ≈ 6 × P × D（D=1e12 tokens）；集群峰值 = 卡数 × 单卡峰值；实际吞吐 = 集群峰值 × MFU；天数 = FLOPs / (实际吞吐 × 86400)。",
         "代入示例：P=70B，FLOPs = 6 × 70e9 × 1e12 = 4.2e23；若单卡峰值 989 TFLOPS、512 卡、MFU 40% → 实际约 202 PFLOPS → 4.2e23 / 2.02e17 ≈ 2.08e6 秒 ≈ 24 天。",
         "敏感性：天数与 MFU 成反比、与参数量线性；MFU 从 40% 降到 30%，天数增加约 33%；故障重启、Checkpoint 与数据加载都会再扣。",
         "成本：卡天 = 512 × 天数；乘单价（云上按卡时或自建 TCO：硬件折旧 + 电 + 机房 + 运维 + 网络）；再算单 token 训练成本 = 总成本 / 训练 token 数。面试给假设并说明不含推理与数据成本。",
     ],
     "followups": ["MFU 怎么估更靠谱？", "故障恢复对成本影响多大？", "6ND 对 MoE 也成立吗？"],
     "anchorIds": [], "mistake": "单位换算出错或忘记 MFU；把峰值算力直接当有效算力。", "cred": "infer"},

    {"id": "q58", "cat": "成本与容量", "type": "算账", "diff": "高级",
     "q": "PD 分离 vs 单池：怎么算这笔账？什么负载下 PD 更省？",
     "answer": [
         "收益来源：① prefill 与 decode 的最优并行度和卡型配比不同，拆开能各自最优；② 独立扩缩容减少资源闲置；③ 长 prompt 不再抢占 decode 的带宽与预算。",
         "成本项：KV 传输带宽与耗时（每请求 KV = 输入 token × KV/token；聚合 = QPS × 每请求 KV）；额外实例与运维；传输失败与重算概率。",
         "算账示例：QPS=5、输入 2000、MLA 68.6 KB/token → 每请求 0.137 GB、聚合 0.69 GB/s；按吞吐估算 P 卡约 3、D 卡约 6（比例约 1:2）；传输耗时约 3.4 ms，占 prefill 计算（约几十到几百 ms）比例低 → 划算。",
         "不划算场景：prompt 很短、QPS 低、KV 体积小或网络慢（KV 传输耗时 / TTFT 占比高）、团队无运维余量；判断用「收益 / 代价」与复用计算器。",
     ],
     "followups": ["P:D 比例怎么随负载漂移？", "网络是 100GbE 还能做吗？", "单池的代价是什么？"],
     "anchorIds": ["vllm.config.kv_transfer", "sglang.disagg_fields"], "mistake": "只给「PD 更好」的定性结论；不算 KV 体积与配比。", "cred": "infer"},

    {"id": "q59", "cat": "成本与容量", "type": "场景", "diff": "高级",
     "q": "单百万 token 成本怎么拆？你会按什么优先级降本？",
     "answer": [
         "拆：成本 =（卡时单价 × 卡数）/ 有效吞吐；有效吞吐 = 单卡吞吐 × 卡数 × 并行效率 / 冗余（PD 错配、故障、排队、冷启动）。要先定位成本浪费在哪。",
         "杠杆 1（利用率）：提高 batch / 前缀命中率、减少抢占与重算、提高显存利用率（量化 / KV 压缩 / 合理 max_model_len）。",
         "杠杆 2（每卡吞吐）：量化（FP8 / INT4）、KV 量化、MLA / GQA、投机解码（输出可预测场景）、内核与图回放、overlap 调度。",
         "杠杆 3（架构）：PD 分离按比例配卡、KV 感知路由 + 分层缓存、峰谷弹性、小模型路由 / 语义缓存 / 结果缓存。",
         "边界：别为降本牺牲 SLO 与质量；每一项都要用同口径压测与评测集验证，设置精度 / p99 护栏。",
     ],
     "followups": ["哪项杠杆通常最大？", "怎么衡量「浪费」？", "语义缓存风险？"],
     "anchorIds": ["vllm.perf_stats", "vllm.config.cache"], "mistake": "只说「换便宜的卡 / 用更小的模型」；没有成本拆解与护栏。", "cred": "infer"},

    # ================================================================ 手写代码 (3)
    {"id": "q60", "cat": "手写代码", "type": "手写", "diff": "高级",
     "q": "手写一个 LRU Cache（支持 get / put，O(1)）。如果加 TTL 怎么做？",
     "answer": [
         "结构：哈希表（key → 节点）+ 双向链表（头最新、尾最旧）；get 命中后把节点移到头部；put 已存在则更新并移到头部，超容量删尾节点并同步删哈希表。",
         "复杂度：get / put O(1)，空间 O(capacity)；要点是哨兵 head / tail 简化边界、__slots__ 降内存、Python 里要说明不能只用 OrderedDict 的原语（面试官可能要求手写链表）。",
         "TTL 变体：节点加 expire_at；get 时若过期则删除并返回空（惰性清理）；后台另起定时器 / 最小堆按到期时间批量清理；或分桶（时间轮 / 多个 LRU）降低定时开销。",
         "追问：并发怎么保证？单锁最简单；高并发可分段锁（按 key 哈希分片）或读写锁；过期删除要考虑与容量淘汰的一致性（引用计数 / 惰性双删）。",
     ],
     "followups": ["为什么链表而不是数组？", "并发下怎么锁？", "LFU 怎么改？"],
     "anchorIds": ["vllm.block_pool.evict", "vllm.kv_block"], "mistake": "用 OrderedDict 一句带过却讲不清内部；或 put 已存在 key 时忘记移到头部。", "cred": "infer"},

    {"id": "q61", "cat": "手写代码", "type": "手写", "diff": "高级",
     "q": "手写令牌桶限流器；如果是分布式限流，你怎么做？",
     "answer": [
         "单机：记录 tokens 与上次时间戳；每次请求先按 (now − ts) × rate 补充令牌并截断到 burst 上限，再判断是否够扣；O(1) 时间与空间。",
         "参数含义：rate 是稳态速率，burst 是允许的突发量；要说明「拒绝 / 排队 / 降级」策略，以及被限流时返回 429 + Retry-After。",
         "分布式：集中式令牌桶（Redis + Lua 脚本保证原子性，但要注意热点 key 与时钟）；或配额预取（每个实例批量取令牌，不精确但简单）；网关层按租户 / 模型 / 维度（请求数、token 数、并发数）分别限流。",
         "高级补充：排队论视角——限流的目标是保护 SLO，宁可早拒也不要把队列堆到超时；与背压（max_num_queued_reqs 返回 503）配合 {C('vllm.config.scheduler')}。",
     ],
     "followups": ["令牌桶与漏桶区别？", "Redis 挂了怎么办？", "怎么按 token 数限流？"],
     "anchorIds": ["vllm.config.scheduler"], "mistake": "只写算法不讲参数含义与分布式一致性；或限流后返回 200 空结果（应 429）。", "cred": "infer"},

    {"id": "q62", "cat": "手写代码", "type": "手写", "diff": "压轴",
     "q": "写一个简化的连续批处理调度模拟（或 KV BlockPool），要能体现「预算与抢占」。",
     "answer": [
         "BlockPool：free 链表 + ref_cnt 数组；alloc 取空闲块并置引用为 1；retain 加引用；release 减引用、归零放回 free；再包一层哈希表做缓存命中（可选）。关键边界：无空闲块时抛错或触发驱逐。",
         "简化调度器：状态机 waiting / running；每个 step：把到期的 running 各算 1 token（decode），剩余预算按 FCFS 给 waiting 做 prefill chunk；输出每个请求的完成 step、TTFT 与平均 TPOT。",
         "体现抢占：给 KV 块数设上限，当某 step 块不足时按「最后到达的请求」抢占：释放其全部块、num_computed_tokens=0、放回队首；统计抢占次数与重算 token 量。",
         "讨论：复杂度每 step O(队列长度)；可以引出为什么真实引擎要把块表 / 哈希做得高效、为什么需要 overlap；模拟里没考虑混合批权重、图捕获与真实 kernel 时间，要声明是教学简化。",
     ],
     "followups": ["把预算改小，TTFT / TPOT 怎么变？", "为什么抢占选最后到达的？", "怎么模拟 PD 分离？"],
     "anchorIds": ["vllm.scheduler.schedule", "vllm.scheduler.preempt", "vllm.block_pool.new_blocks", "vllm.kv_block"], "mistake": "写不出边界条件；或把调度器写成「整批一起跑完再换下一批」（那还是静态批处理）。", "cred": "infer"},

    # ================================================================ 行为与影响力 (4)
    {"id": "q63", "cat": "行为与影响力", "type": "行为", "diff": "高级",
     "q": "讲一次你主导的跨团队项目：目标怎么对齐、分歧怎么处理、结果怎么量化？",
     "answer": [
         "用「背景 → 我的角色与授权 → 冲突点 → 动作 → 结果」组织：例如与算法团队在精度vs延迟、与平台团队在资源配额、与业务在 SLO 口径上的分歧。",
         "对齐方法：把目标翻译成共同指标（如 TTFT p99、单 token 成本、质量评测集），用同口径数据替代口头争论；对无法量化的部分定试验与时间盒。",
         "分歧处理：列出方案与代价，明确决策人与截止时间；允许被数据说服，也允许失败后回滚；记录决策依据供事后复盘。",
         "结果量化：基线 / 结果 / 口径 / 副作用；影响力证据：方案被其他团队复用、写进规范 / 平台工具、新人能按文档接手。",
     ],
     "followups": ["如果对方不认同你的指标怎么办？", "项目失败过吗？", "你带过人吗？"],
     "anchorIds": [], "mistake": "讲成「我们团队很努力」；没有个人关键决策、冲突、取舍与可验证结果。", "cred": "infer"},

    {"id": "q64", "cat": "行为与影响力", "type": "行为", "diff": "高级",
     "q": "讲一次线上事故 / 失败经历：你的责任、复盘和之后建立的机制。",
     "answer": [
         "结构：事故现象与影响 → 时间线（发现 / 止血 / 根因 / 恢复）→ 你的决策与失误 → 根因（技术 + 流程）→ 机制改进。",
         "高级岗要突出「不甩锅、不甩给偶发」：讲清自己的判断失误（比如过分乐观的容量假设、灰度范围过大、缺监控），以及当时信息不足下的取舍。",
         "机制：加什么护栏（配额、限流、灰度、回滚开关）、什么监控（分桶 p99、抢占比、传输失败率）、什么演练（压测 / 故障注入 / on-call runbook）、谁负责跟进。",
         "后续验证：机制上线后同类问题有没有再发生 / 被更快发现；把学习写成文档或内部分享。",
     ],
     "followups": ["为什么当时灰度范围这么大？", "怎么防止再发生？", "你从中学到什么？"],
     "anchorIds": [], "mistake": "把事故讲成「所有人都没错，是偶发」；或者只谈技术修复不谈监控 / 流程机制。", "cred": "infer"},

    {"id": "q65", "cat": "行为与影响力", "type": "行为", "diff": "高级",
     "q": "为什么离开现在的团队？为什么选择我们？未来 3 年你的规划是什么？",
     "answer": [
         "离开始终用「拉力」不用「推力」：当前团队做得好、学到很多，但想在 [方向：如推理架构 / 训练效率 / 芯片适配] 上做更深的系统级工作，现在环境里机会有限。",
         "选择对方：说清岗位的具体技术挑战与团队阶段（如正在从单池走向 PD 分离 / 多租户平台），以及你的经验如何直接帮上忙；避免空泛夸公司。",
         "3 年规划分两段：前 6-12 个月在具体项目上交付可量化结果、补齐对方技术栈（如某个后端 / 平台）；1-3 年成为 [方向] 的 owner，把机制与团队能力建起来。",
         "薪资：如被问到，先问对方岗位的职级与总包区间，再给区间与结构；用职级对标表做锚点，不主动报底价。",
     ],
     "followups": ["如果现团队挽留你呢？", "你能接受方向调整吗？", "期望薪资多少？"],
     "anchorIds": [], "mistake": "抱怨现公司 / 领导；或对对方业务一无所知，只说「平台大、技术强」。", "cred": "infer"},

    {"id": "q66", "cat": "行为与影响力", "type": "行为", "diff": "压轴",
     "q": "举一个你否决了某个热门技术方案、后来被证明正确的例子。你是怎么做决策的？",
     "answer": [
         "选一个真实且有数据的故事（如团队想直接上 PD 分离 / 换某个内核 / 上某量化，你判断当前负载不划算）：先给约束与算账（KV 传输耗时、roofline、收益上界）。",
         "决策方法：把「收益 / 代价 / 风险 / 可逆性」列出来；给验证方案（小流量灰度 / 消融实验）与回退条件；用同口径数据说话，不靠职位压人。",
         "处理分歧：保留对方方案的适用条件（「当 QPS 超过 X 或 prompt 超过 Y 时我们回来做」），设触发指标；事后复盘当时判断依据是否仍然成立。",
         "落点：高级岗的「判断力」体现在「敢说不做 + 敢承诺触发条件 + 敢复盘」；最后补一句如果你错了会怎样（如何快速发现与回滚）。",
     ],
     "followups": ["如果当时判断错了呢？", "你怎么说服资深同事？", "有过你被否决后证明你错的例子吗？"],
     "anchorIds": [], "mistake": "把「否决」讲成「我坚持我对」；缺少数据、验证方案与对他人方案的尊重。", "cred": "infer"},
]
