#!/usr/bin/env python3
"""雅可比与反向传播课：装配 data.js。
锚点：micrograd engine.py/nn.py（AST 解析）+ demo.ipynb/trace_graph.ipynb + ggml acc/sgd。
数值：scan.py 直接 import 真实 micrograd 源码跑算图，梯度由源码算出，再与手工雅可比对照 assert。"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from refs import G, GJ, GT, M, MJ, MM, MC, NB, NUM, REPO, FACTS

H = "include/ggml.h"
C = "src/ggml.c"
OPS = "src/ggml-cpu/ops.cpp"
IMPL = "src/ggml-impl.h"
OPT = "src/ggml-opt.cpp"
ENG = "micrograd/engine.py"
NN = "micrograd/nn.py"
DEMO = "demo.ipynb"
TRACE = "trace_graph.ipynb"

gg = REPO("ggml")
mg = REPO("micrograd")
num = FACTS["numeric"]
rd = num["readme_example"]
ne = num["neuron_example"]

SECTIONS = [
    {"id": "p0", "idx": "00", "nav": "全景与读法", "group": "开始"},
    {"id": "m1", "idx": "01", "nav": "心智模型：导数是矩阵", "group": "建立地图"},
    {"id": "m2", "idx": "02", "nav": "主流程：一次 backward 的 9 步", "group": None},
    {"id": "m3", "idx": "03", "nav": "雅可比：每个算子的局部导数", "group": "四块积木"},
    {"id": "m4", "idx": "04", "nav": "链式法则=矩阵乘法", "group": None},
    {"id": "m5", "idx": "05", "nav": "拓扑排序与梯度累加", "group": None},
    {"id": "m6", "idx": "06", "nav": "从标量到张量：ggml 的反向", "group": None},
    {"id": "m7", "idx": "07", "nav": "训练闭环：前向→反向→更新", "group": "落地"},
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
    大模型线性代数 · 第 0.9 课 · micrograd {mg['commit']} + ggml {gg['commit']}
  </div>
  <h2>雅可比与反向传播：<br>链式法则就是矩阵乘法</h2>
  <p>系列地基课的收官，接<a href="/course/linalg-foundations/index.html">第 0 课</a>（矩阵是变换）、
  <a href="/course/linalg-solve/index.html">解方程课</a>（训练≈解方程）、<a href="/course/linalg-eigen/index.html">特征值课</a>。
  面向「会 C 和 Linux 命令行，但没接触过<b>雅可比矩阵、链式法则、计算图、拓扑排序、梯度累加</b>」的读者。
  核心结论：<b>反向传播没有新数学——它是「雅可比矩阵连乘」，而链式法则就是矩阵乘法</b>。
  本课逐行拆 micrograd 的 94 行 engine.py（每个 _backward 闭包都是一个局部雅可比），
  梯度数值由脚本直接 import 真实源码运行得出，再与手工雅可比对照 assert。
  读完衔接<a href="/course/neuron-to-transformer-course.html">神经元到 Transformer</a> 与
  <a href="/course/linalg-token/index.html">线代课 1</a>。</p>
</div>

<h3 class="sec">全景架构图 <span class="sub">每个节点可点击</span></h3>
__ARCH__

<h3 class="sec">三十秒版本</h3>
<div class="prose">
<ul>
<li><b>导数是矩阵</b>：标量对标量的导数是 1×1 矩阵；向量对向量的导数是雅可比矩阵 J[i][j]=∂yᵢ/∂xⱼ。神经网络每层是一个向量函数，它的导数就是一个矩阵。</li>
<li><b>链式法则=矩阵乘法</b>：复合函数 f(g(x)) 的雅可比 = J_f · J_g。反向传播就是把这一串矩阵从输出往输入乘——「反向」只是乘法顺序，不是新数学。</li>
<li><b>micrograd 的每个 _backward 是局部雅可比</b>：加法的 J=[1,1]（{M(ENG,'add_bw_self')}），乘法的 J=[other, self]（{M(ENG,'mul_bw_self')}），ReLU 的 J=[0 或 1]（{M(ENG,'relu_bw')}）。grad += 就是矩阵乘的累加形式。</li>
<li><b>拓扑排序保证顺序</b>：backward() 先 DFS 建拓扑序，再逆序调用每个节点的 _backward——保证「用到某节点梯度时它已算完」（{M(ENG,'reverse')}）。</li>
<li><b>分叉处梯度累加</b>：x 被用两次，两条路径的梯度相加（+= 而非 =）。这是「多元链式法则」的求和项，也是 micrograd 用 += 的唯一理由（{M(ENG,'add_bw_self')}）。</li>
<li><b>ggml 版</b>：cgraph 的 grads/grad_accs 数组 + ggml_acc 算子做同样的事（{G(IMPL,'cg_grads')} · {G(C,'acc_fn')}）。标量版懂了，张量版只是把数字换成数组。</li>
</ul>
</div>

<h3 class="sec">怎么读</h3>
<div class="prose"><p>01–02 地图与 backward 动画；03–06 四块积木（雅可比、链式法则、拓扑/累加、ggml 张量版）各配实验台；07 训练闭环；08 动手。工具区 10–14 随查随用。</p></div>
"""

arch = {
    "viewBox": "0 0 880 400",
    "zones": [
        {"x": 12, "y": 14, "w": 270, "h": 370, "label": "数学层"},
        {"x": 300, "y": 14, "w": 270, "h": 370, "label": "micrograd 实现层"},
        {"x": 588, "y": 14, "w": 280, "h": 370, "label": "ggml 张量层"},
    ],
    "nodes": [
        {"x": 32, "y": 52, "w": 230, "h": 52, "label": "雅可比 J=∂y/∂x", "sub": "导数是矩阵", "m": "m3"},
        {"x": 32, "y": 132, "w": 230, "h": 52, "label": "链式法则=J 连乘", "sub": "反向=乘法顺序", "m": "m4"},
        {"x": 32, "y": 212, "w": 230, "h": 52, "label": "分叉→梯度求和", "sub": "多元链式法则", "m": "m5"},
        {"x": 32, "y": 292, "w": 230, "h": 52, "label": "∇L=0 的迭代解", "sub": "接解方程课", "m": "m7"},
        {"x": 320, "y": 52, "w": 230, "h": 52, "label": "Value：data+grad", "sub": "标量节点", "m": "m2"},
        {"x": 320, "y": 132, "w": 230, "h": 52, "label": "_backward 闭包", "sub": "局部雅可比", "m": "m3"},
        {"x": 320, "y": 212, "w": 230, "h": 52, "label": "build_topo + 逆序", "sub": "DFS 拓扑排序", "m": "m5"},
        {"x": 320, "y": 292, "w": 230, "h": 52, "label": "grad += 累加", "sub": "分叉求和", "m": "m5"},
        {"x": 608, "y": 52, "w": 240, "h": 52, "label": "cgraph.grads", "sub": "张量梯度数组", "m": "m6"},
        {"x": 608, "y": 132, "w": 240, "h": 52, "label": "ggml_acc", "sub": "梯度累加算子", "m": "m6"},
        {"x": 608, "y": 212, "w": 240, "h": 52, "label": "opt_step_sgd/adamw", "sub": "拿到梯度后更新", "m": "m7"},
        {"x": 608, "y": 292, "w": 240, "h": 52, "label": "demo.ipynb 训练环", "sub": "forward→backward→update", "m": "m7"},
    ],
    "arrows": [
        {"d": "M147 104 V132", "hot": False},
        {"d": "M147 184 V212", "hot": False},
        {"d": "M262 78 H320", "hot": True},
        {"d": "M435 104 V132", "hot": False},
        {"d": "M435 184 V212", "hot": False},
        {"d": "M435 264 V292", "hot": False},
        {"d": "M550 78 H608", "hot": True},
        {"d": "M728 104 V132", "hot": False},
        {"d": "M728 184 V212", "hot": False},
        {"d": "M728 264 V292", "hot": False},
    ],
    "labels": [{"x": 266, "y": 68, "t": "落地"}, {"x": 556, "y": 68, "t": "张量化"}],
}

