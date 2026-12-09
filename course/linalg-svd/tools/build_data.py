#!/usr/bin/env python3
"""课程 3《SVD、LoRA 与量化背后的线性代数》装配器。
锚点：llama.cpp（ggml-quants.c / ggml-common.h / llama-adapter.h / llama-graph.cpp / llama-quant.cpp）。
SVD/LoRA 数学为通用线代（标注推断/数学事实），量化与 LoRA 工程实现落到 llama.cpp 行级。
"""
import json
import os
from refs import FACTS, Q, LO, L, BLOCK, TRAIT

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "data.js")
QT = FACTS["quants"]
LR = FACTS["lora"]
CM = "ggml/src/ggml-common.h"
QC = "ggml/src/ggml-quants.c"
GC = "ggml/src/ggml.c"
GH = "ggml/include/ggml.h"
CPUQ = "ggml/src/ggml-cpu/quants.c"
CPUC = "ggml/src/ggml-cpu/ggml-cpu.c"
AD = "src/llama-adapter.h"
GR = "src/llama-graph.cpp"
EX = "tools/export-lora/export-lora.cpp"
LQ = "src/llama-quant.cpp"

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：矩阵是变换，秩是信息", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：SVD→低秩→LoRA→量化 9 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "秩与 SVD：把矩阵拆成方向", "group": "数学地基"},
    {"id": "m4", "idx": "04", "nav": "低秩近似与 LoRA", "group": None},
    {"id": "m5", "idx": "05", "nav": "量化数学：仿射映射", "group": "压缩"},
    {"id": "m6", "idx": "06", "nav": "Q4_0：32 值一块的对称量化", "group": None},
    {"id": "m7", "idx": "07", "nav": "Q4_K：256 值超块 + 二级缩放", "group": None},
    {"id": "m8", "idx": "08", "nav": "量化 GEMM：不解压直接点积", "group": None},
    {"id": "m9", "idx": "09", "nav": "混合精度策略与运维", "group": None},
    {"id": "p10", "idx": "10", "nav": "数据结构浏览器", "group": "工具"},
    {"id": "p11", "idx": "11", "nav": "参数手册", "group": None},
    {"id": "p12", "idx": "12", "nav": "事实表与尺寸复算", "group": None},
    {"id": "p13", "idx": "13", "nav": "术语表", "group": None},
    {"id": "p14", "idx": "14", "nav": "自检清单", "group": None},
]

modules = []

# ---------------------------------------------------------------- M1
modules.append(dict(
    id="m1", tag="MENTAL MODEL", title="心智模型：权重矩阵是变换，秩是它真正携带的信息量",
    lead="大模型的「知识」存在一张张权重矩阵里。两个压缩思路都来自线性代数：<b>低秩</b>——一个 d×d 矩阵若秩为 r≪d，就能拆成两个瘦矩阵 d×r 和 r×d，参数从 d² 降到 2dr（LoRA 的数学基础）；<b>量化</b>——每个 float32 用 4 bit 整数加一个缩放因子近似，体积降到 1/8（llama.cpp 的 Q4_0/Q4_K）。本课先讲 SVD 怎么告诉你「秩是多少、哪些方向重要」，再落到 llama.cpp 源码看量化块怎么存、LoRA 怎么加、量化 GEMM 怎么不解压直接算。",
    analogy="权重矩阵像一张<b>城市地图</b>。SVD 把地图拆成几层「主方向」：第一层是主干道（最大奇异值，承载最多信息），后面越来越细枝末节。低秩近似 = 只留主干道，丢掉小巷（省纸但丢细节）。量化 = 把每条路的精确坐标四舍五入到最近的网格点，再记一个「本网格比例尺」（缩放因子）——坐标从精确小数变成小整数，纸省了 8 倍，走路略有偏差但大致不差。LoRA = 不改原地图，另贴一张「修正贴纸」（低秩 ΔW），贴纸很小但能改路线。",
    defn="SVD：任意 A∈R^{m×n} 可分解 A=UΣV^T，U/V 正交，Σ 对角元 σ₁≥σ₂≥…≥0 为奇异值。秩 r = 非零奇异值个数。Eckart-Young 定理：截断前 k 个奇异值得 A_k，是 Frobenius 范数下最优秩 k 近似，误差 = Σ_{i>k} σᵢ²。LoRA：冻结 W，学 ΔW=BA（B∈R^{d×r}, A∈R^{r×d}），前向 W+BA。量化：x≈d·q（对称）或 x≈d·q+m（仿射），q 为小整数，d/m 为块级缩放/偏移。",
    purpose=[
        {"t": "p", "x": f"llama.cpp 的两条压缩线：<b>量化</b>把权重从 fp16 压到 2-6 bit（ggml-quants.c 的 block_q4_0/q4_K 等）{Q(CM, 'q4_0_struct')}；<b>LoRA</b>把适配增量存成 A/B 两个低秩矩阵（llama-adapter.h）{LO(AD, 'lora_weight_struct')}。两者可叠加：量化底座 + LoRA 贴纸。"},
        {"t": "ul", "x": [
            f"<b>Q4_0</b>：32 个值一块，每块一个 fp16 缩放 d，每值 4 bit。18 字节/32 值 = 4.5 bit/值。{Q(CM, 'q4_0_struct')} · {Q(CM, 'q4_0_assert')}",
            f"<b>Q4_K</b>：256 个值超块，8 个子块各 32 值，子块缩放再量化成 6 bit，超块两个 fp16（d/dmin）。144 字节/256 值 = 4.5 bit/值。{Q(CM, 'q4_k_struct')} · {Q(CM, 'q4_k_comment_bpw')}",
            f"<b>LoRA scale</b>：实际缩放 = adapter_scale × alpha / rank，rank 从 B 矩阵的行数读。{LO(AD, 'alpha_over_r')} · {LO(AD, 'rank_from_b')}",
            f"<b>量化 GEMM</b>：q4_K 权重 × q8_K 激活，整数点积 + 块级缩放修正，不解压成 fp32。{Q(CPUQ, 'vecdot_generic')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"Q4_K 注释原话：<code>\"weight is represented as x = a * q + b\"</code>（仿射）与 <code>\"Effectively 4.5 bits per weight\"</code>。{Q(CM, 'q4_k_comment_affine')} · {Q(CM, 'q4_k_comment_bpw')}"},
        {"t": "note", "kind": "infer", "x": "SVD/LoRA 的数学（Eckart-Young、低秩参数量）是通用线代定理，llama.cpp 源码不含 SVD 实现；本课 SVD 部分标「数学事实/推断」，量化与 LoRA 工程实现标「源码明确」。"},
    ],
    files=[
        {"loc": Q(CM, "q4_0_struct"), "what": "block_q4_0 结构体：d + qs[16]"},
        {"loc": Q(CM, "q4_k_struct"), "what": "block_q4_K 结构体：d/dmin + scales[12] + qs[128]"},
        {"loc": Q(QC, "q4_0_ref"), "what": "Q4_0 量化参考实现"},
        {"loc": Q(QC, "q4_k_ref"), "what": "Q4_K 量化参考实现"},
        {"loc": LO(AD, "lora_weight_struct"), "what": "LoRA 权重对 a/b + get_scale"},
        {"loc": LO(GR, "build_lora_mm"), "what": "LoRA 前向：base + scale·B·A·x"},
    ],
    params=[
        {"name": "QK4_0", "default": "32", "note": "Q4_0 块大小。32 值共享一个缩放", "loc": Q(CM, "qk4_0")},
        {"name": "QK_K", "default": "256", "note": "K-quant 超块大小。8 子块×32", "loc": Q(CM, "qk_k")},
        {"name": "K_SCALE_SIZE", "default": "12", "note": "Q4_K 子块缩放字节数（8 scale+8 min 各 6bit 打包）", "loc": Q(CM, "k_scale_size")},
        {"name": "LoRA rank", "default": "从 B.ne[0] 读", "note": "秩 r。scale=alpha/r", "loc": LO(AD, "rank_from_b")},
    ],
    flow=[
        f"<b>低秩线</b>：W (d×d) → SVD 看奇异值谱 → 截断/学 ΔW=BA (r≪d) → 前向 W+BA。{LO(GR, 'build_lora_mm')}",
        f"<b>量化线</b>：fp32 行 → 分块求 max/min → 算缩放 d → 整数 q 打包 → 推理时整数点积+缩放修正。{Q(QC, 'q4_0_ref')} · {Q(CPUQ, 'vecdot_generic')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么低秩能省参数？</b>d×d 矩阵 d² 个参数；若秩 r，只需 d×r + r×d = 2dr。d=4096, r=8 时 2dr=65536 vs d²=1677 万，省 256 倍。LoRA 赌的是「微调增量 ΔW 是低秩的」（推断：LoRA 论文假设；llama.cpp 体现为 A/B 瘦矩阵 {LO(AD, 'a_tensor')}）。"},
        {"t": "p", "x": f"<b>为什么量化要分块？</b>全矩阵共享一个缩放会被极端值绑架（一个 outlier 拉大 d，其余值精度全丢）。32/256 值一块，每块独立缩放，outlier 只影响本块。{Q(QC, 'q4_0_amax')}（动机为推断，源码体现为逐块求 amax）"},
        {"t": "p", "x": f"<b>为什么 Q4_K 要二级缩放？</b>子块缩放若存 fp16 太贵（8 块×2B=16B/超块）。把 8 个 scale+8 个 min 各量化成 6bit 打包进 12B，再用超块 d/dmin 还原——「缩放的缩放」，省空间又保精度。{Q(CM, 'q4_k_scales')} · {Q(QC, 'q4_k_inv_scale')}"},
    ],
    pitfalls=[
        {"wrong": "「量化就是把 float 截断成 int」", "right": "是仿射映射 x≈d·q+m，带块级缩放（和偏移）。直接截断会丢光小数信息。d 才是精度的关键。", "loc": Q(QC, "q4_0_d")},
        {"wrong": "「LoRA 改了原权重」", "right": "原 W 冻结，另加 ΔW=BA。推理时 base_mm + scale·B·(A·x)，两路相加。可热插拔。", "loc": LO(GR, "build_lora_mm") + " · " + LO(GR, "lora_add")},
        {"wrong": "「4bit 量化体积是 fp16 的 1/4」", "right": "Q4_0 是 4.5 bit/值（含缩放开销），fp16 是 16 bit，约 1/3.56 不是 1/4。缩放因子占额外空间。", "loc": Q(CM, "q4_0_assert")},
    ],
))

