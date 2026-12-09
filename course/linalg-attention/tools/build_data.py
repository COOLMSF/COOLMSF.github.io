#!/usr/bin/env python3
"""课程 2《Attention 不过是三次矩阵乘法》装配器。
锚点：nanoGPT model.py + ch03.ipynb + flash-attention（interface.py / softmax.h / flash_fwd_kernel.h）。
所有行号/默认值经 refs.py 校验，数值由 scan.py 复算。
"""
import json
import os
from refs import FACTS, N, NJ, C, CJ, F, L, GC, NUM, CLS

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "data.js")
NG = FACTS["nanoGPT"]
CH = FACTS["ch03"]
FL = FACTS["flash"]
PY = "flash_attn/flash_attn_interface.py"
SM = "csrc/flash_attn/src/softmax.h"
FK = "csrc/flash_attn/src/flash_fwd_kernel.h"

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：一场加权会议", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：三次矩阵乘 8 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "第一次乘：QKV 投影", "group": "三次乘法"},
    {"id": "m4", "idx": "04", "nav": "第二次乘：QK^T 打分", "group": None},
    {"id": "m5", "idx": "05", "nav": "掩码与 Softmax", "group": None},
    {"id": "m6", "idx": "06", "nav": "第三次乘：att@V 聚合", "group": None},
    {"id": "m7", "idx": "07", "nav": "多头：reshape 的魔法", "group": "深入"},
    {"id": "m8", "idx": "08", "nav": "FlashAttention：在线 Softmax", "group": None},
    {"id": "m9", "idx": "09", "nav": "MQA/GQA 与运维入口", "group": None},
    {"id": "p10", "idx": "10", "nav": "数据结构浏览器", "group": "工具"},
    {"id": "p11", "idx": "11", "nav": "参数手册", "group": None},
    {"id": "p12", "idx": "12", "nav": "事实表与数值复算", "group": None},
    {"id": "p13", "idx": "13", "nav": "术语表", "group": None},
    {"id": "p14", "idx": "14", "nav": "自检清单", "group": None},
]

modules = []

# ---------------------------------------------------------------- M1
modules.append(dict(
    id="m1", tag="MENTAL MODEL", title="心智模型：注意力是一场「按相关度发言」的会议",
    lead="把 Attention 这个词拆掉：它就是<b>三次矩阵乘法夹一次 Softmax</b>。第一次乘把每个词变成三种角色（Q/K/V），第二次乘算出「谁和谁相关」的打分表，Softmax 把分数变概率，第三次乘按概率把大家的内容加权平均。没有循环、没有递归、没有 if-else——全是 GEMM。本课把这三步拆到源码行级，再讲 FlashAttention 怎么用一个数学恒等式把中间那张 T×T 大表从显存里消灭掉。",
    analogy="一场部门会议。每个人先填三张表：<b>我想问什么</b>（Q）、<b>我的专长标签</b>（K）、<b>我的发言内容</b>（V）——这是第一次矩阵乘（三张投影表）。然后每个人拿自己的问题去和所有人的标签<b>对一对</b>（点积），得到「我该听谁」的相关度打分——第二次矩阵乘。打分过 Softmax 变成「注意力预算分配比例」（和为 1）。最后按这个比例把大家的发言<b>加权混合</b>成自己的会议纪要——第三次矩阵乘。因果掩码 = 会议纪律：只能听已经发过言的人，不许偷看还没发言的人的稿子。",
    defn="Attention(Q,K,V) = softmax(QK^T/√d_k)·V。Q=XW_q, K=XW_k, V=XW_v（第一次乘，投影）；S=QK^T/√d_k（第二次乘，打分）；P=softmax(S+mask)（归一化）；O=PV（第三次乘，聚合）。nanoGPT 把三次投影融合成一次 c_attn GEMM；FlashAttention 把后两步融合成一个不落盘 S/P 的 kernel。数学恒等，工程形态不同。",
    purpose=[
        {"t": "p", "x": f"三份源码三个视角：<b>ch03</b> 手写阶梯（26 行单头 → 74 行多头）{C('sa_v1_class')}；<b>nanoGPT</b> 工业实现（融合投影 + flash/手动双路径）{NJ('c_attn', 'sdpa', 'qk_score')}；<b>flash-attention</b> CUDA kernel（在线 softmax + tiling）{F(FK, 'rowblock_fn')}。"},
        {"t": "ul", "x": [
            f"<b>第一次乘（投影）</b>：x (B,T,768) → c_attn → (B,T,2304) → split Q/K/V。{NJ('c_attn', 'qkv_split')}",
            f"<b>第二次乘（打分）</b>：q @ k^T → (B,12,T,T)，×1/√64。{N('qk_score')}",
            f"<b>第三次乘（聚合）</b>：att @ v → (B,12,T,64)。{N('av_agg')}",
            f"<b>Flash 的魔法</b>：softmax 的「减最大值」可以分块增量做——每来一块新 K/V，用 exp(m_old - m_new) 把旧的部分和与旧输出统一缩放。数学恒等式，不是近似。{F(SM, 'rescale_factor')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 注释把两次乘的形状写全了：<code>\"Self-attend: (B, nh, T, hs) x (B, nh, hs, T) -> (B, nh, T, T)\"</code>。{L('nanoGPT', 'model.py', 61, 'Self-attend')}"},
        {"t": "note", "kind": "infer", "x": "「FlashAttention 消灭 T×T 显存」的机制在本课 08 节落到 softmax.h 行级；nanoGPT 只调用 SDPA，kernel 细节以 flash-attention 仓库为准。"},
    ],
    files=[
        {"loc": C("sa_v1_class"), "what": "ch03 单头注意力：26 行三次乘全流程"},
        {"loc": N("c_attn"), "what": "nanoGPT 融合投影 768→2304"},
        {"loc": N("qk_score"), "what": "nanoGPT 打分 + 缩放"},
        {"loc": N("av_agg"), "what": "nanoGPT 聚合"},
        {"loc": F(SM, "rescale_fn"), "what": "flash 在线 softmax 重缩放函数"},
        {"loc": F(FK, "rowblock_fn"), "what": "flash 前向 kernel：一个 row block 的完整计算"},
    ],
    params=[
        {"name": "n_embd", "default": GC("n_embd")["default"], "note": "d_model=768，投影内维", "loc": f"model.py:{GC('n_embd')['line']}"},
        {"name": "n_head", "default": GC("n_head")["default"], "note": "12 个头，每头 64 维", "loc": f"model.py:{GC('n_head')['line']}"},
        {"name": "softmax_scale (flash)", "default": "None → 1/√headdim", "note": "flash_attn_func 默认缩放，文档明说", "loc": F(PY, "scale_default")},
        {"name": "causal (flash)", "default": "False", "note": "默认不开因果！自回归要显式传 True", "loc": F(PY, "causal_default")},
    ],
    flow=[
        f"<b>输入</b>：X (B,T,768)。{N('tok_emb')}",
        f"<b>第一次乘</b>：Q,K,V = split(X·W_qkv)。{NJ('c_attn', 'qkv_split')}",
        f"<b>第二次乘</b>：S = QK^T/√64 → mask → P = softmax(S)。{NJ('qk_score', 'mask_fill', 'softmax')}",
        f"<b>第三次乘</b>：O = P·V → 合头 → W_o。{NJ('av_agg', 'head_merge', 'out_proj')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么是三次乘而不是两次？</b>投影（第一次）让「找什么/被找/内容」解耦；若直接用 X 打分并聚合（跳过投影），模型没有可学习的角色分化。ch03 先演示无投影版（直接 X·X^T）再引入 W_q/W_k/W_v，正是这个对照。{CJ('dot_product', 'wq_rand')}"},
        {"t": "p", "x": f"<b>为什么 Softmax 夹在中间？</b>打分是任意实数，聚合需要「和为 1 的非负权重」才是加权平均（凸组合），输出才落在 V 的凸包内、数值稳定。{NJ('softmax', 'av_agg')}"},
    ],
    pitfalls=[
        {"wrong": "「注意力是一种特殊的神经网络层，需要专门理论」", "right": "就是三次 GEMM + 一次逐行 softmax + 掩码。会矩阵乘就会注意力。特殊之处全在「为什么这样设计」，不在「怎么算」。", "loc": NJ("c_attn", "qk_score", "av_agg")},
        {"wrong": "「FlashAttention 改了注意力公式」", "right": "数学完全等价。改的是计算顺序（分块 + 在线 softmax）和显存布局（S/P 不落 HBM）。输出差异仅浮点误差级。", "loc": F(SM, "rescale_factor")},
    ],
))

# ---------------------------------------------------------------- M2
modules.append(dict(
    id="m2", tag="MAIN FLOW", title="主流程：三次矩阵乘的 8 步接力（本课最重要）",
    lead="从 x (B,T,768) 进到注意力输出 (B,T,768) 出，8 步。动画可单步/自动播放；「手动慢路径」走 nanoGPT 的 else 分支（q@k^T→mask→softmax→@v 四行看得清清楚楚），「flash 快路径」走 SDPA 一个调用。两条路径数学等价——08 节会证明为什么。",
    analogy="会议筹备 8 步：① 收齐所有人的原始画像；② 一次印刷厂批量印三种表（Q/K/V 融合投影）；③ 把 12 个分会场拆开（reshape）；④ 每个会场里两两对标签打分（QK^T）；⑤ 主持人宣布纪律：没发言的稿子盖上 -inf 章（掩码）；⑥ 打分换算成预算比例（softmax）；⑦ 按比例混合发言（@V）；⑧ 12 个会场的纪要合并、再润色一遍（合头 + c_proj）。",
    defn="形状链：(B,T,768) → (B,T,2304) → 3×(B,T,768) → 3×(B,12,T,64) → (B,12,T,T) → mask → softmax → (B,12,T,64) → (B,T,768) → c_proj → (B,T,768)。三次 GEMM 的内维分别是 768（投影）、64（打分）、T（聚合）。",
    purpose=[
        {"t": "p", "x": f"手动路径四行源码就是注意力的全部定义：打分 {N('qk_score')} → 掩码 {N('mask_fill')} → softmax {N('softmax')} → 聚合 {N('av_agg')}。ch03 教学版同构：{CJ('scores_row', 'scale_sqrt', 'sa_v1_ctx')}。"},
        {"t": "ul", "x": [
            f"<b>缩放的位置</b>：nanoGPT 在打分时乘 1/√64（不是 softmax 后除）。flash 把缩放融进 exp2 的指数里（scale_softmax_log2），一次 FFMA 完成。{N('qk_score')} · {F(SM, 'exp2_trick')}",
            f"<b>掩码的方向</b>：nanoGPT 用 tril buffer（1=可看），==0 处填 -inf。flash 的 apply_mask 在 kernel 内按坐标直接算，不需要 T×T 的 mask 矩阵。{NJ('mask_buffer', 'mask_fill')} · {F(FK, 'apply_mask')}",
            f"<b>dropout 的位置</b>：nanoGPT 手动路径在 softmax 后、聚合前对权重 dropout；flash 用 Philox RNG 在 kernel 内做。{N('attn_dropout')}",
            f"<b>数值例</b>：ch03 的 journey 查询，打分 [0.9544, 1.4950, ...] → ÷√3 → softmax [0.1515, 0.2070, ...]（脚本复算，12 节全表）。",
        ]},
        {"t": "note", "kind": "src", "x": f"flash kernel 主循环倒序遍历 K/V 块：<code>for (; n_block >= n_block_min; --n_block)</code>——倒序是为了因果掩码下先算「能看全」的块，掩码块最后处理。{F(FK, 'nblock_loop')}"},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 对 flash 的原话：<code>\"flash attention make GPU go brrrrr but support is only in PyTorch >= 2.0\"</code>。{L('nanoGPT', 'model.py', 44, 'go brrrrr')}"},
    ],
    files=[
        {"loc": N("qk_score"), "what": "打分：(q @ k.transpose(-2,-1)) * 1/√hs"},
        {"loc": N("mask_fill"), "what": "掩码：bias[:,:,:T,:T]==0 处填 -inf"},
        {"loc": N("softmax"), "what": "归一：F.softmax(att, dim=-1)"},
        {"loc": N("av_agg"), "what": "聚合：y = att @ v"},
        {"loc": F(FK, "nblock_loop"), "what": "flash 主循环：倒序遍历 K/V 块"},
        {"loc": F(FK, "gemm_rs_pv"), "what": "flash 第三次乘：gemm_rs(acc_o, P, V^T)"},
    ],
    params=[
        {"name": "缩放因子", "default": "1/math.sqrt(k.size(-1))", "note": "=1/8（hs=64）。乘在打分上", "loc": N("qk_score")},
        {"name": "mask 值", "default": "float('-inf')", "note": "softmax 后精确 0", "loc": N("mask_fill")},
        {"name": "attn_dropout", "default": GC("dropout")["default"], "note": "softmax 后对权重 dropout，默认 0.0", "loc": N("attn_dropout")},
        {"name": "is_causal (SDPA)", "default": "True", "note": "nanoGPT 快路径恒开因果", "loc": N("sdpa")},
    ],
    flow=[
        f"<b>①②</b>：x → c_attn → split。{NJ('c_attn', 'qkv_split')}",
        f"<b>③</b>：view+transpose 拆 12 头。{N('head_reshape_q')}",
        f"<b>④⑤⑥</b>：QK^T/8 → mask(-inf) → softmax。{NJ('qk_score', 'mask_fill', 'softmax')}",
        f"<b>⑦⑧</b>：@V → 合头 → c_proj → dropout。{NJ('av_agg', 'head_merge', 'out_proj')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么手动路径要物化 T×T 矩阵？</b>PyTorch 逐算子执行：q@k^T 的结果必须写回显存才能给下一个算子。T=1024 时每个头 1024×1024×4B=4MB，12 头×batch 就是显存大头。这是 flash 要消灭的对象（推断：逐算子语义；nanoGPT 源码体现为独立张量 att {N('qk_score')}）。"},
        {"t": "p", "x": f"<b>为什么 flash 倒序遍历块？</b>因果掩码下，靠后的 K/V 块对当前 query 块「全可见」，靠前的块可能被部分遮蔽。倒序让 masking_step 只发生在最后几块，主循环无分支。{F(FK, 'nblock_loop')} · {F(FK, 'rescale_first')}"},
    ],
    pitfalls=[
        {"wrong": "「缩放可以在 softmax 之后做」", "right": "softmax 非线性，先归一再除 ≠ 先除再归一。缩放必须在指数之前。", "loc": N("qk_score")},
        {"wrong": "「掩码矩阵必须存一张 T×T」", "right": "nanoGPT 存了（register_buffer），但 flash 在 kernel 里按坐标现算，零显存。掩码是规则不是数据。", "loc": N("mask_buffer") + " · " + F(FK, "apply_mask")},
    ],
))

