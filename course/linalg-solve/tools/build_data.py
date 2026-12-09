#!/usr/bin/env python3
"""解方程课 · 高斯消元与三角求解：装配 data.js。
行号来自 scan.py 的 facts.json，经 refs.py 校验；消元/前代数值由 scan.py 纯 Python 复算。"""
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
IMPL = "src/ggml-impl.h"
TEST = "tests/test-backend-ops.cpp"
OPT = "src/ggml-opt.cpp"

gg = REPO("ggml")
num = FACTS["numeric"]
sys3 = num["system"]
tri = num["tri"]

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：解方程=逆变换", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：消元→回代 8 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "高斯消元：保持解不变", "group": "四块积木"},
    {"id": "m4", "idx": "04", "nav": "三角求解：ggml 的真实算子", "group": None},
    {"id": "m5", "idx": "05", "nav": "主元与条件数：数值生死线", "group": None},
    {"id": "m6", "idx": "06", "nav": "逆矩阵：为什么工程上不求逆", "group": None},
    {"id": "m7", "idx": "07", "nav": "训练=解巨大的方程组", "group": "落地"},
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
    大模型线性代数 · 第 0.5 课 · ggml {gg['commit']}（v1.2.0）
  </div>
  <h2>解方程与消元：<br>Ax=b 是把变换倒回去</h2>
  <p>接<a href="/course/linalg-foundations/index.html">第 0 课</a>：矩阵是变换，那 <b>Ax=b 就是「已知变换后的位置 x 的像 b，找回 x」</b>。
  面向「会 C 和 Linux 命令行，但没接触过<b>高斯消元、主元、回代、条件数、LU 分解</b>」的读者。
  本课把消元拆到能在纸上复算，再落到 ggml 真实存在的 <code>ggml_solve_tri</code> 算子——它的 CPU 内核就是教科书的前代法，逐行对得上。
  最后回答一个大问题：<b>训练神经网络和解方程组是什么关系？</b></p>
</div>

<h3 class="sec">全景架构图 <span class="sub">每个节点可点击</span></h3>
__ARCH__

<h3 class="sec">三十秒版本</h3>
<div class="prose">
<ul>
<li><b>Ax=b 三种读法</b>：代数上是 n 个方程；几何上是「逆变换找回原像」；列视角上是「用 A 的列向量配出 b」——配得出=有解，配法唯一=满秩。</li>
<li><b>消元只做三件事</b>：换行、行乘非零数、行加倍数。三件事都不改变解集——这是整个算法的合法性根基。</li>
<li><b>消元把 A 变上三角，回代从最后一行往上解</b>。ggml_solve_tri 干的就是「三角」这半截：源码内核 <code>X[i]=(B[i]−ΣA[i][t]X[t])/A[i][i]</code>，与教科书一字不差（{G(OPS,'tri_subst')}）。</li>
<li><b>主元不能为 0</b>：ggml 用 assert 兜底（{G(OPS,'tri_zero_assert')}）。主元接近 0 更危险——条件数大，误差被放大。Hilbert 3×3 的条件数 ≈ {round(num['hilbert']['cond_inf'])}（脚本复算）。</li>
<li><b>工程上不求逆矩阵</b>：解 Ax=b 用消元 O(n³)，求逆再乘也是 O(n³) 但数值更差。ggml 干脆没有通用求逆/解方程算子（未在源码中确认），只有三角求解——因为深度学习里几乎只需要它。</li>
</ul>
</div>

