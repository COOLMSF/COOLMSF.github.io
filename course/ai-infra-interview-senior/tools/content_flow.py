# -*- coding: utf-8 -*-
"""高级课：全景图、主流程（18 步冷路径 + 8 步热循环）、路径说明与冲刺路线。

引用写法：{C('anchor_id')} 渲染为本地源码锚点 chip；{R('ref_id')} 渲染为外部资料外链。
"""

EYEBROW = "AI Infra · 高级岗（50W+ 档位）· 面试备考"

ROADMAP_TITLE = "7 天高级冲刺路线"

HOWTO = [
    ["① 主流程动画", "18 步冷路径 + 8 步热循环，每一步给「输入 → 处理 → 输出」、源码锚点或外部出处、面试官追问、答题要点与减分陷阱；支持单步、自动播放与冷热切换。", "#/flow"],
    ["② 十大知识模块", "每块固定六件事：作用 / 关键文件·结构体·函数 / 关键参数与默认值 / 调用链或数据流 / 为什么这样设计 / 常见误区；M2 主流程篇幅加倍。", "#/modules"],
    ["③ 题库与作战室", "64 道高级岗题按 14 类筛选，可标掌握、随机抽题；作战室给出能力模型、系统设计七步、技术判断框架、项目深挖、5 类答题框架与 50W+ 谈薪职级。", "#/qbank"],
    ["④ 参数手册与结构体", "56 个高级岗必问参数 + 365 个结构体字段，默认值由脚本从源码 AST 扫描；另有 44 篇论文 / 官方文档 / 仓库作为外部参考基线。", "#/params"],
    ["⑤ 六个容量计算器", "Roofline 瓶颈、训练 MFU、PD 配比与 KV 传输、投机解码加速比、KV 传输耗时、MoE AllToAll 带宽——把「架构取舍」变成可验证的数字。", "#/tools"],
    ["⑥ 自检清单", "50 条核心结论逐条标注：源码明确实现 / 注释说明 / 官方文档 / 推断 / 未确认；面试时把边界说清，比多背一个名词更加分。", "#/checks"],
]

ARCH = {
    "width": 1060,
    "height": 692,
    "aria": "AI Infra 六层技术栈全景图，节点可点击",
    "layers": [
        {
            "id": "L1", "name": "接入、路由与协议层", "en": "Access, Routing & Protocol",
            "x": 16, "y": 14, "w": 1028, "h": 104,
            "hint": "把请求分给对的实例：鉴权、限流、模型路由、KV 亲和与可观测都在这一层；高级岗要讲清路由依据与背压。",
            "nodes": [
                {"id": "n-gateway", "label": "AI 网关\n鉴权 / 限流 / 配额", "module": "m9", "x": 30, "y": 52, "w": 160, "h": 56},
                {"id": "n-router", "label": "模型路由\nKV 亲和 / 队列感知", "module": "m9", "x": 200, "y": 52, "w": 160, "h": 56},
                {"id": "n-openai", "label": "OpenAI 协议\nchat/completions", "module": "m9", "x": 370, "y": 52, "w": 160, "h": 56},
                {"id": "n-sse", "label": "SSE 流式\nTTFT / TPOT / ITL", "module": "m9", "x": 540, "y": 52, "w": 160, "h": 56},
                {"id": "n-observe", "label": "可观测性\n指标 / Trace / SLO", "module": "m9", "x": 710, "y": 52, "w": 160, "h": 56},
                {"id": "n-playbook", "label": "作战室\n框架 / 深挖 / 谈薪", "module": "tips", "x": 880, "y": 52, "w": 160, "h": 56},
            ],
        },
        {
            "id": "L2", "name": "推理引擎层", "en": "Inference Engine",
            "x": 16, "y": 126, "w": 1028, "h": 104,
            "hint": "调度器决定这一步算谁，KV 管理器决定显存给谁，Model Runner 负责 prepare → execute → sample；overlap 与图回放把 CPU 开销藏起来。",
            "nodes": [
                {"id": "n-scheduler", "label": "调度器 Scheduler\n预算 / 抢占 / 公平", "module": "m2", "x": 30, "y": 164, "w": 160, "h": 56},
                {"id": "n-kv", "label": "KV 管理器\n块表 / 前缀 / 驱逐", "module": "m3", "x": 200, "y": 164, "w": 160, "h": 56},
                {"id": "n-hicache", "label": "分层 KV\nHiCache / 卸载", "module": "m3", "x": 370, "y": 164, "w": 160, "h": 56},
                {"id": "n-spec", "label": "投机解码\nEAGLE / MTP / N-gram", "module": "m5", "x": 540, "y": 164, "w": 160, "h": 56},
                {"id": "n-runner", "label": "Model Runner\nprepare / execute", "module": "m2", "x": 710, "y": 164, "w": 160, "h": 56},
                {"id": "n-kvconn", "label": "KV Connector\nPD 传输 / 外部 KV", "module": "m7", "x": 880, "y": 164, "w": 160, "h": 56},
            ],
        },
        {
            "id": "L3", "name": "分布式推理与并行层", "en": "Distributed Inference",
            "x": 16, "y": 238, "w": 1028, "h": 104,
            "hint": "TP / PP / DP-Attention / EP 决定模型怎么切；PD 分离把 prefill 与 decode 拆成两个池；路由与弹性决定集群整体效率。",
            "nodes": [
                {"id": "n-tp", "label": "TP / PP\n模型切分 / 通信", "module": "m4", "x": 30, "y": 276, "w": 160, "h": 56},
                {"id": "n-ep", "label": "EP / MoE\nAllToAll / 均衡", "module": "m4", "x": 200, "y": 276, "w": 160, "h": 56},
                {"id": "n-dp", "label": "DP Attention\n数据并行注意力", "module": "m4", "x": 370, "y": 276, "w": 160, "h": 56},
                {"id": "n-pd", "label": "PD 分离\nPrefill / Decode 池", "module": "m7", "x": 540, "y": 276, "w": 160, "h": 56},
                {"id": "n-route", "label": "KV 亲和路由\n缓存感知 LB", "module": "m9", "x": 710, "y": 276, "w": 160, "h": 56},
                {"id": "n-elastic", "label": "弹性与副本\n扩缩 / 故障迁移", "module": "m8", "x": 880, "y": 276, "w": 160, "h": 56},
            ],
        },
        {
            "id": "L4", "name": "硬件、算子与编译层", "en": "Hardware, Kernels & Compilation",
            "x": 16, "y": 350, "w": 1028, "h": 104,
            "hint": "同样的模型，差距主要来自这里：注意力内核、GEMM、量化、CUDA Graph / 编译与集合通信库。",
            "nodes": [
                {"id": "n-gpu", "label": "GPU / NPU 硬件\nHBM / Tensor Core", "module": "m5", "x": 30, "y": 388, "w": 160, "h": 56},
                {"id": "n-attn", "label": "注意力内核\nFA / MLA / FlashInfer", "module": "m5", "x": 200, "y": 388, "w": 160, "h": 56},
                {"id": "n-gemm", "label": "GEMM 与量化\nFP8 / INT4 / 低精度", "module": "m5", "x": 370, "y": 388, "w": 160, "h": 56},
                {"id": "n-graph", "label": "CUDA Graph\nPIECEWISE / FULL", "module": "m2", "x": 540, "y": 388, "w": 160, "h": 56},
                {"id": "n-comm", "label": "通信库\nNCCL / DeepEP / 互联", "module": "m4", "x": 710, "y": 388, "w": 160, "h": 56},
                {"id": "n-npu", "label": "国产 NPU 栈\nCANN / ACL Graph", "module": "m10", "x": 880, "y": 388, "w": 160, "h": 56},
            ],
        },
        {
            "id": "L5", "name": "网络、存储与传输层", "en": "Network, Storage & Transfer",
            "x": 16, "y": 462, "w": 1028, "h": 104,
            "hint": "KV 要走网络、权重与梯度要走互联；训练还要 Checkpoint 与对象存储。高级岗要能算带宽、说拓扑、解释拥塞控制。",
            "nodes": [
                {"id": "n-ib", "label": "IB / RoCE\nPFC / ECN / 拓扑", "module": "m7", "x": 30, "y": 500, "w": 160, "h": 56},
                {"id": "n-nvl", "label": "NVLink / NVSwitch\n节点内互联", "module": "m7", "x": 200, "y": 500, "w": 160, "h": 56},
                {"id": "n-xfer", "label": "Mooncake / NIXL\nRDMA 传输引擎", "module": "m7", "x": 370, "y": 500, "w": 160, "h": 56},
                {"id": "n-store", "label": "KV 存储层\nL3: Mooncake / 3FS", "module": "m3", "x": 540, "y": 500, "w": 160, "h": 56},
                {"id": "n-ckpt", "label": "Checkpoint\n对象存储 / 恢复", "module": "m6", "x": 710, "y": 500, "w": 160, "h": 56},
                {"id": "n-netmon", "label": "网络观测\n拓扑 / 拥塞 / 重传", "module": "m7", "x": 880, "y": 500, "w": 160, "h": 56},
            ],
        },
        {
            "id": "L6", "name": "训练系统与云原生底座", "en": "Training & Cloud Native",
            "x": 16, "y": 574, "w": 1028, "h": 104,
            "hint": "训练看显存与 MFU，平台看调度与隔离：把 GPU / NPU 变成可共享、可排队、可弹性的资源。",
            "nodes": [
                {"id": "n-train", "label": "训练并行\nTP / PP / SP / ZeRO", "module": "m6", "x": 30, "y": 612, "w": 160, "h": 56},
                {"id": "n-mem", "label": "显存优化\n重计算 / 混合精度", "module": "m6", "x": 200, "y": 612, "w": 160, "h": 56},
                {"id": "n-k8s", "label": "K8s 设备插件\nGPU / NPU 资源", "module": "m8", "x": 370, "y": 612, "w": 160, "h": 56},
                {"id": "n-vgpu", "label": "虚拟化共享\nMIG / MPS / HAMi", "module": "m8", "x": 540, "y": 612, "w": 160, "h": 56},
                {"id": "n-queue", "label": "队列与批调度\nVolcano / Kueue", "module": "m8", "x": 710, "y": 612, "w": 160, "h": 56},
                {"id": "n-dr", "label": "多租户与容灾\n监控 / 灰度 / 迁移", "module": "m8", "x": 880, "y": 612, "w": 160, "h": 56},
            ],
        },
    ],
    "flow": ["L1", "L2", "L4", "L3", "L5", "L6"],
}

