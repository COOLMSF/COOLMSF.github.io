#!/usr/bin/env python3
"""第 0 课 · 从零到矩阵：装配 data.js。
所有行号来自 scan.py 扫描的 facts.json，经 refs.py 逐条校验。
数值例来自 scan.py 的纯 Python 复算（输入先断言存在于源码）。"""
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
VECH = "src/ggml-cpu/vec.h"
SIMD = "src/ggml-cpu/simd-mappings.h"
IMPL = "src/ggml-impl.h"
BLAS = "src/ggml-blas/ggml-blas.cpp"
SIMPLE = "examples/simple/simple-ctx.cpp"
CMAKE = "CMakeLists.txt"
CPUCMAKE = "src/ggml-cpu/CMakeLists.txt"

gg = REPO("ggml")
num = FACTS["numeric"]

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：矩阵是变换", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：一次矩阵乘的 9 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "向量与基：坐标是约定", "group": "四块积木"},
    {"id": "m4", "idx": "04", "nav": "行列式：面积缩放因子", "group": None},
    {"id": "m5", "idx": "05", "nav": "内存布局：ne 与 nb", "group": None},
    {"id": "m6", "idx": "06", "nav": "view 与 transpose：零拷贝", "group": None},
    {"id": "m7", "idx": "07", "nav": "GEMM 内核：点积的三层加速", "group": "落地"},
    {"id": "m8", "idx": "08", "nav": "动手验证与调试", "group": None},
    {"id": "p10", "idx": "10", "nav": "数据结构浏览器", "group": "工具"},
    {"id": "p11", "idx": "11", "nav": "参数手册", "group": None},
    {"id": "p12", "idx": "12", "nav": "事实表与数值复算", "group": None},
    {"id": "p13", "idx": "13", "nav": "术语表", "group": None},
    {"id": "p14", "idx": "14", "nav": "自检清单", "group": None},
]

# ---------------------------------------------------------------- 首页
homeHTML = f"""
<div class="hero">
  <div class="kicker" style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">
    大模型线性代数 · 第 0 课 · ggml {gg['commit']}（v1.2.0）
  </div>
  <h2>从零到矩阵：<br>向量是箭头，矩阵是变换，stride 是读法</h2>
  <p>这是「大模型线代课」系列的地基课，排在三部曲（<a href="/course/linalg-token/index.html">token 之旅</a> /
  <a href="/course/linalg-attention/index.html">Attention</a> / <a href="/course/linalg-svd/index.html">SVD 与量化</a>）之前。
  面向「会 C 和 Linux 命令行，但没接触过<b>向量空间、线性变换、行列式、内存 stride、零拷贝视图</b>」的读者。
  读完你能在大脑里放一张图：一个 <code>float*</code> 怎么被 <code>ne[4]</code>/<code>nb[4]</code> 两组数字「读」成矩阵，
  一次 <code>ggml_mul_mat</code> 怎么从构图走到 SIMD 点积。不改源码，只建立心智模型。</p>
</div>

<h3 class="sec">全景架构图 <span class="sub">每个节点可点击，跳到对应模块</span></h3>
__ARCH__

<h3 class="sec">三十秒版本</h3>
<div class="prose">
<ul>
<li><b>向量就是一串数</b>：C 里的 <code>float v[768]</code>。几何上是一支箭头，代数上是 768 个坐标。没有更多。</li>
<li><b>矩阵就是一台变换机器</b>：吃进一支箭头，吐出一支新箭头。规则只有一条——输出的每个坐标是输入坐标的线性组合（加权求和）。<code>ggml_mul_mat</code> 干的就是这件事（{G(C,'mul_mat_fn')}）。</li>
<li><b>内存里从来没有「矩阵」</b>：只有一段连续的 float。<code>ne[4]</code> 说每维几个元素，<code>nb[4]</code> 说每维走一步跨几个字节——矩阵是这两组数字对内存的「读法」（{G(H,'ne_field')} · {G(H,'nb_field')}）。</li>
<li><b>换读法不搬数据</b>：view/transpose/reshape 只改 ne/nb 元数据，<code>data</code> 指针还指着原地（{G(C,'transpose_nb')}）。真要搬数据的只有 <code>ggml_cont</code>（{G(C,'cont_dup')}）。</li>
<li><b>行列式是面积缩放因子</b>：变换把单位正方形变成平行四边形，面积乘了 |det|。det=0 意味着压扁成一个点/一条线——信息丢了，变换不可逆。这是下一课「解方程」的伏笔。</li>
</ul>
</div>

<h3 class="sec">怎么读这份课程</h3>
<div class="prose">
<p>01–02 建立地图（心智模型 + 主流程动画），03–06 是四块积木（每块都配交互实验台），07–08 落到工程实现与动手验证。
工具区（10–14）是随查随用的手册：数据结构浏览器、参数手册、数值复算表、术语表、自检清单。
每条结论后面都挂着 <code>路径:行号</code> 徽标，点击可复制；行号全部由 <code>tools/scan.py</code> 解析生成，构建期经 <code>refs.py</code> 逐条校验。</p>
</div>
"""

# ---------------------------------------------------------------- 架构图
arch = {
    "viewBox": "0 0 880 430",
    "zones": [
        {"x": 12, "y": 14, "w": 270, "h": 400, "label": "数学层（心智模型）"},
        {"x": 300, "y": 14, "w": 270, "h": 400, "label": "元数据层（ggml_tensor）"},
        {"x": 588, "y": 14, "w": 280, "h": 400, "label": "计算层（CPU 内核）"},
    ],
    "nodes": [
        {"x": 32, "y": 52, "w": 230, "h": 52, "label": "向量 = float 数组", "sub": "箭头 / 坐标", "m": "m3"},
        {"x": 32, "y": 132, "w": 230, "h": 52, "label": "矩阵 = 线性变换", "sub": "输出坐标 = 加权求和", "m": "m1"},
        {"x": 32, "y": 212, "w": 230, "h": 52, "label": "行列式 = 面积缩放", "sub": "det=0 → 压扁不可逆", "m": "m4"},
        {"x": 32, "y": 292, "w": 230, "h": 52, "label": "基 = 坐标的约定", "sub": "换基 = 换读法", "m": "m3"},
        {"x": 320, "y": 52, "w": 230, "h": 52, "label": "ne[4] 形状", "sub": "每维几个元素", "m": "m5"},
        {"x": 320, "y": 132, "w": 230, "h": 52, "label": "nb[4] 步长", "sub": "每维一步几字节", "m": "m5"},
        {"x": 320, "y": 212, "w": 230, "h": 52, "label": "view / transpose", "sub": "零拷贝换元数据", "m": "m6"},
        {"x": 320, "y": 292, "w": 230, "h": 52, "label": "ggml_cont", "sub": "真搬数据（dup）", "m": "m6"},
        {"x": 608, "y": 52, "w": 240, "h": 52, "label": "ggml_mul_mat 构图", "sub": "result = a·bᵀ", "m": "m2"},
        {"x": 608, "y": 132, "w": 240, "h": 52, "label": "图执行 / 线程池", "sub": "graph_compute", "m": "m2"},
        {"x": 608, "y": 212, "w": 240, "h": 52, "label": "分块 + vec_dot", "sub": "16×16 tile", "m": "m7"},
        {"x": 608, "y": 292, "w": 240, "h": 52, "label": "SIMD / BLAS / llamafile", "sub": "三条加速路", "m": "m7"},
        {"x": 320, "y": 360, "w": 230, "h": 42, "label": "动手验证", "sub": "simple-ctx 例程", "m": "m8"},
    ],
    "arrows": [
        {"d": "M147 104 V132", "hot": False},
        {"d": "M147 184 V212", "hot": False},
        {"d": "M262 158 H320", "hot": True},
        {"d": "M435 104 V132", "hot": False},
        {"d": "M435 184 V212", "hot": False},
        {"d": "M435 264 V292", "hot": False},
        {"d": "M550 158 H608", "hot": True},
        {"d": "M728 104 V132", "hot": True},
        {"d": "M728 184 V212", "hot": True},
        {"d": "M728 264 V292", "hot": False},
    ],
    "labels": [
        {"x": 266, "y": 148, "t": "读法"},
        {"x": 556, "y": 148, "t": "喂数据"},
    ],
}