# ---------------------------------------------------------------- M3
modules.append(dict(
    id="m3", tag="GEMM #1", title="第一次矩阵乘：QKV 投影——给每个词发三张表",
    lead="投影是注意力唯一的「可学习角色分化」：同一个 x，乘三张不同的表得到 Q（我想找什么）、K（我的标签）、V（我的内容）。nanoGPT 把三张表拼成一张 768×2304 大表一次算完；ch03 教学版用三个独立 Linear 让你看清「三张表」的存在。两种写法参数量相同、数学相同。",
    analogy="入职时公司给你拍三张照片：一张印在「需求栏」（Q：我想找什么样的同事），一张印在「工牌标签」（K：别人怎么检索到我），一张是「工作成果」（V：我实际能贡献什么）。三张照片来自同一个人（x），但用途不同——所以需要三套不同的拍摄参数（W_q/W_k/W_v）。",
    defn="Q = XW_q + b_q, K = XW_k + b_k, V = XW_v + b_v。nanoGPT：c_attn = Linear(768, 2304)，输出 split 三份。ch03 v2：三个 Linear(d_in, d_out, bias=qkv_bias)，默认 bias=False。投影矩阵形状 (d, d)，每头视角下是 (768, 64) 的切片。",
    purpose=[
        {"t": "p", "x": f"ch03 的进化：v1 用 nn.Parameter(torch.rand(d_in,d_out)) 手写矩阵 {C('wq_rand')}；v2 换 nn.Linear（初始化更好、可选 bias）{C('sa_v2_linear')}。nanoGPT 再进一步融合成一张表 {N('c_attn')}。"},
        {"t": "ul", "x": [
            f"<b>为什么融合</b>：3 次 (BT,768,768) GEMM → 1 次 (BT,768,2304)。kernel 启动开销 ÷3，tile 利用率更高。split 是视图零拷贝。{NJ('c_attn', 'qkv_split')}",
            f"<b>参数量</b>：768×2304 = 1,769,472 ≈ 177 万/层，12 层共 2123 万。加 bias 再多 2304/层。",
            f"<b>bias 的坑</b>：nanoGPT bias=True（GPT-2 约定），ch03 默认 False，flash 的 QKV 通常无 bias。对照实验时注意。{NJ('c_attn', 'lm_head')} · {C('sa_v2_linear')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 注释原话：<code>\"key, query, value projections for all heads, but in a batch\"</code>——「for all heads」点明融合，「in a batch」点明批量。{L('nanoGPT', 'model.py', 34, 'for all heads')}"},
    ],
    files=[
        {"loc": N("c_attn"), "what": "融合投影定义"},
        {"loc": N("qkv_split"), "what": "split 三份视图"},
        {"loc": C("wq_rand"), "what": "ch03 v1 手写三矩阵"},
        {"loc": C("sa_v2_linear"), "what": "ch03 v2 三个 Linear"},
    ],
    params=[
        {"name": "c_attn", "default": "Linear(768, 3*768)", "note": "融合 QKV。参数量 768×2304", "loc": N("c_attn")},
        {"name": "bias (nanoGPT)", "default": GC("bias")["default"], "note": "True，跟 GPT-2 对齐", "loc": f"model.py:{GC('bias')['line']}"},
        {"name": "qkv_bias (ch03)", "default": "False", "note": "教学版默认无偏置", "loc": C("sa_v2_linear")},
    ],
    flow=[
        f"<b>输入</b>：x (B,T,768)。{N('qkv_split')}",
        "<b>处理</b>：一次 GEMM (BT,768)@(768,2304)。",
        f"<b>输出</b>：(B,T,2304) → split → Q,K,V 各 (B,T,768)。{N('qkv_split')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 Q 和 K 不共享一张表？</b>「我想找」和「我被找」是两个方向的关系（不对称：我关注你 ≠ 你关注我）。共享 W_q=W_k 会强制打分矩阵对称，表达力减半（推断：动机；源码体现为独立矩阵 {C('wq_rand')}）。"},
        {"t": "p", "x": f"<b>为什么 V 也要单独一张表？</b>「被检索的标签」和「被聚合的内容」可以不同：标签用于匹配，内容用于贡献。共享 K/V 会迫使「怎么被找到」决定「贡献什么」。{C('wq_rand')}"},
    ],
    pitfalls=[
        {"wrong": "「Q/K/V 是三种不同的输入数据」", "right": "同一个 x 的三种线性变换。数据同源，角色不同。", "loc": N("qkv_split")},
        {"wrong": "「融合投影改变了数学」", "right": "分块矩阵乘法恒等式：[W_q|W_k|W_v] 拼起来乘 = 分别乘再拼。参数量、结果完全一致。", "loc": N("c_attn")},
    ],
))

# ---------------------------------------------------------------- M4
modules.append(dict(
    id="m4", tag="GEMM #2", title="第二次矩阵乘：QK^T——T×T 相关度打分表",
    lead="打分矩阵 S 的第 i 行第 j 列 = query_i · key_j。一次批量 GEMM 算出所有位置对的相关度。这是注意力里唯一「平方级」的步骤：T×T 个分数，T=4096 时每个头 1600 万个数。缩放 1/√d_k 在这一步乘进去。理解了 S 的对称性破缺（Q≠K 所以 S 不对称），就理解了为什么「我关注你」不等于「你关注我」。",
    analogy="会议室里每个人拿自己的「需求条」（Q）去和所有人的「标签条」（K）比对：对应项相乘再相加，越匹配分越高。一张 T×T 的大表，行是「谁在听」，列是「听谁」。注意这张表不对称：张三觉得李四重要（S[张][李] 高），李四未必觉得张三重要。",
    defn="S = QK^T / √d_k。Q (B,h,T,d_h), K^T (B,h,d_h,T) → S (B,h,T,T)。内维 d_h=64。缩放理由：独立随机分量点积的方差 = d_k·Var(单分量)，除 √d_k 把方差拉回 O(1)，防 softmax 饱和。flash 把缩放写成 log2 域：scale_softmax_log2 = softmax_scale·log2(e)，exp2(x·scale_log2 - m·scale_log2) 一条 FFMA。",
    purpose=[
        {"t": "p", "x": f"nanoGPT：<code>att = (q @ k.transpose(-2, -1)) * (1.0 / math.sqrt(k.size(-1)))</code>。k.size(-1)=64 是每头维度。ch03：<code>attn_scores_2 = query_2 @ keys.T</code> 行向量版，再 <code>/ d_k**0.5</code>。{N('qk_score')} · {CJ('scores_row', 'scale_sqrt')}"},
        {"t": "ul", "x": [
            f"<b>数值例</b>：journey 对 6 词点积 [0.9544, 1.4950, 1.4754, 0.8434, 0.7070, 1.0865]；÷√3 后 [0.5510, 0.8631, ...]（脚本复算）。starts 与 journey 最相关——语义相近的向量点积大。",
            f"<b>为什么不对称</b>：S[i][j] = q_i·k_j，S[j][i] = q_j·k_i。q≠k 所以一般 S[i][j]≠S[j][i]。若 W_q=W_k 则 S 对称——表达力受限。{N('qk_score')}",
            f"<b>flash 的 exp2 技巧</b>：e^x = 2^(x·log2e)。把缩放和 log2e 合并成一个常数，exp2f(x·c - m·c) 用 FFMA 一条指令，比 expf 快。{F(SM, 'exp2_trick')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"flash 源码注释原话：<code>\"Instead of computing exp(x - max), we compute exp2(x * log_2(e) - max * log_2(e)) This allows the compiler to use the ffma instruction instead of fadd and fmul separately.\"</code>{L('flash-attention', SM, 79, 'Instead of computing exp')}"},
        {"t": "note", "kind": "src", "x": f"-inf 防护：全被掩码的行 max=-inf，若直接 (-inf)-(-inf) 得 NaN。flash 把 -inf 的 max_scaled 置 0。{F(SM, 'neg_inf_guard')}"},
    ],
    files=[
        {"loc": N("qk_score"), "what": "nanoGPT 打分 + 缩放一行"},
        {"loc": C("scores_row"), "what": "ch03 行向量打分"},
        {"loc": C("scale_sqrt"), "what": "ch03 缩放 softmax"},
        {"loc": F(SM, "exp2_trick"), "what": "flash exp2+FFMA 技巧"},
        {"loc": F(SM, "neg_inf_guard"), "what": "flash -inf 防 NaN"},
    ],
    params=[
        {"name": "1/√d_k", "default": "1/8 (hs=64)", "note": "方差归一。用 √768 是经典错误", "loc": N("qk_score")},
        {"name": "softmax_scale (flash)", "default": "None→q.shape[-1]**-0.5", "note": "forward 里 None 时回退 1/√headdim", "loc": F(PY, "scale_fallback")},
        {"name": "scale_log2", "default": "scale·log2(e)", "note": "flash 把缩放搬进 exp2 指数", "loc": F(SM, "exp2_trick")},
    ],
    flow=[
        f"<b>输入</b>：Q,K (B,12,T,64)。{N('head_reshape_q')}",
        "<b>处理</b>：批量 GEMM，内维 64，输出 T×T；同时乘 1/8。",
        f"<b>输出</b>：S (B,12,T,T)，任意实数，可正可负。{N('qk_score')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么除 √d_k 而不是 d_k？</b>点积是 d_k 项之和，方差随 d_k 线性增长（标准差 √d_k）。除 √d_k 恰好把标准差拉回 1。除 d_k 会过度压平。ch03 用 d_k**0.5 明确是开方。{C('scale_sqrt')}"},
        {"t": "p", "x": f"<b>为什么 flash 用 exp2 不用 exp？</b>GPU 的 exp2f 是硬件指令（MUFU.EX2），expf 要软件展开多一步乘 log2e。预乘进 scale 后省一条指令/元素。T×T 个元素累积可观。{F(SM, 'exp2_trick')}（硬件细节为推断，源码注释明说 FFMA 动机）"},
    ],
    pitfalls=[
        {"wrong": "「打分矩阵是对称的」", "right": "Q≠K 所以不对称。「我关注你」≠「你关注我」。只有 W_q=W_k 的特殊情况才对称。", "loc": N("qk_score")},
        {"wrong": "「缩放是 √d_model=√768」", "right": "是每头维度 √64=8。nanoGPT 写 k.size(-1)，ch03 写 d_k=keys.shape[1]（投影后维度）。", "loc": N("qk_score") + " · " + C("scale_sqrt")},
        {"wrong": "「exp2 技巧改变了数值结果」", "right": "e^x = 2^(x·log2e) 是恒等式。FFMA 融合反而减少中间舍入，精度不降。", "loc": F(SM, "exp2_trick")},
    ],
    labs=[{"id": "qk", "title": "打分矩阵实验室：6 词相关度热图", "sub": "ch03 的 6×3 输入，实时算 X·X^T 热图。点任意格子看那次点积的逐项乘加。切换「投影后」看 W_q/W_k 如何破缺对称。"}],
))