# ---------------------------------------------------------------- M2
modules.append(dict(
    id="m2", tag="MAIN FLOW", title="主流程：从 SVD 到量化部署的 9 步（本课最重要）",
    lead="两条压缩线汇成一条部署流：① 看权重矩阵的奇异值谱（SVD）→ ② 决定低秩近似或 LoRA 微调 → ③ 训练 A/B → ④ 导出 LoRA（乘 alpha/r）→ ⑤ 底座量化（Q4_K）→ ⑥ 混合精度策略（敏感层升 bit）→ ⑦ 推理时量化 GEMM → ⑧ LoRA 热插 → ⑨ 输出。动画可单步/自动，「数学路径」走 SVD/LoRA 推导，「工程路径」走 llama.cpp 源码。",
    analogy="出版一本地图册：① 先航拍测出哪些是主干道（SVD 奇异值）；② 决定只印主干道（低秩）或留白底图另附修正贴纸（LoRA）；③ 画贴纸（训练 A/B）；④ 贴纸按比例尺缩印（alpha/r）；⑤ 底图坐标网格化（量化）；⑥ 市中心印精细些、郊区粗些（混合精度）；⑦ 读者用网格坐标直接算距离（量化 GEMM）；⑧ 随时换贴纸（LoRA 热插）；⑨ 拿到能用的地图。",
    defn="数学链：A=UΣV^T → A_k=U_kΣ_kV_k^T（最优秩k近似）→ ΔW=BA（LoRA，r≪d）→ 前向 y=(W+α/r·BA)x。工程链：quantize_row_q4_K_ref（fp32→块）→ llama-quant.cpp 混合策略 → ggml_vec_dot_q4_K_q8_K（整数点积）→ build_lora_mm（base+LoRA）。",
    purpose=[
        {"t": "p", "x": f"LoRA 前向源码就 4 步：base_mm = W·x {LO(GR, 'base_mm')} → ab_cur = B·(A·x) {LO(GR, 'lora_ba')} → 乘 scale {LO(GR, 'lora_scale_op')} → res = base + ab {LO(GR, 'lora_add')}。scale = alpha/rank {LO(AD, 'alpha_over_r')}。"},
        {"t": "ul", "x": [
            f"<b>SVD 告诉你秩</b>：奇异值衰减快 → 低秩近似误差小 → LoRA 有效。衰减慢 → 需要更大 r。（数学事实，llama.cpp 无 SVD 实现）",
            f"<b>LoRA 导出乘 alpha/r</b>：export-lora.cpp 读 GGUF 的 adapter.lora.alpha {LO(EX, 'read_alpha')}，算 scale=alpha/rank {LO(EX, 'export_scale')}，delta 乘 scale {LO(EX, 'export_delta_scale')}。合并进底座后 LoRA 消失。",
            f"<b>量化分块</b>：Q4_K 每 256 值超块，8 子块各求 scale/min（make_qkx2_quants 搜索最优）{Q(QC, 'q4_k_search')}，子块缩放再量化 6bit {Q(QC, 'q4_k_6bit')}。",
            f"<b>混合精度</b>：Q4_K_M 把部分 attention.wv 升 Q6_K {LO(LQ, 'q4km_q6k')}；70B 的 attn_v 因 GQA 共享而更小，升 bit 几乎不增体积 {LO(LQ, 'comment_70b')}。",
        ]},
        {"t": "note", "kind": "comment", "x": f"llama-quant.cpp 注释原话（70B 策略）：<code>\"the attn_v.weight tensor is 8x smaller compared to attn_q.weight. Hence, we can get a nice boost in quantization accuracy with nearly negligible increase in model size\"</code>。{LO(LQ, 'comment_70b')}"},
        {"t": "note", "kind": "src", "x": f"LoRA 的 rank 不是存的字段，是从 B 矩阵形状读：<code>const float rank = (float) b->ne[0];</code>。{LO(AD, 'rank_from_b')}"},
    ],
    files=[
        {"loc": LO(GR, "build_lora_mm"), "what": "LoRA 前向主函数"},
        {"loc": LO(AD, "get_scale"), "what": "scale = alpha/rank 计算"},
        {"loc": LO(EX, "export_scale"), "what": "导出时合并 scale"},
        {"loc": Q(QC, "q4_k_ref"), "what": "Q4_K 量化全流程"},
        {"loc": LO(LQ, "q4km_q6k"), "what": "Q4_K_M 混合精度规则"},
        {"loc": Q(CPUQ, "vecdot_generic"), "what": "量化 GEMM 通用版"},
    ],
    params=[
        {"name": "alpha (LoRA)", "default": "从 GGUF 读", "note": "adapter.lora.alpha。scale=alpha/r", "loc": LO(EX, "read_alpha")},
        {"name": "rank r", "default": "B.ne[0]", "note": "低秩维度。常见 8/16/32", "loc": LO(AD, "rank_from_b")},
        {"name": "Q4_K 子块", "default": "8×32", "note": "256 值超块分 8 子块", "loc": Q(CM, "qk_k")},
        {"name": "子块缩放 bit", "default": "6", "note": "scale/min 各 6bit，max 63", "loc": Q(QC, "q4_k_6bit")},
    ],
    flow=[
        "<b>①②</b>：SVD 看谱 → 定秩 r（数学）。",
        f"<b>③④</b>：训 A/B → 导出乘 alpha/r。{LO(EX, 'export_scale')}",
        f"<b>⑤⑥</b>：底座 Q4_K 量化 + 混合精度。{Q(QC, 'q4_k_ref')} · {LO(LQ, 'q4km_q6k')}",
        f"<b>⑦⑧⑨</b>：量化 GEMM + LoRA 热插 → 输出。{Q(CPUQ, 'vecdot_generic')} · {LO(GR, 'build_lora_mm')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 LoRA 用 alpha/r 而不是直接用 alpha？</b>不同 rank 的 ΔW 范数随 r 变化，除以 r 让换 r 时输出尺度稳定，alpha 成为与 r 解耦的「强度旋钮」。llama.cpp 忠实实现 alpha/rank。{LO(AD, 'alpha_over_r')}（动机为推断，公式为源码事实）"},
        {"t": "p", "x": f"<b>为什么量化 GEMM 不解压？</b>解压成 fp32 再算 = 白白多占 4 倍显存 + 多一趟访存。整数点积（int8×int4）在 SIMD/Tensor Core 上更快，块级缩放最后一次性修正。{Q(CPUQ, 'vecdot_generic')}（动机为推断，源码体现为整数累加 aux32）"},
    ],
    pitfalls=[
        {"wrong": "「LoRA 的 scale 就是 alpha」", "right": "是 alpha/rank。漏除 r 会让高 rank 适配器输出爆炸。", "loc": LO(AD, "alpha_over_r")},
        {"wrong": "「量化后 GEMM 要先解压」", "right": "q4_K×q8_K 直接整数点积，缩放最后修正。解压是反模式。", "loc": Q(CPUQ, "vecdot_generic")},
        {"wrong": "「所有层用同一 bit 数」", "right": "Q4_K_M 等是混合策略：敏感层（attn_v/ffn_down 部分）升 Q6_K/Q5_K。", "loc": LO(LQ, "q4km_q6k")},
    ],
))

# ---------------------------------------------------------------- M3
modules.append(dict(
    id="m3", tag="RANK & SVD", title="秩与 SVD：把矩阵拆成「方向 × 强度」",
    lead="SVD（奇异值分解）是线代的「瑞士军刀」：任意矩阵 A=UΣV^T，U 的列是输出空间的主方向，V 的列是输入空间的主方向，Σ 的对角元 σᵢ 是每个方向的「强度」。秩 = 非零 σ 的个数 = 矩阵真正携带的独立信息维度。奇异值衰减得快，说明矩阵「本质上低秩」——这是 LoRA 敢用 r=8 近似 4096×4096 增量的底气。",
    analogy="一张照片可以拆成「几个主图案 × 各自的清晰度」。SVD 就是那个拆解：第一主图案承载最多信息（最大奇异值），后面越来越模糊。只留前 k 个 = 有损压缩但主体还在。权重矩阵同理：若前 8 个奇异值占了 99% 的能量，那 4096 维的变换其实主要在 8 维子空间里发生。",
    defn="A=UΣV^T，U∈R^{m×m}、V∈R^{n×n} 正交（U^TU=I），Σ∈R^{m×n} 对角 σ₁≥…≥σ_r>0。秩 r=rank(A)。Frobenius 范数 ||A||_F²=Σσᵢ²。Eckart-Young：A_k=Σ_{i≤k}σᵢuᵢvᵢ^T 是最优秩 k 近似，||A-A_k||_F²=Σ_{i>k}σᵢ²。几何：A 把单位球映成椭球，σᵢ 是椭球半轴长。",
    purpose=[
        {"t": "p", "x": "SVD 的三层理解：<b>代数</b>——分解成正交×对角×正交；<b>几何</b>——旋转→拉伸→旋转，σ 是拉伸倍数；<b>信息</b>——σ 谱告诉你有效维度。本课交互实验台用 2×2 矩阵演示「单位圆→椭圆」，σ 就是椭圆半轴。"},
        {"t": "ul", "x": [
            "<b>秩的等价定义</b>：非零奇异值个数 = 线性无关行/列数 = 像空间维数。秩亏损 = 信息冗余。",
            "<b>低秩 = 可压缩</b>：秩 r 的 m×n 矩阵只需 r(m+n) 参数（U_k/V_k/Σ_k），远小于 mn。",
            "<b>数值秩</b>：实际矩阵很少精确低秩，但 σ 衰减快时「数值秩」小——截断误差可控。LoRA 赌的是微调增量的数值秩小。",
            "<b>与特征值分解的区别</b>：SVD 对任意矩阵（含非方阵）存在；特征值分解只对方阵且可能不可对角化。σᵢ=√(A^TA 的特征值)。",
        ]},
        {"t": "note", "kind": "infer", "x": "本节 SVD 数学为通用线代定理（数学事实），llama.cpp 源码不含 SVD 实现，未在该仓库确认 SVD 代码。LoRA 的低秩假设来自 Hu et al. 2021（推断/外部文献），llama.cpp 只实现 A/B 推理。"},
    ],
    files=[
        {"loc": LO(AD, "a_tensor"), "what": "LoRA 的 A 矩阵（r×d，对应 V_k^T 角色）"},
        {"loc": LO(AD, "b_tensor"), "what": "LoRA 的 B 矩阵（d×r，对应 U_k 角色）"},
    ],
    params=[
        {"name": "rank r", "default": "B.ne[0]", "note": "LoRA 秩。截断 SVD 的 k 同角色", "loc": LO(AD, "rank_from_b")},
        {"name": "sigma 谱", "default": "—", "note": "奇异值衰减决定可压缩性（数学）", "loc": "数学事实"},
    ],
    flow=[
        "<b>输入</b>：矩阵 A (m×n)。",
        "<b>处理</b>：A=UΣV^T；看 σ 谱；截断前 k 个得 A_k。",
        "<b>输出</b>：低秩近似 A_k，误差 Σ_{i>k}σᵢ²。",
    ],
    why=[
        {"t": "p", "x": "<b>为什么 SVD 是最优低秩近似？</b>Eckart-Young 定理：Frobenius/谱范数下，截断 SVD 误差最小。直觉：σ 按大小排序，丢掉最小的那些损失最少能量。（数学定理）"},
        {"t": "p", "x": f"<b>为什么 LoRA 不直接截断 W 的 SVD？</b>截断 W 会破坏预训练知识（W 本身可能满秩）。LoRA 只假设「微调增量 ΔW」低秩，底座 W 不动。这是「保留知识 + 低成本适配」的折中。{LO(GR, 'build_lora_mm')}（动机为推断）"},
    ],
    pitfalls=[
        {"wrong": "「秩就是矩阵的行数」", "right": "秩是线性无关的行/列数，≤min(m,n)。全零矩阵秩 0，单位阵秩 n。", "loc": "数学事实"},
        {"wrong": "「SVD 只能用于方阵」", "right": "任意 m×n 矩阵都有 SVD。特征值分解才限制方阵。", "loc": "数学事实"},
        {"wrong": "「LoRA 的 A/B 就是 W 的 SVD 截断」", "right": "A/B 是训练学出来的，不是 W 的 SVD。低秩是结构约束，不是分解结果。", "loc": LO(AD, "lora_weight_struct")},
    ],
    labs=[{"id": "svd", "title": "SVD 实验室：单位圆 → 椭圆", "sub": "调 2×2 矩阵四个元素，看单位圆被映成椭圆。椭圆半轴 = 奇异值 σ₁/σ₂，方向 = U 的列。秩亏损时椭圆压成线段。"}],
))

