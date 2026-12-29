#!/usr/bin/env python3
"""课程装配：解释与推断由作者撰写；行号、字段、默认值只从 AST 事实中取。"""
import json
from pathlib import Path
from refs import A, S, P, FACTS, USED

ROOT = Path(__file__).resolve().parents[1]

def note(kind, text, ref):
    return {"kind": kind, "text": text, "ref": ref}

PARAM_SPECS = [
    ("knnlm", "build_dstore", "--dimension", "影响大", "向量宽度必须与生成 datastore 的模型一致。"),
    ("knnlm", "build_dstore", "--ncentroids", "影响大", "IVF 的粗聚类数；不是长期记忆的条数。"),
    ("knnlm", "build_dstore", "--code_size", "影响大", "PQ 压缩参数；压缩与检索精度存在取舍。"),
    ("knnlm", "build_dstore", "--probe", "常调", "一次查询搜索多少个倒排列表。"),
    ("knnlm", "build_dstore", "--num_keys_to_add_at_a_time", "影响大", "批量加载并加入索引，控制峰值内存。"),
    ("knnlm", "LanguageModelingTask", "--k", "影响大", "检索多少个近邻；不是 Attention 的上下文长度。"),
    ("knnlm", "LanguageModelingTask", "--lmbda", "常调", "检索分支权重；0 表示不使用 kNN 分支。"),
    ("knnlm", "LanguageModelingTask", "--knn-keytype", "易误解", "从模型中间输出中选哪一种表示作为 key。"),
    ("knnlm", "LanguageModelingTask", "--move-dstore-to-mem", "易误解", "将 memmap 数据实际复制进 RAM，需要容量预算。"),
    ("knnlm", "LanguageModelingTask", "--dstore-fp16", "易误解", "磁盘 key/value 的存储精度；不能消除旧 np.int 兼容性问题。"),
    ("ttt", "TTTConfig", "ttt_layer_type", "影响大", "隐藏状态是线性模型还是两层 MLP。"),
    ("ttt", "TTTConfig", "mini_batch_size", "影响大", "内层学习的分块长度，同时约束解码时的边界更新。"),
    ("ttt", "TTTConfig", "ttt_base_lr", "常调", "内层更新的基准学习率；还会受学习得到的 eta 调节。"),
    ("ttt", "TTTConfig", "use_cache", "易误解", "实际构造默认 False，文档文字与构造器不一致，以 AST 为准。"),
    ("ttt", "TTTConfig", "pre_conv", "易误解", "是否启用前置卷积；会额外引入卷积状态。"),
    ("ttt", "TTTConfig", "scan_checkpoint_group_size", "影响大", "扫描训练的重计算分组；0 表示关闭该分组 checkpoint。"),
    ("titans", "NeuralMemory", "chunk_size", "影响大", "记忆读取/写入的分块大小，可由 pair 拆分。"),
    ("titans", "NeuralMemory", "batch_size", "易误解", "在此实现里是推进记忆权重的边界，不只是数据 batch。"),
    ("titans", "NeuralMemory", "momentum", "影响大", "是否使用动量累积 surprise；社区实现含扩展。"),
    ("titans", "NeuralMemory", "max_grad_norm", "影响大", "默认不裁剪；设置后对 surprise 梯度做软限幅。"),
    ("titans", "NeuralMemory", "use_accelerated_scan", "易误解", "是否选择 AssocScan 加速实现；默认关闭。"),
    ("titans", "MemoryAsContextTransformer", "num_longterm_mem_tokens", "影响大", "在分段之间插入的长期记忆表示槽位。"),
    ("titans", "MemoryAsContextTransformer", "num_persist_mem_tokens", "易误解", "可学习的持久 key/value；不是保存到磁盘的记忆。"),
    ("titans", "MemoryAsContextTransformer", "use_flex_attn", "易误解", "仅开关不够，实际还要求 CUDA 与可用的 flex attention。"),
    ("mamba", "Mamba", "d_state", "影响大", "每通道 SSM 状态宽度；直接影响推理状态的形状。"),
    ("mamba", "Mamba", "d_conv", "影响大", "短卷积窗口大小。"),
    ("mamba", "Mamba", "expand", "影响大", "内部通道扩张倍数，状态通道数为 d_model×expand。"),
    ("mamba", "Mamba", "dt_rank", "影响大", "delta 投影秩；auto 按 d_model 计算，不是固定整数。"),
    ("mamba", "Mamba", "dt_min", "常调", "初始化 dt bias 的区间下界。"),
    ("mamba", "Mamba", "dt_max", "常调", "初始化 dt bias 的区间上界。"),
    ("mamba", "Mamba", "use_fast_path", "易误解", "只是融合路径的必要条件之一，不是所有调用的充分条件。"),
    ("rwkv", "RWKV7_Demo", "args.head_size_a", "影响大", "示例要求每个头的维度为 64，源码注明不要改。"),
    ("rwkv", "RWKV7_Demo", "D_DECAY_LORA", "影响大", "衰减分支的低秩中间维度。"),
    ("rwkv", "RWKV7_Demo", "D_AAA_LORA", "影响大", "in-context learning rate 分支的低秩维度。"),
    ("rwkv", "RWKV7_Demo", "USE_CUDA_KERNEL", "易误解", "True 走扩展，False 是逐位置 Python 参考循环。"),
    ("rwkv", "RWKV7_Demo", "MODEL_PATH", "易误解", "示例中的本机绝对路径；换机器必须改，不是可下载 URL。"),
    ("engram", "EngramConfig", "max_ngram_size", "影响大", "最大的 N-gram 阶数。"),
    ("engram", "EngramConfig", "n_head_per_ngram", "影响大", "每阶 N-gram 的哈希头数。"),
    ("engram", "EngramConfig", "layer_ids", "影响大", "指定插入 Engram 的主干层。"),
    ("engram", "EngramConfig", "kernel_size", "影响大", "Engram 内部短卷积核大小。"),
]