# ---------------------------------------------------------------- M5
modules.append(dict(
    id="m5", tag="MASK & SOFTMAX", title="掩码与 Softmax：会议纪律 + 预算分配",
    lead="打分表 S 是任意实数，要变成「每行和为 1 的非负权重」才能做加权平均。两步：掩码把未来位置填 -inf（会议纪律），Softmax 把剩下的分数变概率（预算分配）。本节把因果掩码的三种实现（ch03 triu / nanoGPT tril / flash 坐标现算）并排对照，再讲 Softmax 的数值稳定性。",
    analogy="主持人先宣布纪律：「还没发言的人的稿子全部盖 -inf 章」（因果掩码）。然后换算预算：每人得分取指数（差距放大），除以指数总和（归一）。盖了 -inf 章的 e^-inf=0，预算精确为 0，且不占其他人的份额——因为归一化分母里它贡献 0。",
    defn="P = softmax(S + M)，M[i][j] = 0 (j≤i) 或 -inf (j>i)。softmax 按行：P[i][j] = exp(S[i][j]-max_i) / Σ_j exp(S[i][j]-max_i)。减 max 是恒等变形防溢出。因果掩码保证自回归生成时位置 i 只依赖 ≤i 的输入——训练时一次前向算全序列也不泄露未来。",
    purpose=[
        {"t": "tbl", "head": ["实现", "掩码构造", "填充方式", "源码"], "rows": [
            ["ch03 教学", "triu(ones, diagonal=1) 上三角=1", "masked_fill_(mask.bool(), -inf)", C("causal_triu") + " · " + C("causal_masked_fill")],
            ["ch03 演示", "tril(ones) 下三角=1", "先乘 mask 再重新归一（笨办法对照）", C("mask_tril")],
            ["nanoGPT", "tril buffer (1,1,T,T)，1=可看", "masked_fill(bias==0, -inf)", NJ("mask_buffer", "mask_fill")],
            ["flash kernel", "无矩阵，按坐标现算", "apply_mask<Is_causal> 块内判断", F(FK, "apply_mask")],
        ]},
        {"t": "ul", "x": [
            f"<b>为什么 -inf 不是 0</b>：填 0 的话 e^0=1，未来位置仍分到概率。-inf 才能让 e^-inf=0 精确归零。{N('mask_fill')}",
            f"<b>为什么按行归一</b>：每个 query 独立分配自己的注意力预算。dim=-1 是 key 维。按列归一语义全错。{N('softmax')}",
            f"<b>全掩码行的 NaN 防护</b>：某行全 -inf 时 max=-inf，(-inf)-(-inf)=NaN。flash 把这种情况的 max_scaled 置 0，输出 0。{F(SM, 'neg_inf_guard')} · {F(SM, 'lse')}",
            f"<b>ch03 的笨办法对照</b>：先乘 0 掩码再除以行和重新归一——可行但多一步，且 -inf 法更优雅。ch03 特意演示两种让你理解为什么选 -inf。{CJ('mask_tril', 'mask_neg_inf')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"ch03 注释原话：<code>\"New, _ ops are in-place\"</code>——masked_fill_ 带下划线是 in-place 版，省显存。{C('causal_masked_fill')}"},
        {"t": "note", "kind": "src", "x": f"flash 的 lse 输出对全掩码/零和行返回 ±inf 而非 NaN：<code>lse(mi) = (sum == 0.f || sum != sum) ? ... : row_max*softmax_scale + log(sum)</code>。sum!=sum 是 NaN 检测惯用法。{F(SM, 'lse')}"},
    ],
    files=[
        {"loc": N("mask_buffer"), "what": "nanoGPT tril buffer 注册"},
        {"loc": N("mask_fill"), "what": "nanoGPT 掩码填充"},
        {"loc": N("softmax"), "what": "nanoGPT 行归一"},
        {"loc": C("causal_triu"), "what": "ch03 triu 掩码"},
        {"loc": F(FK, "apply_mask"), "what": "flash 坐标现算掩码"},
        {"loc": F(SM, "neg_inf_guard"), "what": "flash -inf 防 NaN"},
    ],
    params=[
        {"name": "mask 填充值", "default": "-inf", "note": "不是 0！e^0=1 会泄露未来", "loc": N("mask_fill")},
        {"name": "softmax dim", "default": "-1", "note": "按 key 维，每 query 一套权重", "loc": N("softmax")},
        {"name": "tril vs triu", "default": "nanoGPT tril / ch03 triu", "note": "1 的语义相反：可看 vs 要遮", "loc": N("mask_buffer") + " · " + C("causal_triu")},
        {"name": "Check_inf (flash)", "default": "Is_causal||Is_local", "note": "有掩码才开 -inf 检查，省分支", "loc": F(FK, "rescale_first")},
    ],
    flow=[
        f"<b>输入</b>：S (B,12,T,T) 任意实数。{N('qk_score')}",
        f"<b>掩码</b>：j>i 处填 -inf。{N('mask_fill')}",
        f"<b>归一</b>：减行 max → exp → 除行和 → P。{N('softmax')}",
        "<b>输出</b>：P 每行和为 1，未来位置精确 0。",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么训练时也要因果掩码？</b>训练一次前向算全序列 T 个位置的 loss（并行），若不掩码，位置 i 的预测会用到 i+1 的真实输入——泄露答案，模型学不到真正的预测能力。掩码让「并行训练」与「自回归推理」语义一致。{N('mask_fill')}（动机为推断，源码体现为恒开掩码）"},
        {"t": "p", "x": f"<b>为什么 flash 不存掩码矩阵？</b>掩码是坐标规则（j>i），kernel 里每个线程知道自己的 (i,j)，一个比较指令搞定。存 T×T 矩阵是浪费。{F(FK, "apply_mask")}"},
    ],
    pitfalls=[
        {"wrong": "「掩码填 0 就行」", "right": "e^0=1，未来位置仍有权重。必须 -inf。这是最经典的注意力 bug。", "loc": N("mask_fill")},
        {"wrong": "「triu 和 tril 有一个写错了」", "right": "语义配套：triu 的 1 处遮，tril 的 0 处遮。都对，读码先问 1 代表什么。", "loc": C("causal_triu") + " · " + N("mask_fill")},
        {"wrong": "「全掩码行输出 NaN 是 bug」", "right": "flash 显式处理：max=-inf 时置 0，lse 返回 inf，输出 0。这是设计不是事故。", "loc": F(SM, "neg_inf_guard") + " · " + F(SM, "lse")},
    ],
    labs=[{"id": "mask", "title": "因果掩码实验室：看未来被精确归零", "sub": "6×6 打分表（ch03 六词 X·X^T，脚本复算），切换掩码开/关、填充值 -inf/0，实时看 softmax 后的权重矩阵。填 0 时未来位置仍有概率——这就是 bug。"}],
))

# ---------------------------------------------------------------- M6
modules.append(dict(
    id="m6", tag="GEMM #3", title="第三次矩阵乘：att@V——按预算混合发言",
    lead="最后一步：O = P·V。P 的每一行是「听谁的、听多少」的预算分配，V 的每一行是「那个人的发言内容」。矩阵乘的定义恰好就是「按行权重对 V 各行加权求和」——注意力的「吸收上下文」全部数学就这一次 GEMM。输出 O 的每一行落在 V 各行的凸包内（权重非负和为 1），这是数值稳定的几何保证。",
    analogy="会议尾声：每个人拿着自己的预算分配表（P 的一行），把所有人的发言（V 各行）按比例混合成自己的纪要。张三的预算是 [0.15, 0.21, 0.20, ...]，他的纪要 = 0.15×你的发言 + 0.21×李四的发言 + ...。没有人能「凭空创造」内容——纪要永远是已有发言的加权平均。",
    defn="O = P·V，P (B,h,T,T), V (B,h,T,d_h) → O (B,h,T,d_h)。O[i] = Σ_j P[i][j]·V[j]。内维是 T（key 维），不是 d_h——这是与前两次乘的关键区别。凸组合性质：||O[i]|| ≤ max_j ||V[j]||（权重非负和 1），输出不会爆炸。",
    purpose=[
        {"t": "p", "x": f"nanoGPT：<code>y = att @ v # (B, nh, T, T) x (B, nh, T, hs) -> (B, nh, T, hs)</code>。ch03：<code>context_vec = attn_weights @ values</code>。注释把形状写全了。{N('av_agg')} · {C('sa_v1_ctx')}"},
        {"t": "ul", "x": [
            f"<b>内维是 T</b>：打分 GEMM 内维 d_h=64，聚合 GEMM 内维 T。T 越大聚合越贵——这是长上下文 O(T²) 复杂度的第二个来源（第一个是打分）。{N('av_agg')}",
            f"<b>凸组合 = 稳定</b>：权重非负和 1，输出是 V 的加权平均，范数不超过 V 的最大范数。注意力天然不放大信号（推断：数学性质；源码体现为 softmax 后乘 V {NJ('softmax', 'av_agg')}）。",
            f"<b>flash 的第三次乘</b>：gemm_rs(acc_o, tOrP, tOrVt, ...)——P 在寄存器（rs=register×shared），V 在共享内存。acc_o 是 fp32 累加器，跨块增量更新。{F(FK, 'gemm_rs_pv')}",
            f"<b>聚合后还要合头 + c_proj</b>：12 个头的 64 维输出拼回 768，再过输出投影让头间信息混合。{NJ('head_merge', 'out_proj')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"nanoGPT 合头注释原话：<code>\"re-assemble all head outputs side by side\"</code>。{L('nanoGPT', 'model.py', 72, 're-assemble')}"},
        {"t": "note", "kind": "src", "x": f"flash 的 acc_o 跨块累加：每个 K/V 块算完 P_block·V_block 后加进 acc_o，但要先用 exp(m_old-m_new) 重缩放旧的 acc_o（08 节详解）。{F(FK, 'gemm_rs_pv')} · {F(SM, 'rescale_o')}"},
    ],
    files=[
        {"loc": N("av_agg"), "what": "nanoGPT 聚合一行"},
        {"loc": C("sa_v1_ctx"), "what": "ch03 聚合一行"},
        {"loc": N("head_merge"), "what": "合头：transpose+contiguous+view"},
        {"loc": N("out_proj"), "what": "输出投影 c_proj + dropout"},
        {"loc": F(FK, "gemm_rs_pv"), "what": "flash 聚合 GEMM（寄存器×共享内存）"},
    ],
    params=[
        {"name": "聚合内维", "default": "T", "note": "不是 d_h！P(T,T)@V(T,d_h)", "loc": N("av_agg")},
        {"name": "c_proj", "default": "Linear(768,768)", "note": "头间混合。无它各头老死不相往来", "loc": N("out_proj")},
        {"name": "resid_dropout", "default": GC("dropout")["default"], "note": "输出投影后 dropout，默认 0.0", "loc": N("out_proj")},
    ],
    flow=[
        f"<b>输入</b>：P (B,12,T,T) 权重，V (B,12,T,64) 内容。{NJ('softmax', 'head_reshape_v')}",
        "<b>处理</b>：批量 GEMM，内维 T。每行输出 = V 各行加权和。",
        f"<b>输出</b>：O (B,12,T,64) → 合头 (B,T,768) → c_proj。{NJ('av_agg', 'head_merge', 'out_proj')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么输出投影不可省？</b>拆头后各头独立算注意力，若不混合，768 维里 12 段永远各自为政。c_proj 让「头 3 发现的信息」能影响「头 7 的输出维度」。ch03 的 out_proj 同理。{N('out_proj')} · {C('mha_out_proj')}"},
        {"t": "p", "x": f"<b>为什么 flash 的 P 在寄存器？</b>P_block 只有 kBlockM×kBlockN（如 128×64），够小放寄存器；V 在共享内存供所有线程复用。gemm_rs 的 rs 就是 register×shared。这是 tiling 的精髓：中间量不落 HBM。{F(FK, 'gemm_rs_pv')}（tiling 细节为推断，函数名 rs 与调用为源码事实）"},
    ],
    pitfalls=[
        {"wrong": "「聚合的内维也是 64」", "right": "是 T。P 的列数 = V 的行数 = T。形状对账：(T,T)@(T,64)。", "loc": N("av_agg")},
        {"wrong": "「注意力输出可以任意大」", "right": "凸组合保证 ||O||≤max||V||。爆炸只能来自 V 本身或后续 MLP，不来自注意力聚合。", "loc": NJ("softmax", "av_agg")},
    ],
))

# ---------------------------------------------------------------- M7
modules.append(dict(
    id="m7", tag="MULTI-HEAD", title="多头：不是 12 个模块，是一次 reshape",
    lead="多头注意力最反直觉的事实：12 个头只有一套 c_attn 参数。768 维被 view 成 (12,64)，transpose 把头提到批量维，12 个头的打分/聚合一次批量 GEMM 发射。头数↑每头维度↓，总参数量不变。ch03 先写 ModuleList 笨办法再写 view 版，正是为了让你看清「多头=reshape」。",
    analogy="不是开 12 场独立会议（12 套人马），而是把一场大会的 768 人分成 12 个小组（每组 64 人），各组同时讨论不同话题。分组只是「重新排座位」（view/transpose），不增加人员（参数）。讨论完各组纪要拼回一份大纪要（合头），再润色（c_proj）。",
    defn="MultiHead(X) = Concat(head_1..head_h)·W_o，head_i = Attention(XW_q^i, XW_k^i, XW_v^i)。实现上 W_q^i 是 W_q 的列切片，所以一次大 GEMM + view 等价于 h 次小 GEMM。nanoGPT：view(B,T,12,64).transpose(1,2) → (B,12,T,64)。批量矩阵乘对 (B,12) 广播。",
    purpose=[
        {"t": "p", "x": f"ch03 对照：MultiHeadAttentionWrapper 用 ModuleList 堆 num_heads 个 CausalAttention（每个独立参数）{C('mha_wrapper')}；MultiHeadAttention 用一套 Linear + view 拆头 {C('mha_class')}。后者 head_dim = d_out//num_heads，参数量与前者相同（当 d_out 固定）。{C('mha_head_dim')}"},
        {"t": "ul", "x": [
            f"<b>为什么提头到批量维</b>：PyTorch matmul 对前导维广播。(B,12,T,64)@(B,12,64,T) 一次发射 B×12 个 GEMM。头若是独立模块要 12 次 Python 调用。{N('head_reshape_q')}",
            f"<b>整除约束</b>：n_embd % n_head == 0，否则 assert 崩。768/12=64。{N('assert_heads')}",
            f"<b>每头维度决定缩放</b>：√64 不是 √768。头数改变 → 每头维度改变 → 缩放改变。{N('qk_score')}",
            f"<b>合头要 contiguous</b>：transpose 改步长不改内存，view 要求连续，中间真拷贝一次。{N('head_merge')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"ch03 注释原话：<code>\"Reduce the projection dim to match desired output dim\"</code>——head_dim = d_out//num_heads 的动机。{C('mha_head_dim')}"},
        {"t": "note", "kind": "src", "x": f"ch03 的 assert 原话：<code>\"d_out must be divisible by num_heads\"</code>。{C('mha_assert')}"},
    ],
    files=[
        {"loc": C("mha_wrapper"), "what": "ch03 笨办法：ModuleList 堆叠"},
        {"loc": C("mha_class"), "what": "ch03 工业写法：view 拆头"},
        {"loc": N("head_reshape_q"), "what": "nanoGPT 拆头 view+transpose"},
        {"loc": N("head_merge"), "what": "nanoGPT 合头"},
        {"loc": N("assert_heads"), "what": "nanoGPT 整除断言"},
    ],
    params=[
        {"name": "n_head", "default": GC("n_head")["default"], "note": "12。头数↑每头维度↓，总参数不变", "loc": f"model.py:{GC('n_head')['line']}"},
        {"name": "head_dim", "default": "64 (=768/12)", "note": "缩放 √64、QK^T 内维都是它", "loc": N("qk_score")},
        {"name": "n_embd % n_head", "default": "==0", "note": "硬约束，不整除直接崩", "loc": N("assert_heads")},
    ],
    flow=[
        f"<b>拆</b>：(B,T,768) → view (B,T,12,64) → transpose (B,12,T,64)。{N('head_reshape_q')}",
        f"<b>算</b>：12 头并行打分 + 聚合（批量 GEMM）。{NJ('qk_score', 'av_agg')}",
        f"<b>合</b>：(B,12,T,64) → transpose → contiguous → view (B,T,768) → c_proj。{NJ('head_merge', 'out_proj')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么要多头而不是一个大头？</b>不同头可以学不同的「关注模式」（语法/语义/位置/共指）。单头只能学一种平均模式。多头 = 多个子空间各自开会，表达力更强（推断：公认动机；源码体现为拆头结构 {N('head_reshape_q')}）。"},
        {"t": "p", "x": f"<b>为什么头数增加不增加参数？</b>W_q 总是 (768,768)，拆成 12 份每份 (768,64) 还是 6 份每份 (768,128)，总元素数不变。变的是「视角粒度」。{N('c_attn')}"},
    ],
    pitfalls=[
        {"wrong": "「12 个头 = 12 套 c_attn」", "right": "一套。view/transpose 零拷贝换视角。数参数量别乘 12。", "loc": NJ("c_attn", "head_reshape_q")},
        {"wrong": "「头越多越好」", "right": "头数↑每头维度↓，单头表达力下降。768 维拆 768 个头每头 1 维，注意力退化成标量打分。存在最优粒度。", "loc": N("assert_heads")},
    ],
))

# ---------------------------------------------------------------- M8
modules.append(dict(
    id="m8", tag="FLASH / ONLINE SOFTMAX", title="FlashAttention：一个恒等式消灭 T×T 显存",
    lead="标准注意力的显存瓶颈：S=QK^T 和 P=softmax(S) 都是 T×T，T=4096 时每头 64MB（fp32），12 头×batch 轻松上 GB。FlashAttention 的洞察：softmax 的「减最大值」可以<b>分块增量</b>做。每来一块新 K/V，更新行最大值 m，用 exp(m_old - m_new) 把旧的部分和与旧输出统一缩放——数学恒等，不是近似。于是 S/P 永远只存在于寄存器/共享内存的小块里，HBM 里只有 Q/K/V/O。这就是「在线 softmax」。",
    analogy="你要算全班 40 人的加权平均分，但名单分 4 批送到。笨办法：等 40 人全到齐再算（物化 T×T）。聪明办法：每来一批就更新「目前最高分」，若新批刷新了最高分，把之前累计的加权和按 exp(旧最高-新最高) 打折修正，再加新批的贡献。任何时刻手里只有「当前最高分 + 累计和 + 累计输出」三个小量——这就是在线 softmax。",
    defn="恒等式：softmax 分子分母同乘 e^(-m) 不变。分块时设已处理块的最大值 m_old、部分和 l_old、部分输出 O_old；新块最大值 m_new = max(m_old, max(S_new))。缩放因子 α = e^(m_old - m_new)。更新：l_new = α·l_old + Σe^(S_new - m_new)；O_new = α·O_old + e^(S_new - m_new)·V_new。最后 O = O_final / l_final。全程不需要完整 S。flash 用 exp2 域：α = exp2((m_old - m_new)·scale_log2)。",
    purpose=[
        {"t": "p", "x": f"源码核心就 5 行（softmax.h 的 softmax_rescale_o）：① 存旧 max {F(SM, 'max_prev_copy')} → ② 更新 max（reduce_max zero_init=false）→ ③ 算缩放因子 {F(SM, 'rescale_factor')} → ④ 缩放部分和 {F(SM, 'rescale_sum')} 与部分输出 {F(SM, 'rescale_o')} → ⑤ 新块 exp2 + 累加。第一块走 Is_first 分支直接初始化。{F(SM, 'is_first')}"},
        {"t": "ul", "x": [
            f"<b>kernel 主循环</b>：compute_attn_1rowblock 处理一个 query 块（kBlockM 行），倒序遍历 K/V 块（kBlockN 列）。每块：load K/V → gemm QK^T → apply_mask → softmax_rescale_o → gemm P·V 累加进 acc_o。{F(FK, 'rowblock_fn')} · {F(FK, 'nblock_loop')}",
            f"<b>预取下一块 K</b>：cp_async 异步拷贝 n_block-1 的 K，与当前块计算重叠——隐藏显存延迟。{F(FK, 'prefetch_k')}",
            f"<b>最后归一</b>：normalize_softmax_lse 把 acc_o 除以 l_final，并输出 lse = m·scale + log(l)（反向传播用）。{F(FK, 'normalize')} · {F(SM, 'normalize_fn')}",
            f"<b>为什么倒序</b>：因果掩码下靠后的块全可见，先算无掩码块（Is_first 只发生在第一个处理的块），掩码块最后。主循环无分支。{F(FK, 'nblock_loop')} · {F(FK, 'rescale_first')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"flash 注释原话（FFMA 动机）：<code>\"This allows the compiler to use the ffma instruction instead of fadd and fmul separately.\"</code>{L('flash-attention', SM, 80, 'ffma')}"},
        {"t": "note", "kind": "src", "x": f"重缩放因子源码：<code>float scores_scale = exp2f((scores_max_prev(mi) - scores_max_cur) * softmax_scale_log2);</code>——这就是 e^(m_old - m_new) 的 exp2 域写法。{F(SM, 'rescale_factor')}"},
        {"t": "note", "kind": "infer", "x": "「HBM 里只有 Q/K/V/O，S/P 不落盘」由 kernel 结构推出（acc_s/acc_o 是寄存器张量，gemm_rs 的 P 在寄存器）；具体 tiling 尺寸 kBlockM/kBlockN 随 headdim/架构变化，未在单一文件确认所有组合。"},
    ],
    files=[
        {"loc": F(SM, "rescale_fn"), "what": "在线 softmax 重缩放：核心 5 行"},
        {"loc": F(SM, "rescale_factor"), "what": "α = exp2((m_old-m_new)·scale_log2)"},
        {"loc": F(SM, "rescale_o"), "what": "旧输出 acc_o 统一缩放"},
        {"loc": F(FK, "rowblock_fn"), "what": "前向 kernel：一个 query 块全流程"},
        {"loc": F(FK, "nblock_loop"), "what": "倒序遍历 K/V 块"},
        {"loc": F(FK, "normalize"), "what": "最终归一 + lse 输出"},
    ],
    params=[
        {"name": "Is_first", "default": "masking_step==0", "note": "第一块直接初始化 max/sum，后续块走重缩放", "loc": F(FK, "rescale_first")},
        {"name": "Check_inf", "default": "Is_causal||Is_local", "note": "有掩码才检查 -inf，防 NaN", "loc": F(FK, "rescale_first")},
        {"name": "scale_log2", "default": "softmax_scale·log2(e)", "note": "exp2 域缩放，FFMA 一条指令", "loc": F(SM, "exp2_trick")},
        {"name": "kBlockM/kBlockN", "default": "随 headdim/架构", "note": "tiling 尺寸，kernel_traits 定义", "loc": F(FK, "rowblock_fn")},
    ],
    flow=[
        f"<b>输入</b>：Q 块（kBlockM 行）常驻寄存器/共享内存。{F(FK, 'rowblock_fn')}",
        f"<b>每块</b>：load K/V → S_block=QK^T → mask → 更新 m,l,O（重缩放）→ acc_o += P_block·V_block。{F(FK, 'nblock_loop')} · {F(SM, 'rescale_fn')}",
        f"<b>输出</b>：O = acc_o / l_final，lse = m·scale + log(l)。HBM 无 T×T。{F(FK, 'normalize')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么这是恒等不是近似？</b>softmax(x) = softmax(x-c) 对任意 c 成立。分块只是把「全局减 max」拆成「增量减 max + 修正旧贡献」，代数上完全等价。浮点误差级别差异，无近似损失。{F(SM, 'rescale_factor')}"},
        {"t": "p", "x": f"<b>为什么省显存就能提速？</b>T×T 的 S/P 写回 HBM 再读回是带宽瓶颈（O(T²) 访存）。不落盘后访存降为 O(T·d)（Q/K/V/O），计算不变但带宽压力骤减。GPU 注意力是 memory-bound，省访存=提速（推断：体系结构动机；源码体现为 acc_s/acc_o 寄存器张量 {F(FK, 'gemm_rs_pv')}）。"},
        {"t": "p", "x": f"<b>为什么还要输出 lse？</b>反向传播需要 softmax 的归一化信息。lse = log(Σe^(x-m)) + m 恰好是 log-sum-exp，反向时用它重建概率而不需存 P。{F(SM, 'lse')} · {F(FK, 'normalize')}"},
    ],
    pitfalls=[
        {"wrong": "「FlashAttention 是近似注意力」", "right": "精确等价。在线 softmax 是恒等变形，不是低秩/稀疏近似。输出差异仅浮点舍入。", "loc": F(SM, "rescale_factor")},
        {"wrong": "「分块后每块独立 softmax 再平均」", "right": "错！必须用 exp(m_old-m_new) 重缩放旧贡献。直接平均各块 softmax 是错的（各块 max 不同）。", "loc": F(SM, "rescale_sum") + " · " + F(SM, "rescale_o")},
        {"wrong": "「flash 不需要缩放因子」", "right": "需要，只是融进 exp2 指数（scale_log2）。漏掉缩放照样饱和。", "loc": F(SM, "exp2_trick")},
    ],
    labs=[{"id": "online", "title": "在线 Softmax 实验室：分块增量 vs 全局", "sub": "8 个分数分 2 块处理。逐步展示 m/l/O 的更新与重缩放因子 α，对照全局 softmax 结果——完全一致。"}],
))

# ---------------------------------------------------------------- M9
modules.append(dict(
    id="m9", tag="MQA/GQA & OPS", title="MQA/GQA 与运维入口：KV 头可以比 Q 头少",
    lead="推理时 KV cache 是显存大头。MQA（Multi-Query）让所有 Q 头共享 1 组 K/V；GQA（Grouped-Query）折中：Q 头分组，每组共享 1 组 K/V。flash_attn_func 原生支持：K/V 头数少于 Q 头数即可，Q 头数必须被 K/V 头数整除。这是「用一点表达力换大量显存」的工程权衡。本节还给出 flash 的调用入口与关键默认值。",
    analogy="大会改分组讨论：原来 12 个会场各配一套资料（K/V），现在 4 个会场共享一套（GQA，12/4=3 组）。资料印刷量（KV cache）降到 1/3，讨论质量略降但可接受。MQA 是极端：12 个会场共用 1 套资料。",
    defn="flash_attn_func(q, k, v, ...)：q (B,S,H,d)，k/v (B,S,H_kv,d)，要求 H % H_kv == 0。H_kv=1 即 MQA，1<H_kv<H 即 GQA，H_kv=H 即标准 MHA。文档原话：head 0,1,2 of Q attend to head 0 of K,V。causal 掩码对齐到注意力矩阵右下角（bottom right），支持 q/k 不等长。",
    purpose=[
        {"t": "p", "x": f"flash_attn_func 签名与默认值：dropout_p=0.0, softmax_scale=None（→1/√headdim）, causal=False, window_size=(-1,-1)（无限上下文）, softcap=0.0（关闭）。{F(PY, 'func_def')} · {F(PY, 'scale_default')} · {F(PY, 'causal_default')}"},
        {"t": "ul", "x": [
            f"<b>MQA/GQA 支持</b>：文档原话 <code>\"Supports multi-query and grouped-query attention (MQA/GQA) by passing in KV with fewer heads than Q\"</code>。{F(PY, 'doc_mqa')}",
            f"<b>causal 对齐</b>：文档原话 <code>\"the causal mask is aligned to the bottom right corner\"</code>——q 短 k 长时（如解码阶段）掩码右下角对齐，不是左上角。{F(PY, 'doc_causal_align')}",
            f"<b>scale 回退</b>：forward 里 softmax_scale is None 时取 q.shape[-1]**(-0.5)。{F(PY, 'scale_fallback')}",
            f"<b>nanoGPT 不用 MQA/GQA</b>：GPT-2 是标准 MHA（H_kv=H=12）。MQA/GQA 是 Llama-2 70B 之后的主流选择（推断：模型史；nanoGPT 源码 H_kv=H {N('c_attn')}）。",
        ]},
        {"t": "note", "kind": "comment", "x": f"window_size 注释原话：<code>\"-1 means infinite context window\"</code>。softcap 注释：<code>\"0.0 means deactivated\"</code>。{L('flash-attention', PY, 1163, 'infinite context window')}"},
        {"t": "note", "kind": "infer", "x": "「KV cache 是推理显存大头」是推理引擎常识（本站 vLLM/Mooncake 课有源码级拆解）；flash-attention 仓库本身是 kernel 库不含 KV cache 管理，未在此仓库确认 cache 细节。"},
    ],
    files=[
        {"loc": F(PY, "func_def"), "what": "flash_attn_func 主入口签名"},
        {"loc": F(PY, "doc_mqa"), "what": "MQA/GQA 文档说明"},
        {"loc": F(PY, "doc_causal_align"), "what": "causal 右下角对齐文档"},
        {"loc": F(PY, "scale_fallback"), "what": "scale None 回退 1/√headdim"},
    ],
    params=[
        {"name": "causal", "default": "False", "note": "默认关！自回归必须显式 True", "loc": F(PY, "causal_default")},
        {"name": "window_size", "default": "(-1,-1)", "note": "无限上下文；滑窗注意力设有限值", "loc": F(PY, "window_default")},
        {"name": "softcap", "default": "0.0", "note": "关闭；>0 启用 logit 软帽（Gemma-2 用）", "loc": F(PY, "softcap_default")},
        {"name": "H % H_kv", "default": "==0", "note": "GQA 整除约束", "loc": F(PY, "doc_mqa")},
    ],
    flow=[
        f"<b>输入</b>：q (B,S,H,d)，k/v (B,S,H_kv,d)。{F(PY, 'func_def')}",
        "<b>处理</b>：kernel 按 H/H_kv 分组复用 K/V；scale None 回退 1/√d。",
        f"<b>输出</b>：O (B,S,H,d) + lse。{F(PY, 'scale_fallback')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 KV 头可以少？</b>推理时每个新 token 都要存 K/V（cache），Q 不存。K/V 头数 ÷n 直接让 cache ÷n。表达力损失可被训练补偿。这是「存储不对称」带来的优化空间（推断：动机；flash 文档明说支持 {F(PY, 'doc_mqa')}）。"},
        {"t": "p", "x": f"<b>为什么 causal 默认 False？</b>flash 是通用注意力 kernel，也服务 encoder（双向）场景。自回归是调用方的责任。忘传 causal=True 是经典 bug——模型能偷看未来，训练 loss 虚低。{F(PY, 'causal_default')}"},
    ],
    pitfalls=[
        {"wrong": "「flash_attn_func 默认开因果掩码」", "right": "默认 causal=False。自回归必须显式传 True，否则泄露未来。", "loc": F(PY, "causal_default")},
        {"wrong": "「GQA 的 Q/K/V 头数必须相等」", "right": "只需 H % H_kv == 0。K/V 头少是特性不是 bug。", "loc": F(PY, "doc_mqa")},
        {"wrong": "「causal 掩码总是左上角对齐」", "right": "flash 对齐右下角。q 短 k 长时（解码）左上角对齐会遮错位置。", "loc": F(PY, "doc_causal_align")},
    ],
))