# ---------------------------------------------------------------- M4
modules.append(dict(
    id="m4", tag="LOW-RANK / LORA", title="低秩近似与 LoRA：冻结底座，贴一张小修正",
    lead="LoRA（Low-Rank Adaptation）的核心赌注：微调引起的权重变化 ΔW 是低秩的。于是冻结原 W（d×d，不动），只训练两个瘦矩阵 B（d×r）和 A（r×d），ΔW=BA。参数量从 d² 降到 2dr，r=8 时省几百倍。推理时 y=(W+α/r·BA)x：底座 GEMM 照算，另加一条低秩旁路。llama.cpp 的 build_lora_mm 就是这个旁路，支持多适配器热插。",
    analogy="底图（W）已经印好不想重印。要改路线？另贴一张透明修正贴纸（ΔW=BA）。贴纸只有几条主线（低秩 r），比整张底图小得多。贴的时候按比例尺缩放（α/r）。可以随时撕下换一张（热插拔），也可以把贴纸内容直接印进底图（export-lora 合并）。",
    defn="ΔW=BA，B∈R^{d×r} 初始 0，A∈R^{r×d} 初始高斯（LoRA 论文约定，llama.cpp 推理不涉及初始化）。前向 y=Wx + (α/r)·B(Ax)。先算 Ax（r 维瓶颈）再 B 升回 d——计算量 2dr vs d²。scale=α/r 让强度与秩解耦。llama.cpp：rank 从 b->ne[0] 读，scale=adapter_scale·alpha/rank。",
    purpose=[
        {"t": "p", "x": f"build_lora_mm 源码逐行：① base = ggml_mul_mat_ext(W, x) {LO(GR, 'base_mm')}；② 遍历每个 LoRA，取 weight 对 {LO(GR, 'lora_scale')}；③ ab_cur = B·(A·x)（两次 mul_mat，先 A 后 B）{LO(GR, 'lora_ba')} · {LO(GR, 'lora_inner_a')}；④ ab_cur *= scale {LO(GR, 'lora_scale_op')}；⑤ res += ab_cur {LO(GR, 'lora_add')}。"},
        {"t": "ul", "x": [
            f"<b>为什么先 A 后 B</b>：A 把 d 维压到 r 维（瓶颈），B 升回 d。若先 B 后 A 形状不对（B 是 d×r）。计算顺序 = 降维再升维。{LO(GR, 'lora_inner_a')}",
            f"<b>rank 从形状读</b>：不存 rank 字段，b->ne[0] 就是 r。少一个可能不一致的字段。{LO(AD, 'rank_from_b')}",
            f"<b>多适配器叠加</b>：for 循环遍历 loras，每个独立 scale，结果累加。可组合多个风格/任务贴纸。{LO(GR, 'build_lora_mm')}",
            f"<b>导出合并</b>：export-lora 把 delta=B·A 乘 scale 后加进底座，LoRA 消失成普通权重。{LO(EX, 'export_delta_scale')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"get_scale 注释原话：<code>\"get actual scale based on rank and alpha\"</code>。{LO(AD, 'get_scale')}"},
        {"t": "note", "kind": "src", "x": f"wq 也走 LoRA 旁路：<code>Qcur = build_lora_mm(layer.wq, cur);</code>——注意力投影可被 LoRA 适配。{LO(GR, 'wq_lora')}"},
    ],
    files=[
        {"loc": LO(GR, "build_lora_mm"), "what": "LoRA 前向：base + Σ scale·B·A·x"},
        {"loc": LO(AD, "get_scale"), "what": "scale = alpha/rank"},
        {"loc": LO(AD, "rank_from_b"), "what": "rank = b->ne[0]"},
        {"loc": LO(EX, "export_scale"), "what": "导出合并 scale"},
        {"loc": LO(GR, "wq_lora"), "what": "注意力 Q 投影的 LoRA 入口"},
    ],
    params=[
        {"name": "rank r", "default": "B.ne[0]", "note": "低秩维度。8/16/32 常见。越大表达力越强但越贵", "loc": LO(AD, "rank_from_b")},
        {"name": "alpha", "default": "GGUF adapter.lora.alpha", "note": "强度旋钮。scale=alpha/r", "loc": LO(EX, "read_alpha")},
        {"name": "adapter_scale", "default": "用户传入", "note": "额外缩放，与 alpha/r 相乘", "loc": LO(AD, "alpha_over_r")},
    ],
    flow=[
        f"<b>输入</b>：x (d 维)，W (d×d)，A (r×d)，B (d×r)。{LO(GR, 'build_lora_mm')}",
        f"<b>底座</b>：base = W·x。{LO(GR, 'base_mm')}",
        f"<b>旁路</b>：h = A·x (r 维) → B·h (d 维) → ×α/r。{LO(GR, 'lora_inner_a')} · {LO(GR, 'lora_scale_op')}",
        f"<b>输出</b>：y = base + 旁路。{LO(GR, 'lora_add')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 B 初始 0？</b>训练起点 ΔW=BA=0，模型从预训练状态出发，不破坏已有知识。（LoRA 论文约定，推断；llama.cpp 推理不涉及初始化，未在源码确认）"},
        {"t": "p", "x": f"<b>为什么推理开销小？</b>旁路计算 2dr vs 底座 d²。r=8, d=4096 时旁路是底座的 1/256。且 A/B 可合并进 W 后零开销。{LO(GR, 'lora_ba')}（计算量对比为数学事实）"},
    ],
    pitfalls=[
        {"wrong": "「LoRA 训练整个 W」", "right": "W 冻结，只训 A/B。梯度不流向 W。省显存省计算。", "loc": LO(GR, "build_lora_mm")},
        {"wrong": "「scale=alpha」", "right": "scale=alpha/rank。换 rank 不除 r 会尺度漂移。", "loc": LO(AD, "alpha_over_r")},
        {"wrong": "「LoRA 只能加一个」", "right": "build_lora_mm 遍历多个 lora 累加。可组合。", "loc": LO(GR, "build_lora_mm")},
    ],
    labs=[{"id": "lora", "title": "LoRA 实验室：低秩旁路的威力", "sub": "4×4 底座 W + 秩 r 的 A/B。拖 r 看参数量对比（2dr vs d²），拖 alpha 看输出变化。r=1 时 ΔW 是秩 1 矩阵。"}],
))

# ---------------------------------------------------------------- M5
modules.append(dict(
    id="m5", tag="QUANT MATH", title="量化数学：仿射映射 x ≈ d·q + m",
    lead="量化不是「截断小数」，是<b>仿射映射</b>：把一段浮点范围线性映到整数网格。对称量化 x≈d·q（q∈[-8,7]，d=max/-8）；仿射量化 x≈d·q+m（q∈[0,15]，m 偏移）。d 是「每个整数格代表多少浮点值」——块内 max 决定 d，所以分块越小越精确但缩放开销越大。这是精度与体积的核心权衡。",
    analogy="把一根连续的温度刻度（浮点）改成只有 16 格的温度计（4bit）。对称版：0 在中间，上下各 8 格，每格 d 度。仿射版：0 在最左，16 格往上，每格 d 度再加起点 m。格越粗（d 越大）读数越不准，但温度计越便宜。分块 = 每 32 个读数配一支专属温度计，比全楼共用一支准得多。",
    defn="对称（Q4_0）：d = max_abs/(-8)（取带符号 max），q = round(x/d)+8 ∈[0,15]，反量化 x̂=d·(q-8)。仿射（Q4_K）：每子块求 scale d 和 min m，q=round((x+m)/d)∈[0,15]，x̂=d·q-m。Q4_0 源码：d=max/-8，xi=MIN(15,(int8_t)(x*id+8.5f))（+8.5 实现四舍五入+偏移）。",
    purpose=[
        {"t": "p", "x": f"Q4_0 量化三步（quantize_row_q4_0_ref）：① 逐块求 amax（带符号 max）{Q(QC, 'q4_0_amax')}；② d=max/-8，id=1/d {Q(QC, 'q4_0_d')} · {Q(QC, 'q4_0_id')}；③ xi=MIN(15,(int8_t)(x·id+8.5))，两个 4bit 打包一字节 {Q(QC, 'q4_0_round')} · {Q(QC, 'q4_0_pack')}。"},
        {"t": "ul", "x": [
            f"<b>为什么 +8.5</b>：(int8_t) 截断取整，+0.5 实现四舍五入，+8 把 [-8,7] 偏移到 [0,15] 无符号存储。合起来 +8.5。{Q(QC, 'q4_0_round')}",
            f"<b>为什么 d=max/-8 不是 max/7</b>：用带符号 max（可能是负数），除以 -8 保证 d 符号使 q 范围对称。负 max 时 d 为正。{Q(QC, 'q4_0_d')}",
            f"<b>Q4_1 加 min</b>：d=(max-min)/15，存 min m，x̂=d·q+m。非对称分布更准。{Q(QC, 'q4_1_d')}",
            f"<b>反量化</b>：dequantize_row_q4_0 把 q-8 乘 d 还原 fp32。{Q(QC, 'q4_0_deq')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"block_q4_0 字段注释原话：<code>d // delta</code>，<code>qs // nibbles / quants</code>。nibble=4bit 半字节。{Q(CM, 'q4_0_d')} · {Q(CM, 'q4_0_qs')}"},
        {"t": "note", "kind": "src", "x": f"static_assert 保证块尺寸无 padding：<code>sizeof(block_q4_0) == sizeof(ggml_half) + QK4_0/2</code> = 2+16=18 字节。{Q(CM, 'q4_0_assert')}"},
    ],
    files=[
        {"loc": Q(QC, "q4_0_ref"), "what": "Q4_0 量化参考实现"},
        {"loc": Q(QC, "q4_0_d"), "what": "d = max/-8"},
        {"loc": Q(QC, "q4_0_round"), "what": "+8.5 四舍五入+偏移"},
        {"loc": Q(QC, "q4_0_pack"), "what": "两个 nibble 打包一字节"},
        {"loc": Q(QC, "q4_0_deq"), "what": "反量化"},
        {"loc": Q(CM, "q4_0_assert"), "what": "18 字节尺寸断言"},
    ],
    params=[
        {"name": "QK4_0", "default": "32", "note": "块大小。32 值共享 d", "loc": Q(CM, "qk4_0")},
        {"name": "q 范围", "default": "[0,15] (4bit)", "note": "存储无符号，语义 [-8,7]", "loc": Q(QC, "q4_0_round")},
        {"name": "d 类型", "default": "ggml_half (fp16)", "note": "缩放因子半精度，2 字节", "loc": Q(CM, "q4_0_d")},
        {"name": "块字节", "default": "18 (=2+16)", "note": "static_assert 保证无 padding", "loc": Q(CM, "q4_0_assert")},
    ],
    flow=[
        f"<b>输入</b>：32 个 fp32。{Q(QC, 'q4_0_ref')}",
        f"<b>求缩放</b>：amax → d=max/-8。{Q(QC, 'q4_0_d')}",
        f"<b>量化打包</b>：q=round(x/d)+8，两 nibble 一字节。{Q(QC, 'q4_0_round')} · {Q(QC, 'q4_0_pack')}",
        f"<b>输出</b>：18 字节块（d 2B + qs 16B）。{Q(CM, 'q4_0_assert')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么块级缩放而非全局？</b>全局 d 被最大 outlier 绑架，小值全挤在 0 附近精度尽失。块级让每 32 值有自己的动态范围。这是 GGML 量化的核心设计。{Q(QC, 'q4_0_amax')}（动机推断，源码逐块求 amax）"},
        {"t": "p", "x": f"<b>为什么 d 用 fp16 不用 fp32？</b>缩放因子本身不需要极高精度，fp16 省一半空间。每块 2B 的 d 摊到 32 值 = 0.5 bit/值开销。{Q(CM, 'q4_0_d')}"},
    ],
    pitfalls=[
        {"wrong": "「4bit 就是 0-15 直接存」", "right": "语义是 [-8,7]，存储 +8 偏移成 [0,15]。反量化要 -8。漏偏移结果全错。", "loc": Q(QC, "q4_0_round")},
        {"wrong": "「d 是 max/15」", "right": "Q4_0 对称：d=max/-8（带符号）。Q4_1 仿射才是 (max-min)/15。", "loc": Q(QC, "q4_0_d") + " · " + Q(QC, "q4_1_d")},
        {"wrong": "「量化误差均匀分布」", "right": "误差与块内动态范围成正比。outlier 多的块误差大——这是 imatrix（重要性矩阵）校准要解决的。", "loc": Q(QC, "q4_0_amax")},
    ],
    labs=[{"id": "quant", "title": "量化实验室：4bit 网格与误差", "sub": "32 个值一块，拖「outlier 强度」看 d 如何被绑架、其余值误差如何暴涨。切换 Q4_0 对称 / Q4_1 仿射对比误差。"}],
))

# ---------------------------------------------------------------- M6
modules.append(dict(
    id="m6", tag="Q4_0", title="Q4_0：32 值一块的对称量化（入门块）",
    lead="Q4_0 是最简单的 GGML 量化块：32 个值共享一个 fp16 缩放 d，每值 4bit，两个值打包一字节。块结构 18 字节（d 2B + qs 16B），4.5 bit/值。它是理解所有 K-quant 的地基——Q4_K 只是把「块」升级成「超块+子块二级缩放」。本节把 18 字节逐字段拆开。",
    analogy="Q4_0 像「32 人合用一把尺子」：尺子刻度 d 由这 32 人里最高的决定，每人身高记成 0-15 的整数。尺子本身（d）也要记下来（2 字节）。32 人 × 半字节 = 16 字节 + 尺子 2 字节 = 18 字节。简单粗暴，但高个子（outlier）会把尺子刻度拉粗，矮个子量不准。",
    defn="block_q4_0 { ggml_half d; uint8_t qs[16]; }。d=块缩放（fp16），qs 每字节存两个 4bit（低 nibble 第 j 值，高 nibble 第 j+16 值）。反量化：x̂[j]=d·(qs[j]&0xF - 8)，x̂[j+16]=d·(qs[j]>>4 - 8)。sizeof=18，static_assert 保证。",
    purpose=[
        {"t": "p", "x": f"结构体源码：<code>typedef struct {{ ggml_half d; uint8_t qs[QK4_0/2]; }} block_q4_0;</code>。QK4_0=32，qs[16]。{Q(CM, 'q4_0_struct')} · {Q(CM, 'q4_0_qs')}"},
        {"t": "ul", "x": [
            f"<b>打包顺序</b>：qs[j] 低 4bit = 第 j 值，高 4bit = 第 j+16 值（不是 j+1！）。源码 xi0 存低、xi1<<4 存高，x1 取 x[i*qk+qk/2+j]。{Q(QC, 'q4_0_pack')}",
            f"<b>4.5 bit/值</b>：18 字节×8/32 值 = 4.5。比裸 4bit 多 0.5 是 d 的开销。{Q(CM, 'q4_0_assert')}",
            f"<b>类型注册</b>：type_traits[GGML_TYPE_Q4_0] 登记 blck_size=32、type_size=18、to_float/from_float 函数指针。{Q(GC, 'q4_0_traits')}",
            f"<b>枚举值</b>：GGML_TYPE_Q4_0=2。{Q(GH, 'type_q4_0')}",
        ]},
        {"t": "note", "kind": "src", "x": f"static_assert 原话：<code>\"wrong q4_0 block size/padding\"</code>——编译期保证无结构体 padding。{Q(CM, 'q4_0_assert')}"},
    ],
    files=[
        {"loc": Q(CM, "q4_0_struct"), "what": "block_q4_0 定义"},
        {"loc": Q(CM, "q4_0_d"), "what": "d 字段（delta）"},
        {"loc": Q(CM, "q4_0_qs"), "what": "qs[16] nibbles"},
        {"loc": Q(QC, "q4_0_ref"), "what": "量化实现"},
        {"loc": Q(GC, "q4_0_traits"), "what": "类型注册表条目"},
    ],
    params=[
        {"name": "blck_size", "default": "32 (QK4_0)", "note": "块值数", "loc": Q(CM, "qk4_0")},
        {"name": "type_size", "default": "18 字节", "note": "2(d)+16(qs)", "loc": Q(CM, "q4_0_assert")},
        {"name": "bpw", "default": "4.5", "note": "18×8/32", "loc": Q(CM, "q4_0_assert")},
        {"name": "GGML_TYPE_Q4_0", "default": "2", "note": "枚举值", "loc": Q(GH, "type_q4_0")},
    ],
    flow=[
        f"<b>输入</b>：fp32 行（长度 32 倍数）。{Q(QC, "q4_0_ref")}",
        "<b>分块</b>：每 32 值求 d，量化打包。",
        f"<b>输出</b>：block_q4_0 数组，每块 18B。{Q(CM, "q4_0_struct")}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 32 值一块？</b>权衡：块越小缩放越精确但 d 开销占比越大（32 值时 0.5bit/值）；块越大越省但 outlier 影响范围大。32 是 SIMD 友好的尺寸（16 字节 qs 对齐）。{Q(CM, "qk4_0")}（动机推断）"},
        {"t": "p", "x": f"<b>为什么两值打包一字节？</b>4bit 不整字节，打包省空间且一次访存取两值。低/高 nibble 分别对应 j 和 j+16，利于 SIMD 解包。{Q(QC, "q4_0_pack")}"},
    ],
    pitfalls=[
        {"wrong": "「qs[j] 存第 j 和 j+1 值」", "right": "存第 j 和 j+16 值（前后半块）。解包顺序错结果全错。", "loc": Q(QC, "q4_0_pack")},
        {"wrong": "「Q4_0 是 4 bit/值」", "right": "4.5 bit/值（含 d 开销）。裸 4bit 不含缩放。", "loc": Q(CM, "q4_0_assert")},
    ],
))

