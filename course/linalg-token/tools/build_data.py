#!/usr/bin/env python3
"""课程 1《一个 token 的线性代数之旅》装配器。
人工讲解 + scan.py 事实 → assets/data.js。所有行号/默认值经 refs.py 校验。
锚点仓库：LLMs-from-scratch ch03（教学阶梯）+ nanoGPT model.py（工业实现）。
"""
import json
import os
from refs import FACTS, N, NJ, C, CJ, L, GC, NUM, CLS

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "data.js")
NG = FACTS["nanoGPT"]
CH = FACTS["ch03"]

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：词 → 向量 → 打分", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：10 步线代之旅", "group": None},
    {"id": "m3", "idx": "03", "nav": "向量与点积：相似度尺子", "group": "五块积木"},
    {"id": "m4", "idx": "04", "nav": "矩阵乘法：批量变换", "group": None},
    {"id": "m5", "idx": "05", "nav": "Embedding：查表即矩阵乘", "group": None},
    {"id": "m6", "idx": "06", "nav": "Softmax：分数变概率", "group": None},
    {"id": "m7", "idx": "07", "nav": "形状代数：维度对账", "group": None},
    {"id": "m8", "idx": "08", "nav": "从教学版到 nanoGPT", "group": "落地"},
    {"id": "m9", "idx": "09", "nav": "动手验证与调试", "group": None},
    {"id": "p10", "idx": "10", "nav": "数据结构浏览器", "group": "工具"},
    {"id": "p11", "idx": "11", "nav": "参数手册", "group": None},
    {"id": "p12", "idx": "12", "nav": "事实表与数值复算", "group": None},
    {"id": "p13", "idx": "13", "nav": "术语表", "group": None},
    {"id": "p14", "idx": "14", "nav": "自检清单", "group": None},
]

modules = []

# ---------------------------------------------------------------- M1
modules.append(dict(
    id="m1", tag="MENTAL MODEL", title="心智模型：大模型只做三件事——查表、乘矩阵、变概率",
    lead="先别管 Transformer 这个词。一个大语言模型（LLM, Large Language Model）在前向推理时做的事，用线性代数（Linear Algebra）的语言说只有三类：<b>查表</b>（把整数 token id 换成向量）、<b>矩阵乘法</b>（把向量变换成新向量，占计算量 90% 以上）、<b>Softmax</b>（把一排分数变成一排概率）。本课把这三件事拆到「会 C 就能懂」的粒度，每个概念都落到两份真实源码：Sebastian Raschka 的 <b>LLMs-from-scratch</b>（教学阶梯，ch03 一个 notebook 从零搭注意力）和 karpathy 的 <b>nanoGPT</b>（工业级 GPT-2 复现，330 行）。",
    analogy="把模型想成一家<b>翻译公司</b>。客户递进来一张写着编号的纸条（token id，比如 464 = 单词 \"The\"）。前台拿编号去<b>档案柜</b>抽一份画像（Embedding 查表：第 464 行，768 个数字 describing 这个词的「性格」）。画像送进车间，每道工序都是<b>配方式加工</b>：新画像的每个分量 = 旧画像各分量按配方权重加权求和——这就是矩阵乘法，一张配方表就是一个权重矩阵。最后一道工序把 50304 个候选词的「像不像下一个词」打分，过一台<b>归一化机器</b>（Softmax）变成总和为 1 的概率，掷骰子选一个词交差。整个公司没有 if-else 判断语义，只有查表和加权求和。",
    defn="线性代数视角下：token 是整数索引；Embedding 是矩阵 <code>W_e ∈ R^{50304×768}</code> 的行选择（等价于 one-hot 行向量乘 W_e）；每个网络层是仿射变换 <code>y = xW + b</code> 加非线性激活；注意力是三次矩阵乘法夹一次 Softmax；输出头是 <code>768→50304</code> 的线性映射。向量（vector）是一维数组，矩阵（matrix）是二维数组，矩阵乘法（matrix multiplication, GEMM）是「行点积列」的批量运算——对 C 程序员就是三重 for 循环加一个累加器。",
    purpose=[
        {"t": "p", "x": f"两份源码的分工：<b>ch03.ipynb</b> 用 6 个手写小例子把注意力从点积一步步搭到多头（教学阶梯，每步都能 print 出中间数值）；<b>nanoGPT model.py</b> 是同一套数学的工业写法（融合投影、reshape 拆头、flash 路径）。本课先走教学阶梯建立直觉，再对照工业写法。{C('inputs_tensor')} · {N('c_attn')}"},
        {"t": "ul", "x": [
            f"<b>三件事之查表</b>：nanoGPT 的 wte 是 50304×768 的 Embedding 表，wpe 是 1024×768 的位置表，两者<b>逐元素相加</b>（不是拼接）。{NJ('wte', 'wpe', 'emb_add')}",
            f"<b>三件事之矩阵乘</b>：注意力投影 c_attn 一次算出 Q/K/V（768→2304），MLP 先升维 4 倍再降回（768→3072→768），输出头 768→50304。全部是 <code>nn.Linear</code>，即 y = xW^T + b。{NJ('c_attn', 'mlp_fc', 'lm_head')}",
            f"<b>三件事之 Softmax</b>：注意力权重归一化 {N('softmax')}；训练时 logits 进 cross_entropy（内部含 log_softmax）{N('cross_entropy')}。",
            f"<b>数值可复算</b>：ch03 用 6 个 3 维小向量做例子（\"Your journey starts with one step\"），点积得分 [0.9544, 1.4950, ...] 由脚本从源码 inputs 复算，不是手抄。{C('inputs_tensor')}",
        ]},
        {"t": "note", "kind": "src", "x": f"nanoGPT 前向主干就 6 行：查词表 → 查位置表 → 相加 → 12 层循环 → 最终归一 → 输出头。每一行都是本课要讲的一块积木。{L('nanoGPT', 'model.py', 177, 'tok_emb')} · {L('nanoGPT', 'model.py', 182, 'ln_f')}"},
        {"t": "note", "kind": "infer", "x": "「矩阵乘占计算量 90% 以上」是按 GPT-2 124M 的 FLOPs 构成估算的推断（投影 + MLP + 输出头都是 GEMM），源码中没有统计数字，未在源码中确认精确比例。"},
    ],
    files=[
        {"loc": C("inputs_tensor"), "what": "ch03 的 6×3 输入矩阵：6 个词、每词 3 维特征，全课数值例的地基"},
        {"loc": C("sa_v1_class"), "what": "SelfAttention_v1：26 行写完整注意力，三个 nn.Parameter 矩阵"},
        {"loc": C("mha_class"), "what": "MultiHeadAttention：74 行多头版，view/transpose 拆头"},
        {"loc": N("wte"), "what": "nanoGPT 词嵌入表 50304×768"},
        {"loc": N("c_attn"), "what": "nanoGPT 融合 QKV 投影 768→2304"},
        {"loc": N("lm_head"), "what": "nanoGPT 输出头 768→50304（与 wte 共享权重）"},
    ],
    params=[
        {"name": "n_embd", "default": GC("n_embd")["default"], "note": "向量宽度 d：每个 token 用多少个数字描述。768 = 12 头 × 64 维", "loc": f"model.py:{GC('n_embd')['line']}"},
        {"name": "vocab_size", "default": GC("vocab_size")["default"], "note": "词表行数。50257 补齐到 64 的倍数 50304，为了 GEMM 对齐效率（注释原话）", "loc": f"model.py:{GC('vocab_size')['line']}"},
        {"name": "block_size", "default": GC("block_size")["default"], "note": "上下文长度 T：一次最多几个 token 一起算", "loc": f"model.py:{GC('block_size')['line']}"},
        {"name": "n_head", "default": GC("n_head")["default"], "note": "注意力头数：768 维切成 12 份各自开会", "loc": f"model.py:{GC('n_head')['line']}"},
    ],
    flow=[
        f"<b>输入</b>：整数矩阵 idx，形状 (B, T)——B 个句子、每句 T 个 token id。{N('tok_emb')}",
        f"<b>查表</b>：wte[idx] 得 (B, T, 768)，wpe[pos] 得 (T, 768)，广播相加。{NJ('tok_emb', 'pos_emb', 'emb_add')}",
        f"<b>变换 ×12 层</b>：每层 Attention + MLP，形状始终 (B, T, 768)。{NJ('block_loop', 'residual_attn', 'residual_mlp')}",
        f"<b>输出</b>：lm_head 把 768 维映射到 50304 维打分。训练全序列算，推理只算最后一个位置。{NJ('logits_train', 'logits_infer')}",
    ],
    why=[
        {"t": "p", "x": "<b>为什么用向量表示词？</b>整数 id 之间没有「语义距离」（464 和 465 不代表相近的词），而 768 维空间里相近的词向量点积大、夹角小——语义变成了几何。这是分布语义学的工程实现（推断：公认动机，源码只体现了查表结构 " + N("wte") + "）。"},
        {"t": "p", "x": f"<b>为什么全是矩阵乘？</b>矩阵乘是「可学习的加权组合」的最紧凑表达：一个 d×d 矩阵有 d² 个可调旋钮，且 GPU 对 GEMM 有几十年优化的硬件路径（Tensor Core）。用矩阵乘表达模型 = 让模型形状恰好贴合硬件形状（推断：设计动机；源码体现为全部用 nn.Linear，{N('c_attn')}）。"},
        {"t": "p", "x": f"<b>为什么位置嵌入是相加不是拼接？</b>相加不改变维度，后续所有矩阵形状不用变；拼接会让 d 翻倍、参数翻倍。nanoGPT 注释与 GPT-2 对齐。{N('emb_add')}"},
    ],
    pitfalls=[
        {"wrong": "「大模型里有大量 if-else 理解语法」", "right": "前向推理里没有语法规则分支，只有查表、矩阵乘、逐元素非线性、归一化。「理解」是训练出来的权重数值，不是写死的逻辑。", "loc": NJ("tok_emb", "block_loop", "logits_train")},
        {"wrong": "「Embedding 是某种压缩算法」", "right": "就是一张可学习的查找表（50304 行 × 768 列的 float 数组），按行号取行。等价于 one-hot 向量乘矩阵，但实现上直接索引，O(1)。", "loc": N("wte")},
        {"wrong": "「768 维里每一维都有明确含义（第 3 维=词性）」", "right": "单维通常无可解释含义，语义分布在整体方向上。可解释性是研究方向，不是结构保证（推断）。", "loc": N("wte")},
    ],
))