def param_entry(project, group, name, category, desc):
    x = P(project, group, name)
    file = {"knnlm": "build_dstore.py" if group == "build_dstore" else "fairseq/tasks/language_modeling.py",
            "ttt": "ttt.py", "mamba": "mamba_ssm/modules/mamba_simple.py",
            "titans": "titans_pytorch/neural_memory.py" if group == "NeuralMemory" else "titans_pytorch/mac_transformer.py",
            "rwkv": "RWKV-v7/rwkv_v7_demo.py", "engram": "engram_demo_v1.py"}[project]
    repo = FACTS["repos"][project]
    return {"project": project, "group": group, "name": name, "default": x["default"], "category": category,
            "desc": desc, "loc": f"{file}:{x['line']}",
            "url": f"{repo['url']}/blob/{repo['commit']}/{file}#L{x['line']}"}

curated = [param_entry(*x) for x in PARAM_SPECS]
all_params = []
for project, groups in FACTS["parameters"].items():
    for group, params in groups.items():
        for x in params:
            file = {"knnlm": "build_dstore.py" if group == "build_dstore" else "fairseq/tasks/language_modeling.py",
                    "ttt": "ttt.py", "mamba": "mamba_ssm/modules/mamba_simple.py",
                    "titans": "titans_pytorch/neural_memory.py" if group == "NeuralMemory" else "titans_pytorch/mac_transformer.py",
                    "rwkv": "RWKV-v7/rwkv_v7_demo.py", "engram": "engram_demo_v1.py"}[project]
            repo = FACTS["repos"][project]
            match = next((p for p in curated if p["project"] == project and p["group"] == group and p["name"] == x["name"]), None)
            all_params.append({"project": project, "group": group, "name": x["name"], "default": x["default"],
                               "category": match["category"] if match else "全量参数", "desc": match["desc"] if match else "由 AST 扫描；适用范围请查看所在构造器或 CLI。",
                               "loc": f"{file}:{x['line']}", "url": f"{repo['url']}/blob/{repo['commit']}/{file}#L{x['line']}"})

STRUCT_INFO = {
    "knnlm.KNN_Dstore": ("可检索的外部记忆", {"dimension": "每条 key 的向量维度。", "k": "检索的近邻个数。", "dstore_size": "外部记忆条目数。", "metric_type": "FAISS 距离度量。", "sim_func": "检索后的相似度处理。", "dstore_fp16": "磁盘存储精度。", "index": "已加载的 FAISS 索引。"}),
    "ttt.TTTCache": ("内层小模型及其梯度", {"seqlen_offset": "当前处理到的位置。", "mini_batch_size": "分块边界。", "ttt_params_dict": "每层、每 batch 的 W/b 状态及未满批梯度。", "ttt_param_names": "线性或 MLP 对应的参数名。", "conv_states_dic": "可选前置及 Q/K 卷积的短状态。"}),
    "titans.NeuralMemState": ("记忆网络的更新现场", {"seq_index": "序列进度。", "weights": "已提交的记忆网络参数。", "cache_store_segment": "未满写入块的暂存输入。", "cache_store_mask": "暂存输入的写入掩码。", "states": "最后更新与动量。", "updates": "供读取的分块参数轨迹。"}),
    "mamba.inference_cache": ("固定形状的卷积 + SSM 状态", {"conv_state": "形状 (B, d_model×expand, d_conv)。", "ssm_state": "形状 (B, d_model×expand, d_state)；没有 max_seqlen 维度。"}),
    "rwkv.state": ("上一层输入 + 每头矩阵状态", {"state[0]": "(层, 2, n_embd)：time/channel mixing 的上个输入。", "state[1]": "(层, 头, 64, 64)：RWKV-7 的矩阵状态。"}),
    "rwkv.RWKV7_OP.state": ("GPT 模式参考循环的矩阵状态", {"state": "(B, H, N, N)，逐 t 更新，不保留全部历史 KV。"}),
    "engram.EngramConfig": ("可寻址的静态嵌入配置", {x["name"]: x["default"] for x in FACTS["parameters"]["engram"]["EngramConfig"]}),
}

flows = {}
def flow(project, main, alternate):
    flows[project] = {"main": main, "alternate": alternate}