<h3 class="sec">怎么读</h3>
<div class="prose"><p>01–02 地图与主流程动画；03–06 四块积木（消元、三角求解、主元/条件数、逆矩阵），每块配实验台；07–08 联系训练与动手验证。工具区 10–14 随查随用。行号全部脚本解析、构建期校验。</p></div>
"""

arch = {
    "viewBox": "0 0 880 400",
    "zones": [
        {"x": 12, "y": 14, "w": 270, "h": 370, "label": "问题层"},
        {"x": 300, "y": 14, "w": 270, "h": 370, "label": "算法层"},
        {"x": 588, "y": 14, "w": 280, "h": 370, "label": "ggml 实现层"},
    ],
    "nodes": [
        {"x": 32, "y": 52, "w": 230, "h": 52, "label": "Ax = b", "sub": "n 方程 n 未知数", "m": "m1"},
        {"x": 32, "y": 132, "w": 230, "h": 52, "label": "列视角：配出 b", "sub": "有解 ⇔ b 在列空间", "m": "m1"},
        {"x": 32, "y": 212, "w": 230, "h": 52, "label": "det≠0 ⇔ 唯一解", "sub": "第 0 课的压面机", "m": "m5"},
        {"x": 32, "y": 292, "w": 230, "h": 52, "label": "训练 ≈ 解方程", "sub": "梯度=0 的方程组", "m": "m7"},
        {"x": 320, "y": 52, "w": 230, "h": 52, "label": "高斯消元", "sub": "三种保解行变换", "m": "m3"},
        {"x": 320, "y": 132, "w": 230, "h": 52, "label": "部分主元", "sub": "选最大 |主元| 换行", "m": "m5"},
        {"x": 320, "y": 212, "w": 230, "h": 52, "label": "上三角 → 回代", "sub": "从最后一行往上", "m": "m3"},
        {"x": 320, "y": 292, "w": 230, "h": 52, "label": "下三角 → 前代", "sub": "从第一行往下", "m": "m4"},
        {"x": 608, "y": 52, "w": 240, "h": 52, "label": "ggml_solve_tri", "sub": "构图：只支持 left+lower", "m": "m4"},
        {"x": 608, "y": 132, "w": 240, "h": 52, "label": "solve_tri_f32 内核", "sub": "X=(B−ΣAX)/diag", "m": "m4"},
        {"x": 608, "y": 212, "w": 240, "h": 52, "label": "按列并行", "sub": "nr = batch × k 列", "m": "m4"},
        {"x": 608, "y": 292, "w": 240, "h": 52, "label": "test_solve_tri", "sub": "flops = n(n+1)k·batch", "m": "m8"},
    ],
    "arrows": [
        {"d": "M147 104 V132", "hot": False},
        {"d": "M262 78 H320", "hot": True},
        {"d": "M435 104 V132", "hot": False},
        {"d": "M435 184 V212", "hot": True},
        {"d": "M435 264 V292", "hot": False},
        {"d": "M550 318 H608", "hot": True},
        {"d": "M728 104 V132", "hot": True},
        {"d": "M728 184 V212", "hot": False},
        {"d": "M728 264 V292", "hot": False},
    ],
    "labels": [{"x": 266, "y": 68, "t": "求解"}, {"x": 556, "y": 308, "t": "落地"}],
}

steps = [
    {"n": 1, "phase": "建模", "actor": "Ax=b", "title": "把问题写成矩阵形式",
     "io": "输入：2x+y−z=8; −3x−y+2z=−11; −2x+y+2z=−3 → 输出：A(3×3), b(3)",
     "why": "每个方程是一行：系数进 A，右边进 b。几何上：A 把 x 变换到 b，我们要倒回去。这个教学系统的答案是 x=(2,3,−1)（脚本复算，12 节可逐行核对）。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "先建立「解方程=逆变换」的图像，再看算法。"},
    {"n": 2, "phase": "消元", "actor": "选主元", "title": "第 0 列：选绝对值最大的行换上来",
     "io": "输入：第 0 列 [2,−3,−2] → 输出：−3 所在行换到第 0 行",
     "why": "部分主元（partial pivoting）：|−3| 最大，换行。动机是数值稳定——除以大数比除以小数放大误差小。换行不改变解集（方程顺序无关）。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "ggml_solve_tri 不做主元选择——它假设输入已是三角且对角非零（assert 兜底）。"},
    {"n": 3, "phase": "消元", "actor": "倍加消元", "title": "把第 0 列下方清零",
     "io": "输入：主元行 → 输出：第 1、2 行减去主元行的 f 倍（f=A[i][0]/A[0][0]）",
     "why": "行加倍数不改变解集：等式两边同加一个等式的倍数，仍然成立。这一步后第 0 列只剩主元一个非零。",
     "loc": "教学数值（scan.py 复算）", "fast": False},
    {"n": 4, "phase": "消元", "actor": "递归", "title": "对剩余 2×2 子矩阵重复",
     "io": "输入：右下 2×2 → 输出：上三角 U（对角线以下全 0）",
     "why": "同样的「选主元→清零」作用于子矩阵。n 步后得到上三角。总工作量 ≈ 2n³/3 次乘加——O(n³) 的来源。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "消元的产物：U x = c（c 是同样行变换后的 b）。"},
    {"n": 5, "phase": "回代", "actor": "最后一行", "title": "从只剩一个未知数的行开始",
     "io": "输入：U 的最后一行 [0,0,u₂₂ | c₂] → 输出：x₂ = c₂/u₂₂",
     "why": "上三角的最后一行只含 x₂，直接除。这就是「回代」的起点——为什么消元要化成三角：三角=可以逐行剥离。",
     "loc": "教学数值（scan.py 复算）", "fast": True,
     "fastNote": "本例 x₂=−1。"},
    {"n": 6, "phase": "回代", "actor": "逐行向上", "title": "已知后代，解前一行",
     "io": "输入：第 i 行 + 已解出的 x[i+1:] → 输出：x[i]=(c[i]−ΣU[i][j]x[j])/U[i][i]",
     "why": "每行只多一个未知数。公式与 ggml 前代内核完全同构（方向相反）：X[i]=(B[i]−ΣA[i][t]X[t])/A[i][i]。",
     "loc": G(OPS, "tri_subst"), "fast": True,
     "fastNote": "本例 x=(2,3,−1)，与直接代入原方程验证一致。"},
    {"n": 7, "phase": "ggml", "actor": "ggml_solve_tri", "title": "ggml 只做三角这半截",
     "io": "输入：下三角 A(n×n) + 多列 B(n×k) → 输出：X(n×k)，op=SOLVE_TRI",
     "why": f"构图函数 assert：方阵、F32、连续、且 lower&&left&&!uni——其他变体注释明写 TODO（{G(C,'tri_variant')} · {G(C,'tri_todo')}）。通用 Ax=b 需要先 LU 分解，ggml 没有（未在源码中确认）。",
     "loc": GJ(C, "solve_tri", "tri_square"), "fast": False},
    {"n": 8, "phase": "ggml", "actor": "solve_tri_f32", "title": "按列并行前代",
     "io": "输入：A/B 的 data 指针 → 输出：X 每列独立前代",
     "why": f"并行单位是「列」：nr = ne02×ne03×k（batch×RHS 列数），每线程分 dr=(nr+nth−1)/nth 列（{G(OPS,'tri_nr')} · {G(OPS,'tri_par_comment')}）。列内严格串行（第 i 行依赖前 i−1 行的解），列间完全独立——这是三角求解的并行结构。",
     "loc": GJ(OPS, "tri_fwd", "tri_row_loop", "tri_inner"), "fast": True,
     "fastNote": "flops 计数 n(n+1)k·batch：下三角 n(n+1)/2 个非零元 × 每元 2 flops × k 列（test-backend-ops 注释）。"},
]

modules = [
    {"id": "m1", "tag": "心智模型", "title": "Ax=b：把变换倒回去",
     "lead": "第 0 课说矩阵是变换。解方程就是已知「变换后的像 b」，找回「原像 x」。三种等价读法帮你从不同角度理解同一个问题。",
     "analogy": "快递分拣：A 是一台分拣机（把包裹 x 送到格口 b）。解方程是逆向工程：看到格口里的包裹，推断它原来在哪个传送带位置。如果两个位置会被送到同一格口（det=0），你就永远无法唯一确定——这就是「无唯一解」。",
     "defn": "线性方程组（System of Linear Equations）Ax=b：A∈Rᵐˣⁿ 系数矩阵，x∈Rⁿ 未知向量，b∈Rᵐ 常数向量。列视角：Ax 是 A 各列的线性组合（系数为 x 的分量），所以有解 ⇔ b 落在 A 的列空间（Column Space）里。",
     "purpose": [
         {"t": "p", "x": "<b>三种读法</b>：① 行视角——每行一个方程，解是 n 个超平面的交点；② 列视角——用 A 的列配出 b，配法唯一 ⇔ 列线性无关；③ 变换视角——找回被 A 变换前的原像。三种读法对应三种算法直觉：消元（行）、秩（列）、逆（变换）。"},
         {"t": "note", "kind": "src", "x": f"ggml_solve_tri 的形状约束体现了「n 方程 n 未知数」：A 必须方阵（ne[0]==ne[1]），B 的行数与 A 相同（{G(C,'tri_square')}）。多列 B 表示「同一个 A，多个 b」——一次解 k 个右端项。"},
         {"t": "p", "x": f"数值例（脚本复算）：A=[[2,1,−1],[−3,−1,2],[−2,1,2]]，b=[8,−11,−3]，解 x=(2,3,−1)。代入验证：2×2+3−(−1)=8 ✓。实验台里可以改 b 看解怎么动。"},
     ],
     "files": [
         {"loc": G(C, "solve_tri"), "what": "ggml_solve_tri：三角系统的构图入口"},
         {"loc": G(C, "tri_square"), "what": "方阵约束"},
         {"loc": G(H, "solve_tri_api"), "what": "API 声明：left/lower/uni 三开关"},
     ],
     "params": [
         {"name": "left", "default": "必须 true", "note": "解 AX=B（左除）；false（XA=B）未实现", "loc": G(C, "tri_variant")},
         {"name": "lower", "default": "必须 true", "note": "A 是下三角；上三角未实现", "loc": G(C, "tri_variant")},
         {"name": "uni", "default": "必须 false", "note": "unit diagonal（对角全 1）未实现", "loc": G(C, "tri_todo")},
     ],
     "flow": [
         "输入：n 个方程（或等价的 A, b）",
         "处理：判断 det/秩 → 消元化三角 → 回代",
         "输出：唯一解 / 无解 / 无穷多解 三种结局之一",
     ],
     "why": [
         {"t": "p", "x": "为什么深度学习课要讲解方程？因为「训练」的一阶近似就是解方程：梯度=0 是一个（非线性）方程组，牛顿法每一步都在解一个线性系统 J·Δ=−g（J 是雅可比，第 4 课）。理解 Ax=b 的数值行为，就理解了优化器为什么那样设计。"},
         {"t": "note", "kind": "infer", "x": "「牛顿法每步解线性系统」是标准数学事实，但 ggml/micrograd 源码里没有牛顿法实现——本课不指认不存在的代码。"},
     ],
     "pitfalls": [
         {"wrong": "Ax=b 一定有解", "right": "b 不在列空间就无解（超定/矛盾方程）；列相关则无穷多解。det≠0（方阵）才保证唯一。", "loc": None},
         {"wrong": "解方程就是 x=A⁻¹b，先求逆", "right": "数值上先分解再回代更稳更快。求逆是「为了喝一杯牛奶买下一头牛」。", "loc": None},
     ],
     "labs": [{"id": "solve2d", "title": "2×2 实验台：两条直线的交点",
               "sub": "拖系数看两条直线怎么动，交点就是解。把两条线拖平行——det=0，无解或重合。"}],
     "seq": [],
     },
    {"id": "m2", "tag": "主流程", "title": "消元→回代 8 步：纸上能复算的算法",
     "lead": "用教学 3×3 系统走完「选主元→清零→递归→回代」全程，再对照 ggml_solve_tri 的真实内核。动画可单步/自动/切关键路径。",
     "analogy": "解数独：先找「只剩一个候选数」的格子填上（回代），填上的数又让别的格子只剩一个候选。消元就是主动制造这种「只剩一个」的局面——把方程化成三角形。",
     "defn": "高斯消元（Gaussian Elimination）：用三种保解行变换（换行、数乘、倍加）把增广矩阵 [A|b] 化为上三角 [U|c]，再回代（Back Substitution）求解。带部分主元的版本是数值线性代数的标准算法（LAPACK dgesv 的核心）。",
     "purpose": [
         {"t": "p", "x": "8 步分四幕：建模（1）、消元（2–4）、回代（5–6）、ggml 落地（7–8）。每步的中间矩阵都在 12 节事实表里（脚本复算，非手抄）。"},
         {"t": "note", "kind": "src", "x": f"ggml 内核的前代公式（源码原话）：<code>X_batch[i00*k+i01] = (B_batch[i00*k+i01] - sum) / diag</code>，其中 sum=Σ A[i00][t]·X[t]（{G(OPS,'tri_subst')} · {G(OPS,'tri_sum')}）。把「下三角前代」镜像过来就是「上三角回代」——同一个公式两个方向。"},
     ],
     "files": [
         {"loc": G(OPS, "tri_fwd"), "what": "solve_tri_f32：前代内核全文"},
         {"loc": G(OPS, "tri_row_loop"), "what": "行循环：i00 从 0 到 n"},
         {"loc": G(OPS, "tri_inner"), "what": "内层：t 从 0 到 i00（只用已解出的）"},
         {"loc": G(OPS, "tri_diag"), "what": "取对角元"},
         {"loc": G(OPS, "tri_zero_assert"), "what": "对角为零 assert"},
     ],
     "params": [
         {"name": "k（RHS 列数）", "default": "ne10", "note": "一次解几个 b；并行粒度", "loc": G(OPS, "tri_k")},
         {"name": "n", "default": "ne11", "note": "A 的阶数", "loc": G(OPS, "tri_n")},
     ],
     "flow": [
         "输入：[A|b] 增广矩阵",
         "处理：每列选主元→下方清零→下一列；得 [U|c] 后从底行回代",
         "输出：x。ggml 版只做「已是下三角」的前代半截",
     ],
     "why": [
         {"t": "p", "x": f"为什么 ggml 只实现三角求解？因为深度学习的前向/反向里出现的线性系统几乎全是三角的（如 gated delta net 的状态递推）。通用 LU 分解用不上，就不做——注释明写其他变体是 TODO（{G(C,'tri_todo')}）。这是「按需实现」的工程取舍。"},
         {"t": "note", "kind": "infer", "x": "「三角求解服务于 delta net 递推」是从 ggml 算子清单推断的动机；源码注释未明说 solve_tri 的具体调用方。"},
     ],
     "pitfalls": [
         {"wrong": "消元会改变方程的解", "right": "三种行变换都保解：换行=重排方程；数乘=等式两边同乘；倍加=两边同加等式倍数。解集严格不变。", "loc": None},
         {"wrong": "ggml_solve_tri 能解任意 Ax=b", "right": "只接受下三角+左除+非单位对角。一般矩阵要先 LU 分解——ggml 没有，未在源码中确认。", "loc": G(C, "tri_variant")},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m3", "tag": "积木 1", "title": "高斯消元：三种保解变换",
     "lead": "消元的每一步都在「化简但不改答案」。理解三种行变换为什么保解，就理解了算法的合法性；理解 O(n³) 怎么数出来，就理解了它的代价。",
     "analogy": "天平配平：两个天平（方程）各自平衡。把左边的砝码交换位置（换行）、两边同时加倍（数乘）、把另一个天平的两边同倍数加过来（倍加）——天平依然平衡，且「什么砝码组合能平衡」的答案没变。",
     "defn": "初等行变换（Elementary Row Operations）：① Rᵢ↔Rⱼ；② Rᵢ←cRᵢ (c≠0)；③ Rᵢ←Rᵢ+cRⱼ。每种都可逆，故解集不变。消元第 k 步用 ③ 把第 k 列下方清零，乘数 f=A[i][k]/A[k][k]。",
     "purpose": [
         {"t": "p", "x": f"数值例逐步复算（12 节有全部中间矩阵）：第 0 列主元 −3（换行后），f₁=2/(−3)=−0.667，f₂=(−2)/(−3)=0.667；第 1 列继续……最终 U 的对角元乘积 = det(A)（换行变号）。本例 det(A)=−3（脚本复算）。"},
         {"t": "p", "x": f"工作量：第 k 步要更新 (n−k)×(n−k+1) 个元素，每个一次乘加。总计 ≈ 2n³/3 flops。回代只要 n² 量级——<b>消元贵、回代便宜</b>，这就是「分解一次、多次回代」划算的原因（LU 分解的价值）。"},
         {"t": "note", "kind": "src", "x": f"ggml 测试代码给三角求解的 flops 公式：n(n+1)k·batch——下三角 n(n+1)/2 个非零元，每个 2 flops（一乘一加），乘 k 列（{G(TEST,'tri_flops')} · {G(TEST,'tri_flops_cmt')}）。注释原话：「n * (n + 1) / 2 non-zero elements of lhs, 2 flops each, for each col of rhs」。"},
     ],
     "files": [
         {"loc": G(TEST, "tri_flops"), "what": "flops 计数公式"},
         {"loc": G(OPS, "tri_sum"), "what": "前代的乘加累加（回代的镜像）"},
     ],
     "params": [],
     "flow": [
         "输入：[A|b]",
         "处理：for k in 0..n−1: 选主元 → for i>k: Rᵢ−=f·Rₖ",
         "输出：[U|c]，det(A)=±ΠU[i][i]",
     ],
     "why": [
         {"t": "p", "x": "为什么倍加保解？设原方程组解为 x*：Rⱼ(x*)=0 且 Rᵢ(x*)=0，则 (Rᵢ+cRⱼ)(x*)=0+c·0=0。反过来变换可逆（减回去），所以新解集⊆旧解集且旧⊆新——严格相等。"},
     ],
     "pitfalls": [
         {"wrong": "消元 O(n²)", "right": "O(n³)：n 步，每步更新 O(n²) 个元素。n=1000 时约 6.7 亿 flops——所以大系统用迭代法或稀疏结构。", "loc": None},
         {"wrong": "主元乘积=det 永远成立", "right": "换行要变号：det=±ΠU[i][i]，符号=(−1)^换行次数。数乘行也会改 det（本课算法不用数乘主元行）。", "loc": None},
     ],
     "labs": [{"id": "elim", "title": "消元实验台：逐行看矩阵怎么变三角",
               "sub": "教学 3×3 系统（scan.py 复算）。上一步/下一步看每次行变换，右侧显示当前解的回代进度。"}],
     "seq": [],
     },
    {"id": "m4", "tag": "积木 2", "title": "三角求解：ggml 的真实算子",
     "lead": "ggml_solve_tri 是 ggml 里唯一「解方程」算子。它的 CPU 内核 60 行，就是教科书前代法——本课逐行拆，每行都有坐标。",
     "analogy": "多米诺骨牌反过来推：下三角系统第一行只含 x₀，解出它；第二行含 x₀,x₁，x₀ 已知所以 x₁ 可解……像推倒第一块后逐块跟进。前代（forward substitution）就是「从头往下推」。",
     "defn": "前代（Forward Substitution）：解 LX=B（L 下三角）：X[i]=(B[i]−Σ_{t<i}L[i][t]X[t])/L[i][i]。回代（Back Substitution）解 UX=B 方向相反。两者都是 O(n²)（每行平均 n/2 次乘加）。",
     "purpose": [
         {"t": "p", "x": f"<b>构图层</b>（ggml.c）：assert F32、方阵、B 行数匹配、batch 维匹配、双方连续；然后 assert(lower&&left&&!uni)——注释「TODO: support other variants」（{G(C,'solve_tri')} · {G(C,'tri_variant')}）。结果张量 ne 与 B 相同。"},
         {"t": "p", "x": f"<b>内核层</b>（ops.cpp）：宏 GGML_TENSOR_BINARY_OP_LOCALS 展开出 ne00/ne01/nb00… 等局部常量（把 src0/src1/dst 的 ne/nb 拷成 const 局部变量，方便写循环）。并行按列切：nr=ne02×ne03×k，每线程 dr=(nr+nth−1)/nth 列（{G(OPS,'tri_nr')}）。"},
         {"t": "p", "x": f"<b>核心 5 行</b>：for i00 in 0..n → sum=Σ_{{t<i00}} A[i00][t]·X[t] → diag=A[i00][i00] → assert(diag≠0) → X[i00]=(B[i00]−sum)/diag（{G(OPS,'tri_row_loop')} · {G(OPS,'tri_inner')} · {G(OPS,'tri_sum')} · {G(OPS,'tri_diag')} · {G(OPS,'tri_zero_assert')} · {G(OPS,'tri_subst')}）。与第 0 课的 det≠0 生死线在这里会师。"},
         {"t": "note", "kind": "src", "x": f"测试用例初始化下三角时特意避开零对角：注释「note: avoid zeros in the diagonal」，用 init_tensor_tril(t, 0.1, 1.0) 保证对角元 ∈[0.1,1]（{G(TEST,'tril_diag_cmt')} · {G(TEST,'tril_call')}）。"},
         {"t": "tbl", "head": ["测试用例", "A 形状", "B 形状", "flops（脚本按公式复算）"],
          "rows": [[f"默认", "{10,10,4,3}", "{3,10,4,3}", str(num["flops"]["cases"][0]["flops"])],
                   ["batch=1", "{11,11,1,1}", "{5,11,1,1}", str(num["flops"]["cases"][1]["flops"])],
                   ["batch=8", "{17,17,2,4}", "{9,17,2,4}", str(num["flops"]["cases"][2]["flops"])]]},
     ],
     "files": [
         {"loc": G(C, "solve_tri"), "what": "构图：约束与结果形状"},
         {"loc": G(OPS, "tri_fwd"), "what": "CPU 内核全文"},
         {"loc": G(OPS, "tri_fwd_disp"), "what": "类型分派：只支持 F32×F32"},
         {"loc": G(TEST, "tri_case"), "what": "test_solve_tri：测试构造"},
         {"loc": G(TEST, "tri_build"), "what": "测试调用：ggml_solve_tri(ctx,a,b,true,true,false)"},
     ],
     "params": [
         {"name": "类型", "default": "仅 F32", "note": "其他类型 GGML_ABORT", "loc": G(OPS, "tri_fwd_disp")},
         {"name": "连续性", "default": "双方必须连续", "note": "GGML_ASSERT(ggml_is_contiguous(a/b))", "loc": G(C, "solve_tri")},
         {"name": "并行单位", "default": "列（batch×k）", "note": "列内串行、列间独立", "loc": G(OPS, "tri_par_comment")},
     ],
     "flow": [
         "输入：下三角 A(n×n)、右端 B(n×k)，均 F32 连续",
         "处理：每列独立前代：X[i]=(B[i]−ΣA[i][t]X[t])/A[i][i]",
         "输出：X(n×k)。对角为零 → assert 崩溃（不是返回错误码）",
     ],
     "why": [
         {"t": "p", "x": f"为什么按列并行而不是按行？前代的行 i 依赖行 0..i−1 的解——行内是严格串行依赖链。但不同 RHS 列之间零依赖，天然并行。注释原话：「we're parallelizing on columns here, so seq x token x column will be the unit」（{G(OPS,'tri_par_comment')}）。"},
         {"t": "p", "x": "为什么用 assert 而不是返回 NaN？ggml 的哲学是「程序错误早崩溃」：零对角意味着调用方给了奇异矩阵，属于逻辑错误，静默返回 NaN 会让错误传播到下游更难查。"},
     ],
     "pitfalls": [
         {"wrong": "solve_tri 会帮你选主元", "right": "不会。它假设输入已是三角且对角非零。主元选择是消元阶段的事，ggml 没实现消元。", "loc": G(C, "tri_variant")},
         {"wrong": "上三角也能传", "right": "lower=false 直接 assert。要解上三角系统，先翻转或用回代——ggml 未实现，未在源码中确认有对应算子。", "loc": G(C, "tri_variant")},
     ],
     "labs": [{"id": "trisolve", "title": "前代实验台：逐行剥离未知数",
               "sub": "教学 3×3 下三角系统（scan.py 复算）。单步看每行怎么「减去已知、除以对角」，与 ggml 内核公式逐项对照。"}],
     "seq": [],
     },
    {"id": "m5", "tag": "积木 3", "title": "主元与条件数：数值生死线",
     "lead": "det=0 是数学上的死刑，det≈0 是数值上的慢性病。条件数告诉你「误差会被放大几倍」——这是「为什么浮点解方程会翻车」的定量答案。",
     "analogy": "用快要没水的笔写字（主元≈0）：纸上一道浅痕（b 的微小误差），你用力描（除以小数）就把浅痕放大成深沟。条件数就是「描痕放大率」。",
     "defn": "条件数（Condition Number）κ(A)=‖A‖·‖A⁻¹‖。解 Ax=b 时，b 的相对误差最多被放大 κ 倍。κ≈1 完美；κ≈10ᵏ 大约损失 k 位有效数字。部分主元（Partial Pivoting）：每步选当前列绝对值最大的元素做主元，控制增长因子。",
     "purpose": [
         {"t": "p", "x": f"数值例（脚本复算）：Hilbert 3×3（H[i][j]=1/(i+j+1)）的 κ∞ ≈ {round(num['hilbert']['cond_inf'])}。F32 只有 ~7 位有效数字，κ=748 意味着结果可能只剩 4 位可信。Hilbert 矩阵是著名的病态家族，n=10 时 κ 超过 10¹³——F32 直接全灭。"},
         {"t": "p", "x": f"ggml 的防线只有 assert(diag≠0)（{G(OPS,'tri_zero_assert')}）——它防「精确为零」，不防「接近零」。测试用 init_tensor_tril(t,0.1,1.0) 把对角元限制在 [0.1,1]，就是在测试层面避开病态（{G(TEST,'tril_call')}）。"},
         {"t": "note", "kind": "warn", "x": "ggml 没有条件数估计、没有主元选择、没有迭代精化（未在源码中确认）。这不是缺陷而是定位：深度学习里的三角系统来自模型结构（如对角占优的递推），天然良态。把通用数值线性代数的活儿留给 LAPACK。"},
     ],
     "files": [
         {"loc": G(OPS, "tri_zero_assert"), "what": "零对角 assert"},
         {"loc": G(TEST, "tril_init"), "what": "init_tensor_tril：下三角初始化"},
         {"loc": G(TEST, "tril_call"), "what": "对角元 ∈[0.1,1] 的测试约束"},
     ],
     "params": [
         {"name": "主元下界（测试）", "default": "0.1", "note": "init_tensor_tril(t, 0.1, 1.0)：避开零对角", "loc": G(TEST, "tril_call")},
     ],
     "flow": [
         "输入：矩阵 A（或三角系统的对角）",
         "处理：κ=‖A‖‖A⁻¹‖ 估计误差放大率；主元选择控制消元增长",
         "输出：可信位数 ≈ 有效位数 − log₁₀κ",
     ],
     "why": [
         {"t": "p", "x": "为什么部分主元选「绝对值最大」？消元的乘数 f=A[i][k]/A[k][k]，主元越大 |f|≤1，误差不会被乘数放大。这是「除以大数」的朴素智慧，LAPACK 半个世纪的默认选择。"},
     ],
     "pitfalls": [
         {"wrong": "det 小就是病态", "right": "病态看 κ 不看 det：diag(10⁻⁶,10⁻⁶) 的 det=10⁻¹² 但 κ=1（完美良态）；diag(10⁶,10⁻⁶) 的 det=1 但 κ=10¹²（极病态）。det 是体积，κ 是各向异性。", "loc": None},
         {"wrong": "F64 就永远安全", "right": "F64 有 16 位有效数字，κ=10¹⁶ 照样全灭。精度是预算，条件数是开销——预算大于开销才安全。", "loc": None},
     ],
     "labs": [{"id": "cond", "title": "病态实验台：扰动 b，看解怎么飞",
               "sub": "良态 vs 病态 2×2 系统。给 b 加 0.1% 扰动，对比解的相对变化——条件数的直观演示。"}],
     "seq": [],
     },
    {"id": "m6", "tag": "积木 4", "title": "逆矩阵：为什么工程上不求逆",
     "lead": "A⁻¹ 在数学上优雅，在工程上几乎从不需要显式算出来。理解「分解+回代」为什么优于「求逆+相乘」，是数值线性代数的入门分水岭。",
     "analogy": "想知道 1/7 是多少，你可以背下 0.142857…（求逆）再乘任何数；也可以每次直接做除法（分解+回代）。背下来的近似值会引入额外误差，而且大多数时候你只需要除一次。",
     "defn": "逆矩阵（Inverse）A⁻¹：满足 AA⁻¹=I 的矩阵，存在 ⇔ det≠0。解 Ax=b 理论上 x=A⁻¹b，但数值标准做法是 LU 分解（A=LU）后前代+回代：Ly=b, Ux=y。多右端项时分解只做一次。",
     "purpose": [
         {"t": "p", "x": "<b>三个理由不求逆</b>：① 精度——求逆再乘比直接分解多一轮舍入误差；② 速度——求逆 ≈ 解 n 个右端项的方程组（n³ 量级×常数更大），而你通常只有 1 个 b；③ 稀疏——A 稀疏时 LU 因子仍较稀疏，A⁻¹ 几乎总是稠密的，内存爆炸。"},
         {"t": "p", "x": f"ggml 的选择印证了这一点：整个算子清单里没有 inv/lu/gesv（未在源码中确认存在），只有 solve_tri。深度学习需要的是「结构化的三角求解」，不是通用求逆。第 3 课 SVD 里的「伪逆」也是通过分解而非显式求逆。"},
         {"t": "note", "kind": "infer", "x": "「ggml 不做求逆是因为用不上」是从算子清单与定位推断；源码没有注释解释这个取舍。"},
     ],
     "files": [
         {"loc": G(C, "solve_tri"), "what": "ggml 唯一的「解方程」入口"},
         {"loc": G(H, "solve_tri_api"), "what": "API：没有 inv 邻居"},
     ],
     "params": [],
     "flow": [
         "输入：A, b",
         "处理：LU 分解（O(2n³/3)）→ 前代 Ly=b（O(n²)）→ 回代 Ux=y（O(n²)）",
         "输出：x。多个 b 共享同一次分解",
     ],
     "why": [
         {"t": "p", "x": "为什么教科书先教逆矩阵？因为它是理解「可逆性」的概念工具——det≠0、满秩、唯一解都挂在它上面。概念上重要 ≠ 计算上要算。就像「质数」概念重要但你不会真的去分解大整数。"},
     ],
     "pitfalls": [
         {"wrong": "x=A⁻¹b 是标准解法", "right": "是数学表达式不是算法。数值库（LAPACK dgesv）内部是 LU+回代，从不显式求逆。", "loc": None},
         {"wrong": "矩阵接近奇异就不能用", "right": "可以用但要小心：正则化（A+λI）等价于给对角加常数，把 κ 拉下来——岭回归/LoRA 初始化的数学背景。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m7", "tag": "落地", "title": "训练=解一个巨大的非线性方程组",
     "lead": "把本课接回大模型：训练要找「梯度=0」的参数。这是一个非线性方程组，SGD/Adam 是它的迭代解法——每步都在「近似解一个线性系统」。",
     "analogy": "下山找谷底：牛顿法每步问「坡度变化率是多少」（Hessian=雅可比的雅可比），解一个线性方程组算出「一步到位」的方向；SGD 没钱问变化率，只沿当前坡度走一小步。Adam 是给每个坐标配了自适应步长的 SGD。",
     "defn": "训练目标：∇L(θ)=0（非线性方程组）。牛顿法：解 H·Δ=−g（H 是 Hessian）；SGD：θ←θ−αg（一阶近似）；Adam：带矩估计的逐坐标自适应 SGD。ggml 实现了 SGD 与 AdamW 的更新内核。",
     "purpose": [
         {"t": "p", "x": f"ggml 的 SGD 内核一行核心：<code>w[i00] = w[i00]*keep − alpha*g[i00]</code>，keep=1−alpha·wd（权重衰减合并进乘法）（{G(OPS,'sgd_update')} · {G(OPS,'sgd_keep')}）。这就是 θ←θ−αg 加 L2 正则的逐元素版。"},
         {"t": "p", "x": f"默认学习率：SGD alpha=1e-3，AdamW alpha=0.001、beta1=0.9、beta2=0.999、eps=1e-8、wd=0（{G(OPT,'sgd_alpha')} · {G(OPT,'adamw_alpha')} · {G(OPT,'adamw_beta1')} · {G(OPT,'adamw_beta2')} · {G(OPT,'adamw_eps')}）。脚本从源码解析，不手抄。"},
         {"t": "p", "x": f"AdamW 的矩更新：m←β₁m+(1−β₁)g，v←β₂v+(1−β₂)g²，然后 w←w·keep−α·m̂/√v̂（{G(OPS,'adamw_m')} · {G(OPS,'adamw_v')} · {G(OPS,'adamw_update')}）。偏差修正 β₁ʰ=1/(1−β₁ᵗ) 在 opt 层算好传进内核（{G(OPT,'beta1h')}）。第 4 课讲梯度 g 怎么来，本课讲拿到 g 之后怎么「解」。"},
         {"t": "note", "kind": "src", "x": f"mnist 示例用 AdamW + 交叉熵训练 30 epoch、5% 验证集（{G('examples/mnist/mnist-train.cpp','epochs')} · {G('examples/mnist/mnist-common.cpp','adamw_use')}）——一个能跑的「解方程」闭环。"},
     ],
     "files": [
         {"loc": G(OPS, "sgd_fwd"), "what": "SGD 更新内核"},
         {"loc": G(OPS, "adamw_fwd"), "what": "AdamW 更新内核"},
         {"loc": G(OPT, "default_fn"), "what": "优化器默认参数"},
         {"loc": G(OPT, "opt_fit"), "what": "训练主循环 ggml_opt_fit"},
     ],
     "params": [
         {"name": "sgd.alpha", "default": "1e-3", "note": "学习率：每步走多远", "loc": G(OPT, "sgd_alpha")},
         {"name": "adamw.alpha", "default": "0.001", "note": "AdamW 学习率", "loc": G(OPT, "adamw_alpha")},
         {"name": "adamw.beta1/beta2", "default": "0.9 / 0.999", "note": "一阶/二阶矩的指数衰减率", "loc": GJ(OPT, "adamw_beta1", "adamw_beta2")},
         {"name": "adamw.eps", "default": "1e-8", "note": "分母保护——数值稳定性的最小防线", "loc": G(OPT, "adamw_eps")},
     ],
     "flow": [
         "输入：参数 w、梯度 g（第 4 课算出来）",
         "处理：SGD：w←w(1−α·wd)−αg；AdamW：矩估计+偏差修正+自适应步长",
         "输出：新参数。迭代直到 ∇L≈0——「方程组」的数值解",
     ],
     "why": [
         {"t": "p", "x": "为什么不用牛顿法直接解？Hessian 是 d×d（d=亿级），存储 O(d²)、求解 O(d³) 完全不可行。一阶方法（SGD/Adam）每步 O(d)，用「走很多小步」换「每步便宜」——这是深度学习规模化的根本取舍。"},
         {"t": "note", "kind": "infer", "x": "「牛顿法不可行因为 d 太大」是标准规模分析；ggml 源码没有相关注释。"},
     ],
     "pitfalls": [
         {"wrong": "学习率越大收敛越快", "right": "α 太大发散（步子跨过谷底震荡放大）。ggml assert alpha>0 但不防过大——调参是用户责任。", "loc": G(OPT, "adamw_alpha")},
         {"wrong": "Adam 的 eps 可有可无", "right": "v̂ 可能极小（梯度长期接近 0 的坐标），eps 防除零/爆炸。1e-8 是 F32 下的经验安全值。", "loc": G(OPT, "adamw_eps")},
     ],
     "labs": [{"id": "sgd", "title": "优化器实验台：SGD vs Adam 下山",
               "sub": "二维损失面（教学数值）。拖学习率看轨迹：太大震荡发散，太小爬不动。Adam 的自适应步长对比。"}],
     "seq": [],
     },
    {"id": "m8", "tag": "验证", "title": "动手验证：跑测试、复算、对答案",
     "lead": "三条实验：跑 ggml 官方 solve_tri 测试；用 Python 复算本课 3×3 系统；给 ggml 内核公式写一个 20 行的 C 版对照。",
     "analogy": "学完游泳理论，下水游 25 米。测试用例就是标准泳池——官方已经画好泳道（test_solve_tri），你只管跳下去。",
     "defn": "验证驱动学习：每个算法配一个可运行最小实验。ggml 的 test-backend-ops 是所有算子的标准验证场。",
     "purpose": [
         {"t": "h", "x": "实验 1：跑官方三角求解测试"},
         {"t": "p", "x": f"<code>cd ~/git/ggml && cmake -B build && cmake --build build -j --target test-backend-ops && ./build/bin/test-backend-ops -o SOLVE_TRI</code>。测试构造见 {G(TEST,'tri_case')}：默认 A={10,10,4,3}、B={3,10,4,3}，对角元 ∈[0.1,1]。flops 期望 n(n+1)k·batch（{G(TEST,'tri_flops')}）。"},
         {"t": "h", "x": "实验 2：Python 复算本课系统"},
         {"t": "p", "x": "<code>python3 -c \"import numpy as np; A=np.array([[2,1,-1],[-3,-1,2],[-2,1,2.]]); b=np.array([8,-11,-3.]); print(np.linalg.solve(A,b))\"</code> → [2,3,−1]，与 12 节脚本复算一致。再试 Hilbert：np.linalg.cond(np.array([[1/(i+j+1) for j in range(3)] for i in range(3)]), np.inf) ≈ 748。"},
         {"t": "h", "x": "实验 3：20 行 C 版前代"},
         {"t": "p", "x": f"把 ggml 内核核心抄成独立 C 函数：<code>for(i=0;i&lt;n;i++){{float s=0; for(t=0;t&lt;i;t++) s+=L[i*n+t]*x[t]; x[i]=(b[i]-s)/L[i*n+i];}}</code>——与源码 {G(OPS,'tri_row_loop')}–{G(OPS,'tri_subst')} 逐行同构。用 12 节的下三角例验证输出 [2,3,−1]。"},
         {"t": "note", "kind": "warn", "x": "test-backend-ops 的 -o 过滤参数格式随版本变化；若 SOLVE_TRI 不识别，用 ./build/bin/test-backend-ops --help 查。未在源码中确认所有版本的过滤语法一致。"},
     ],
     "files": [
         {"loc": G(TEST, "tri_reg1"), "what": "默认测试注册"},
         {"loc": G(TEST, "tri_reg2"), "what": "batch=1 测试"},
         {"loc": G(TEST, "tri_reg3"), "what": "batch=8 测试"},
     ],
     "params": [],
     "flow": ["输入：三个实验", "处理：跑测试/复算/写 C 对照", "输出：前代公式的肌肉记忆"],
     "why": [
         {"t": "p", "x": "为什么抄内核而不是调 API？20 行 C 让你确认「教科书公式=源码」，消除「框架里一定有魔法」的幻觉。魔法不存在，只有 for 循环。"},
     ],
     "pitfalls": [
         {"wrong": "测试通过=算法懂了", "right": "试着预测：把对角元改成 0 会怎样？（assert 崩溃）把 lower 传 false 会怎样？（构图 assert）能预测再跑才是真懂。", "loc": G(C, "tri_variant")},
     ],
     "labs": [], "seq": [],
     },
]

# 数据结构
structs = [
    {"name": "solve_tri 的张量约定", "loc": G(C, "solve_tri"), "kind": "约定",
     "note": "A: [n,n,B1,B2] 下三角；B: [n,k,B1,B2] 多右端；X: 与 B 同形。全部 F32 连续。",
     "fields": [
         {"name": "A.ne", "type": "{n, n, B1, B2}", "comment": "方阵 + batch", "line": FACTS["ggml"]["anchors"][C]["tri_square"]["line"]},
         {"name": "B.ne", "type": "{n, k, B1, B2}", "comment": "k 个右端项", "line": FACTS["ggml"]["anchors"][OPS]["tri_k"]["line"]},
         {"name": "left", "type": "bool = true", "comment": "解 AX=B", "line": FACTS["ggml"]["anchors"][C]["tri_variant"]["line"]},
         {"name": "lower", "type": "bool = true", "comment": "A 下三角", "line": FACTS["ggml"]["anchors"][C]["tri_variant"]["line"]},
         {"name": "uni", "type": "bool = false", "comment": "非单位对角", "line": FACTS["ggml"]["anchors"][C]["tri_variant"]["line"]},
     ]},
    {"name": "内核局部量（宏展开）", "loc": G(OPS, "tri_fwd"), "kind": "宏",
     "note": "GGML_TENSOR_BINARY_OP_LOCALS 把 src0/src1/dst 的 ne/nb 展开为 const 局部变量 ne00/ne01/nb00…",
     "fields": [
         {"name": "k", "type": "int64_t = ne10", "comment": "RHS 列数", "line": FACTS["ggml"]["anchors"][OPS]["tri_k"]["line"]},
         {"name": "n", "type": "int64_t = ne11", "comment": "A 阶数", "line": FACTS["ggml"]["anchors"][OPS]["tri_n"]["line"]},
         {"name": "nr", "type": "int64_t = ne02*ne03*k", "comment": "并行总列数", "line": FACTS["ggml"]["anchors"][OPS]["tri_nr"]["line"]},
         {"name": "dr", "type": "int64_t = (nr+nth-1)/nth", "comment": "每线程列数（向上取整）", "line": FACTS["ggml"]["anchors"][OPS]["tri_nr"]["line"] + 3},
         {"name": "diag", "type": "float = A[i00*n+i00]", "comment": "主元", "line": FACTS["ggml"]["anchors"][OPS]["tri_diag"]["line"]},
     ]},
    {"name": "sgd_params / adamw_params", "loc": G(OPS, "sgd_fwd"), "kind": "参数张量",
     "note": "优化器超参打包成小张量：SGD 2 元素 [alpha, wd]；AdamW 7 元素 [alpha,beta1,beta2,eps,wd,beta1h,beta2h]。",
     "fields": [
         {"name": "sgd[0]", "type": "alpha = 1e-3", "comment": "学习率", "line": FACTS["ggml"]["anchors"][OPT]["sgd_alpha"]["line"]},
         {"name": "sgd[1]", "type": "wd = 0.0", "comment": "权重衰减", "line": FACTS["ggml"]["anchors"][OPT]["sgd_wd"]["line"]},
         {"name": "adamw[0]", "type": "alpha = 0.001", "comment": "学习率", "line": FACTS["ggml"]["anchors"][OPT]["adamw_alpha"]["line"]},
         {"name": "adamw[1]", "type": "beta1 = 0.9", "comment": "一阶矩衰减", "line": FACTS["ggml"]["anchors"][OPT]["adamw_beta1"]["line"]},
         {"name": "adamw[2]", "type": "beta2 = 0.999", "comment": "二阶矩衰减", "line": FACTS["ggml"]["anchors"][OPT]["adamw_beta2"]["line"]},
         {"name": "adamw[3]", "type": "eps = 1e-8", "comment": "分母保护", "line": FACTS["ggml"]["anchors"][OPT]["adamw_eps"]["line"]},
         {"name": "adamw[4]", "type": "wd = 0.0", "comment": "权重衰减", "line": FACTS["ggml"]["anchors"][OPT]["adamw_wd"]["line"]},
     ]},
    {"name": "test_solve_tri", "loc": G(TEST, "tri_case"), "kind": "struct",
     "note": "官方测试：type/ne_lhs/ne_rhs/nan_out 四成员；flops=n(n+1)k·batch。",
     "fields": [
         {"name": "ne_lhs 默认", "type": "{10,10,4,3}", "comment": "A 形状", "line": FACTS["ggml"]["anchors"][TEST]["tri_case"]["line"] + 18},
         {"name": "ne_rhs 默认", "type": "{3,10,4,3}", "comment": "B 形状", "line": FACTS["ggml"]["anchors"][TEST]["tri_case"]["line"] + 19},
         {"name": "build_graph", "type": "ggml_solve_tri(ctx,a,b,true,true,false)", "comment": "测试调用", "line": FACTS["ggml"]["anchors"][TEST]["tri_build"]["line"]},
         {"name": "initialize", "type": "init_tensor_tril(t,0.1,1.0)", "comment": "对角避开 0", "line": FACTS["ggml"]["anchors"][TEST]["tril_call"]["line"]},
     ]},
]

params = [
    {"n": "left", "c": "solve_tri", "d": "true（必须）", "x": "解 AX=B。false 未实现，assert。", "I": 3, "F": 1, "T": True, "loc": G(C, "tri_variant")},
    {"n": "lower", "c": "solve_tri", "d": "true（必须）", "x": "A 下三角。上三角未实现。", "I": 3, "F": 1, "T": True, "loc": G(C, "tri_variant")},
    {"n": "uni", "c": "solve_tri", "d": "false（必须）", "x": "单位对角未实现。三个开关都只支持一种组合。", "I": 2, "F": 1, "T": True, "loc": G(C, "tri_todo")},
    {"n": "类型约束", "c": "solve_tri", "d": "F32×F32", "x": "其他类型 GGML_ABORT。量化矩阵不能直接解。", "I": 2, "F": 1, "T": False, "loc": G(OPS, "tri_fwd_disp")},
    {"n": "连续性", "c": "solve_tri", "d": "双方连续", "x": "非连续输入构图即 assert。先 cont。", "I": 2, "F": 2, "T": False, "loc": G(C, "solve_tri")},
    {"n": "k（RHS 列数）", "c": "solve_tri", "d": "ne10", "x": "一次解 k 个 b；并行粒度=列。", "I": 2, "F": 2, "T": False, "loc": G(OPS, "tri_k")},
    {"n": "对角元", "c": "solve_tri", "d": "≠0（assert）", "x": "零对角直接崩溃。测试用 [0.1,1] 避开。", "I": 3, "F": 1, "T": True, "loc": GJ(OPS, "tri_zero_assert")},
    {"n": "sgd.alpha", "c": "优化器", "d": "1e-3", "x": "SGD 学习率。太大发散，太小爬不动。", "I": 3, "F": 3, "T": False, "loc": G(OPT, "sgd_alpha")},
    {"n": "sgd.wd", "c": "优化器", "d": "0.0", "x": "权重衰减，合并为 keep=1−α·wd 乘进权重。", "I": 2, "F": 2, "T": True, "loc": GJ(OPT, "sgd_wd")},
    {"n": "adamw.alpha", "c": "优化器", "d": "0.001", "x": "AdamW 学习率。", "I": 3, "F": 3, "T": False, "loc": G(OPT, "adamw_alpha")},
    {"n": "adamw.beta1", "c": "优化器", "d": "0.9", "x": "一阶矩（动量）衰减率。", "I": 2, "F": 2, "T": False, "loc": G(OPT, "adamw_beta1")},
    {"n": "adamw.beta2", "c": "优化器", "d": "0.999", "x": "二阶矩（梯度平方）衰减率。", "I": 2, "F": 2, "T": False, "loc": G(OPT, "adamw_beta2")},
    {"n": "adamw.eps", "c": "优化器", "d": "1e-8", "x": "分母保护。防 v̂≈0 时步长爆炸。", "I": 2, "F": 1, "T": True, "loc": G(OPT, "adamw_eps")},
    {"n": "adamw.wd", "c": "优化器", "d": "0.0", "x": "解耦权重衰减（AdamW 的 W）。", "I": 2, "F": 2, "T": False, "loc": G(OPT, "adamw_wd")},
    {"n": "nepoch（mnist）", "c": "训练", "d": "30", "x": "mnist 示例训练轮数。", "I": 1, "F": 2, "T": False, "loc": G("examples/mnist/mnist-train.cpp", "epochs")},
    {"n": "val_split（mnist）", "c": "训练", "d": "0.05", "x": "5% 数据做验证。", "I": 1, "F": 2, "T": False, "loc": G("examples/mnist/mnist-train.cpp", "epochs")},
]

criteria = [
    {"k": "影响大（I=3）", "x": "弄错直接崩溃或发散：solve_tri 三开关、零对角、学习率。"},
    {"k": "常调（F=3）", "x": "训练日常必调：sgd.alpha / adamw.alpha。"},
    {"k": "易误解（T）", "x": "与直觉相反：三开关只支持一种组合、wd 合并进乘法、eps 不是摆设、det 小≠病态。"},
]

# 事实表
elim_rows = ""
for i, st in enumerate(num["elim_steps"]):
    M = st["matrix"]
    mat_str = " ; ".join("[" + ", ".join(f"{v:.3g}" for v in row) + "]" for row in M)
    kind = f"换行 R{st['rows'][0]}↔R{st['rows'][1]}" if st["kind"] == "swap" else f"R{st['row']} −= ({st['factor']:.3g})·R{st['pivot']}"
    elim_rows += f"<tr><td>{i+1}</td><td>{kind}</td><td style='font-family:var(--mono);font-size:11.5px'>{mat_str}</td></tr>"

tri_rows = "".join(
    f"<tr><td>{st['i']}</td><td style='font-family:var(--mono)'>{st['sum']:.3g}</td><td>{st['diag']:g}</td><td><b>{st['x']:.3g}</b></td></tr>"
    for st in tri["steps"])

factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTE</div>
  <h2>事实表与数值复算</h2>
  <p>教学系统的消元每一步、前代每一行、Hilbert 条件数、flops 计数全部由 scan.py 纯 Python 复算。ggml 测试的 flops 公式从源码注释解析。</p>
</div>
<h3 class="sec">教学系统 <span class="sub">A x = b，解 x=(2,3,−1)</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>步</th><th>行变换</th><th>增广矩阵 [A|b]</th></tr></thead>
<tbody>{elim_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>回代得 x = [{', '.join(f'{v:.4g}' for v in sys3['x'])}]（浮点尾差 &lt;1e-12）。代入原方程逐行验证通过（scan.py assert）。</div>
<h3 class="sec">下三角前代 <span class="sub">与 ggml 内核同公式</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>行 i</th><th>Σ L[i][t]·x[t]</th><th>对角 L[i][i]</th><th>x[i]=(b−Σ)/diag</th></tr></thead>
<tbody>{tri_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>公式 X[i]=(B[i]−sum)/diag 与 {G(OPS,'tri_subst')} 逐字对应。L·x=b 验证通过（scan.py assert）。</div>
<h3 class="sec">条件数与 flops</h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>量</th><th>值</th><th>来源</th></tr></thead>
<tbody>
<tr><td>Hilbert 3×3 κ∞</td><td><code>{num['hilbert']['cond_inf']:.1f}</code></td><td>脚本复算（‖H‖∞·‖H⁻¹‖∞）</td></tr>
<tr><td>三角求解 flops</td><td><code>n(n+1)k·batch</code></td><td>{G(TEST,'tri_flops')}（注释：n(n+1)/2 非零元 × 2 flops × k 列）</td></tr>
<tr><td>默认测试 flops</td><td><code>{num['flops']['cases'][0]['flops']}</code></td><td>n=10,k=3,batch=12</td></tr>
<tr><td>消元 flops（n=3）</td><td><code>{num['gauss_flops_n3']}</code></td><td>Σ 2(n−k)(n−k+1)，脚本复算</td></tr>
</tbody></table></div>
"""

