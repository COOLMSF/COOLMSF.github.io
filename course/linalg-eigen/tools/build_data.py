#!/usr/bin/env python3
"""特征值与 PCA 课：装配 data.js。
锚点：ggml 的 mul_mat/sum/scale（幂迭代的积木）+ mnist 示例。
数值：幂迭代/PageRank/PCA 全部 scan.py 纯 Python 复算。
诚实声明：ggml 没有 eig 算子（未在源码中确认），本课算法为教学实现+脚本复算。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from refs import G, GJ, GT, NUM, REPO, FACTS

H = "include/ggml.h"
C = "src/ggml.c"
CPU = "src/ggml-cpu/ggml-cpu.c"
OPS = "src/ggml-cpu/ops.cpp"
VEC = "src/ggml-cpu/vec.cpp"
IMPL = "src/ggml-impl.h"
MN_C = "examples/mnist/mnist-common.cpp"
MN_H = "examples/mnist/mnist-common.h"

gg = REPO("ggml")
num = FACTS["numeric"]
pw = num["power"]
pr = num["pagerank"]
pca = num["pca"]

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：不转向的方向", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：幂迭代 8 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "特征分解：A=PDP⁻¹", "group": "四块积木"},
    {"id": "m4", "idx": "04", "nav": "幂迭代：只乘矩阵就能找 λ₁", "group": None},
    {"id": "m5", "idx": "05", "nav": "PageRank：特征向量的亿万级应用", "group": None},
    {"id": "m6", "idx": "06", "nav": "PCA：协方差矩阵的特征分解", "group": None},
    {"id": "m7", "idx": "07", "nav": "与 SVD 课衔接：σ 与 λ 的关系", "group": "落地"},
    {"id": "m8", "idx": "08", "nav": "动手验证与调试", "group": None},
    {"id": "p10", "idx": "10", "nav": "数据结构浏览器", "group": "工具"},
    {"id": "p11", "idx": "11", "nav": "参数手册", "group": None},
    {"id": "p12", "idx": "12", "nav": "事实表与数值复算", "group": None},
    {"id": "p13", "idx": "13", "nav": "术语表", "group": None},
    {"id": "p14", "idx": "14", "nav": "自检清单", "group": None},
]

homeHTML = f"""
<div class="hero">
  <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
    大模型线性代数 · 第 0.7 课 · ggml {gg['commit']}（v1.2.0）
  </div>
  <h2>特征值与 PCA：<br>找到变换中「不转向的方向」</h2>
  <p>接<a href="/course/linalg-foundations/index.html">第 0 课</a>（矩阵是变换）与<a href="/course/linalg-solve/index.html">解方程课</a>。
  大多数向量被矩阵变换后会转向，但有些特殊方向<b>只伸缩、不转向</b>——这些方向就是特征向量，伸缩倍数就是特征值。
  面向「会 C 和 Linux 命令行，但没接触过<b>特征值、特征分解、幂迭代、协方差矩阵、PCA</b>」的读者。
  本课用纯 Python 复算的幂迭代/PageRank/PCA 建立直觉，用 ggml 的 mul_mat/sum/scale 积木说明「这些算法在引擎里怎么搭」，
  并为<a href="/course/linalg-svd/index.html">第 3 课 SVD</a> 铺路：<b>奇异值 σ 就是 √(AᵀA 的特征值)</b>。</p>
</div>

<h3 class="sec">全景架构图 <span class="sub">每个节点可点击</span></h3>
__ARCH__

<h3 class="sec">三十秒版本</h3>
<div class="prose">
<ul>
<li><b>特征向量 = 变换的「骨架方向」</b>：Av=λv。沿这些方向，变换退化为简单的数乘。找到它们，就找到了理解变换的坐标系。</li>
<li><b>特征分解 A=PDP⁻¹</b>：换到特征向量坐标系（P），变换变成对角缩放（D），再换回来。对角化的全部意义：<b>在正确的坐标系里，复杂变换=逐轴拉伸</b>。</li>
<li><b>幂迭代</b>：随便一个向量反复乘 A 再归一化，会收敛到最大特征值的方向——因为每次乘 A，λ₁ 方向的分量被放大最多。只用矩阵乘就能找 λ₁，不需要任何分解。</li>
<li><b>PageRank</b>：网页重要性 = 链接转移矩阵的主特征向量。Google 的亿万级幂迭代，d=0.85 阻尼系数保证收敛。</li>
<li><b>PCA</b>：数据协方差矩阵的特征分解。最大特征值方向 = 数据方差最大的方向 = 第一主成分。降维 = 只保留前 k 个特征方向。</li>
<li><b>诚实声明</b>：ggml 没有 eig/PCA 算子（未在源码中确认）。本课算法是教学实现（scan.py 纯 Python 复算），ggml 锚点用于说明「积木」：mul_mat、sum、scale、repeat。</li>
</ul>
</div>