# ---------------------------------------------------------------- M7
modules.append(dict(
    id="m7", tag="Q4_K", title="Q4_K：256 值超块 + 二级缩放（主力块）",
    lead="Q4_K 是 llama.cpp 的主力 4bit 块：256 值超块分 8 个子块（各 32 值），每子块独立 scale+min（仿射 x=d·q-m）。关键创新是<b>二级缩放</b>：8 个 scale 和 8 个 min 不存 fp16（太贵），而是各量化成 6bit 打包进 12 字节，再用超块级 d/dmin（两个 fp16）还原。144 字节/256 值 = 4.5 bit/值，精度却比 Q4_0 高——因为子块动态范围更小、仿射更贴合分布。",
    analogy="Q4_0 是 32 人一把尺子；Q4_K 是 256 人分 8 组，每组一把专属尺子（子块 scale/min）。但 8 把尺子的刻度本身也占地方，于是把刻度「再量化」成粗刻度（6bit），另记一个「刻度的比例尺」（超块 d/dmin）。尺子的尺子——二级缩放，省空间又保精度。",
    defn="block_q4_K { union{struct{half d,dmin;},half2 dm;}; uint8_t scales[12]; uint8_t qs[128]; }。d=超块 scale 的缩放，dmin=超块 min 的缩放。scales[12] 打包 8 个 6bit scale + 8 个 6bit min。qs[128] 存 256 个 4bit。子块还原：d_sub=d·scale_j，m_sub=dmin·min_j，x̂=d_sub·q - m_sub。sizeof=144。",
    purpose=[
        {"t": "p", "x": f"量化流程（quantize_row_q4_K_ref）：① 每子块 32 值用 make_qkx2_quants 搜索最优 scale/min（带权重 weights=av_x+|x|，20 步迭代）{Q(QC, 'q4_k_search')} · {Q(QC, 'q4_k_weights')}；② 8 个 scale/min 各量化 6bit（inv_scale=63/max_scale）{Q(QC, 'q4_k_inv_scale')} · {Q(QC, 'q4_k_6bit')}；③ 超块 d=max_scale/63, dmin=max_min/63 {Q(QC, 'q4_k_store_d')}；④ 用还原的 d_sub/m_sub 量化每值 q=round((x+m)/d)∈[0,15] {Q(QC, 'q4_k_affine')} · {Q(QC, 'q4_k_clamp')}。"},
        {"t": "ul", "x": [
            f"<b>为什么搜索而非直接 max-min？</b>make_qkx2_quants 在 scale 候选里迭代 20 步最小化加权误差，比朴素 (max-min)/15 更准。权重 av_x+|x| 让大值更受重视。{Q(QC, 'q4_k_search')} · {Q(QC, 'make_qkx2')}",
            f"<b>6bit 打包</b>：8 scale+8 min=16 个 6bit=96bit=12 字节。K_SCALE_SIZE=12。打包位运算复杂（get_scale_min_k4 解包）。{Q(CM, 'k_scale_size')} · {Q(CM, 'q4_k_scales')}",
            f"<b>仿射 x=a·q+b</b>：注释原话。q∈[0,15]，a=d_sub，b=-m_sub。比 Q4_0 对称更贴合非零均值分布。{Q(CM, 'q4_k_comment_affine')}",
            f"<b>4.5 bpw</b>：注释原话 Effectively 4.5 bits per weight。144×8/256=4.5。{Q(CM, 'q4_k_comment_bpw')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"Q4_K 注释原话：<code>\"4-bit quantization / 8 blocks of 32 elements each / weight is represented as x = a * q + b / Effectively 4.5 bits per weight\"</code>。{Q(CM, 'q4_k_comment_bpw')}"},
        {"t": "note", "kind": "src", "x": f"static_assert：<code>sizeof(block_q4_K) == 2*sizeof(ggml_half) + K_SCALE_SIZE + QK_K/2</code> = 4+12+128=144。{Q(CM, 'q4_k_assert')}"},
    ],
    files=[
        {"loc": Q(CM, "q4_k_struct"), "what": "block_q4_K 定义"},
        {"loc": Q(QC, "q4_k_ref"), "what": "量化全流程"},
        {"loc": Q(QC, "make_qkx2"), "what": "子块 scale/min 搜索"},
        {"loc": Q(QC, "q4_k_inv_scale"), "what": "6bit 二级量化"},
        {"loc": Q(QC, "q4_k_affine"), "what": "仿射量化每值"},
        {"loc": Q(QC, "q4_k_deq"), "what": "反量化"},
    ],
    params=[
        {"name": "QK_K", "default": "256", "note": "超块值数", "loc": Q(CM, "qk_k")},
        {"name": "子块数", "default": "8 (=256/32)", "note": "每子块独立 scale/min", "loc": Q(QC, "q4_k_search")},
        {"name": "子块缩放 bit", "default": "6 (max 63)", "note": "二级量化", "loc": Q(QC, "q4_k_6bit")},
        {"name": "K_SCALE_SIZE", "default": "12 字节", "note": "16×6bit 打包", "loc": Q(CM, "k_scale_size")},
        {"name": "块字节", "default": "144", "note": "4+12+128", "loc": Q(CM, "q4_k_assert")},
        {"name": "搜索步数", "default": "20 (nstep)", "note": "make_qkx2_quants 迭代", "loc": Q(QC, "q4_k_search")},
    ],
    flow=[
        f"<b>输入</b>：256 fp32。{Q(QC, 'q4_k_ref')}",
        f"<b>子块搜索</b>：8×32 值各求最优 scale/min。{Q(QC, 'q4_k_search')}",
        f"<b>二级量化</b>：scale/min → 6bit，超块 d/dmin。{Q(QC, 'q4_k_inv_scale')} · {Q(QC, 'q4_k_store_d')}",
        f"<b>输出</b>：144B 块。{Q(CM, 'q4_k_assert')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么二级缩放省空间？</b>8 子块 scale+min 若 fp16 需 32B/超块；6bit 打包只需 12B+4B(d/dmin)=16B，省一半。精度损失由搜索补偿。{Q(CM, 'q4_k_scales')} · {Q(QC, 'q4_k_inv_scale')}"},
        {"t": "p", "x": f"<b>为什么仿射比对称好？</b>权重分布常非零均值（如 ReLU 后偏正）。仿射 x=d·q-m 能平移网格贴合分布，对称被迫以 0 为中心浪费格。{Q(CM, 'q4_k_comment_affine')}（动机推断）"},
    ],
    pitfalls=[
        {"wrong": "「Q4_K 的 d 就是子块缩放」", "right": "d 是「子块缩放的缩放」（超块级）。子块 scale=d·scales[j]（6bit 还原）。两级别混。", "loc": Q(QC, "q4_k_store_d") + " · " + Q(QC, "q4_k_affine")},
        {"wrong": "「scales[12] 是 12 个 fp16」", "right": "12 字节打包 16 个 6bit 整数。位运算解包（get_scale_min_k4）。", "loc": Q(CM, "q4_k_scales")},
        {"wrong": "「Q4_K 比 Q4_0 大很多」", "right": "同为 4.5 bpw。Q4_K 用更聪明的缩放分配换精度，体积相同。", "loc": Q(CM, "q4_k_comment_bpw") + " · " + Q(CM, "q4_0_assert")},
    ],
))