steps = [
    {"n": 1, "phase": "前向", "actor": "Value", "title": "建算图：a=−2, b=3",
     "io": "输入：两个标量 → 输出：Value 节点（data + grad=0 + _prev）",
     "why": f"每个 Value 存 data、grad（初始 0）、_prev（父节点集合）、_backward（闭包，初始空操作）。grad=0 在 __init__（{M(ENG,'grad_zero')}），_backward=lambda:None（{M(ENG,'bw_noop')}）。",
     "loc": MJ(ENG, "init", "grad_zero", "prev"), "fast": True,
     "fastNote": "前向时梯度全 0——反向才填。"},
    {"n": 2, "phase": "前向", "actor": "__mul__", "title": "d = a*b = −6",
     "io": "输入：a,b → 输出：d（data=−6, _prev={a,b}, _backward=乘法闭包）",
     "why": f"__mul__ 创建 out=Value(self.data*other.data, (self,other), '*')，并定义 _backward：self.grad += other.data*out.grad; other.grad += self.data*out.grad（{M(ENG,'mul_out')} · {M(ENG,'mul_bw_self')}）。这就是 J_mul=[b, a] 的转置乘。",
     "loc": MJ(ENG, "mul", "mul_bw_self", "mul_bw_other"), "fast": True,
     "fastNote": "乘法的局部雅可比：∂d/∂a=b, ∂d/∂b=a。"},
    {"n": 3, "phase": "前向", "actor": "__add__", "title": "e = a+b = 1",
     "io": "输入：a,b → 输出：e（data=1, _backward=加法闭包）",
     "why": f"加法的 _backward：self.grad += out.grad; other.grad += out.grad（{M(ENG,'add_bw_self')}）。J_add=[1,1]——加法把上游梯度原样分给两个输入。注意 a 此时有两个孩子（d 和 e）——分叉！",
     "loc": MJ(ENG, "add", "add_bw_self", "add_bw_other"), "fast": True,
     "fastNote": "分叉是梯度累加（+=）的根源。"},
    {"n": 4, "phase": "前向", "actor": "__mul__", "title": "f = d*e = −6（输出）",
     "io": "输入：d,e → 输出：f（data=−6）",
     "why": f"第二个乘法节点。f 是最终输出（标量损失）。前向结束：算图 a,b→d,e→f 建好，所有 grad 仍是 0。数值由 scan.py import 真实源码运行（{M(ENG,'mul_out')}）。",
     "loc": M(ENG, "mul"), "fast": False},
    {"n": 5, "phase": "反向", "actor": "build_topo", "title": "DFS 建拓扑序",
     "io": "输入：f → 输出：topo=[a,b,d,e,f]（父先子后）",
     "why": f"backward() 先递归 DFS：访问节点→递归所有 _prev→append 自己。得到「父在子前」的拓扑序（{M(ENG,'build_topo')} · {M(ENG,'topo_append')}）。注释原话：「topological order all of the children in the graph」（{M(ENG,'topo_cmt')}）。",
     "loc": MJ(ENG, "backward", "build_topo", "topo_cmt"), "fast": True,
     "fastNote": "拓扑序保证：逆序遍历时，用到某节点梯度时它已从所有孩子收齐。"},
    {"n": 6, "phase": "反向", "actor": "种子", "title": "f.grad = 1",
     "io": "输入：输出 f → 输出：∂f/∂f=1",
     "why": f"self.grad=1（{M(ENG,'seed')}）。链式法则的起点：输出对自身的导数是 1。然后 for v in reversed(topo): v._backward()（{M(ENG,'reverse')} · {M(ENG,'call_bw')}）。",
     "loc": MJ(ENG, "seed", "reverse", "chain_cmt"), "fast": True,
     "fastNote": "注释原话：「go one variable at a time and apply the chain rule to get its gradient」。"},
    {"n": 7, "phase": "反向", "actor": "f._backward", "title": "梯度流到 d 和 e",
     "io": "输入：f.grad=1 → 输出：d.grad=e.data=1, e.grad=d.data=−6",
     "why": f"乘法闭包：d.grad += e.data*f.grad = 1×1 = 1；e.grad += d.data*f.grad = −6×1 = −6。局部雅可比 [e, d] 乘上游梯度 1。scan.py 运行真实源码验证（{M(ENG,'mul_bw_self')}）。",
     "loc": MJ(ENG, "mul_bw_self", "mul_bw_other"), "fast": True,
     "fastNote": "d.grad=1, e.grad=−6（与 12 节事实表一致）。"},
    {"n": 8, "phase": "反向", "actor": "e/d._backward", "title": "分叉处累加：a.grad = −3",
     "io": "输入：d.grad=1, e.grad=−6 → 输出：a.grad=−3, b.grad=−8",
     "why": f"e 是加法：a.grad += e.grad=−6, b.grad += −6。d 是乘法：a.grad += b.data*d.grad=3×1=3 → a.grad=−6+3=−3；b.grad += a.data*d.grad=−2 → b.grad=−6−2=−8。<b>a 被用两次，两条路径梯度相加</b>——这就是 += 的意义。手工雅可比对照：∂f/∂a=b(2a+b)=−3 ✓（scan.py assert）。",
     "loc": MJ(ENG, "add_bw_self", "mul_bw_self"), "fast": True,
     "fastNote": "若用 = 而非 +=，a.grad 会被第二条路径覆盖成 3，丢掉 −6——训练直接错。"},
    {"n": 9, "phase": "更新", "actor": "SGD", "title": "拿到梯度，更新参数",
     "io": "输入：a.grad=−3, b.grad=−8 → 输出：a←a−α·grad",
     "why": f"demo.ipynb 训练环：zero_grad()→backward()→p.data -= lr*p.grad（{NB(DEMO,'zero_grad')} · {NB(DEMO,'backward')} · {NB(DEMO,'update')}）。ggml 版是 opt_step_sgd 内核 w=w*keep−αg（{G(OPS,'sgd_update')}）。解方程课讲过：这是「解 ∇L=0」的一步。",
     "loc": GJ(OPS, "sgd_update") + " · " + NB(DEMO, "update"), "fast": False},
]