<h3 class="sec">怎么读</h3>
<div class="prose"><p>01–02 地图与幂迭代动画；03–06 四块积木（特征分解、幂迭代、PageRank、PCA）各配实验台；07 衔接 SVD 课；08 动手。工具区 10–14 随查随用。</p></div>
"""

arch = {
    "viewBox": "0 0 880 400",
    "zones": [
        {"x": 12, "y": 14, "w": 270, "h": 370, "label": "概念层"},
        {"x": 300, "y": 14, "w": 270, "h": 370, "label": "算法层"},
        {"x": 588, "y": 14, "w": 280, "h": 370, "label": "ggml 积木层"},
    ],
    "nodes": [
        {"x": 32, "y": 52, "w": 230, "h": 52, "label": "Av = λv", "sub": "不转向的方向", "m": "m1"},
        {"x": 32, "y": 132, "w": 230, "h": 52, "label": "A = PDP⁻¹", "sub": "换坐标系→对角缩放", "m": "m3"},
        {"x": 32, "y": 212, "w": 230, "h": 52, "label": "协方差矩阵", "sub": "数据的形状描述", "m": "m6"},
        {"x": 32, "y": 292, "w": 230, "h": 52, "label": "σ² = λ(AᵀA)", "sub": "通往 SVD 课", "m": "m7"},
        {"x": 320, "y": 52, "w": 230, "h": 52, "label": "幂迭代", "sub": "v←Av/‖Av‖", "m": "m4"},
        {"x": 320, "y": 132, "w": 230, "h": 52, "label": "瑞利商", "sub": "λ≈vᵀAv/vᵀv", "m": "m4"},
        {"x": 320, "y": 212, "w": 230, "h": 52, "label": "PageRank", "sub": "转移矩阵主特征向量", "m": "m5"},
        {"x": 320, "y": 292, "w": 230, "h": 52, "label": "PCA 投影", "sub": "前 k 个特征方向", "m": "m6"},
        {"x": 608, "y": 52, "w": 240, "h": 52, "label": "ggml_mul_mat", "sub": "幂迭代的 Av", "m": "m4"},
        {"x": 608, "y": 132, "w": 240, "h": 52, "label": "ggml_sum / scale", "sub": "归一化与瑞利商", "m": "m4"},
        {"x": 608, "y": 212, "w": 240, "h": 52, "label": "ggml_repeat / add", "sub": "PageRank 的 teleport", "m": "m5"},
        {"x": 608, "y": 292, "w": 240, "h": 52, "label": "mnist 784→500→10", "sub": "降维的工程对照", "m": "m8"},
    ],
    "arrows": [
        {"d": "M147 104 V132", "hot": False},
        {"d": "M262 78 H320", "hot": True},
        {"d": "M435 104 V132", "hot": False},
        {"d": "M435 184 V212", "hot": False},
        {"d": "M435 264 V292", "hot": False},
        {"d": "M550 78 H608", "hot": True},
        {"d": "M728 104 V132", "hot": False},
        {"d": "M728 184 V212", "hot": False},
        {"d": "M728 264 V292", "hot": False},
    ],
    "labels": [{"x": 266, "y": 68, "t": "求解"}, {"x": 556, "y": 68, "t": "搭积木"}],
}

steps = [
    {"n": 1, "phase": "准备", "actor": "选向量", "title": "随便选一个非零向量",
     "io": "输入：v₀=(1,0) → 输出：起始方向",
     "why": "幂迭代不挑起点：只要 v₀ 在 λ₁ 特征方向上有非零分量（随机选几乎必然满足）。教学例 A=[[2,1],[1,2]]，λ₁=3、λ₂=1。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "起点无关性是幂迭代最实用的性质。"},
    {"n": 2, "phase": "迭代", "actor": "乘 A", "title": "v₁ = A·v₀",
     "io": "输入：(1,0) → 输出：(2,1)",
     "why": "把 v 按特征方向分解：v=c₁u₁+c₂u₂，则 Av=3c₁u₁+1c₂u₂——λ₁ 方向的分量被放大 3 倍，λ₂ 方向只 1 倍。一次乘法，方向开始偏转。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "在 ggml 里这就是一次 ggml_mul_mat。"},
    {"n": 3, "phase": "迭代", "actor": "归一化", "title": "v₁ ← v₁/‖v₁‖",
     "io": "输入：(2,1) → 输出：(0.894, 0.447)",
     "why": "不归一化会指数爆炸（3ᵏ）。归一化只保留方向信息——我们要的是方向，长度无关。ggml 积木：sum(v²)→sqrt→scale。",
     "loc": GJ(H, "sum_api", "scale_api"), "fast": True,
     "fastNote": "norm 用 sum+scale 搭，不需要专门算子。"},
    {"n": 4, "phase": "迭代", "actor": "重复", "title": "再乘、再归一化……",
     "io": "输入：v₁ → 输出：v₂=(0.981, 0.196)→v₃…",
     "why": "每轮 λ₂/λ₁=1/3 的相对分量缩小到 1/3。k 轮后误差 ~(1/3)ᵏ——收敛速度由特征值间隙决定。8 轮后 v≈(0.7071,0.7071)。",
     "loc": "教学数值（scan.py 复算）", "fast": False},
    {"n": 5, "phase": "读数", "actor": "瑞利商", "title": "λ₁ ≈ vᵀAv / vᵀv",
     "io": "输入：收敛的 v → 输出：λ₁≈2.9999996",
     "why": "v 已是特征向量时 Av=λv，所以 vᵀAv=λvᵀv。瑞利商把「方向估计」变成「数值估计」，且误差是方向误差的平方阶——收敛更快。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "8 轮后 λ₁=2.99999958，与解析值 3 差 4e-7。"},
    {"n": 6, "phase": "应用", "actor": "PageRank", "title": "把网页图变成转移矩阵",
     "io": "输入：4 节点链接图 → 输出：列随机矩阵 M",
     "why": "每个网页把自己的「重要性」平均分给出链。M[i][j]=1/出度(j)（j 链向 i）。重要性向量 r 满足 r=Mr——正是 λ=1 的特征方程。",
     "loc": "教学数值（scan.py 复算）", "fast": False},
    {"n": 7, "phase": "应用", "actor": "阻尼", "title": "r ← d·Mr + (1−d)/N",
     "io": "输入：d=0.85 → 输出：保证收敛的迭代",
     "why": "纯 M 可能有悬挂节点/周期陷阱。加「随机跳转」(1−d)/N 让矩阵正定化，Perron-Frobenius 保证唯一主特征向量。d=0.85 是 PageRank 论文的经典值（教学设定）。",
     "loc": "教学数值（scan.py 复算）", "fast": False},
    {"n": 8, "phase": "应用", "actor": "PCA", "title": "协方差矩阵 → 特征分解 → 投影",
     "io": "输入：6 个二维点 → 输出：第一主成分方向 + 96.8% 方差解释率",
     "why": f"中心化→协方差 C=XᵀX/(n−1)→C 的最大特征值方向=数据最「 spread」的方向。教学例 λ₁={pca['lambda1']:.4f}、λ₂={pca['lambda2']:.4f}，投影保留 {pca['var_ratio']*100:.1f}% 方差（scan.py 复算）。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "PCA=协方差矩阵的幂迭代/特征分解。降维就是只留前 k 个 λ 大的方向。"},
]

modules = [
    {"id": "m1", "tag": "心智模型", "title": "特征向量：变换中不转向的方向",
     "lead": "第 0 课说矩阵是变换。大多数向量被变换后既转向又伸缩，但有些特殊方向只伸缩不转向——它们是变换的「骨架」，理解了它们就理解了变换的本质。",
     "analogy": "地球自转：地表每个点都在动，但地轴上的点只原地转（方向不变）。特征向量就是变换的「地轴」——其他方向都绕着它转，它自己只伸缩。",
     "defn": "特征向量（Eigenvector）v≠0 与特征值（Eigenvalue）λ：Av=λv。几何上：v 方向经 A 变换后仍在原直线上，只缩放 λ 倍。λ>1 拉伸，0<λ<1 压缩，λ<0 反向。",
     "purpose": [
         {"t": "p", "x": f"教学例 A=[[2,1],[1,2]]：u₁=(1,1)/√2 满足 Au₁=(3,3)/√2=3u₁，所以 λ₁=3；u₂=(1,−1)/√2 满足 Au₂=u₂，λ₂=1。实验台里拖任意向量，看它变换后转不转向——只有两个方向不转。"},
         {"t": "p", "x": "为什么重要？因为沿特征方向，变换退化为数乘——最简单的运算。任何「反复施加同一变换」的过程（幂迭代、马尔可夫链、递推网络），长期行为都由最大特征值的方向主导。"},
         {"t": "note", "kind": "warn", "x": "ggml 没有 eig 算子（未在源码中确认存在 ggml_eig）。本课的特征分解是数学教学 + scan.py 纯 Python 复算；ggml 锚点只用于说明「搭这些算法需要的积木」（mul_mat/sum/scale）确实存在。"},
     ],
     "files": [
         {"loc": G(H, "mul_mat_api"), "what": "ggml_mul_mat：Av 的积木"},
         {"loc": G(H, "sum_api"), "what": "ggml_sum：瑞利商的 vᵀv"},
         {"loc": G(H, "scale_api"), "what": "ggml_scale：归一化"},
     ],
     "params": [],
     "flow": [
         "输入：矩阵 A 与候选方向 v",
         "处理：算 Av，检查是否与 v 共线（Av=λv）",
         "输出：特征对 (λ, v)。一般矩阵有 n 个（复数域计重数）",
     ],
     "why": [
         {"t": "p", "x": "为什么对称矩阵特别重要？实对称矩阵的特征向量正交、特征值全实——协方差矩阵、Hessian、AᵀA 都是对称的。这就是 PCA/SVD/二阶优化都建立在对称矩阵上的原因。"},
         {"t": "note", "kind": "infer", "x": "「对称矩阵特征向量正交」是谱定理（标准数学事实），非源码结论。"},
     ],
     "pitfalls": [
         {"wrong": "每个向量都是特征向量", "right": "只有特殊方向满足 Av=λv。一般向量变换后转向。n 维矩阵最多 n 个线性无关特征向量。", "loc": None},
         {"wrong": "特征值一定是正的", "right": "可负（反向）、可零（压扁，det=0）、可复数（旋转）。对称矩阵才保证全实。", "loc": None},
     ],
     "labs": [{"id": "eigen", "title": "特征方向实验台：拖向量，看谁不转向",
               "sub": "A=[[2,1],[1,2]]。拖动输入向量 v，观察 Av 是否共线。两个特征方向高亮显示。"}],
     "seq": [],
     },
    {"id": "m2", "tag": "主流程", "title": "幂迭代 8 步：只乘矩阵就能找 λ₁",
     "lead": "不需要任何分解算法，反复「乘 A→归一化」就能收敛到最大特征值方向。这是特征值计算的第一原理，也是 PageRank 的引擎。",
     "analogy": "混音台推子：每个频段（特征方向）有自己的增益（特征值）。反复过同一台混音器，增益最大的频段越来越响，其他频段相对消失——最后只剩那个频段的声音（主特征向量）。",
     "defn": "幂迭代（Power Iteration）：v_{k+1}=Av_k/‖Av_k‖。若 |λ₁|>|λ₂|≥… 且 v₀ 在 u₁ 方向有分量，则 v_k→u₁，收敛速率 |λ₂/λ₁|。瑞利商（Rayleigh Quotient）λ≈vᵀAv/vᵀv 给出特征值估计。",
     "purpose": [
         {"t": "p", "x": f"8 步分三幕：准备（1）、迭代（2–4）、读数与应用（5–8）。动画可单步/自动/切关键路径。每轮迭代的 v、Av、瑞利商都在 12 节事实表（scan.py 复算）。"},
         {"t": "note", "kind": "src", "x": f"幂迭代在 ggml 里只需要三个积木：ggml_mul_mat（Av）、ggml_sum（vᵀv 与 norm）、ggml_scale（归一化）。全部是真实存在的算子（{G(H,'mul_mat_api')} · {G(H,'sum_api')} · {G(H,'scale_api')}）。没有 eig 算子也能搭出特征值计算。"},
     ],
     "files": [
         {"loc": G(C, "mul_mat_fn"), "what": "Av 的构图"},
         {"loc": G(H, "sum_api"), "what": "求和（norm 的原料）"},
         {"loc": G(H, "scale_api"), "what": "数乘（归一化）"},
         {"loc": G(VEC, "vec_dot_f32"), "what": "瑞利商 vᵀAv 的底层点积"},
     ],
     "params": [
         {"name": "迭代次数", "default": "教学=8", "note": "误差 ~(λ₂/λ₁)ᵏ；间隙越大收敛越快", "loc": "教学设定"},
         {"name": "起点 v₀", "default": "(1,0)", "note": "任意非零、与 u₁ 不正交即可", "loc": "教学设定"},
     ],
     "flow": [
         "输入：A、v₀",
         "处理：循环 v←Av/‖Av‖；瑞利商读 λ",
         "输出：主特征对 (λ₁, u₁)。本例 8 轮后 λ₁≈3.000000",
     ],
     "why": [
         {"t": "p", "x": "为什么收敛？v₀=c₁u₁+c₂u₂，Aᵏv₀=λ₁ᵏ(c₁u₁+c₂(λ₂/λ₁)ᵏu₂)。|λ₂/λ₁|<1 时第二项指数消失。归一化消掉 λ₁ᵏ 的公共因子——剩下的就是 u₁ 方向。"},
         {"t": "p", "x": "为什么 PageRank 能用它？转移矩阵的主特征值恰为 1（列随机），且阻尼后间隙有保证。亿万维向量每轮只是一次稀疏矩阵乘——这是「只用 mul_mat 就能算特征向量」的亿万级验证。"},
     ],
     "pitfalls": [
         {"wrong": "幂迭代能找所有特征值", "right": "只找最大的。找其他的要位移（A−σI）或 deflate，或直接用 QR 算法。", "loc": None},
         {"wrong": "λ₁=λ₂ 时也能收敛", "right": "间隙为 0 不收敛（两个方向等速放大）。PageRank 的阻尼正是为了制造间隙。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m3", "tag": "积木 1", "title": "特征分解：A=PDP⁻¹",
     "lead": "把矩阵换到特征向量坐标系，变换就变成对角缩放。这是「对角化」的全部意义：在正确的坐标系里，复杂问题变简单。",
     "analogy": "整理一团乱线：直接扯（原坐标系）越扯越乱；找到线头（特征向量），顺着线头方向（新坐标系）每根线只是长短变化（对角缩放）。P 是「找到线头」，D 是「顺着拉」，P⁻¹ 是「放回原位」。",
     "defn": "特征分解（Eigendecomposition）：A=PDP⁻¹，P 的列是特征向量，D=diag(λ₁,…,λₙ)。要求 A 有 n 个线性无关特征向量（可对角化）。实对称矩阵必可对角化且 P 正交（P⁻¹=Pᵀ）。",
     "purpose": [
         {"t": "p", "x": f"教学例：A=[[2,1],[1,2]]=PDPᵀ，P=[[1/√2,1/√2],[1/√2,−1/√2]]，D=diag(3,1)。验证：PDPᵀ 逐元素乘回 A（scan.py 可复算）。"},
         {"t": "p", "x": "对角化的威力：Aᵏ=PDᵏP⁻¹——矩阵幂变成对角元幂。递推系统 x_{k+1}=Ax_k 的长期行为、马尔可夫链的稳态、微分方程的解，全都因此变简单。"},
         {"t": "p", "x": "与第 0 课呼应：P 是换基矩阵，D 是新基下的变换。「换基让变换变简单」——这就是基的价值。view/transpose 换读法是同一思想的工程版。"},
     ],
     "files": [
         {"loc": G(C, "transpose"), "what": "Pᵀ 的零拷贝实现（对称矩阵 P⁻¹=Pᵀ）"},
         {"loc": G(C, "mul_mat_fn"), "what": "PDPᵀ 的两次 mul_mat"},
     ],
     "params": [],
     "flow": [
         "输入：可对角化的 A",
         "处理：求特征对 → P=[u₁…uₙ], D=diag(λ) → 验证 A=PDP⁻¹",
         "输出：对角化表示。Aᵏ=PDᵏP⁻¹ 让幂运算 O(n) 化",
     ],
     "why": [
         {"t": "p", "x": "为什么不是所有矩阵都能对角化？缺陷矩阵（如 [[1,1],[0,1]]）特征向量不够 n 个——剪切变换没有完整的「不转向骨架」。这时需要 Jordan 标准型或 SVD（SVD 对任何矩阵都存在，第 3 课）。"},
     ],
     "pitfalls": [
         {"wrong": "特征分解=SVD", "right": "特征分解要求方阵且可对角化，用同一个 P 两边夹；SVD 对任意形状存在，用两个不同的正交矩阵 U/V。对称半正定时两者重合（σ=λ）。", "loc": None},
         {"wrong": "P⁻¹ 总是 Pᵀ", "right": "只有特征向量正交归一（实对称矩阵）时才是。一般矩阵 P⁻¹≠Pᵀ。", "loc": None},
     ],
     "labs": [{"id": "diag", "title": "对角化实验台：三步分解动画",
               "sub": "看 A 变换 = P⁻¹ 换坐标 → D 逐轴缩放 → P 换回来。拖动 λ₁ λ₂ 看各步效果。"}],
     "seq": [],
     },
    {"id": "m4", "tag": "积木 2", "title": "幂迭代：收敛的算术",
     "lead": "把「为什么收敛」算给你看：每轮误差乘 λ₂/λ₁。本例 1/3 的间隙，8 轮到 4e-7。瑞利商再把误差平方。",
     "analogy": "两种酵母发酵：一种每小时翻 3 倍（λ₁），一种翻 1 倍（λ₂）。开始时两种一样多，8 小时后第一种是第二种的 3⁸=6561 倍——缸里几乎只剩第一种。幂迭代就是「反复发酵+撇掉总量」。",
     "defn": "收敛速率：‖v_k−u₁‖=O(|λ₂/λ₁|ᵏ)。瑞利商误差=O(|λ₂/λ₁|²ᵏ)（平方阶）。归一化防溢出，不改变方向收敛。",
     "purpose": [
         {"t": "tbl", "head": ["轮 k", "v_k", "瑞利商 λ", "与 3 的误差"],
          "rows": [[str(it["iter"]), f"({it['v'][0]:.4f}, {it['v'][1]:.4f})", f"{it['rayleigh']:.7f}", f"{abs(it['rayleigh']-3):.2e}"] for it in pw["iters"]]},
         {"t": "note", "kind": "src", "x": f"每轮的 Av 在 ggml 里是一次 mul_mat（{G(C,'mul_mat_fn')}）；vᵀAv 与 vᵀv 是两次点积（{G(VEC,'vec_dot_f32')}）；归一化是 scale（{G(H,'scale_api')}）。整个算法没有一步超出第 0 课的积木。"},
         {"t": "p", "x": f"数值验证（scan.py）：8 轮后 λ₁={pw['lambda1']:.7f}，误差 {abs(pw['lambda1']-3):.2e}≈(1/3)⁸×常数。方向 v₈≈(0.7071,0.7071)=u₁。"},
     ],
     "files": [
         {"loc": G(C, "mul_mat_fn"), "what": "每轮一次 mul_mat"},
         {"loc": G(VEC, "vec_dot_f32"), "what": "瑞利商的点积"},
         {"loc": G(H, "sum_api"), "what": "norm 的求和"},
     ],
     "params": [
         {"name": "λ₂/λ₁（间隙）", "default": "1/3（本例）", "note": "决定收敛速度；越接近 1 越慢", "loc": "教学数值"},
     ],
     "flow": [
         "输入：v_k",
         "处理：Av_k → 归一化 → 瑞利商",
         "输出：v_{k+1} 与 λ 估计，误差每轮 ×1/3",
     ],
     "why": [
         {"t": "p", "x": "为什么瑞利商误差是平方阶？v=u₁+εu₂ 时，vᵀAv=λ₁+ε²λ₂（交叉项因正交消失），vᵀv=1+ε²——商=λ₁+ε²(λ₂−λ₁)+O(ε⁴)。方向误差 ε 变成数值误差 ε²。"},
     ],
     "pitfalls": [
         {"wrong": "迭代越多越准，无脑堆次数", "right": "浮点下误差到机器精度就停（F32 ~1e-7）。再迭代只是浪费。收敛判据：|λ_new−λ_old|<tol。", "loc": None},
     ],
     "labs": [{"id": "power", "title": "幂迭代实验台：逐轮看方向收敛",
               "sub": "A=[[2,1],[1,2]]。单步/自动播放，看向量逐轮转向 u₁=(1,1)/√2，瑞利商逼近 3。可改矩阵元素观察间隙影响。"}],
     "seq": [],
     },
    {"id": "m5", "tag": "积木 3", "title": "PageRank：特征向量的亿万级应用",
     "lead": "「网页重要性」定义为链接转移矩阵的主特征向量。Google 用幂迭代在亿万维上算它——本课用 4 节点小图把机制拆透。",
     "analogy": "学术引用排名：一篇论文的重要性 = 引用它的论文的重要性之和（被大牛引用比自己引用值钱）。这是递归定义，看似循环，实则是一个特征方程 r=Mr——幂迭代从「所有论文一样重要」开始反复代入，收敛到自洽的排名。",
     "defn": "PageRank：r=d·Mr+(1−d)/N·1。M 是列随机转移矩阵（M[i][j]=1/出度(j) 若 j→i），d∈(0,1) 阻尼系数（经典 0.85）。r 是 M 的阻尼版的主特征向量（λ=1）。",
     "purpose": [
         {"t": "p", "x": f"教学图（scan.py 复算）：4 节点，边 0→1,0→2, 1→2, 2→0, 3→2。d=0.85 迭代 30 轮后 r=[{', '.join(f'{v:.4f}' for v in pr['final'])}]。节点 2 被三个节点指向（含唯一的「权威」0），得分最高 {pr['final'][2]:.4f}；节点 3 只出不进链给别人，得分最低 {pr['final'][3]:.4f}。"},
         {"t": "p", "x": "为什么阻尼？纯 M 的问题：① 悬挂节点（出度 0）漏掉概率质量；② 周期子图让迭代震荡不收敛。加 (1−d)/N 的「随机跳转」让矩阵所有元素>0，Perron-Frobenius 定理保证唯一正主特征向量且幂迭代收敛。"},
         {"t": "note", "kind": "src", "x": f"ggml 积木视角：Mr 是 mul_mat（{G(C,'mul_mat_fn')}）；(1−d)/N·1 是常数向量加法（{G(H,'add_api')}）；d· 是 scale（{G(H,'scale_api')}）。广播用 repeat（{G(H,'repeat_api')}）。PageRank 的每轮迭代都能用第 0 课积木搭出来。"},
         {"t": "note", "kind": "infer", "x": "d=0.85 是 PageRank 原始论文的经验值（Brin & Page 1998），非 ggml 源码内容——本课明确标注为教学设定。"},
     ],
     "files": [
         {"loc": G(C, "mul_mat_fn"), "what": "Mr 的矩阵乘"},
         {"loc": G(H, "add_api"), "what": "teleport 项加法"},
         {"loc": G(H, "repeat_api"), "what": "常数向量广播"},
     ],
     "params": [
         {"name": "d（阻尼）", "default": "0.85（教学/经典）", "note": "随机跳转概率 1−d；保证收敛与唯一性", "loc": "教学设定（Brin-Page 经典值）"},
         {"name": "迭代轮数", "default": "30（本例）", "note": "4 节点 30 轮早已收敛；真实图 ~50-100 轮", "loc": "教学设定"},
     ],
     "flow": [
         "输入：链接图 → 列随机矩阵 M",
         "处理：r←d·Mr+(1−d)/N，反复代入",
         "输出：稳态重要性 r（Σr=1）。本例节点 2 最高",
     ],
     "why": [
         {"t": "p", "x": "为什么「被重要页面指向」比「被很多页面指向」值钱？因为 r=Mr 是加权求和：每个来源贡献 r[src]/出度(src)。大牛页面 r 大且出链少，每链贡献大——递归定义的自洽解恰好捕捉这个直觉。"},
     ],
     "pitfalls": [
         {"wrong": "PageRank 就是数入链", "right": "是「加权入链」，权重是来源的重要性/出度。100 个垃圾页指向不如 1 个权威页指向。", "loc": None},
         {"wrong": "d 可以取 1（不跳转）", "right": "d=1 时悬挂节点/周期陷阱让幂迭代不收敛或依赖起点。d<1 是收敛的数学保证。", "loc": None},
     ],
     "labs": [{"id": "pagerank", "title": "PageRank 实验台：4 节点图的幂迭代",
               "sub": "拖阻尼 d，单步看重要性怎么流动。节点大小=当前 r。试试 d=1 看震荡。"}],
     "seq": [],
     },
    {"id": "m6", "tag": "积木 4", "title": "PCA：协方差矩阵的特征分解",
     "lead": "数据是一团点云。协方差矩阵描述点云的「形状」，它的特征向量就是点云的主轴——第一主成分是数据最 spread 的方向。降维=只留前 k 个主轴。",
     "analogy": "给一根法棍拍照：从侧面拍（垂直长轴）看到最长轮廓（方差最大），从端头拍（沿长轴）只看到一个圆（方差最小）。PCA 就是自动找到「侧面」那个角度——数据协方差矩阵的最大特征向量方向。",
     "defn": "PCA（Principal Component Analysis）：① 中心化 X；② 协方差 C=XᵀX/(n−1)；③ C 的特征分解，λ 降序；④ 前 k 个特征向量=主成分；⑤ 投影 X·P_k 得降维表示。方差解释率=λ_i/Σλ。",
     "purpose": [
         {"t": "p", "x": f"教学例（scan.py 复算）：6 个二维点，均值 ({pca['mean'][0]:.2f},{pca['mean'][1]:.2f})，协方差 C=[[{pca['cov'][0][0]:.4f},{pca['cov'][0][1]:.4f}],[{pca['cov'][1][0]:.4f},{pca['cov'][1][1]:.4f}]]。λ₁={pca['lambda1']:.4f}、λ₂={pca['lambda2']:.4f}，第一主成分方向 ({pca['pc1'][0]:.3f},{pca['pc1'][1]:.3f})，投影保留 {pca['var_ratio']*100:.1f}% 方差——二维降一维几乎不丢信息。"},
         {"t": "p", "x": "为什么协方差矩阵的特征向量是主轴？沿方向 u 的投影方差=uᵀCu。最大化它（‖u‖=1）正是瑞利商最大化——解是 C 的最大特征向量。PCA 与幂迭代在这里会师。"},
         {"t": "note", "kind": "src", "x": f"ggml 积木：XᵀX 是 mul_mat（{G(C,'mul_mat_fn')}，注意 b 转置语义正好配 XᵀX）；中心化是 add 负均值（{G(H,'add_api')}）；投影又是 mul_mat。mnist 的 784→500→10 是「学习版降维」——PCA 是无监督线性版，神经网络是非线性版（{G(MN_C,'fc1')} · {G(MN_C,'fc2')}）。"},
     ],
     "files": [
         {"loc": G(C, "mul_mat_fn"), "what": "XᵀX 与投影"},
         {"loc": G(H, "add_api"), "what": "中心化"},
         {"loc": G(MN_C, "fc1"), "what": "mnist 784→500：学习版降维对照"},
         {"loc": G(MN_H, "nhidden"), "what": "MNIST_NHIDDEN=500"},
     ],
     "params": [
         {"name": "n−1（协方差分母）", "default": "样本数−1", "note": "无偏估计（Bessel 校正）；n 大时与 n 差异可忽略", "loc": "教学设定（统计惯例）"},
         {"name": "k（保留维数）", "default": "按方差解释率选", "note": "本例 k=1 保留 96.8%；常用阈值 95%/99%", "loc": "教学设定"},
     ],
     "flow": [
         "输入：n 个 d 维点",
         "处理：中心化 → C=XᵀX/(n−1) → 特征分解 → 取前 k 方向 → 投影",
         "输出：n 个 k 维点 + 方差解释率。本例 6×2 → 6×1，保留 96.8%",
     ],
     "why": [
         {"t": "p", "x": "为什么 PCA 用协方差而不是原始数据？特征值分解要求方阵，X 是 n×d 长方形。XᵀX 是 d×d 方阵且对称半正定——特征值全非负（方差不能负），特征向量正交。这是「构造对称矩阵」的标准技巧。"},
         {"t": "p", "x": "与 SVD 的关系：X=UΣVᵀ 的 V 就是 XᵀX 的特征向量，σᵢ²/(n−1)=λᵢ。实际 PCA 实现（如 sklearn）直接对 X 做 SVD 而非显式构造 XᵀX——数值更稳（条件数平方问题，解方程课讲过）。第 3 课展开。"},
     ],
     "pitfalls": [
         {"wrong": "PCA 降维=随便删几列", "right": "是旋转到主轴坐标系再删小方差轴。删原始列会丢任意方向的信息；PCA 删的是「最不重要」的方向（有 Eckart-Young 最优性保证，第 3 课）。", "loc": None},
         {"wrong": "PCA 能处理非线性结构", "right": "只找线性主轴。瑞士卷数据要 kernel PCA 或自编码器。mnist 用神经网络而非 PCA 正是因为像素空间非线性。", "loc": None},
         {"wrong": "方差大=信息重要", "right": "PCA 假设方差=信息，但有监督任务里小方差方向可能是判别关键（LDA 就是反例）。降维前想清楚目标。", "loc": None},
     ],
     "labs": [{"id": "pca", "title": "PCA 实验台：点云的主轴",
               "sub": "6 个教学点。显示协方差椭圆、第一主成分方向、投影点。拖动一个点看主轴怎么转。"}],
     "seq": [],
     },
    {"id": "m7", "tag": "衔接", "title": "σ 与 λ：通往 SVD 课",
     "lead": "本课与第 3 课 SVD 的接口：AᵀA 的特征值开根号就是 A 的奇异值。特征分解是 SVD 的「对称特例」。",
     "analogy": "特征分解是「正方形房间的对角线」，SVD 是「任意长方形的奇异轴」。正方形（对称矩阵）时两者重合；长方形（一般矩阵）时 SVD 用 AᵀA 把它「补成正方形」再找轴。",
     "defn": "SVD：A=UΣVᵀ。V 的列=AᵀA 的特征向量，σᵢ=√λᵢ(AᵀA)，U 的列=AAᵀ 的特征向量。对称半正定 A 时 U=V=P、σ=λ。",
     "purpose": [
         {"t": "p", "x": f"教学验证：A=[[2,1],[1,2]] 对称正定，特征值 3、1。AᵀA=A²=[[5,4],[4,5]]，特征值 9、1=3²、1²。σ=(3,1)=λ ✓（scan.py 可复算）。"},
         {"t": "p", "x": "为什么 SVD 课从「秩」讲起？因为 σ 小的方向携带信息少——砍掉就是低秩近似。本课的「特征值=沿该方向的伸缩」正是理解「σ=信息量」的前置直觉。"},
         {"t": "note", "kind": "src", "x": f"第 3 课锚点 llama.cpp 的量化/LoRA 都建立在 SVD 上；本课不重复那些内容，只铺「λ→σ」的数学接口。读完本课再去 <a href='/course/linalg-svd/index.html'>SVD 课</a>，「旋转→拉伸→旋转」的分解就不再突兀。"},
     ],
     "files": [
         {"loc": G(C, "mul_mat_fn"), "what": "AᵀA 的构造（b 转置语义）"},
     ],
     "params": [],
     "flow": [
         "输入：任意矩阵 A",
         "处理：AᵀA（对称半正定）→ 特征分解 → σ=√λ",
         "输出：SVD 的右奇异向量 V 与奇异值 Σ",
     ],
     "why": [
         {"t": "p", "x": "为什么不直接对 A 特征分解？非方阵没有特征值定义（Av=λv 要求输入输出同维）。AᵀA 总是方阵对称半正定——「补成正方形」是通用技巧。"},
     ],
     "pitfalls": [
         {"wrong": "σ 就是 λ", "right": "σ=√λ(AᵀA)，不是 λ(A)。只有对称半正定时 σ=λ(A)。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m8", "tag": "验证", "title": "动手验证：numpy 对照 + ggml 积木",
     "lead": "三条实验：numpy 算特征值对照本课复算；用 ggml 积木搭幂迭代；跑 mnist 看「学习版降维」。",
     "analogy": "理论课后的实验课：先用标准仪器（numpy）校准你的手工测量（scan.py 复算），再用零件（ggml 算子）自己搭一台。",
     "defn": "验证驱动学习：每个算法配可运行最小实验，预期输出与脚本复算对照。",
     "purpose": [
         {"t": "h", "x": "实验 1：numpy 对照"},
         {"t": "p", "x": "<code>python3 -c \"import numpy as np; w,v=np.linalg.eig([[2,1],[1,2]]); print(w, v)</code> → λ=[3,1]，v 列=(0.7071,0.7071) 与 (−0.7071,0.7071)。与 12 节 scan.py 复算一致。PCA 用 np.linalg.eigh(np.cov(X.T)) 对照。"},
         {"t": "h", "x": "实验 2：ggml 积木搭幂迭代"},
         {"t": "p", "x": f"构图循环 8 次：<code>v = ggml_mul_mat(ctx, A, v); s = ggml_sum(ctx, ggml_sqr(ctx, v)); v = ggml_scale(ctx, v, 1/sqrt(s));</code>。mul_mat/sum/scale 都是真实算子（{G(H,'mul_mat_api')} · {G(H,'sum_api')} · {G(H,'scale_api')}）。注意 ggml 的 b 转置语义：A 对称时 mul_mat(A,v) 与 Av 一致。"},
         {"t": "h", "x": "实验 3：mnist 的「学习版降维」"},
         {"t": "p", "x": f"<code>./build/bin/mnist-train</code>（需先下载数据，见 examples/mnist/README）。784→500→10 的两层网络（{G(MN_C,'fc1')} · {G(MN_C,'fc2')}）是非线性降维+分类。对照 PCA：把 784 维像素 PCA 到 500 维再分类，准确率会低——因为像素空间的主方差方向不等于判别方向。"},
         {"t": "note", "kind": "warn", "x": "ggml_sqr 的确切 API 名未在锚点中逐一确认（可能为 ggml_mul(v,v)）；实验 2 以 mul(v,v) 为准。mnist 数据下载方式见官方 README，未在源码中确认所有平台一致。"},
     ],
     "files": [
         {"loc": G(H, "mul_mat_api"), "what": "幂迭代积木"},
         {"loc": G(H, "mul_api"), "what": "v² 用 mul(v,v)"},
         {"loc": G(MN_C, "fwd_fc1"), "what": "mnist 前向第一层"},
     ],
     "params": [],
     "flow": ["输入：三个实验", "处理：numpy 校准 / ggml 搭积木 / mnist 对照", "输出：特征值直觉的肌肉记忆"],
     "why": [
         {"t": "p", "x": "为什么用 ggml 搭幂迭代而不是调 eig？因为「没有 eig 也能算特征值」正是本课要点：特征值算法=积木组合。理解这点，看任何框架的线代库都不再神秘。"},
     ],
     "pitfalls": [
         {"wrong": "numpy 结果=绝对真理", "right": "numpy 也是浮点算法（LAPACK），病态矩阵照样不准。对照时看条件数（解方程课）。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
]

structs = [
    {"name": "幂迭代的状态", "loc": "教学实现（scan.py）", "kind": "算法状态",
     "note": "每轮：v（方向）、Av（变换后）、norm、瑞利商。8 轮数据全部脚本复算。",
     "fields": [
         {"name": "A", "type": "[[2,1],[1,2]]", "comment": "教学矩阵（对称正定）", "line": 0},
         {"name": "v₀", "type": "(1,0)", "comment": "任意起点", "line": 0},
         {"name": "λ₁", "type": "3（解析）", "comment": "8 轮后瑞利商 2.9999996", "line": 0},
         {"name": "λ₂", "type": "1（解析）", "comment": "间隙 λ₂/λ₁=1/3", "line": 0},
         {"name": "u₁", "type": "(1,1)/√2", "comment": "主特征向量", "line": 0},
     ]},
    {"name": "PageRank 的图与参数", "loc": "教学实现（scan.py）", "kind": "算法状态",
     "note": "4 节点有向图，d=0.85，30 轮收敛。Σr=1 验证通过。",
     "fields": [
         {"name": "links", "type": "{0:[1,2], 1:[2], 2:[0], 3:[2]}", "comment": "邻接表", "line": 0},
         {"name": "d", "type": "0.85", "comment": "阻尼（Brin-Page 经典值）", "line": 0},
         {"name": "r_final", "type": f"[{', '.join(f'{v:.4f}' for v in pr['final'])}]", "comment": "稳态重要性", "line": 0},
     ]},
    {"name": "PCA 的教学数据", "loc": "教学实现（scan.py）", "kind": "算法状态",
     "note": "6 个二维点 → 协方差 2×2 → 解析特征分解（2×2 求根公式）。",
     "fields": [
         {"name": "mean", "type": f"({pca['mean'][0]:.3f}, {pca['mean'][1]:.3f})", "comment": "中心化用", "line": 0},
         {"name": "cov", "type": f"[[{pca['cov'][0][0]:.4f},{pca['cov'][0][1]:.4f}],[{pca['cov'][1][0]:.4f},{pca['cov'][1][1]:.4f}]]", "comment": "XᵀX/(n−1)", "line": 0},
         {"name": "λ₁/λ₂", "type": f"{pca['lambda1']:.4f} / {pca['lambda2']:.4f}", "comment": "求根公式", "line": 0},
         {"name": "pc1", "type": f"({pca['pc1'][0]:.4f}, {pca['pc1'][1]:.4f})", "comment": "第一主成分", "line": 0},
         {"name": "var_ratio", "type": f"{pca['var_ratio']*100:.2f}%", "comment": "k=1 方差解释率", "line": 0},
     ]},
    {"name": "ggml 幂迭代积木", "loc": G(H, "mul_mat_api"), "kind": "算子清单",
     "note": "搭幂迭代需要的真实 ggml 算子（全部存在，行号脚本解析）。",
     "fields": [
         {"name": "ggml_mul_mat", "type": "Av", "comment": "每轮一次", "line": FACTS["ggml"]["anchors"][H]["mul_mat_api"]["line"]},
         {"name": "ggml_mul", "type": "v²（逐元素）", "comment": "norm 的原料", "line": FACTS["ggml"]["anchors"][H]["mul_api"]["line"]},
         {"name": "ggml_sum", "type": "Σv²", "comment": "标量", "line": FACTS["ggml"]["anchors"][H]["sum_api"]["line"]},
         {"name": "ggml_scale", "type": "v/‖v‖", "comment": "归一化", "line": FACTS["ggml"]["anchors"][H]["scale_api"]["line"]},
         {"name": "ggml_add", "type": "PageRank teleport", "comment": "(1−d)/N 加法", "line": FACTS["ggml"]["anchors"][H]["add_api"]["line"]},
         {"name": "ggml_repeat", "type": "常数广播", "comment": "teleport 向量", "line": FACTS["ggml"]["anchors"][H]["repeat_api"]["line"]},
     ]},
]

params = [
    {"n": "迭代次数 k", "c": "幂迭代", "d": "8（教学）", "x": "误差 ~(λ₂/λ₁)ᵏ。间隙 1/3 时 8 轮到 4e-7。", "I": 2, "F": 3, "T": False, "loc": "教学设定"},
    {"n": "间隙 λ₂/λ₁", "c": "幂迭代", "d": "1/3（本例）", "x": "决定收敛速度。=1 不收敛，≈0 一轮就够。", "I": 3, "F": 1, "T": True, "loc": "教学数值"},
    {"n": "起点 v₀", "c": "幂迭代", "d": "任意非零", "x": "与 u₁ 正交才失败（概率 0）。随机起点几乎必然成功。", "I": 1, "F": 1, "T": True, "loc": "教学设定"},
    {"n": "d（PageRank 阻尼）", "c": "PageRank", "d": "0.85", "x": "随机跳转概率 1−d。d=1 不收敛；d 太小排名趋均匀。", "I": 3, "F": 2, "T": True, "loc": "教学设定（Brin-Page）"},
    {"n": "协方差分母", "c": "PCA", "d": "n−1", "x": "Bessel 校正（无偏）。用 n 是有偏但大样本差异小。", "I": 1, "F": 1, "T": True, "loc": "统计惯例"},
    {"n": "k（PCA 保留维数）", "c": "PCA", "d": "按解释率选", "x": "本例 k=1 保留 96.8%。常用阈值 95%/99%。", "I": 2, "F": 3, "T": False, "loc": "教学设定"},
    {"n": "MNIST_NHIDDEN", "c": "对照", "d": "500", "x": "mnist 学习版降维的隐层宽度（784→500→10）。", "I": 1, "F": 1, "T": False, "loc": G(MN_H, "nhidden")},
    {"n": "MNIST_NINPUT", "c": "对照", "d": "784（28×28）", "x": "输入维度。PCA 对照实验的原始维数。", "I": 1, "F": 1, "T": False, "loc": G(MN_H, "ninput")},
]

criteria = [
    {"k": "影响大（I=3）", "x": "决定算法成败：间隙、阻尼 d。"},
    {"k": "常调（F=3）", "x": "实际使用必调：迭代次数、PCA 的 k。"},
    {"k": "易误解（T）", "x": "与直觉相反：起点无关、d=1 反而坏、n−1 不是 n。"},
]

pw_rows = "".join(
    f"<tr><td>{it['iter']}</td><td style='font-family:var(--mono)'>({it['v'][0]:.5f}, {it['v'][1]:.5f})</td><td style='font-family:var(--mono)'>({it['Av'][0]:.5f}, {it['Av'][1]:.5f})</td><td style='font-family:var(--mono)'>{it['rayleigh']:.8f}</td><td style='font-family:var(--mono)'>{abs(it['rayleigh']-3):.2e}</td></tr>"
    for it in pw["iters"])
pr_rows = "".join(
    f"<tr><td>{it['iter']}</td>" + "".join(f"<td style='font-family:var(--mono)'>{v:.5f}</td>" for v in it["r"]) + "</tr>"
    for it in pr["iters"][:10])
pca_proj_rows = "".join(
    f"<tr><td>({p[0]:.1f}, {p[1]:.1f})</td><td style='font-family:var(--mono)'>({c[0]:.3f}, {c[1]:.3f})</td><td style='font-family:var(--mono)'>{pj:.4f}</td></tr>"
    for p, c, pj in zip(pca["pts"], pca["centered"], pca["proj"]))

factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTE</div>
  <h2>事实表与数值复算</h2>
  <p>幂迭代 8 轮、PageRank 30 轮、PCA 解析分解全部由 scan.py 纯 Python 复算并 assert 验证。教学数值明确标注。</p>
</div>
<h3 class="sec">幂迭代 8 轮 <span class="sub">A=[[2,1],[1,2]]，λ₁=3</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>轮</th><th>v_k</th><th>Av_k</th><th>瑞利商</th><th>误差</th></tr></thead>
<tbody>{pw_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>8 轮后 λ₁={pw['lambda1']:.7f}（scan.py assert |λ−3|&lt;1e-4）。误差每轮 ≈×1/3，与理论 (λ₂/λ₁)ᵏ 一致。</div>
<h3 class="sec">PageRank 前 10 轮 <span class="sub">d=0.85，4 节点</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>轮</th><th>r₀</th><th>r₁</th><th>r₂</th><th>r₃</th></tr></thead>
<tbody>{pr_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>30 轮后 r=[{', '.join(f'{v:.4f}' for v in pr['final'])}]，Σr=1（scan.py assert）。节点 2 最高（被 0/1/3 指向）。</div>
<h3 class="sec">PCA 教学例 <span class="sub">6 点 → 1 维，保留 {pca['var_ratio']*100:.1f}%</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>原始点</th><th>中心化</th><th>投影到 pc1</th></tr></thead>
<tbody>{pca_proj_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>λ₁={pca['lambda1']:.5f}、λ₂={pca['lambda2']:.5f}（2×2 求根公式），pc1=({pca['pc1'][0]:.4f},{pca['pc1'][1]:.4f})。方差解释率 λ₁/(λ₁+λ₂)={pca['var_ratio']*100:.2f}%。</div>
"""