# ---------------------------------------------------------------- M8
modules.append(dict(
    id="m8", tag="QUANT GEMM", title="量化 GEMM：不解压直接整数点积",
    lead="量化模型推理不是「解压成 fp32 再算」——那会白白多占 4 倍显存。llama.cpp 的 ggml_vec_dot_q4_K_q8_K 直接做整数点积：权重 4bit 解 nibble，激活 8bit，int8×int4 累加进 int32，最后用块级 scale/min 一次性修正成 fp32。SIMD 友好、访存少、Tensor Core 可用。这是「量化省的不只是磁盘，还有推理带宽」的关键。",
    analogy="不先把地图坐标还原成精确小数再算距离，而是直接用网格整数算「差几格」，最后乘比例尺换算成米。整数加减比浮点快，且不用把整张地图摊开（解压）。比例尺（块缩放）最后统一乘一次。",
    defn="q4_K×q8_K 点积：每超块 ① 解 qs 的 256 个 4bit 成 int8；② 解 scales[12] 的 8 scale+8 min（位运算）；③ 分子块 int8×int4 累加 aux32，乘子块 scale；④ min 修正项 Σ bsums[j]·mins[j]（激活块和×min）；⑤ 超块 d/dmin 换算 fp32 累加 sumf。全程权重不解压成 fp32。",
    purpose=[
        {"t": "p", "x": f"generic 实现逐段：解 nibble（q4[l]&0xF 和 q4[l]>>4）{Q(CPUQ, 'vecdot_generic')}；解 scales 位运算（kmask1/2/3）；int8×int4 → aux16 → ×scale → aux32；min 修正 sumi += bsums[j]·mins[j/2]；最后 sumf 累加。{Q(CPUQ, 'vecdot_generic')}"},
        {"t": "ul", "x": [
            f"<b>激活也量化</b>：q8_K 是激活的 8bit 量化块（带 bsums 块和）。权重 4bit × 激活 8bit，整数乘。{Q(CPUQ, 'vecdot_generic')}",
            f"<b>min 修正项</b>：仿射 x=d·q-m 的点积 = d·Σ(q_w·q_a) - m·Σq_a。Σq_a 就是激活块和 bsums，预计算好。{Q(CPUQ, 'vecdot_generic')}",
            f"<b>架构特化</b>：generic 是 C 参考版；x86/ARM 有 SIMD 特化（arch/x86/quants.c 等）。函数指针 vec_dot 注册在 CPU 后端。{Q(CPUC, 'q4_k_vecdot')}",
            f"<b>类型注册</b>：type_traits[Q4_K].vec_dot = ggml_vec_dot_q4_K_q8_K。{Q(CPUC, 'q4_k_cpu_traits')}",
        ]},
        {"t": "note", "kind": "src", "x": f"vec_dot 注册源码：<code>.vec_dot = ggml_vec_dot_q4_K_q8_K,</code>（CPU 后端 type_traits）。{Q(CPUC, 'q4_k_vecdot')}"},
        {"t": "note", "kind": "infer", "x": "「整数点积比解压 fp32 快」的体系结构收益（带宽/SIMD/Tensor Core）为推断；源码体现为整数累加 aux32 与位运算解包，未含性能基准。"},
    ],
    files=[
        {"loc": Q(CPUQ, "vecdot_generic"), "what": "q4_K×q8_K 点积 generic"},
        {"loc": Q(CPUC, "q4_k_vecdot"), "what": "vec_dot 函数指针注册"},
        {"loc": Q(CPUC, "q4_k_cpu_traits"), "what": "CPU 后端 Q4_K 条目"},
        {"loc": Q(GC, "q4_k_traits"), "what": "通用 type_traits Q4_K"},
    ],
    params=[
        {"name": "vec_dot_type", "default": "GGML_TYPE_Q8_K", "note": "Q4_K 权重的搭档激活类型", "loc": Q(CPUC, "q4_k_vecdot")},
        {"name": "n % QK_K", "default": "==0", "note": "点积长度须超块整数倍", "loc": Q(CPUQ, "vecdot_generic")},
        {"name": "累加器", "default": "int32 aux32", "note": "整数累加防溢出，最后转 fp32", "loc": Q(CPUQ, "vecdot_generic")},
    ],
    flow=[
        f"<b>输入</b>：q4_K 权重块 + q8_K 激活块。{Q(CPUQ, 'vecdot_generic')}",
        "<b>整数点积</b>：解 nibble → int8×int4 → aux32 ×scale → min 修正。",
        "<b>输出</b>：fp32 点积结果 sumf。权重全程未解压。",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么 min 修正用 bsums？</b>仿射点积展开有 -m·Σq_a 项，Σq_a 是激活块和，量化激活时预计算存 bsums，点积时直接取——避免重复求和。{Q(CPUQ, 'vecdot_generic')}"},
        {"t": "p", "x": f"<b>为什么 int32 累加？</b>256 个 int8×int4 最大约 256×127×15≈48 万，int16 会溢出，int32 安全。最后一次性转 fp32 乘缩放。{Q(CPUQ, 'vecdot_generic')}（数值范围推断）"},
    ],
    pitfalls=[
        {"wrong": "「量化推理要先反量化」", "right": "直接整数点积 + 块缩放修正。反量化是调试/导出用，推理热路径不走。", "loc": Q(CPUQ, "vecdot_generic")},
        {"wrong": "「权重和激活都是 4bit」", "right": "Q4_K 权重 4bit，激活 q8_K 是 8bit。激活精度高于权重（激活动态范围大）。", "loc": Q(CPUC, "q4_k_vecdot")},
    ],
))

# ---------------------------------------------------------------- M9
modules.append(dict(
    id="m9", tag="MIXED PRECISION / OPS", title="混合精度策略与运维：敏感层升 bit",
    lead="llama.cpp 的 Q4_K_M/Q4_K_S 不是「全模型 Q4_K」，而是混合策略：大部分 Q4_K，敏感的 attention.wv/ffn_down 部分层升 Q6_K/Q5_K。70B 模型因 GQA 让 attn_v 张量小 8 倍，升 bit 几乎不增体积却明显提精度。本节讲 llama-quant.cpp 的规则与 quantize 工具入口，以及 LoRA 的 export 合并。",
    analogy="印地图册：市中心（敏感层）印 600dpi（Q6_K），郊区（普通层）印 300dpi（Q4_K）。70B 的市中心地图本来就小（GQA 共享），印精细些几乎不多花钱。整册平均还是 4.5bpw 左右，但关键区域清晰。",
    defn="llama-quant.cpp 按 ftype（Q4_K_M/Q4_K_S/Q3_K_M…）和张量类别（ATTENTION_V/FFN_DOWN/…）查表决定 new_type。Q4_K_M：use_more_bits 的 attn_v 升 Q6_K；Q4_K_S：前 4 层 attn_v 升 Q5_K。70B 特判：attn_v 的 Q3_K/Q4_K 升 Q5_K。8-expert MoE：attn_v 升 Q8_0。",
    purpose=[
        {"t": "p", "x": f"Q4_K_M 规则源码：<code>if ((ftype == Q4_K_M || ftype == Q5_K_M) && use_more_bits(i_attention_wv, n_attention_wv)) new_type = Q6_K;</code>。{LO(LQ, 'q4km_q6k')}"},
        {"t": "ul", "x": [
            f"<b>70B 特判</b>：注释明说 attn_v 比 attn_q 小 8 倍（8 头共享），升 Q5_K 几乎不增体积。{LO(LQ, 'comment_70b')}",
            f"<b>MoE 特判</b>：8-expert 模型 attn_v 升 Q8_0，注释「trades just ~128MB」。{LO(LQ, 'expert_q8')}",
            f"<b>LoRA 导出</b>：export-lora 读 alpha，算 scale，delta=B·A·scale 合并进底座 GGUF。{LO(EX, 'export_scale')} · {LO(EX, 'export_delta_scale')}",
            f"<b>量化类型枚举</b>：F32=0, F16=1, Q4_0=2, Q8_0=8, Q4_K=12。{Q(GH, 'type_f32')} · {Q(GH, 'type_q4_k')}",
        ]},
        {"t": "note", "kind": "comment", "x": f"MoE 注释原话：<code>\"for the 8-expert model, bumping this to Q8_0 trades just ~128MB\"</code>。{LO(LQ, 'expert_q8')}"},
        {"t": "note", "kind": "infer", "x": "「敏感层」的判定（use_more_bits 按层位置）是经验策略；为什么 attn_v/ffn_down 敏感涉及量化误差传播分析，源码未给理论证明，标推断。"},
    ],
    files=[
        {"loc": LO(LQ, "q4km_q6k"), "what": "Q4_K_M 升 Q6_K 规则"},
        {"loc": LO(LQ, "q4ks_q5k"), "what": "Q4_K_S 升 Q5_K 规则"},
        {"loc": LO(LQ, "comment_70b"), "what": "70B GQA 特判注释"},
        {"loc": LO(EX, "export_scale"), "what": "LoRA 导出合并"},
        {"loc": Q(GH, "type_q4_k"), "what": "量化类型枚举"},
    ],
    params=[
        {"name": "ftype Q4_K_M", "default": "混合 Q4_K+Q6_K", "note": "M=medium，敏感层升 bit", "loc": LO(LQ, "q4km_q6k")},
        {"name": "ftype Q4_K_S", "default": "混合 Q4_K+Q5_K", "note": "S=small，前 4 层 attn_v 升 Q5_K", "loc": LO(LQ, "q4ks_q5k")},
        {"name": "70B attn_v", "default": "升 Q5_K", "note": "GQA 共享使张量小 8 倍", "loc": LO(LQ, "comment_70b")},
        {"name": "GGML_TYPE_Q4_K", "default": "12", "note": "枚举值", "loc": Q(GH, "type_q4_k")},
    ],
    flow=[
        f"<b>输入</b>：fp16 GGUF + 目标 ftype。{LO(LQ, 'q4km_q6k')}",
        "<b>逐张量查表</b>：按类别+层位置定 new_type。",
        f"<b>输出</b>：混合精度 GGUF。LoRA 可另行 export 合并。{LO(EX, 'export_delta_scale')}",
    ],
    why=[
        {"t": "p", "x": f"<b>为什么不全升 Q6_K？</b>体积增 50%（6.5625 vs 4.5 bpw）。混合策略把预算花在刀刃上：敏感层升 bit，普通层保持 4bit，平均体积接近 Q4_K 但精度接近 Q5_K。{LO(LQ, 'q4km_q6k')}（权衡推断）"},
        {"t": "p", "x": f"<b>为什么 70B 的 attn_v 特别划算？</b>GQA 8 头共享 K/V，attn_v 行数只有 attn_q 的 1/8。升 bit 的绝对体积增量小，精度收益却实在。注释明说。{LO(LQ, 'comment_70b')}"},
    ],
    pitfalls=[
        {"wrong": "「Q4_K_M 全是 Q4_K」", "right": "M=混合，部分 attn_v 是 Q6_K。名字是「以 Q4_K 为主的混合」。", "loc": LO(LQ, "q4km_q6k")},
        {"wrong": "「LoRA 导出后还能热插」", "right": "export 合并进底座后 LoRA 消失。要热插用运行时 adapter，不 export。", "loc": LO(EX, "export_delta_scale")},
    ],
))

# ---------------------------------------------------------------- steps
steps = []
def step(n, phase, actor, title, io, why, loc, fast=False, fastNote=None):
    d = dict(n=n, phase=phase, actor=actor, title=title, io=io, why=why, loc=loc, fast=fast)
    if fastNote: d["fastNote"] = fastNote
    steps.append(d)

step(1, "SVD", "数学", "看权重矩阵的奇异值谱",
     "W (d×d) → UΣV^T，σ₁≥σ₂≥…",
     "σ 衰减快 → 数值秩小 → 低秩近似/LoRA 有效。Eckart-Young：截断误差=Σ_{i>k}σᵢ²。llama.cpp 无 SVD 实现，此步为数学分析。",
     "数学事实 · " + LO(AD, "lora_weight_struct"), False)
step(2, "定秩", "数学", "选低秩维度 r",
     "r ≪ d（常见 8/16/32）",
     "参数量 2dr vs d²。r=8,d=4096 省 256 倍。赌 ΔW 低秩。",
     LO(AD, "rank_from_b"), False)