modules = [
    {"id": "m1", "tag": "心智模型", "title": "导数是矩阵：从标量到雅可比",
     "lead": "高数里导数是一个数 f'(x)。多元微积分里导数是一个矩阵——雅可比。神经网络每层是向量函数，所以「层的导数」天然是矩阵。这是反向传播=矩阵乘法的起点。",
     "analogy": "调音台：一个旋钮（标量）对音量的影响是一个数；一排旋钮（向量）对一排输出的影响是一张「影响表」——第 i 行第 j 列=第 j 个旋钮对第 i 个输出的影响率。这张表就是雅可比矩阵。",
     "defn": "雅可比矩阵（Jacobian）：向量函数 f:Rⁿ→Rᵐ 的导数，J[i][j]=∂fᵢ/∂xⱼ（m×n）。标量函数（m=1）的雅可比是行向量（梯度的转置）；标量对标量（m=n=1）退化为普通导数。",
     "purpose": [
         {"t": "p", "x": "为什么「导数是矩阵」是关键？因为神经网络是复合函数 L=f_n(f_{n-1}(…f_1(x)))，每层 f_i 是向量函数。链式法则说：总导数 = J_{f_n}·J_{f_{n-1}}·…·J_{f_1}——<b>一串矩阵相乘</b>。反向传播只是选择从右往左乘（先算 J_{f_n}·J_{f_{n-1}}…），因为输出是标量，从标量端开始乘的是「矩阵×向量」，比「矩阵×矩阵」便宜。"},
         {"t": "note", "kind": "src", "x": f"micrograd 是标量版：每个 Value 的 grad 是 1×1 雅可比。_backward 闭包里的 self.grad += other.data*out.grad 就是 1×1 矩阵乘（{M(ENG,'mul_bw_self')}）。张量版（ggml/PyTorch）把数字换成数组，结构完全一样。"},
         {"t": "p", "x": f"教学例（scan.py 运行真实源码）：f=(a·b)(a+b)，a=−2,b=3。∂f/∂a=b(2a+b)=−3，∂f/∂b=a(a+2b)=−8。micrograd 算出 a.grad=−3, b.grad=−8，与手工雅可比逐位一致（assert 通过）。"},
     ],
     "files": [
         {"loc": M(ENG, "value_class"), "what": "Value：标量节点"},
         {"loc": M(ENG, "docstring"), "what": "类注释：stores a single scalar value and its gradient"},
         {"loc": M(ENG, "mul_bw_self"), "what": "乘法局部雅可比"},
     ],
     "params": [],
     "flow": [
         "输入：向量函数 f:Rⁿ→Rᵐ",
         "处理：J[i][j]=∂fᵢ/∂xⱼ",
         "输出：m×n 雅可比矩阵。标量损失时 m=1，J 是行向量",
     ],
     "why": [
         {"t": "p", "x": "为什么反向模式（从输出往输入）比前向模式便宜？损失是标量（m=1），反向每步是「行向量×矩阵」O(n²)；前向每步是「矩阵×矩阵」O(n³) 且要对每个输入各跑一遍。输入多（百万参数）、输出少（1 个损失）时反向完胜——这就是深度学习用反向传播的根本原因。"},
         {"t": "note", "kind": "infer", "x": "「反向比前向便宜因为输出是标量」是标准自动微分理论；micrograd 源码没有相关注释。"},
     ],
     "pitfalls": [
         {"wrong": "梯度就是一个数", "right": "标量损失的梯度是与参数同形的向量/张量。每个参数有自己的偏导。雅可比是更一般的「向量对向量」导数。", "loc": None},
         {"wrong": "雅可比=Hessian", "right": "雅可比是一阶导（∂fᵢ/∂xⱼ），Hessian 是二阶导（∂²f/∂xᵢ∂xⱼ）。牛顿法用 Hessian，SGD 只用梯度（雅可比的特例）。", "loc": None},
     ],
     "labs": [{"id": "jacobian", "title": "雅可比实验台：2×2 函数的导数矩阵",
               "sub": "f(x,y)=(xy, x+y)。拖 x,y 看雅可比 J=[[y,x],[1,1]] 怎么变，以及局部线性近似的效果。"}],
     "seq": [],
     },
    {"id": "m2", "tag": "主流程", "title": "一次 backward 的 9 步：micrograd 逐行",
     "lead": "用 karpathy 经典例子 f=(a·b)(a+b) 走完「前向建图→拓扑排序→种子→逆序闭包→累加→更新」。每步梯度数值由脚本运行真实源码得出。",
     "analogy": "公司追责：项目失败（损失），从 CEO（输出）开始往下问「你的责任多少」（grad=1），每个经理按「我对下属的影响率」（局部雅可比）把责任分给下属；一个人被多个经理管（分叉），责任累加。拓扑排序保证「先问完所有上级再问下级」。",
     "defn": "反向模式自动微分（Reverse-mode AD）：前向时记录算图（每个节点存 _prev 与 _backward 闭包），反向时拓扑逆序调用闭包，把上游梯度按局部雅可比分配给输入。micrograd 是标量版最小实现（94 行）。",
     "purpose": [
         {"t": "p", "x": "9 步分三幕：前向建图（1–4）、反向传播（5–8）、更新（9）。动画可单步/自动/切关键路径。每步的 data/grad 数值在 12 节事实表（scan.py import 真实 micrograd 运行）。"},
         {"t": "note", "kind": "src", "x": f"backward() 的全部逻辑：build_topo(self) → self.grad=1 → for v in reversed(topo): v._backward()（{M(ENG,'backward')} · {M(ENG,'seed')} · {M(ENG,'reverse')}）。三行核心，没有更多。注释原话：「go one variable at a time and apply the chain rule to get its gradient」（{M(ENG,'chain_cmt')}）。"},
     ],
     "files": [
         {"loc": M(ENG, "value_class"), "what": "Value 类（94 行文件的核心）"},
         {"loc": M(ENG, "backward"), "what": "backward()：拓扑+种子+逆序"},
         {"loc": M(ENG, "mul_bw_self"), "what": "乘法闭包"},
         {"loc": M(ENG, "add_bw_self"), "what": "加法闭包"},
         {"loc": NB(TRACE, "trace"), "what": "trace_graph.ipynb：算图可视化"},
     ],
     "params": [
         {"name": "grad 初始值", "default": "0", "note": "__init__ 设 0；backward 前必须 zero_grad", "loc": M(ENG, "grad_zero")},
         {"name": "种子梯度", "default": "1", "note": "self.grad=1：∂输出/∂输出=1", "loc": M(ENG, "seed")},
     ],
     "flow": [
         "输入：算图（前向建好）",
         "处理：拓扑排序 → 种子 1 → 逆序调 _backward → 梯度累加到叶子",
         "输出：每个 Value 的 grad。a.grad=−3, b.grad=−8（源码运行验证）",
     ],
     "why": [
         {"t": "p", "x": f"为什么用闭包存 _backward 而不是算子类型 switch？每个节点创建时就知道自己的输入和局部导数公式，闭包把「该节点的雅可比」捕获在上下文里。反向时直接调用，无需查表。这是「数据携带行为」的设计——94 行实现完整 AD 的关键（{M(ENG,'bw_noop')} · {M(ENG,'mul_bw_self')}）。"},
         {"t": "note", "kind": "infer", "x": "「闭包设计是为了免查表」是从代码结构推断；karpathy 的教学意图未在源码注释明说。"},
     ],
     "pitfalls": [
         {"wrong": "backward() 可以调两次", "right": "梯度会累加翻倍（+=）。每次 backward 前必须 zero_grad()（demo 训练环第一步）。", "loc": NB(DEMO, "zero_grad")},
         {"wrong": "前向时 grad 就有值", "right": "前向只填 data，grad 全 0。反向才填 grad。读源码别把 data 和 grad 搞混。", "loc": M(ENG, "grad_zero")},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m3", "tag": "积木 1", "title": "雅可比：每个算子的局部导数",
     "lead": "micrograd 的每个 _backward 闭包就是一个局部雅可比。加法 [1,1]、乘法 [other,self]、幂 [n·xⁿ⁻¹]、ReLU [0或1]。四个公式覆盖整个引擎。",
     "analogy": "流水线质检：每个工位（算子）知道自己「输入变一点，输出变多少」（局部导数）。总责任=各工位影响率连乘。不需要知道整条流水线的全局公式——局部知识就够了。",
     "defn": "局部雅可比：算子 y=f(x₁,x₂) 的 [∂y/∂x₁, ∂y/∂x₂]。反向时输入梯度 += 局部雅可比 × 上游梯度。这正是向量-雅可比积（VJP）的标量形式。",
     "purpose": [
         {"t": "tbl", "head": ["算子", "前向", "_backward（源码）", "局部雅可比"],
          "rows": [
              ["加法", "a+b", f"self.grad += out.grad（{M(ENG,'add_bw_self')}）", "[1, 1]"],
              ["乘法", "a·b", f"self.grad += other.data·out.grad（{M(ENG,'mul_bw_self')}）", "[b, a]"],
              ["幂", "xⁿ", f"self.grad += n·xⁿ⁻¹·out.grad（{M(ENG,'pow_bw')}）", "[n·xⁿ⁻¹]"],
              ["ReLU", "max(0,x)", f"self.grad += (out.data>0)·out.grad（{M(ENG,'relu_bw')}）", "[x>0]"],
          ]},
         {"t": "p", "x": f"ReLU 的雅可比是分段常数：x>0 时 1（梯度直通），x≤0 时 0（梯度杀死）。这就是「死 ReLU」问题：负区间神经元梯度永远 0，不再更新。实验台里拖输入过 0 看梯度断崖。"},
         {"t": "note", "kind": "src", "x": f"减法/除法不是独立算子：__sub__ = self + (-other)（{M(ENG,'sub_impl')}），__truediv__ = self * other**-1（{M(ENG,'div_impl')}）。复用加法/乘法/幂的雅可比——少写公式就少出错。"},
         {"t": "p", "x": f"神经元例（scan.py 运行源码）：w=[2,−3], x=[1.5,−0.5], b=0.5 → act=5 → ReLU=5。grad：w₀=1.5, w₁=−0.5, b=1（正区间 ReLU 雅可比=1，梯度直通到 w·x 的乘法）。act=−1 时输出 0、梯度全 0（死 ReLU）。"},
     ],
     "files": [
         {"loc": M(ENG, "add_bw_self"), "what": "加法雅可比 [1,1]"},
         {"loc": M(ENG, "mul_bw_self"), "what": "乘法雅可比 [b,a]"},
         {"loc": M(ENG, "pow_bw"), "what": "幂雅可比 [n·xⁿ⁻¹]"},
         {"loc": M(ENG, "relu_bw"), "what": "ReLU 雅可比 [x>0]"},
         {"loc": M(ENG, "sub_impl"), "what": "减法复用加法"},
         {"loc": M(ENG, "div_impl"), "what": "除法复用乘法+幂"},
     ],
     "params": [],
     "flow": [
         "输入：算子的输入值与上游梯度 out.grad",
         "处理：局部雅可比 × out.grad，累加到各输入",
         "输出：输入节点的 grad 增量",
     ],
     "why": [
         {"t": "p", "x": f"为什么 ReLU 用 (out.data>0) 而不是 (self.data>0)？两者在 ReLU 处等价（out=max(0,self)，out>0 ⇔ self>0），但用 out 避免重复读 self。源码选择 out.data（{M(ENG,'relu_bw')}）。x=0 处导数不存在，实现取 0（次梯度约定）。"},
         {"t": "note", "kind": "infer", "x": "「x=0 取 0 是次梯度约定」是推断；源码 (out.data>0) 在 out=0 时给 0，未注释解释。"},
     ],
     "pitfalls": [
         {"wrong": "ReLU 处处可导", "right": "x=0 不可导，实现取次梯度 0。x<0 导数 0 → 死 ReLU。LeakyReLU/GELU 就是为修这个。", "loc": M(ENG, "relu_bw")},
         {"wrong": "除法是独立算子", "right": "micrograd 里 a/b = a·b⁻¹，复用乘法+幂的雅可比。少一个公式少一个 bug。", "loc": M(ENG, "div_impl")},
     ],
     "labs": [{"id": "relu", "title": "ReLU 梯度实验台：死区可视化",
               "sub": "拖输入 x 过 0，看输出与梯度断崖。对比 LeakyReLU 的负区间小斜率。"}],
     "seq": [],
     },
    {"id": "m4", "tag": "积木 2", "title": "链式法则=矩阵乘法",
     "lead": "复合函数的导数=各层导数相乘。反向传播的「反向」只是乘法结合律的选择：从标量端开始乘，每步都是矩阵×向量。",
     "analogy": "汇率换算：人民币→美元→欧元→日元。总汇率=三段汇率相乘。从日元端往回算（反向）每次是「一个数×一张表」；从人民币端往前算（前向）每次是「表×表」。结果一样，计算量不同。",
     "defn": "链式法则（Chain Rule）：J_{f∘g}(x) = J_f(g(x)) · J_g(x)。反向模式：从输出端开始，vᵀ←vᵀ·J_i（向量-雅可比积 VJP）。前向模式：从输入端，J←J_i·J（雅可比-向量积 JVP）。",
     "purpose": [
         {"t": "p", "x": f"教学例 f=(a·b)(a+b) 的雅可比连乘：J_f（对 d,e）=[e, d]=[1,−6]；J_d（对 a,b）=[b,a]=[3,−2]；J_e（对 a,b）=[1,1]。a 的总导数 = J_f·[J_d 的 a 列 + J_e 的 a 列] = 1×3 + (−6)×1 = −3 ✓。分叉处是「雅可比列相加」——对应源码的 +=。"},
         {"t": "p", "x": "为什么反向便宜？设网络 n 层、每层 d 维、输出标量。反向：每步 VJP 是 O(d²)，共 n 步 O(nd²)。前向：每步 JVP 要对 d 个输入各算一次，O(nd³)。d=百万时差距是百万倍。"},
         {"t": "note", "kind": "src", "x": f"micrograd 的 grad += other.data * out.grad 就是 VJP 的标量形式：out.grad 是上游行向量（1×1），other.data 是局部雅可比元素（{M(ENG,'mul_bw_self')}）。张量版 ggml 用 ggml_acc 把梯度累加进 grad_accs（{G(C,'acc_fn')} · {G(IMPL,'cg_grad_accs')}）。"},
     ],
     "files": [
         {"loc": M(ENG, "mul_bw_self"), "what": "VJP 标量形式"},
         {"loc": M(ENG, "add_bw_self"), "what": "加法 VJP：原样分配"},
         {"loc": G(C, "acc_fn"), "what": "ggml_acc：张量梯度累加"},
         {"loc": G(IMPL, "cg_grad_accs"), "what": "cgraph 的梯度累加器数组"},
     ],
     "params": [],
     "flow": [
         "输入：上游梯度 out.grad（行向量）",
         "处理：× 局部雅可比 → 累加到输入 grad",
         "输出：输入梯度。多层连乘=链式法则",
     ],
     "why": [
         {"t": "p", "x": "为什么乘法满足结合律就能选方向？(J₃J₂)J₁ = J₃(J₂J₁)。从右往左（反向）先算 J₂J₁ 是矩阵×矩阵；但若最右是向量（标量损失的梯度），J₃·(J₂·(J₁·v)) 每步都是矩阵×向量。反向传播=利用结合律选最便宜的乘法顺序。"},
     ],
     "pitfalls": [
         {"wrong": "反向传播是独立于链式法则的算法", "right": "它就是链式法则+动态规划（缓存中间梯度避免重算）。没有新数学。", "loc": None},
         {"wrong": "前向模式没用", "right": "输入少输出多时前向更便宜（如敏感性分析）。JAX 的 jvp 就是前向模式。方向选择取决于输入输出维度。", "loc": None},
     ],
     "labs": [{"id": "chain", "title": "链式法则实验台：三段汇率连乘",
               "sub": "f=g(h(x)) 三层标量函数。看每层局部导数与总导数的乘积关系，反向/前向两种顺序对照。"}],
     "seq": [],
     },
    {"id": "m5", "tag": "积木 3", "title": "拓扑排序与梯度累加",
     "lead": "backward() 的两个工程关键：拓扑排序保证「用到梯度时已算完」，+= 保证「分叉处梯度求和」。这两点错一个，训练就静默出错。",
     "analogy": "编译依赖：先编译底层库再编译上层应用（拓扑序）。一个库被多个应用用，它的「被引用计数」要累加（+=）而不是覆盖。梯度传播完全同构。",
     "defn": "拓扑排序（Topological Sort）：DAG 的线性序，父在子前。micrograd 用 DFS 后序 append 实现。梯度累加：节点被多个孩子使用时，∂L/∂v = Σ_孩子 ∂L/∂child·∂child/∂v（多元链式法则的求和）。",
     "purpose": [
         {"t": "p", "x": f"build_topo 的 DFS：visited 集合防重，递归 _prev 后 append 自己 → 父先子后（{M(ENG,'build_topo')} · {M(ENG,'topo_append')}）。逆序遍历时，节点 v 的所有孩子已在 v 之前处理完，v.grad 已收齐——此时调 v._backward 把梯度往下分才正确。"},
         {"t": "p", "x": f"分叉例（scan.py 运行源码）：y=x·x，x=3 → y=9。x 被乘法用两次：x.grad += x.data·y.grad 两次 = 3+3 = 6 = 2x ✓。若用 = 覆盖，x.grad=3（错一半）。源码用 +=（{M(ENG,'mul_bw_self')}）。"},
         {"t": "note", "kind": "src", "x": f"zero_grad 在 Module 基类：for p in parameters(): p.grad=0（{M(NN,'zero_grad')} · {M(NN,'zero_impl')}）。demo 训练环每步先 zero_grad 再 backward（{NB(DEMO,'zero_grad')}）——因为 += 会跨步累加。"},
         {"t": "p", "x": f"ggml 张量版：cgraph 的 grad_accs 数组专门存累加器（{G(IMPL,'cg_grad_accs')}），ggml_acc 算子把梯度加到指定偏移（{G(C,'acc_fn')}）。ggml_opt 每步 ggml_graph_reset 清梯度（{G(OPT,'graph_reset')}）——对应 zero_grad。"},
     ],
     "files": [
         {"loc": M(ENG, "build_topo"), "what": "DFS 拓扑排序"},
         {"loc": M(ENG, "reverse"), "what": "逆序遍历"},
         {"loc": M(ENG, "mul_bw_self"), "what": "+= 累加"},
         {"loc": M(NN, "zero_grad"), "what": "Module.zero_grad"},
         {"loc": G(IMPL, "cg_grad_accs"), "what": "ggml 梯度累加器"},
         {"loc": G(OPT, "graph_reset"), "what": "ggml 每步清梯度"},
     ],
     "params": [
         {"name": "grad 清零时机", "default": "每步 backward 前", "note": "不 zero_grad 会跨步累加，训练发散", "loc": NB(DEMO, "zero_grad")},
     ],
     "flow": [
         "输入：算图 DAG",
         "处理：DFS 拓扑序 → 逆序 → 每节点 _backward 把梯度 += 给输入",
         "输出：叶子梯度。分叉处自动求和",
     ],
     "why": [
         {"t": "p", "x": "为什么 DFS 后序就是拓扑序？后序 append 保证：append(v) 时 v 的所有后代已 append。所以列表里后代在前、祖先在后——逆序即「祖先在前」的反向传播序。无需 Kahn 算法的入度表，DFS 一遍搞定。"},
     ],
     "pitfalls": [
         {"wrong": "梯度用 = 赋值更干净", "right": "分叉处会丢梯度。y=x² 的导数 2x 来自两条路径各贡献 x——必须 +=。这是 micrograd 最易踩的坑。", "loc": M(ENG, "mul_bw_self")},
         {"wrong": "拓扑排序可以省", "right": "乱序调用 _backward 会用到未算完的梯度（默认 0），静默算错。DAG 必须拓扑序。", "loc": M(ENG, "build_topo")},
     ],
     "labs": [{"id": "topo", "title": "拓扑排序实验台：f=(ab)(a+b) 算图",
               "sub": "单步看 DFS 建序与逆序传播。高亮当前节点，显示 grad 累加过程。分叉节点 a 特别标注。"}],
     "seq": [],
     },
    {"id": "m6", "tag": "积木 4", "title": "从标量到张量：ggml 的反向",
     "lead": "micrograd 的 grad 是标量，ggml 的 grad 是张量。结构完全同构：cgraph.grads 对应 Value.grad，ggml_acc 对应 +=，graph_reset 对应 zero_grad。",
     "analogy": "从「一个人追责」到「一个部门追责」：逻辑一样（拓扑序+局部分配+累加），只是每个节点的责任从「一个数」变成「一张表」。",
     "defn": "张量反向：每个算子的 VJP 是张量运算（如 mul_mat 的梯度涉及转置乘）。ggml 用 cgraph 的 grads/grad_accs 数组管理，ggml_acc 做带偏移的累加。",
     "purpose": [
         {"t": "p", "x": f"cgraph 有 grads（nodes 的梯度输出）与 grad_accs（累加器）两个数组（{G(IMPL,'cg_grads')} · {G(IMPL,'cg_grad_accs')}）。注释原话：「the outputs of these tensors are the gradients of the nodes」（{G(IMPL,'cg_grads')}）。"},
         {"t": "p", "x": f"ggml_acc(a,b,nb1,nb2,nb3,offset)：把 b 累加到 a 的指定偏移处（{G(C,'acc_fn')}）。内核 ggml_compute_forward_acc_f32 用 ggml_vec_add_f32 逐元素加（{G(OPS,'acc_vadd')}），Apple 平台走 vDSP_vadd（{G(OPS,'acc_vdsp')}）。非 inplace 时先 memcpy 再 barrier 同步（{G(OPS,'acc_memcpy')} · {G(OPS,'acc_barrier')}）。"},
         {"t": "note", "kind": "src", "x": f"ggml_opt 每步 ggml_graph_reset(opt_ctx->gb_grad) 清梯度图（{G(OPT,'graph_reset')}），对应 micrograd 的 zero_grad。训练循环 ggml_opt_fit 编排 forward→backward→opt_step（{G(OPT,'opt_fit')}）。"},
         {"t": "p", "x": "mul_mat 的张量雅可比：Y=A·Bᵀ 时 ∂L/∂A = (∂L/∂Y)·B，∂L/∂B = (∂L/∂Y)ᵀ·A——又是矩阵乘。反向传播的每步 VJP 在张量版里还是 GEMM，这就是「训练比推理贵 ~2 倍」的来源（前向 1 次 GEMM，反向 2 次）。"},
     ],
     "files": [
         {"loc": G(IMPL, "cg_grads"), "what": "grads 数组"},
         {"loc": G(IMPL, "cg_grad_accs"), "what": "grad_accs 累加器"},
         {"loc": G(C, "acc_fn"), "what": "ggml_acc 构图"},
         {"loc": G(OPS, "acc_fwd"), "what": "acc 内核"},
         {"loc": G(OPT, "graph_reset"), "what": "每步清梯度"},
     ],
     "params": [
         {"name": "acc inplace", "default": "false/true 两版", "note": "ggml_acc vs ggml_acc_inplace；inplace 省 memcpy", "loc": G(C, "acc_inplace")},
     ],
     "flow": [
         "输入：前向 cgraph + 损失",
         "处理：反向图遍历 → 每算子 VJP（GEMM）→ ggml_acc 累加",
         "输出：每个参数张量的 grad。opt_step 更新",
     ],
     "why": [
         {"t": "p", "x": f"为什么 acc 要区分 inplace？非 inplace 先把 a 拷到 dst 再加 b（保护 a）；inplace 直接改 a。反向传播中梯度累加器可以被原地改（它是专用缓冲），省一次 memcpy（{G(C,'acc_inplace')} · {G(OPS,'acc_memcpy')}）。"},
     ],
     "pitfalls": [
         {"wrong": "张量反向与标量反向是两套理论", "right": "同一套链式法则，只是雅可比元素从数变成子矩阵。micrograd 懂了，PyTorch/ggml 的 backward 只是「数组版」。", "loc": None},
         {"wrong": "训练与推理算力相同", "right": "反向每层多 2 次 GEMM（对 A 和对 B 的梯度），训练 ≈ 3× 推理 FLOPs。这是经验法则，源码未给精确比例。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
    {"id": "m7", "tag": "落地", "title": "训练闭环：前向→反向→更新",
     "lead": "把本课接回大模型：demo.ipynb 的 100 步训练环就是「前向建图→backward→SGD 更新」的循环。ggml 的 ggml_opt_fit 是同一闭环的张量版。",
     "analogy": "健身循环：训练（前向）→ 复盘哪里做错（反向）→ 调整动作（更新）→ 再训练。100 步循环，每步都让损失下降一点。",
     "defn": "训练循环：for step: loss=forward(x); zero_grad(); loss.backward(); for p: p.data -= lr*p.grad。micrograd demo 用 MLP(2,[16,16,1]) + SVM hinge loss + L2 正则。",
     "purpose": [
         {"t": "p", "x": f"demo.ipynb 训练环（源码锚点）：for k in range(100)（{NB(DEMO,'loop')}）→ total_loss,acc=loss()（{NB(DEMO,'forward')}）→ model.zero_grad()（{NB(DEMO,'zero_grad')}）→ total_loss.backward()（{NB(DEMO,'backward')}）→ learning_rate=1.0−0.9k/100（{NB(DEMO,'lr')}）→ p.data -= lr*p.grad（{NB(DEMO,'update')}）。学习率从 1.0 线性衰减到 0.1。"},
         {"t": "p", "x": f"损失函数：hinge loss (1−y·score).relu() 平均（{NB(DEMO,'hinge')} · {NB(DEMO,'data_loss')}）+ L2 正则 alpha=1e-4·Σp²（{NB(DEMO,'reg_alpha')} · {NB(DEMO,'reg_loss')}）。模型 MLP(2,[16,16,1])（{NB(DEMO,'mlp')}）：2 输入→16→16→1 输出，两层 ReLU + 末层线性。"},
         {"t": "note", "kind": "src", "x": f"MLP 末层 nonlin=False（{M(NN,'layers')}：nonlin=i!=len(nouts)-1）——输出层不接 ReLU，因为 hinge loss 需要负分数。Neuron 的 act=sum(w·x)+b 再 relu（{M(NN,'act')} · {M(NN,'act_relu')}）。"},
         {"t": "p", "x": f"ggml 张量版闭环：ggml_opt_fit 编排 epoch→batch→forward→backward→opt_step_adamw/sgd（{G(OPT,'opt_fit')} · {G(OPS,'sgd_update')}）。mnist 示例 784→500→10 用 AdamW+交叉熵（解方程课讲过）。micrograd 的 p.data-=lr·grad 与 ggml 的 w=w·keep−αg 是同一公式。"},
     ],
     "files": [
         {"loc": NB(DEMO, "loop"), "what": "100 步训练环"},
         {"loc": NB(DEMO, "lr"), "what": "学习率衰减 1.0→0.1"},
         {"loc": NB(DEMO, "hinge"), "what": "SVM hinge loss"},
         {"loc": M(NN, "mlp"), "what": "MLP 类"},
         {"loc": M(NN, "layers"), "what": "末层 nonlin=False"},
         {"loc": G(OPT, "opt_fit"), "what": "ggml 训练主循环"},
     ],
     "params": [
         {"name": "训练步数", "default": "100（demo）", "note": "小数据集足够收敛", "loc": NB(DEMO, "loop")},
         {"name": "学习率", "default": "1.0−0.9k/100", "note": "线性衰减：开始大步探索，后期小步精调", "loc": NB(DEMO, "lr")},
         {"name": "L2 alpha", "default": "1e-4", "note": "正则强度：防过拟合", "loc": NB(DEMO, "reg_alpha")},
         {"name": "MLP 结构", "default": "2→[16,16]→1", "note": "两隐层各 16 神经元", "loc": NB(DEMO, "mlp")},
     ],
     "flow": [
         "输入：数据 (X,y)、模型参数",
         "处理：100 步 × (前向→zero_grad→backward→SGD)",
         "输出：训练好的参数。损失下降，准确率上升",
     ],
     "why": [
         {"t": "p", "x": "为什么学习率要衰减？开始参数随机，大梯度大步走快速接近谷底；后期接近最优，大步会震荡，小步精调。1.0→0.1 的线性衰减是最简单的调度。ggml 的 get_opt_pars 回调可按 epoch 返回不同参数（mnist 用默认常数）。"},
     ],
     "pitfalls": [
         {"wrong": "backward 后直接更新，不用 zero_grad", "right": "梯度跨步累加，第二步起 grad 是历史总和，更新方向错。demo 每步先 zero_grad。", "loc": NB(DEMO, "zero_grad")},
         {"wrong": "输出层也接 ReLU", "right": "hinge loss 需要负分数（错分类时 score<0），ReLU 会把负分截成 0 丢信息。末层 nonlin=False。", "loc": M(NN, "layers")},
     ],
     "labs": [{"id": "train", "title": "训练闭环实验台：100 步损失曲线",
               "sub": "模拟 micrograd demo 的训练环（教学简化）。拖学习率/衰减看损失曲线，理解 zero_grad 的作用。"}],
     "seq": [],
     },
    {"id": "m8", "tag": "验证", "title": "动手验证：跑 micrograd、画算图、对梯度",
     "lead": "三条实验：跑 demo.ipynb 看损失下降；用 trace_graph 画算图；手工雅可比对照源码梯度。",
     "analogy": "学完追责理论，看一次真实的公司复盘（demo 训练），画出组织架构图（trace_graph），再手工算一遍责任分配对照。",
     "defn": "验证驱动学习：每个概念配可运行实验，梯度数值与手工推导对照。",
     "purpose": [
         {"t": "h", "x": "实验 1：跑 demo.ipynb"},
         {"t": "p", "x": f"<code>cd ~/git/micrograd && pip install -e . && jupyter notebook demo.ipynb</code>。观察 100 步损失从 ~1 降到 ~0.01，准确率到 100%。训练环在 cell 7（{NB(DEMO,'loop')}）。"},
         {"t": "h", "x": "实验 2：画算图"},
         {"t": "p", "x": f"trace_graph.ipynb 的 trace(root) 收集节点/边，draw_dot 用 graphviz 画 SVG（{NB(TRACE,'trace')} · {NB(TRACE,'draw')}）。对 f=(a·b)(a+b) 画图，对照本课 05 节的拓扑序实验台。"},
         {"t": "h", "x": "实验 3：手工雅可比对照"},
         {"t": "p", "x": "<code>python3 -c \"from micrograd.engine import Value; a=Value(-2); b=Value(3); d=a*b; e=a+b; f=d*e; f.backward(); print(a.grad, b.grad)\"</code> → −3.0 −8.0。手工：∂f/∂a=b(2a+b)=3×(−1)=−3 ✓；∂f/∂b=a(a+2b)=−2×4=−8 ✓。与 12 节 scan.py 复算一致。"},
         {"t": "note", "kind": "warn", "x": "demo.ipynb 依赖 sklearn/numpy/matplotlib（make_moons 数据）；未安装时先 pip install。graphviz 需系统安装 dot 命令。未在源码中确认所有环境依赖版本。"},
     ],
     "files": [
         {"loc": NB(TRACE, "trace"), "what": "trace：收集算图"},
         {"loc": NB(TRACE, "draw"), "what": "draw_dot：graphviz 可视化"},
         {"loc": NB(DEMO, "data"), "what": "make_moons 数据"},
     ],
     "params": [],
     "flow": ["输入：三个实验", "处理：跑训练/画图/对梯度", "输出：反向传播的肌肉记忆"],
     "why": [
         {"t": "p", "x": "为什么手工对梯度而不是只看 loss 下降？loss 下降可能掩盖梯度 bug（如分叉处 = 覆盖，loss 仍可能降但慢/错）。逐节点对照雅可比才能确认实现正确——这是 karpathy 设计 micrograd 的教学意图。"},
     ],
     "pitfalls": [
         {"wrong": "loss 下降=梯度正确", "right": "错误梯度也可能让 loss 降（只是次优）。必须逐节点对照解析导数。", "loc": None},
     ],
     "labs": [], "seq": [],
     },
]

# 数据结构：从 AST 解析的类/方法/成员
def value_fields():
    c = MC(ENG, "Value")
    return [{"name": m["name"], "type": m["expr"], "comment": "", "line": m["line"]} for m in c["members"]]

structs = [
    {"name": "Value（micrograd）", "loc": M(ENG, "value_class"), "kind": "class",
     "note": "标量节点：data + grad + _prev + _backward + _op。94 行引擎的核心。成员由 AST 解析。",
     "fields": value_fields()},
    {"name": "Value 的方法", "loc": M(ENG, "value_class"), "kind": "methods",
     "note": "每个运算符重载定义局部雅可比闭包。行号 AST 解析。",
     "fields": [{"name": m["name"], "type": f"line {m['line']}–{m['end']}", "comment": "", "line": m["line"]} for m in MC(ENG, "Value")["methods"]]},
    {"name": "Neuron / Layer / MLP", "loc": M(NN, "neuron"), "kind": "class",
     "note": "nn.py 三层封装。Neuron=sum(w·x)+b→relu；Layer=多 Neuron；MLP=多 Layer（末层线性）。",
     "fields": [
         {"name": "Neuron.w", "type": "[Value(uniform(-1,1))]*nin", "comment": "权重初始化", "line": FACTS["micrograd"][NN]["anchors"]["w_init"]["line"]},
         {"name": "Neuron.b", "type": "Value(0)", "comment": "偏置", "line": FACTS["micrograd"][NN]["anchors"]["b_init"]["line"]},
         {"name": "Neuron.act", "type": "sum(wi*xi)+b", "comment": "前向", "line": FACTS["micrograd"][NN]["anchors"]["act"]["line"]},
         {"name": "MLP.layers", "type": "Layer(sz[i],sz[i+1],nonlin=i!=last)", "comment": "末层线性", "line": FACTS["micrograd"][NN]["anchors"]["layers"]["line"]},
     ]},
    {"name": "ggml cgraph 梯度字段", "loc": G(IMPL, "cgraph"), "kind": "struct",
     "note": "张量版反向的家当：grads/grad_accs 数组。",
     "fields": [
         {"name": "grads", "type": "ggml_tensor**", "comment": "nodes 的梯度输出", "line": FACTS["ggml"]["anchors"][IMPL]["cg_grads"]["line"]},
         {"name": "grad_accs", "type": "ggml_tensor**", "comment": "梯度累加器", "line": FACTS["ggml"]["anchors"][IMPL]["cg_grad_accs"]["line"]},
     ]},
    {"name": "算图数值（scan.py 运行源码）", "loc": "micrograd 真实运行", "kind": "实例",
     "note": "f=(a·b)(a+b)，a=−2,b=3。梯度由源码算出，与手工雅可比 assert 一致。",
     "fields": [{"name": n["name"], "type": f"data={n['data']:g}, grad={n['grad']:g}", "comment": "", "line": 0} for n in rd["nodes"]]},
]

params = [
    {"n": "grad 初始值", "c": "micrograd", "d": "0", "x": "__init__ 设 0。backward 前必须 zero_grad。", "I": 3, "F": 2, "T": True, "loc": M(ENG, "grad_zero")},
    {"n": "种子梯度", "c": "micrograd", "d": "1", "x": "self.grad=1：∂输出/∂输出。链式法则起点。", "I": 2, "F": 1, "T": False, "loc": M(ENG, "seed")},
    {"n": "累加 vs 赋值", "c": "micrograd", "d": "+=", "x": "分叉处必须累加。用 = 会丢梯度，静默出错。", "I": 3, "F": 1, "T": True, "loc": M(ENG, "mul_bw_self")},
    {"n": "ReLU 负区间", "c": "micrograd", "d": "梯度 0", "x": "死 ReLU：x<0 梯度永远 0。LeakyReLU 修这个。", "I": 2, "F": 1, "T": True, "loc": M(ENG, "relu_bw")},
    {"n": "训练步数", "c": "demo", "d": "100", "x": "demo.ipynb 训练环。", "I": 1, "F": 2, "T": False, "loc": NB(DEMO, "loop")},
    {"n": "学习率调度", "c": "demo", "d": "1.0−0.9k/100", "x": "线性衰减 1.0→0.1。开始大步后期小步。", "I": 2, "F": 3, "T": False, "loc": NB(DEMO, "lr")},
    {"n": "L2 alpha", "c": "demo", "d": "1e-4", "x": "正则强度。防过拟合。", "I": 2, "F": 2, "T": False, "loc": NB(DEMO, "reg_alpha")},
    {"n": "MLP 结构", "c": "demo", "d": "2→[16,16]→1", "x": "两隐层 16 神经元，末层线性。", "I": 1, "F": 2, "T": False, "loc": NB(DEMO, "mlp")},
    {"n": "末层 nonlin", "c": "nn.py", "d": "False", "x": "输出层不接 ReLU（hinge 需要负分数）。", "I": 2, "F": 1, "T": True, "loc": M(NN, "layers")},
    {"n": "权重初始化", "c": "nn.py", "d": "uniform(-1,1)", "x": "Neuron 权重随机初始化。", "I": 1, "F": 1, "T": False, "loc": M(NN, "w_init")},
    {"n": "acc inplace", "c": "ggml", "d": "false/true", "x": "inplace 省 memcpy。梯度累加器可原地改。", "I": 1, "F": 1, "T": False, "loc": G(C, "acc_inplace")},
    {"n": "sgd.alpha", "c": "ggml", "d": "1e-3", "x": "ggml SGD 默认学习率（解方程课详解）。", "I": 2, "F": 3, "T": False, "loc": G(OPT, "sgd_alpha")},
]

criteria = [
    {"k": "影响大（I=3）", "x": "弄错训练静默出错：grad 初始、+= 累加、zero_grad 时机。"},
    {"k": "常调（F=3）", "x": "训练日常必调：学习率。"},
    {"k": "易误解（T）", "x": "与直觉相反：+= 不是 =、末层不接 ReLU、死 ReLU、grad 初始 0。"},
]

node_rows = "".join(
    f"<tr><td><code>{n['name']}</code></td><td style='font-family:var(--mono)'>{n['data']:g}</td><td style='font-family:var(--mono);font-weight:700;color:var(--accent-ink)'>{n['grad']:g}</td></tr>"
    for n in rd["nodes"])

factsHTML = f"""
<div class="hero">
  <div style="font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700">FACTS &amp; RECOMPUTE</div>
  <h2>事实表与数值复算</h2>
  <p>梯度数值由 scan.py <b>直接 import 真实 micrograd 源码</b>运行得出（不是复制品），再与手工雅可比对照 assert。这是本课最强的可信度保证。</p>
</div>
<h3 class="sec">算图 f=(a·b)(a+b) <span class="sub">a=−2, b=3</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>节点</th><th>data（前向）</th><th>grad（反向，源码运行）</th></tr></thead>
<tbody>{node_rows}</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>手工雅可比：∂f/∂a=b(2a+b)={rd['manual_da']:g}，∂f/∂b=a(a+2b)={rd['manual_db']:g}。与源码 grad 逐位一致（scan.py assert |diff|&lt;1e-12）。</div>
<h3 class="sec">局部雅可比对照</h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>算子</th><th>∂/∂左输入</th><th>∂/∂右输入</th><th>源码</th></tr></thead>
<tbody>
<tr><td>d=a·b</td><td>b={rd['jacobian_rows']['d']['da']:g}</td><td>a={rd['jacobian_rows']['d']['db']:g}</td><td>{M(ENG,'mul_bw_self')}</td></tr>
<tr><td>e=a+b</td><td>1</td><td>1</td><td>{M(ENG,'add_bw_self')}</td></tr>
<tr><td>f=d·e</td><td>e={rd['jacobian_rows']['f']['dd']:g}</td><td>d={rd['jacobian_rows']['f']['de']:g}</td><td>{M(ENG,'mul_bw_self')}</td></tr>
</tbody></table></div>
<h3 class="sec">神经元与分叉例 <span class="sub">源码运行</span></h3>
<div class="tbl-wrap"><table class="tbl">
<thead><tr><th>例</th><th>输入</th><th>输出</th><th>梯度</th></tr></thead>
<tbody>
<tr><td>ReLU 神经元</td><td>w=[2,−3], x=[1.5,−0.5], b=0.5</td><td>act=5, out=5</td><td>w₀={ne['grads']['w0']:g}, w₁={ne['grads']['w1']:g}, b={ne['grads']['b']:g}</td></tr>
<tr><td>死 ReLU</td><td>act=−1</td><td>out=0</td><td>grad=0（负区间杀死）</td></tr>
<tr><td>分叉 y=x·x</td><td>x=3</td><td>y=9</td><td>x.grad=6=3+3（两条路径累加）</td></tr>
</tbody></table></div>
<div class="note src"><span class="tag">源码明确</span>三例均由 scan.py import micrograd.engine.Value 运行，assert 验证。分叉例证明 += 的必要性：用 = 会得 3（错一半）。</div>
"""

glossary = [
    {"en": "Jacobian", "cn": "雅可比矩阵", "x": "向量函数的导数：J[i][j]=∂fᵢ/∂xⱼ。"},
    {"en": "Gradient", "cn": "梯度", "x": "标量函数的雅可比（行向量）的转置。∇L。"},
    {"en": "Hessian", "cn": "Hessian 矩阵", "x": "二阶导矩阵。牛顿法用，SGD 不用。"},
    {"en": "Chain Rule", "cn": "链式法则", "x": "复合函数导数=各层导数相乘。J_{f∘g}=J_f·J_g。"},
    {"en": "Backpropagation", "cn": "反向传播", "x": "链式法则+动态规划：从输出往输入乘雅可比。"},
    {"en": "Reverse-mode AD", "cn": "反向模式自动微分", "x": "从输出端开始 VJP。输入多输出少时便宜。"},
    {"en": "Forward-mode AD", "cn": "前向模式自动微分", "x": "从输入端 JVP。输入少输出多时便宜。"},
    {"en": "VJP", "cn": "向量-雅可比积", "x": "vᵀ·J：反向传播每步的运算。"},
    {"en": "JVP", "cn": "雅可比-向量积", "x": "J·v：前向传播每步的运算。"},
    {"en": "Computational Graph", "cn": "计算图", "x": "算子节点+张量边的 DAG。前向建图反向求导。"},
    {"en": "Topological Sort", "cn": "拓扑排序", "x": "DAG 线性序，父在子前。micrograd 用 DFS 后序。"},
    {"en": "Closure", "cn": "闭包", "x": "捕获上下文的函数。_backward 闭包存局部雅可比。"},
    {"en": "Gradient Accumulation", "cn": "梯度累加", "x": "分叉处梯度求和（+=）。多元链式法则的求和项。"},
    {"en": "zero_grad", "cn": "梯度清零", "x": "每步 backward 前清 grad，防跨步累加。"},
    {"en": "Seed Gradient", "cn": "种子梯度", "x": "输出 grad=1：∂L/∂L。反向起点。"},
    {"en": "Dead ReLU", "cn": "死 ReLU", "x": "x<0 梯度 0，神经元不再更新。"},
    {"en": "Subgradient", "cn": "次梯度", "x": "不可导点的广义导数。ReLU 在 0 处取 0。"},
    {"en": "Hinge Loss", "cn": "合页损失", "x": "max(0,1−y·score)。SVM 的损失。"},
    {"en": "L2 Regularization", "cn": "L2 正则", "x": "α·Σw²：惩罚大权重防过拟合。"},
    {"en": "Learning Rate Decay", "cn": "学习率衰减", "x": "训练后期减小步长。demo 用 1.0→0.1 线性。"},
    {"en": "MLP", "cn": "多层感知机", "x": "全连接层堆叠。demo 用 2→16→16→1。"},
    {"en": "grad_accs", "cn": "梯度累加器", "x": "ggml cgraph 的累加缓冲数组。"},
    {"en": "ggml_acc", "cn": "累加算子", "x": "带偏移的张量加法。反向梯度累加用。"},
    {"en": "Autograd", "cn": "自动微分", "x": "框架自动算梯度的机制。micrograd 是最小实现。"},
]

checklist = [
    {"i": "Value 存 data/grad/_prev/_backward/_op", "c": "源码支撑", "loc": MJ(ENG, "init", "grad_zero", "prev", "op"), "n": "AST 解析 __init__ 成员"},
    {"i": "grad 初始 0，_backward 初始空操作", "c": "源码支撑", "loc": MJ(ENG, "grad_zero", "bw_noop"), "n": "__init__ 两行"},
    {"i": "加法雅可比 [1,1]", "c": "源码支撑", "loc": MJ(ENG, "add_bw_self", "add_bw_other"), "n": "self.grad += out.grad"},
    {"i": "乘法雅可比 [other, self]", "c": "源码支撑", "loc": MJ(ENG, "mul_bw_self", "mul_bw_other"), "n": "self.grad += other.data*out.grad"},
    {"i": "幂雅可比 [n·xⁿ⁻¹]", "c": "源码支撑", "loc": M(ENG, "pow_bw"), "n": "self.grad += (other*self.data**(other-1))*out.grad"},
    {"i": "ReLU 雅可比 [out>0]", "c": "源码支撑", "loc": M(ENG, "relu_bw"), "n": "self.grad += (out.data>0)*out.grad"},
    {"i": "backward=拓扑+种子1+逆序闭包", "c": "源码支撑", "loc": MJ(ENG, "build_topo", "seed", "reverse", "call_bw"), "n": "三行核心"},
    {"i": "拓扑排序注释原话", "c": "注释说明", "loc": M(ENG, "topo_cmt"), "n": "「topological order all of the children in the graph」"},
    {"i": "链式法则注释原话", "c": "注释说明", "loc": M(ENG, "chain_cmt"), "n": "「go one variable at a time and apply the chain rule to get its gradient」"},
    {"i": "f=(ab)(a+b) 梯度 a=−3,b=−8", "c": "源码支撑", "loc": "scan.py import 真实源码运行", "n": "与手工雅可比 assert 一致（|diff|<1e-12）"},
    {"i": "分叉 y=x² 梯度 6=3+3", "c": "源码支撑", "loc": "scan.py 运行 + " + M(ENG, "mul_bw_self"), "n": "+= 累加两条路径"},
    {"i": "死 ReLU：act=−1 梯度 0", "c": "源码支撑", "loc": "scan.py 运行 + " + M(ENG, "relu_bw"), "n": "负区间 (out>0)=0"},
    {"i": "减法=加负、除法=乘负幂", "c": "源码支撑", "loc": MJ(ENG, "sub_impl", "div_impl"), "n": "复用算子雅可比"},
    {"i": "zero_grad 在 Module 基类", "c": "源码支撑", "loc": MJ(NN, "zero_grad", "zero_impl"), "n": "for p: p.grad=0"},
    {"i": "demo 训练环 100 步 + lr 衰减", "c": "源码支撑", "loc": NB(DEMO, "loop") + " · " + NB(DEMO, "lr"), "n": "notebook cell 锚点"},
    {"i": "MLP 末层 nonlin=False", "c": "源码支撑", "loc": M(NN, "layers"), "n": "nonlin=i!=len(nouts)-1"},
    {"i": "ggml cgraph 有 grads/grad_accs", "c": "源码支撑", "loc": GJ(IMPL, "cg_grads", "cg_grad_accs"), "n": "结构体字段"},
    {"i": "grads 注释原话", "c": "注释说明", "loc": G(IMPL, "cg_grads"), "n": "「the outputs of these tensors are the gradients of the nodes」"},
    {"i": "ggml_acc 做梯度累加", "c": "源码支撑", "loc": GJ(C, "acc_fn") + " · " + G(OPS, "acc_vadd"), "n": "构图+内核 vec_add"},
    {"i": "ggml 每步 graph_reset 清梯度", "c": "源码支撑", "loc": G(OPT, "graph_reset"), "n": "ggml_graph_reset(gb_grad)"},
    {"i": "「反向比前向便宜因输出标量」", "c": "推断", "loc": "AD 理论", "n": "标准自动微分复杂度分析，源码未注释"},
    {"i": "「闭包设计为免查表」", "c": "推断", "loc": M(ENG, "bw_noop"), "n": "从代码结构推断教学意图"},
    {"i": "「训练≈3×推理 FLOPs」", "c": "推断", "loc": "经验法则", "n": "反向每层 2 次 GEMM 推出，源码未给精确比例"},
    {"i": "ReLU x=0 取 0 是次梯度约定", "c": "推断", "loc": M(ENG, "relu_bw"), "n": "(out>0) 在 0 处给 0，未注释解释"},
    {"i": "demo 依赖版本全环境一致", "c": "未确认", "loc": "未在源码中确认", "n": "动手节提示 pip install"},
]

genNote = f"""
<p>基线：micrograd master <code>{mg['commit']}</code>（{mg['date']}）+ ggml <code>{gg['commit']}</code>（{gg['date']}）。
micrograd 类/方法/成员由 AST 解析，notebook 用 cell#i:line 锚点。
<b>梯度数值由 scan.py 直接 import 真实 micrograd 源码运行</b>，与手工雅可比对照 assert——不是手抄、不是复制品。
ggml 锚点 {sum(len(v) for v in FACTS['ggml']['anchors'].values())} 个经 refs.py 校验。查不到的写「未在源码中确认」。</p>
"""

data = {
    "graphLab": {"nodes": rd["nodes"], "jacobian_rows": rd["jacobian_rows"]},
    "meta": {"title": "雅可比与反向传播", "slug": "linalg-jacobian", "commit": mg["commit"], "date": mg["date"],
             "stepCount": len(steps), "paramCount": len(params), "glossaryCount": len(glossary),
             "anchorCount": sum(len(v) for v in FACTS["ggml"]["anchors"].values()) + sum(len(v["anchors"]) for k, v in FACTS["micrograd"].items() if k.endswith(".py")) + sum(len(v) for k, v in FACTS["micrograd"].items() if k.endswith(".ipynb"))},
    "sections": SECTIONS, "homeHTML": homeHTML, "arch": arch,
    "modules": modules, "steps": steps,
    "pathLabels": ["完整路径", "关键路径"],
    "animNote": "关键路径 = 建图→乘法→加法→拓扑→种子→累加的骨架步。梯度数值由源码运行验证。",
    "structs": structs,
    "structsTitle": "数据结构浏览器：Value 与算图",
    "structsLead": "Value 成员/方法（AST 解析）、nn.py 三层封装、ggml 梯度字段、算图数值实例（源码运行）。",
    "structsExtra": "",
    "params": params, "criteria": criteria,
    "paramsLead": "按「影响大 / 常调 / 易误解」策展。micrograd 参数行号 AST/notebook 解析。",
    "factsHTML": factsHTML,
    "glossary": glossary,
    "glossaryLead": "英文 → 中文 → 一句话。",
    "checklist": checklist,
    "checkLead": "结论级说法逐条可核。梯度数值由真实源码运行验证（最强可信度）。",
    "genNote": genNote,
}

out = os.path.join(HERE, "..", "assets", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.__COURSE_DATA__ = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")
print(f"built {out}: {len(steps)} steps, {len(params)} params, {len(glossary)} glossary, {len(checklist)} checks")