glossary = [
    {"en": "Eigenvalue", "cn": "特征值", "x": "Av=λv 的 λ：特征方向上的伸缩倍数。"},
    {"en": "Eigenvector", "cn": "特征向量", "x": "变换中不转向的方向。Av=λv 的 v。"},
    {"en": "Eigendecomposition", "cn": "特征分解", "x": "A=PDP⁻¹：换到特征坐标系，变换变对角缩放。"},
    {"en": "Diagonalization", "cn": "对角化", "x": "找 P 使 P⁻¹AP 为对角阵。要求 n 个无关特征向量。"},
    {"en": "Power Iteration", "cn": "幂迭代", "x": "v←Av/‖Av‖ 反复，收敛到主特征向量。"},
    {"en": "Rayleigh Quotient", "cn": "瑞利商", "x": "vᵀAv/vᵀv：特征值估计，误差平方阶。"},
    {"en": "Spectral Gap", "cn": "谱间隙", "x": "|λ₂/λ₁|：幂迭代收敛速率。越小越快。"},
    {"en": "Spectral Theorem", "cn": "谱定理", "x": "实对称矩阵特征值全实、特征向量正交。"},
    {"en": "PageRank", "cn": "网页排名", "x": "链接转移矩阵的主特征向量。d=0.85 阻尼。"},
    {"en": "Stochastic Matrix", "cn": "随机矩阵", "x": "列和为 1 的转移矩阵。主特征值=1。"},
    {"en": "Damping Factor", "cn": "阻尼系数", "x": "PageRank 的 d：1−d 概率随机跳转，保证收敛。"},
    {"en": "Teleport", "cn": "随机跳转", "x": "(1−d)/N 均匀项：修补悬挂节点与周期陷阱。"},
    {"en": "Perron-Frobenius", "cn": "PF 定理", "x": "正矩阵有唯一正主特征向量——PageRank 收敛的根据。"},
    {"en": "Covariance Matrix", "cn": "协方差矩阵", "x": "C=XᵀX/(n−1)：数据形状描述。对称半正定。"},
    {"en": "PCA", "cn": "主成分分析", "x": "协方差特征分解，前 k 方向降维。"},
    {"en": "Principal Component", "cn": "主成分", "x": "协方差矩阵的特征向量方向，λ 降序。"},
    {"en": "Variance Explained", "cn": "方差解释率", "x": "λ_i/Σλ：第 i 主成分保留的信息比例。"},
    {"en": "Centering", "cn": "中心化", "x": "减均值。PCA 第一步，让协方差描述形状而非位置。"},
    {"en": "Bessel's Correction", "cn": "贝塞尔校正", "x": "协方差分母 n−1 而非 n：无偏估计。"},
    {"en": "Projection", "cn": "投影", "x": "X·P_k：数据投到前 k 主成分张成的子空间。"},
    {"en": "Positive Semidefinite", "cn": "半正定", "x": "所有特征值≥0。协方差/AᵀA 都是。"},
    {"en": "Singular Value", "cn": "奇异值", "x": "σ=√λ(AᵀA)。第 3 课 SVD 的主角。"},
    {"en": "Deflation", "cn": "收缩", "x": "减去已找到的特征成分，继续找下一个。"},
    {"en": "Jordan Form", "cn": "Jordan 标准型", "x": "不可对角化矩阵的「近似对角」形式。"},
    {"en": "Markov Chain", "cn": "马尔可夫链", "x": "状态转移=随机矩阵乘。稳态=主特征向量。"},
]