# ---------------------------------------------------------------- M2 主流程
modules.append(dict(
    id="m2", tag="MAIN FLOW", title="主流程：一个 token 的 10 步线代之旅（本课最重要）",
    lead="跟着一个具体的词走一遍。输入句子 \"Your journey starts with one step\"（ch03 的原例），追踪第 2 个词 \"journey\"：它怎么从 3 个数字变成「该关注谁」的权重，再变成带上下文的新向量，最后（在 nanoGPT 里）变成 50304 项打分。每一步标清<b>形状变化</b>和<b>用了哪块线代积木</b>。下面的动画可单步、可自动播放；「教学慢路径」走 ch03 手写版，「nanoGPT 快路径」只看工业实现的关键步。",
    analogy="journey 这个词进公司后：① 领画像（3 维小向量 [0.55, 0.87, 0.66]）；② 想搞清楚「我该参考谁」，于是拿自己的画像和每个人<b>对暗号</b>（点积：对应分量相乘再相加，越像分越高）；③ 得到 6 个分数 [0.95, 1.50, 1.48, 0.84, 0.71, 1.09]——starts 和 journey 自己分最高；④ 分数过 Softmax 变成概率 [0.14, 0.24, 0.23, ...]；⑤ 按概率把大家的画像<b>加权平均</b>，得到一份「吸收了上下文」的新画像。这就是一次注意力。真实的 GPT 把这套流程用三张可学习的配方表（W_q/W_k/W_v）升级，再叠 12 层、每层 12 个头。",
    defn="自注意力（Self-Attention）的数学定义：<code>Attention(Q,K,V) = softmax(QK^T/√d_k)·V</code>。Q（Query 查询）、K（Key 键）、V（Value 值）都是输入 X 乘不同权重矩阵的产物。QK^T 是打分矩阵（第 i 行第 j 列 = 第 i 个 query 和第 j 个 key 的点积），√d_k 是缩放因子，softmax 按行归一化，最后乘 V 做加权聚合。全程只有矩阵乘、逐元素运算和归一化——没有循环依赖，天然可并行。",
    purpose=[
        {"t": "p", "x": f"ch03 的教学阶梯共 5 级：<b>①点积打分</b>（torch.dot 手写循环对照）{C('dot_product')} → <b>②归一化</b>（先试除以总和，再换 softmax）{CJ('naive_norm', 'softmax_naive')} → <b>③可学习投影</b>（W_q/W_k/W_v 三个矩阵）{C('wq_rand')} → <b>④因果掩码</b>（不许看未来）{C('mask_neg_inf')} → <b>⑤多头</b>（拆维度并行开会）{C('mha_class')}。"},
        {"t": "ul", "x": [
            f"<b>为什么点积能当相似度</b>：a·b = |a||b|cosθ，方向越一致值越大。ch03 特意用 for 循环手写点积和 torch.dot 对照，证明它就是「对应相乘再相加」。{C('dot_product')}",
            f"<b>为什么要除以 √d_k</b>：d 维随机向量点积的方差随 d 线性增长，分数太大会把 softmax 推进饱和区（梯度≈0）。除以 √d_k 把方差拉回 1。ch03 用 d_k**0.5，nanoGPT 用 math.sqrt(k.size(-1))——都是<b>每头维度</b>不是总维度。{C('scale_sqrt')} · {N('qk_score')}",
            f"<b>为什么掩码用 -inf</b>：softmax 里 e^(-∞) = 0，未来位置权重精确为 0，且不用改归一化逻辑。nanoGPT 用下三角 buffer + masked_fill。{C('mask_neg_inf')} · {NJ('mask_buffer', 'mask_fill')}",
            f"<b>数值全部可复算</b>：本页动画里的点积/softmax 数值由 scan.py 从 ch03 的 inputs 张量纯 Python 复算（见 12 节），与 notebook 输出一致到 4 位小数。",
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 对缩放点积注意力的注释原话：<code>\"causal self-attention; Self-attend: (B, nh, T, hs) x (B, nh, hs, T) -> (B, nh, T, T)\"</code>——一行注释把两次矩阵乘的形状写全了。{L('nanoGPT', 'model.py', 61, 'Self-attend')}"},
        {"t": "note", "kind": "src", "x": f"教学版 v1 的完整前向就 5 行：三次投影 → QK^T → 缩放 softmax → 乘 V。{C('sa_v1_class')} · {C('sa_v1_ctx')}"},
    ],
    files=[
        {"loc": C("dot_product"), "what": "点积打分：torch.dot(x_i, query)，注意力的原子操作"},
        {"loc": C("scores_row"), "what": "行向量版：query_2 @ keys.T 一次算出对所有 key 的分数"},
        {"loc": C("scale_sqrt"), "what": "缩放 softmax：attn_scores_2 / d_k**0.5"},
        {"loc": C("sa_v1_ctx"), "what": "加权聚合：context_vec = attn_weights @ values"},
        {"loc": N("qk_score"), "what": "nanoGPT 打分：(q @ k.transpose) * 1/√hs"},
        {"loc": N("av_agg"), "what": "nanoGPT 聚合：y = att @ v"},
    ],
    params=[
        {"name": "d_k (head_dim)", "default": "64 (=768/12)", "note": "缩放因子 √64=8。用总维度 768 缩放是常见错误", "loc": N("qk_score")},
        {"name": "softmax dim", "default": "-1", "note": "按最后一维（key 维）归一化：每个 query 的权重和为 1", "loc": N("softmax")},
        {"name": "mask 填充值", "default": "float('-inf')", "note": "e^-inf=0，未来位置权重精确归零", "loc": N("mask_fill")},
        {"name": "qkv_bias", "default": "False", "note": "ch03 教学版默认无偏置；nanoGPT 的 bias=True 跟 GPT-2 对齐", "loc": C("sa_v2_linear")},
    ],
    flow=[
        f"<b>输入</b>：X (6,3)，query = X[1] = [0.55, 0.87, 0.66]。{C('inputs_tensor')}",
        f"<b>打分</b>：scores = X·query → [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865]（脚本复算）。{C('dot_product')}",
        f"<b>缩放+归一</b>：÷√3 → softmax → [0.1515, 0.2070, 0.2046, 0.1421, 0.1313, 0.1635]。{C('scale_sqrt')}",
        f"<b>聚合</b>：weights @ X → 新的 3 维上下文向量（加权平均，权重和=1）。{C('sa_v1_ctx')}",
        f"<b>工业版</b>：X 先过三张配方表得 Q/K/V，再走同样四步，最后乘输出矩阵 W_o 合头。{NJ('c_attn', 'qk_score', 'av_agg', 'out_proj')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 Q/K/V 要三张不同的表？</b>「我想找什么」（Q）、「我能提供什么索引」（K）、「我实际携带什么内容」（V）是三种角色。共用一张表会迫使三者相同，表达力受限。ch03 v1 用三个独立 nn.Parameter 体现这一点。{C('wq_rand')}（动机为推断，源码体现为三个独立矩阵）"},
        {"t": "p", "x": f"<b>为什么 softmax 而不是简单除以总和？</b>ch03 先演示了除以总和的朴素归一化，再换 softmax：softmax 处处可导、放大差距（指数）、且对负分数也良定义（朴素除法遇负数会出负权重）。{CJ('naive_norm', 'softmax_naive', 'torch_softmax')}"},
        {"t": "p", "x": f"<b>为什么注意力可以并行而 RNN 不行？</b>QK^T 是一次 GEMM 算出所有位置对的分数，没有「必须先算完 t-1 才能算 t」的时序依赖。这是 Transformer 取代 RNN 的核心工程原因（推断：公认动机；源码体现为纯矩阵表达 {N('qk_score')}）。"},
    ],
    pitfalls=[
        {"wrong": "「缩放因子是 √768（总维度）」", "right": "是 √64（每头维度）。nanoGPT 写的是 k.size(-1)，即 head_dim。用错缩放等于改了 softmax 温度，注意力分布会偏尖或偏平。", "loc": N("qk_score")},
        {"wrong": "「注意力权重是模型对词重要性的固定判断」", "right": "权重是<b>每个 query 各自一套</b>、随输入动态计算的：同一句话换个查询词，权重完全不同。T 个 token 就有 T 行权重。", "loc": C("scores_row")},
        {"wrong": "「掩码是把未来位置的权重设为 0 再归一化」", "right": "实现上是打分阶段填 -inf，softmax 自然归零，一步完成。ch03 先演示了「乘 0 再重新归一化」的笨办法作对照，最终版用 -inf。", "loc": CJ("mask_neg_inf") + " · " + N("mask_fill")},
    ],
))

# ---------------------------------------------------------------- M3 向量点积
modules.append(dict(
    id="m3", tag="VECTOR & DOT", title="积木一：向量与点积——语义的尺子",
    lead="向量（vector）就是定长 float 数组；点积（dot product）就是对应相乘再相加。对 C 程序员：<code>float dot(float*a, float*b, int n){float s=0; for(int i=0;i&lt;n;i++) s+=a[i]*b[i]; return s;}</code>——注意力机制的全部「智能」，原子操作就这 8 行。ch03 特意把 torch.dot 和手写 for 循环并排放，就是要你确认这一点。",
    analogy="两个人各有 3 项性格评分（外向/严谨/亲和）。点积 = 逐项相乘再求和：两人都外向且都严谨 → 大正数；一正一负 → 抵消。所以点积天然是「相似度尺子」：方向一致分高，方向垂直分 0，方向相反分负。词向量就是把词放进这样一个「性格空间」，让语义相近的词方向相近。",
    defn="a·b = Σᵢ aᵢbᵢ = |a||b|cosθ。几何意义：b 在 a 方向上的投影长度乘 |a|。余弦相似度（cosine similarity）= a·b/(|a||b|)，去掉长度只看方向。注意力打分用的是未归一化点积（保留长度信息：「自信」的向量声音更大）。",
    purpose=[
        {"t": "p", "x": f"ch03 第 2 个代码单元：对 6 个输入向量逐个与 query 做点积，得到 6 个分数。注释原话：<code>\"dot product (transpose not necessary here since they are 1-dim vectors)\"</code>——一维向量点积不需要转置，矩阵版才需要 K^T。{C('dot_product')}"},
        {"t": "ul", "x": [
            f"<b>手写对照</b>：ch03 用 <code>res += inputs[0][idx] * query[idx]</code> 的显式循环复算 torch.dot，两者输出一致。这就是「点积没有任何魔法」的源码证据。{L('LLMs-from-scratch', 'ch03/01_main-chapter-code/ch03.ipynb', 1, 'ch03') if False else C('dot_product')}",
            f"<b>数值</b>：query=journey=[0.55,0.87,0.66]，与 starts=[0.57,0.85,0.64] 点积 = 0.55×0.57+0.87×0.85+0.66×0.64 = 1.4754，全场第二高——两个「旅程/开始」语义向量方向最接近（脚本复算）。",
            f"<b>矩阵化</b>：6 次点积 = 一次矩阵-向量乘 X @ query；所有 query 的打分 = 一次 GEMM X @ X^T。这是第 04 节的主题。{C('scores_row')}",
        ]},
        {"t": "note", "kind": "src", "x": f"ch03 的输入张量是 6×3：6 个词各 3 维。数值例足够小，可以手算验证每一个分数。{C('inputs_tensor')}"},
    ],
    files=[
        {"loc": C("inputs_tensor"), "what": "6×3 输入矩阵，词序 Your/journey/starts/with/one/step"},
        {"loc": C("dot_product"), "what": "torch.dot 打分循环"},
        {"loc": C("scores_row"), "what": "矩阵版一次算全部分数"},
    ],
    params=[
        {"name": "d_in", "default": "3", "note": "ch03 玩具例子的向量维度；真实模型是 768+", "loc": C("inputs_tensor")},
        {"name": "d_out", "default": "2", "note": "ch03 投影输出维度（W_q 是 3×2）；真实模型每头 64", "loc": C("wq_rand")},
    ],
    flow=[
        f"<b>输入</b>：两个 d 维向量 a, b。{C('inputs_tensor')}",
        f"<b>处理</b>：Σ aᵢbᵢ，d 次乘法 + d-1 次加法。{C('dot_product')}",
        "<b>输出</b>：一个标量分数。T 个 key 就得 T 个分数 → 一行打分。",
    ],
    why=[
        {"t": "p", "x": "<b>为什么不用欧氏距离？</b>点积对「方向一致且幅值大」给高分，恰好符合「语义相关且信号强」的需求；且点积是纯乘加，GPU 一条 FMA 指令搞定，距离还要开方。实现效率与语义需求恰好同构（推断：动机；源码体现为全部用点积 " + C("dot_product") + "）。"},
        {"t": "p", "x": f"<b>为什么 ch03 用 3 维？</b>能在纸上画出来、能手算。3 维点积的每一项都看得见，768 维只是同一公式的放大。{C('inputs_tensor')}"},
    ],
    pitfalls=[
        {"wrong": "「点积大 = 两个词意思相同」", "right": "点积大 = 方向相近且幅值大，可能是相关词（journey/starts）而非同义词。且未归一化点积受向量长度影响，「自信」的向量天然分高。", "loc": C("dot_product")},
        {"wrong": "「一维向量点积也要转置」", "right": "1-D 张量 torch.dot 直接算；只有 2-D 矩阵乘法才需要 K^T 对齐内维。ch03 注释专门强调了这一点。", "loc": C("dot_product")},
    ],
    labs=[{"id": "dot", "title": "点积实验室：拖动向量看相似度", "sub": "两个 2D 向量，实时显示点积、夹角、余弦相似度。方向垂直时点积=0，反向时为负。"}],
))