glossary = [
    {"en": "System of Linear Equations", "cn": "线性方程组", "x": "Ax=b：n 个方程 n 个未知数（方阵情形）。"},
    {"en": "Augmented Matrix", "cn": "增广矩阵", "x": "[A|b]：把右端项拼进系数矩阵，行变换一起作用。"},
    {"en": "Gaussian Elimination", "cn": "高斯消元", "x": "保解行变换化上三角，O(2n³/3)。"},
    {"en": "Elementary Row Operations", "cn": "初等行变换", "x": "换行/数乘/倍加，三种都可逆故保解。"},
    {"en": "Pivot", "cn": "主元", "x": "消元每步用来清零的对角元素。不能为 0。"},
    {"en": "Partial Pivoting", "cn": "部分主元", "x": "每步选当前列 |最大| 元素换行做主元，控制误差放大。"},
    {"en": "Back Substitution", "cn": "回代", "x": "上三角系统从最后一行往上逐行解。"},
    {"en": "Forward Substitution", "cn": "前代", "x": "下三角系统从第一行往下逐行解。ggml_solve_tri 的内核。"},
    {"en": "LU Decomposition", "cn": "LU 分解", "x": "A=LU（下三角×上三角），消元的矩阵形式。分解一次多次回代。"},
    {"en": "Column Space", "cn": "列空间", "x": "A 各列的所有线性组合。b 在其中 ⇔ 有解。"},
    {"en": "Rank", "cn": "秩", "x": "线性无关的列数。满秩 ⇔ det≠0 ⇔ 唯一解（方阵）。"},
    {"en": "Inverse Matrix", "cn": "逆矩阵", "x": "AA⁻¹=I。概念工具，工程上几乎不显式计算。"},
    {"en": "Condition Number", "cn": "条件数", "x": "κ=‖A‖‖A⁻¹‖：误差放大率。κ≈10ᵏ 损失约 k 位有效数字。"},
    {"en": "Ill-conditioned", "cn": "病态", "x": "κ 很大：输入的微小扰动引起解的巨大变化。"},
    {"en": "Hilbert Matrix", "cn": "Hilbert 矩阵", "x": "H[i][j]=1/(i+j+1)，著名病态家族。3×3 的 κ∞≈748。"},
    {"en": "Singular", "cn": "奇异", "x": "det=0：不可逆，压扁变换。ggml 用 assert 拒绝零对角。"},
    {"en": "Regularization", "cn": "正则化", "x": "A+λI 把对角抬高、κ 拉低——岭回归的数值视角。"},
    {"en": "Newton's Method", "cn": "牛顿法", "x": "解 H·Δ=−g 的二阶优化。每步一个线性系统。"},
    {"en": "SGD", "cn": "随机梯度下降", "x": "θ←θ−αg：一阶迭代「解」∇L=0。"},
    {"en": "AdamW", "cn": "自适应矩估计+解耦衰减", "x": "矩估计 m,v + 偏差修正 + 逐坐标步长。ggml 默认 α=0.001。"},
    {"en": "Learning Rate", "cn": "学习率", "x": "每步走多远。ggml SGD/AdamW 默认 1e-3。"},
    {"en": "Weight Decay", "cn": "权重衰减", "x": "每步 w←w(1−α·wd)：L2 正则的解耦实现。"},
    {"en": "Moment", "cn": "矩", "x": "梯度的指数滑动平均（m 一阶、v 二阶）。"},
    {"en": "Bias Correction", "cn": "偏差修正", "x": "βʰ=1/(1−βᵗ)：修正矩估计初期的零偏。"},
    {"en": "FLOPs", "cn": "浮点运算数", "x": "一乘一加=2 flops。三角求解 n(n+1)k·batch。"},
    {"en": "RHS", "cn": "右端项", "x": "Ax=b 的 b。多列 B=多个右端项一次解。"},
]