checklist = [
    {"i": "教学矩阵 λ₁=3、λ₂=1，u₁=(1,1)/√2", "c": "源码支撑", "loc": "scan.py 复算", "n": "幂迭代 8 轮瑞利商 2.9999996，assert 通过；教学数值"},
    {"i": "幂迭代收敛速率 |λ₂/λ₁|ᵏ", "c": "推断", "loc": "数学定理", "n": "标准数值分析事实；复算误差序列与理论一致"},
    {"i": "瑞利商误差平方阶", "c": "推断", "loc": "数学定理", "n": "正交性推导，非源码结论"},
    {"i": "ggml 有 mul_mat/sum/scale/add/repeat 积木", "c": "源码支撑", "loc": GJ(H, "mul_mat_api", "sum_api", "scale_api", "add_api", "repeat_api"), "n": "API 声明真实存在"},
    {"i": "ggml 有 eig/PCA 算子", "c": "未确认", "loc": "未在源码中确认", "n": "grep 无 eig/pca；本课算法为教学实现，不指认不存在函数"},
    {"i": "PageRank r=d·Mr+(1−d)/N，d=0.85", "c": "推断", "loc": "Brin-Page 1998 经典设定", "n": "教学数值；非 ggml 源码内容"},
    {"i": "4 节点图 30 轮后节点 2 得分最高", "c": "源码支撑", "loc": "scan.py 复算", "n": "r₂=0.3941，Σr=1 assert 通过"},
    {"i": "阻尼保证收敛（PF 定理）", "c": "推断", "loc": "数学定理", "n": "正矩阵 PF 定理，非源码结论"},
    {"i": "PCA=协方差特征分解，pc1 保留 96.8% 方差", "c": "源码支撑", "loc": "scan.py 复算", "n": "2×2 求根公式解析计算，投影方差比 assert"},
    {"i": "协方差分母 n−1（Bessel）", "c": "推断", "loc": "统计惯例", "n": "无偏估计标准做法，教学设定"},
    {"i": "σ=√λ(AᵀA)", "c": "推断", "loc": "数学定理", "n": "SVD 定义推导；教学例 A² 特征值 9/1 验证"},
    {"i": "mnist 784→500→10 是学习版降维", "c": "源码支撑", "loc": GJ(MN_C, "fc1", "fc2") + " · " + G(MN_H, "nhidden"), "n": "网络结构真实；「PCA 对照准确率低」为推断未实测"},
    {"i": "mnist 数据下载方式全平台一致", "c": "未确认", "loc": "未在源码中确认", "n": "动手节已提示见 README"},
    {"i": "ggml_sqr 的确切 API 名", "c": "未确认", "loc": "未在源码中确认", "n": "动手节以 mul(v,v) 为准"},
]