step(3, "训练", "LoRA", "冻结 W，训 A (r×d) 和 B (d×r)",
     "ΔW = B·A，B 初始 0",
     "梯度只流向 A/B。底座知识不破坏。llama.cpp 推理不涉及训练。",
     LO(AD, "a_tensor") + " · " + LO(AD, "b_tensor"), False)
step(4, "缩放", "get_scale", "算 scale = alpha / rank",
     "rank = b->ne[0]；scale = adapter_scale·alpha/rank",
     "alpha 是与 r 解耦的强度旋钮。漏除 r 会尺度漂移。",
     LO(AD, "alpha_over_r") + " · " + LO(AD, "rank_from_b"), True)
step(5, "量化", "q4_K_ref", "底座 fp32 → Q4_K 块",
     "256 值超块 → 8 子块搜索 scale/min → 6bit 二级缩放 → 144B",
     "make_qkx2_quants 迭代 20 步最小化加权误差。仿射 x=d·q-m。",
     Q(QC, "q4_k_ref") + " · " + Q(QC, "q4_k_search"), True,
     "工程路径核心：二级缩放（缩放的缩放）省空间保精度。")
step(6, "混合", "llama-quant", "敏感层升 bit",
     "Q4_K_M：部分 attn_v → Q6_K；70B attn_v → Q5_K",
     "预算花在刀刃。70B 因 GQA 共享 attn_v 小 8 倍，升 bit 几乎不增体积。",
     LO(LQ, "q4km_q6k") + " · " + LO(LQ, "comment_70b"), True)
step(7, "GEMM", "vec_dot", "量化整数点积",
     "q4_K × q8_K → int32 累加 → 块缩放修正 → fp32",
     "不解压！解 nibble + 位运算解 scales + min 修正（bsums）。SIMD 友好。",
     Q(CPUQ, "vecdot_generic"), True)
step(8, "LoRA", "build_lora_mm", "base + scale·B·(A·x)",
     "y = W·x + (alpha/r)·B(Ax)",
     "先 A 降维到 r 再 B 升回 d。多适配器累加。可热插。",
     LO(GR, "build_lora_mm") + " · " + LO(GR, "lora_add"), True)
step(9, "导出", "export-lora", "（可选）合并 LoRA 进底座",
     "delta = B·A·scale → 加进 W → 普通 GGUF",
     "合并后零推理开销但失去热插。读 GGUF adapter.lora.alpha。",
     LO(EX, "export_scale") + " · " + LO(EX, "export_delta_scale"), False)

# ---------------------------------------------------------------- structs
structs = []
for bname in ("block_q4_0", "block_q8_0", "block_q4_K", "block_q6_K", "block_q2_K"):
    b = BLOCK(bname)
    structs.append({
        "name": bname, "loc": f"{CM}:{b['line']}", "kind": "C struct",
        "note": (f"注释有效位宽 {b['bpw_comment']} bpw。" if b['bpw_comment'] else "") + (b["assert"] or ""),
        "fields": [{"name": f["name"] + (f["array"] or ""), "type": f["type"], "line": f["line"], "comment": f["comment"] or ""} for f in b["fields"]],
    })
structs.append({
    "name": "llama_adapter_lora_weight", "loc": f"{AD}:{LR['anchors'][AD]['lora_weight_struct']['line']}", "kind": "C++ struct",
    "note": "LoRA 权重对：a/b 两个 ggml_tensor + get_scale(alpha/rank)。rank 从 b->ne[0] 读。",
    "fields": [
        {"name": "a", "type": "ggml_tensor*", "line": LR["anchors"][AD]["a_tensor"]["line"], "comment": "r×d 降维矩阵"},
        {"name": "b", "type": "ggml_tensor*", "line": LR["anchors"][AD]["b_tensor"]["line"], "comment": "d×r 升维矩阵"},
        {"name": "get_scale", "type": "float(alpha, adapter_scale)", "line": LR["anchors"][AD]["get_scale"]["line"], "comment": "alpha/rank"},
    ],
})
structs.append({
    "name": "type_traits 注册表", "loc": f"{GC}:{QT['anchors'][GC]['q4_0_traits']['line']}", "kind": "C table",
    "note": "每种量化类型的元信息：块值数、块字节、是否量化、反量化/量化函数指针。脚本从源码解析。",
    "fields": [{"name": t["type_name"], "type": f"blck={t.get('blck_size','?')} size={t.get('type_size','?')}", "line": t["line"], "comment": "quantized=" + str(t.get("is_quantized", "?"))} for t in QT["type_traits"]],
})

# ---------------------------------------------------------------- params
def P(name, default, cat, note, I, Fq, T, loc, comment=None):
    d = dict(n=name, c=cat, d=str(default), x=note, I=I, F=Fq, T=T, loc=loc)
    if comment: d["comment"] = comment
    return d

params = [
    P("QK4_0", "32", "块结构", "Q4_0 块值数。32 值共享一个 fp16 缩放。", 3, 1, False, Q(CM, "qk4_0")),
    P("QK_K", "256", "块结构", "K-quant 超块值数。8 子块×32。", 3, 1, False, Q(CM, "qk_k")),
    P("K_SCALE_SIZE", "12", "块结构", "Q4_K 子块缩放打包字节（16×6bit）。", 2, 1, True, Q(CM, "k_scale_size")),
    P("block_q4_0 尺寸", "18 字节", "块结构", "2(d)+16(qs)。4.5 bpw。static_assert 保证。", 3, 1, True, Q(CM, "q4_0_assert")),
    P("block_q4_K 尺寸", "144 字节", "块结构", "4(d/dmin)+12(scales)+128(qs)。4.5 bpw。", 3, 1, True, Q(CM, "q4_k_assert")),
    P("Q4_0 d", "max/-8", "量化数学", "对称缩放，带符号 max。不是 max/15。", 3, 1, True, Q(QC, "q4_0_d")),
    P("Q4_0 偏移", "+8.5", "量化数学", "+0.5 四舍五入 +8 偏移到 [0,15]。", 2, 1, True, Q(QC, "q4_0_round")),
    P("Q4_K 子块缩放", "6bit (max 63)", "量化数学", "二级量化：scale/min 各 6bit。", 3, 1, True, Q(QC, "q4_k_6bit")),
    P("Q4_K 搜索步数", "20", "量化数学", "make_qkx2_quants 迭代最小化加权误差。", 2, 1, False, Q(QC, "q4_k_search")),
    P("Q4_K 权重", "av_x+|x|", "量化数学", "搜索权重让大值更受重视。", 1, 1, False, Q(QC, "q4_k_weights")),
    P("LoRA rank", "B.ne[0]", "LoRA", "从形状读，不存字段。8/16/32 常见。", 3, 3, True, LO(AD, "rank_from_b")),
    P("LoRA alpha", "GGUF 读取", "LoRA", "强度旋钮。scale=alpha/r。", 3, 3, True, LO(EX, "read_alpha")),
    P("LoRA scale", "alpha/rank", "LoRA", "不是 alpha！漏除 r 尺度漂移。", 3, 2, True, LO(AD, "alpha_over_r")),
    P("ftype Q4_K_M", "Q4_K+Q6_K 混合", "策略", "敏感 attn_v 升 Q6_K。M≠全 Q4_K。", 3, 3, True, LO(LQ, "q4km_q6k")),
    P("ftype Q4_K_S", "Q4_K+Q5_K 混合", "策略", "前 4 层 attn_v 升 Q5_K。", 2, 2, False, LO(LQ, "q4ks_q5k")),
    P("70B attn_v", "升 Q5_K", "策略", "GQA 共享使张量小 8 倍，升 bit 划算。", 2, 1, False, LO(LQ, "comment_70b")),
    P("GGML_TYPE_Q4_0", "2", "枚举", "类型枚举值。", 1, 1, False, Q(GH, "type_q4_0")),
    P("GGML_TYPE_Q4_K", "12", "枚举", "类型枚举值。", 1, 1, False, Q(GH, "type_q4_k")),
    P("vec_dot 搭档", "Q8_K", "GEMM", "Q4_K 权重配 8bit 激活。", 2, 1, True, Q(CPUC, "q4_k_vecdot")),
    P("n % QK_K", "==0", "GEMM", "点积长度须超块整数倍。", 2, 1, False, Q(CPUQ, "vecdot_generic")),
]

criteria = [
    {"k": "影响大（I=3）", "x": "改错结果全错：块尺寸、缩放公式、LoRA scale、混合策略。"},
    {"k": "常调（F=3）", "x": "日常会动：LoRA rank/alpha、ftype 选择。"},
    {"k": "易误解（T）", "x": "与直觉相反：4.5bpw 不是 4、d=max/-8 不是 max/15、scale=alpha/r 不是 alpha、Q4_K_M 是混合、二级缩放。"},
]

# ---------------------------------------------------------------- glossary
glossary = [
    {"en": "SVD", "cn": "奇异值分解", "x": "A=UΣV^T。任意矩阵可分解，σ 是主方向强度。"},
    {"en": "Singular Value", "cn": "奇异值", "x": "Σ 对角元 σᵢ。几何上是椭球半轴长。"},
    {"en": "Rank", "cn": "秩", "x": "非零奇异值个数=独立信息维度。"},
    {"en": "Eckart-Young", "cn": "最优低秩近似定理", "x": "截断 SVD 是 Frobenius 范数下最优秩 k 近似。"},
    {"en": "Low-Rank", "cn": "低秩", "x": "秩 r≪d。参数 2dr vs d²。"},
    {"en": "LoRA", "cn": "低秩适配", "x": "冻结 W，训 ΔW=BA。r≪d，省几百倍参数。"},
    {"en": "LoRA alpha", "cn": "LoRA 强度", "x": "scale=alpha/rank。与 r 解耦的旋钮。"},
    {"en": "LoRA rank", "cn": "LoRA 秩", "x": "A/B 的瘦维度。llama.cpp 从 b->ne[0] 读。"},
    {"en": "Quantization", "cn": "量化", "x": "浮点→小整数+缩放。仿射 x≈d·q+m。"},
    {"en": "Affine Quant", "cn": "仿射量化", "x": "x=d·q+m，带偏移。Q4_K 用。"},
    {"en": "Symmetric Quant", "cn": "对称量化", "x": "x=d·q，以 0 为中心。Q4_0 用。"},
    {"en": "Scale (d)", "cn": "缩放因子", "x": "每个整数格代表的浮点值。块级。"},
    {"en": "Block", "cn": "量化块", "x": "共享缩放的值组。Q4_0=32，Q4_K 超块=256。"},
    {"en": "Super-block", "cn": "超块", "x": "K-quant 的 256 值组，含 8 子块。"},
    {"en": "Q4_0", "cn": "4bit 对称块", "x": "32 值+fp16 d，18B，4.5bpw。"},
    {"en": "Q4_K", "cn": "4bit K-quant", "x": "256 值超块+二级缩放，144B，4.5bpw。主力。"},
    {"en": "Q6_K", "cn": "6bit K-quant", "x": "6.5625bpw。混合策略里敏感层用。"},
    {"en": "Q8_0", "cn": "8bit 对称块", "x": "32 值+fp16 d。激活量化常用。"},
    {"en": "bpw", "cn": "每权重位数", "x": "bits per weight。含缩放开销。Q4_0=4.5。"},
    {"en": "Nibble", "cn": "半字节", "x": "4bit。两 nibble 打包一字节。"},
    {"en": "Two-level Scale", "cn": "二级缩放", "x": "子块缩放再量化 6bit，超块 d/dmin 还原。"},
    {"en": "make_qkx2_quants", "cn": "搜索量化", "x": "迭代 20 步最小化加权误差求 scale/min。"},
    {"en": "imatrix", "cn": "重要性矩阵", "x": "校准数据估计权重重要性，指导量化误差分配。"},
    {"en": "Quant GEMM", "cn": "量化矩阵乘", "x": "整数点积+块缩放修正，不解压。"},
    {"en": "vec_dot", "cn": "点积函数指针", "x": "type_traits 注册，架构特化（x86/ARM SIMD）。"},
    {"en": "bsums", "cn": "激活块和", "x": "q8_K 预计算的 Σq_a，供 min 修正项。"},
    {"en": "Mixed Precision", "cn": "混合精度", "x": "敏感层升 bit。Q4_K_M=Q4_K+Q6_K。"},
    {"en": "ftype", "cn": "文件量化类型", "x": "Q4_K_M/Q4_K_S/Q3_K_M 等，决定混合策略。"},
    {"en": "GQA", "cn": "分组查询注意力", "x": "K/V 头共享。70B attn_v 小 8 倍。"},
    {"en": "export-lora", "cn": "LoRA 导出", "x": "delta=B·A·scale 合并进底座，失去热插。"},
    {"en": "Frobenius Norm", "cn": "F 范数", "x": "||A||_F²=Σσᵢ²。低秩近似误差度量。"},
    {"en": "ggml_half", "cn": "半精度", "x": "fp16，2 字节。缩放因子用。"},
]