# ---------------------------------------------------------------- 主流程 9 步
steps = [
    {"n": 1, "phase": "备内存", "actor": "ggml_init", "title": "开一块内存池",
     "io": "输入：mem_size 字节预算 → 输出：ggml_context（mem_buffer 指向池子）",
     "why": f"ggml 不用 malloc 满天飞：一个 context 管一大块内存，张量头和数据都从里面切。simple-ctx 的预算 = 数据字节 + 2×张量头开销 + 图开销 + 1024 余量（{G(SIMPLE,'ctx_size')} · {G(SIMPLE,'overhead')}）。",
     "loc": GJ(SIMPLE, "no_alloc_note"), "fast": True,
     "fastNote": "no_alloc=false 时数据直接分配在池里；推理引擎常用 no_alloc=true 把数据交给 backend 管。"},
    {"n": 2, "phase": "备内存", "actor": "ggml_new_tensor_2d", "title": "声明形状，拿到张量头",
     "io": "输入：type=F32, ne0=2, ne1=4 → 输出：ggml_tensor*（ne={2,4,1,1}, nb={4,8,32,32}）",
     "why": f"注意参数顺序是（列数, 行数）——ne[0] 是最内层维度。nb 按公式递推：nb[0]=类型大小 4 字节，nb[1]=nb[0]×ne[0]=8，nb[2]=nb[1]×ne[1]=32（{G(C,'nb_default')} · {G(C,'nb1_calc')}）。数据紧跟在张量头后面：data=(void*)(result+1)。",
     "loc": GJ(C, "new_tensor_impl", "data_after_hdr"), "fast": True,
     "fastNote": "「矩阵」在内存里就是 32 个连续 float + 一个描述怎么读它的头。"},
    {"n": 3, "phase": "备内存", "actor": "memcpy", "title": "把 C 数组灌进去",
     "io": "输入：float matrix_A[8] → 输出：a->data 指向的 8 个 float",
     "why": f"行主序灌入。C 里的「4 行 2 列」在 ggml 语义里是 ne={{2,4}}：一行 2 个元素连续存放，行间跨 nb[1]=8 字节（{G(SIMPLE,'memcpy_a')}）。",
     "loc": G(SIMPLE, "new_a"), "fast": False},
    {"n": 4, "phase": "构图", "actor": "ggml_mul_mat", "title": "登记一次矩阵乘（还没算！）",
     "io": "输入：a(ne={2,4}), b(ne={2,3}) → 输出：result 节点（ne={3,4}，op=GGML_OP_MUL_MAT）",
     "why": f"ggml 是「先构图后执行」：这一步只创建结果张量、把 a/b 挂到 src[0]/src[1]，一个数都没算。形状规则：结果 ne={{a.ne[1], b.ne[1], ...}}，条件是 a.ne[0]==b.ne[0]（内维相等）（{G(C,'can_mul_mat')} · {G(C,'mul_mat_shape')}）。",
     "loc": GJ(C, "mul_mat_fn", "mul_mat_notrans"), "fast": True,
     "fastNote": "语义是 result = a·bᵀ —— b 被隐式转置。这是 ggml 与 numpy 最大的约定差异。"},
    {"n": 5, "phase": "构图", "actor": "ggml_build_forward_expand", "title": "把节点串成计算图",
     "io": "输入：result 节点 → 输出：cgraph（nodes/leafs 数组填好）",
     "why": f"从 result 反向遍历 src 链，把所有依赖收进图里。权重是 leafs（数据不变），中间结果是 nodes（执行时数据会变）（{G(IMPL,'cg_nodes')} · {G(IMPL,'cg_leafs')}）。",
     "loc": GJ(SIMPLE, "new_graph", "expand"), "fast": False},
    {"n": 6, "phase": "执行", "actor": "ggml_graph_compute", "title": "线程池逐节点执行",
     "io": "输入：cgraph + n_threads → 输出：每个 node 的 data 被填上计算结果",
     "why": f"simple-ctx 用单线程（n_threads=1）。每个算子按行数切成 nr/nth 份分给线程，算完 barrier 同步再进下一个节点（{G(CPU,'graph_thread')} · {G(CPU,'graph_compute')}）。",
     "loc": GJ(SIMPLE, "n_threads", "compute"), "fast": True,
     "fastNote": "并行粒度是「行」：每个线程负责结果矩阵的一段行，行与行天然无依赖。"},
    {"n": 7, "phase": "执行", "actor": "mul_mat 分派", "title": "选一条最快的路",
     "io": "输入：src0 类型 / src1 形状 / 编译开关 → 输出：走 tiled、llamafile 或通用分块路径",
     "why": f"分派顺序：先试 tiled 内核；再试 llamafile_sgemm（需 GGML_USE_LLAMAFILE 编译宏，默认 OFF）；都不行落到通用 one_chunk 分块点积。BLAS 后端是另一条路：三个维度都 ≥32 才接管（{G(CPU,'tiled_try')} · {G(CPU,'llamafile_call')} · {G(BLAS,'min_batch')}）。",
     "loc": GJ(CPU, "mul_mat_fwd", "llamafile_if"), "fast": False},
    {"n": 8, "phase": "执行", "actor": "vec_dot", "title": "16×16 分块，逐格点积",
     "io": "输入：a 的一行（2 个 float）+ b 的一行（2 个 float）→ 输出：结果矩阵的一格",
     "why": f"结果的每一格 = 一次点积。one_chunk 按 blck_0=16、blck_1=16 分块提高缓存命中；每格调用 vec_dot——F32 时就是 ggml_vec_dot_f32（{G(CPU,'blck0')} · {G(CPU,'vec_dot_call')} · {G(CPU,'vec_dot_f32_trait')}）。",
     "loc": GJ(CPU, "one_chunk", "blck_comment"), "fast": True,
     "fastNote": "「批量点积」就是 GEMM 的全部：M×N 格，每格 K 次乘加。"},
    {"n": 9, "phase": "执行", "actor": "ggml_vec_dot_f32", "title": "SIMD 一次算 16 个乘加",
     "io": "输入：x[2], y[2] → 输出：s = x₀y₀+x₁y₁（本例 n=2 走标量尾巴）",
     "why": f"ARM NEON 下 GGML_F32_STEP=16：一条 vfmaq_f32 指令同时算 4 个 float 的乘加，4 组累加器轮转，一步 16 个元素；不足一步的尾巴逐个补（{G(SIMD,'f32_step')} · {G(SIMD,'f32x4_fma')} · {G(VEC,'leftovers')}）。没开 GGML_SIMD 则退化为 for 循环逐个乘加（{G(VEC,'scalar_fma')}）。",
     "loc": GJ(VEC, "vec_dot_f32", "simd_if"), "fast": True,
     "fastNote": "「性能高」的实体：不是玄学，是 FMA 指令 + 分块缓存 + 多行并行三件事。"},
]