# ---------------------------------------------------------------- M4 矩阵乘
modules.append(dict(
    id="m4", tag="GEMM", title="积木二：矩阵乘法——批量点积，模型的计算主体",
    lead="矩阵乘法（matrix multiplication，深度学习里叫 GEMM, General Matrix Multiply）= 结果矩阵的每个元素是一次点积：C[i][j] = A 的第 i 行 · B 的第 j 列。对 C 程序员就是三重循环。模型里每个 nn.Linear 都是一次 GEMM：nanoGPT 一层楼里 c_attn（768→2304）、c_proj（768→768）、MLP 两个（768→3072、3072→768）全是它。理解了「行点积列」，就理解了模型 90% 的计算。",
    analogy="矩阵乘是<b>批量配方加工</b>：A 的每一行是一份原料（一个 token 的画像），B 的每一列是一张配方（一个新特征的计算方式）。C[i][j] = 第 i 份原料按第 j 张配方加权求和。一次 GEMM = 所有原料 × 所有配方，全部算完。GPU 之所以快，是因为它把这张「原料×配方」大表切成小块，塞进片上高速缓存并行算——这就是 Tensor Core 干的事（推断：硬件动机；nanoGPT 源码只体现为 nn.Linear 调用）。",
    defn="A ∈ R^{m×k}, B ∈ R^{k×n} → C = AB ∈ R^{m×n}，C[i][j] = Σₜ A[i][t]·B[t][j]。内维 k 必须相等（形状对账的根据），计算量 2mnk FLOPs。nn.Linear(in, out) 存的是 W ∈ R^{out×in}，前向算 y = xW^T（+b），所以 x (B,T,in) → y (B,T,out)。转置只是存储约定，数学同一件事。",
    purpose=[
        {"t": "p", "x": f"ch03 的三次投影就是三次 GEMM：<code>keys = inputs @ W_key</code> (6,3)@(3,2)→(6,2)。@ 运算符（Python 3.5+ 的 matmul）底层调 BLAS 的 GEMM。{C('keys_batch')}"},
        {"t": "ul", "x": [
            f"<b>融合投影</b>：nanoGPT 把 W_q/W_k/W_v 拼成一张 768×2304 大表，一次 GEMM 算完再 split 三份——3 次小 GEMM 变 1 次大 GEMM，GPU 利用率更高。{NJ('c_attn', 'qkv_split')}",
            f"<b>打分也是 GEMM</b>：q @ k.transpose(-2,-1)，(B,12,T,64)@(B,12,64,T)→(B,12,T,T)。批量维 B×12 广播，每个头独立做自己的 T×T 打分表。{N('qk_score')}",
            f"<b>聚合还是 GEMM</b>：att @ v，(B,12,T,T)@(B,12,T,64)→(B,12,T,64)。权重矩阵乘值矩阵 = 每行输出是 V 各行的加权平均。{N('av_agg')}",
            f"<b>MLP 是两次 GEMM 夹一个非线性</b>：768→3072（升维 4 倍）→ GELU → 3072→768（降回）。没有中间的 GELU，两次 GEMM 可以合并成一次——非线性是「深度」有意义的原因。{NJ('mlp_fc', 'mlp_gelu', 'mlp_proj')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 对聚合形状的原话：<code>\"y = att @ v # (B, nh, T, T) x (B, nh, T, hs) -> (B, nh, T, hs)\"</code>。{L('nanoGPT', 'model.py', 71, 'att @ v')}"},
        {"t": "note", "kind": "infer", "x": "「大 GEMM 比小 GEMM 快」的机制（tile 利用率、kernel 启动开销摊薄）是 GPU 体系结构常识，nanoGPT 源码未写性能注释，未在源码中确认具体加速比。"},
    ],
    files=[
        {"loc": C("keys_batch"), "what": "教学版批量投影：inputs @ W_key"},
        {"loc": N("c_attn"), "what": "工业版融合投影：768→3*768"},
        {"loc": N("qkv_split"), "what": "split 三份：零拷贝切视图"},
        {"loc": N("mlp_fc"), "what": "MLP 升维 GEMM"},
        {"loc": N("lm_head"), "what": "输出头 GEMM：768→50304"},
    ],
    params=[
        {"name": "c_attn 形状", "default": "768→2304", "note": "3*n_embd：Q/K/V 一张表。参数量 768×2304≈177 万/层", "loc": N("c_attn")},
        {"name": "MLP 升维倍数", "default": "4", "note": "4*n_embd=3072，Transformer 惯例。源码写死 4", "loc": N("mlp_fc")},
        {"name": "lm_head bias", "default": "False", "note": "输出头无偏置（GPT-2 约定），与 c_attn 的 bias=True 不同——易误解点", "loc": N("lm_head")},
    ],
    flow=[
        f"<b>输入</b>：x (B,T,768)，W (768,2304)。{N('c_attn')}",
        "<b>处理</b>：把 (B,T) 摊平成 BT 行，每行与 W 的 2304 列各做一次 768 维点积。",
        f"<b>输出</b>：(B,T,2304)，split 成三个 (B,T,768)。{N('qkv_split')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么升维 4 倍再降回？</b>MLP 的角色是「每个 token 独立深加工」：先把 768 维特征展开到 3072 维过完备空间做非线性组合，再压回 768。4 倍是原论文定下并被 GPT-2 沿用的惯例（源码写死 4，{N('mlp_fc')}；动机为推断）。"},
        {"t": "p", "x": f"<b>为什么 weight tying（输出头与词表共享）？</b>W_e 的行是「词的画像」，lm_head 的列是「候选词的匹配模板」——语义上本就是同一张表的两面。共享省 50304×768≈3860 万参数（124M 模型的 31%）。{N('weight_tying')}"},
    ],
    pitfalls=[
        {"wrong": "「nn.Linear(768, 2304) 的权重是 768×2304」", "right": "PyTorch 存的是 (2304, 768)，前向算 x @ W.T。读 checkpoint 时形状「反的」不是 bug。nanoGPT 加载 GPT-2 官方权重时还专门转置 Conv1D 的存储。", "loc": N("c_attn")},
        {"wrong": "「矩阵乘法满足交换律」", "right": "AB ≠ BA，甚至形状都不一定允许。QK^T 是 T×T 打分表，K^TQ 是完全不同的东西。顺序错了语义就错了。", "loc": N("qk_score")},
        {"wrong": "「split 会复制三份数据」", "right": "torch.split 返回视图（view），零拷贝。真正的数据只有一份 (B,T,2304)。", "loc": N("qkv_split")},
    ],
    labs=[{"id": "matmul", "title": "GEMM 实验室：点一个格子看一次点积", "sub": "A (3×4) × B (4×3)。点击结果矩阵任意格子，高亮对应的行与列，逐步展示 4 次乘加。"}],
))

# ---------------------------------------------------------------- M5 Embedding
modules.append(dict(
    id="m5", tag="EMBEDDING", title="积木三：Embedding——查表就是 one-hot 乘矩阵",
    lead="Embedding（嵌入）听起来玄乎，实现就是<b>按行号取行</b>：wte 是一张 50304×768 的 float 表，token id=464 就取第 464 行。数学上它等价于「one-hot 行向量 × 矩阵」：一个 50304 维向量只有第 464 位是 1，乘 W_e 后恰好挑出第 464 行。实现上没人真做这次乘法（50304 次乘加 vs 一次 memcpy），但理解这个等价关系，你就明白为什么输出头能和词表共享权重——它们本来就是同一张表的两种用法。",
    analogy="档案柜有 50304 个抽屉，每个抽屉放一份 768 项的性格档案。客户报编号 464，前台直接拉开第 464 个抽屉——O(1)。one-hot 乘矩阵的说法相当于「把 50304 个抽屉都过一遍秤，只有 464 号秤上有东西」——结果一样，笨 50304 倍。位置嵌入 wpe 是另一个小柜子（1024 个抽屉），按「你是第几个词」取档案，两份档案<b>逐项相加</b>合成最终画像。",
    defn="nn.Embedding(V, d) 维护 W ∈ R^{V×d}。前向：y[i] = W[idx[i]]。等价于 onehot(idx) @ W。nanoGPT：wte (50304,768) 词表 + wpe (1024,768) 位置表，x = drop(wte(idx) + wpe(pos))。位置表只有 1024 行 → 上下文超过 1024 就没有位置档案可查，这是 nanoGPT 无法外推更长上下文的结构原因。",
    purpose=[
        {"t": "p", "x": f"nanoGPT 的两张表在 ModuleDict 里并排定义，前向里相加。注意 pos 是 arange(0, T)——位置编号就是数组下标。{NJ('wte', 'wpe', 'tok_emb', 'pos_emb', 'emb_add')}"},
        {"t": "ul", "x": [
            f"<b>参数量大头</b>：wte 50304×768 ≈ 3860 万，占 124M 模型 31%。weight tying 让 lm_head 免费复用这张表。{NJ('wte', 'weight_tying')}",
            f"<b>为什么相加不拼接</b>：相加保持 768 维，后续所有矩阵形状不变；拼接会变 1536 维，全楼参数翻倍。{N('emb_add')}",
            f"<b>训练时表怎么学</b>：Embedding 的梯度只落在被取过的行上（稀疏更新），没出现的词这一轮不更新（推断：PyTorch 语义，nanoGPT 源码未显式体现）。",
        ]},
        {"t": "note", "kind": "comment", "x": f"weight tying 行的注释直接给了参考链接：<code>\"# https://paperswithcode.com/method/weight-tying\"</code>。{L('nanoGPT', 'model.py', 138, 'weight-tying')}"},
        {"t": "note", "kind": "comment", "x": f"vocab_size 补齐的注释原话：<code>\"GPT-2 vocab_size of 50257, padded up to nearest multiple of 64 for efficiency\"</code>——补 47 行空抽屉换 GEMM 对齐效率。{L('nanoGPT', 'model.py', 111, 'padded up to nearest multiple of 64')}"},
    ],
    files=[
        {"loc": N("wte"), "what": "词嵌入表定义 (50304, 768)"},
        {"loc": N("wpe"), "what": "位置嵌入表定义 (1024, 768)"},
        {"loc": N("emb_add"), "what": "前向：相加 + dropout"},
        {"loc": N("weight_tying"), "what": "共享：wte.weight = lm_head.weight"},
        {"loc": N("lm_head"), "what": "输出头：同一张表的转置用法"},
    ],
    params=[
        {"name": "vocab_size", "default": GC("vocab_size")["default"], "note": "50257→50304 补齐 64 倍数，注释明说是 for efficiency", "loc": f"model.py:{GC('vocab_size')['line']}"},
        {"name": "block_size", "default": GC("block_size")["default"], "note": "位置表行数=1024，上下文硬上限", "loc": f"model.py:{GC('block_size')['line']}"},
        {"name": "dropout", "default": GC("dropout")["default"], "note": "嵌入后 dropout，默认 0.0（预训练惯例），微调常开 0.1", "loc": f"model.py:{GC('dropout')['line']}"},
    ],
    flow=[
        f"<b>输入</b>：idx (B,T) 整数。{N('tok_emb')}",
        f"<b>查表</b>：wte[idx] → (B,T,768)；wpe[0..T-1] → (T,768)。{NJ('tok_emb', 'pos_emb')}",
        f"<b>合成</b>：广播相加 + dropout → x (B,T,768)。{N('emb_add')}",
        f"<b>出口复用</b>：同一张 W_e 转置后当 lm_head：768 维向量与每行点积 = 与每个词画像的相似度打分。{NJ('weight_tying', 'lm_head')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么位置信息必须显式注入？</b>注意力打分 QK^T 对 token 顺序是「置换等变」的——打乱输入顺序，输出只是同样打乱，模型分不清「猫追狗」和「狗追猫」。位置嵌入打破这个对称性（推断：数学动机；源码体现为 wpe 相加 {N('emb_add')}）。"},
        {"t": "p", "x": f"<b>为什么是可学习表而不是正弦函数？</b>GPT-2 选择了可学习位置表（原 Transformer 论文用正弦）。可学习表更灵活但不可外推：第 1025 个位置没有档案。nanoGPT 忠实沿用 GPT-2 设计。{N('wpe')}"},
    ],
    pitfalls=[
        {"wrong": "「Embedding 层做了某种复杂编码运算」", "right": "前向就是数组索引 W[idx]，一次访存。复杂的是训练出来的数值，不是运算本身。", "loc": N("tok_emb")},
        {"wrong": "「位置嵌入拼接在词向量后面」", "right": "逐元素相加，维度不变 (768)。源码是 tok_emb + pos_emb。", "loc": N("emb_add")},
        {"wrong": "「lm_head 和 wte 是两张独立的表」", "right": "同一块内存。改一个另一个跟着变，checkpoint 里也只存一份。数参数量时别重复计。", "loc": N("weight_tying")},
    ],
    labs=[{"id": "embed", "title": "查表演示：输入 token id 看取行", "sub": "一张 8×4 的迷你词表。输入行号，高亮被取出的行；右侧展示等价的 one-hot 乘矩阵。"}],
))