# ---------------------------------------------------------------- steps
steps = []
def step(n, phase, actor, title, io, why, loc, fast=False, fastNote=None):
    d = dict(n=n, phase=phase, actor=actor, title=title, io=io, why=why, loc=loc, fast=fast)
    if fastNote: d["fastNote"] = fastNote
    steps.append(d)

step(1, "投影", "c_attn", "第一次乘：一次 GEMM 出 Q/K/V",
     "x (B,T,768) @ W (768,2304) → (B,T,2304) → split 3×(B,T,768)",
     "三张角色表融合成一张大表。ch03 教学版是三个独立 Linear。参数量 768×2304≈177 万/层。",
     NJ("c_attn", "qkv_split") + " · " + C("sa_v2_linear"), True)
step(2, "拆头", "view+transpose", "768 → 12 头 × 64 维，头进批量维",
     "(B,T,768) → (B,T,12,64) → (B,12,T,64)",
     "零拷贝 reshape。12 个头的矩阵乘一次批量发射。多头不是 12 套参数。",
     N("head_reshape_q") + " · " + C("mha_view"), True)
step(3, "打分", "q @ k^T", "第二次乘：T×T 相关度表 + 缩放",
     "(B,12,T,64) @ (B,12,64,T) → (B,12,T,T)，× 1/√64",
     "S[i][j] = query_i·key_j。不对称（Q≠K）。缩放防 softmax 饱和。数值例：journey 打分 [0.9544,1.4950,...]。",
     N("qk_score") + " · " + CJ("scores_row", "scale_sqrt"), True,
     "flash 快路径：这一步在 kernel 内算，S_block 只在寄存器，不落 HBM。")