checklist = [
    {"i": "ggml_solve_tri 只支持 left+lower+!uni", "c": "源码支撑", "loc": G(C, "tri_variant"), "n": "GGML_ASSERT(lower && left && !uni)"},
    {"i": "其他变体是 TODO", "c": "注释说明", "loc": G(C, "tri_todo"), "n": "「TODO: support other variants」"},
    {"i": "A 必须方阵、F32、连续", "c": "源码支撑", "loc": GJ(C, "tri_square", "solve_tri"), "n": "构图 assert 链"},
    {"i": "前代公式 X[i]=(B[i]−ΣA[i][t]X[t])/A[i][i]", "c": "源码支撑", "loc": GJ(OPS, "tri_sum", "tri_subst"), "n": "内核 5 行核心"},
    {"i": "零对角 assert 崩溃", "c": "源码支撑", "loc": G(OPS, "tri_zero_assert"), "n": "assert(diag != 0.0f && \"Zero diagonal...\")"},
    {"i": "按列并行：nr=ne02×ne03×k", "c": "源码支撑", "loc": G(OPS, "tri_nr"), "n": "每线程 dr=(nr+nth−1)/nth 列"},
    {"i": "并行单位是列", "c": "注释说明", "loc": G(OPS, "tri_par_comment"), "n": "「we're parallelizing on columns here, so seq x token x column will be the unit」"},
    {"i": "flops=n(n+1)k·batch", "c": "源码支撑", "loc": G(TEST, "tri_flops"), "n": "op_flops 返回值"},
    {"i": "flops 公式的推导", "c": "注释说明", "loc": G(TEST, "tri_flops_cmt"), "n": "「n*(n+1)/2 non-zero elements of lhs, 2 flops each, for each col of rhs」"},
    {"i": "测试对角元 ∈[0.1,1] 避开零", "c": "源码支撑", "loc": G(TEST, "tril_call"), "n": "init_tensor_tril(t, 0.1, 1.0f)"},
    {"i": "避零是刻意的", "c": "注释说明", "loc": G(TEST, "tril_diag_cmt"), "n": "「note: avoid zeros in the diagonal」"},
    {"i": "SGD 更新 w=w·keep−αg，keep=1−α·wd", "c": "源码支撑", "loc": GJ(OPS, "sgd_update", "sgd_keep"), "n": "内核一行"},
    {"i": "SGD 默认 alpha=1e-3, wd=0", "c": "源码支撑", "loc": GJ(OPT, "sgd_alpha", "sgd_wd"), "n": "ggml_opt_get_default_optimizer_params"},
    {"i": "AdamW 默认 α=0.001 β₁=0.9 β₂=0.999 eps=1e-8 wd=0", "c": "源码支撑", "loc": GJ(OPT, "adamw_alpha", "adamw_beta1", "adamw_beta2", "adamw_eps", "adamw_wd"), "n": "同上"},
    {"i": "AdamW 矩更新与偏差修正", "c": "源码支撑", "loc": GJ(OPS, "adamw_m", "adamw_v") + " · " + G(OPT, "beta1h"), "n": "m/v 指数平均；βʰ=1/(1−βᵗ)"},
    {"i": "mnist 用 AdamW+CE 训 30 epoch、5% 验证", "c": "源码支撑", "loc": G("examples/mnist/mnist-train.cpp", "epochs") + " · " + G("examples/mnist/mnist-common.cpp", "adamw_use"), "n": "示例参数"},
    {"i": "教学系统解 x=(2,3,−1)", "c": "源码支撑", "loc": "scan.py 复算", "n": "纯 Python 消元+回代，代入验证 assert；教学数值非源码数据"},
    {"i": "Hilbert 3×3 κ∞≈748", "c": "源码支撑", "loc": "scan.py 复算", "n": "‖H‖∞·‖H⁻¹‖∞ 解析计算"},
    {"i": "三种行变换保解", "c": "推断", "loc": "数学定理", "n": "标准线性代数事实，非源码结论"},
    {"i": "「ggml 不做通用解方程因为用不上」", "c": "推断", "loc": G(C, "tri_todo"), "n": "从算子清单与 TODO 推断定位"},
    {"i": "「三角求解服务于 delta net 递推」", "c": "推断", "loc": "未在源码中确认调用方", "n": "从算子清单推断，未逐一核实调用点"},
    {"i": "ggml 有 LU/求逆/条件数估计算子", "c": "未确认", "loc": "未在源码中确认", "n": "grep 无 lu/inv/gesv/cond；不编造"},
    {"i": "test-backend-ops -o 过滤语法全版本一致", "c": "未确认", "loc": "未在源码中确认", "n": "动手节已提示用 --help 核对"},
]