# ---------------------------------------------------------------- M6 Softmax
modules.append(dict(
    id="m6", tag="SOFTMAX", title="积木四：Softmax——把分数变成概率",
    lead="Softmax 把任意实数向量变成「全正、和为 1」的概率分布：<code>softmax(x)ᵢ = e^{xᵢ} / Σⱼ e^{xⱼ}</code>。它是注意力的归一化器，也是输出层「打分→概率」的转换器。两个必须懂的工程细节：<b>减最大值</b>（防指数溢出，数学恒等变形）和<b>温度</b>（除以 T 控制分布尖锐度）。ch03 先手写 naive 版再换 torch 版，正好把这两个细节讲透。",
    analogy="6 个候选人的面试打分 [0.95, 1.50, 1.48, 0.84, 0.71, 1.09] 要变成「录用概率」。直接除以总和？负分会出负概率，且差距拉不开。Softmax 的做法：先给每人分数取指数（差距被放大：e^1.5 ≈ 4.48 vs e^0.7 ≈ 2.01），再除以指数总和。分数高的概率大，但人人有份——这就是「soft」的含义：不是 argmax 的硬选择，而是平滑的软分配。",
    defn="softmax(x)ᵢ = exp(xᵢ)/Σexp(xⱼ)。恒等式：softmax(x) = softmax(x - c)（同减任意常数结果不变），工程上取 c = max(x) 防溢出。温度版本 softmax(x/T)：T→0 趋近 argmax（确定），T→∞ 趋近均匀分布（随机）。交叉熵损失 = -log(正确类的 softmax 概率)，PyTorch 的 F.cross_entropy 内部融合 log_softmax + nll_loss，数值更稳。",
    purpose=[
        {"t": "p", "x": f"ch03 的三步进化：<b>naive 手写</b> <code>torch.exp(x) / torch.exp(x).sum(dim=0)</code>（没减最大值，大分数会溢出）→ <b>torch.softmax</b>（内部减最大值，数值稳定）→ 对照输出确认一致。{CJ('softmax_naive', 'torch_softmax')}"},
        {"t": "ul", "x": [
            f"<b>注意力里的 softmax</b>：按行（dim=-1）归一化打分矩阵，每个 query 得到一套和为 1 的权重。{N('softmax')}",
            f"<b>掩码与 softmax 的配合</b>：-inf 位置 e^(-∞)=0，精确归零且不污染其他位置的概率。{N('mask_fill')}",
            f"<b>训练里的 softmax</b>：logits 不显式过 softmax，直接进 F.cross_entropy——它内部做 log_softmax，避免先算概率再取 log 的精度损失。{N('cross_entropy')}",
            f"<b>缩放即温度</b>：QK^T/√d_k 本质是给 softmax 设温度 T=√d_k。d_k 越大分数方差越大，需要更大的 T 压平。{C('scale_sqrt')} · {N('qk_score')}",
        ]},
        {"t": "note", "kind": "src", "x": f"数值对照（脚本复算）：分数 [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865] → 朴素归一化 [0.1455, 0.2278, ...] vs softmax [0.1385, 0.2379, ...]。softmax 把最高分从 22.8% 提到 23.8%——指数放大差距。{C('naive_norm')} · {C('torch_softmax')}"},
    ],
    files=[
        {"loc": C("softmax_naive"), "what": "naive 版：exp/sum，教学用，无减最大值"},
        {"loc": C("torch_softmax"), "what": "torch 版：数值稳定的工业实现"},
        {"loc": N("softmax"), "what": "注意力权重归一化 dim=-1"},
        {"loc": N("cross_entropy"), "what": "训练损失：内含 log_softmax"},
    ],
    params=[
        {"name": "dim", "default": "-1", "note": "归一化轴。注意力按 key 维；分类按类别维。轴错了概率和不为 1", "loc": N("softmax")},
        {"name": "缩放 √d_k", "default": "√64=8", "note": "softmax 温度。nanoGPT 用每头维度", "loc": N("qk_score")},
        {"name": "ignore_index", "default": "-1", "note": "cross_entropy 跳过标签 -1 的位置（padding 不计损失）", "loc": N("cross_entropy")},
    ],
    flow=[
        "<b>输入</b>：一排实数分数（可正可负可很大）。",
        "<b>处理</b>：减最大值 → 取指数 → 除以总和。三步都是逐元素或归约，O(n)。",
        "<b>输出</b>：全正、和为 1 的概率。注意力里每行一套；输出层每位置一套 50304 维。",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么用指数而不是平方/绝对值？</b>指数处处可导且导数形式优雅（softmax 的雅可比是 diag(p)-pp^T），反向传播便宜；且指数把加性分数差变成乘性概率比，符合「分数差 1 = 概率比 e 倍」的直觉（推断：数学动机；ch03 用 exp 实现 {C('softmax_naive')}）。"},
        {"t": "p", "x": "<b>为什么减最大值不改变结果？</b>分子分母同乘 e^{-c}，约掉。这是恒等变形不是近似——naive 版和稳定版输出完全一致（ch03 专门对照验证）。"},
    ],
    pitfalls=[
        {"wrong": "「softmax 就是除以总和」", "right": "先取指数再除。除以总和是线性归一化，遇负分数出负权重，且不放差距。ch03 把两者并排对照正是为了纠这个误区。", "loc": CJ("naive_norm", "softmax_naive")},
        {"wrong": "「naive softmax 可以直接用于生产」", "right": "分数一大 exp 就溢出（float32 上 exp(89) 即 inf）。必须减最大值。torch.softmax 内部已做。", "loc": C("softmax_naive")},
        {"wrong": "「训练时 logits 要先过 softmax 再算 loss」", "right": "F.cross_entropy 吃原始 logits，内部融合 log_softmax。先 softmax 再 log 会损失精度，多此一举。", "loc": N("cross_entropy")},
    ],
    labs=[{"id": "softmax", "title": "Softmax 实验室：温度与溢出", "sub": "拖动温度滑块看分布变尖/变平；点「放大分数」看 naive 版溢出而稳定版正常。"}],
))

# ---------------------------------------------------------------- M7 形状代数
modules.append(dict(
    id="m7", tag="SHAPE ALGEBRA", title="积木五：形状代数——维度对账，debug 的第一工具",
    lead="读 Transformer 源码 80% 的困惑是「这个张量现在什么形状」。掌握三条规则就能对账一切：<b>①矩阵乘内维相等</b> (m,k)@(k,n)→(m,n)；<b>②reshape/view 元素总数不变</b>；<b>③广播从右对齐</b>。nanoGPT 注意力里那串 view/transpose/contiguous 不是玄学，每一步都能用这三条推出必然性。本节把 (B,T,768) 到 (B,12,T,64) 再回来的全程形状写成一张对账表。",
    analogy="形状对账像<b>集装箱物流</b>：货物总量（元素数）永远不变，变的只是装箱方式。768 件货可以装 1 个大箱（768），也可以装 12 个小箱各 64 件（12×64）。view 是「重新贴标签不动货」，transpose 是「换传送带方向」，contiguous 是「货真的搬一次仓库让内存连续」。对账时只问两句：总件数变了吗？内维接得上吗？",
    defn="view/reshape：改形状不改数据，元素总数守恒。transpose(i,j)：交换两个轴，逻辑形状变、内存布局变「步长」；后续 view 要求内存连续时须 .contiguous() 真拷贝。广播（broadcasting）：形状从右往左对齐，维 1 可拉伸。(T,768) + (B,T,768) 合法：位置表广播到每个 batch。",
    purpose=[
        {"t": "p", "x": f"nanoGPT 拆头四步的形状推导：<code>(B,T,2304)</code> split→ 三个 <code>(B,T,768)</code> → view <code>(B,T,12,64)</code>（768=12×64，总数不变）→ transpose(1,2) <code>(B,12,T,64)</code>（把「头」提到批量维，让 12 个头并行做矩阵乘）。{NJ('qkv_split', 'head_reshape_q', 'head_reshape_k', 'head_reshape_v')}"},
        {"t": "tbl", "head": ["步骤", "形状", "规则依据", "源码"], "rows": [
            ["输入 x", "(B, T, 768)", "—", N("tok_emb")],
            ["c_attn", "(B, T, 2304)", "GEMM 内维 768", N("c_attn")],
            ["split×3", "(B, T, 768) ×3", "2304=3×768，视图", N("qkv_split")],
            ["view", "(B, T, 12, 64)", "768=12×64 总数守恒", N("head_reshape_q")],
            ["transpose(1,2)", "(B, 12, T, 64)", "头进批量维", N("head_reshape_q")],
            ["q@k^T", "(B, 12, T, T)", "内维 64 相等", N("qk_score")],
            ["att@v", "(B, 12, T, 64)", "内维 T 相等", N("av_agg")],
            ["transpose+contiguous+view", "(B, T, 768)", "12×64=768 拼回", N("head_merge")],
            ["c_proj", "(B, T, 768)", "方阵 GEMM", N("out_proj")],
        ]},
        {"t": "note", "kind": "comment", "x": f"合头行的注释原话：<code>\"re-assemble all head outputs side by side\"</code>——12 个头的 64 维输出并排拼回 768。{L('nanoGPT', 'model.py', 72, 're-assemble')}"},
        {"t": "note", "kind": "src", "x": f"为什么 transpose 后必须 contiguous？transpose 只改步长不改内存，view 要求连续内存，所以中间插一次真拷贝。这是 PyTorch 语义（源码体现为 .contiguous() 调用 {N('head_merge')}；机制解释为推断）。"},
    ],
    files=[
        {"loc": N("qkv_split"), "what": "split：2304 切三份视图"},
        {"loc": N("head_reshape_q"), "what": "view+transpose：拆头并提头到批量维"},
        {"loc": N("head_merge"), "what": "transpose+contiguous+view：合头"},
        {"loc": N("assert_heads"), "what": "整除断言：n_embd % n_head == 0"},
        {"loc": C("mha_head_dim"), "what": "ch03 版 head_dim = d_out // num_heads"},
    ],
    params=[
        {"name": "n_embd % n_head", "default": "必须==0", "note": "768/12=64。不整除直接 assert 崩溃，这是形状代数的硬约束", "loc": N("assert_heads")},
        {"name": "head_dim", "default": "64", "note": "每头维度=768/12。缩放因子、QK^T 内维都是它", "loc": N("qk_score")},
    ],
    flow=[
        f"<b>拆</b>：768 → (12,64) → 提头 → (B,12,T,64)。{N('head_reshape_q')}",
        f"<b>算</b>：每个头独立 T×T 打分 + T×64 聚合。{NJ('qk_score', 'av_agg')}",
        f"<b>合</b>：(B,12,T,64) → (B,T,12,64) → 连续化 → (B,T,768)。{N('head_merge')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么把头提到批量维？</b>PyTorch 的批量矩阵乘对前面的维度广播：(B,12,T,64)@(B,12,64,T) 让 B×12 个矩阵乘一次发射。头若是独立模块就要 12 次调用。多头=reshape 的全部秘密就在这一步。{N('head_reshape_q')}"},
        {"t": "p", "x": f"<b>为什么 ch03 先写 Wrapper 再写 view 版？</b>MultiHeadAttentionWrapper 用 nn.ModuleList 堆 num_heads 个独立 CausalAttention（教学清晰但慢）；MultiHeadAttention 用 view/transpose 一次算完（工业写法）。两者数学等价，对照读最能理解「多头是 reshape」。{CJ('mha_wrapper', 'mha_class', 'mha_view')}"},
    ],
    pitfalls=[
        {"wrong": "「多头注意力有 12 套独立参数」", "right": "一套 c_attn (768→2304)。12 个头是同一份数据的不同视角，参数不随头数翻倍（每头维度随之变小）。", "loc": NJ("c_attn", "head_reshape_q")},
        {"wrong": "「view 和 transpose 都会拷贝数据」", "right": "都只改元数据（形状/步长），零拷贝。只有 contiguous 在内存不连续时才真拷贝。", "loc": N("head_merge")},
        {"wrong": "「(T,768) 加 (B,T,768) 会报错」", "right": "广播合法：从右对齐，768=768、T=T、缺的 B 维拉伸。位置嵌入正是这样加到每个 batch 的。", "loc": N("emb_add")},
    ],
    labs=[{"id": "shape", "title": "形状对账器：逐步看张量变形", "sub": "选择 B/T/n_head，动画展示拆头→打分→合头每一步的形状与元素总数守恒。"}],
))