# ---------------------------------------------------------------- 模块
modules = [
    # m1 心智模型
    {"id": "m1", "tag": "心智模型", "title": "矩阵是变换，不是数表",
     "lead": "把「矩阵」从二维数组的印象里解放出来：它是一台机器，吃向量吐向量。C 数组只是它的存储形式。",
     "analogy": "把向量想成地图上的一个地址（东 2 公里、北 1 公里）。矩阵就是一张「城市改造规划图」：所有地址按同一套规则搬家——原来朝东的箭头，搬完可能朝东北。规则必须是「线性」的：搬家后两点的中点还是搬家后两点的中点，原点永远不动。",
     "defn": "线性变换（Linear Transformation）T: Rⁿ→Rᵐ 满足 T(ax+by)=aT(x)+bT(y)。选定基后，任何线性变换都能写成矩阵 A，T(x)=Ax：输出的第 i 个坐标 = A 第 i 行与 x 的点积。ggml 的约定是 result=a·bᵀ，即 b 的每一行依次与 a 的每一行做点积。",
     "purpose": [
         {"t": "p", "x": f"大模型里的一切「层」都是线性变换加一点非线性：Embedding 是查表（等价 one-hot 乘矩阵），全连接层是 GEMM，Attention 是三次 GEMM 夹一次 softmax。理解了「矩阵=变换」，整个模型就是「向量在一串变换之间流动」。ggml 用最朴素的 C 结构体表达这件事：一个 <code>ggml_tensor</code> 头 + 一段 float 数据（{G(H,'tensor_struct')}）。"},
         {"t": "note", "kind": "src", "x": f"ggml_mul_mat 的形状检查只有一条内维约束：a->ne[0]==b->ne[0]，外加高维可广播。没有「方阵」要求——变换可以从 2 维升到 4 维（{G(C,'can_mul_mat')}）。"},
         {"t": "p", "x": "矩阵乘不满足交换律：先旋转再拉伸 ≠ 先拉伸再旋转。但满足结合律：(AB)C=A(BC)——这是「多层网络可以合并成一个变换」（以及 LoRA 合并权重）的数学根据。"},
     ],
     "files": [
         {"loc": G(H, "tensor_struct"), "what": "ggml_tensor：type/ne/nb/op/src/data，矩阵的全部家当"},
         {"loc": G(C, "mul_mat_fn"), "what": "ggml_mul_mat：登记一次 a·bᵀ"},
         {"loc": G(C, "mul_mat_shape"), "what": "结果形状 {a.ne[1], b.ne[1], b.ne[2], b.ne[3]}"},
         {"loc": G(SIMPLE, "abT_comment"), "what": "官方示例注释：result = a*b^T"},
     ],
     "params": [
         {"name": "ne[0]（内维）", "default": "由调用者给定", "note": "a、b 的 ne[0] 必须相等，否则 assert 崩溃", "loc": G(C, "mul_mat_dim")},
         {"name": "结果 ne", "default": "{a.ne[1], b.ne[1], …}", "note": "行数各取各的，内维被点积消掉", "loc": G(C, "mul_mat_shape")},
     ],
     "flow": [
         f"输入：两个张量 a（ne={{2,4}}）、b（ne={{2,3}}），data 已灌好",
         f"处理：检查内维相等 → 创建结果头（ne={{3,4}}）→ op=MUL_MAT，src 挂 a/b",
         f"输出：一个「待计算」节点。执行时每个结果格 = a 某行 · b 某行",
     ],
     "why": [
         {"t": "p", "x": f"为什么 ggml 约定 b 转置而不是教科书式 A·B？因为权重按「每个输出一行」存储时，a·bᵀ 让两边的点积都沿连续内存走——nb[0] 是最小步长，行内连续对 SIMD 最友好。这是「存储约定服务于访存」的典型设计（{G(C,'mul_mat_notrans')} 要求 a 不能是转置视图，保证 a 行内连续）。"},
         {"t": "note", "kind": "infer", "x": "「b 转置是为了访存连续」是从约束与内核结构推出的动机解释；源码注释没有明说这一句。"},
     ],
     "pitfalls": [
         {"wrong": "ggml_mul_mat(a,b) 就是 numpy 的 a@b", "right": "是 a@b.T。对照官方示例：A 是 4×2、B 是 3×2，结果 3×4（转置结果）。维度对不上时先想这个约定。", "loc": GJ(SIMPLE, "abT_comment", "expected")},
         {"wrong": "矩阵乘可以随便交换顺序", "right": "AB≠BA（一般情况）。但 (AB)C=A(BC)，所以「先把两层权重乘起来再推理」是合法的。", "loc": None},
         {"wrong": "变换必须是方阵", "right": "2 维→4 维完全合法：ne[0] 相等即可，行数自由。升维降维都是矩阵乘。", "loc": G(C, "can_mul_mat")},
     ],
     "labs": [{"id": "transform", "title": "变换实验台：拖动矩阵，看整个平面怎么动",
               "sub": "左边是单位正方形和基向量 e₁ e₂；右边是变换后的样子。矩阵两列就是 e₁ e₂ 的新去处。"}],
     "seq": [],
     },
    # m2 主流程
    {"id": "m2", "tag": "主流程", "title": "一次矩阵乘的 9 步：从 malloc 到 FMA",
     "lead": "以 ggml 官方 simple-ctx 例程为线索：4×2 乘 3×2（转置语义），走完「备内存→构图→执行」全程。这是全系列课程的主流程模板。",
     "analogy": "像餐厅做菜：先租厨房开冰箱（内存池），把菜谱写好贴墙上（构图），最后开火按菜谱顺序做（图执行）。ggml 把「写菜谱」和「做菜」严格分开——写菜谱时一个菜都不做。",
     "defn": "延迟执行（Deferred Execution）：算子调用只登记计算意图（创建结果张量、记录 op 与 src），真正的数值计算发生在 ggml_graph_compute 遍历计算图时。这让引擎有机会做整体优化：内存复用、算子融合、后端分派。",
     "purpose": [
         {"t": "p", "x": f"9 步分成三幕：备内存（1–3）、构图（4–5）、执行（6–9）。下面的动画可以单步、自动播放，也可以切到「关键路径」只看 6 个骨架步。每步都标注了源码位置。"},
         {"t": "note", "kind": "src", "x": f"构图阶段 ggml_mul_mat 只创建结果张量并挂 src 指针，没有任何数值计算——数值计算在 ggml_compute_forward_mul_mat（{G(C,'mul_mat_fn')} · {G(CPU,'mul_mat_fwd')}）。"},
     ],
     "files": [
         {"loc": G(SIMPLE, "no_alloc_note"), "what": "simple-ctx：内存预算与 no_alloc=false"},
         {"loc": G(C, "new_tensor_impl"), "what": "张量创建：nb 递推、data 紧跟头"},
         {"loc": G(C, "build_expand"), "what": "图展开：从结果反向收集依赖"},
         {"loc": G(CPU, "graph_compute"), "what": "图执行入口"},
         {"loc": G(CPU, "mul_mat_fwd"), "what": "mul_mat 前向：三路分派"},
     ],
     "params": [
         {"name": "mem_size", "default": "调用者计算", "note": "数据 + 张量头开销 + 图开销 + 余量；算小了 ggml_new_object 直接 assert", "loc": G(SIMPLE, "ctx_size")},
         {"name": "n_threads", "default": "示例=1；库默认=4", "note": "行级并行的线程数", "loc": G(H, "n_threads")},
     ],
     "flow": [
         "输入：两个 C float 数组（4×2 和 3×2）",
         "处理：内存池 → 张量头 → mul_mat 构图 → 图展开 → 线程池执行 → 分块点积 → SIMD",
         "输出：3×4 结果矩阵，第一行 [60, 55, 50, 110]（与源码注释期望一致，脚本复算）",
     ],
     "why": [
         {"t": "p", "x": f"为什么先构图后执行？三个工程红利：① 内存可以按整张图的峰值需求一次性规划（ggml-alloc）；② 相邻算子可以融合；③ 同一张图可以派给不同后端（CPU/BLAS/Metal/CUDA）。simple-ctx 只用 CPU，但结构与大模型推理完全同构（{G(IMPL,'cgraph')}）。"},
         {"t": "note", "kind": "src", "x": f"图的 nodes 与 leafs 分开存：「tensors with data that can change if the graph is evaluated」vs「tensors with constant data」——注释原话（{G(IMPL,'cg_nodes')} · {G(IMPL,'cg_leafs')}）。"},
     ],
     "pitfalls": [
         {"wrong": "调用 ggml_mul_mat 后立刻读 result->data", "right": "读到的是未初始化的内存。必须 ggml_build_forward_expand + ggml_graph_compute 之后才有数。", "loc": GJ(SIMPLE, "expand", "compute")},
         {"wrong": "内存池大小随便给", "right": "要按公式算：数据字节 + ggml_tensor_overhead()×张量数 + ggml_graph_overhead() + 余量。官方示例逐项累加给你看。", "loc": G(SIMPLE, "overhead")},
     ],
     "labs": [], "seq": [],
     },
    # m3 向量与基
    {"id": "m3", "tag": "积木 1", "title": "向量与基：坐标是约定，不是本质",
     "lead": "向量是箭头，坐标只是「用哪把尺子量」的结果。换基=换坐标系，箭头本身没动——这正是 view/reshape 的数学原型。",
     "analogy": "同一根筷子，用厘米量是 25，用英寸量是 9.8——筷子没变，尺子变了。基（basis）就是尺子：标准基 e₁=(1,0)、e₂=(0,1) 是「厘米」，换成 (1,1)、(1,-1) 就是另一套「英寸」。",
     "defn": "基（Basis）：一组线性无关的向量，空间中任何向量都能唯一表示为它们的线性组合。坐标（Coordinates）就是组合系数。换基矩阵 P 的列是新基向量，新坐标 x' = P⁻¹x。ggml 里 ne/nb 就是「怎么把一段内存读成坐标」的约定。",
     "purpose": [
         {"t": "p", "x": f"为什么这一课要讲基？因为 ggml 的 view/transpose/reshape 本质上都是「换读法不换数据」——和换基是同一个思想：<b>数据不动，解释数据的元数据动</b>。理解了「坐标是约定」，看到 nb[0]=8 的「转置矩阵」就不会慌：内存没变，只是行步长和列步长换了（{G(C,'transpose_nb')}）。"},
         {"t": "p", "x": "点积 a·b = Σaᵢbᵢ 在标准基下有一个漂亮的几何意义：|a||b|cosθ。它度量「方向一致性」——这就是 Attention 用它打分的原因（第 2 课展开）。"},
     ],
     "files": [
         {"loc": G(H, "ne_field"), "what": "ne：每维元素数——「坐标有几个」"},
         {"loc": G(H, "nb_field"), "what": "nb：每维字节步长——「尺子怎么刻度」"},
         {"loc": G(VEC, "vec_dot_f32"), "what": "点积的 F32 实现"},
         {"loc": G(VECH, "vec_add"), "what": "向量加法：逐坐标相加"},
     ],
     "params": [
         {"name": "GGML_MAX_DIMS", "default": "4", "note": "任何张量最多 4 维，ne/nb 定长数组", "loc": G(H, "max_dims")},
     ],
     "flow": [
         "输入：一支箭头（内存里的 n 个 float）",
         "处理：选定基（ne/nb 约定）→ 读出坐标 → 点积/加法逐坐标进行",
         "输出：相似度分数（点积）或新箭头（加法/变换）",
     ],
     "why": [
         {"t": "p", "x": f"为什么 ggml 把维度定死为 4 而不是动态数组？定长数组让张量头是 POD、可以整体 memcpy、大小可静态计算（GGML_TENSOR_SIZE=sizeof），内存池切分无需额外间接层。B/T/H/C 四个字母恰好装满 4 维（{G(H,'max_dims')} · {G(H,'tensor_size')}）。"},
         {"t": "note", "kind": "infer", "x": "「定长是为了 POD 与池分配」是从 struct 布局与 new_object 用法推出的动机；源码未明说。"},
     ],
     "pitfalls": [
         {"wrong": "坐标变了=数据变了", "right": "换基/换读法只动元数据。ggml 的 view 系列 data 指针不变，只有 cont 真拷贝。", "loc": G(C, "view_data")},
         {"wrong": "点积大=意思相近", "right": "点积=|a||b|cosθ，长度也掺和。要纯方向用余弦相似度（除以两个模长）。", "loc": None},
     ],
     "labs": [{"id": "basis", "title": "换基实验台：同一支箭头，两套坐标",
               "sub": "拖动箭头或旋转第二套基，观察坐标读数变化——箭头（数据）从未动过。"}],
     "seq": [],
     },
    # m4 行列式
    {"id": "m4", "tag": "积木 2", "title": "行列式：变换的面积缩放因子",
     "lead": "det 不是「一个难算的数」，是「这台变换机器把面积放大/缩小了几倍」。det=0 = 压扁 = 不可逆——下一课解方程的生死线。",
     "analogy": "把变换想成压面机：单位正方形的面片进去，出来是平行四边形。det=5 就是面积变 5 倍；det=0.5 压薄一半；det=0 直接压成一条线——面片没了，你永远无法从一条线恢复出原来的面片。",
     "defn": "行列式（Determinant）：2×2 时 det=[[a,b],[c,d]]=ad−bc，几何上是两列向量张成的平行四边形的有向面积。|det| 是面积缩放因子；符号表示是否翻转定向。det=0 ⇔ 列向量线性相关 ⇔ 变换不可逆 ⇔ Ax=b 无唯一解。",
     "purpose": [
         {"t": "p", "x": f"数值例（脚本复算）：M=[[2,1],[1,3]]，det=2×3−1×1={num['det_example']['det']}。单位正方形面积 1 → 变换后面积 5。在实验台里拖矩阵元素，看面积读数实时变化。"},
         {"t": "p", "x": "为什么大模型课要讲 det？两个伏笔：① 解方程课——高斯消元的每一步都在保持 det 不变（倍加行变换），主元乘积=det；② SVD 课——奇异值乘积=|det|，「秩」就是没被压扁的方向数。"},
         {"t": "note", "kind": "warn", "x": f"ggml 没有行列式算子（未在源码中确认存在 ggml_det）。本课的 det 是纯数学教学 + 脚本复算，不指认不存在的函数。ggml 有的是 ggml_solve_tri（下三角求解），它 assert 对角元非零——正是 det≠0 的局部体现（{G(OPS,'tri_zero_assert')}）。"},
     ],
     "files": [
         {"loc": G(OPS, "tri_zero_assert"), "what": "对角元为零直接 assert——「不可逆」在代码里的样子"},
         {"loc": G(C, "tri_square"), "what": "求解要求方阵：ne[0]==ne[1]"},
     ],
     "params": [],
     "flow": [
         "输入：2×2 矩阵（四个滑块）",
         "处理：det=ad−bc；单位正方形四角各乘 M",
         "输出：平行四边形 + 面积读数 + 可逆性判定",
     ],
     "why": [
         {"t": "p", "x": "为什么用「有向」面积？翻转（det<0）意味着定向反了——镜面反射。连续变形中 det 从正到负必须穿过 0，那一刻变换不可逆。这解释了「病态矩阵」为什么危险：det 接近 0，数值上接近平凡。"},
     ],
     "pitfalls": [
         {"wrong": "det 大 = 矩阵「重要」", "right": "det 只是体积缩放。 diag(1000, 0.001) 的 det=1，但它把一个方向拉伸千倍、另一个压缩千倍——条件数巨大，数值上很危险。", "loc": None},
         {"wrong": "det=0 只是「解不出来」", "right": "是无唯一解：可能无解也可能无穷多解。几何上输出被压到低维，信息不可恢复。", "loc": None},
     ],
     "labs": [{"id": "det", "title": "行列式实验台：压面机",
               "sub": "拖 a b c d 四个元素，看单位正方形被变换成什么、面积（|det|）是多少。试试把两列拖成同方向。"}],
     "seq": [],
     },
    # m5 内存布局
    {"id": "m5", "tag": "积木 3", "title": "内存布局：ne 说形状，nb 说步长",
     "lead": "内存里只有一维的 float 流。「矩阵」是 ne[4]+nb[4] 这八个数字强加给它的读法。看懂 nb 递推公式，就看懂了 ggml 的一半。",
     "analogy": "一卷电影胶片（连续内存）：ne 说「每帧几行几列」，nb 说「换行跳几格、换帧跳几格」。同一卷胶片，改一下跳格规则，就能按不同尺寸「放映」——胶片本身一格没动。",
     "defn": "步长（Stride）：nb[i] = 沿第 i 维走一步跨越的字节数。连续（contiguous）布局满足 nb[0]=类型大小、nb[i]=nb[i−1]×ne[i−1]。ggml 维度顺序与 C 相反：ne[0] 是最内层（C 的最后一维）。",
     "purpose": [
         {"t": "p", "x": f"源码注释给出了完整递推公式（原话）：「{GT(H,'nb_comment1')}」「{GT(H,'nb_comment2')}」「{GT(H,'nb_comment3')}」（{G(H,'nb_comment1')}）。F32 的 4 行 2 列（ne={{2,4,1,1}}）：nb={{4,8,32,32}}——行内一步 4 字节，换行一步 8 字节。"},
         {"t": "tbl", "head": ["维度 i", "ne[i]", "nb[i]（F32, 2×4）", "含义"],
          "rows": [["0", "2", "4", "行内相邻元素：1 个 float"],
                   ["1", "4", "8", "换行：跳过一行 2 个 float"],
                   ["2", "1", "32", "换「面」：跳过整个 2×4"],
                   ["3", "1", "32", "换「体」：同上"]]},
         {"t": "note", "kind": "src", "x": f"创建时 nb 为 NULL 就按连续公式递推；view 带自定义 nb 则原样照抄——「a view built with strides takes them from the caller, any other tensor is contiguous」（注释原话，{G(C,'nb_default')}）。"},
         {"t": "p", "x": f"数据紧跟张量头：data = (void*)(result+1)，一次分配同时拿到头和数据（{G(C,'data_after_hdr')}）。这就是为什么内存预算要加 ggml_tensor_overhead()。"},
     ],
     "files": [
         {"loc": G(H, "ne_field"), "what": "ne[GGML_MAX_DIMS]：number of elements"},
         {"loc": G(H, "nb_field"), "what": "nb[GGML_MAX_DIMS]：stride in bytes"},
         {"loc": G(C, "nb_default"), "what": "连续布局递推：nb[0]=type_size"},
         {"loc": G(C, "nb1_calc"), "what": "nb[1]=nb[0]×(ne[0]/blck_size)——量化块修正"},
         {"loc": G(C, "contig_m_n"), "what": "连续性判定：逐维核对 nb 是否等于期望步长"},
         {"loc": G(C, "type_size"), "what": "ggml_type_size：F32=4 字节"},
     ],
     "params": [
         {"name": "nb[0]", "default": "ggml_type_size(type)", "note": "F32=4；量化类型=块大小。nb[0]≠元素大小时行内都不连续", "loc": G(C, "nb_default")},
         {"name": "GGML_MEM_ALIGN", "default": "16（通用平台）", "note": "内存池对齐，SIMD load 的前提", "loc": G(H, "mem_align16")},
     ],
     "flow": [
         "输入：一段 32 字节的 float[8]",
         "处理：ne={2,4} 说 2 列 4 行；nb={4,8} 说行内跨 4、换行跨 8",
         "输出：「矩阵」视图。元素 (i,j) 的地址 = data + j×nb[1] + i×nb[0]",
     ],
     "why": [
         {"t": "p", "x": f"为什么用字节步长而不是元素步长？因为量化类型一个「元素」不是整数个字节（Q4_0 是 4bit），字节是唯一通用单位。nb[1] 公式里的 /ggml_blck_size(type) 就是块修正（{G(C,'nb1_calc')}）。"},
         {"t": "p", "x": f"为什么维度顺序与 C 相反？ne[0] 最内层让「行」永远是连续方向，vec_dot 沿 ne[0] 走 SIMD 最顺。C 的 a[4][2] 里 2 是最内层——ggml 把它放 ne[0]（{G(SIMPLE,'new_a')}：参数顺序 cols_A, rows_A）。"},
     ],
     "pitfalls": [
         {"wrong": "ne={4,2} 表示 4 行 2 列", "right": "ggml 里 ne[0]=4 是「行内 4 个元素」，即 2 行 4 列（C 视角）。读 ggml 代码先把 ne 倒过来念。", "loc": G(SIMPLE, "new_a")},
         {"wrong": "nb 只是「优化细节」可以忽略", "right": "nb 是语义本身：transpose 后 nb[0]=8≠4，很多算子 assert nb00==sizeof(float) 直接拒收。debug 形状错误必看 nb。", "loc": G(CPU, "mul_mat_fwd")},
     ],
     "labs": [{"id": "stride", "title": "stride 实验台：一段内存，三种读法",
               "sub": "16 个 float 的内存条。切换 2×8 / 8×2 / 转置视图，看同一格内存被读成不同行列。点内存格子看地址计算。"}],
     "seq": [],
     },
    # m6 view
    {"id": "m6", "tag": "积木 4", "title": "view 与 transpose：零拷贝的换读法",
     "lead": "transpose 不搬一个字节：它只是把 ne[0]/ne[1] 互换、nb[0]/nb[1] 互换。真拷贝的是 cont。分清这两者，就分清了 ggml 里 90% 的「形状操作」。",
     "analogy": "一副扑克牌摆成 4 行 2 列。transpose 不是重新洗牌，是你歪着头看：原来的「行」现在读成「列」。牌（数据）一张没动，动的是你的读法（ne/nb）。cont 才是真的把牌按新顺序重摆一遍。",
     "defn": "视图（View）：共享源张量数据、仅元数据不同的张量。ggml_tensor 的 view_src/view_offs 字段记录「我是谁的第几字节起的视图」。视图的视图会被扁平化：直接指向最初的源。",
     "purpose": [
         {"t": "p", "x": f"transpose 的全部实现就是交换两对数字：ne[0]↔ne[1]、nb[0]↔nb[1]，然后 op=GGML_OP_TRANSPOSE（{G(C,'transpose')} · {G(C,'transpose_ne')} · {G(C,'transpose_nb')}）。permute 同理：axis 数组决定 ne/nb 怎么重排（{G(C,'permute_ne')} · {G(C,'permute_nb')}）。"},
         {"t": "p", "x": f"view_2d 允许自定义行步长 nb1——从大矩阵里「抠」一个小矩阵不拷贝：结果 data = 源 data + offset，行步长还是源的行步长（{G(C,'view2d')} · {G(C,'view2d_nb')}）。数值例：从 2×4 的 A 里抠第 1、2 行，offset=8 字节，读到 [5,1,4,2]（脚本从源码数组复算）。"},
         {"t": "note", "kind": "src", "x": f"视图安全边界有 assert 兜底：view_size + view_offs ≤ ggml_nbytes(view_src)——视图不能越出源张量的字节范围（{G(C,'view_bounds')}）。视图的视图会折叠：view_offs 累加、view_src 指向根（{G(C,'view_flatten')}）。"},
         {"t": "p", "x": f"cont 才是真拷贝：ggml_cont_impl 调 ggml_dup_tensor 开新内存，执行时走 ggml_compute_forward_dup 逐行搬运（{G(C,'cont_dup')} · {G(OPS,'cont_fwd')}）。"},
     ],
     "files": [
         {"loc": G(H, "view_src"), "what": "view_src：视图的源张量"},
         {"loc": G(H, "view_offs"), "what": "view_offs：从源的第几字节开始"},
         {"loc": G(C, "transpose"), "what": "transpose：交换 ne/nb 前两维"},
         {"loc": G(C, "view2d"), "what": "view_2d：带步长的窗口"},
         {"loc": G(C, "view_flatten"), "what": "视图的视图扁平化到根"},
         {"loc": G(C, "cont_impl"), "what": "cont：dup 新内存，真拷贝"},
         {"loc": G(OPS, "cont_fwd"), "what": "cont 执行 = dup 搬运"},
     ],
     "params": [
         {"name": "view offset", "default": "字节单位", "note": "view_1d/2d 的 offset 是字节不是元素——F32 要 ×4", "loc": G(C, "view1d")},
         {"name": "view nb1", "default": "调用者给定", "note": "view_2d 的行步长；抠窗口时传源矩阵的 nb[1]", "loc": G(C, "view2d_nb")},
     ],
     "flow": [
         "输入：源张量 a（ne={2,4}, nb={4,8,32,32}）",
         "处理：transpose → ne={4,2}, nb={8,4,32,32}；data 指针原样",
         "输出：转置视图。此时 nb[0]=8≠4 → 行内不连续 → mul_mat 的 a 位置拒收",
     ],
     "why": [
         {"t": "p", "x": f"为什么 reshape 要求源连续而 view_2d 不要求？reshape 把多维压平重排，只有连续内存才能保证「压平后顺序不变」（{G(C,'reshape_contig')}）；view_2d 保留步长语义，跳着读也自洽——但它 assert 源 nb[0]==元素大小，即行内必须连续（{G(C,'view_assert_nb0')}）。"},
         {"t": "note", "kind": "src", "x": f"带步长 view 的前提（注释原话）：「a strided view counts its strides from elements that are contiguous along dim 0 of its source」（{G(C,'view_impl')}）。"},
     ],
     "pitfalls": [
         {"wrong": "transpose 会拷贝数据，很慢", "right": "O(1) 元数据操作。慢的是 transpose 之后接 cont 或接不支持非连续输入的算子。", "loc": G(C, "transpose_nb")},
         {"wrong": "view 的 offset 是元素个数", "right": "是字节。F32 下第 2 个元素起 = offset 8。搞错会读到半个 float 的错位数据。", "loc": G(C, "view1d")},
         {"wrong": "reshape 随便用", "right": "源不连续时 assert 崩溃。先 cont 再 reshape——这就是 PyTorch contiguous() 的 ggml 版。", "loc": G(C, "reshape_contig")},
     ],
     "labs": [{"id": "view", "title": "零拷贝实验台：transpose 前后对比内存",
               "sub": "同一段 8 个 float。左边按 ne={2,4} 读，右边按转置 ne={4,2} 读。注意内存条完全相同，变的只有 nb。"}],
     "seq": [],
     },
    # m7 GEMM 内核
    {"id": "m7", "tag": "工程", "title": "GEMM 内核：点积的三层加速",
     "lead": "「ggml 性能高」不是空话。拆开看是三件具体的事：16×16 分块吃缓存、SIMD 一条指令 16 个乘加、大矩阵交给 BLAS。每件事都有源码坐标。",
     "analogy": "搬砖上楼： naive 是一块一块搬（标量循环）；聪明人一次抱 16 块（SIMD）；再聪明点先把砖堆到楼梯口再搬（分块缓存）；量特别大时直接叫吊车（BLAS）。",
     "defn": "GEMM（General Matrix Multiply）：C=αAB+βC 的通用矩阵乘。ggml 的 F32 路径：one_chunk 按 16×16 tile 遍历结果格，每格一次 vec_dot；vec_dot 内部按 GGML_F32_STEP=16 展开 SIMD。",
     "purpose": [
         {"t": "p", "x": f"<b>第一层：分块。</b>one_chunk 用 blck_0=16、blck_1=16 的 tile 遍历（注释原话「block-tiling attempt」），让 src0 的 16 行和 src1 的 16 行在 L1 缓存里反复复用，而不是每格都从头扫内存（{G(CPU,'blck0')} · {G(CPU,'blck_comment')}）。还有 float tmp[32] 中转数组避免伪共享（注释：「attempt to reduce false-sharing」，{G(CPU,'false_share')}）。"},
         {"t": "p", "x": f"<b>第二层：SIMD。</b>ARM NEON 下 GGML_F32_STEP=16、GGML_F32_EPR=4：GGML_F32_VEC_FMA 宏展开为 vfmaq_f32——一条指令 4 个 float 乘加，4 组累加器（GGML_F32_ARR=STEP/EPR=4）轮转，一步 16 元素（{G(SIMD,'f32_step')} · {G(SIMD,'f32x4_fma')} · {G(SIMD,'vec_fma_alias')}）。尾巴不足 16 个逐元素补（{G(VEC,'leftovers')}）。未定义 GGML_SIMD 时整个函数退化为标量 for 循环（{G(VEC,'scalar_cmt')} · {G(VEC,'scalar_fma')}）。"},
         {"t": "p", "x": f"<b>第三层：BLAS。</b>三个维度都 ≥32（min_batch=32，注释「BLAS usually is only faster for large matrices」）且连续、F32 时，BLAS 后端接管，调 cblas_sgemm（{G(BLAS,'min_batch')} · {G(BLAS,'blas_comment')} · {G(BLAS,'sgemm_call')}）。小矩阵走 CPU 快路径——注释原话「default back to CPU fast path」（{G(BLAS,'cpu_fallback')}）。"},
         {"t": "note", "kind": "src", "x": f"条件编译实际展开：GGML_USE_LLAMAFILE 由 CMake 选项 GGML_LLAMAFILE 控制，默认 OFF（{G(CMAKE,'llamafile_off')} · {G(CPUCMAKE,'llamafile_def')}）——所以默认构建里 llamafile_sgemm 分支整段不编译。GGML_BLAS 在 Apple 平台默认 ON、vendor=Apple（Accelerate），其他平台默认 OFF（{G(CMAKE,'apple_blas')} · {G(CMAKE,'else_blas_off')}）。"},
     ],
     "files": [
         {"loc": G(CPU, "one_chunk"), "what": "通用分块点积内核"},
         {"loc": G(CPU, "blck0"), "what": "blck_0=16：tile 尺寸"},
         {"loc": G(CPU, "vec_dot_f32_trait"), "what": "F32 的 vec_dot 函数指针注册"},
         {"loc": G(VEC, "vec_dot_f32"), "what": "F32 点积：SIMD/标量双路"},
         {"loc": G(SIMD, "f32x4_fma"), "what": "宏展开：GGML_F32x4_FMA → vfmaq_f32"},
         {"loc": G(BLAS, "mul_mat"), "what": "BLAS 后端 mul_mat"},
         {"loc": G(BLAS, "supports_op"), "what": "BLAS 接管条件判定"},
     ],
     "params": [
         {"name": "blck_0 / blck_1", "default": "16 / 16", "note": "结果格分块尺寸，缓存复用粒度", "loc": G(CPU, "blck0")},
         {"name": "GGML_F32_STEP", "default": "16（NEON）", "note": "SIMD 一步处理的元素数", "loc": G(SIMD, "f32_step")},
         {"name": "min_batch", "default": "32", "note": "BLAS 接管的最小维度；注释承认「TODO: find the optimal value」", "loc": GJ(BLAS, "min_batch", "min_batch_todo")},
         {"name": "GGML_LLAMAFILE", "default": "OFF", "note": "llamafile sgemm 编译开关", "loc": G(CMAKE, "llamafile_opt")},
         {"name": "GGML_BLAS", "default": "Apple=ON / 其他=OFF", "note": "BLAS 后端编译开关", "loc": G(CMAKE, "blas_option")},
     ],
     "flow": [
         "输入：src0（权重，可能量化）、src1（激活，F32）",
         "处理：tiled? → llamafile?（默认不编译）→ one_chunk 16×16 分块 → vec_dot SIMD；大矩阵走 BLAS sgemm",
         "输出：dst 每格 = 一次 K 维点积；F32×F32 时与手写 for 循环逐位一致",
     ],
     "why": [
         {"t": "p", "x": f"为什么 src1 类型不对要先转换？vec_dot 是「类型对」的函数（如 q4_0×q8_0），src1 必须先 from_float 成对的类型（{G(CPU,'src1_convert')}）。这就是量化推理「权重不解压、激活量化到 8bit」的实现基础——第 3 课展开。"},
         {"t": "note", "kind": "infer", "x": "「16×16 是对 L1 缓存与寄存器数的折中」是推断；源码只写了 block-tiling attempt，没给数值依据。"},
     ],
     "pitfalls": [
         {"wrong": "BLAS 一定比 CPU 内核快", "right": "小矩阵（任一维 <32）BLAS 反而慢，ggml 明确让它走 CPU 快路径。decode 阶段 batch=1 的 GEMV 正是这种情况。", "loc": GJ(BLAS, "min_batch", "cpu_fallback")},
         {"wrong": "GGML_SIMD 是运行时开关", "right": "编译期宏。二进制里只有一条路：要么 SIMD 要么标量，运行时不切换。", "loc": G(VEC, "simd_if")},
         {"wrong": "性能高=算法先进", "right": "算法还是 O(MNK) 的朴素点积。快在常数：FMA 指令、缓存分块、多线程行并行。渐近复杂度没变。", "loc": G(CPU, "one_chunk")},
     ],
     "labs": [{"id": "gemm", "title": "GEMM 实验台：点一格，看那次点积",
               "sub": "4×2 · 3×2（simple-ctx 原题）。点结果矩阵任意一格，高亮参与点积的两行，逐项列出乘加过程。"}],
     "seq": [],
     },
    # m8 动手
    {"id": "m8", "tag": "落地", "title": "动手验证：三条命令建立肌肉记忆",
     "lead": "读懂 ≠ 会用。跑一遍官方 simple-ctx，打印 ne/nb，亲手做一次 view——十分钟把本课焊进肌肉记忆。",
     "analogy": "学游泳看再多视频也要下水。simple-ctx 就是浅水区：不到 130 行，包含本课全部概念。",
     "defn": "验证驱动学习：每个心智模型都配一个可运行的最小实验。预期输出写在源码注释里，跑出来对得上，模型才算建立。",
     "purpose": [
         {"t": "h", "x": "实验 1：编译并跑 simple-ctx"},
         {"t": "p", "x": f"<code>cd ~/git/ggml && cmake -B build && cmake --build build -j --target simple-ctx && ./build/bin/simple-ctx</code><br>预期输出（源码注释原话）：「[ 60.00 55.00 50.00 110.00 / 90.00 54.00 54.00 126.00 / 42.00 29.00 28.00 64.00 ]」（{G(SIMPLE,'expected')}）。本课 12 节的数值复算表与它逐位一致。"},
         {"t": "h", "x": "实验 2：打印 ne/nb 看「读法」"},
         {"t": "p", "x": f"在 compute() 前加两行 printf：<code>printf(\"a: ne=%lld,%lld nb=%zu,%zu\\n\", model.a->ne[0], model.a->ne[1], model.a->nb[0], model.a->nb[1]);</code> 对 b 同理。验证 ne={{2,4}}/{{2,3}}、nb={{4,8}}/{{4,8}}。再对 result 打印，验证 ne={{3,4}}（{G(C,'mul_mat_shape')}）。"},
         {"t": "h", "x": "实验 3：transpose 后打印 data 指针"},
         {"t": "p", "x": f"<code>struct ggml_tensor *at = ggml_transpose(model.ctx, model.a); printf(\"%p %p\\n\", model.a->data, at->data);</code>——两个指针相同，零拷贝实锤（{G(C,'transpose')}）。再打印 at->nb[0]，是 8 不是 4。"},
         {"t": "note", "kind": "warn", "x": "构建目标名以 examples/simple/CMakeLists.txt 为准；若你的 ggml 版本目标名不同，用 cmake --build build --target help 查。未在源码中确认所有平台的二进制输出路径一致。"},
     ],
     "files": [
         {"loc": G(SIMPLE, "rows_A"), "what": "实验数据：4×2 与 3×2"},
         {"loc": G(SIMPLE, "expected"), "what": "预期输出（注释）"},
         {"loc": G(C, "transpose"), "what": "实验 3 用的 transpose"},
     ],
     "params": [],
     "flow": ["输入：本课三个实验", "处理：编译 → 运行 → 对照预期", "输出：ne/nb/零拷贝三个概念的肌肉记忆"],
     "why": [
         {"t": "p", "x": "为什么选 simple-ctx 而不是大模型？它是 ggml 官方最小可运行例程，去掉了一切与本课无关的概念（量化、后端调度、KV cache），认知负担最小。"},
     ],
     "pitfalls": [
         {"wrong": "跑通了就算学会了", "right": "试着预测：把 rows_A 改成 5 会怎样？ne/nb 怎么变？结果形状怎么变？能预测再跑，才是真懂。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
]

# ---------------------------------------------------------------- 数据结构
def tensor_fields():
    """从 facts 锚点生成 ggml_tensor 字段表（行号脚本解析）"""
    A = FACTS["ggml"]["anchors"][H]
    spec = [
        ("type", "enum ggml_type", "元素类型（F32/Q4_0/…）", "tensor_struct", 1),
        ("buffer", "struct ggml_backend_buffer *", "后端缓冲（CPU 路径可为 NULL）", "tensor_struct", 2),
        ("ne[4]", "int64_t[GGML_MAX_DIMS]", "每维元素数", "ne_field", 0),
        ("nb[4]", "size_t[GGML_MAX_DIMS]", "每维字节步长", "nb_field", 0),
        ("op", "enum ggml_op", "产生本张量的算子", "op_field", 0),
        ("op_params", "int32_t[64/4]", "算子参数（int32 对齐）", "op_field", 2),
        ("flags", "int32_t", "GGML_TENSOR_FLAG_PARAM 等", "op_field", 4),
        ("src[10]", "ggml_tensor*[GGML_MAX_SRC]", "输入张量（计算图边）", "src_field", 0),
        ("view_src", "ggml_tensor *", "视图的源", "view_src", 0),
        ("view_offs", "size_t", "视图字节偏移", "view_offs", 0),
        ("data", "void *", "数据指针（视图共享源）", "data_field", 0),
        ("name[64]", "char[GGML_MAX_NAME]", "调试名", "name_field", 0),
    ]
    fields = []
    for name, ty, note, key, off in spec:
        fields.append({"name": name, "type": ty, "comment": note,
                       "line": A[key]["line"] + off})
    return fields


structs = [
    {"name": "ggml_tensor", "loc": G(H, "tensor_struct"), "kind": "struct",
     "note": "矩阵的全部家当：形状 ne、步长 nb、算子 op、输入 src、数据 data。视图靠 view_src/view_offs 共享数据。",
     "fields": tensor_fields()},
    {"name": "ggml_context", "loc": G(C, "ctx_struct"), "kind": "struct",
     "note": "内存池：mem_buffer 一大块，张量头+数据从里面顺序切。no_alloc=true 时只分配头。",
     "fields": [
         {"name": "mem_size", "type": "size_t", "comment": "池子总字节", "line": FACTS["ggml"]["anchors"][C]["ctx_mem_size"]["line"]},
         {"name": "mem_buffer", "type": "void *", "comment": "池子指针", "line": FACTS["ggml"]["anchors"][C]["ctx_mem_size"]["line"] + 1},
         {"name": "no_alloc", "type": "bool", "comment": "true=数据不在此分配", "line": FACTS["ggml"]["anchors"][C]["ctx_no_alloc"]["line"]},
         {"name": "n_objects", "type": "int", "comment": "已分配对象数", "line": FACTS["ggml"]["anchors"][C]["ctx_no_alloc"]["line"] + 2},
     ]},
    {"name": "ggml_cgraph", "loc": G(IMPL, "cgraph"), "kind": "struct",
     "note": "计算图：nodes（会变的数据）与 leafs（常量）分开，grads/grad_accs 给反向传播用（第 4 课展开）。",
     "fields": [
         {"name": "size", "type": "int", "comment": "容量", "line": FACTS["ggml"]["anchors"][IMPL]["cg_size"]["line"]},
         {"name": "nodes", "type": "ggml_tensor **", "comment": "执行时数据会变的张量", "line": FACTS["ggml"]["anchors"][IMPL]["cg_nodes"]["line"]},
         {"name": "grads", "type": "ggml_tensor **", "comment": "nodes 的梯度输出", "line": FACTS["ggml"]["anchors"][IMPL]["cg_grads"]["line"]},
         {"name": "grad_accs", "type": "ggml_tensor **", "comment": "梯度累加器", "line": FACTS["ggml"]["anchors"][IMPL]["cg_grad_accs"]["line"]},
         {"name": "leafs", "type": "ggml_tensor **", "comment": "常量张量（权重/输入）", "line": FACTS["ggml"]["anchors"][IMPL]["cg_leafs"]["line"]},
     ]},
    {"name": "ne/nb 实例：simple-ctx 的 a", "loc": G(SIMPLE, "new_a"), "kind": "实例",
     "note": "F32，C 视角 4 行 2 列。脚本按源码递推公式复算。",
     "fields": [
         {"name": "ne", "type": "{2, 4, 1, 1}", "comment": "行内 2 个，共 4 行", "line": FACTS["ggml"]["anchors"][SIMPLE]["new_a"]["line"]},
         {"name": "nb", "type": "{4, 8, 32, 32}", "comment": "字节步长：4/8/32/32", "line": FACTS["ggml"]["anchors"][C]["nb1_calc"]["line"]},
         {"name": "data", "type": "float[8] = {2,8,5,1,4,2,8,6}", "comment": "行主序，从源码数组解析", "line": FACTS["ggml"]["anchors"][SIMPLE]["matrix_A"]["line"]},
     ]},
]

# ---------------------------------------------------------------- 参数手册
params = [
    {"n": "GGML_MAX_DIMS", "c": "形状", "d": "4", "x": "张量最大维度。ne/nb 是定长 4 数组，B/T/H/C 恰好装满。", "I": 3, "F": 1, "T": True, "loc": G(H, "max_dims")},
    {"n": "nb[0]", "c": "布局", "d": "ggml_type_size(type)（F32=4）", "x": "行内字节步长。≠元素大小意味着行内不连续，多数算子拒收。", "I": 3, "F": 2, "T": True, "loc": G(C, "nb_default")},
    {"n": "nb[1]", "c": "布局", "d": "nb[0]×(ne[0]/blck_size)", "x": "行步长。量化类型要除以块大小——4bit 元素不是整字节。", "I": 3, "F": 2, "T": True, "loc": G(C, "nb1_calc")},
    {"n": "view offset", "c": "视图", "d": "字节单位", "x": "view_1d/2d 的偏移是字节不是元素。F32 第 2 个元素=offset 8。", "I": 2, "F": 3, "T": True, "loc": G(C, "view1d")},
    {"n": "view_2d nb1", "c": "视图", "d": "调用者给定", "x": "抠窗口时传源矩阵行步长，否则读出错位数据。", "I": 2, "F": 2, "T": True, "loc": G(C, "view2d_nb")},
    {"n": "mem_size", "c": "内存", "d": "按公式累加", "x": "数据+头开销+图开销+余量。算小了 new_object assert。", "I": 3, "F": 2, "T": False, "loc": G(SIMPLE, "ctx_size")},
    {"n": "no_alloc", "c": "内存", "d": "false（legacy API）", "x": "true 时只分配张量头，数据交给 backend。推理引擎常用。", "I": 2, "F": 2, "T": True, "loc": G(SIMPLE, "no_alloc_note")},
    {"n": "GGML_MEM_ALIGN", "c": "内存", "d": "16（通用）/4（32位 wasm）/8（64位 wasm）", "x": "池对齐。条件编译按平台展开，SIMD load 的前提。", "I": 1, "F": 1, "T": False, "loc": G(H, "mem_align16")},
    {"n": "n_threads", "c": "执行", "d": "GGML_DEFAULT_N_THREADS=4", "x": "行级并行线程数。simple-ctx 用 1。", "I": 2, "F": 3, "T": False, "loc": G(H, "n_threads")},
    {"n": "GGML_DEFAULT_GRAPH_SIZE", "c": "执行", "d": "2048", "x": "ggml_new_graph 默认节点容量。大模型图远超它，用 custom。", "I": 2, "F": 1, "T": False, "loc": G(H, "graph_size")},
    {"n": "blck_0 / blck_1", "c": "内核", "d": "16 / 16", "x": "GEMM 结果格分块。缓存复用粒度，不是可调参数（写死）。", "I": 2, "F": 1, "T": True, "loc": G(CPU, "blck0")},
    {"n": "GGML_F32_STEP", "c": "内核", "d": "16（NEON）", "x": "SIMD 一步元素数=ARR×EPR=4×4。编译期定死。", "I": 2, "F": 1, "T": False, "loc": G(SIMD, "f32_step")},
    {"n": "min_batch", "c": "内核", "d": "32", "x": "BLAS 接管最小维度。注释自认 TODO: find the optimal value。", "I": 2, "F": 1, "T": True, "loc": GJ(BLAS, "min_batch", "min_batch_todo")},
    {"n": "GGML_BLAS", "c": "构建", "d": "Apple=ON，其他=OFF", "x": "BLAS 后端开关。macOS 默认走 Accelerate。", "I": 2, "F": 2, "T": False, "loc": G(CMAKE, "blas_option")},
    {"n": "GGML_BLAS_VENDOR", "c": "构建", "d": "Apple（macOS）/Generic", "x": "选 Accelerate/MKL/OpenBLAS/BLIS。决定 include 与链接。", "I": 1, "F": 2, "T": False, "loc": G(CMAKE, "apple_vendor")},
    {"n": "GGML_LLAMAFILE", "c": "构建", "d": "OFF", "x": "llamafile sgemm 开关。OFF 时整段分支不编译。", "I": 1, "F": 1, "T": True, "loc": G(CMAKE, "llamafile_opt")},
    {"n": "GGML_MAX_SRC", "c": "形状", "d": "10", "x": "一个算子最多 10 个输入张量。", "I": 1, "F": 1, "T": False, "loc": G(H, "max_src")},
    {"n": "GGML_MAX_NAME", "c": "调试", "d": "64", "x": "张量名长度。view 会自动加「(view)」后缀。", "I": 1, "F": 1, "T": False, "loc": G(H, "max_name")},
]

criteria = [
    {"k": "影响大（I=3）", "x": "弄错直接崩溃或读错数据：ne/nb 语义、内存预算、维度上限。"},
    {"k": "常调（F=3）", "x": "日常写 ggml 代码反复碰：view offset、n_threads、no_alloc。"},
    {"k": "易误解（T）", "x": "与直觉/其他框架约定相反：ggml 维度倒序、b 转置语义、字节偏移、BLAS 阈值、编译期宏。"},
]

# ---------------------------------------------------------------- 事实表
C_mat = num["C"]
factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTE</div>
  <h2>事实表与数值复算：每个数都是脚本算的</h2>
  <p>输入矩阵从 simple-ctx.cpp 源码数组解析（先断言存在），乘法用纯 Python 复算，再与源码注释的期望输出逐位核对。stride/view/transpose 的 ne/nb 按源码递推公式复算。</p>
</div>
<h3 class="sec">simple-ctx 原题复算 <span class="sub">result = a·bᵀ，ne={3,4}</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>b 行 \\ a 行</th><th>a₀=(2,8)</th><th>a₁=(5,1)</th><th>a₂=(4,2)</th><th>a₃=(8,6)</th></tr></thead>
<tbody>
{''.join(f"<tr><td><code>b{i}=({num['B'][i][0]:g},{num['B'][i][1]:g})</code></td>" + ''.join(f"<td>{v:g}</td>" for v in row) + "</tr>" for i, row in enumerate(C_mat))}
</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>第一行 [{', '.join(f'{v:g}' for v in C_mat[0])}] 与源码注释期望 [{', '.join(f'{v:g}' for v in num['expected_first_row'])}] 逐位一致（{G(SIMPLE,'expected')}）。</div>
<h3 class="sec">stride 递推复算 <span class="sub">F32，ne={2,4,1,1}</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>量</th><th>值</th><th>公式（源码）</th></tr></thead>
<tbody>
<tr><td>nb[0]</td><td><code>4</code></td><td>ggml_type_size(F32)（{G(C,'nb_default')}）</td></tr>
<tr><td>nb[1]</td><td><code>8</code></td><td>nb[0]×ne[0]=4×2（{G(C,'nb1_calc')}）</td></tr>
<tr><td>nb[2]</td><td><code>32</code></td><td>nb[1]×ne[1]=8×4（{G(C,'nb1_calc')}）</td></tr>
<tr><td>transpose 后 ne</td><td><code>{4,2,1,1}</code></td><td>ne[0]↔ne[1]（{G(C,'transpose_ne')}）</td></tr>
<tr><td>transpose 后 nb</td><td><code>{8,4,32,32}</code></td><td>nb[0]↔nb[1]（{G(C,'transpose_nb')}）</td></tr>
<tr><td>view_2d 抠第 1–2 行</td><td><code>offset=8B, 值=[5,1,4,2]</code></td><td>data+view_offs（{G(C,'view_data')}）</td></tr>
</tbody></table></div>
<h3 class="sec">行列式教学例 <span class="sub">纯教学数值，脚本复算</span></h3>
<div class="note infer"><span class="tag">推断</span>M=[[2,1],[1,3]]，det=2×3−1×1=<b>{num['det_example']['det']}</b>。单位正方形→面积 {num['det_example']['area_scale']} 的平行四边形。此例为教学设计，非源码数据。</div>
"""

# ---------------------------------------------------------------- 术语表
glossary = [
    {"en": "Vector", "cn": "向量", "x": "一串数（C 的 float 数组），几何上是一支箭头。"},
    {"en": "Matrix", "cn": "矩阵", "x": "线性变换的坐标表示：输出每个坐标=输入坐标的加权求和。"},
    {"en": "Linear Transformation", "cn": "线性变换", "x": "保持加法与数乘的映射：T(ax+by)=aT(x)+bT(y)。原点不动。"},
    {"en": "Basis", "cn": "基", "x": "一组线性无关向量，任何向量可唯一表示为它们的组合。坐标的「尺子」。"},
    {"en": "Coordinates", "cn": "坐标", "x": "向量在选定基下的组合系数。换基坐标变，向量本身不变。"},
    {"en": "Dot Product", "cn": "点积", "x": "Σaᵢbᵢ=|a||b|cosθ。方向一致性度量，Attention 打分的原料。"},
    {"en": "Determinant", "cn": "行列式", "x": "变换的有向面积/体积缩放因子。det=0 ⇔ 不可逆。"},
    {"en": "Transpose", "cn": "转置", "x": "行列互换。ggml 里是 O(1) 元数据操作：ne/nb 前两维互换。"},
    {"en": "Stride", "cn": "步长", "x": "沿某维走一步跨的字节数（ggml 的 nb）。"},
    {"en": "Contiguous", "cn": "连续", "x": "nb 满足递推公式的布局。行内连续=nb[0]==元素大小。"},
    {"en": "View", "cn": "视图", "x": "共享源数据、仅元数据不同的张量。view_src/view_offs 记录出处。"},
    {"en": "Zero-copy", "cn": "零拷贝", "x": "不搬数据只改读法。view/transpose/permute 都是。"},
    {"en": "GEMM", "cn": "通用矩阵乘", "x": "C=αAB+βC。大模型 90%+ 算力的去处。"},
    {"en": "GEMV", "cn": "矩阵-向量乘", "x": "batch=1 的 GEMM 退化形。decode 阶段的主形态。"},
    {"en": "SIMD", "cn": "单指令多数据", "x": "一条指令处理多个数据：NEON vfmaq_f32 一次 4 个 float 乘加。"},
    {"en": "FMA", "cn": "融合乘加", "x": "a×b+c 一条指令完成，只舍入一次。vfmaq_f32/_mm256_fmadd_ps。"},
    {"en": "NEON", "cn": "ARM SIMD 指令集", "x": "ARM 的 128 位向量扩展。Apple Silicon 的加速主力。"},
    {"en": "BLAS", "cn": "基础线性代数子程序", "x": "sgemm 等标准接口。Accelerate/MKL/OpenBLAS 是实现。"},
    {"en": "Tile / Blocking", "cn": "分块", "x": "把结果矩阵切 16×16 小块算，让输入行在缓存里复用。"},
    {"en": "False Sharing", "cn": "伪共享", "x": "不同线程写同一缓存行的不同位置，缓存行乒乓。tmp[32] 中转避免。"},
    {"en": "Compute Graph", "cn": "计算图", "x": "算子节点+张量边。先构图后执行，nodes/leafs 分离。"},
    {"en": "Deferred Execution", "cn": "延迟执行", "x": "算子调用只登记意图，graph_compute 才真算。"},
    {"en": "Memory Pool", "cn": "内存池", "x": "ggml_context 的一大块内存，张量头+数据顺序切分。"},
    {"en": "Broadcast", "cn": "广播", "x": "高维尺寸整除即可复用：t1.ne[2]%t0.ne[2]==0。"},
    {"en": "Row-major", "cn": "行主序", "x": "一行元素连续存放。C 数组与 ggml ne[0] 方向一致。"},
    {"en": "Conditional Compilation", "cn": "条件编译", "x": "#if 宏在编译期决定哪段代码存在。GGML_SIMD/GGML_USE_LLAMAFILE。"},
    {"en": "Macro Expansion", "cn": "宏展开", "x": "GGML_F32_VEC_FMA → GGML_F32x4_FMA → vfmaq_f32。"},
    {"en": "POD", "cn": "平凡旧数据", "x": "可整体 memcpy 的结构体。ggml_tensor 定长数组设计的原因之一。"},
]

# ---------------------------------------------------------------- 自检清单
checklist = [
    {"i": "ggml_mul_mat 语义是 a·bᵀ（b 隐式转置）", "c": "源码支撑", "loc": GJ(C, "mul_mat_shape") + " · " + G(SIMPLE, "abT_comment"), "n": "结果 ne={a.ne[1],b.ne[1]}，官方示例注释明写 result=a*b^T"},
    {"i": "内维约束 a.ne[0]==b.ne[0]，高维整除广播", "c": "源码支撑", "loc": G(C, "can_mul_mat"), "n": "ggml_can_mul_mat 三条件"},
    {"i": "nb 递推：nb[0]=type_size，nb[1]=nb[0]×ne[0]/blck，nb[i]=nb[i-1]×ne[i-1]", "c": "源码支撑", "loc": GJ(C, "nb_default", "nb1_calc"), "n": "new_tensor_impl 的 else 分支"},
    {"i": "nb 公式注释原话", "c": "注释说明", "loc": G(H, "nb_comment2"), "n": "「nb[1] = nb[0] * (ne[0] / ggml_blck_size(type)) + padding」"},
    {"i": "transpose 零拷贝：只换 ne/nb 前两维", "c": "源码支撑", "loc": GJ(C, "transpose_ne", "transpose_nb"), "n": "data 指针不动，view_tensor 共享源"},
    {"i": "视图的视图扁平化到根张量", "c": "源码支撑", "loc": G(C, "view_flatten"), "n": "view_offs 累加、view_src 指向根"},
    {"i": "视图越界有 assert 兜底", "c": "源码支撑", "loc": G(C, "view_bounds"), "n": "view_size+view_offs ≤ nbytes(view_src)"},
    {"i": "cont 是真拷贝（dup 新内存）", "c": "源码支撑", "loc": GJ(C, "cont_dup") + " · " + G(OPS, "cont_fwd"), "n": "cont_impl→dup_tensor；执行走 dup"},
    {"i": "reshape 要求源连续", "c": "源码支撑", "loc": G(C, "reshape_contig"), "n": "ggml_reshape_2d 的 GGML_ASSERT(ggml_is_contiguous(a))"},
    {"i": "带步长 view 要求源行内连续", "c": "注释说明", "loc": G(C, "view_impl"), "n": "「a strided view counts its strides from elements that are contiguous along dim 0」"},
    {"i": "GEMM 分块 16×16", "c": "源码支撑", "loc": GJ(CPU, "blck0", "blck1"), "n": "blck_0=blck_1=16，注释 block-tiling attempt"},
    {"i": "tmp[32] 为减少伪共享", "c": "注释说明", "loc": G(CPU, "false_share"), "n": "「attempt to reduce false-sharing (does not seem to make a difference)」——作者自己说不确定有没有用"},
    {"i": "NEON 下 GGML_F32_VEC_FMA 展开为 vfmaq_f32", "c": "源码支撑", "loc": GJ(SIMD, "f32x4_fma", "vec_fma_alias"), "n": "两级宏别名，一步 STEP=16 元素"},
    {"i": "未定义 GGML_SIMD 时点积退化为标量循环", "c": "源码支撑", "loc": GJ(VEC, "scalar_cmt", "scalar_fma"), "n": "#else 分支 // scalar"},
    {"i": "BLAS 接管条件：三维都 ≥32 且连续", "c": "源码支撑", "loc": GJ(BLAS, "min_batch", "blas_cond"), "n": "min_batch=32"},
    {"i": "BLAS 只在大矩阵更快", "c": "注释说明", "loc": G(BLAS, "blas_comment"), "n": "「BLAS usually is only faster for large matrices」"},
    {"i": "min_batch=32 不是最优值", "c": "注释说明", "loc": G(BLAS, "min_batch_todo"), "n": "「TODO: find the optimal value」"},
    {"i": "GGML_LLAMAFILE 默认 OFF，分支不编译", "c": "源码支撑", "loc": GJ(CMAKE, "llamafile_off") + " · " + G(CPUCMAKE, "llamafile_def"), "n": "CMake 默认值 + target_compile_definitions"},
    {"i": "GGML_BLAS 在 Apple 默认 ON（Accelerate）", "c": "源码支撑", "loc": GJ(CMAKE, "apple_blas", "apple_vendor"), "n": "if(APPLE) 分支"},
    {"i": "simple-ctx 结果第一行 [60,55,50,110]", "c": "源码支撑", "loc": G(SIMPLE, "expected"), "n": "脚本从源码数组复算，与注释期望逐位一致"},
    {"i": "「b 转置约定是为了访存连续」", "c": "推断", "loc": G(C, "mul_mat_notrans"), "n": "从 a 不可转置约束+行内连续 SIMD 推出，源码未明说"},
    {"i": "「ne/nb 定长 4 维是为了 POD 与池分配」", "c": "推断", "loc": G(H, "tensor_size"), "n": "从 sizeof 静态计算与 new_object 用法推出"},
    {"i": "「16×16 是 L1 缓存折中」", "c": "推断", "loc": G(CPU, "blck_comment"), "n": "源码只写 attempt，无数值依据"},
    {"i": "ggml 有行列式算子", "c": "未确认", "loc": "未在源码中确认", "n": "grep 无 ggml_det；本课 det 为纯数学教学"},
    {"i": "所有平台 simple-ctx 二进制路径一致", "c": "未确认", "loc": "未在源码中确认", "n": "输出路径随 CMake 配置变化，动手节已提示"},
]

genNote = f"""
<p>基线：ggml master <code>{gg['commit']}</code>（{gg['date']}，v1.2.0）。
<code>tools/scan.py</code> 用文本/正则锚点规格解析 ggml 头文件与实现，生成 {sum(len(v) for v in FACTS['ggml']['anchors'].values())} 个锚点；
<code>tools/build_data.py</code> 装配时经 <code>refs.py</code> 逐条校验（读真实文件确认该行包含预期文本）。
数值例（simple-ctx 乘法、stride 递推、view 偏移、行列式）由脚本纯 Python 复算，输入先断言存在于源码。
查不到的写「未在源码中确认」，不编造函数名、行号、默认值。</p>
"""

# ---------------------------------------------------------------- 装配
data = {
    "gemmLab": {"A": num["A"], "B": num["B"], "C": num["C"]},
    "meta": {"title": "从零到矩阵", "slug": "linalg-foundations", "commit": gg["commit"], "date": gg["date"],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": sum(len(v) for v in FACTS["ggml"]["anchors"].values())},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch,
    "modules": modules, "steps": steps,
    "pathLabels": ["完整路径", "关键路径"],
    "animNote": "关键路径 = 备内存→构图→执行→点积→SIMD 的 6 个骨架步。每步源码徽标可点击复制。",
    "structs": structs,
    "structsTitle": "数据结构浏览器：矩阵的家当",
    "structsLead": "ggml_tensor / ggml_context / ggml_cgraph 三个结构体 + 一个 ne/nb 实例。字段行号由脚本解析，点击复制路径。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」三个标准策展，默认值由脚本从源码解析，不手抄。",
    "factsHTML": factsHTML,
    "glossary": glossary,
    "glossaryLead": "统一「英文 → 中文 → 一句话解释」，正文用的都是这套。",
    "checklist": checklist,
    "checkLead": "全部「结论级」说法都在下面，可逐条去核。标「推断」的由代码结构推出但源码未明说；没找到证据的不编。",
    "genNote": genNote,
}

out = os.path.join(HERE, "..", "assets", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.__COURSE_DATA__ = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")
print(f"built {out}: {len(steps)} steps, {len(params)} params, {len(glossary)} glossary, {len(checklist)} checks")