PATHS = {
    "slow": {
        "label": "冷路径 · 首请求 / 长 prompt / 高并发",
        "tag": "冷",
        "desc": "从实例拉起与显存测绘、网关路由、tokenize、调度与块分配、前缀命中、chunked prefill、抢占重算、execute、采样、记账、流式返回，一直到投机解码、PD 传输与取消/故障。高级岗要能把每一步的代价（显存、带宽、延迟、CPU 开销）说出来。",
    },
    "fast": {
        "label": "热循环 · 稳态 decode + 零开销调度 + CUDA Graph 回放",
        "tag": "热",
        "desc": "稳态 decode 的 8 步循环：预算与批组合、KV 追加、CPU 调度与 GPU 计算重叠、prepare 形状对齐、图回放 execute、采样与投机校验、记账与 detokenize、完成者出队与新请求补位。关键不是「快」，而是讲清每一步为什么可以重叠、什么时候会失效。",
    },
}

ROADMAP = [
    {"phase": "第 1 天", "title": "六层地图 + 三个算账题", "items": [
        "通读「全景图」与「面试作战室」，用 2 分钟讲清六层地图，并说出每层一个核心矛盾（显存 vs 吞吐、带宽 vs 算力、隔离 vs 利用率）。",
        "用 Roofline 计算器跑 70B / 8B 的 decode，记下拐点、瓶颈判断与「变大 batch 何时才变算力受限」。",
        "用 MFU 与 PD 计算器各算一遍，背下公式里的系数（6ND、1+γ·c、KV 体积 = token × KV/token）。",
    ]},
    {"phase": "第 2 天", "title": "主流程 18 步 + 调度器源码深潜", "items": [
        "对着 18 步动画，每一步用「输入 → 处理 → 输出 → 代价」四句话复述；重点练 s4（调度）、s8（抢占）、s9（SchedulerOutput）。",
        "读 Scheduler.schedule / update_from_output / _preempt_request 三个函数，能画出 waiting ↔ running 状态迁移。",
        "准备「调度器为什么不分 prefill / decode 阶段」「抢占为什么是重算而非换出」两个高频追问。",
    ]},
    {"phase": "第 3 天", "title": "KV 治理与分层缓存", "items": [
        "讲清 KVCacheBlock、BlockPool 空闲链表 + ref_cnt、缓存块哈希链与驱逐条件；能解释全命中为什么还要重算最后 1 token。",
        "对照 HiCache 文档说清 L1 GPU / L2 主机 / L3 分布式存储的共享范围：L2 是实例私有，跨实例复用只能靠 L3。",
        "用 KV 传输计算器算一次 PD 分离的 KV 体积与传输耗时，并说出什么时候网络会顶到 TTFT。",
    ]},
    {"phase": "第 4 天", "title": "并行、MoE 与网络", "items": [
        "能写 TP / PP / DP / EP 的切分维度、通信原语与通信量（AllReduce 2(N−1)/N·M），并解释 MLA 为什么让 TP 更省。",
        "用 MoE 计算器算 AllToAll 每 token 发送量与所需带宽，能说出 EP 度、topk、互联带宽之间的三角取舍。",
        "讲清 IB / RoCE 的 PFC / ECN 各自动手在哪一层，NCCL 拓扑搜索与 Ring/Tree 选择的依据。",
    ]},
    {"phase": "第 5 天", "title": "性能工程与训练系统", "items": [
        "把「GPU 没打满」拆成 6 条可验证假设（CPU 贪心、访存受限、kernel 未融合、图失效、通信等待、负载不均），每条给验证手段。",
        "讲清量化（FP8 / INT4）、投机解码（EAGLE / MTP / N-gram）各自的收益来源与失效边界。",
        "过一遍 ZeRO-1/2/3、FSDP、TP/PP/SP/CP、重计算与混合精度的显存模型，能用「每参数字节」当场估算。",
    ]},
    {"phase": "第 6 天", "title": "平台、网关、国产异构 + 系统设计", "items": [
        "画一个多租户推理平台：K8s device plugin → HAMi / MIG → Volcano / Kueue 队列 → KV 感知路由 → 引擎池，说清隔离与利用率怎么做平衡。",
        "练 3 道系统设计题：多模型统一推理网关、长上下文高并发服务、训练推理混部集群；每题都按七步骨架写满一页。",
        "准备国产 NPU 迁移故事：ACL Graph 捕获、算子缺失与 plugin 发现机制、性能差距的量化口径。",
    ]},
    {"phase": "第 7 天", "title": "模拟面 + 项目深挖 + 谈薪 + 自检", "items": [
        "把题库里「高级 / 压轴」题随机抽 20 道，每题 90 秒口述 + 接受 2 层追问。",
        "按项目深挖清单把 2 个主力项目改写成「背景 → 约束 → 方案取舍 → 数字 → 反事实 → 复盘」。",
        "过一遍 50 条自检清单，把「推断 / 未确认」的内容降级成面试时的边界说明；用职级对标表写好总包预期与谈判区间。",
    ]},
]