# ---------------------------------------------------------------- M8 对照
modules.append(dict(
    id="m8", tag="TEXTBOOK → INDUSTRY", title="从教学版到 nanoGPT：同一套数学的两种写法",
    lead="ch03 和 nanoGPT 的注意力数学完全相同，工程写法差在四处：<b>投影融合</b>（3 个 Linear → 1 个大 Linear）、<b>拆头方式</b>（ModuleList 循环 → view/transpose）、<b>掩码实现</b>（triu 上三角填 -inf → tril 下三角 buffer）、<b>快路径</b>（无 → SDPA/flash）。逐条对照后你会发现：工业代码不是「更难的数学」，是「同样的数学排得更贴合硬件」。",
    analogy="教学版像<b>手工小作坊</b>：每道工序一个工人，看得见每一步；工业版像<b>流水线工厂</b>：工序合并（融合投影）、工位重排（拆头进批量维）、质检自动化（SDPA 一个调用搞定打分+掩码+归一+聚合）。产品（数学结果）一模一样，产能（吞吐）差几倍。",
    defn="等价性命题：MultiHeadAttentionWrapper（num_heads 个独立单头）与 MultiHeadAttention（view 拆头）在相同权重下输出一致（ch03 用同一组权重对照验证）。nanoGPT 的 flash 路径（F.scaled_dot_product_attention, is_causal=True）与手动路径（q@k^T→mask→softmax→@v）数学等价，前者融合 kernel 不落盘 T×T 中间矩阵。",
    purpose=[
        {"t": "tbl", "head": ["差异点", "ch03 教学版", "nanoGPT 工业版", "为什么"], "rows": [
            ["QKV 投影", "3 个 nn.Linear 分别调 " + C("sa_v2_linear"), "1 个 c_attn 768→2304 再 split " + N("c_attn"), "1 次大 GEMM 替代 3 次小 GEMM"],
            ["多头", "ModuleList 循环 " + C("mha_wrapper"), "view+transpose " + N("head_reshape_q"), "批量矩阵乘一次发射"],
            ["掩码", "triu 上三角 + masked_fill_ " + C("causal_triu"), "tril 下三角 buffer + masked_fill " + N("mask_buffer"), "等价：一个标「要遮的」一个标「可看的」"],
            ["快路径", "无", "SDPA is_causal=True " + N("sdpa"), "融合 kernel，省 T×T 显存"],
            ["输出投影", "out_proj Linear(d_out,d_out) " + C("mha_out_proj"), "c_proj + resid_dropout " + N("out_proj"), "nanoGPT 多一个残差 dropout"],
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 检测 flash 支持的注释原话：<code>\"flash attention make GPU go brrrrr but support is only in PyTorch >= 2.0\"</code>。{L('nanoGPT', 'model.py', 44, 'go brrrrr')}"},
        {"t": "note", "kind": "src", "x": f"ch03 的 CausalAttention 用 in-place masked_fill_（注释：\"New, _ ops are in-place\"），nanoGPT 用非 in-place 版——in-place 省显存但对 autograd 有约束。{C('causal_masked_fill')} · {N('mask_fill')}"},
        {"t": "note", "kind": "infer", "x": "「SDPA 融合 kernel 省 T×T 显存」的机制详见姊妹课《Attention 不过是三次矩阵乘法》的 flash-attention 源码拆解；nanoGPT 本身只调用 SDPA，不含 kernel 实现，未在 nanoGPT 源码中确认 kernel 细节。"},
    ],
    files=[
        {"loc": C("mha_wrapper"), "what": "教学版多头：ModuleList 堆叠"},
        {"loc": C("mha_class"), "what": "教学版进阶：view 拆头（与 nanoGPT 同构）"},
        {"loc": N("flash_detect"), "what": "nanoGPT flash 能力检测"},
        {"loc": N("sdpa"), "what": "快路径：一个调用完成注意力"},
        {"loc": N("qk_score"), "what": "慢路径：手写四步"},
    ],
    params=[
        {"name": "self.flash", "default": "hasattr(F,'scaled_dot_product_attention')", "note": "PyTorch≥2.0 自动走快路径，无需配置", "loc": N("flash_detect")},
        {"name": "is_causal", "default": "True", "note": "SDPA 的因果开关，等价手动掩码", "loc": N("sdpa")},
        {"name": "qkv_bias (ch03)", "default": "False", "note": "教学版默认无偏置，与 nanoGPT bias=True 不同", "loc": C("sa_v2_linear")},
    ],
    flow=[
        f"<b>同</b>：X → Q/K/V → QK^T/√d → 掩码 → softmax → @V → W_o。{C('mha_scores')} · {N('qk_score')}",
        f"<b>异</b>：投影次数、拆头方式、掩码方向、kernel 融合。{NJ('c_attn', 'head_reshape_q', 'mask_buffer', 'sdpa')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 nanoGPT 保留手动慢路径？</b>PyTorch<2.0 没有 SDPA；且手动路径可读、可调试、可魔改（教学价值）。hasattr 检测让同一份代码新旧环境都能跑。{N('flash_detect')}"},
        {"t": "p", "x": f"<b>为什么 ch03 的掩码是 triu 而 nanoGPT 是 tril？</b>triu(diagonal=1) 标出「未来位置」填 -inf；tril 标出「可见位置」，==0 处填 -inf。互补关系，结果相同。读源码时先问「这个 mask 的 1 代表遮还是放」。{C('causal_triu')} · {NJ('mask_buffer', 'mask_fill')}"},
    ],
    pitfalls=[
        {"wrong": "「flash 路径和手动路径结果不同」", "right": "数学等价（浮点误差级别差异）。flash 改的是计算顺序和显存布局，不是公式。", "loc": NJ("sdpa", "qk_score")},
        {"wrong": "「triu 和 tril 掩码有一个是错的」", "right": "语义相反但用法配套：triu 的 1 处遮，tril 的 0 处遮。都对。", "loc": C("causal_triu") + " · " + N("mask_fill")},
    ],
))

# ---------------------------------------------------------------- M9 动手
modules.append(dict(
    id="m9", tag="HANDS-ON", title="动手验证与调试：三条命令建立肌肉记忆",
    lead="不改源码也能验证本课所有结论：跑 ch03 notebook 看中间数值、用 nanoGPT 的 config 打印形状、用 torch 手写 8 行点积对照。本节给出最小验证清单和常见报错的形状诊断法。",
    analogy="学游泳不能只看流体力学。线代也一样：print 一次 shape、手算一次 3 维点积、拖一次本页的温度滑块，比读十遍公式记得牢。",
    defn="调试三板斧：①print(x.shape) 在每个算子后；②用极小输入（B=1,T=2,d=4）手算对照；③形状报错先找内维（mat1 and mat2 shapes cannot be multiplied → 一定是 GEMM 内维不等）。",
    purpose=[
        {"t": "ul", "x": [
            f"<b>验证点积</b>：运行 ch03 cell#2-3，确认手写循环与 torch.dot 输出一致（都是 0.9544 开头的 6 个分数）。{C('dot_product')}",
            f"<b>验证 softmax</b>：cell#5-6 对照 naive 与 torch 版；再把分数 ×100 看 naive 溢出（inf/nan）而 torch 版正常。{CJ('softmax_naive', 'torch_softmax')}",
            f"<b>验证多头等价</b>：ch03 cell#34-35 用同一组权重对照 Wrapper 与 view 版输出。{CJ('mha_wrapper', 'mha_class')}",
            f"<b>验证形状</b>：nanoGPT 里给 model.py 的 forward 每行后加 print(x.shape)，跑一条 2 token 的输入，对照 07 节对账表。{N('tok_emb')}",
        ]},
        {"t": "note", "kind": "warn", "x": "ch03 的随机权重依赖 torch.manual_seed(123)，不同 torch 版本 RNG 可能不同——数值例以点积/softmax（不依赖随机数）为准，投影后的数值以你本机输出为准。"},
    ],
    files=[
        {"loc": C("inputs_tensor"), "what": "数值例起点：6×3 输入"},
        {"loc": C("sa_v1_class"), "what": "26 行完整注意力，适合逐行 print"},
        {"loc": N("assert_heads"), "what": "整除断言：改 n_head 不整除立刻崩，体验形状约束"},
    ],
    params=[
        {"name": "torch.manual_seed", "default": "123", "note": "ch03 固定种子保证可复现；换种子权重变但形状不变", "loc": C("wq_rand")},
    ],
    flow=[
        "<b>输入</b>：极小张量 (1,2,4)。",
        "<b>处理</b>：逐算子 print shape + 手算对照。",
        "<b>输出</b>：形状对账表内化，报错能定位到内维。",
    ],
    why=[
        {"t": "p", "x": "<b>为什么用极小输入调试？</b>3 维点积能手算，768 维不能。把 d 缩到 3-4，所有中间值都可验证，bug 无处藏身。ch03 整章就是这个方法论。"},
    ],
    pitfalls=[
        {"wrong": "「形状报错是 PyTorch 的 bug」", "right": "mat1 and mat2 shapes cannot be multiplied (a×b and c×d) 永远意味着 b≠c。找到那次 GEMM，检查上游 reshape/transpose。", "loc": N("qk_score")},
    ],
))

# ---------------------------------------------------------------- steps
steps = []
def step(n, phase, actor, title, io, why, loc, fast=False, fastNote=None):
    d = dict(n=n, phase=phase, actor=actor, title=title, io=io, why=why, loc=loc, fast=fast)
    if fastNote: d["fastNote"] = fastNote
    steps.append(d)

step(1, "查表", "wte / wpe", "整数 id 变向量：两张表各取一行再相加",
     "idx (B,T) → wte[idx] (B,T,768) + wpe[pos] (T,768) → x (B,T,768)",
     "词表给「这个词是谁」，位置表给「它在第几位」。相加不拼接，维度不变。教学版 ch03 直接用现成的 6×3 小矩阵，跳过查表。",
     NJ("tok_emb", "pos_emb", "emb_add") + " · " + C("inputs_tensor"), True,
     "快路径要点：Embedding 是 O(1) 取行，不是运算瓶颈；瓶颈在后面的 GEMM。")
step(2, "投影", "c_attn", "一次大 GEMM 算出 Q/K/V",
     "x (B,T,768) @ W (768,2304) → (B,T,2304) → split 三份 (B,T,768)",
     "教学版是三个小 Linear 分别调；工业版拼成一张表一次算完。Q=我想找什么，K=我的索引，V=我的内容。",
     N("c_attn") + " · " + N("qkv_split") + " · " + C("sa_v2_linear"), True,
     "1 次 768×2304 GEMM 替代 3 次 768×768：kernel 启动开销摊薄，tile 利用率更高。")
step(3, "拆头", "view+transpose", "768 维切成 12 个头，头进批量维",
     "(B,T,768) → view (B,T,12,64) → transpose (B,12,T,64)",
     "元素总数不变（768=12×64），只是换视角。头提到批量维后，12 个头的矩阵乘一次发射。多头不是 12 套参数。",
     NJ("head_reshape_q", "head_reshape_k", "head_reshape_v") + " · " + C("mha_view"), True)
step(4, "打分", "q @ k^T", "第一次矩阵乘：T×T 相似度表",
     "(B,12,T,64) @ (B,12,64,T) → (B,12,T,T)，同时 × 1/√64",
     "att[i][j] = 第 i 个 query 与第 j 个 key 的点积。缩放 √64 把分数方差拉回 1，防 softmax 饱和。教学版：query_2 @ keys.T。",
     N("qk_score") + " · " + CJ("dot_product", "scores_row", "scale_sqrt"), True,
     "数值例：journey 对 6 词的原始点积 [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865]（脚本复算）。")