# ---------------------------------------------------------------- checklist
checklist = [
    {"i": "SVD：A=UΣV^T，秩=非零 σ 个数", "c": "推断", "loc": "数学事实", "n": "通用线代定理，llama.cpp 无 SVD 实现"},
    {"i": "Eckart-Young：截断 SVD 最优低秩近似", "c": "推断", "loc": "数学事实", "n": "数学定理"},
    {"i": "LoRA ΔW=BA，参数量 2dr", "c": "源码支撑", "loc": LO(AD, "a_tensor") + " · " + LO(AD, "b_tensor"), "n": "a/b 两个瘦矩阵"},
    {"i": "LoRA scale=alpha/rank", "c": "源码支撑", "loc": LO(AD, "alpha_over_r"), "n": "adapter_scale*alpha/rank"},
    {"i": "rank 从 b->ne[0] 读，不存字段", "c": "源码支撑", "loc": LO(AD, "rank_from_b"), "n": "const float rank=(float)b->ne[0]"},
    {"i": "LoRA 前向 base+scale·B·(A·x)", "c": "源码支撑", "loc": LO(GR, "build_lora_mm") + " · " + LO(GR, "lora_add"), "n": "build_lora_mm 逐行"},
    {"i": "LoRA 先 A 降维再 B 升维", "c": "源码支撑", "loc": LO(GR, "lora_inner_a") + " · " + LO(GR, "lora_ba"), "n": "mul_mat(B, mul_mat(A, cur))"},
    {"i": "多 LoRA 累加", "c": "源码支撑", "loc": LO(GR, "build_lora_mm"), "n": "for 遍历 loras"},
    {"i": "export-lora 合并 delta·scale", "c": "源码支撑", "loc": LO(EX, "export_scale") + " · " + LO(EX, "export_delta_scale"), "n": "delta=ggml_scale(delta,scale)"},
    {"i": "Q4_0：32 值+fp16 d，18B，4.5bpw", "c": "源码支撑", "loc": Q(CM, "q4_0_struct") + " · " + Q(CM, "q4_0_assert"), "n": "static_assert sizeof==2+16"},
    {"i": "Q4_0 d=max/-8（带符号）", "c": "源码支撑", "loc": Q(QC, "q4_0_d"), "n": "const float d=max/-8"},
    {"i": "Q4_0 +8.5 四舍五入+偏移", "c": "源码支撑", "loc": Q(QC, "q4_0_round"), "n": "MIN(15,(int8_t)(x0+8.5f))"},
    {"i": "Q4_0 打包 j 与 j+16", "c": "源码支撑", "loc": Q(QC, "q4_0_pack"), "n": "xi1 取 x[i*qk+qk/2+j]，<<4"},
    {"i": "Q4_K：256 超块 8 子块，144B，4.5bpw", "c": "源码支撑", "loc": Q(CM, "q4_k_struct") + " · " + Q(CM, "q4_k_assert") + " · " + Q(CM, "q4_k_comment_bpw"), "n": "注释 Effectively 4.5 bits"},
    {"i": "Q4_K 仿射 x=a·q+b", "c": "注释说明", "loc": Q(CM, "q4_k_comment_affine"), "n": "注释原话"},
    {"i": "Q4_K 子块缩放 6bit 二级量化", "c": "源码支撑", "loc": Q(QC, "q4_k_inv_scale") + " · " + Q(QC, "q4_k_6bit"), "n": "63/max_scale，MIN(63,ls)"},
    {"i": "Q4_K make_qkx2 搜索 20 步", "c": "源码支撑", "loc": Q(QC, "q4_k_search") + " · " + Q(QC, "make_qkx2"), "n": "nstep=20"},
    {"i": "Q4_K 搜索权重 av_x+|x|", "c": "源码支撑", "loc": Q(QC, "q4_k_weights"), "n": "weights[l]=av_x+fabsf(x)"},
    {"i": "量化 GEMM 整数点积不解压", "c": "源码支撑", "loc": Q(CPUQ, "vecdot_generic"), "n": "int8×int4→aux32，块缩放修正"},
    {"i": "min 修正用 bsums", "c": "源码支撑", "loc": Q(CPUQ, "vecdot_generic"), "n": "sumi+=bsums[j]*mins[j/2]"},
    {"i": "Q4_K 配 q8_K 激活", "c": "源码支撑", "loc": Q(CPUC, "q4_k_vecdot"), "n": "vec_dot 注册"},
    {"i": "Q4_K_M 部分 attn_v 升 Q6_K", "c": "源码支撑", "loc": LO(LQ, "q4km_q6k"), "n": "use_more_bits→Q6_K"},
    {"i": "70B attn_v 小 8 倍升 Q5_K", "c": "注释说明", "loc": LO(LQ, "comment_70b"), "n": "注释原话 8x smaller"},
    {"i": "MoE 8-expert attn_v 升 Q8_0 ~128MB", "c": "注释说明", "loc": LO(LQ, "expert_q8"), "n": "注释原话 trades just ~128MB"},
    {"i": "类型枚举 Q4_0=2 Q4_K=12", "c": "源码支撑", "loc": Q(GH, "type_q4_0") + " · " + Q(GH, "type_q4_k"), "n": "ggml.h 枚举"},
    {"i": "分块量化防 outlier 绑架", "c": "推断", "loc": Q(QC, "q4_0_amax"), "n": "逐块 amax 结构推出动机"},
    {"i": "LoRA B 初始 0", "c": "未确认", "loc": LO(AD, "lora_weight_struct"), "n": "LoRA 论文约定，llama.cpp 推理不涉及初始化"},
    {"i": "整数点积比解压快的具体加速比", "c": "未确认", "loc": Q(CPUQ, "vecdot_generic"), "n": "源码无性能基准"},
    {"i": "use_more_bits 的层位置判定理论", "c": "未确认", "loc": LO(LQ, "q4km_q6k"), "n": "经验策略，源码未给理论证明"},
]

# ---------------------------------------------------------------- arch
arch = {
    "viewBox": "0 0 920 600",
    "zones": [
        {"x": 20, "y": 26, "w": 430, "h": 470, "label": "低秩线 · SVD → LoRA"},
        {"x": 470, "y": 26, "w": 430, "h": 470, "label": "量化线 · Q4_0 → Q4_K → GEMM"},
        {"x": 20, "y": 520, "w": 880, "h": 64, "label": "点击跳转"},
    ],
    "nodes": [
        {"x": 40, "y": 60, "w": 390, "h": 44, "label": "W (d×d) → SVD → σ 谱", "sub": "秩 = 非零 σ 个数", "m": "m3"},
        {"x": 40, "y": 124, "w": 390, "h": 44, "label": "截断 / 定秩 r", "sub": "Eckart-Young 最优近似", "m": "m3"},
        {"x": 40, "y": 188, "w": 390, "h": 44, "label": "LoRA：ΔW = B(d×r)·A(r×d)", "sub": "冻结 W，训 A/B", "m": "m4"},
        {"x": 40, "y": 252, "w": 390, "h": 44, "label": "scale = alpha / rank", "sub": "rank=b->ne[0]", "m": "m4"},
        {"x": 40, "y": 316, "w": 390, "h": 44, "label": "前向 y = W·x + scale·B(Ax)", "sub": "build_lora_mm", "m": "m4"},
        {"x": 40, "y": 380, "w": 390, "h": 44, "label": "export-lora 合并 / 热插", "sub": "delta·scale 进底座", "m": "m9"},
        {"x": 490, "y": 60, "w": 390, "h": 44, "label": "fp32 行 → 分块求 amax", "sub": "32 值 / 256 值", "m": "m5"},
        {"x": 490, "y": 124, "w": 390, "h": 44, "label": "Q4_0：d=max/-8，4bit 打包", "sub": "18B/32 值 = 4.5bpw", "m": "m6"},
        {"x": 490, "y": 188, "w": 390, "h": 44, "label": "Q4_K：8 子块搜索 scale/min", "sub": "make_qkx2_quants 20 步", "m": "m7"},
        {"x": 490, "y": 252, "w": 390, "h": 44, "label": "二级缩放：6bit + 超块 d/dmin", "sub": "144B/256 值 = 4.5bpw", "m": "m7"},
        {"x": 490, "y": 316, "w": 390, "h": 44, "label": "混合精度：敏感层升 Q6_K", "sub": "Q4_K_M / 70B 特判", "m": "m9"},
        {"x": 490, "y": 380, "w": 390, "h": 44, "label": "量化 GEMM：q4_K×q8_K 整数点积", "sub": "不解压 + bsums 修正", "m": "m8"},
        {"x": 40, "y": 444, "w": 840, "h": 40, "label": "汇合：量化底座 + LoRA 贴纸 → 部署推理", "sub": "", "m": "m2"},
        {"x": 40, "y": 540, "w": 130, "h": 34, "label": "秩与 SVD", "sub": "", "m": "m3"},
        {"x": 190, "y": 540, "w": 130, "h": 34, "label": "LoRA", "sub": "", "m": "m4"},
        {"x": 340, "y": 540, "w": 130, "h": 34, "label": "量化数学", "sub": "", "m": "m5"},
        {"x": 490, "y": 540, "w": 110, "h": 34, "label": "Q4_0", "sub": "", "m": "m6"},
        {"x": 620, "y": 540, "w": 110, "h": 34, "label": "Q4_K", "sub": "", "m": "m7"},
        {"x": 750, "y": 540, "w": 130, "h": 34, "label": "量化 GEMM", "sub": "", "m": "m8"},
    ],
    "arrows": [
        {"d": "M235 104 V 118", "hot": True},
        {"d": "M235 168 V 182", "hot": True},
        {"d": "M235 232 V 246", "hot": True},
        {"d": "M235 296 V 310", "hot": True},
        {"d": "M235 360 V 374", "hot": True},
        {"d": "M685 104 V 118", "hot": True},
        {"d": "M685 168 V 182", "hot": True},
        {"d": "M685 232 V 246", "hot": True},
        {"d": "M685 296 V 310", "hot": True},
        {"d": "M685 360 V 374", "hot": True},
        {"d": "M235 424 V 438", "hot": False},
        {"d": "M685 424 V 438", "hot": False},
    ],
    "labels": [{"x": 240, "y": 470, "t": "两条压缩线汇合"}],
}