def build_steps(C, R):
    return [
        {
            "id": "s1", "title": "实例拉起：配置装配与显存测绘", "en": "Bootstrap & Memory Profiling",
            "input": "启动参数（模型、并行度、显存比例、编译 / 投机 / KV 传输配置）",
            "process": (
                "VllmConfig 把 ParallelConfig、CacheConfig、CompilationConfig、SpeculativeConfig、KVTransferConfig 等子配置装配在一起 "
                "{C('vllm.config.vllm')}；Worker 初始化后执行显存测绘（profile run）测可用显存 {C('vllm.gpu_worker.mem')}，把预算换算成 KV 块数。"
                "注意两个「声明默认 ≠ 生效默认」：block_size 声明 None 时由 {C('vllm.cache.block_default')} 解析为 64 {C('vllm.const.block')}；"
                "gpu_memory_utilization 声明 None 时解析为 0.92 {C('vllm.cache.gpu_mem_resolved')} {C('vllm.const.gpu_mem')}。"
                "SGLang 侧对应的是 ServerArgs（msgspec Struct）{C('sglang.server_args')}，mem_fraction_static 未指定时由显存公式决定 {C('sglang.memory_doc')} {C('sglang.mem_fraction_formula')}。"
            ),
            "output": "确定权重布局、KV 块大小与总块数、CUDA Graph 待捕获尺寸、并行拓扑（world size / rank）",
            "anchors": ["vllm.config.vllm", "vllm.gpu_worker.mem", "vllm.cache.block_default", "vllm.cache.gpu_mem_resolved", "vllm.const.block", "vllm.const.gpu_mem", "sglang.memory_doc"],
            "ask": "启动时 KV 显存是怎么算出来的？为什么把 gpu_memory_utilization 调大，并发上限不一定线性增加？",
            "answer": [
                "顺序：装配配置 → 加载权重 → profile run 实测激活峰值与可用显存 → 预算 × 比例 − 权重 − 激活与通信缓冲 = KV 预算 → 除以每块字节数得到块数。",
                "并发上限受两块木桶限制：KV 块总数（显存）与 max_num_seqs（调度并发）。调大比例只加显存这一块，调度上限没动照样卡住。",
                "block_size 会改变块表与 kernel 的粒度：块越大，尾部内部碎片越多；块越小，块表 / 哈希 / kernel 侧开销越大。默认 64 是折中值。",
                "主动补边界：profile run 的激活峰值是采样值，长上下文或新模型形状可能更高，所以并发要留安全余量。",
            ],
            "trap": "把 gpu_memory_utilization 说成「显存使用率」而不是「可分配预算比例」；或者只会背默认值，说不出它解析前是 None、解析后是 0.92 以及在哪一行解析。",
            "cred": "source",
        },
        {
            "id": "s2", "title": "接入：网关、限流与模型路由", "en": "Gateway, Rate Limit & Model Routing",
            "input": "客户端 HTTP 请求（model、messages / prompt、stream、采样参数、租户标识）",
            "process": (
                "请求先到 AI 网关，完成鉴权、租户配额、限流与排队，再按 model 名做模型路由；Higress 的 ai-proxy 在 init 阶段注册为 Wasm 插件 {C('higress.ai_proxy')}，"
                "model-router 同样是插件注册入口 {C('higress.model_router')}。高级架构里路由不再只看轮询 / 随机，而是看队列长度、KV 缓存亲和（相同前缀优先打到已缓存的实例）与模型 / LoRA 匹配，"
                "Kubernetes 侧对应的标准扩展是 Gateway API Inference Extension {R('gateway-inference')}，工程实现可参考 llm-d 的 KV 感知路由 {R('llmd-repo')} 与 Dynamo 的 KV Router {R('dynamo-repo')}。"
            ),
            "output": "选定后端实例与路由键（前缀哈希 / 会话 ID / 租户），带上限流配额与超时预算进入下一步",
            "anchors": ["higress.ai_proxy", "higress.model_router"],
            "ask": "多实例部署时，请求怎么分？轮询有什么问题，KV 亲和路由又有什么代价？",
            "answer": [
                "轮询 / 随机不考虑缓存：同样的长系统提示词每次都落到新实例，前缀缓存全部 miss，TTFT 与 prefill 算力白白浪费。",
                "KV 亲和路由：按前缀哈希或会话 ID 映射到实例，让缓存命中；代价是热点前缀会把流量压到少数实例，需要负载上限、副本与一致性哈希 + 虚拟节点来摊平。",
                "路由需要「感知」引擎指标（队列长度、running 数、KV 使用率）而不是只看连接数；这就是队列感知 / KV 感知路由。",
                "补一句边界：跨实例共享 KV 还有 L3 缓存（Mooncake / HiCache L3 / LMCache）这条路，路由与全局缓存是互补而非互斥。",
            ],
            "trap": "把网关当成纯转发；答不出「轮询导致前缀缓存 miss」这个核心因果，也不会提热点与负载上限的权衡。",
            "cred": "source",
        },
        {
            "id": "s3", "title": "协议解析、模板与 tokenize", "en": "Protocol → Template → Tokenize",
            "input": "chat/completions 请求体（messages、tools、sampling params）",
            "process": (
                "API 进程的 create_chat_completion 解析 OpenAI 兼容协议 {C('vllm.serving.chat')}：应用 chat template 把 messages 渲染成 prompt，tokenize 得到 token id，"
                "把采样参数转成 SamplingParams / EngineCoreRequest；随后 AsyncLLM 把请求交给独立进程里的 EngineCore {C('vllm.async_llm')} {C('vllm.engine_core')}。"
                "V1 的关键设计是 API server 进程（asyncio）与 EngineCore 进程（busy loop）分离，用 ZMQ 做 IPC，让协议层与执行层解耦 {R('vllm-v1-blog')}。"
            ),
            "output": "EngineCoreRequest：token id 序列、采样参数、请求 id、可选的客户端回调 / 取消语义",
            "anchors": ["vllm.serving.chat", "vllm.async_llm", "vllm.engine_core"],
            "ask": "为什么 V1 要把 API server 和 EngineCore 拆成两个进程？合并回去会怎样？",
            "answer": [
                "拆开的原因：CPU 密集的 tokenize / 模板 / detokenize 与 GPU 频繁的调度循环互相拖累，单进程里 GIL 与事件循环会让调度步被协议处理打断。",
                "EngineCore 跑独立 busy loop，只做调度 + 执行编排，边界清晰；API 进程挂了可以重连，EngineCore 挂了才是致命故障。",
                "代价是序列化与 IPC 开销、流式回传多一跳、灰度升级更复杂；所以工程上要关注输出增量路径上的拷贝与队列积压。",
                "高级补充：这是「控制面与数据面分离」在单机内的投影，和 Kubernetes 上 PD 分离的架构思路同源。",
            ],
            "trap": "说「为了多进程加速 tokenize」；真正要答的是隔离 CPU 噪声、保护调度循环、清晰故障域。",
            "cred": "source",
        },
        {
            "id": "s4", "title": "调度决策：预算分配、抢占与公平", "en": "Scheduler.schedule",
            "input": "waiting / running 两个队列、每请求状态（已计算 token 数、占用的 KV 块）、本步 token 预算",
            "process": (
                "Scheduler.schedule 每一步重新决定这一批算谁 {C('vllm.scheduler.schedule')}：先按策略（默认 fcfs，可选 priority）遍历 running 做增量 decode，"
                "再用剩余 token 预算装 waiting（整段 prefill 或一个 chunk）。源码注释明确说调度器里没有 decode / prefill 阶段之分 {C('vllm.scheduler.no_phase')}；"
                "预算来自 max_num_batched_tokens 与 max_num_seqs 两个默认常量 {C('vllm.const.batched_tokens')} {C('vllm.const.seqs')}，"
                "SGLang 的同类旋钮是 chunked_prefill_size / max_prefill_tokens / schedule_conservativeness {C('sglang.fields.schedule')}。"
                "KV 不足时会触发抢占 {C('vllm.scheduler.preempt')}，并在 waiting 中按已缓存前缀重排以优先复用 {C('vllm.scheduler.reorder')}。"
            ),
            "output": "SchedulerOutput：本步每个请求分到多少 token、是否是新请求、哪些请求被抢占、投机 token 与 KV 传输元数据",
            "anchors": ["vllm.scheduler.schedule", "vllm.scheduler.no_phase", "vllm.const.batched_tokens", "vllm.const.seqs", "vllm.scheduler.preempt", "vllm.scheduler.reorder", "sglang.fields.schedule"],
            "ask": "连续批处理到底「连续」在哪？调度器每个 step 重新排产不会让 decode 被新来的长 prefill 饿死吗？",
            "answer": [
                "连续批处理：每个 step 都重新组成 batch，完成的请求立刻离开、新请求立刻补位，不需要等整批结束；没有阶段切换，prefill 与 decode 可以在同一步混合。",
                "防饿死靠预算控制：max_num_batched_tokens 给单步设上限，长 prefill 按 chunk 切分；chunked prefill 让长 prompt 不会一口气吃光预算。",
                "调度策略负责顺序与公平：fcfs 最简，priority 可能饿死低优先级；工程上要配合老化（aging）、配额或每租户预算。",
                "高并发下调度器本身就是瓶颈：块分配 + 哈希 + Python 遍历都在 CPU，这就是下一步要讲的 overlap 与异步调度的动机。",
            ],
            "trap": "把连续批处理说成「把多个请求拼成一条序列」；它是每个 step 的 token 级批组合，不是序列拼接（序列拼接是另一类优化，别混）。",
            "cred": "source",
        },
        {
            "id": "s5", "title": "前缀复用：块哈希命中与「全命中仍要算最后 1 token」", "en": "Prefix Caching Lookup",
            "input": "请求的 prompt token id 序列",
            "process": (
                "KVCacheManager.get_computed_blocks 查询已命中的前缀块 {C('vllm.kv_manager.computed')}，底层是 BlockPool.get_cached_block 按块哈希链查表 {C('vllm.block_pool.cached')}；"
                "只有完整块才进入缓存 {C('vllm.kv_manager.cache')} {C('vllm.block_pool.cache_full')}，被复用的块会 touch 提升 LRU 热度 {C('vllm.block_pool.touch')}。"
                "源码注释特别说明：即使前缀全部命中，也必须重算最后一个 token 才能拿到 logits {C('vllm.kv.recompute_last')}。"
                "SGLang 用基数树做前缀匹配与插入 {C('sglang.radix_cache')} {C('sglang.radix_cache.match')} {C('sglang.radix_cache.insert')}。"
            ),
            "output": "computed block 列表（可直接复用，跳过 prefill）与仍需计算的 token 数（至少 1 个）",
            "anchors": ["vllm.kv_manager.computed", "vllm.block_pool.cached", "vllm.kv_manager.cache", "vllm.block_pool.cache_full", "vllm.block_pool.touch", "vllm.kv.recompute_last", "sglang.radix_cache.match"],
            "ask": "前缀缓存命中率 100% 时，prefill 计算量是 0 吗？为什么？",
            "answer": [
                "不是。命中只能跳过已缓存块的 KV 计算，但采样需要「最后一个 prompt token 位置」的 logits，所以最后 1 个 token 必须参与前向（哪怕它的 KV 已经有）。",
                "所以全命中的 prefill 量级是 1 个 token，而不是 0；这就是为什么热路径的 TTFT 可以从数百毫秒降到几十毫秒。",
                "只有完整块会被缓存：块大小 64（默认），最后不足 64 token 的尾巴永远不命中。",
                "命中率高的前提是块级哈希链稳定；对话中历史会被改写、工具输出会变，实际命中率远低于「共享系统提示词」的理想值。",
            ],
            "trap": "说「全命中 prefill 为 0」；面试官下一句就是「那 logits 从哪来」。",
            "cred": "source",
        },
        {
            "id": "s6", "title": "Chunked Prefill 与混合批：token 预算怎么花", "en": "Chunked Prefill & Mixed Batch",
            "input": "待 pref 的请求（可能很长）与上一步剩余的 token 预算",
            "process": (
                "长 prefill 被切成多个 chunk 分步计算：vLLM 用 token 预算控制 {C('vllm.scheduler.schedule')}（max_num_batched_tokens 默认 2048 {C('vllm.const.batched_tokens')}），"
                "并把 prefill chunk 与 decode 放进同一个混合批，避免长 prompt 把 decode 卡住；SGLang 的 chunked_prefill_size 声明 None 时按显存档位取 2048 / 4096 / 8192 "
                "{C('sglang.chunk_2k')} {C('sglang.chunk_4k')} {C('sglang.chunk_8k')}，且 enable_mixed_chunk 控制是否允许混合批 {C('sglang.fields.schedule')}。"
                "这一思路在 Sarathi-Serve 里被系统化为「chunked prefill + stall-free batching」{R('sarathi')}。"
            ),
            "output": "本步实际执行的 token 集合：若干 prefill chunk + 若干 decode token，总 token 数 ≤ 预算上限",
            "anchors": ["vllm.scheduler.schedule", "vllm.const.batched_tokens", "sglang.chunk_2k", "sglang.chunk_4k", "sglang.chunk_8k", "sglang.fields.schedule"],
            "ask": "chunked prefill 解决了什么问题？代价是什么？预算设大或设小分别会怎样？",
            "answer": [
                "解决的问题：长 prompt 的 prefill 如果整段执行，会长时间独占 GPU，让其他请求的 decode 的 TPOT 抖动（pipeline bubble）；切块后每步都能插入 decode。",
                "代价：prefill 被切成多步会增加调度步数、多步的激活与通信开销，且需要保存 chunk 中间状态；TTFT 不一定变短，通常是「吞吐 / 尾延迟」权衡。",
                "预算大：单步更像整段 prefill，吞吐好但 decode 的 ITL 变差、排队变长；预算小：decode 更平稳，但 prefill 步数增加、CPU 调度开销占比上升。",
                "高级补充：预算不是免费午餐，它和 max_num_seqs、KV 块数、CUDA Graph 尺寸共同决定稳态；调参要看目标 SLO（TTFT p99 还是 TPOT p99）。",
            ],
            "trap": "说「chunked prefill 能降低 TTFT」；更准确是降低尾延迟与抖动，TTFT 可能因为多步调度而变差。",
            "cred": "source",
        },
        {
            "id": "s7", "title": "KV 块分配：块表、引用计数与追加", "en": "KV Block Allocation",
            "input": "本步每个请求需要新增的 token 数（prefill chunk 或 1 个 decode token）",
            "process": (
                "KVCacheManager.allocate_slots 为每个请求分配新块 {C('vllm.kv_manager.alloc')}，新块来自 BlockPool.get_new_blocks（从空闲链表取，必要时驱逐带缓存哈希的块）"
                "{C('vllm.block_pool.new_blocks')} {C('vllm.block_pool.evict')}；每个块记录 block_id、ref_cnt、block_hash、前后空闲指针等 {C('vllm.kv_block')}。"
                "释放走 free {C('vllm.kv_manager.free')}：ref_cnt 降到 0 不会立刻删数据，而是进入可驱逐缓存，等待后续命中或 LRU 回收。"
            ),
            "output": "每个请求本步的 slot 映射（逻辑 token 位置 → 物理 KV 槽位），以及更新后的块表",
            "anchors": ["vllm.kv_manager.alloc", "vllm.block_pool.new_blocks", "vllm.block_pool.evict", "vllm.kv_block", "vllm.kv_manager.free", "vllm.block_pool"],
            "ask": "KV 块为什么要引用计数？为什么释放后数据不马上清零？",
            "answer": [
                "ref_cnt 解决共享：前缀缓存命中的块、beam / 并行采样分支可能被多个请求同时引用；计数为 0 才能回收，避免踩别人的 KV。",
                "不立刻清零是为了命中：释放只把块变成「可驱逐的已缓存块」，保留哈希；下一个相同前缀的请求还能命中，直到空闲链表需要驱逐它。",
                "驱逐是 LRU：被 touch 的块移到链表尾部保留热度；空闲块耗尽时从头驱逐，驱逐前要清哈希与解除缓存映射。",
                "代价：块表操作在 CPU，块数越多调度越重；这就是大 KV 池下调度开销会成为瓶颈的原因。",
            ],
            "trap": "把释放说成「把显存还给 GPU 并清零」；显存是预分配的池，回收的是块的所有权与哈希状态。",
            "cred": "source",
        },
        {
            "id": "s8", "title": "KV 不足：抢占、重算与代价模型", "en": "Preemption & Recomputation",
            "input": "allocate_slots 失败（空闲块耗尽）与当前 running 列表",
            "process": (
                "当步内新 token 无法分配块时，调度器调用 _preempt_request 抢占一个请求 {C('vllm.scheduler.preempt')}：释放它的全部 KV 块、把 num_computed_tokens 置 0 "
                "{C('vllm.preempt_recompute')}，并把它放回 waiting 队首（同时有已缓存前缀的请求会被优先重排 {C('vllm.scheduler.reorder')}）。"
                "这是「重算（recompute）」路线，而不是显存换出（swap）；重算的代价是下次进来要把整段 prefill 再算一遍。"
            ),
            "output": "被抢占请求回到 waiting；释放出的块可被当前步继续使用；本步调度继续",
            "anchors": ["vllm.scheduler.preempt", "vllm.preempt_recompute", "vllm.scheduler.reorder", "vllm.kv_manager.free"],
            "ask": "显存不够时为什么选择抢占重算，而不是把 KV 换到 CPU？什么场景下应该用分层 KV 代替抢占？",
            "answer": [
                "重算把成本转移到未来的 prefill：抢占者回到队首，等显存释放后再把 num_computed_tokens=0 从头算；好处是不用维护换出 / 换入的传输与恢复状态。",
                "代价：抢占了长上下文请求会带来巨大的重算（等于一次 TTFT），并且可能反复抢占抖动；所以工程上要留 KV 余量、降并发或开 chunked prefill 平滑。",
                "如果负载是「多轮对话 / 共享前缀」型，用 HiCache / LMCache 这类分层 KV 把冷块放到 CPU / L3，比反复重算划算。",
                "如果确实是显存容量不够且请求会回来，换出到主机内存再换入也有实现（如 KV connector / 外部 KV 方案），但要算传输耗时。",
            ],
            "trap": "说「抢占是把请求换出到 CPU / swap 到磁盘」；在 vLLM V1 的 scheduler 路径里它是释放块 + 重算。",
            "cred": "source",
        },
        {
            "id": "s9", "title": "下发数据契约：SchedulerOutput 与 NewRequestData", "en": "SchedulerOutput Broadcast",
            "input": "本步调度结果（新增 / 缓存命中 / 被抢占 / 投机 token / KV 传输元数据）",
            "process": (
                "调度器把结果打包成 SchedulerOutput：scheduled_new_reqs、scheduled_cached_reqs、num_scheduled_tokens、scheduled_spec_decode_tokens、"
                "preempted_req_ids、kv_connector_metadata 等字段 {C('vllm.scheduler_output')}；新请求的详情（token id、block_ids、num_computed_tokens）由 NewRequestData 承载 "
                "{C('vllm.new_request_data')}。这个对象经进程间 / 并行组广播给各 rank 的 Worker，是「调度器 → 执行器」的核心数据契约。"
            ),
            "output": "Worker 侧拿到的本步指令：每个请求算多少 token、哪些块、什么采样参数、是否要等 KV 传输",
            "anchors": ["vllm.scheduler_output", "vllm.new_request_data"],
            "ask": "调度器和 Model Runner 之间传什么？为什么不是直接传请求对象？",
            "answer": [
                "传的是「本步增量指令」而不是全量请求：只给新请求的完整数据 + 已有请求的增量 token 数与块 id，控制每次广播的字节数。",
                "NewRequestData 带 prompt_token_ids / block_ids / num_computed_tokens / sampling_params 等，缓存命中的请求走 scheduled_cached_reqs 只带增量。",
                "这种设计让调度器与执行器解耦：执行器可以分布到多 rank / 多进程，广播的是紧凑元数据而不是 Python 对象图。",
                "高级补充：KV connector 元数据也挂在 SchedulerOutput 上，说明 PD 传输是「调度的一部分」而不是旁路。",
            ],
            "trap": "答不出字段名；或把 SchedulerOutput 说成只包含 prefill 请求。",
            "cred": "source",
        },
        {
            "id": "s10", "title": "Prepare：把调度指令拼成 GPU 输入", "en": "prepare_inputs",
            "input": "SchedulerOutput 与块表",
            "process": (
                "GPUModelRunner.prepare_inputs 把本步 token 拼成张量 {C('vllm.runner.prepare')}：input_ids / positions（含前缀命中的偏移）、slot_mapping（逻辑位置 → KV 槽位）、attention metadata（block table 等）；"
                "为适配 CUDA Graph 的捕获尺寸，会对 batch 做 padding，超过最大捕获尺寸时退回 eager 或 piecewise。"
                "多模态请求还会涉及 encoder cache 与 mm_features 的调度 {C('vllm.new_request_data')}。"
            ),
            "output": "可直接喂给模型 forward 的输入张量与注意力元数据",
            "anchors": ["vllm.runner.prepare", "vllm.new_request_data", "vllm.scheduler_output"],
            "ask": "为什么 prepare_inputs 在 CPU 上很贵？CUDA Graph 为什么对这个阶段的批形状敏感？",
            "answer": [
                "每个 step 都要重建 positions、slot_mapping、attention 相关的索引与长度数组，元素个数与 batch 和 token 数有关，是纯 CPU / 小 kernel 密集操作。",
                "CUDA Graph 是把固定形状的 kernel 序列录下来回放：batch 形状变化就对应不同图；预捕获尺寸（cudagraph_capture_sizes）之外就要走 eager 或分段图。",
                "所以 prepare 的目标之一是「把形状规整到已捕获尺寸」；padding 会浪费一点算力，但换来图回放与更低的 launch 开销。",
                "高级补充：这也是「为什么小模型高并发时 CPU 开销占比更大」的原因——每步 GPU 时间很短，CPU 准备时间占比就高。",
            ],
            "trap": "忽视 slot_mapping 的作用；它是把逻辑序列位置映射到物理 KV 槽位的关键索引，作用等价于页表项。",
            "cred": "source",
        },
        {
            "id": "s11", "title": "Execute：注意力内核、GEMM、量化与图回放", "en": "execute_model",
            "input": "准备好的输入张量、权重与 KV Cache 池、CUDA Graph / 编译计划",
            "process": (
                "GPUModelRunner.execute_model 执行前向 {C('vllm.gpu_runner.execute')} {C('vllm.runner.execute')}：注意力走 FlashAttention / MLA / FlashInfer 等内核 {R('flashinfer-repo')}，"
                "注意力的 IO 感知实现见 FlashAttention {R('flash-attention')} {R('flash-attention-2')}；线性层走 GEMM，低精度走 FP8 / INT4 路径 {R('deepgemm')} {R('vllm-quant-doc')}；"
                "MoE 的专家计算可能跨卡，走 AllToAll 通信 {R('deepep')}。当步形状命中捕获尺寸时，CUDA Graph 整图 / 分段图回放（枚举见 {C('vllm.config.cudagraph_mode')}），"
                "否则走 eager / 编译路径。SGLang 侧对应的是 run_batch 与 CUDA Graph、torch.compile 组合 {C('sglang.server_args')}。"
            ),
            "output": "每个请求位置上的 logits（或 hidden state），以及本轮更新后的 KV Cache 内容",
            "anchors": ["vllm.gpu_runner.execute", "vllm.runner.execute", "vllm.config.cudagraph_mode", "vllm.config.compilation", "sglang.server_args"],
            "ask": "prefill 和 decode 的瓶颈为什么不一样？如果 GPU 利用率上不去，你怎么定位？",
            "answer": [
                "prefill：大量 token 并行，矩阵乘为主，算术强度高，趋近算力受限（compute-bound）；decode：每步每请求只有 1 个 token，却要读一遍权重与 KV，趋近带宽受限（memory-bound）。",
                "用 roofline 说：「算术强度 = 2PB / (权重字节 + KV 读取字节)」，拿它和机器拐点（峰值 FLOPs / HBM 带宽）比较，就能判断该优化算力还是访存。",
                "GPU 没打满的常见原因：CPU 调度 / prepare 贪心、kernel 未融合或 launch 开销大、CUDA Graph 失效、Kernel 选择不合适、通信等待、请求形状不规整、负载不均。",
                "验证手段：Nsight Systems 看时间线空洞、ncu 看带宽 / 算力利用率、引擎自带 perf stats 与指标、对比关闭 greed 的逐项消融实验。",
            ],
            "trap": "把「GPU-Util 高」当成「算力打满」；GPU-Util 只是采样窗口里有没有 kernel 在跑，不代表 Tensor Core / HBM 利用率高。",
            "cred": "source",
        },
        {
            "id": "s12", "title": "采样、约束解码与投机校验", "en": "Sample & Constrained Decode",
            "input": "本步 logits、每个请求的采样参数、结构化输出语法状态、投机解码候选",
            "process": (
                "ModelRunner.sample 处理 logits {C('vllm.runner.sample')}：温度 / top-p / top-k、惩罚项，以及结构化输出（语法 / JSON schema）编译出的 bitmask 屏蔽非法 token；"
                "sample_tokens 产出 token id {C('vllm.runner.sample_tokens')}。若开启投机解码，target 模型一次验证 γ 个候选 token，按接受规则保留前缀并重采样被拒位置 "
                "{R('spec-decode')}；draft 方法包括 EAGLE {R('eagle')}、Medusa {R('medusa')} 与 MTP（DeepSeek-V3 技术报告）{R('deepseek-v3')}，vLLM 的配置入口见 {R('vllm-spec-doc')}。"
            ),
            "output": "本步接受的 token id（含投机接受的多个 token）与更新后的采样状态 / 语法自动机状态",
            "anchors": ["vllm.runner.sample", "vllm.runner.sample_tokens", "vllm.config.speculative"],
            "ask": "投机解码加速比怎么算？接受率低或者 draft 太贵会怎样？",
            "answer": [
                "每轮期望接受 token 数 E = (1 − α^(γ+1)) / (1 − α)，其中 α 是单 token 接受率、γ 是每轮候选数；每轮耗时为 1 次 target 验证 + γ 次 draft 成本 c，加速比 ≈ E / (1 + γ·c)。",
                "α 低到一定程度时 E / (1 + γ·c) < 1，投机反而变慢；所以 draft 模型要便宜且分布贴近 target。",
                "真实收益还要扣掉：draft 的 KV 显存、verify 时 batch 变大带来的显存 / 带宽压力、拒绝重采样开销、以及与 CUDA Graph 形状的冲突。",
                "MTP（DeepSeek-V3）把 draft 头复用进主模型训练，省掉独立 draft 模型；面试里可说「训练时多 token 预测 → 推理时做投机 decode」，但别把数字直接说成固定加速比，要说取决于接受率与负载。",
            ],
            "trap": "把投机解码加速比说成固定 2-3 倍；它是 α、γ、draft 成本与批负载共同决定的，且会挤占 KV 显存。",
            "cred": "docs",
        },
        {
            "id": "s13", "title": "记账：update_from_output、停止条件与块回收", "en": "update_from_output & Accounting",
            "input": "本步采样得到的 token、finish 状态、已用的块表",
            "process": (
                "Scheduler.update_from_output 消费本步结果 {C('vllm.scheduler.update')}：把新 token 追加到请求、更新已计算 token 数、判断是否命中 stop token / max_tokens / 长度上限；"
                "完成请求走 finish 路径并释放 KV 块 {C('vllm.kv_manager.free')}，前缀完整块会进入缓存 {C('vllm.kv_manager.cache')}。"
                "执行统计落在 PerfStats / ExecutionContext 里 {C('vllm.perf_stats')} {C('vllm.exec_context')}，供 TTFT / TPOT / 吞吐指标使用。"
            ),
            "output": "递增的输出 token 列表、finish_reason、释放后重新可用的块，以及更新后的统计",
            "anchors": ["vllm.scheduler.update", "vllm.kv_manager.free", "vllm.kv_manager.cache", "vllm.perf_stats", "vllm.exec_context"],
            "ask": "finished 请求的 KV 是马上回收吗？为什么 prefix cache 会让「完成」和「释放」不是一回事？",
            "answer": [
                "finish 后调度器不再让它进入下一步，但 KV 块要经过引用计数与缓存处理：完整块可能被缓存为大号前缀缓存命中来源。",
                "所以「完成」是调度状态，「回收」是块所有权状态；块被缓存命中复用时不会重复分配，ref_cnt 增加即可。",
                "流式与 end：finish_reason 要随最后一个增量带回去，API 层才能正确关闭 SSE；漏了会让客户端挂住。",
                "统计口径：TTFT 从请求进入到首个 token 输出，TPOT 是后续 token 间隔；两者都要在包含排队的情况下看 p99，不能只看均值。",
            ],
            "trap": "把 finish 等同于立刻释放显存；忽略了缓存块与引用计数，后续「并发为什么上不去」就解释不了。",
            "cred": "source",
        },
        {
            "id": "s14", "title": "返回与流式：detokenize、SSE 与指标口径", "en": "Detokenize & SSE Streaming",
            "input": "EngineCore 输出的增量 token 与 finish 状态",
            "process": (
                "EngineCore 把每步增量交回 API 进程，API 进程做 detokenize（token → 文本）并组装 SSE 增量 {C('vllm.async_llm')}；"
                "stream_interval 控制攒多少 token 再吐一次（默认 1，越大吞吐越好但流式越不平滑）{C('vllm.scheduler')}；"
                "对外协议与网关插件负责 HTTP 语义（如 OpenAI 兼容）{C('higress.ai_proxy')}。推理网关需要在这里维护 TTFT、TPOT / ITL、首包延迟与错误码。"
            ),
            "output": "SSE 事件流（data: {...} / [DONE]）与最终 finish_reason、usage 统计",
            "anchors": ["vllm.async_llm", "vllm.scheduler", "higress.ai_proxy"],
            "ask": "为什么 TTFT 和 TPOT 要分开看？流式返回下 p99 尾延迟通常坏在哪？",
            "answer": [
                "TTFT 受排队、prefill、首步调度与 KV 传输影响；TPOT 受 decode 每步的带宽 / 算力 / 调度 / 通信影响；两者对应不同优化手段，不能合成一个「平均延迟」。",
                "流式尾延迟常见来源：超长 prompt 占住预算、KV 抢占导致重算、网络或网关缓冲、detokenize 积压、投机解码校验失败重算。",
                "指标要带队列：网关看入口到首包的 e2e TTFT、引擎看内部 TTFT，两者差值就是网关与网络开销。",
                "面试表达：「我用 TTFT p99 / TPOT p99 / goodput（满足 SLO 的吞吐）三个指标定位问题，而不是只看平均 tokens/s。」",
            ],
            "trap": "把 tokens/s 当唯一指标；高吞吐可能是靠牺牲 p99 与长上下文换来的。",
            "cred": "source",
        },
        {
            "id": "s15", "title": "连续批处理稳态：补位、公平与背压", "en": "Continuous Batching Steady State",
            "input": "上一批完成 / 未完成的请求、新到达的 waiting 请求、每租户配额",
            "process": (
                "每一步结束后，完成的请求离开、未完成的请求带着新 token 进入下一步，新请求按预算与策略补位，这就是连续批处理的稳态；"
                "调度器按策略处理顺序 {C('vllm.scheduler.schedule')}，并用预算上限避免长请求独占 {C('vllm.const.batched_tokens')}。"
                "当到达率超过服务率时，等待队列会堆积，需要网关 / 服务层做限流、排队上限与 429 背压，否则 TTFT p99 会失控。"
                "（vLLM 的 SchedulerConfig 里也有 max_num_queued_reqs 之类的排队控制字段，含义以实现为准，本次不展开。）"
            ),
            "output": "下一步的批组成：老请求 + 补位新请求；若队列超限则触发拒绝 / 排队策略",
            "anchors": ["vllm.scheduler.schedule", "vllm.const.batched_tokens", "vllm.const.seqs", "vllm.config.scheduler"],
            "ask": "如何评估一个推理服务的容量？队列长度设多少、怎么防止一个租户打爆整个集群？",
            "answer": [
                "容量评估用 little's law 与 roofline 结合：先由 TTFT / TPOT / 输出长度算出单请求资源占用（KV 显存、decode 带宽），再反推每卡能承载的并发与 QPS。",
                "队列长度是延迟与利用率的旋钮：队列太长，TTFT 失真且超时；太短，GPU 出现空转。常用做法是 little's law 反推目标等待时间再设上限。",
                "多租户隔离要分层：网关按 token / 并发配额限流，引擎按 max_num_seqs 与优先级调度，平台层按队列（Kueue / Volcano）与 namespace 配额。",
                "背压必须端到端：超限直接 429 / 排队，别让请求在网关无限堆积；要监控排队时长而不是只监控错误率。",
            ],
            "trap": "只谈「加机器」；不区分瓶颈是 KV 显存（并发上不去）、HBM 带宽（decode 慢）还是排队（TTFT 差）。",
            "cred": "source",
        },
        {
            "id": "s16", "title": "PD 分离与 KV 传输：跨实例的一次握手", "en": "Disaggregated Prefill & KV Transfer",
            "input": "来自路由层的请求（已选定 prefill 实例与 decode 实例）与前缀缓存状态",
            "process": (
                "PD 分离把 prefill 与 decode 拆成两个池：prefill 实例算完 KV 后通过 KV Connector 把块传给 decode 实例。vLLM 侧配置项是 KVTransferConfig："
                "kv_connector、kv_role、kv_port（声明默认 14579）、kv_load_failure_policy（默认 fail）等 {C('vllm.config.kv_transfer')}，官方用法见 {R('vllm-disagg-doc')}；"
                "SGLang 侧 disaggregation_mode 默认 null、transfer backend 默认 mooncake、bootstrap port 默认 8998，字段声明在 Disagg 分组 {C('sglang.disagg_fields')}。"
                "传输层：Mooncake 的 TransferEngine::init 负责初始化传输引擎 {C('mooncake.transfer_engine')} {C('mooncake.init')}，RDMA 路径是 RdmaTransport {C('mooncake.rdma')}，"
                "多传输后端由 MultiTransport 统一封装 {C('mooncake.multi_transport')}；工程上还有 NIXL 与 Dynamo 的 KV 传输方案 {R('nixl-repo')} {R('dynamo-repo')}，"
                "架构出自 Mooncake 论文的 KVCache 中心化设计 {R('mooncake-paper')}。"
            ),
            "output": "decode 实例收到 KV 块后开始 decode；若传输失败按策略 fail 或重算；KV 生命周期跨越两个实例",
            "anchors": ["vllm.config.kv_transfer", "sglang.disagg_fields", "mooncake.transfer_engine", "mooncake.init", "mooncake.rdma", "mooncake.multi_transport"],
            "ask": "PD 分离的收益和代价分别是什么？什么时候不值得做？KV 传输量怎么估算？",
            "answer": [
                "收益：prefill 与 decode 的最优并行度 / 并行策略不同（prefill 偏算力、decode 偏显存与带宽），拆开后各自独立调参、独立扩缩容，且互不抢占资源；长 prompt 不会再让 decode 的 TPOT 抖动。",
                "代价：KV 要跨实例传输（每请求 KV = 输入 token 数 × 每 token KV 字节），引入网络带宽、首 token 延迟、失败重试与两处显存管理；TTFT 可能反而变差。",
                "估算：用 KV 传输计算器；例如 8K token、每 token ~68 KB 的 MLA 模型，单请求 KV 约 0.55 GB，在 40 GB/s 有效带宽下传输约 14 ms，QPS 高时要算聚合带宽。",
                "不值得做的场景：短 prompt、低 QPS、同机资源本来就够、KV 极小（传了比算还贵）时，单池更简单；判断标准是「PD 收益 > KV 传输 + 两倍调度 / 运维复杂度」。",
            ],
            "trap": "说「PD 分离总是更快」；它优化的是资源独立性与尾延迟，代价是 KV 传输与复杂度，要看 prompt 长度、QPS 与网络。",
            "cred": "source",
        },
        {
            "id": "s17", "title": "分层缓存与预取：L2 / L3 的命中与写回", "en": "Tiered KV Cache & Prefetch",
            "input": "本地未命中的前缀（或需要跨实例复用的长前缀 / 多轮对话历史）",
            "process": (
                "SGLang HiCache 把 GPU 显存作 L1、主机内存作 L2、分布式存储作 L3：新请求先在本地 HiRadixTree 做 L1 / L2 匹配，未命中部分查询 L3，"
                "命中长度超过阈值（官方文档：默认 256 token）才触发预取；写回策略有 write_through / write_through_selective / write_back "
                "{R('sglang-hicache')}。关键边界：L2 是实例私有的主机内存，跨实例共享只能靠 L3（Mooncake / 3FS / NIXL 等后端）；"
                "vLLM 侧可以用 KV Connector 接外部 / 分层 KV {C('vllm.config.kv_transfer')}，LMCache 是常见开源实现 {R('lmcache-repo')} {R('lmcache-docs')}。"
                "GPU 与 CPU 之间的搬运会和计算抢带宽，所以 HiCache 把预取与逐层计算重叠作为核心优化（官方文档）。"
            ),
            "output": "命中部分被预取回 GPU 参与前缀复用；未命中部分照常 prefill；写回策略决定哪些块下沉到 L2 / L3",
            "anchors": ["vllm.config.kv_transfer", "sglang.radix_cache", "sglang.radix_cache.match", "mooncake.transfer_engine", "mooncake.transport"],
            "ask": "HiCache 的 L1 / L2 / L3 分别是什么？为什么不能把多台机器的内存凑成一个 L2？预取为什么不总是划算？",
            "answer": [
                "L1 = GPU HBM（单实例）；L2 = 主机 DRAM（单实例私有，只在本节点本进程内）；L3 = 分布式存储后端（file / Mooncake / 3FS / NIXL 等，可配置为集群共享）。",
                "L2 无法跨实例 / 跨机聚合：它是单个推理实例进程拥有的主机内存，两个实例即使同机也不会读对方的 L2；跨实例共享必须经 L3。所以调大 hicache-ratio 只是增大私有 L2。",
                "预取的收益取决于「命中长度 × 复用次数」与「取回延迟 × 带宽竞争」：命中太短（低于阈值）、取回期间 GPU 在等、或带宽被 prefill 抢占，都会让预取不划算。",
                "写回策略是容量与 I/O 的权衡：write_through 每次访问都写下一层，缓存最热但 I/O 最大；write_back 只在上层驱逐时写，省 I/O 但少一层保护。",
            ],
            "trap": "把 HiCache 的 L2 当成跨实例共享缓存；官方文档明确 L2 实例私有，跨实例复用只能走 L3。",
            "cred": "docs",
        },
        {
            "id": "s18", "title": "取消、超时与故障：长尾从哪来", "en": "Abort, Timeout & Failure Modes",
            "input": "客户端断开 / 超时、KV 加载失败、某个 worker 慢或挂掉、队列积压",
            "process": (
                "请求被 abort 时，调度器要尽快把请求摘除并回收块（否则显存泄漏）；KV 传输失败按 kv_load_failure_policy 决定是 fail 还是走重算路径 "
                "{C('vllm.config.kv_transfer')}；worker / rank 故障要触发重配置或副本切换（ParallelConfig 里有分布式超时与容错相关字段 {C('vllm.config.parallel')}）。"
                "长尾常见来源在另一侧：NCCL 拓扑变化与慢节点、PD 传输拥塞、KV 抢占重算、调度队列积压与网关缓冲；NCCL 通过拓扑搜索选择算法 {C('nccl.topo_compute')}，"
                "参数由 NCCL_PARAM 宏统一声明 {C('nccl.param_macro')}，调优前先确认拓扑。"
            ),
            "output": "失败请求被结束并释放资源；系统按策略降级（重算 / 副本切换 / 限流），为后续请求保留容量",
            "anchors": ["vllm.config.kv_transfer", "vllm.config.parallel", "nccl.topo_compute", "nccl.param_macro", "mooncake.multi_transport"],
            "ask": "线上 TTFT p99 突然变差，你怎么排查？如果怀疑 PD 分离的 KV 传输有问题呢？",
            "answer": [
                "先分层定位：入口排队（网关 QPS / 队列时长）→ 引擎 TTFT 内部分解（排队 + prefill + 调度）→ 资源（KV 使用率、抢占次数、GPU / 网络指标）→ 依赖（KV 传输、NCCL 通信）。",
                "看「CPU 开销」：调度步耗时与 prepare 耗时上升会让 GPU 出现空洞，尤其是小模型高并发与长上下文场景；对比 step 时间分解能确认。",
                "PD 场景重点看：KV 传输失败率、传输耗时 p99、是否触发 kv_load_failure_policy、网络 PFC / 重传 / 拥塞计数、两端实例的扩缩容是否错配。",
                "止血顺序：先降级（关投机 / 降并发 / 降预算 / 回退单池）保证 SLO，再定位根因；同时记录「谁触发了重算」以便回溯。",
            ],
            "trap": "只盯 GPU 利用率；GPU 高不代表服务好，调度 / 传输 / 排队都可能才是 p99 的元凶。",
            "cred": "source",
        },
    ]