step(5, "掩码", "masked_fill", "未来位置填 -inf",
     "att[..., i, j>i] = -inf（下三角 buffer 的 0 处）",
     "自回归模型不许偷看未来。-inf 过 softmax 精确归零。教学版用 triu 标「要遮的」，nanoGPT 用 tril 标「可看的」，互补等价。",
     NJ("mask_buffer", "mask_fill") + " · " + CJ("mask_neg_inf", "causal_triu"), False)
step(6, "归一", "softmax", "分数变概率：每行和为 1",
     "att (B,12,T,T) → softmax(dim=-1) → 权重 (B,12,T,T)",
     "减最大值防溢出 → exp 放大差距 → 除以行和。journey 的权重 ≈ [0.15, 0.21, 0.20, 0.14, 0.13, 0.16]（缩放后，脚本复算）。",
     N("softmax") + " · " + CJ("softmax_naive", "torch_softmax"), True)
step(7, "聚合", "att @ v", "第二次矩阵乘：按权重混合 V",
     "(B,12,T,T) @ (B,12,T,64) → (B,12,T,64)",
     "每个输出行 = V 各行的加权平均，权重就是上一步的概率。这就是「吸收上下文」的全部数学。",
     N("av_agg") + " · " + C("sa_v1_ctx"), True)
step(8, "合头", "transpose+view+c_proj", "12 个头拼回 768，过一次输出投影",
     "(B,12,T,64) → (B,T,12,64) → contiguous → (B,T,768) → c_proj → (B,T,768)",
     "contiguous 真拷贝一次让内存连续，view 才能拼。c_proj 让 12 个头的信息互相混合（否则各头老死不相往来）。",
     NJ("head_merge", "out_proj") + " · " + C("mha_out_proj"), True)
step(9, "深加工", "MLP + 残差", "升维 4 倍 → GELU → 降回，残差汇入",
     "x + MLP(LN(x))：768→3072→GELU→768，形状不变",
     "注意力负责「token 之间交换信息」，MLP 负责「每个 token 独立消化」。残差 x+f(x) 是梯度高速公路。12 层重复步骤 2-9。",
     NJ("mlp_fc", "mlp_gelu", "mlp_proj", "residual_attn", "residual_mlp"), False)
step(10, "出口", "ln_f + lm_head", "768 维想法 → 50304 项打分",
     "训练：lm_head(x) 全序列 (B,T,50304) → cross_entropy；推理：只算最后位置 (B,1,50304)",
     "输出头与词表共享权重：打分 = 与每个词画像做点积。推理只算最后位置是源码里唯一的推理专用优化。",
     NJ("ln_f", "logits_train", "logits_infer", "weight_tying"), True,
     "训练/推理分叉点：targets 是否为 None。推理省掉 T-1 个位置的 50304 维 GEMM。")

# ---------------------------------------------------------------- structs
structs = []
structs.append({
    "name": "GPTConfig", "loc": f"model.py:{CLS('GPTConfig')['line']}", "kind": "dataclass",
    "note": "模型全部超参数。线代视角：n_embd=向量宽度，vocab_size=词表行数，block_size=位置表行数，n_head=拆头份数。",
    "fields": [{"name": f["name"], "type": f["type"], "line": f["line"],
                "comment": ("默认 " + str(f["default"]) if f["default"] else "") + (" · " + f["comment"] if f["comment"] else "")}
               for f in NG["gptconfig"]],
})
for cname in ("CausalSelfAttention", "MLP", "Block", "GPT"):
    c = CLS(cname)
    members = NG["init_members"].get(cname, [])
    structs.append({
        "name": cname, "loc": f"model.py:{c['line']}", "kind": "class",
        "note": "成员即「家当」：每个 nn.Linear/Embedding 都是一张可学习矩阵。",
        "fields": [{"name": "self." + m["name"], "type": m["rhs"], "line": m["line"], "comment": m["comment"] or ""} for m in members],
    })
# ch03 类对照表
structs.append({
    "name": "ch03 教学类对照", "loc": "ch03.ipynb cell#22-35", "kind": "notebook",
    "note": "教学阶梯的 5 个类：从 26 行单头到 74 行多头。行号为 cell 内行号。",
    "fields": [
        {"name": "SelfAttention_v1", "type": "nn.Parameter ×3", "line": CH["anchors"]["sa_v1_class"]["line"], "comment": f"cell#{CH['anchors']['sa_v1_class']['cell']} · 手写三矩阵"},
        {"name": "SelfAttention_v2", "type": "nn.Linear ×3", "line": CH["anchors"]["sa_v2_class"]["line"], "comment": f"cell#{CH['anchors']['sa_v2_class']['cell']} · 换 Linear，qkv_bias=False"},
        {"name": "CausalAttention", "type": "+ mask buffer + dropout", "line": CH["anchors"]["causal_class"]["line"], "comment": f"cell#{CH['anchors']['causal_class']['cell']} · 因果掩码"},
        {"name": "MultiHeadAttentionWrapper", "type": "ModuleList 堆叠", "line": CH["anchors"]["mha_wrapper"]["line"], "comment": f"cell#{CH['anchors']['mha_wrapper']['cell']} · 多头笨办法"},
        {"name": "MultiHeadAttention", "type": "view/transpose 拆头", "line": CH["anchors"]["mha_class"]["line"], "comment": f"cell#{CH['anchors']['mha_class']['cell']} · 多头工业写法"},
    ],
})

# ---------------------------------------------------------------- params
def P(name, default, cat, note, I, Fq, T, loc, comment=None):
    d = dict(n=name, c=cat, d=str(default), x=note, I=I, F=Fq, T=T, loc=loc)
    if comment: d["comment"] = comment
    return d

params = [
    P("n_embd", GC("n_embd")["default"], "形状", "向量宽度 d。一切矩阵的内维：768=12头×64。改它=全楼矩阵重造。", 3, 2, False, f"model.py:{GC('n_embd')['line']}"),
    P("vocab_size", GC("vocab_size")["default"], "形状", "词表行数。50257 补齐 64 倍数到 50304，注释明说 for efficiency。", 3, 1, True, f"model.py:{GC('vocab_size')['line']}", GC("vocab_size")["comment"]),
    P("block_size", GC("block_size")["default"], "形状", "上下文长度 T，也是位置表行数。超过就没有位置档案。", 3, 2, True, f"model.py:{GC('block_size')['line']}"),
    P("n_head", GC("n_head")["default"], "形状", "拆头份数。必须整除 n_embd，否则 assert 崩。头数↑每头维度↓。", 3, 2, True, f"model.py:{GC('n_head')['line']}"),
    P("n_layer", GC("n_layer")["default"], "形状", "Block 层数。形状不变，深度叠加。", 3, 1, False, f"model.py:{GC('n_layer')['line']}"),
    P("dropout", GC("dropout")["default"], "正则", "嵌入后/注意力/残差三处共用。预训练 0.0，微调常 0.1。", 2, 3, False, f"model.py:{GC('dropout')['line']}"),
    P("bias", GC("bias")["default"], "易误解", "Linear/LayerNorm 的偏置开关。但 lm_head 恒 False——三处不一致是经典坑。", 2, 1, True, f"model.py:{GC('bias')['line']}", GC("bias")["comment"]),
    P("缩放 1/√d_k", "1/math.sqrt(k.size(-1))", "注意力", "softmax 温度。是每头维度 64 不是总维度 768。", 3, 1, True, N("qk_score")),
    P("softmax dim", "-1", "注意力", "按 key 维归一化。每个 query 一套和为 1 的权重。", 3, 1, True, N("softmax")),
    P("掩码填充", "float('-inf')", "注意力", "e^-inf=0。用 0 填充是错的（softmax 后仍有概率）。", 3, 1, True, N("mask_fill")),
    P("is_causal", "True", "注意力", "SDPA 快路径的因果开关，等价手动 tril 掩码。", 2, 1, False, N("sdpa")),
    P("qkv_bias (ch03)", "False", "教学对照", "ch03 教学版默认无偏置，nanoGPT bias=True。对照实验时注意。", 1, 2, True, C("sa_v2_linear")),
    P("head_dim (ch03)", "d_out // num_heads", "形状", "ch03 版每头维度。assert 整除。", 2, 1, False, C("mha_head_dim")),
    P("manual_seed", "123", "复现", "ch03 固定种子。点积/softmax 数值不依赖种子，投影后数值依赖。", 1, 3, False, C("wq_rand")),
    P("init std", "0.02", "初始化", "权重初始化正态分布标准差。c_proj 额外除 √(2·n_layer) 防残差累积方差爆炸。", 2, 1, True, NJ("init_normal", "init_scaled")),
    P("ignore_index", "-1", "损失", "cross_entropy 跳过 -1 标签（padding 不计损失）。", 1, 1, False, N("cross_entropy")),
]

criteria = [
    {"k": "影响大（I=3）", "x": "改错直接崩或结果全错：维度、缩放、归一化轴、掩码值。"},
    {"k": "常调（F=3）", "x": "日常实验会动：dropout、种子、层数/头数配比。"},
    {"k": "易误解（T）", "x": "默认值或语义与直觉相反：bias 三处不一致、√64 不是 √768、50304 不是 50257、-inf 不是 0。"},
]

# ---------------------------------------------------------------- glossary
glossary = [
    {"en": "Linear Algebra", "cn": "线性代数", "x": "研究向量、矩阵与线性变换的数学分支。大模型前向计算的母语。"},
    {"en": "Vector", "cn": "向量", "x": "定长一维数组。一个 token 的画像 = 768 维向量。"},
    {"en": "Matrix", "cn": "矩阵", "x": "二维数组。一张权重表 = 一个线性变换的配方。"},
    {"en": "Dot Product", "cn": "点积", "x": "对应相乘再相加，a·b=|a||b|cosθ。注意力的相似度尺子。"},
    {"en": "GEMM", "cn": "通用矩阵乘", "x": "General Matrix Multiply，C=AB。GPU 的核心粮食，模型 90% 计算。"},
    {"en": "Embedding", "cn": "嵌入", "x": "按行号取行的可学习查找表。等价 one-hot 乘矩阵。"},
    {"en": "One-hot", "cn": "独热编码", "x": "只有一位是 1 其余全 0 的向量。乘矩阵=挑出对应行。"},
    {"en": "Softmax", "cn": "软最大化", "x": "exp 后归一化，分数变概率。减最大值防溢出是恒等变形。"},
    {"en": "Temperature", "cn": "温度", "x": "softmax(x/T) 的 T。小→尖锐确定，大→平坦随机。√d_k 就是温度。"},
    {"en": "Query / Key / Value", "cn": "查询/键/值", "x": "注意力的三种角色：想找什么/索引是什么/内容是什么。三张投影表。"},
    {"en": "Self-Attention", "cn": "自注意力", "x": "softmax(QK^T/√d)V。序列内部互相加权交换信息。"},
    {"en": "Causal Mask", "cn": "因果掩码", "x": "不许看未来：上三角填 -inf，softmax 后精确归零。"},
    {"en": "Multi-Head", "cn": "多头", "x": "把 d 维切成 h 份各自做注意力。是 reshape 不是 h 套参数。"},
    {"en": "head_dim", "cn": "每头维度", "x": "d/h=768/12=64。缩放因子和 QK^T 内维都是它。"},
    {"en": "Broadcasting", "cn": "广播", "x": "形状从右对齐，维 1 拉伸。(T,768)+(B,T,768) 合法。"},
    {"en": "view / reshape", "cn": "改形状", "x": "元素总数不变的重装箱，零拷贝。"},
    {"en": "transpose", "cn": "转置轴", "x": "交换两个轴，改步长不改内存。view 前可能需 contiguous。"},
    {"en": "contiguous", "cn": "连续化", "x": "内存不连续时真拷贝一次，让 view 可用。"},
    {"en": "Weight Tying", "cn": "权重共享", "x": "wte 与 lm_head 同一块内存，省 3860 万参数。"},
    {"en": "Logits", "cn": "原始打分", "x": "softmax 前的实数分数。cross_entropy 直接吃它。"},
    {"en": "Cross Entropy", "cn": "交叉熵", "x": "-log(正确类概率)。内含 log_softmax，数值稳定。"},
    {"en": "Residual", "cn": "残差连接", "x": "x+f(x)，梯度高速公路，深层训得动的前提。"},
    {"en": "LayerNorm", "cn": "层归一化", "x": "每 token 特征拉回均值 0 方差 1，稳压阀。"},
    {"en": "GELU", "cn": "高斯误差线性单元", "x": "MLP 里的非线性激活。没有它两层 GEMM 可合并。"},
    {"en": "SDPA", "cn": "缩放点积注意力", "x": "F.scaled_dot_product_attention，PyTorch≥2.0 的融合快路径。"},
    {"en": "FLOPs", "cn": "浮点运算数", "x": "m×k×n 的 GEMM 约 2mnk FLOPs。衡量计算量。"},
    {"en": "Cosine Similarity", "cn": "余弦相似度", "x": "点积除以两个模长，只看方向不看长度。"},
    {"en": "Permutation Equivariance", "cn": "置换等变性", "x": "打乱输入顺序输出同样打乱——注意力需要位置嵌入的原因。"},
    {"en": "Affine Transform", "cn": "仿射变换", "x": "y=xW+b。Linear 层的数学本体。"},
    {"en": "Saturation", "cn": "饱和", "x": "softmax 输入过大时概率趋近 one-hot，梯度≈0，学不动。"},
]