# ---------------------------------------------------------------- home
homeHTML = f"""
<div class="hero">
  <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
    大模型线性代数 · 第 3 课 · llama.cpp {QT['commit'][0]} · {QT['commit'][1]}
  </div>
  <h2>SVD、LoRA 与量化背后的线性代数：<br>把 d² 压成 2dr，把 fp32 压成 4bit</h2>
  <p>这份课程面向「会 C 和 Linux 命令行，但没接触过<b>奇异值分解、秩、低秩近似、LoRA、仿射量化</b>」的读者。两条压缩线都来自线代：<b>低秩</b>——SVD 告诉你矩阵的有效维度，LoRA 用 ΔW=BA 把微调参数从 d² 降到 2dr；<b>量化</b>——仿射映射 x≈d·q+m 把 fp32 压成 4bit 整数+块缩放。数学部分讲透 SVD/秩/Eckart-Young，工程部分落到 llama.cpp 行级：block_q4_0/q4_K 结构体、make_qkx2_quants 搜索、二级缩放、量化 GEMM 整数点积、LoRA 的 alpha/rank、混合精度策略。全部行号脚本解析、构建期校验，块尺寸由 static_assert 复算。</p>
  <div class="meta-row">
    <span class="pill">llama.cpp <b>{QT['commit'][0]}</b> · {QT['commit'][1]}</span>
    <span class="pill">量化锚点 <b>{sum(len(v) for v in QT['anchors'].values())}</b></span>
    <span class="pill">LoRA 锚点 <b>{sum(len(v) for v in LR['anchors'].values())}</b></span>
    <span class="pill">参数 <b>{len(params)}</b> · 术语 <b>{len(glossary)}</b> · 自检 <b>{len(checklist)}</b></span>
  </div>
</div>

<h3 class="sec">全景图 <span class="sub">点击任意方块跳转</span></h3>
<div class="arch-wrap">__ARCH__</div>
<p class="arch-tip">左 = 低秩线（SVD→LoRA）；右 = 量化线（Q4_0→Q4_K→GEMM）。底部汇合 = 量化底座 + LoRA 贴纸的部署形态。</p>
<p class="scroll-hint">← 图可左右滑动 →</p>

<div class="cards">
  <div class="card"><div class="n">2dr</div><div class="l">vs d²</div><div class="d">LoRA 参数量。r=8,d=4096 省 256 倍。</div></div>
  <div class="card"><div class="n">4.5</div><div class="l">bpw（Q4_0/Q4_K）</div><div class="d">含缩放开销。fp16 是 16bpw，约 1/3.56。</div></div>
  <div class="card"><div class="n">9</div><div class="l">步主流程</div><div class="d">SVD→定秩→训练→缩放→量化→混合→GEMM→LoRA→导出。</div></div>
  <div class="card"><div class="n">3</div><div class="l">个交互实验台</div><div class="d">SVD 单位圆→椭圆、LoRA 低秩旁路、量化网格误差。</div></div>
</div>

<h3 class="sec">先建立心智模型：地图册</h3>
<div class="prose">
  <ul>
    <li><b>SVD 是航拍</b>：测出哪些是主干道（大奇异值），哪些是小巷。只留主干道 = 低秩近似。</li>
    <li><b>LoRA 是修正贴纸</b>：底图（W）不重印，另贴一张只有几条主线的贴纸（ΔW=BA），按比例尺 α/r 缩放。可撕可换。</li>
    <li><b>量化是网格化</b>：精确坐标四舍五入到网格点（4bit 整数），另记比例尺（块缩放 d）。32/256 值一把专属尺子，防 outlier 绑架。</li>
    <li><b>Q4_K 是尺子的尺子</b>：8 把子块尺子的刻度再量化成 6bit，超块 d/dmin 还原。二级缩放省空间保精度。</li>
    <li><b>量化 GEMM 不解压</b>：直接用网格整数算距离，最后乘比例尺。省带宽省显存。</li>
  </ul>
</div>

<h3 class="sec">三种可信度，全文都标了</h3>
<div class="legend">
  <span><span class="badge b-src">源码明确</span> llama.cpp 代码可指认</span>
  <span><span class="badge b-cmt">注释原话</span> 源码注释</span>
  <span><span class="badge b-inf">推断</span> 数学定理/结构推出</span>
  <span><span class="badge b-unk">未确认</span> 没找到，不编</span>
</div>
<div class="prose">
  <p>蓝色徽标形如 <code>ggml-quants.c:129</code>、<code>llama-adapter.h:55</code>。点击复制。行号由 scan.py 正则解析 + 结构体字段 AST 式提取，refs.py 构建期校验。块尺寸（18B/144B）由 static_assert 表达式复算。<b>SVD/LoRA 数学为通用线代定理</b>（标推断/数学事实），llama.cpp 不含 SVD 实现；量化与 LoRA 工程实现标源码明确。</p>
  <p><b>姊妹课</b>：《一个 token 的线性代数之旅》建立查表/GEMM/softmax 积木；《Attention 不过是三次矩阵乘法》深挖注意力；本课讲权重压缩。建议顺序：线代之旅 → 注意力 → 本课。</p>
</div>

<h3 class="sec">建议的读法</h3>
<div class="prose">
  <ul>
    <li><b>第一遍</b>：本页图 → 02 节 9 步动画 → 03 节 SVD 实验台（看单位圆变椭圆）→ 05 节量化实验台（看 outlier 绑架）。</li>
    <li><b>第二遍</b>：LoRA 的 alpha/r → 04；Q4_0 的 18 字节 → 06；Q4_K 二级缩放 → 07；量化 GEMM → 08。</li>
    <li><b>第三遍</b>：11 节参数手册按「易误解」筛——4.5bpw 不是 4、d=max/-8、scale=alpha/r、Q4_K_M 是混合、二级缩放，五个坑值回票价。</li>
  </ul>
</div>
<div class="footer">数据来源：<code>~/git/llama.cpp</code>（master {QT['commit'][0]}）。脚本见 <code>course/linalg-svd/tools/</code>：scan.py（结构体/锚点扫描）→ refs.py（校验）→ build_data.py（装配）。</div>
"""

# ---------------------------------------------------------------- factsHTML
def block_table(bname):
    b = BLOCK(bname)
    rows = "".join(f"<tr><td><code>{f['name']}{f['array'] or ''}</code></td><td>{f['type']}</td><td>{f['comment'] or ''}</td><td>{CM}:{f['line']}</td></tr>" for f in b["fields"])
    return f"<h4 class='mini'>{bname} <span style='font-weight:400;color:var(--ink-3)'>（{b['line']}-{b['end']} 行{'，' + str(b['bpw_comment']) + ' bpw' if b['bpw_comment'] else ''}）</span></h4><div class='tbl-wrap'><table class='tbl'><thead><tr><th>字段</th><th>类型</th><th>注释</th><th>行号</th></tr></thead><tbody>{rows}</tbody></table></div><p style='font-size:12px;color:var(--ink-3);font-family:var(--mono)'>{b['assert'] or ''}</p>"

traits_rows = "".join(f"<tr><td><code>{t['type_name']}</code></td><td>{t.get('blck_size','?')}</td><td>{t.get('type_size','?')}</td><td>{t.get('is_quantized','?')}</td><td>{GC}:{t['line']}</td></tr>" for t in QT["type_traits"])
anchor_rows = ""
for file, anch in {**QT["anchors"], **LR["anchors"]}.items():
    for k, v in anch.items():
        anchor_rows += f"<tr><td><code>{k}</code></td><td style='font-family:var(--mono);font-size:11px'>{file.split('/')[-1]}:{v['line']}</td><td style='font-family:var(--mono);font-size:11px'>{v['text'][:75].replace('<','&lt;')}</td></tr>"

factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; SIZE RECOMPUTATION</div>
  <h2>量化块字段表 + 尺寸复算 + type_traits + 全量锚点</h2>
  <p>结构体字段由 scan.py 从 ggml-common.h 逐行解析（类型/数组/注释/行号），尺寸由 static_assert 表达式复算。type_traits 从 ggml.c 解析。全部构建期校验。</p>
</div>
<h3 class="sec">块尺寸复算 <span class="sub">static_assert 表达式 → 字节 → bpw</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>块</th><th>表达式</th><th>字节</th><th>值数</th><th>bpw</th></tr></thead>
<tbody>
<tr><td>block_q4_0</td><td style="font-family:var(--mono);font-size:11px">2 + 32/2</td><td>18</td><td>32</td><td>4.5</td></tr>
<tr><td>block_q8_0</td><td style="font-family:var(--mono);font-size:11px">2 + 32</td><td>34</td><td>32</td><td>8.5</td></tr>
<tr><td>block_q4_K</td><td style="font-family:var(--mono);font-size:11px">2×2 + 12 + 256/2</td><td>144</td><td>256</td><td>4.5</td></tr>
<tr><td>block_q6_K</td><td style="font-family:var(--mono);font-size:11px">2 + 256/16 + 3×256/4</td><td>210</td><td>256</td><td>6.5625</td></tr>
<tr><td>block_q2_K</td><td style="font-family:var(--mono);font-size:11px">2×2 + 256/16 + 256/4</td><td>84</td><td>256</td><td>2.625</td></tr>
</tbody>
</table></div>
<div class="prose"><p>bpw = 字节×8/值数。Q4_0 与 Q4_K 同为 4.5bpw，但 Q4_K 用二级缩放+仿射换更高精度。Q6_K 的 6.5625 与注释一致。这些数由 static_assert 表达式算出，不是手抄。</p></div>
<h3 class="sec">结构体字段全量 <span class="sub">脚本解析</span></h3>
{block_table("block_q4_0")}
{block_table("block_q4_K")}
{block_table("block_q6_K")}
<h3 class="sec">type_traits 注册表 <span class="sub">ggml.c · 脚本解析</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>类型</th><th>blck_size</th><th>type_size</th><th>is_quantized</th><th>行号</th></tr></thead>
<tbody>{traits_rows}</tbody>
</table></div>
<h3 class="sec">全量锚点 <span class="sub">{sum(len(v) for v in QT['anchors'].values()) + sum(len(v) for v in LR['anchors'].values())} 个 · 量化 + LoRA</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>锚点</th><th>位置</th><th>源码原文（截断）</th></tr></thead>
<tbody>{anchor_rows}</tbody>
</table></div>
"""

genNote = """
<ul>
  <li><code>tools/scan.py</code>：正则定位 ggml-common.h/ggml-quants.c/ggml.c/ggml.h/CPU 后端/llama-adapter.h/llama-graph.cpp/export-lora.cpp/llama-quant.cpp 锚点；逐行解析 block_* 结构体字段（类型/数组/注释/行号）与 static_assert；解析 type_traits 表。</li>
  <li><code>tools/refs.py</code>：Q()/LO()/L()/BLOCK()/TRAIT() 引用校验，读真实文件确认行内容。</li>
  <li><code>tools/build_data.py</code>：人工讲解 + 脚本事实装配。块尺寸/bpw 由 static_assert 表达式复算。</li>
</ul>
<p><b>SVD/LoRA 数学</b>为通用线代定理（标推断/数学事实），llama.cpp 不含 SVD 实现。量化与 LoRA 工程实现全部落到源码行级。LoRA 初始化约定、性能加速比、use_more_bits 理论标「未确认」。</p>
"""

data = {
    "meta": {"title": "SVD、LoRA 与量化背后的线性代数", "commit": QT["commit"][0], "date": QT["commit"][1],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": sum(len(v) for v in QT["anchors"].values()) + sum(len(v) for v in LR["anchors"].values())},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch, "modules": modules, "steps": steps,
    "pathLabels": ["数学完整路径", "工程关键路径"],
    "animNote": "「工程关键路径」= 只看 llama.cpp 源码可指认的步骤。数学路径含 SVD/定秩/训练（llama.cpp 无实现，标数学事实）。第 5-8 步是部署热路径。",
    "structs": structs,
    "structsTitle": "量化块结构体 + LoRA 权重对 + type_traits 注册表",
    "structsLead": "量化的「数据结构」是 C 结构体：block_q4_0/q4_K 的每个字段、字节尺寸、static_assert 都由脚本从 ggml-common.h 解析。LoRA 的数据结构是 a/b 两个 ggml_tensor 指针 + get_scale。看字段就明白 4.5bpw 怎么来的。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」策展。块尺寸/缩放公式/枚举值由脚本从源码解析。特别注意 4.5bpw、d=max/-8、scale=alpha/r、Q4_K_M 是混合。",
    "factsHTML": factsHTML, "glossary": glossary,
    "glossaryLead": "统一「英文 → 中文 → 一句话」。特别注意：二级缩放、仿射 vs 对称、bpw 含开销、LoRA scale=alpha/r、量化 GEMM 不解压。",
    "checklist": checklist,
    "checkLead": "全部结论级说法逐条列出。SVD 数学标推断（通用定理），LoRA 初始化/性能加速比/use_more_bits 理论标未确认，不编。",
    "genNote": genNote,
}

with open(OUT, "w", encoding="utf-8") as f:
    f.write("window.LINALG_SVD = " + json.dumps(data, ensure_ascii=False) + ";\n")
print("OK", OUT)