step(4, "掩码", "masked_fill / apply_mask", "未来位置填 -inf",
     "S[...,i,j>i] = -inf",
     "nanoGPT 用 tril buffer==0 处填；flash 按坐标现算零显存。填 0 是经典 bug（e^0=1 泄露未来）。",
     NJ("mask_buffer", "mask_fill") + " · " + F(FK, "apply_mask"), False)
step(5, "归一", "softmax / online", "分数变概率：每行和为 1",
     "P = softmax(S, dim=-1)，(B,12,T,T)",
     "手动：减行 max→exp→除行和。flash：在线增量，每块更新 m/l 并用 exp(m_old-m_new) 重缩放旧贡献——恒等变形。",
     N("softmax") + " · " + F(SM, "rescale_fn"), True,
     "flash 核心：scores_scale = exp2((m_prev - m_cur)·scale_log2)，row_sum 与 acc_o 同乘它。")
step(6, "聚合", "att @ v / gemm_rs", "第三次乘：按权重混合 V",
     "(B,12,T,T) @ (B,12,T,64) → (B,12,T,64)",
     "O[i] = Σ_j P[i][j]·V[j]，凸组合。内维是 T 不是 64。flash 里 P 在寄存器、V 在共享内存，acc_o 跨块累加。",
     N("av_agg") + " · " + F(FK, "gemm_rs_pv"), True)