genNote = f"""
<p>基线：ggml master <code>{gg['commit']}</code>（{gg['date']}，v1.2.0）。
<code>tools/scan.py</code> 解析 {sum(len(v) for v in FACTS['ggml']['anchors'].values())} 个锚点；
消元/前代/Hilbert/flops 数值由脚本纯 Python 复算并 assert 验证。
教学矩阵（3×3 系统、下三角例）是教学设计数值，明确标注非源码数据。
查不到的写「未在源码中确认」。</p>
"""

# 消元步骤给 labs.js 用（单一事实源：scan.py 复算）
elimLab = [{"kind": ("换行 R%d↔R%d" % (st["rows"][0], st["rows"][1])) if st["kind"] == "swap" else ("R%d −= (%.3g)·R%d" % (st["row"], st["factor"], st["pivot"])),
            "M": st["matrix"]} for st in num["elim_steps"]]
elimLab.insert(0, {"kind": "初始", "M": [row[:] + [sys3["b"][i]] for i, row in enumerate(sys3["A"])]})

data = {
    "elimLab": elimLab,
    "triLab": {"L": tri["L"], "b": tri["b"], "x": tri["x"]},
    "meta": {"title": "解方程与消元", "slug": "linalg-solve", "commit": gg["commit"], "date": gg["date"],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": sum(len(v) for v in FACTS["ggml"]["anchors"].values())},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch,
    "modules": modules, "steps": steps,
    "pathLabels": ["完整路径", "关键路径"],
    "animNote": "关键路径 = 建模→选主元→化三角→回代→ggml 内核的骨架步。",
    "structs": structs,
    "structsTitle": "数据结构浏览器：三角求解的家当",
    "structsLead": "solve_tri 张量约定、内核宏展开局部量、优化器参数张量、官方测试结构。行号脚本解析。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」策展。优化器默认值由脚本从 ggml-opt.cpp 解析。",
    "factsHTML": factsHTML,
    "glossary": glossary,
    "glossaryLead": "英文 → 中文 → 一句话。",
    "checklist": checklist,
    "checkLead": "结论级说法逐条可核。教学数值明确标注；没找到证据的不编。",
    "genNote": genNote,
}

out = os.path.join(HERE, "..", "assets", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.__COURSE_DATA__ = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")
print(f"built {out}: {len(steps)} steps, {len(params)} params, {len(glossary)} glossary, {len(checklist)} checks")