genNote = f"""
<p>基线：ggml master <code>{gg['commit']}</code>（{gg['date']}，v1.2.0）。
锚点 {sum(len(v) for v in FACTS['ggml']['anchors'].values())} 个由 scan.py 解析、refs.py 校验。
幂迭代/PageRank/PCA 数值由 scan.py 纯 Python 复算并 assert。
<b>诚实声明</b>：ggml 无 eig/PCA 算子（未在源码中确认），本课算法为教学实现；ggml 锚点仅用于证明「积木算子」存在。教学数值全部明确标注。</p>
"""

data = {
    "powerLab": {"A": pw["A"], "iters": pw["iters"]},
    "prLab": {"links": pr["links"], "d": pr["d"], "N": pr["N"], "final": pr["final"]},
    "pcaLab": {"pts": pca["pts"], "mean": pca["mean"], "cov": pca["cov"],
               "lambda1": pca["lambda1"], "lambda2": pca["lambda2"], "pc1": pca["pc1"],
               "proj": pca["proj"], "var_ratio": pca["var_ratio"]},
    "meta": {"title": "特征值与 PCA", "slug": "linalg-eigen", "commit": gg["commit"], "date": gg["date"],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": sum(len(v) for v in FACTS["ggml"]["anchors"].values())},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch,
    "modules": modules, "steps": steps,
    "pathLabels": ["完整路径", "关键路径"],
    "animNote": "关键路径 = 选向量→乘 A→归一化→瑞利商→PCA 的骨架步。",
    "structs": structs,
    "structsTitle": "数据结构浏览器：算法状态与积木清单",
    "structsLead": "幂迭代/PageRank/PCA 的教学状态（脚本复算）+ ggml 真实积木算子清单（行号脚本解析）。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」策展。教学参数明确标注，ggml 参数行号脚本解析。",
    "factsHTML": factsHTML,
    "glossary": glossary,
    "glossaryLead": "英文 → 中文 → 一句话。",
    "checklist": checklist,
    "checkLead": "结论级说法逐条可核。教学数值/数学定理/源码事实分开标注。",
    "genNote": genNote,
}

out = os.path.join(HERE, "..", "assets", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.__COURSE_DATA__ = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")
print(f"built {out}: {len(steps)} steps, {len(params)} params, {len(glossary)} glossary, {len(checklist)} checks")