# ---------------------------------------------------------------- checklist
checklist = [
    {"i": "Embedding 前向是按行取行，等价 one-hot 乘矩阵", "c": "源码支撑", "loc": NJ("wte", "tok_emb"), "n": "nn.Embedding 语义；等价性为线代恒等式"},
    {"i": "位置嵌入与词嵌入逐元素相加，不拼接", "c": "源码支撑", "loc": N("emb_add"), "n": "tok_emb + pos_emb"},
    {"i": "QKV 是一次 768→2304 GEMM 后 split", "c": "源码支撑", "loc": NJ("c_attn", "qkv_split"), "n": "c_attn + split(n_embd, dim=2)"},
    {"i": "多头是 view/transpose，不是多套参数", "c": "源码支撑", "loc": NJ("head_reshape_q", "c_attn"), "n": "一套 c_attn，reshape 拆 12 头"},
    {"i": "缩放因子是每头维度 √64，不是 √768", "c": "源码支撑", "loc": N("qk_score"), "n": "1.0/math.sqrt(k.size(-1))，k 末维=64"},
    {"i": "掩码用 -inf 填充，softmax 后精确归零", "c": "源码支撑", "loc": NJ("mask_buffer", "mask_fill"), "n": "tril buffer==0 处 masked_fill(-inf)"},
    {"i": "注意力聚合是 att@v，每行输出是 V 的加权平均", "c": "源码支撑", "loc": N("av_agg"), "n": "y = att @ v"},
    {"i": "合头需 contiguous 因为 transpose 改步长不改内存", "c": "推断", "loc": N("head_merge"), "n": "源码有 .contiguous() 调用；PyTorch 内存模型解释为推断"},
    {"i": "lm_head 与 wte 共享权重，省约 3860 万参数", "c": "源码支撑", "loc": N("weight_tying"), "n": "wte.weight = lm_head.weight；50304×768=38,633,472"},
    {"i": "vocab_size 补齐 64 倍数是为 GEMM 效率", "c": "注释说明", "loc": L("nanoGPT", "model.py", 111, "for efficiency"), "n": "注释原话 padded up to nearest multiple of 64 for efficiency"},
    {"i": "推理只算最后位置的 logits", "c": "源码支撑", "loc": N("logits_infer"), "n": "lm_head(x[:, [-1], :])"},
    {"i": "cross_entropy 内含 log_softmax，不需先过 softmax", "c": "推断", "loc": N("cross_entropy"), "n": "源码直接传 logits；PyTorch 文档语义，nanoGPT 未注释"},
    {"i": "flash 路径与手动路径数学等价", "c": "推断", "loc": NJ("sdpa", "qk_score"), "n": "SDPA 文档语义；nanoGPT 只调用不含 kernel"},
    {"i": "ch03 点积数值 [0.9544,1.4950,...] 可复算", "c": "源码支撑", "loc": C("inputs_tensor") + " · " + C("dot_product"), "n": "scan.py numeric_facts 纯 Python 复算，与 notebook 一致"},
    {"i": "缩放后 softmax 权重 [0.1515,0.2070,...]", "c": "源码支撑", "loc": C("scale_sqrt"), "n": "脚本复算 ÷√3 后 softmax"},
    {"i": "naive softmax 大分数会溢出", "c": "推断", "loc": C("softmax_naive"), "n": "exp 无上界是数学事实；ch03 未显式演示溢出"},
    {"i": "ch03 triu 掩码与 nanoGPT tril 掩码等价", "c": "源码支撑", "loc": C("causal_triu") + " · " + N("mask_fill"), "n": "一个标遮一个标放，互补"},
    {"i": "MLP 升维 4 倍是写死的惯例", "c": "源码支撑", "loc": N("mlp_fc"), "n": "4 * config.n_embd"},
    {"i": "c_proj 初始化除 √(2·n_layer) 防残差方差累积", "c": "源码支撑", "loc": N("init_scaled"), "n": "std=0.02/math.sqrt(2*n_layer)；动机为推断"},
    {"i": "矩阵乘占前向计算 90% 以上", "c": "推断", "loc": NJ("c_attn", "mlp_fc", "lm_head"), "n": "按 FLOPs 构成估算，源码无统计"},
    {"i": "位置表 1024 行导致无法外推更长上下文", "c": "源码支撑", "loc": N("wpe"), "n": "nn.Embedding(block_size, n_embd)，超出无行可查"},
    {"i": "bias 三处不一致（Linear True / lm_head False / ch03 False）", "c": "源码支撑", "loc": NJ("c_attn", "lm_head") + " · " + C("sa_v2_linear"), "n": "逐处可查"},
    {"i": "SDPA 融合 kernel 省 T×T 显存的具体机制", "c": "未确认", "loc": N("sdpa"), "n": "nanoGPT 不含 kernel 实现，见姊妹课 flash-attention 拆解"},
    {"i": "Embedding 梯度稀疏更新（只更新取过的行）", "c": "未确认", "loc": N("wte"), "n": "PyTorch 内部行为，nanoGPT 源码未体现"},
]

# ---------------------------------------------------------------- arch
arch = {
    "viewBox": "0 0 920 600",
    "zones": [
        {"x": 20, "y": 26, "w": 560, "h": 470, "label": "前向数据流 · 自下而上（nanoGPT model.py）"},
        {"x": 610, "y": 26, "w": 290, "h": 470, "label": "教学阶梯 · ch03.ipynb"},
        {"x": 20, "y": 520, "w": 880, "h": 64, "label": "五块线代积木 · 点击跳转"},
    ],
    "nodes": [
        {"x": 40, "y": 430, "w": 240, "h": 48, "label": "输入 idx (B,T)", "sub": "整数 token id", "m": "m2"},
        {"x": 40, "y": 360, "w": 115, "h": 48, "label": "wte 词表", "sub": "50304×768", "m": "m5"},
        {"x": 170, "y": 360, "w": 115, "h": 48, "label": "wpe 位置表", "sub": "1024×768", "m": "m5"},
        {"x": 320, "y": 360, "w": 240, "h": 48, "label": "相加 + dropout", "sub": "x (B,T,768)", "m": "m5"},
        {"x": 40, "y": 180, "w": 520, "h": 150, "label": "", "sub": "", "m": None},
        {"x": 56, "y": 214, "w": 150, "h": 44, "label": "c_attn 投影", "sub": "768→2304 GEMM", "m": "m4"},
        {"x": 226, "y": 214, "w": 150, "h": 44, "label": "QK^T/√64", "sub": "打分 (B,12,T,T)", "m": "m3"},
        {"x": 396, "y": 214, "w": 148, "h": 44, "label": "mask+softmax", "sub": "分数→概率", "m": "m6"},
        {"x": 56, "y": 274, "w": 150, "h": 44, "label": "att @ V", "sub": "加权聚合", "m": "m2"},
        {"x": 226, "y": 274, "w": 150, "h": 44, "label": "合头 + c_proj", "sub": "12×64→768", "m": "m7"},
        {"x": 396, "y": 274, "w": 148, "h": 44, "label": "MLP + 残差", "sub": "768→3072→768", "m": "m4"},
        {"x": 40, "y": 116, "w": 160, "h": 44, "label": "ln_f", "sub": "LayerNorm", "m": "m2"},
        {"x": 230, "y": 116, "w": 180, "h": 44, "label": "lm_head", "sub": "768→50304", "m": "m5"},
        {"x": 440, "y": 116, "w": 120, "h": 44, "label": "logits", "sub": "(B,T,50304)", "m": "m6"},
        {"x": 40, "y": 62, "w": 520, "h": 34, "label": "weight tying：wte.weight === lm_head.weight（省 38.6M 参数）", "sub": "", "m": "m5"},
        {"x": 630, "y": 60, "w": 250, "h": 40, "label": "① 6×3 小向量 + 点积", "sub": "cell#1-3", "m": "m3"},
        {"x": 630, "y": 116, "w": 250, "h": 40, "label": "② 归一化 → softmax", "sub": "cell#4-6", "m": "m6"},
        {"x": 630, "y": 172, "w": 250, "h": 40, "label": "③ W_q/W_k/W_v 投影", "sub": "cell#15-23", "m": "m4"},
        {"x": 630, "y": 228, "w": 250, "h": 40, "label": "④ 因果掩码 -inf", "sub": "cell#25-33", "m": "m2"},
        {"x": 630, "y": 284, "w": 250, "h": 40, "label": "⑤ 多头 view/transpose", "sub": "cell#34-35", "m": "m7"},
        {"x": 630, "y": 350, "w": 250, "h": 60, "label": "对照读：同一套数学", "sub": "教学版 → 工业版（08 节）", "m": "m8"},
        {"x": 40, "y": 540, "w": 150, "h": 34, "label": "向量与点积", "sub": "", "m": "m3"},
        {"x": 210, "y": 540, "w": 150, "h": 34, "label": "矩阵乘 GEMM", "sub": "", "m": "m4"},
        {"x": 380, "y": 540, "w": 150, "h": 34, "label": "Embedding 查表", "sub": "", "m": "m5"},
        {"x": 550, "y": 540, "w": 150, "h": 34, "label": "Softmax", "sub": "", "m": "m6"},
        {"x": 720, "y": 540, "w": 160, "h": 34, "label": "形状代数", "sub": "", "m": "m7"},
    ],
    "arrows": [
        {"d": "M160 430 V 414", "hot": True},
        {"d": "M280 384 H 314", "hot": True},
        {"d": "M440 360 V 336", "hot": True},
        {"d": "M206 236 H 220", "hot": True},
        {"d": "M376 236 H 390", "hot": True},
        {"d": "M470 258 V 268", "hot": True},
        {"d": "M206 296 H 220", "hot": True},
        {"d": "M376 296 H 390", "hot": True},
        {"d": "M120 180 V 166", "hot": True},
        {"d": "M200 138 H 224", "hot": True},
        {"d": "M410 138 H 434", "hot": True},
        {"d": "M755 100 V 110", "hot": False},
        {"d": "M755 156 V 166", "hot": False},
        {"d": "M755 212 V 222", "hot": False},
        {"d": "M755 268 V 278", "hot": False},
        {"d": "M630 380 C 590 380, 580 300, 566 280", "hot": False, "dash": True},
        {"d": "M98 360 C 98 300, 60 120, 90 96", "hot": False, "dash": True},
    ],
    "labels": [
        {"x": 574, "y": 330, "t": "同构对照"},
        {"x": 26, "y": 240, "t": "共享权重", "rot": -90},
        {"x": 300, "y": 172, "t": "Block ×12（形状保持）"},
    ],
}