step(7, "合头", "transpose+contiguous+view", "12 头拼回 768",
     "(B,12,T,64) → (B,T,12,64) → contiguous → (B,T,768)",
     "transpose 改步长，view 要连续内存，contiguous 真拷贝一次。元素总数守恒。",
     N("head_merge") + " · " + C("mha_context"), True)
step(8, "出口", "c_proj + dropout", "输出投影：头间信息混合",
     "(B,T,768) @ W_o (768,768) → dropout → 残差汇入",
     "无 c_proj 各头老死不相往来。投影后残差 x+attn(...) 汇入主干。",
     NJ("out_proj", "residual_attn"), False)

# ---------------------------------------------------------------- structs
structs = []
structs.append({
    "name": "GPTConfig", "loc": f"model.py:{CLS('GPTConfig')['line']}", "kind": "dataclass",
    "note": "注意力相关：n_embd=投影内维，n_head=拆头数，block_size=掩码 buffer 尺寸，dropout=attn/resid 共用。",
    "fields": [{"name": f["name"], "type": f["type"], "line": f["line"],
                "comment": ("默认 " + str(f["default"]) if f["default"] else "") + (" · " + f["comment"] if f["comment"] else "")}
               for f in NG["gptconfig"]],
})
c = CLS("CausalSelfAttention")
structs.append({
    "name": "CausalSelfAttention", "loc": f"model.py:{c['line']}", "kind": "class",
    "note": "注意力的全部家当：c_attn（融合投影）、c_proj（输出投影）、两个 dropout、bias buffer（掩码）、flash 开关。",
    "fields": [{"name": "self." + m["name"], "type": m["rhs"], "line": m["line"], "comment": m["comment"] or ""}
               for m in NG["init_members"].get("CausalSelfAttention", [])],
})
structs.append({
    "name": "flash_attn_func 签名", "loc": f"{PY}:{FL['anchors'][PY]['func_def']['line']}", "kind": "python API",
    "note": "主入口参数与默认值（脚本从源码解析）。causal 默认 False 是经典坑。",
    "fields": [
        {"name": "q / k / v", "type": "(B,S,H,d) / (B,S,H_kv,d)", "line": FL["anchors"][PY]["func_def"]["line"], "comment": "H % H_kv == 0 支持 MQA/GQA"},
        {"name": "dropout_p", "type": "float = 0.0", "line": 1160, "comment": "评估时设 0"},
        {"name": "softmax_scale", "type": "float = None", "line": FL["anchors"][PY]["scale_default"]["line"], "comment": "None → 1/√headdim"},
        {"name": "causal", "type": "bool = False", "line": FL["anchors"][PY]["causal_default"]["line"], "comment": "自回归必须显式 True"},
        {"name": "window_size", "type": "(int,int) = (-1,-1)", "line": FL["anchors"][PY]["window_default"]["line"], "comment": "-1 = 无限上下文"},
        {"name": "softcap", "type": "float = 0.0", "line": FL["anchors"][PY]["softcap_default"]["line"], "comment": "0 = 关闭"},
    ],
})
structs.append({
    "name": "Softmax<kNRows> (CUDA)", "loc": f"{SM}:129", "kind": "device struct",
    "note": "在线 softmax 的状态：row_max（行最大值 m）、row_sum（部分和 l）。两个寄存器张量就是「全部记忆」。",
    "fields": [
        {"name": "row_max", "type": "TensorT (fp32)", "line": 132, "comment": "增量更新的行最大值 m"},
        {"name": "row_sum", "type": "TensorT (fp32)", "line": 132, "comment": "部分和 l，重缩放时乘 α"},
        {"name": "softmax_rescale_o", "type": "Is_first / Check_inf 模板", "line": FL["anchors"][SM]["rescale_fn"]["line"], "comment": "核心：更新 m,l 并重缩放 acc_o"},
        {"name": "normalize_softmax_lse", "type": "fp32", "line": FL["anchors"][SM]["normalize_fn"]["line"], "comment": "最终 acc_o/l，输出 lse"},
    ],
})
structs.append({
    "name": "ch03 注意力类阶梯", "loc": "ch03.ipynb cell#22-35", "kind": "notebook",
    "note": "从 26 行单头到 74 行多头的教学阶梯。",
    "fields": [
        {"name": "SelfAttention_v1", "type": "nn.Parameter ×3", "line": CH["anchors"]["sa_v1_class"]["line"], "comment": f"cell#{CH['anchors']['sa_v1_class']['cell']}"},
        {"name": "SelfAttention_v2", "type": "nn.Linear ×3", "line": CH["anchors"]["sa_v2_class"]["line"], "comment": f"cell#{CH['anchors']['sa_v2_class']['cell']}"},
        {"name": "CausalAttention", "type": "+triu mask +dropout", "line": CH["anchors"]["causal_class"]["line"], "comment": f"cell#{CH['anchors']['causal_class']['cell']}"},
        {"name": "MultiHeadAttentionWrapper", "type": "ModuleList", "line": CH["anchors"]["mha_wrapper"]["line"], "comment": f"cell#{CH['anchors']['mha_wrapper']['cell']}"},
        {"name": "MultiHeadAttention", "type": "view/transpose", "line": CH["anchors"]["mha_class"]["line"], "comment": f"cell#{CH['anchors']['mha_class']['cell']}"},
    ],
})

# ---------------------------------------------------------------- params
def P(name, default, cat, note, I, Fq, T, loc, comment=None):
    d = dict(n=name, c=cat, d=str(default), x=note, I=I, F=Fq, T=T, loc=loc)
    if comment: d["comment"] = comment
    return d

params = [
    P("n_embd", GC("n_embd")["default"], "形状", "投影内维 768。c_attn 768→2304。", 3, 1, False, f"model.py:{GC('n_embd')['line']}"),
    P("n_head", GC("n_head")["default"], "形状", "12 头。头数↑每头维度↓，总参数不变。", 3, 2, True, f"model.py:{GC('n_head')['line']}"),
    P("head_dim", "64 (=768/12)", "形状", "缩放 √64、QK^T 内维。不是 768。", 3, 1, True, N("qk_score")),
    P("缩放 1/√d_k", "1/math.sqrt(k.size(-1))", "注意力", "=1/8。乘在打分上，softmax 之前。", 3, 1, True, N("qk_score")),
    P("mask 填充", "float('-inf')", "注意力", "e^-inf=0。填 0 泄露未来，经典 bug。", 3, 1, True, N("mask_fill")),
    P("softmax dim", "-1", "注意力", "按 key 维。每 query 一套和为 1 权重。", 3, 1, True, N("softmax")),
    P("is_causal (SDPA)", "True", "注意力", "nanoGPT 快路径恒开因果。", 2, 1, False, N("sdpa")),
    P("causal (flash)", "False", "易误解", "flash 默认关！自回归必须显式 True。", 3, 3, True, F(PY, "causal_default")),
    P("softmax_scale (flash)", "None → 1/√headdim", "注意力", "None 时 forward 回退 q.shape[-1]**-0.5。", 2, 2, False, F(PY, "scale_fallback")),
    P("window_size (flash)", "(-1,-1)", "注意力", "-1=无限上下文。滑窗设有限值。", 2, 2, False, F(PY, "window_default"), "-1 means infinite context window"),
    P("softcap (flash)", "0.0", "注意力", "0=关闭。>0 启用 logit 软帽。", 1, 1, False, F(PY, "softcap_default"), "0.0 means deactivated"),
    P("dropout_p (flash)", "0.0", "正则", "评估时设 0。训练注意力 dropout。", 2, 2, False, F(PY, "func_def")),
    P("attn_dropout (nanoGPT)", GC("dropout")["default"], "正则", "softmax 后对权重 dropout，默认 0.0。", 2, 2, False, N("attn_dropout")),
    P("bias (nanoGPT)", GC("bias")["default"], "易误解", "Linear True / lm_head False / ch03 False，三处不一致。", 2, 1, True, f"model.py:{GC('bias')['line']}", GC("bias")["comment"]),
    P("qkv_bias (ch03)", "False", "教学对照", "教学版默认无偏置。", 1, 2, True, C("sa_v2_linear")),
    P("H % H_kv (GQA)", "==0", "形状", "Q 头数必须被 KV 头数整除。", 2, 2, False, F(PY, "doc_mqa")),
    P("Is_first (flash)", "masking_step==0", "kernel", "第一块初始化 m/l，后续重缩放。", 2, 1, False, F(FK, "rescale_first")),
    P("Check_inf (flash)", "Is_causal||Is_local", "kernel", "有掩码才查 -inf 防 NaN。", 2, 1, False, F(FK, "rescale_first")),
    P("scale_log2 (flash)", "scale·log2(e)", "kernel", "exp2 域缩放，FFMA 一条指令。", 2, 1, True, F(SM, "exp2_trick")),
    P("n_block 遍历方向", "倒序 --n_block", "kernel", "因果下先算全可见块，掩码块最后。", 1, 1, True, F(FK, "nblock_loop")),
]

criteria = [
    {"k": "影响大（I=3）", "x": "改错结果全错或泄露未来：缩放、掩码值、归一化轴、causal 开关、维度。"},
    {"k": "常调（F=3）", "x": "日常会动：causal、dropout、window_size、头数配比。"},
    {"k": "易误解（T）", "x": "默认值/语义与直觉相反：flash causal 默认 False、√64 不是 √768、-inf 不是 0、多头不是多套参数、倒序遍历。"},
]

# ---------------------------------------------------------------- glossary
glossary = [
    {"en": "Self-Attention", "cn": "自注意力", "x": "softmax(QK^T/√d)V。三次矩阵乘夹一次归一。"},
    {"en": "Query (Q)", "cn": "查询", "x": "「我想找什么」。X·W_q。"},
    {"en": "Key (K)", "cn": "键", "x": "「我的检索标签」。X·W_k。"},
    {"en": "Value (V)", "cn": "值", "x": "「我的实际内容」。X·W_v。被加权聚合的对象。"},
    {"en": "QK^T", "cn": "打分矩阵", "x": "S[i][j]=q_i·k_j。T×T，不对称。第二次矩阵乘。"},
    {"en": "Scaling 1/√d_k", "cn": "缩放", "x": "方差归一防 softmax 饱和。d_k 是每头维度。"},
    {"en": "Causal Mask", "cn": "因果掩码", "x": "j>i 填 -inf，不许看未来。训练推理语义一致的关键。"},
    {"en": "Softmax", "cn": "软最大化", "x": "exp 后行归一。减最大值是恒等变形防溢出。"},
    {"en": "Online Softmax", "cn": "在线 softmax", "x": "分块增量更新 m/l/O，exp(m_old-m_new) 重缩放旧贡献。FlashAttention 核心。"},
    {"en": "FlashAttention", "cn": "闪电注意力", "x": "tiling + 在线 softmax，S/P 不落 HBM。精确等价非近似。"},
    {"en": "Tiling", "cn": "分块", "x": "把 T×T 切成 kBlockM×kBlockN 小块，在寄存器/共享内存算。"},
    {"en": "kBlockM / kBlockN", "cn": "块尺寸", "x": "query 块行数 / key 块列数。随 headdim/架构变化。"},
    {"en": "row_max (m)", "cn": "行最大值", "x": "在线 softmax 的增量最大值。重缩放因子的来源。"},
    {"en": "row_sum (l)", "cn": "部分和", "x": "Σe^(x-m) 的增量累计。最终归一的分母。"},
    {"en": "Rescale factor α", "cn": "重缩放因子", "x": "exp(m_old-m_new)。新块刷新最大值时修正旧贡献。"},
    {"en": "LSE", "cn": "log-sum-exp", "x": "m·scale+log(l)。反向传播用它重建概率，不需存 P。"},
    {"en": "exp2 / FFMA", "cn": "2 底指数/融合乘加", "x": "e^x=2^(x·log2e)。exp2f 硬件指令 + FFMA 省指令。"},
    {"en": "Multi-Head (MHA)", "cn": "多头注意力", "x": "d 维拆 h 份各自注意力。一套参数，reshape 实现。"},
    {"en": "MQA", "cn": "多查询注意力", "x": "所有 Q 头共享 1 组 K/V。KV cache 最小。"},
    {"en": "GQA", "cn": "分组查询注意力", "x": "Q 头分组共享 K/V。MHA 与 MQA 的折中。"},
    {"en": "head_dim", "cn": "每头维度", "x": "d/h=64。缩放与 QK^T 内维。"},
    {"en": "SDPA", "cn": "缩放点积注意力", "x": "F.scaled_dot_product_attention。PyTorch 融合快路径。"},
    {"en": "Convex Combination", "cn": "凸组合", "x": "非负权重和 1 的加权平均。注意力输出落在 V 凸包内。"},
    {"en": "HBM", "cn": "高带宽显存", "x": "GPU 主显存。flash 的目标是让 S/P 不落这里。"},
    {"en": "Shared Memory", "cn": "共享内存", "x": "SM 片上高速存储。V 块放这里供线程复用。"},
    {"en": "Register", "cn": "寄存器", "x": "线程私有最快存储。P 块与 acc_o 在这里。"},
    {"en": "cp.async", "cn": "异步拷贝", "x": "预取下一块 K/V 与计算重叠，隐藏显存延迟。"},
    {"en": "Bottom-right causal", "cn": "右下角因果对齐", "x": "flash 的掩码对齐方式。q 短 k 长时与左上角不同。"},
    {"en": "Softcap", "cn": "logit 软帽", "x": "tanh 压缩打分防极端值。Gemma-2 用。0=关闭。"},
    {"en": "Sliding Window", "cn": "滑窗注意力", "x": "window_size 有限值，只看局部。长上下文省计算。"},
]