flow("knnlm", [
    ["前向表示", "模型对上下文做前向，按 knn-keytype 取中间表示。", A("knnlm", "fairseq/sequence_scorer.py", "query")],
    ["构造外部记录", "离线把表示作为 key、目标 token 作为 value 写入 memmap。", A("knnlm", "fairseq/knnlm.py", "memmap")],
    ["建立索引", "用 IndexIVFPQ 建索引，分批加入 key，避免一次全量读入。", A("knnlm", "build_dstore.py", "batch_add")],
    ["近邻检索", "查询转 CPU float NumPy，FAISS 返回 k 个近邻。", A("knnlm", "fairseq/knnlm.py", "index_search")],
    ["目标聚合", "按目标 token 过滤近邻，用 logsumexp 汇总成检索侧概率。", A("knnlm", "fairseq/knnlm.py", "target_aggregate")],
    ["概率融合", "神经概率和检索概率以 (1−λ) 与 λ 加权，在 log 域融合。", A("knnlm", "fairseq/sequence_scorer.py", "interpolate")],
], [
    ["L2 精化分支", "默认 L2 下还会把近邻向量搬到 GPU，重新计算距离。", A("knnlm", "fairseq/knnlm.py", "l2_recompute")],
    ["全量驻留内存", "move-dstore-to-mem 将 memmap 拷贝到 RAM；这是空间换访问路径的显式选择。", A("knnlm", "fairseq/knnlm.py", "memmap")],
])
flow("ttt", [
    ["投影与分头", "把 hidden states 变成 XQ、XK、XV，Q/K 使用局部 RoPE。", A("ttt", "ttt.py", "reshape")],
    ["切 mini-batch", "整批和余数分别处理；余数会携带上一批留下的参数。", A("ttt", "ttt.py", "split_batch")],
    ["自监督目标", "以 XV−XK 为重构目标，对记忆小模型计算 LayerNorm+L2 的梯度。", S("ttt", "ttt.py", "ln_fused_l2_bwd")],
    ["计算学习率", "学习得到的 sigmoid 系数与 ttt_base_lr、token 系数共同形成 eta。", A("ttt", "ttt.py", "eta")],
    ["更新并读出", "dual 形式以矩阵操作计算当前 mini-batch 内每个位置的读出和末状态。", A("ttt", "ttt.py", "linear_update")],
    ["跨块扫描", "scan 按 mini-batch 串行传递小模型参数；每块内部使用张量并行。", A("ttt", "ttt.py", "linear_scan")],
], [
    ["未对齐解码", "余数路径保留 W1_grad/b1_grad，等到 mini-batch 边界再提交状态。", A("ttt", "ttt.py", "cache_update")],
    ["增量输入", "有缓存时只取最后一个 token；缓存的是小模型与梯度，不是 KV Cache。", A("ttt", "ttt.py", "next_token")],
])
flow("titans", [
    ["产生 Q/K/V", "输入投影成读取 query 和写入 key/value，可多头、可多块。", S("titans", "titans_pytorch/neural_memory.py", "NeuralMemory.__init__")],
    ["计算 surprise", "以 MSE 作为关联记忆误差，functional_call + grad + vmap 计算每份参数的梯度。", A("titans", "titans_pytorch/neural_memory.py", "grad")],
    ["累积更新", "负梯度成为 surprise；可选动量与可学习衰减通过 associative scan 汇总。", A("titans", "titans_pytorch/neural_memory.py", "decay")],
    ["提交边界", "达到 batch_size 边界才把最后更新提交为记忆 weights。", A("titans", "titans_pytorch/neural_memory.py", "boundary")],
    ["函数式读取", "把 updates 当作函数参数传给记忆 MLP，而不是把 key/value 当数据库逐条读出。", A("titans", "titans_pytorch/neural_memory.py", "retrieve_call")],
    ["接入 MAC", "读出的记忆进入残差或注意力门控，分段 Attention 处理局部上下文。", A("titans", "titans_pytorch/mac_transformer.py", "cache")],
], [
    ["持久记忆", "persistent_memory 是可学习 key/value 参数，名称不等于磁盘持久化。", A("titans", "titans_pytorch/mac_transformer.py", "persistent")],
    ["Flex Attention", "只有输入在 CUDA、开关开启且未禁用时才启用 flex attention。", A("titans", "titans_pytorch/mac_transformer.py", "flex")],
])
flow("mamba", [
    ["输入投影", "in_proj 产生 x 与门控 z；x_proj 再生成 delta、B、C。", S("mamba", "mamba_ssm/modules/mamba_simple.py", "Mamba.forward")],
    ["因果短卷积", "深度可分离 Conv1d 聚合短程历史，保留最近 d_conv 个位置的状态。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "conv_fallback")],
    ["离散化", "delta、A、B 决定历史如何衰减以及当前输入怎样写入。", A("mamba", "mamba_ssm/ops/selective_scan_interface.py", "reference")],
    ["更新状态", "ssm_state ← ssm_state×dA + x×dB，再用 C 读出。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "ssm_update")],
    ["门控输出", "经过 D 跳跃、z 门控与 out_proj 得到该 token 的输出。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "step")],
    ["固定状态", "缓存形状由 batch、d_model、expand、d_conv、d_state 决定，没有上下文长度轴。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "cache_alloc")],
], [
    ["整段融合", "use_fast_path + causal_conv1d_fn 可用 + inference_params 为空时才进入 mamba_inner_fn。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "fast_condition")],
    ["逐步加速", "有缓存且 offset>0 走 step；卷积和 SSM 更新各自检查可用扩展。", A("mamba", "mamba_ssm/modules/mamba_simple.py", "step_entry")],
])
flow("rwkv", [
    ["Token 进入层", "词嵌入进入每层，time mixing 和 channel mixing 依次更新残差流。", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "token_step")],
    ["构造控制量", "r/w/k/v/a/g 来自当前输入与上一输入的混合，多个分支含低秩投影。", A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "time_mix")],
    ["矩阵遗忘", "S 按 w 逐元素衰减，并通过 kk、a 产生删除/擦除项。", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "matrix_update")],
    ["矩阵写入", "v 与 k 的外积把当前关联写入状态。", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "matrix_update")],
    ["矩阵读出", "y=S@r 从矩阵状态读取；随后 group norm、旁路和门控输出。", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "read")],
    ["传给下一 token", "返回的新状态包含各层上个输入与各头矩阵；不保留逐步 KV 列表。", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "state")],
], [
    ["GPT 并行形式", "demo 对整个序列计算；逐 t 参考循环展示等价的递归更新。", A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "fallback_update")],
    ["CUDA 形式", "开关为 True 时加载 wkv7 C++/CUDA 扩展，替换参考计算。", A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "extension")],
])