# ---------------------------------------------------------------- home HTML
nc, ngc = NUM("dot_scores"), NUM("softmax_scaled")
homeHTML = f"""
<div class="hero">
  <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
    大模型线性代数 · 第 1 课 · LLMs-from-scratch {CH['commit'][0]} + nanoGPT {NG['commit'][0]}
  </div>
  <h2>一个 token 的线性代数之旅：<br>查表、乘矩阵、变概率，仅此而已</h2>
  <p>这份课程面向「会 C 和 Linux 命令行，但没接触过<b>向量空间、矩阵乘法、Embedding、Softmax、注意力机制</b>」的读者。不要求改源码，只要求读完能在大脑里放一张图：一个整数 token id 怎么查表变成 768 维向量、怎么被一张张权重矩阵反复变换、怎么在注意力里用点积决定「该听谁的」、最后怎么变成 50304 项「下一个词」的打分。锚点仓库两份：<b>LLMs-from-scratch ch03</b>（教学阶梯，6×3 小矩阵手算可验证）和 <b>nanoGPT model.py</b>（工业实现，330 行）。全部行号由脚本解析并构建期校验。</p>
  <div class="meta-row">
    <span class="pill">LLMs-from-scratch <b>{CH['commit'][0]}</b> · {CH['commit'][1]}</span>
    <span class="pill">nanoGPT <b>{NG['commit'][0]}</b> · {NG['commit'][1]}</span>
    <span class="pill">源码锚点 <b>{len(NG['anchors']['model.py']) + len(CH['anchors'])}</b> 个</span>
    <span class="pill">策展参数 <b>{len(params)}</b> · 术语 <b>{len(glossary)}</b> · 自检 <b>{len(checklist)}</b></span>
  </div>
</div>

<h3 class="sec">全景图 <span class="sub">点击任意方块，跳到讲它的那一节</span></h3>
<div class="arch-wrap">__ARCH__</div>
<p class="arch-tip">左塔 = nanoGPT 前向数据流（02 节动画走的路线）；右塔 = ch03 教学阶梯；底排 = 五块线代积木。蓝色箭头 = 数据路径，虚线 = 对照/共享关系。</p>
<p class="scroll-hint">← 图可左右滑动 →</p>

<div class="cards">
  <div class="card"><div class="n">3</div><div class="l">前向只做三类运算</div><div class="d">查表（Embedding）、矩阵乘（GEMM）、归一化（Softmax）。没有语法规则分支。</div></div>
  <div class="card"><div class="n">10</div><div class="l">主流程步数</div><div class="d">从整数 id 到 50304 项打分，可单步回放、切教学/nanoGPT 路径。</div></div>
  <div class="card"><div class="n">5</div><div class="l">交互实验台</div><div class="d">点积实验室、GEMM 格子、查表演示、Softmax 温度、形状对账器。</div></div>
  <div class="card"><div class="n">4</div><div class="l">位小数可复算</div><div class="d">ch03 点积/softmax 数值由脚本从源码 inputs 纯 Python 复算，不手抄。</div></div>
</div>

<h3 class="sec">先建立心智模型：一家翻译公司</h3>
<div class="prose">
  <ul>
    <li><b>token 是编号纸条</b>：前台拿编号去档案柜抽画像（Embedding 查表，O(1) 取行），再按座次领一份位置档案，两份<b>相加</b>。</li>
    <li><b>每道工序是配方式加工</b>：新画像的每个分量 = 旧画像各分量按配方加权求和。一张配方表 = 一个权重矩阵 = 一次 GEMM。</li>
    <li><b>注意力是「对暗号」</b>：每个词拿自己的画像和所有词点积（越像分越高），分数过 Softmax 变概率，按概率把大家的画像加权平均——上下文就这样 absorbed。</li>
    <li><b>出口是打分不是答案</b>：768 维想法与词表每行点积 → 50304 项分数 → Softmax → 掷骰子。输出头和档案柜是<b>同一张表</b>（weight tying）。</li>
  </ul>
</div>

<h3 class="sec">三种可信度，全文都标了</h3>
<div class="legend">
  <span><span class="badge b-src">源码明确</span> 代码里能直接读到的行为</span>
  <span><span class="badge b-cmt">注释原话</span> 作者写在注释里的意图</span>
  <span><span class="badge b-inf">推断</span> 由代码结构推出，但源码没有明说</span>
  <span><span class="badge b-unk">未确认</span> 没在源码里找到，不编</span>
</div>
<div class="prose">
  <p>每条结论后跟蓝色徽标，形如 <code>model.py:67</code> 或 <code>ch03.ipynb cell#20:2</code>（notebook 用「单元号:单元内行号」定位）。点一下复制路径。行号不是手抄的：<code>tools/scan.py</code> 用 AST/正则解析两份源码生成 facts.json，<code>tools/build_data.py</code> 装配时经 <code>refs.py</code> 逐条校验，对不上直接构建失败。数值例（点积 {nc[0]}、缩放 softmax {ngc[0]}…）由脚本从 ch03 的 inputs 张量纯 Python 复算。</p>
  <p><b>姊妹课</b>：本站《nanoGPT 源码课》讲整栋楼的工程结构；本课聚焦其中的线代；《Attention 不过是三次矩阵乘法》深挖注意力与 flash-attention；《SVD、LoRA 与量化》讲权重的低秩与压缩。建议顺序：本课 → 注意力课 → nanoGPT 课 → SVD 课。</p>
</div>

<h3 class="sec">建议的读法</h3>
<div class="prose">
  <ul>
    <li><b>第一遍（30 分钟）</b>：看本页图 → 走 02 节 10 步动画（先教学路径再 nanoGPT 路径）→ 玩 03/06 节两个实验台。先建立「形状怎么一路变」的空间感。</li>
    <li><b>第二遍（按需）</b>：点积为什么是相似度 → 03；GEMM 怎么算 → 04；查表为什么等价乘矩阵 → 05；softmax 为什么减最大值 → 06；view/transpose 对账 → 07。</li>
    <li><b>第三遍（动手）</b>：09 节验证清单跑一遍 ch03；11 节参数手册按「易误解」筛一遍——√64 不是 √768、bias 三处不一致、-inf 不是 0，这三个坑值回票价。</li>
  </ul>
</div>
<div class="footer">数据来源：本地仓库 <code>~/git/LLMs-from-scratch</code>（main {CH['commit'][0]}）与 <code>~/git/nanoGPT</code>（master {NG['commit'][0]}）。生成脚本见 <code>course/linalg-token/tools/</code>：scan.py（AST/正则扫描 + 数值复算）→ refs.py（引用校验）→ build_data.py（装配）。</div>
"""

# factsHTML
num = FACTS["numeric"]
def row(xs): return "".join(f"<td>{v}</td>" for v in xs)
factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTATION</div>
  <h2>数值复算表 + ch03 锚点全量 + nanoGPT 符号表</h2>
  <p>所有数值由 scan.py 的 numeric_facts() 从 ch03 源码的 inputs 张量纯 Python 复算（math.exp，无 torch 依赖），并与 notebook 原文核对输入值。锚点行号由 AST/正则解析，构建期经 refs.py 校验。</p>
</div>
<h3 class="sec">ch03 输入矩阵 <span class="sub">cell#1 · 6 词 × 3 维</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>词</th><th>x₁</th><th>x₂</th><th>x₃</th></tr></thead>
<tbody>{"".join(f"<tr><td>{w}</td>{row(v)}</tr>" for w, v in zip(["Your","journey","starts","with","one","step"], num["inputs"]))}</tbody>
</table></div>
<h3 class="sec">query=journey 的打分与归一化 <span class="sub">脚本复算 · 4 位小数</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>对象</th>{"".join(f"<th>{w}</th>" for w in ["Your","journey","starts","with","one","step"])}</tr></thead>
<tbody>
<tr><td>点积分数</td>{row(num["dot_scores"])}</tr>
<tr><td>朴素归一化（÷总和）</td>{row(num["naive_norm"])}</tr>
<tr><td>softmax（未缩放）</td>{row(num["softmax"])}</tr>
<tr><td>÷√3 后分数</td>{row(num["scaled_scores"])}</tr>
<tr><td>softmax（÷√3，最终权重）</td>{row(num["softmax_scaled"])}</tr>
</tbody>
</table></div>
<div class="prose"><p>对照结论：softmax 比朴素归一化更「放大差距」（journey 自身权重 0.2379 vs 0.2278）；÷√3 缩放后分布更平（0.2070 vs 0.2379）——缩放就是给 softmax 升温。这些数与 ch03 notebook 输出一致。</p></div>
<h3 class="sec">ch03 锚点全量 <span class="sub">{len(CH['anchors'])} 个 · cell#单元:行</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>锚点</th><th>位置</th><th>源码原文（截断）</th></tr></thead>
<tbody>{"".join(f"<tr><td><code>{k}</code></td><td>cell#{v['cell']}:{v['line']}</td><td style='font-family:var(--mono);font-size:11.5px'>{v['text'][:90].replace('<','&lt;')}</td></tr>" for k, v in CH['anchors'].items())}</tbody>
</table></div>
<h3 class="sec">nanoGPT model.py 锚点全量 <span class="sub">{len(NG['anchors']['model.py'])} 个</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>锚点</th><th>行号</th><th>源码原文（截断）</th></tr></thead>
<tbody>{"".join(f"<tr><td><code>{k}</code></td><td>{v['line']}</td><td style='font-family:var(--mono);font-size:11.5px'>{v['text'][:90].replace('<','&lt;')}</td></tr>" for k, v in NG['anchors']['model.py'].items())}</tbody>
</table></div>
"""

genNote = """
<ul>
  <li><code>tools/scan.py</code>：AST 解析 nanoGPT model.py（类/方法/GPTConfig 字段/__init__ 成员）+ 正则定位 ch03 notebook 锚点 + <code>numeric_facts()</code> 纯 Python 复算点积/softmax 数值（输入值先与 notebook 原文核对）。</li>
  <li><code>tools/refs.py</code>：引用校验层。N()/C() 要求锚点在扫描结果里；L() 读真实文件确认该行包含预期文本；GC() 要求默认值存在。任一失败构建失败。</li>
  <li><code>tools/build_data.py</code>：人工讲解 + 脚本事实装配成 <code>assets/data.js</code>。</li>
</ul>
<p><b>页面里的行号是构建时从源码读出来的。</b>你 clone 的版本不同行号会漂移，但符号名和文件路径仍然有效。notebook 锚点用 cell#单元号:单元内行号（代码单元从 0 计）。</p>
"""

data = {
    "meta": {
        "title": "一个 token 的线性代数之旅",
        "commit": NG["commit"][0], "date": NG["commit"][1],
        "stepCount": len(steps), "paramCount": len(params),
        "glossaryCount": len(glossary),
        "anchorCount": len(NG["anchors"]["model.py"]) + len(CH["anchors"]),
    },
    "sections": SECTIONS,
    "homeHTML": homeHTML,
    "arch": arch,
    "modules": modules,
    "steps": steps,
    "pathLabels": ["教学完整路径", "nanoGPT 关键路径"],
    "animNote": "「nanoGPT 关键路径」= 只看工业实现里有实质计算的步骤（虚线圆点）。教学路径每步都给出 ch03 的手写对照。第 2-8 步在 nanoGPT 里每层重复 12 次；第 10 步训练/推理分叉：训练全序列算 logits+loss，推理只算最后位置。",
    "structs": structs,
    "structsTitle": "GPTConfig + 4 个类的成员 + ch03 教学类对照",
    "structsLead": "线代视角看「数据结构」：每个 nn.Linear/nn.Embedding 成员都是一张可学习矩阵。成员名、赋值表达式、行号由 AST 脚本解析。看 CausalSelfAttention 的家当就知道注意力需要几张配方表；看 ch03 对照表就知道教学阶梯怎么爬。",
    "structsExtra": "",
    "params": params,
    "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」三个标准策展。默认值全部由脚本从源码 AST 解析（GPTConfig 字段 / ch03 函数签名），不手抄。全量锚点见 12 节。",
    "factsHTML": factsHTML,
    "glossary": glossary,
    "glossaryLead": "统一「英文 → 中文 → 一句话解释」。特别注意：多头是 reshape、缩放是 √64、掩码填 -inf、Embedding 是查表、输出头与词表共享。",
    "checklist": checklist,
    "checkLead": "全部「结论级」说法逐条列出，可去核。标「推断」的由代码结构/数学恒等式推出但源码未明说；没找到证据的标「未确认」，不编。",
    "genNote": genNote,
}

# homeHTML 里的 __ARCH__ 占位符由 app.js 的 renderHome 用 archSVG() 填充
with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.LINALG_TOKEN = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("OK", OUT)