# ---------------------------------------------------------------- checklist
checklist = [
    {"i": "注意力 = 三次矩阵乘夹一次 softmax", "c": "源码支撑", "loc": NJ("c_attn", "qk_score", "av_agg"), "n": "投影/打分/聚合三次 GEMM 可逐行指认"},
    {"i": "QKV 融合投影 768→2304 后 split", "c": "源码支撑", "loc": NJ("c_attn", "qkv_split"), "n": "c_attn + split(n_embd, dim=2)"},
    {"i": "缩放是每头维度 √64", "c": "源码支撑", "loc": N("qk_score"), "n": "1.0/math.sqrt(k.size(-1))"},
    {"i": "打分矩阵不对称（Q≠K）", "c": "推断", "loc": N("qk_score"), "n": "q_i·k_j vs q_j·k_i，数学性质；源码体现为独立投影"},
    {"i": "掩码填 -inf 而非 0", "c": "源码支撑", "loc": N("mask_fill"), "n": "masked_fill(..., float('-inf'))"},
    {"i": "nanoGPT tril 与 ch03 triu 掩码等价", "c": "源码支撑", "loc": N("mask_buffer") + " · " + C("causal_triu"), "n": "1 的语义相反但配套"},
    {"i": "softmax 按行（dim=-1）归一", "c": "源码支撑", "loc": N("softmax"), "n": "F.softmax(att, dim=-1)"},
    {"i": "聚合内维是 T 不是 d_h", "c": "源码支撑", "loc": N("av_agg"), "n": "(B,nh,T,T)@(B,nh,T,hs)"},
    {"i": "注意力输出是 V 的凸组合", "c": "推断", "loc": NJ("softmax", "av_agg"), "n": "权重非负和 1 的数学性质"},
    {"i": "多头是一套参数 reshape，不是 12 套", "c": "源码支撑", "loc": NJ("c_attn", "head_reshape_q"), "n": "一套 c_attn + view/transpose"},
    {"i": "合头需 contiguous（transpose 改步长）", "c": "推断", "loc": N("head_merge"), "n": "源码有 .contiguous()；PyTorch 内存模型解释为推断"},
    {"i": "flash 在线 softmax 用 exp(m_old-m_new) 重缩放", "c": "源码支撑", "loc": F(SM, "rescale_factor") + " · " + F(SM, "rescale_sum") + " · " + F(SM, "rescale_o"), "n": "scores_scale=exp2f((prev-cur)*scale_log2)，row_sum 与 acc_o 同乘"},
    {"i": "在线 softmax 是恒等变形非近似", "c": "推断", "loc": F(SM, "rescale_factor"), "n": "softmax(x)=softmax(x-c) 数学恒等式；源码体现为增量结构"},
    {"i": "flash 用 exp2+FFMA 替代 exp", "c": "注释说明", "loc": F(SM, "exp2_trick") + " · " + F(SM, "ffma_comment"), "n": "注释原话 ffma instead of fadd and fmul"},
    {"i": "flash 全掩码行防 NaN（max=-inf 置 0）", "c": "源码支撑", "loc": F(SM, "neg_inf_guard") + " · " + F(SM, "lse"), "n": "max==-INFINITY?0.f；lse 对 sum==0/NaN 返回 inf"},
    {"i": "flash kernel 倒序遍历 K/V 块", "c": "源码支撑", "loc": F(FK, "nblock_loop"), "n": "for(;n_block>=n_block_min;--n_block)"},
    {"i": "倒序是为因果掩码下先算全可见块", "c": "推断", "loc": F(FK, "nblock_loop") + " · " + F(FK, "rescale_first"), "n": "由 masking_step 与 Is_first 结构推出"},
    {"i": "flash 预取下一块 K（cp.async）", "c": "源码支撑", "loc": F(FK, "prefetch_k"), "n": "copy(gmem_tiled_copy_QKV, tKgK(...,n_block-1))"},
    {"i": "flash 最终输出 lse 供反向传播", "c": "源码支撑", "loc": F(FK, "normalize") + " · " + F(SM, "lse"), "n": "normalize_softmax_lse 返回 lse"},
    {"i": "flash_attn_func causal 默认 False", "c": "源码支撑", "loc": F(PY, "causal_default"), "n": "签名 causal=False"},
    {"i": "flash scale None 回退 1/√headdim", "c": "源码支撑", "loc": F(PY, "scale_fallback") + " · " + F(PY, "doc_scale"), "n": "q.shape[-1]**(-0.5)；文档 Default to 1/sqrt(headdim)"},
    {"i": "flash 支持 MQA/GQA（H%H_kv==0）", "c": "注释说明", "loc": F(PY, "doc_mqa"), "n": "docstring 原话 Supports MQA/GQA"},
    {"i": "flash causal 掩码右下角对齐", "c": "注释说明", "loc": F(PY, "doc_causal_align"), "n": "docstring 原话 aligned to the bottom right corner"},
    {"i": "S/P 不落 HBM 是 flash 提速主因", "c": "推断", "loc": F(FK, "gemm_rs_pv"), "n": "memory-bound 体系结构推断；源码体现为寄存器/共享内存张量"},
    {"i": "kBlockM/kBlockN 具体数值", "c": "未确认", "loc": F(FK, "rowblock_fn"), "n": "随 headdim/架构在 kernel_traits 变化，未逐一确认所有组合"},
    {"i": "nanoGPT 不含 flash kernel 实现", "c": "源码支撑", "loc": N("sdpa"), "n": "只调用 F.scaled_dot_product_attention"},
    {"i": "KV cache 是推理显存大头", "c": "未确认", "loc": F(PY, "func_def"), "n": "flash 仓库是 kernel 库不含 cache 管理，见 vLLM/Mooncake 课"},
]

# ---------------------------------------------------------------- arch
arch = {
    "viewBox": "0 0 920 600",
    "zones": [
        {"x": 20, "y": 26, "w": 560, "h": 470, "label": "三次矩阵乘 · nanoGPT 手动路径（自下而上）"},
        {"x": 610, "y": 26, "w": 290, "h": 470, "label": "FlashAttention · 在线 softmax"},
        {"x": 20, "y": 520, "w": 880, "h": 64, "label": "点击跳转"},
    ],
    "nodes": [
        {"x": 40, "y": 430, "w": 240, "h": 48, "label": "x (B,T,768)", "sub": "输入", "m": "m2"},
        {"x": 40, "y": 356, "w": 240, "h": 52, "label": "① c_attn 投影", "sub": "768→2304 GEMM → Q/K/V", "m": "m3"},
        {"x": 320, "y": 356, "w": 240, "h": 52, "label": "拆头 view+transpose", "sub": "(B,12,T,64)", "m": "m7"},
        {"x": 40, "y": 270, "w": 240, "h": 52, "label": "② QK^T / √64", "sub": "打分 (B,12,T,T)", "m": "m4"},
        {"x": 320, "y": 270, "w": 240, "h": 52, "label": "mask(-inf) + softmax", "sub": "分数→概率 P", "m": "m5"},
        {"x": 40, "y": 184, "w": 240, "h": 52, "label": "③ att @ V", "sub": "聚合 (B,12,T,64)", "m": "m6"},
        {"x": 320, "y": 184, "w": 240, "h": 52, "label": "合头 + c_proj", "sub": "12×64→768 → W_o", "m": "m6"},
        {"x": 40, "y": 100, "w": 520, "h": 44, "label": "残差汇入 x = x + attn(ln_1(x))", "sub": "", "m": "m2"},
        {"x": 40, "y": 56, "w": 520, "h": 34, "label": "快路径：SDPA(is_causal=True) 一个融合调用 = ②③+mask+softmax", "sub": "", "m": "m8"},
        {"x": 630, "y": 60, "w": 250, "h": 44, "label": "Q 块常驻 (kBlockM 行)", "sub": "compute_attn_1rowblock", "m": "m8"},
        {"x": 630, "y": 120, "w": 250, "h": 44, "label": "倒序遍历 K/V 块", "sub": "for --n_block", "m": "m8"},
        {"x": 630, "y": 180, "w": 250, "h": 44, "label": "S_block=QK^T → mask", "sub": "寄存器，不落 HBM", "m": "m8"},
        {"x": 630, "y": 240, "w": 250, "h": 52, "label": "在线 softmax 重缩放", "sub": "α=exp2((m_old-m_new)·c)", "m": "m8"},
        {"x": 630, "y": 308, "w": 250, "h": 44, "label": "acc_o += P_block·V_block", "sub": "gemm_rs 寄存器×共享", "m": "m8"},
        {"x": 630, "y": 368, "w": 250, "h": 44, "label": "O = acc_o / l_final", "sub": "+ lse 供反向", "m": "m8"},
        {"x": 630, "y": 430, "w": 250, "h": 52, "label": "MQA/GQA：KV 头可少", "sub": "H % H_kv == 0", "m": "m9"},
        {"x": 40, "y": 540, "w": 130, "h": 34, "label": "① 投影", "sub": "", "m": "m3"},
        {"x": 190, "y": 540, "w": 130, "h": 34, "label": "② 打分", "sub": "", "m": "m4"},
        {"x": 340, "y": 540, "w": 130, "h": 34, "label": "掩码+softmax", "sub": "", "m": "m5"},
        {"x": 490, "y": 540, "w": 130, "h": 34, "label": "③ 聚合", "sub": "", "m": "m6"},
        {"x": 640, "y": 540, "w": 110, "h": 34, "label": "多头", "sub": "", "m": "m7"},
        {"x": 770, "y": 540, "w": 110, "h": 34, "label": "Flash", "sub": "", "m": "m8"},
    ],
    "arrows": [
        {"d": "M160 430 V 414", "hot": True},
        {"d": "M280 382 H 314", "hot": True},
        {"d": "M440 356 V 328", "hot": True},
        {"d": "M320 296 H 286", "hot": True},
        {"d": "M160 270 V 242", "hot": True},
        {"d": "M280 210 H 314", "hot": True},
        {"d": "M440 184 V 150", "hot": True},
        {"d": "M755 104 V 114", "hot": False},
        {"d": "M755 164 V 174", "hot": False},
        {"d": "M755 224 V 234", "hot": False},
        {"d": "M755 292 V 302", "hot": False},
        {"d": "M755 352 V 362", "hot": False},
        {"d": "M560 117 C 590 117, 600 82, 624 82", "hot": False, "dash": True},
    ],
    "labels": [
        {"x": 566, "y": 100, "t": "等价"},
        {"x": 300, "y": 348, "t": "第一次乘"},
        {"x": 300, "y": 262, "t": "第二次乘"},
        {"x": 300, "y": 176, "t": "第三次乘"},
    ],
}