modules = [
    {"id": "m1", "title": "整体架构：记忆到底放在哪里？", "tag": "ARCHITECTURE", "analogy": "把语言模型当作一家研究机构。<b>kNN-LM</b> 是卡片目录：每张小卡存一条表示和目标；<b>TTT</b> 是现场培训一个助理；<b>Titans</b> 是给助理加 surprise、动量与遗忘规则；<b>Mamba</b> 是固定大小的压缩笔记；<b>RWKV</b> 是一块可写入、擦除、读出的矩阵白板。", "definition": "这些项目都是<b>模型/算法库</b>，不是 vLLM 那种多进程推理服务器。共同的运行单元是 Python 进程与模型前向；差异在状态载体与更新规则。没有统一的进程、线程、HTTP 或 RPC 架构可套用到五个仓库。", "purpose": "建立一张不会被术语带偏的地图：外部向量库 / 小模型参数 / 固定压缩状态 / 矩阵循环状态。", "files": [A("knnlm", "fairseq/knnlm.py", "index_search"), A("ttt", "ttt.py", "cache"), A("titans", "titans_pytorch/neural_memory.py", "state"), A("mamba", "mamba_ssm/modules/mamba_simple.py", "cache_alloc"), A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "state")], "params": ["knnlm.k", "ttt.mini_batch_size", "mamba.d_state", "rwkv.args.head_size_a"], "flow": ["输入 token → 模型特征 → <b>查库 / 梯度学习 / 压缩更新</b> → 读出或 logits。五条路径不是互相替换的插件，而是不同的状态抽象。"], "why": "Attention 将历史保留为可访问的 K/V；循环与检索模型尝试改变这个存储决定。<b>推断：</b>这里的核心取舍是保留多少可寻址性、用多少更新成本换取表达能力，不能只用“快/慢”概括。", "pitfalls": ["「没有 Attention KV Cache」≠「没有状态」。Mamba 与 RWKV 都有显式状态。", "「神经记忆」不是文件系统或数据库，不能默认可逐条检索、跨请求或跨进程保存。", "「模型层有并行」≠「服务有调度」。这批核心代码没有请求队列或 QoS 控制面。"]},
    {"id": "m2", "title": "主流程：五种记忆的一次读写", "tag": "MAIN FLOW", "analogy": "同一段上下文到来，有人翻卡片目录，有人给助理做一次培训，有人把信息压进固定大小的笔记。下面的动画不追求把五种算法画成同一个公式，而是保留各自的<b>输入 → 状态操作 → 输出</b>。", "definition": "主流程必须区分外部检索、内层梯度、状态空间扫描与循环矩阵更新。选择路线后可单步播放；快慢/替代路径显示代码中真实存在的条件，而非虚构性能收益。", "purpose": "能回答：记忆何时写入？读出是近邻搜索、函数求值还是矩阵乘？状态传到下一次调用时带着什么？", "files": [A("knnlm", "fairseq/sequence_scorer.py", "interpolate"), A("ttt", "ttt.py", "dual_condition"), A("titans", "titans_pytorch/neural_memory.py", "retrieve_call"), A("mamba", "mamba_ssm/modules/mamba_simple.py", "step"), A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "matrix_update")], "params": ["knnlm.--lmbda", "ttt.ttt_base_lr", "titans.batch_size", "mamba.use_fast_path", "rwkv.USE_CUDA_KERNEL"], "flow": ["用上方路线切换器阅读六步主流程，再切到「实际分支 / 替代路径」观察缓存、依赖与分块边界。"], "why": "源码中的 fast path 往往是条件分支而非身份标签：例如 TTT 的 dual form 与 Mamba 的 fast path 都由运行时条件决定。", "pitfalls": ["TTT 用矩阵形式计算 dual，并不表示内部小模型不再更新。", "kNN-LM 的 FAISS 查询与 L2 重算是两个阶段，不能合并成一句“GPU 检索”。", "RWKV demo 是 GPT-mode；它不是最完整的生产 RNN 推理入口。"]},
    {"id": "m3", "title": "持久化与配置：关掉进程后还剩什么？", "tag": "STATE & CONFIG", "analogy": "卡片目录可以装箱归档；正在上课的助理和桌面上的压缩笔记是否被保存，则要看有没有显式序列化接口。<b>运行中有状态</b>与<b>状态已落盘</b>是两个问题。", "definition": "kNN-LM 明确有 NumPy memmap 与 FAISS 索引文件。TTTCache、Titans NeuralMemState、Mamba inference cache、RWKV state 的跨步使用可以在源码中确认；本课分析的接口没有确认它们会把这些动态状态自动跨请求或跨进程保存。模型 checkpoint 与动态状态必须分开。", "purpose": "区分静态模型权重、运行中状态、显式外部数据库、配置默认值；避免把“persistent memory”直译成磁盘存储。", "files": [A("knnlm", "fairseq/knnlm.py", "memmap"), A("knnlm", "build_dstore.py", "ivf_pq"), A("ttt", "ttt.py", "cache_fields"), A("titans", "titans_pytorch/mac_transformer.py", "persistent"), A("mamba", "mamba_ssm/modules/mamba_simple.py", "reset")], "params": ["knnlm.--move-dstore-to-mem", "ttt.use_cache", "titans.num_persist_mem_tokens", "engram.max_ngram_size"], "flow": ["kNN-LM：key/value memmap → 训练 IVF-PQ → 分批 add → index 文件。", "TTT/Titans/Mamba/RWKV：动态张量随调用传递或缓存 → 是否持久化取决于外部程序，本课未在核心源码中确认自动保存。"], "why": "外部可寻址记录天然需要索引与文件管理；神经状态的持久化则是另一层生命周期管理，不能从类名或注释猜出来。", "pitfalls": ["TTT 的配置文档描述 use_cache=True，但真实构造器默认 False，本课参数表由 AST 提取。", "Titans 的 persistent_memory 是可学习参数，不是“自动写磁盘”。", "kNN-LM 旧代码仍使用 np.int；现代 NumPy 上未确认开箱即用，不将源码年龄隐藏成兼容承诺。"]},
    {"id": "m4", "title": "接口边界：这里没有一套虚构的协议栈", "tag": "INTERFACES", "analogy": "服务器课程讲 HTTP 请求怎样进门；模型库课程更应讲函数门口递进去什么、设备边界在哪里、结果怎么回来。不是每个软件都有 REST API。", "definition": "kNN-LM 的边界包括 Fairseq SequenceScorer、NumPy 与 FAISS；TTT 复用 Hugging Face generate 输入；Mamba 通过 inference_params 传递状态；RWKV 示例提供函数式 token→logits/state；Titans 是 PyTorch 模块。五个核心分析目标没有统一对外协议栈。", "purpose": "理解输入输出和设备转换：张量何时转 CPU NumPy，何时回 GPU，动态状态由谁持有。", "files": [A("knnlm", "fairseq/knnlm.py", "index_search"), A("ttt", "ttt.py", "generate_input"), A("mamba", "mamba_ssm/modules/mamba_simple.py", "forward"), A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "token_step")], "params": ["knnlm.--knn-keytype", "ttt.pre_conv", "titans.use_flex_attn", "rwkv.MODEL_PATH"], "flow": ["kNN-LM：device tensor → CPU float NumPy → FAISS → NumPy index/distance → CUDA tensor。", "TTT：generate → prepare_inputs_for_generation → cache_params 非空时只传最后一个 token。"], "why": "索引、张量计算与框架生成 API 是三个不同层；看清边界才能避免把某个库的 CLI 当成通用推理协议。", "pitfalls": ["不适用：本课核心库没有确认 HTTP/RPC 服务、SSE 流式协议或鉴权层。", "RWKV NumPy 示例的验证段依赖本机模型、tokenizer 与外部 rwkv 包，并非无依赖单元测试。", "Engram 是边界对照：官方 demo mock 了 Attention/MoE，不能拿来评估完整模型服务。"]},
    {"id": "m5", "title": "底层执行引擎：状态如何变成一个数？", "tag": "EXECUTION", "analogy": "检索像先找相近卡片再汇总投票；SSM 像给旧笔记乘衰减系数再写新内容；RWKV 像矩阵白板的擦、写、读；TTT 与 Titans 则真的调用梯度计算来改写一个小模型。", "definition": "kNN-LM 用近邻与目标匹配形成检索分布；Mamba 的 SSM 状态随 delta 离散化递推；RWKV-7 执行矩阵衰减、删除/写入及读出；TTT 的自监督目标用 XV−XK；Titans 用 functional_call、grad、vmap 对记忆网络求逐样本梯度。", "purpose": "从可执行的语句读懂“记忆”一词的物理含义，而不把它当成抽象宣传词。", "files": [A("knnlm", "fairseq/knnlm.py", "l2_recompute"), A("mamba", "mamba_ssm/ops/selective_scan_interface.py", "recurrence"), A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "matrix_update"), A("ttt", "ttt.py", "linear_update"), A("titans", "titans_pytorch/neural_memory.py", "surprise")], "params": ["mamba.dt_rank", "rwkv.D_AAA_LORA", "ttt.ttt_layer_type", "titans.momentum"], "flow": ["Attention 的对照：保留历史 token 的 K/V 并按 query 读取。", "本课五路线：或外部记录，或内层模型，或压缩状态，或矩阵状态；读出函数不同，不能把公式互相替代。"], "why": "在源码中，记忆机制必须落实为状态形状与更新语句。只记住“某模型能记住长上下文”无法解释缓存、内存或训练成本。", "pitfalls": ["“线性复杂度”不能推导出每个实现都快；Python scan、数据搬运和索引搜索都可能是主成本。", "Titans 与 TTT 都有梯度式记忆更新，但实现、目标、状态提交边界并不相同。", "RWKV-7 不能简化成普通线性衰减 RNN：源码里还有矩阵删除与写入项。"]},
    {"id": "m6", "title": "加速路径：开关为什么经常不等于加速？", "tag": "FAST PATH", "analogy": "高速公路入口可能有施工、车型限制或目的地限制。一个写着 fast 的布尔开关，只表示“允许尝试”，不表示你的调用一定已经上高速。", "definition": "Mamba 的整段融合路径要求 use_fast_path、causal_conv1d_fn 可用、inference_params 为空；step 则另外检查 update kernel。RWKV demo 用 USE_CUDA_KERNEL 切换扩展与显式循环；Titans 可选 AssocScan/FlexAttention；TTT 官方 PyTorch 代码明确是教学版。", "purpose": "读到条件时把条件讲全；不根据文件名、默认 True 或存在 .cu 文件推断性能。", "files": [A("mamba", "mamba_ssm/modules/mamba_simple.py", "fast_condition"), A("mamba", "mamba_ssm/ops/selective_scan_interface.py", "cuda_check"), A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "cuda_switch"), A("titans", "titans_pytorch/mac_transformer.py", "flex"), A("ttt", "README.md", "tutorial")], "params": ["mamba.use_fast_path", "titans.use_accelerated_scan", "titans.use_flex_attn", "rwkv.USE_CUDA_KERNEL"], "flow": ["有参考实现 ≠ 自动回退。Mamba 的 selective_scan_fn 当前调用 CUDA 检查；selective_scan_ref 是单独函数。", "RWKV 的 CUDA 分支调用 JIT load，实际还依赖本机 CUDA 编译环境和源文件。"], "why": "加速技术往往通过减少中间结果、替换扫描/卷积/矩阵更新实现或改变重计算策略工作。本课没有运行 GPU benchmark，因此只描述机制，不承诺倍率。", "pitfalls": ["不写“性能高”这类无证据结论；未做性能测量。", "宏展开：RWKV JIT 传入 -D_N_=HEAD_SIZE；示例 HEAD_SIZE 由 args.head_size_a 得到。具体 CUDA 模板行为应以构建日志和源文件为准。", "TTT 的 mini-batch 内矩阵操作与跨块 Python scan 并存，不能把前者误称为全并行内核。"]},
    {"id": "m7", "title": "资源控制：容量、生命周期与请求调度不是一回事", "tag": "RESOURCES", "analogy": "卡片库能逐箱搬入内存；固定压缩状态只留一块白板；助理则可能需要同时保存参数和未完成的作业。每种的内存账本不同。", "definition": "kNN-LM 用分批加索引、memmap 与可选全量驻留控制内存；Mamba 状态大小不含 max_seqlen；TTT 保存每层每 batch 的小模型及梯度；RWKV 维护各层每头矩阵；Titans 在分块边界保存更新、动量与暂存输入。", "purpose": "先找状态的形状和生命周期，再谈资源；不要将 token 预算、抢占、限流等服务器概念硬套给模型库。", "files": [A("knnlm", "build_dstore.py", "batch_add"), A("mamba", "mamba_ssm/modules/mamba_simple.py", "ssm_shape"), A("ttt", "ttt.py", "cache_fields"), A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "fallback_state"), A("titans", "titans_pytorch/neural_memory.py", "boundary")], "params": ["knnlm.--num_keys_to_add_at_a_time", "knnlm.--move-dstore-to-mem", "mamba.expand", "ttt.mini_batch_size", "titans.chunk_size"], "flow": ["容量估算从数据结构浏览器开始：先记录 B、层数、头数、维度、dtype，再计算实际张量字节数。", "生命周期：外部索引由文件管理；运行状态由调用方管理；缓存重置与请求隔离需要额外检查。"], "why": "固定大小并不意味着免费：层数、batch 与矩阵头数仍会放大内存。索引压缩与近似检索也会改变读取语义。", "pitfalls": ["未确认：这些核心库没有统一 QoS、限流、抢占、多租户调度或配额 API。", "Mamba initialize_states=True 会清空状态；复用缓存时必须关注 batch 变化，源码保留相应 TODO。", "不将“状态固定”误写为“跨请求自动安全共享”；隔离策略属于外层应用。"]},
    {"id": "m8", "title": "CLI 与运维：先复现事实，再运行模型", "tag": "OPERATIONS", "analogy": "读模型库像进实验室：先记录样本批次、仪器开关与所需设备，再按 README 最小示例启动。示例脚本里写死的本机路径不是通用配置中心。", "definition": "kNN-LM 提供 build_dstore.py 及 Fairseq CLI；TTT 提供 Hugging Face 模型与 generate 示例；RWKV demo 是脚本顶层执行并加载固定模型路径；Mamba 是 Python 模块；Titans 以模块参数配置；Engram demo 也是数据流演示。", "purpose": "给出可复现的读源码方式：锁定提交、查看参数 AST、运行静态检查、再按依赖决定是否执行最小例子。", "files": [A("knnlm", "build_dstore.py", "nprobe"), A("ttt", "README.md", "no_training"), A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "gpt_mode"), A("engram", "engram_demo_v1.py", "attn_mock")], "params": ["knnlm.--dstore-fp16", "ttt.use_cache", "rwkv.MODEL_PATH", "engram.layer_ids"], "flow": ["python3 tools/scan.py：解析六个仓库，生成 data/facts.json。", "python3 tools/build_data.py：装配课程内容，逐条校验引用，生成 assets/data.js。", "浏览器打开单页或使用 Hexo 静态服务，无需后端。"], "why": "参数表与网页分离，可以重跑扫描检查版本漂移；同时避免因为缺 GPU 或模型权重就假装已完成运行验证。", "pitfalls": ["不要把 Python 脚本里的参数都当成生产配置；尤其 RWKV MODEL_PATH 是本机路径。", "Engram 的演示入口不能证明完整生产模型可用。", "旧 Fairseq 派生仓库可能遇到现代 Python/NumPy 兼容问题；本课明确标注，未默默修改上游。"]},
    {"id": "m9", "title": "构建、测试与调试：哪些是验证，哪些还没做？", "tag": "VALIDATION", "analogy": "校对一张电路图不等于已经通电。源码引用校验保证“图上的元件地址真实”，GPU 训练和模型精度验证则是另外的实验。", "definition": "本课执行 AST/文本扫描、引用锚文本校验、JavaScript 语法检查、Hexo 构建和静态页面检查。没有运行完整模型训练、推理精度测试或 GPU 性能基准。Titans 采用社区实现，必须与原论文机制分栏。", "purpose": "让读者能区分“源码中确实有这条语句”与“这个声明只是设计意图”以及“这是作者的推断”。", "files": [A("titans", "README.md", "unofficial"), A("ttt", "README.md", "official"), A("engram", "README.md", "demo"), A("mamba", "mamba_ssm/ops/selective_scan_interface.py", "checkpoint")], "params": ["ttt.scan_checkpoint_group_size", "mamba.dt_init", "titans.max_grad_norm", "rwkv.DTYPE"], "flow": ["阶段 1 固定提交 → 阶段 2 读主流程 → 阶段 3 AST 事实 → 阶段 4 页面 → 阶段 5 构建与自检。", "若提交改变，重新扫描可能得到不同行号；构建期校验会阻止旧引用悄悄通过。"], "why": "行号、参数和状态字段容易漂移，因此必须可再生成。实现与论文不一致时，课程讲的是所固定代码，不把设想写成事实。", "pitfalls": ["Titans 当前仓库还包含超出原论文的架构探索；高阶动量、spectral norm 等不能一概归因于原论文。", "Engram 官方实现是 demo，Attention/MoE 被 mock；它仅用于条件记忆与 MoE 的边界对照。", "没有测得的性能倍率、模型精度或生产可用性一律不作承诺。"]},
]