def build_fast_steps(C, R):
    return [
        {
            "id": "f1", "title": "稳态预算：本步只发 decode token", "en": "Steady Batch Composition",
            "input": "running 队列中每个请求需要再生成 1 个 token（投机解码时是 γ+1 个候选）",
            "process": (
                "与冷路径不同，稳态下没有大段 prefill 抢占预算，调度器主要遍历 running 给每个请求分配 1 个 token；"
                "批大小受 max_num_seqs 与 KV 剩余块数约束 {C('vllm.const.seqs')} {C('vllm.scheduler.schedule')}。"
                "这是 memory-bound 的小批量操作：算术强度低，瓶颈在 HBM 带宽而不是算力。"
            ),
            "output": "本步 batch：请求 id 列表、每个请求 1 个输入 token（或投机候选）",
            "anchors": ["vllm.scheduler.schedule", "vllm.const.seqs", "vllm.config.scheduler"],
            "ask": "稳态 decode 每步只有 1 个 token，为什么还要重新调度一次？",
            "answer": [
                "因为每个请求的状态都在变：有的刚完成、有的要抢块、有的要被抢占、有的新到了 waiting；每一步都要重新决定批成员与 token 数。",
                "这一步的调度成本是纯 CPU：块表查询、哈希、Python 遍历；高 QPS 或大 batch 时它会成为隐藏瓶颈，所以需要 overlap。",
                "稳态预算的关键目标不是「多装」而是「稳定装」：让形状尽量规整、少触发抢占、少让图回放失效。",
            ],
            "trap": "忽略 CPU 调度开销，只说 decode 受带宽限制；高级岗要主动补「CPU 每步也有成本」。",
            "cred": "source",
        },
        {
            "id": "f2", "title": "KV 追加：1 个 token 或 1 个新块", "en": "Append KV Slots",
            "input": "每个请求当前上下文长度与已分配块数",
            "process": (
                "decode 每生成 1 个 token，通常只需要在末尾追加槽位：若当前块还有空位，直接复用已占用块；跨过块边界才向 BlockPool 申请新块 "
                "{C('vllm.kv_manager.alloc')} {C('vllm.block_pool.new_blocks')}；块表的 ref_cnt / 哈希维护见 KVCacheBlock {C('vllm.kv_block')}。"
            ),
            "output": "slot_mapping 末尾增加 1 个槽位；大多数 step 不申请新块",
            "anchors": ["vllm.kv_manager.alloc", "vllm.block_pool.new_blocks", "vllm.kv_block"],
            "ask": "为什么 decode 阶段的显存增长不是线性的？块大小 64 对并发有什么影响？",
            "answer": [
                "按块分配：每 64 token（默认）跨一次边界才需要新块，所以显存需求呈阶梯式增长；平均每请求浪费半块。",
                "块越大：块表小、调度轻、kernel 好对齐，但碎片多；块越小：碎片少，但哈希 / 块表 / kernel 开销上升。",
                "这就是「块大小是一个系统旋钮」的答法：它同时影响显存利用率、调度成本与 attention 内核效率。",
            ],
            "trap": "说「每个 token 分配一个 KV 槽位所以显存线性增长」；分配粒度是块不是 token。",
            "cred": "source",
        },
        {
            "id": "f3", "title": "零开销调度：CPU 预取下一批，GPU 跑当前批", "en": "Overlap Scheduling",
            "input": "当前批的 GPU 执行尚未返回，下一批所需的请求状态快照",
            "process": (
                "SGLang v0.4 的 zero-overhead batch scheduler 把 CPU 调度与 GPU 计算重叠：GPU 正在执行第 N 批时，CPU 已开始准备第 N+1 批的元数据 {R('sglang-v04-blog')}；"
                "vLLM V1 用独立的 EngineCore 与异步调度 / 重叠路径做同类优化（配置里 async_scheduling 声明默认 None，是否启用取决于解析与组合）{C('vllm.config.scheduler')}，"
                "V1 的设计说明见 {R('vllm-v1-blog')}。重叠的前提是「下一批的输入不依赖当前批的采样结果」，因此对约束解码 / 投机等依赖，需要额外同步或占位符机制。"
            ),
            "output": "GPU 时间线不再出现 CPU 空洞；每步延迟向纯 GPU 执行时间收敛",
            "anchors": ["vllm.config.scheduler", "vllm.scheduler.schedule", "sglang.scheduler"],
            "ask": "零开销调度的「零」是绝对的零吗？哪些情况下这个优化会失效？",
            "answer": [
                "不是绝对零：调度仍然要花 CPU 时间，只是被重叠到 GPU 执行时间里；如果 CPU 时间 > GPU 时间，GPU 照样要等（小模型 / 大 batch / 复杂约束时常见）。",
                "失效场景：需要同步读回采样结果（约束解码 mask、投机接受判断）、每步都变形的输入、KV 不足触发抢占、块分配成为串行瓶颈、Python 层 GIL / 锁竞争。",
                "代价：需要维护两批状态、可能出现「已调度但被抢占」的复杂时序，调试难度上升；指标要从「GPU 忙」转向看「step p99」。",
                "面试落点：能说出「CPU-S（调度）与 CPU-L（launch）与 GPU 三段流水」比背名词更有说服力。",
            ],
            "trap": "把 zero-overhead 说成「调度不耗 CPU」；正确的说法是「把调度隐藏进 GPU 计算的空档」。",
            "cred": "docs",
        },
        {
            "id": "f4", "title": "形状对齐：padding 与图捕获尺寸", "en": "Shape Alignment & Padding",
            "input": "本步 decode batch 的 token 数与请求数",
            "process": (
                "prepare_inputs 生成 input_ids / positions / slot_mapping 与注意力元数据 {C('vllm.runner.prepare')}；"
                "如果 batch 形状落在 cudagraph_capture_sizes 内（否则退回 eager / piecewise），就按捕获尺寸对齐 {C('vllm.config.compilation')} {C('vllm.config.cudagraph_mode')}。"
                "SGLang 侧对应 cuda_graph_max_bs_decode 等旋钮 {C('sglang.server_args')}。"
            ),
            "output": "规整形状的输入张量，可直接进入 CUDA Graph 或编译图",
            "anchors": ["vllm.runner.prepare", "vllm.config.compilation", "vllm.config.cudagraph_mode", "sglang.server_args"],
            "ask": "CUDA Graph 为什么能省时间？为什么不是所有情况都能用？",
            "answer": [
                "省的是 kernel launch 与 CPU 侧准备开销：把整段 kernel 序列录成图一次回放，避免逐个 launch 的 CPU 开销与 driver 开销。",
                "限制：图要求形状固定、控制流固定、内存地址稳定；decode 的请求数 / token 数每步变，所以要预捕获多个尺寸并在尺寸之间 padding / 切换，或使用分段图（PIECEWISE）。",
                "图失效的典型情况：形状超过最大捕获尺寸、attention 后端不支持、投机解码导致 query 长度变化、采样参数变多（grammar）、模型结构动态分支。",
                "代价：预捕获占显存与启动时间；capture 尺寸选得不好会出现大量 padding 浪费或频繁回退 eager。",
            ],
            "trap": "说「CUDA Graph 可以加速任意请求」；它是形状与地址的约束换 launch 开销，动态形状会失效。",
            "cred": "source",
        },
        {
            "id": "f5", "title": "图回放 Execute：每次读一遍权重与 KV", "en": "Graph Replay Execute",
            "input": "规整的输入与 KV Cache 池",
            "process": (
                "GPUModelRunner.execute_model 回放捕获图或走 eager {C('vllm.gpu_runner.execute')} {C('vllm.runner.execute')}；"
                "decode 的核心成本是读权重（P × 每参数字节）与读 KV（batch × KV/token × 上下文），算力利用率低 {C('vllm.config.compilation')}。"
                "内核层包括 FlashInfer / FlashAttention 系内核与量化 GEMM {R('flashinfer-repo')} {R('vllm-quant-doc')}；开启投机解码时，draft 与 verify 都在这一阶段完成前向。"
            ),
            "output": "logits 张量与更新后的 KV",
            "anchors": ["vllm.gpu_runner.execute", "vllm.runner.execute", "vllm.config.compilation"],
            "ask": "decode 阶段提升吞吐最有效的几件事是什么？各自的代价？",
            "answer": [
                "增大 batch（更多并发）摊薄权重读取，但受 KV 显存与 SLO 约束；到 roofline 拐点之后收益递减。",
                "降低权重读取字节：量化（FP8 / INT4）；降低 KV 读取字节：GQA / MLA、KV 量化、滑窗 / 稀疏注意力。",
                "减少每 token 的工作量：投机解码一次多 token；降低 launch / CPU 开销：CUDA Graph 与零开销调度。",
                "每项都有代价：量化可能掉精度并需要校准；投机解码吃 KV 显存与校验算力；图回放对形状敏感。",
            ],
            "trap": "只背「量化 + 大 batch」；不会把它们映射到 roofline 的「字节减少 / 算术强度提升」上。",
            "cred": "source",
        },
        {
            "id": "f6", "title": "采样与约束：与下一步流水线并行", "en": "Sample & Mask Overlap",
            "input": "logits、采样参数、grammar mask 状态、投机候选",
            "process": (
                "sample_tokens 从 logits 产出 token {C('vllm.runner.sample_tokens')}；结构化输出的 bitmask 需要 CPU 侧语法状态推进，"
                "实现上会与上一步结果处理重叠（SGLang 在 event_loop_overlap 里提前计算下一批 mask 的思路见 {R('sglang-v04-blog')}）；"
                "若开启投机解码，这里完成接受 / 拒绝与重采样 {R('spec-decode')}，接受率决定热循环每轮产出多少 token。"
            ),
            "output": "本步新 token（投机时为多个），grammar 状态与拒绝对应的重采样结果",
            "anchors": ["vllm.runner.sample", "vllm.runner.sample_tokens"],
            "ask": "grammar mask / 结构化输出为什么会影响 decode 吞吐？",
            "answer": [
                "语法状态机在 CPU 上推进，每一步要生成并应用 vocab mask；这一步是 CPU 密集的，且必须在下一次采样前完成。",
                "同步点会把 GPU 与 CPU 串起来：mask 计算在 CPU、采样在 GPU，如果没重叠，GPU 会等 CPU。",
                "工程优化：把 mask 计算 overlap 到 GPU 计算期间、用掩码 kernel 在 GPU 上应用、缓存语法状态避免重算。",
                "高级岗还要说：JSON 约束下模型被强制的 token 会改变接受率，投机解码与约束解码叠加时收益会下降。",
            ],
            "trap": "把结构化输出说成「只是在最后过滤一下」；它是每步依赖语法状态的强约束，会打断流水线。",
            "cred": "source",
        },
        {
            "id": "f7", "title": "记账与流式：update + detokenize", "en": "Update & Detokenize",
            "input": "新 token、finish 状态、KV 块变化",
            "process": (
                "update_from_output 更新请求状态并回收完成请求的块 {C('vllm.scheduler.update')} {C('vllm.kv_manager.free')}；"
                "API 进程异步 detokenize 并按 stream_interval 推送 SSE {C('vllm.async_llm')}；统计落在 PerfStats / ExecutionContext {C('vllm.perf_stats')}。"
                "典型优化是把记账放在与 GPU 并行的 CPU 时间里完成，而不是在关键路径上同步等待。"
            ),
            "output": "客户端收到增量 token 与文本；请求若未完成回到 running",
            "anchors": ["vllm.scheduler.update", "vllm.kv_manager.free", "vllm.async_llm", "vllm.perf_stats"],
            "ask": "稳态下 TPOT 的组成是什么？哪一段最容易拖尾？",
            "answer": [
                "TPOT ≈ max(GPU 执行时间, CPU 调度 / 准备时间) + 通信 + 采样 / 记账 / 流式开销；当 overlap 做好时，近似等于 GPU 执行时间。",
                "GPU 执行 ≈ max(权重 + KV 读取字节 / HBM 带宽, 2PB / 峰值算力)；batch 越大越偏算力，越小越偏带宽。",
                "拖尾来源：抢占重算、约束解码同步、投机解码校验失败、PD 传输、NCCL 通信、CPU 侧 Python 抖动。",
                "表达能力：把 TPOT 拆成这几项并说清每一项的数值量级，是高级岗的分水岭。",
            ],
            "trap": "把 TPOT 说成「1000 / 吞吐」之类的混用口径；TPOT 是单请求相邻 token 间隔，吞吐是聚合量。",
            "cred": "source",
        },
        {
            "id": "f8", "title": "下一步循环：完成者出队、新请求补位", "en": "Next Iteration & Backfill",
            "input": "完成的请求、未完成的 running、等待中的 waiting、KV 使用率",
            "process": (
                "循环回到 schedule {C('vllm.scheduler.schedule')}：完成者出队并释放 / 缓存块，未完成者继续，新请求按预算补位；"
                "KV 使用率过高时提前预抢占避免整步失败 {C('vllm.scheduler.preempt')}。这就是连续批处理在稳态下的节拍："
                "每一步都是新的一批，没有「整批结束」的同步点。集群层面由路由与扩缩容吸收波动（见 M8 / M9）。"
            ),
            "output": "稳态吞吐（tokens/s）与 p99 TPOT；系统持续吞吐新请求并回收完成请求",
            "anchors": ["vllm.scheduler.schedule", "vllm.scheduler.preempt", "vllm.kv_manager.free"],
            "ask": "如果稳态吞吐只有理论上限的 40%，你怎么一步步找出损失在哪？",
            "answer": [
                "先建理论上限：按 roofline 算每 token 的权重 / KV 读取字节与算力，得到单卡 tokens/s 上界；再乘 batch 效率与多卡并行效率。",
                "逐项量化损失：GPU 时间线空洞（CPU 调度 / prepare / 图失效）→ Nsight；算力 / 带宽利用率 → ncu；抢占次数 → 调度日志；通信等待 → NCCL / 网络指标；负载不均 → 每卡步时对比。",
                "常见结论：小模型高并发损失在 CPU 开销；大模型长上下文损失在 KV 与 prefill 抢占；MoE 损失在 AllToAll 与专家负载不均；PD 损失在 KV 传输与两端配比。",
                "优化顺序：先消除空洞（overlap / graph），再降字节（量化 / GQA / MLA / KV 量化），再提 batch 与并行效率，最后才动模型结构。",
            ],
            "trap": "直接说「换更快的内核」；没有先建立上界与损失分解，优化就是碰运气。",
            "cred": "source",
        },
    ]