# ---------------------------------------------------------------- home
num = FACTS["numeric"]
homeHTML = f"""
<div class="hero">
  <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
    大模型线性代数 · 第 2 课 · nanoGPT {NG['commit'][0]} + ch03 {CH['commit'][0]} + flash-attention {FL['commit'][0]}
  </div>
  <h2>Attention 不过是三次矩阵乘法：<br>从 QK^T 到 FlashAttention 的在线 Softmax</h2>
  <p>这份课程面向「会 C 和 Linux 命令行，但没接触过<b>注意力机制、QKV、因果掩码、多头、在线 softmax</b>」的读者。核心论点：注意力没有魔法，就是<b>三次矩阵乘法夹一次 Softmax</b>——投影出 Q/K/V、QK^T 打分、softmax 归一、@V 聚合。把这三步拆到源码行级后，再讲 FlashAttention 怎么用一个数学恒等式（分块增量 softmax）把 T×T 中间矩阵从显存里消灭。锚点三份：<b>nanoGPT</b>（工业实现）、<b>ch03</b>（教学阶梯）、<b>flash-attention</b>（CUDA kernel，softmax.h 行级拆解）。全部行号脚本解析、构建期校验。</p>
  <div class="meta-row">
    <span class="pill">nanoGPT <b>{NG['commit'][0]}</b></span>
    <span class="pill">ch03 <b>{CH['commit'][0]}</b></span>
    <span class="pill">flash-attention <b>{FL['commit'][0]}</b> · {FL['commit'][1]}</span>
    <span class="pill">锚点 <b>{len(NG['anchors']['model.py']) + len(CH['anchors']) + sum(len(v) for v in FL['anchors'].values())}</b> · 参数 <b>{len(params)}</b> · 术语 <b>{len(glossary)}</b></span>
  </div>
</div>

<h3 class="sec">全景图 <span class="sub">点击任意方块跳转</span></h3>
<div class="arch-wrap">__ARCH__</div>
<p class="arch-tip">左 = nanoGPT 手动路径的三次矩阵乘（02 节动画）；右 = FlashAttention 在线 softmax 的块循环。虚线 = 两条路径数学等价。</p>
<p class="scroll-hint">← 图可左右滑动 →</p>

<div class="cards">
  <div class="card"><div class="n">3</div><div class="l">次矩阵乘法</div><div class="d">投影（内维 768）、打分（内维 64）、聚合（内维 T）。夹一次 softmax。</div></div>
  <div class="card"><div class="n">8</div><div class="l">步主流程</div><div class="d">手动慢路径 / flash 快路径切换，数学等价。</div></div>
  <div class="card"><div class="n">5</div><div class="l">行核心恒等式</div><div class="d">softmax.h 的在线重缩放：存旧 max→更新→α=exp(m_old-m_new)→缩放 l 和 O→累加。</div></div>
  <div class="card"><div class="n">3</div><div class="l">个交互实验台</div><div class="d">打分热图、因果掩码、在线 softmax 分块对照。</div></div>
</div>

<h3 class="sec">先建立心智模型：一场加权会议</h3>
<div class="prose">
  <ul>
    <li><b>三张表</b>：每人填「我想问什么」（Q）、「我的标签」（K）、「我的发言」（V）——第一次矩阵乘。</li>
    <li><b>对标签</b>：拿自己的问题和所有人的标签点积，得 T×T 相关度表——第二次矩阵乘。不对称：我关注你 ≠ 你关注我。</li>
    <li><b>会议纪律</b>：没发言的人稿子盖 -inf 章（因果掩码），softmax 后预算精确为 0。</li>
    <li><b>混合发言</b>：按预算比例把大家的发言加权平均成自己的纪要——第三次矩阵乘。凸组合，输出不爆炸。</li>
    <li><b>Flash 的聪明</b>：名单分批送到也能算对——每来一批更新「目前最高分」，用 exp(旧最高-新最高) 修正旧贡献。手里永远只有 m/l/O 三个小量，不需要 T×T 大表。</li>
  </ul>
</div>

<h3 class="sec">三种可信度，全文都标了</h3>
<div class="legend">
  <span><span class="badge b-src">源码明确</span> 代码里能直接读到</span>
  <span><span class="badge b-cmt">注释原话</span> 作者注释/docstring</span>
  <span><span class="badge b-inf">推断</span> 结构/数学推出，源码未明说</span>
  <span><span class="badge b-unk">未确认</span> 没找到，不编</span>
</div>
<div class="prose">
  <p>蓝色徽标形如 <code>model.py:67</code>、<code>ch03.ipynb cell#20:2</code>、<code>softmax.h:157</code>。点击复制。行号由 scan.py AST/正则解析，refs.py 构建期逐条校验。数值例（journey 打分 {num['dot_scores'][0]}…）由脚本从 ch03 inputs 纯 Python 复算。</p>
  <p><b>姊妹课</b>：《一个 token 的线性代数之旅》先建立查表/GEMM/softmax 三块积木；本课深挖注意力；《SVD、LoRA 与量化》讲权重压缩。建议顺序：线代之旅 → 本课 → SVD 课。</p>
</div>

<h3 class="sec">建议的读法</h3>
<div class="prose">
  <ul>
    <li><b>第一遍</b>：本页图 → 02 节 8 步动画（先手动路径再 flash 路径）→ 05 节掩码实验台（看填 0 的 bug）。</li>
    <li><b>第二遍</b>：三次乘各自的内维 → 03/04/06；多头为什么是 reshape → 07；在线 softmax 恒等式 → 08（本课精华）。</li>
    <li><b>第三遍</b>：11 节参数手册按「易误解」筛——flash causal 默认 False、√64 不是 √768、-inf 不是 0、倒序遍历，四个坑值回票价。</li>
  </ul>
</div>
<div class="footer">数据来源：<code>~/git/nanoGPT</code>（{NG['commit'][0]}）、<code>~/git/LLMs-from-scratch</code>（{CH['commit'][0]}）、<code>~/git/flash-attention</code>（{FL['commit'][0]}）。脚本见 <code>course/linalg-attention/tools/</code>。</div>
"""

# ---------------------------------------------------------------- factsHTML
def row(xs): return "".join(f"<td>{v}</td>" for v in xs)
flash_rows = ""
for file, anchors in FL["anchors"].items():
    for k, v in anchors.items():
        flash_rows += f"<tr><td><code>{k}</code></td><td style='font-family:var(--mono);font-size:11px'>{file.split('/')[-1]}:{v['line']}</td><td style='font-family:var(--mono);font-size:11px'>{v['text'][:80].replace('<','&lt;')}</td></tr>"
factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTATION</div>
  <h2>数值复算 + flash-attention 锚点全量 + 在线 softmax 恒等式推导</h2>
  <p>数值由 scan.py numeric_facts() 纯 Python 复算；flash 锚点由正则定位三份文件（interface.py / softmax.h / flash_fwd_kernel.h），构建期校验。</p>
</div>
<h3 class="sec">ch03 打分与归一化 <span class="sub">query=journey · 脚本复算</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>对象</th>{"".join(f"<th>{w}</th>" for w in ["Your","journey","starts","with","one","step"])}</tr></thead>
<tbody>
<tr><td>点积分数</td>{row(num["dot_scores"])}</tr>
<tr><td>÷√3 后</td>{row(num["scaled_scores"])}</tr>
<tr><td>softmax（最终权重）</td>{row(num["softmax_scaled"])}</tr>
</tbody>
</table></div>
<h3 class="sec">在线 softmax 恒等式 <span class="sub">为什么分块 = 全局</span></h3>
<div class="prose">
<p>设全局最大值 m，部分和 l=Σe^(x_i-m)。分两块 A/B，块内最大值 m_A, m_B，m=max(m_A,m_B)。</p>
<div class="eq">l = Σ_A e^(x-m) + Σ_B e^(x-m) = e^(m_A-m)·l_A + e^(m_B-m)·l_B <span class="cm">// 其中 l_A=Σ_A e^(x-m_A)</span></div>
<p>处理 A 后手里是 (m_A, l_A, O_A)。来 B 时 m_new=max(m_A,m_B)，α=e^(m_A-m_new)：</p>
<div class="eq">l_new = α·l_A + Σ_B e^(x-m_new)；O_new = α·O_A + e^(S_B-m_new)·V_B <span class="cm">// softmax.h:157-160</span></div>
<p>最终 O=O_final/l_final。与全局 softmax 完全一致——只是把「减全局 max」拆成「增量减 max + 修正旧贡献」。flash 用 exp2 域：α=exp2((m_A-m_new)·scale_log2)。</p>
</div>
<h3 class="sec">flash-attention 锚点全量 <span class="sub">{sum(len(v) for v in FL['anchors'].values())} 个 · 3 文件</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>锚点</th><th>位置</th><th>源码原文（截断）</th></tr></thead>
<tbody>{flash_rows}</tbody>
</table></div>
<h3 class="sec">nanoGPT 注意力锚点 <span class="sub">model.py</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>锚点</th><th>行号</th><th>源码原文（截断）</th></tr></thead>
<tbody>{"".join(f"<tr><td><code>{k}</code></td><td>{v['line']}</td><td style='font-family:var(--mono);font-size:11px'>{v['text'][:80].replace('<','&lt;')}</td></tr>" for k, v in NG['anchors']['model.py'].items() if k in ('c_attn','qkv_split','head_reshape_q','qk_score','mask_buffer','mask_fill','softmax','attn_dropout','av_agg','head_merge','out_proj','sdpa','flash_detect'))}</tbody>
</table></div>
"""

genNote = """
<ul>
  <li><code>tools/scan.py</code>：AST 解析 nanoGPT + 正则定位 ch03 notebook 与 flash-attention 三份文件（interface.py / softmax.h / flash_fwd_kernel.h）+ numeric_facts() 数值复算。</li>
  <li><code>tools/refs.py</code>：N()/C()/F()/L() 引用校验，读真实文件确认行内容，失败即构建失败。</li>
  <li><code>tools/build_data.py</code>：人工讲解 + 脚本事实装配成 data.js。</li>
</ul>
<p>flash-attention 锚点覆盖 Python 接口（默认值/docstring）与 CUDA kernel（在线 softmax 核心 5 行 + 主循环）。kernel 的 kBlockM/kBlockN 具体值随架构变化，标「未确认」。</p>
"""

data = {
    "meta": {"title": "Attention 不过是三次矩阵乘法", "commit": FL["commit"][0], "date": FL["commit"][1],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": len(NG["anchors"]["model.py"]) + len(CH["anchors"]) + sum(len(v) for v in FL["anchors"].values())},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch, "modules": modules, "steps": steps,
    "pathLabels": ["手动慢路径", "flash 快路径"],
    "animNote": "「flash 快路径」= 只看融合 kernel 视角的关键步。手动路径四行（q@k^T→mask→softmax→@v）与 flash 的块循环数学等价——08 节证明。第 1-8 步每层重复 12 次。",
    "structs": structs,
    "structsTitle": "GPTConfig + CausalSelfAttention + flash API + CUDA Softmax 状态",
    "structsLead": "注意力的「数据结构」横跨三个层次：PyTorch 模块成员（nanoGPT）、Python API 签名（flash_attn_func）、CUDA 寄存器张量（Softmax<kNRows> 的 row_max/row_sum）。在线 softmax 的全部记忆就是两个 fp32 寄存器张量。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」策展。默认值由脚本从源码解析（GPTConfig / flash_attn_func 签名 / kernel 模板参数）。特别注意 flash causal 默认 False。",
    "factsHTML": factsHTML, "glossary": glossary,
    "glossaryLead": "统一「英文 → 中文 → 一句话」。特别注意：在线 softmax 是恒等变形、flash causal 默认关、缩放 √64、掩码 -inf、多头是 reshape。",
    "checklist": checklist,
    "checkLead": "全部结论级说法逐条列出。flash kernel 的 tiling 尺寸与 KV cache 细节标「未确认」，不编。",
    "genNote": genNote,
    "inputs": FACTS["numeric"]["inputs"],
}

with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.LINALG_ATTENTION = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("OK", OUT)