concepts = [
    ["Attention", "注意力", "保留并读取历史位置的 K/V；本课的对照起点。", "概念对照，不把它与本课神经状态混为一谈。"],
    ["KV Cache", "键值缓存", "避免重复计算历史 K/V 的运行时缓存。", "不是外部知识库，也不是所有模型的通用缓存。"],
    ["Explicit memory", "显式记忆", "有可定位的记录或条目，例如 kNN-LM 的 key/value。", "神经状态并不天然具有逐条地址。"],
    ["Implicit memory", "隐式记忆", "知识或历史被编码在权重/压缩状态中。", "不是“完全没有状态”。"],
    ["State Space Model (SSM)", "状态空间模型", "用状态递推表达序列，Mamba 使用输入相关的 delta/B/C。", "固定状态形状不等于记忆无损。"],
    ["Test-Time Training (TTT)", "测试时训练", "把一个小模型作为隐藏状态，以自监督梯度更新。", "这里的训练发生在序列处理规则内部，不是再训练整个大模型。"],
    ["Dual form", "双重形式", "TTT 通过矩阵计算 mini-batch 内各位置读出与末状态。", "与 primal 分支的选择由缓存及块对齐条件决定。"],
    ["Neural memory", "神经记忆", "以神经网络参数承载记忆，读取是函数求值。", "Titans 本课只核验社区实现。"],
    ["Surprise", "惊讶/意外信号", "Titans 代码中将负梯度称为 surprises。", "不是一个可单独查询的记忆条目。"],
    ["Associative scan", "结合扫描", "将满足结合律的递推组织为可扫描计算。", "存在加速实现开关，但默认状态须看参数表。"],
    ["FAISS", "向量相似度搜索库", "kNN-LM 使用 IVFPQ 索引查找近邻。", "FAISS 检索与之后的 GPU 距离重算是不同阶段。"],
    ["IVF-PQ", "倒排文件 + 乘积量化", "先粗聚类缩小检索，再用量化码表示向量。", "不是无损精确数据库。"],
    ["NumPy memmap", "内存映射数组", "将磁盘数组映射进地址空间，按需访问。", "move-dstore-to-mem 才真正复制到 RAM。"],
    ["Recurrent Neural Network (RNN)", "循环神经网络", "用跨时间步传递的状态处理序列。", "RWKV 也有可并行训练/整段计算形式，不只是逐 token 实现。"],
    ["Low-rank projection", "低秩投影", "用较小的中间维度构造控制量。", "RWKV 的衰减和 a 分支有低秩矩阵，不代表所有记忆都低秩。"],
    ["Conditional computation", "条件计算", "MoE 根据输入选择参与计算的专家。", "与 Engram 选择记忆地址的维度不同。"],
    ["Conditional memory", "条件记忆", "Engram 通过哈希选择可寻址嵌入，再由上下文门控注入。", "不是用户对话数据库，也不等于动态长期记忆。"],
    ["N-gram", "N 元语法片段", "连续 token 的局部组合。", "Engram 使用压缩 token 的多头哈希。"],
    ["Gating", "门控", "用 sigmoid 等系数控制信息注入。", "门控本身不负责长期保存。"],
    ["Prefill", "预填充", "处理已有上下文的一段计算。", "在模型库中不要默认套用服务器调度含义。"],
    ["Decode", "增量解码", "生成下一个 token 的计算。", "TTT/Mamba 有各自缓存条件；不是一个统一 decode kernel。"],
    ["Checkpointing", "激活重计算", "用额外前向计算换取训练时的内存节省。", "不等于把动态状态持久化到文件。"],
    ["Source-backed", "源码明确", "本课引用的语句、参数或字段可由扫描脚本重新定位。", "源码只证明实现，不自动证明生产性能。"],
    ["Comment-backed", "注释说明", "来自 README 或源码注释的设计说明。", "保留原话，并与代码事实区分。"],
    ["Inferred", "推断", "由结构或数据流得到的解释。", "标注依据，不冒充源码原话。"],
    ["Not confirmed", "未确认", "核心源码中没有找到可支持的实现。", "明确写出，不虚构协议、服务或持久化。"],
]

checks = [
    ["src", "kNN-LM 用 FAISS 搜索近邻，再按目标 token 聚合概率。", "KNN_Dstore.get_knns / get_knn_log_prob", A("knnlm", "fairseq/knnlm.py", "target_aggregate")],
    ["src", "最终融合等价于 (1−λ)P_LM+λP_kNN 的 log 域计算。", "SequenceScorer.generate 内 combine_knn_and_vocab_probs", A("knnlm", "fairseq/sequence_scorer.py", "coeff")],
    ["src", "TTT 缓存按层保存小模型状态与梯度。", "TTTCache", A("ttt", "ttt.py", "cache_fields")],
    ["src", "TTT prefill 与未对齐 decode 根据条件选择 dual/primal。", "TTTLinear.ttt", A("ttt", "ttt.py", "dual_condition")],
    ["src", "Titans 社区代码以 MSE、梯度与函数式记忆模型执行读写。", "NeuralMemory.store_memories / retrieve_memories", A("titans", "titans_pytorch/neural_memory.py", "surprise")],
    ["src", "Titans 在 batch_size 边界提交权重。", "NeuralMemory.forward", A("titans", "titans_pytorch/neural_memory.py", "boundary")],
    ["src", "Mamba 的推理状态包含卷积和 SSM 状态，形状没有 max_seqlen。", "Mamba.allocate_inference_cache", A("mamba", "mamba_ssm/modules/mamba_simple.py", "cache_alloc")],
    ["src", "Mamba use_fast_path=True 不是进入融合路径的充分条件。", "Mamba.forward", A("mamba", "mamba_ssm/modules/mamba_simple.py", "fast_condition")],
    ["src", "RWKV-7 的状态有每层输入和每头矩阵两部分。", "rwkv_v7_numpy.py state", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "state")],
    ["src", "RWKV-7 用矩阵衰减、删除/写入与 S@r 读出。", "time_mixing", A("rwkv", "RWKV-v7/rwkv_v7_numpy.py", "matrix_update")],
    ["comment", "TTT 官方 PyTorch 仓库将代码定位为教学用途，不推荐用它高效训练。", "README 原话", A("ttt", "README.md", "no_training")],
    ["comment", "RWKV demo 明说 GPT-mode 用于自回归生成时慢于 RNN-mode。", "rwkv_v7_demo.py 文件头", A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "gpt_mode")],
    ["comment", "RWKV 源码将 a 注释为 in-context learning rate。", "RWKV_Tmix_x070.forward", A("rwkv", "RWKV-v7/rwkv_v7_demo.py", "learning_rate")],
    ["comment", "Titans 是非官方社区实现，且含超出简单记忆 MLP 的探索。", "README 原话", A("titans", "README.md", "unofficial")],
    ["comment", "Engram 官方 demo 省略或 mock 了 Attention/MoE 等组件。", "engram_demo_v1.py 文件头", A("engram", "engram_demo_v1.py", "attn_mock")],
    ["comment", "Engram 将条件记忆作为 MoE 条件计算之外的补充稀疏轴。", "README 原话", A("engram", "README.md", "conditional_memory")],
    ["infer", "固定状态降低随上下文增长的存储需求，但不证明无损记忆或更快。", "依据 Mamba/RWKV 状态形状；未做性能测试", A("mamba", "mamba_ssm/modules/mamba_simple.py", "ssm_shape")],
    ["infer", "显式/隐式记忆是记忆可寻址性的分类，不是训练方法排行榜。", "依据五路线的数据载体与读取方式", A("knnlm", "fairseq/knnlm.py", "index_search")],
    ["unknown", "未确认 TTT/Titans/Mamba/RWKV 的动态状态会在核心接口中自动跨请求或跨进程保存。", "生命周期由调用方管理；不能从 checkpoint 推断", A("ttt", "ttt.py", "cache")],
    ["unknown", "未确认这些模型库有 HTTP/RPC、SSE、限流、抢占、QoS 或多租户调度。", "它们是模型/算法库，不套用推理服务器模板", A("mamba", "mamba_ssm/modules/mamba_simple.py", "forward")],
    ["unknown", "未运行 GPU benchmark、完整训练或模型精度对比；不提供虚构倍率。", "本次只验证静态事实、页面与发布", A("ttt", "README.md", "tutorial")],
    ["src", "kNN-LM 默认 L2 路径在 GPU 上重新计算近邻距离。", "dist_func", A("knnlm", "fairseq/knnlm.py", "l2_recompute")],
    ["src", "Mamba 有参考 selective_scan_ref，但主 selective_scan_fn 有独立 CUDA 检查。", "两条调用路径分开", A("mamba", "mamba_ssm/ops/selective_scan_interface.py", "cuda_check")],
    ["src", "Engram 对哈希嵌入进行上下文相关的 sigmoid 门控。", "Engram.forward", A("engram", "engram_demo_v1.py", "gate")],
    ["unknown", "Engram 不是本课第六条完整长期记忆路线；只作条件记忆边界对照。", "官方 demo 范围有限，非完整生产模型", A("engram", "README.md", "demo")],
    ["src", "参数手册的 142 项与状态字段由 AST 生成，不能手改 data.js 冒充扫描。", "tools/scan.py → data/facts.json", A("mamba", "mamba_ssm/modules/mamba_simple.py", "cache_alloc")],
]

repos = []
for project, repo in FACTS["repos"].items():
    status = {"knnlm": "作者官方 Fairseq 派生实现", "ttt": "作者官方 PyTorch 教学实现", "titans": "非官方社区实现；扩展与原论文分栏", "mamba": "官方模型与内核仓库", "rwkv": "官方主仓库中的 RWKV-7 示例", "engram": "官方演示；仅作边界对照"}[project]
    repos.append(dict(repo, id=project, status=status))

DATA = {"meta": {"title": "记忆架构对照：五种路线", "anchorCount": len(USED), "curatedCount": len(curated), "paramCount": len(all_params), "structureCount": sum(len(x) for x in FACTS["structures"].values()), "glossaryCount": len(concepts), "checkCount": len(checks)},
        "repos": repos, "params": all_params, "flows": flows, "modules": modules,
        "structures": [{"id": key, "project": key.split(".")[0], "kind": STRUCT_INFO[key][0], "fields": [{**f, "desc": STRUCT_INFO[key][1].get(f["name"], "由 AST 扫描的字段。")} for f in fields]} for key, fields in FACTS["structures"].items()],
        "glossary": [{"en": x[0], "zh": x[1], "desc": x[2], "tip": x[3]} for x in concepts],
        "checks": [{"kind": x[0], "claim": x[1], "basis": x[2], "ref": x[3]} for x in checks]}
(ROOT / "assets" / "data.js").write_text("window.MEMORY_COURSE = " + json.dumps(DATA, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print(json.dumps({"data": str(ROOT / "assets" / "data.js"), **DATA["meta"]}, ensure_ascii=False))
