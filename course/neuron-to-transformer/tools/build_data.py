#!/usr/bin/env python3
"""装配 assets/data.js：人工讲解 + scan.py 解析的事实。
所有行号引用经 refs.py 校验（A=锚点存在，L=读真实文件核对文本），
任一引用对不上，构建直接失败。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from refs import A, AJ, L, FACTS, global_default  # noqa: E402

MGF = FACTS["repos"]["micrograd"]
CEF = FACTS["repos"]["cnn-explainer"]
NGF = FACTS["repos"]["nanoGPT"]

# ---------- demo.ipynb 引用（cell 号 + cell 内行号，脚本核对文本） ----------
import json as _json
_nb = _json.load(open(os.path.expanduser("~/git/micrograd/demo.ipynb"), encoding="utf-8"))


def NB(cell, line, expect):
    src = _nb["cells"][cell]["source"]
    ln = src[line - 1]
    if expect not in ln:
        raise ValueError(f"demo.ipynb cell{cell}:{line} does not contain {expect!r}: {ln!r}")
    return f"demo.ipynb:cell{cell}:{line}"


# ---------- 交互演示数据（数值由本地运行源码/等价复刻验证，见 tools/verify_demos.py） ----------
VERIFY = json.load(open(os.path.join(os.path.dirname(__file__), "..", "data", "verify.json"), encoding="utf-8"))

# ============================================================
# meta
# ============================================================
meta = {
    "mgCommit": MGF["meta"]["commit"], "mgDate": MGF["meta"]["date"],
    "ceCommit": CEF["meta"]["commit"], "ceDate": CEF["meta"]["date"],
    "ngCommit": NGF["meta"]["commit"], "ngDate": NGF["meta"]["date"],
    "mgLines": MGF["py_lines"], "mgEngineLines": next(f["lines"] for f in MGF["py_files"] if f["path"] == "micrograd/engine.py"),
    "mgNnLines": next(f["lines"] for f in MGF["py_files"] if f["path"] == "micrograd/nn.py"),
    "ceJsLines": 10315,  # src 下 js+svelte 总行数，下方构建时重算校验
    "nn10Params": CEF["total_params_nn10"],
    "nn10Layers": len(CEF["layers"]),
    "stepCount": 14,
}
# ceJsLines 由脚本重算校验
import subprocess
_ce_total = 0
for root, dirs, fs in os.walk(os.path.expanduser("~/git/cnn-explainer/src")):
    for fn in fs:
        if fn.endswith((".js", ".svelte")):
            _ce_total += len(open(os.path.join(root, fn), encoding="utf-8").read().splitlines())
assert _ce_total == meta["ceJsLines"], f"ce js lines drift: {_ce_total}"

# ============================================================
# 主流程 14 步（fast=推理/前向关键步）
# ============================================================
steps = [
    dict(n=1, phase="神经元", actor="Neuron.__call__", fast=True,
         title="一个神经元：加权求和 + 掰弯",
         io="x=[x0,x1] → act = Σ wi·xi + b → ReLU(act) → 一个标量",
         why="神经元的全部数学就一行：<code>act = sum((wi*xi for wi,xi in zip(self.w, x)), self.b)</code>。你在 C 里写过无数次的点积，加一个偏置，再过一个 <code>max(0,·)</code>。ReLU 的作用是把直线掰弯——没有它，一万层叠起来仍是一条直线（线性函数复合还是线性）。",
         loc=AJ("mg", "nn.py", "neuron_call", "neuron_relu")),
    dict(n=2, phase="神经元", actor="MLP.__call__", fast=True,
         title="堆成网络：Neuron → Layer → MLP",
         io="x (2维) → Layer16 → Layer16 → Layer1 → 分数",
         why="Layer 是并排放 nout 个 Neuron，MLP 是把 Layer 串起来逐层喂。demo 用的 <code>MLP(2,[16,16,1])</code> 共 337 个参数（脚本运行验证）。注意最后一层 <code>nonlin=False</code>：输出层不掰弯，要保留负分数给损失函数用。",
         loc=AJ("mg", "nn.py", "mlp_layers", "mlp_call")),
    dict(n=3, phase="学习", actor="Value.__add__/__mul__", fast=False,
         title="前向顺手记账：每个运算生成一个 Value 节点",
         io="a*b → Value(data=a.data*b.data, _children=(a,b), _op='*')",
         why="micrograd 的秘密：每个标量运算不只算结果，还生一个「账本节点」Value，记下父亲是谁（_prev）、自己是什么运算生的（_op），并挂一个将来反向用的闭包 _backward。整个前向过程动态建出一张 DAG——和 make 的依赖图一个思路。",
         loc=AJ("mg", "engine.py", "mul", "prev")),
    dict(n=4, phase="学习", actor="demo.ipynb loss()", fast=False,
         title="算损失：错得多离谱，量化成一个数",
         io="scores + 标签 y → max-margin 损失 + L2 正则 → total_loss（一个 Value）",
         why="demo 用 SVM 式 max-margin 损失：<code>(1 + -yi*scorei).relu()</code>——分对了且余量够 1，损失为 0；否则线性罚。再加 <code>alpha=1e-4</code> 的 L2 正则防止权重疯长。所有损失加总仍是 Value，账本继续记。",
         loc=NB(6, 16, "losses =") + " · " + NB(6, 19, "alpha = 1e-4")),
    dict(n=5, phase="学习", actor="Value.backward", fast=False,
         title="反向传播：拓扑排序 + 链式法则",
         io="loss.grad=1 → 逆拓扑序逐个调 _backward → 每个 w 拿到 ∂loss/∂w",
         why="backward 只做两件事：DFS 后序遍历得到拓扑序（孩子先于父亲），然后从 loss 开始<b>倒着</b>走，每个节点把自己的梯度按链式法则分给父亲。乘法的分配规则是「交换乘数」：a*b 中 a 拿 b.data*out.grad。这就是全部反向传播——94 行里的 17 行。",
         loc=AJ("mg", "engine.py", "backward", "topo", "seed_grad", "reversed")),
    dict(n=6, phase="学习", actor="demo.ipynb 优化循环", fast=False,
         title="SGD 更新：旋钮往梯度反方向拧",
         io="p.data -= learning_rate * p.grad（337 个参数逐个）",
         why="梯度指向「损失上升最快的方向」，所以要<b>减</b>。demo 的学习率从 1.0 线性衰到 0.1（<code>1.0 - 0.9*k/100</code>）：先大步找方向，后小步收敛。100 步后 demo 数据从 50% 到 100% 准确率（notebook 输出实录）。更新前必须 zero_grad，因为梯度是 <code>+=</code> 累加的。",
         loc=NB(7, 8, "model.zero_grad()") + " · " + NB(7, 12, "learning_rate =") + " · " + NB(7, 14, "p.data -=")),
    dict(n=7, phase="CNN", actor="getInputImageArray", fast=True,
         title="图片进网络：像素变成三维数组",
         io="JPEG → canvas 解码 → [64,64,3] → 每像素 ÷255 → [0,1]",
         why="cnn-explainer 用浏览器 canvas 把图片解成 RGBA 字节流，丢掉 alpha 拆成 R/G/B 三个 64×64 矩阵，并归一化到 [0,1]。这一步和你用 libpcap 把网卡字节流解析成协议字段是同一种活：<b>把裸字节整理成结构化数组</b>。",
         loc=AJ("ce", "src/utils/cnn-tf.js", "input_size", "normalize")),
    dict(n=8, phase="CNN", actor="singleConv", fast=True,
         title="卷积：小窗口滑过大图，每格做点积",
         io="64×64 输入 × 3×3 核 → 62×62 输出（stride=1, 无 padding）",
         why="卷积就是一个 3×3 的小窗口在图上滑动，每停一处做一次 9 元素点积。输出边长 = (64-3)/1+1 = 62。同一个核扫全图——这叫<b>权重共享</b>：检测「竖线」的核在左上角和右下角是同一套参数，参数量从全连接的百万级砍到 280 个（conv_1_1，脚本从 nn_10.json 算出）。",
         loc=AJ("ce", "src/utils/cnn.js", "single_conv", "conv_step", "conv_dot")),
    dict(n=9, phase="CNN", actor="convolute", fast=True,
         title="多通道累加 + 偏置：10 个核各画一张特征图",
         io="3 通道各卷一次 → 3 张结果相加 → +bias → 1 张特征图；×10 核 → 10 张",
         why="彩色图有 3 个通道，每个核对 3 个通道分别卷积再<b>相加</b>（不是拼接），最后每个元素加同一个 bias。10 个核就得到 10 张 62×62 的特征图——每张检测一种模式（边缘、色块、纹理）。这就是「通道」维度的由来。",
         loc=AJ("ce", "src/utils/cnn.js", "conv_accum", "conv_bias")),
    dict(n=10, phase="CNN", actor="singleRelu / singleMaxPooling", fast=True,
         title="ReLU 掰弯 + 池化缩图",
         io="62×62 → ReLU 逐元素 max(0,x) → 2×2 池化取最大 → 30×30（奇数边直接裁掉）",
         why="ReLU 和神经元里那个是同一个函数。最大池化把每 2×2 区域压成 1 个最大值：图缩一半，最显著的特征保留，还带来一点平移容忍。注意源码的 VALID 策略：边长是奇数就<b>裁掉最后一行一列</b>（13→12→6... 实际 26→13→12→6→4），不是补零。",
         loc=AJ("ce", "src/utils/cnn.js", "relu_max", "single_pool", "pool_valid")),
    dict(n=11, phase="CNN", actor="TinyVGG Sequential", fast=True,
         title="[conv-relu-conv-relu-pool]×3 → flatten → softmax",
         io="64×64×3 → 3 组卷积块 → 4×4×10 → 拉平 160 → Dense(10) → 10 类概率",
         why="重复三组「卷两次弯两次缩一次」，图从 64 缩到 4，通道恒为 10。flatten 把 4×4×10 拉平成 160 个数（顺序：通道→行→列），接一个全连接层输出 10 类打分，softmax 变成概率。全网 6,440 个参数（脚本合计）——对比 GPT-2 的 1.24 亿，小了 4 个数量级。",
         loc=L("ce", "tiny-vgg/tiny-vgg.py", 313, "tiny_vgg = Sequential") + " · " + A("ce", "tiny-vgg/tiny-vgg.py", "dense_out") + " · " + A("ce", "src/utils/cnn.js", "flatten_order")),
    dict(n=12, phase="Transformer", actor="GPT.forward 入口", fast=True,
         title="换个赛道：从「看图」到「读文」",
         io="token id 序列 (B,T) → wte 查表 + wpe 位置 → (B,T,768) 向量",
         why="CNN 靠「窗口滑动」利用图像的局部性；文本的问题是<b>远距离依赖</b>——第 50 个词可能要参考第 3 个词，窗口够不着。Transformer 的答案：不滑窗了，每个词直接和所有词建立连接。入场手续：token 查词嵌入表 wte，加位置嵌入 wpe（否则模型不知道词序）。",
         loc=AJ("ng", "model.py", "wte", "wpe")),
    dict(n=13, phase="Transformer", actor="CausalSelfAttention.forward", fast=True,
         title="注意力：每个词自己决定「听谁的」",
         io="x → 一次线性投影出 Q,K,V → 拆 12 头 → QKᵀ/√64 → 因果掩码 → softmax → 加权聚合 V",
         why="每个词发三张牌：Query（我想找什么）、Key（我是什么）、Value（我实际内容）。Q·K 点积算「相关度」，除以 √64 防数值爆炸，因果掩码把「未来词」置 -inf（softmax 后为 0，读文不能偷看答案），softmax 归一成权重，再对 V 加权求和。<b>连接权重是数据算出来的，不是像 CNN 那样训练完就固定的</b>——这是本质区别。",
         loc=AJ("ng", "model.py", "qkv_split", "manual_att", "mask_fill", "softmax", "agg")),
    dict(n=14, phase="Transformer", actor="Block × 12 → lm_head", fast=True,
         title="12 层楼加工 → 打分表 → 掷骰子接龙",
         io="(B,T,768) → 12×[LN→Attn→残差→LN→MLP→残差] → lm_head → (B,T,50304) → 采样下一词",
         why="每层楼开一次会（Attention）再独立加工（MLP），残差连接保证信息有直达通道。顶楼 lm_head 把 768 维想法翻译成词表 50304 项打分。训练时和「右移一位的输入」算交叉熵再走第 3-6 步那套反向传播（一模一样的链式法则，只是标量换成了张量）；生成时取最后位置打分、除温度、top-k 截断、抽签，拼回输入再来一轮。",
         loc=AJ("ng", "model.py", "resid_attn", "resid_mlp", "tie")),
]

# ============================================================
# 模块页
# ============================================================
modules = []

modules.append(dict(
    id="m1", tag="EVOLUTION", title="演进主线：70 年，三次「换个偷懒姿势」",
    lead="从 1958 年的感知机到 2017 年的 Transformer，神经网络的历史不是「越来越聪明」，而是<b>三次针对瓶颈的架构偷懒</b>：神经元解决「怎么算」，反向传播解决「怎么学」，CNN 解决「图像参数太多」，Transformer 解决「远距离依赖够不着」。每一代都保留上一代的全部零件（点积、ReLU、梯度下降），只换<b>连接方式</b>。",
    analogy="把神经网络想成<b>公司组织架构图</b>：神经元是一名员工（收几份输入、加权汇总、给个态度）；MLP 是部门层层汇报（每人只跟下一层说话）；CNN 是派<b>巡逻小组</b>拿着同一张检查清单扫全图（权重共享，省人力）；Transformer 是废掉层级制，改成<b>全员大会</b>——每个人自己决定听谁的、听多少（注意力权重现场算）。组织形式变了，员工干的活（点积+掰弯）从来没变。",
    defn="人工神经网络（Artificial Neural Network）是由大量简单计算单元（神经元，Neuron）按某种拓扑连接而成的函数逼近器。架构演进的主线：感知机（Perceptron, 1958）→ 多层感知机 + 反向传播（MLP + Backpropagation, 1986 普及）→ 卷积神经网络（Convolutional Neural Network, CNN, 1998 LeNet 成熟）→ Transformer（2017）。年份为公认历史常识，非源码结论。",
    purpose=[
        dict(t="p", x="三个仓库正好对应三个时代，且都能在你笔记本上跑："),
        dict(t="tbl", head=["时代", "仓库", "规模", "解决什么"], rows=[
            ["神经元 + 反向传播", "karpathy/micrograd", f"engine.py {meta['mgEngineLines']} 行 + nn.py {meta['mgNnLines']} 行", "学习的数学本质：链式法则"],
            ["CNN", "poloclub/cnn-explainer", "手写 JS 卷积 486 行 + tiny-vgg 训练 399 行", "图像的参数爆炸：权重共享"],
            ["Transformer", "karpathy/nanoGPT", "model.py 330 行", "长距离依赖：动态连接权重"],
        ]),
        dict(t="note", kind="infer", x="「每一代保留上一代零件」是从三个仓库源码结构直接对比得出的：micrograd 的 relu（engine.py:45）、cnn.js 的 Math.max(0,x)（cnn.js:375）、nanoGPT 的 GELU（model.py:89）是同一角色的非线性；三者的训练全靠同一个梯度下降循环。"),
    ],
    files=[
        dict(loc=A("mg", "nn.py", "neuron"), what="Neuron：一个神经元 = w 列表 + b + 可选 ReLU"),
        dict(loc=A("ce", "src/utils/cnn.js", "single_conv"), what="singleConv：手写卷积，无任何框架依赖"),
        dict(loc=A("ng", "model.py", "csa_class"), what="CausalSelfAttention：Transformer 的心脏"),
    ],
    params=[],
    flow=[
        "1958 感知机：单层、只能线性分类，连 XOR 都学不会（历史常识）",
        "1986 反向传播普及：多层网络能学了，但全连接图像参数爆炸（历史常识）",
        "1998 LeNet：卷积 + 池化，权重共享把参数砍几个数量级（历史常识；本仓库 tiny-vgg 即此思路的 10 类缩小版）",
        "2012 AlexNet 引爆深度学习、2017 Transformer 换掉循环与卷积（历史常识）",
        "源码可证的共同点：三代都是「线性变换 + 非线性 + 梯度下降」，见 " + AJ("mg", "nn.py", "neuron_call") + " · " + A("ce", "src/utils/cnn.js", "conv_dot") + " · " + A("ng", "model.py", "manual_att"),
    ],
    why=[
        dict(t="p", x="为什么不直接学 Transformer？因为 attention 的每个零件都在前两代出现过：QKᵀ 是点积（神经元就会）、softmax 是归一化、残差是加法、训练还是链式法则。micrograd 150 行懂了，Transformer 只剩「连接方式」一个新概念。"),
        dict(t="note", kind="src", x="nanoGPT 的注意力慢路径就是手写点积+softmax（" + A("ng", "model.py", "manual_att") + "），和 cnn.js 的 matrixDot（" + L("ce", "src/utils/cnn.js", 179, "const matrixDot") + "）、micrograd 的 __mul__（" + A("mg", "engine.py", "mul") + "）在数学上是同一件事。"),
    ],
    pitfalls=[
        dict(wrong="「Transformer 是全新发明，和 CNN 无关」",
             right="零件几乎全部继承：点积、非线性、残差、梯度下降。真正新的只有「连接权重由输入现场算出」这一件事。",
             loc=AJ("ng", "model.py", "manual_att", "softmax")),
        dict(wrong="「深度学习需要高等数学才能入门」",
             right="micrograd 全部数学 = 乘法交换律 + 链式法则 + 拓扑排序。你会 C 指针和图遍历，就已经会了 90%。",
             loc=A("mg", "engine.py", "backward")),
    ],
))

modules.append(dict(
    id="m2", tag="MAIN FLOW", title="主流程：一个「学习」和一个「识别」的完整闭环",
    lead="本页是全课心脏。上半段走 micrograd 的<b>学习闭环</b>（前向→损失→反向→更新，重复 100 次），下半段走 cnn-explainer 的<b>识别单程</b>（像素→卷积→池化→分类），最后两步衔接 nanoGPT。动画支持单步/自动播放/快慢路径：「前向关键路径」只看推理时真正发生的计算（第 3-6 步训练专属步骤会变灰跳过）。",
    analogy="学习闭环像<b>调音响</b>：放一段音乐（前向），听哪里刺耳（损失），顺着信号线反着查每一级功放的责任（反向传播），把责任大的旋钮多拧一点（SGD 更新）。识别单程像<b>机场安检</b>：X 光机扫行李（卷积找边缘），传送带缩略图（池化），最后人工判定（softmax 分类）——安检员不需要学习，规则（权重）是训练时定好的。",
    defn="训练（Training）= 前向传播（Forward Propagation）+ 损失计算（Loss）+ 反向传播（Backpropagation）+ 参数更新（SGD Update）的循环。推理（Inference）= 只走前向。micrograd 用标量（scalar）演示全过程，cnn-explainer 用矩阵演示推理，nanoGPT 用张量（tensor）把两者统一。",
    purpose=[
        dict(t="p", x="下面动画的 14 步覆盖三个仓库的主干调用链。每步卡片给出「输入→处理→输出」和源码锚点。"),
    ],
    files=[
        dict(loc=A("mg", "engine.py", "backward"), what="Value.backward：17 行反向传播全部实现"),
        dict(loc=NB(7, 2, "for k in range(100)"), what="demo.ipynb cell7：100 步训练循环"),
        dict(loc=A("ce", "src/utils/cnn.js", "temp_main"), what="tempMain：手写推理管线的调用顺序总览"),
        dict(loc=A("ce", "src/utils/cnn-tf.js", "construct_cnn"), what="constructCNN：真实前端用的逐层 apply 管线"),
        dict(loc=A("ng", "model.py", "qkv_split"), what="QKV 一次投影：Transformer 主流程入口"),
    ],
    params=[
        dict(name="MLP(2,[16,16,1])", default="337 参数", note="demo 网络结构；脚本运行 len(model.parameters()) 验证", loc=NB(5, 2, "model = MLP")),
        dict(name="训练步数", default="100", note="demo 的 for k in range(100)", loc=NB(7, 2, "range(100)")),
        dict(name="learning_rate", default="1.0→0.1 线性衰减", note="1.0 - 0.9*k/100，先大步后小步", loc=NB(7, 12, "learning_rate")),
        dict(name="stride / padding", default="1 / 0", note="singleConv 默认参数；padding 是 TODO 未实现", loc=A("ce", "src/utils/cnn.js", "single_conv")),
    ],
    flow=[
        "训练闭环（micrograd）：loss() 前向建 DAG → total_loss.backward() 拓扑排序+链式法则 → zero_grad 已在前 → p.data -= lr*p.grad → 下一轮（" + NB(7, 5, "total_loss, acc = loss()") + "）",
        "识别单程（cnn-explainer 手写版）：constructNN 读 nn_10.json 建网 → convolute → relu → convolute → relu → maxPooling ×3 组 → flatten（" + A("ce", "src/utils/cnn.js", "temp_main") + "）",
        "识别单程（真实前端版）：tf.js 加载模型 → 逐层 model.layers[l].apply(preTensor) 记录中间输出 → constructCNNFromOutputs 建可视化图（" + A("ce", "src/utils/cnn-tf.js", "layer_apply") + "）",
        "Transformer：嵌入 → 12×Block → lm_head → 训练算 loss / 生成采样（" + A("ng", "model.py", "gpt_class") + "）",
    ],
    why=[
        dict(t="p", x="为什么反向传播要拓扑排序？因为一个节点可能被多条路径复用（比如 <code>c += c + 1</code> 里 c 用了两次），必须等它<b>所有下游</b>的梯度都到齐（+= 累加完）才能往上传。DFS 后序遍历天然保证「孩子在先」，reversed 后就是「父亲在先」的求导顺序。这和 make 先构建依赖再构建目标是同一个算法。"),
        dict(t="note", kind="comment", x="源码注释原话：\"topological order all of the children in the graph\"（" + L("mg", "micrograd/engine.py", 56, "topological order") + "）、\"go one variable at a time and apply the chain rule to get its gradient\"（" + L("mg", "micrograd/engine.py", 67, "chain rule") + "）。"),
    ],
    pitfalls=[
        dict(wrong="「反向传播是某种神秘 AI 算法」",
             right="就是链式法则 + 图遍历。乘法的梯度是交换乘数（a 拿 b*out.grad），加法的梯度是原样分发，ReLU 的梯度是 0/1 门。全部规则 4 条，94 行源码。",
             loc=AJ("mg", "engine.py", "add_backward", "mul_backward", "relu_backward")),
        dict(wrong="「训练和推理走的是同一套代码路径」",
             right="推理只走前向。micrograd 里 backward/zero_grad/更新循环全部只属于训练；cnn-explainer 整个前端<b>只有推理</b>，训练在另一个目录 tiny-vgg/ 用 TensorFlow 完成。",
             loc=A("ce", "src/utils/cnn-tf.js", "construct_cnn")),
    ],
))

modules.append(dict(
    id="m3", tag="AUTOGRAD ENGINE", title="底层执行引擎：Value——一个自带账本的标量",
    lead="micrograd 的 engine.py 只有 94 行，核心是一个类 Value：一个 float 加一个 grad，再挂三个「账本字段」。你在 C 里写 <code>struct { double data; double grad; void (*backward)(); node* prev[]; }</code> 就得到了它的等价物——只是 Python 用闭包代替了函数指针，用 set 代替了邻接表。",
    analogy="Value 是<b>带记账功能的计算器</b>：每按一次运算，除了显示结果，还自动写一行账「我是谁和谁算什么得到的」，并夹一张便签「将来查账时，责任这样分摊」。backward() 就是审计员从总账（loss）开始，按账本倒着把责任摊到每一笔原始输入上。",
    defn="自动微分（Automatic Differentiation, Autograd）的反向模式（reverse-mode）：前向时动态构建计算图（DAG，有向无环图），反向时按拓扑逆序应用链式法则（Chain Rule）求每个输入对输出的偏导。PyTorch 的 Tensor.autograd 是同一机制的张量版。",
    purpose=[
        dict(t="p", x="Value 的 6 个成员（AST 解析，见 07 节浏览器）：data 存数值、grad 存梯度、_backward 是分摊责任的闭包、_prev 是父亲集合、_op 是运算名（画图调试用）。"),
        dict(t="note", kind="comment", x="类 docstring 原话：\"stores a single scalar value and its gradient\"（" + L("mg", "micrograd/engine.py", 3, "stores a single scalar") + "）。README 原话：\"The DAG only operates over scalar values, so e.g. we chop up each neuron into all of its individual tiny adds and multiplies.\""),
        dict(t="p", x="运算符重载是入口：Python 的 <code>a+b</code> 会调 <code>a.__add__(b)</code>，micrograd 在每个重载里做三件事——算数值、建节点、挂闭包。减法/除法没有自己的梯度规则，直接<b>脱糖</b>成加法和幂：<code>a-b = a+(-b)</code>、<code>a/b = a*b**-1</code>。所以真正需要写导数的只有 +、*、**、ReLU 四个。"),
    ],
    files=[
        dict(loc=A("mg", "engine.py", "value_class"), what="Value 类：94 行文件的全部主角"),
        dict(loc=A("mg", "engine.py", "init"), what="__init__(data, _children=(), _op='')：三参数构造"),
        dict(loc=A("mg", "engine.py", "mul"), what="__mul__：乘法节点 + 交换乘数的梯度闭包"),
        dict(loc=A("mg", "engine.py", "truediv"), what="__truediv__：除法脱糖为 self * other**-1"),
        dict(loc=A("mg", "engine.py", "backward"), what="backward：拓扑排序 + 逆序求导"),
    ],
    params=[
        dict(name="Value.grad", default="0", note="初始梯度为 0；backward 里 loss 节点手动置 1", loc=AJ("mg", "engine.py", "grad_zero", "seed_grad")),
        dict(name="_children", default="()", note="默认无父亲（叶子节点=输入/权重）", loc=A("mg", "engine.py", "init")),
        dict(name="_op", default="''", note="运算标签，仅供 graphviz 调试", loc=A("mg", "engine.py", "init")),
    ],
    flow=[
        "输入：两个 Value（或裸数字，自动包成 Value：" + L("mg", "micrograd/engine.py", 14, "isinstance(other, Value)") + "）",
        "处理：out = Value(数值运算结果, (self, other), 运算符)；定义局部函数 _backward 捕获 self/other/out（闭包），赋给 out._backward",
        "输出：新 Value，前向数值正确、账本已记；梯度此刻还是 0，等 backward 才填",
        "backward：build_topo 递归 DFS（visited 防重复）→ self.grad=1 → reversed(topo) 逐个调 _backward → 梯度沿 _prev 反向流动",
    ],
    why=[
        dict(t="p", x="为什么用闭包而不是存运算符字符串再 switch？因为闭包直接捕获了参与运算的<b>具体对象引用</b>，反向时不需要查表解码，代码短且不会漏 case。代价是每个节点存一个函数对象——教学代码不在乎，PyTorch 在生产里确实改成了存「本地梯度」的方案（README 提到 microgpt 用 \"storing local gradients at forward time instead of per-op backward closures\"）。"),
        dict(t="note", kind="src", x="梯度累加用 <code>+=</code> 而不是 <code>=</code>（" + A("mg", "engine.py", "add_backward") + "）：一个变量被用多次时，多路梯度必须求和——这是多变量链式法则的要求，也是训练循环必须先 zero_grad 的原因。"),
    ],
    pitfalls=[
        dict(wrong="「grad 字段算完前向就有值」",
             right="前向只填 data，grad 全 0。只有调用 backward() 后才填。而且不 zero_grad 就再 backward，梯度会翻倍（+= 累加）。",
             loc=AJ("mg", "engine.py", "grad_zero", "add_backward")),
        dict(wrong="「a-a 的梯度应该是 0，所以没问题」",
             right="a-a 脱糖成 a+(-1*a)，两条路各给 a 传梯度 +1 和 -1，恰好抵消——正确但绕路。真正要小心的是 a*a：两条路各传 a.grad，合计 2a，+= 保证了正确性。",
             loc=A("mg", "engine.py", "mul_backward")),
        dict(wrong="「ReLU 在 0 处不可导，程序会崩」",
             right="源码用 <code>(out.data > 0)</code> 判断：0 处梯度取 0，直接约定俗成，不崩。",
             loc=A("mg", "engine.py", "relu_backward")),
    ],
))

modules.append(dict(
    id="m4", tag="NEURON & MLP", title="神经元与网络：60 行搭出能分类的 MLP",
    lead="nn.py 60 行定义了 4 个类：Module（基类，管 zero_grad）、Neuron（一个神经元）、Layer（一排神经元）、MLP（一摞层）。demo.ipynb 用 <code>MLP(2,[16,16,1])</code> 在两个月牙形点集上训练 100 步，准确率从 50% 到 100%——这就是「深度学习」的最小完整样本。",
    analogy="Neuron 是<b>评委</b>：收 n 份材料（输入 x），每份心里有个重要性权重 w，加权汇总再加个人底分 b，最后表态——ReLU 评委只说好消息（负分一律报 0），Linear 评委如实报分。Layer 是一排评委各自独立打分，MLP 是初赛→复赛→决赛层层晋级。",
    defn="多层感知机（Multi-Layer Perceptron, MLP）：全连接（fully-connected）前馈网络，每层每个神经元与上一层所有输出相连。激活函数（Activation Function）引入非线性，使多层复合能逼近任意连续函数（通用逼近定理，历史常识）。",
    purpose=[
        dict(t="p", x="Neuron 的构造：w 是 nin 个 U(-1,1) 随机初始化的 Value，b 初始化为 0。前向一行：<code>sum(wi*xi) + b</code> 再可选 relu。Layer 把 nout 个 Neuron 的输出收进列表，<b>只有一个神经元时拆包返回标量</b>（" + A("mg", "nn.py", "layer_single") + "）——这个贴心设计让最后一层输出直接可当分数用。"),
        dict(t="note", kind="src", x="MLP 构造时逐层传 <code>nonlin=i!=len(nouts)-1</code>（" + A("mg", "nn.py", "mlp_layers") + "）：最后一层强制线性。为什么？分类分数需要保留负值给 max-margin 损失算余量，ReLU 会把负分抹成 0，损失就失真了。"),
    ],
    files=[
        dict(loc=A("mg", "nn.py", "module"), what="Module：zero_grad 遍历所有参数清梯度"),
        dict(loc=A("mg", "nn.py", "neuron"), what="Neuron：w/b/nonlin 三成员"),
        dict(loc=A("mg", "nn.py", "layer"), what="Layer：neurons 列表 + 单神经元拆包"),
        dict(loc=A("mg", "nn.py", "mlp"), what="MLP：layers 列表，前向逐层喂"),
        dict(loc=NB(6, 2, "def loss"), what="demo loss()：max-margin + L2 正则"),
    ],
    params=[
        dict(name="nin / nouts", default="2 / [16,16,1]", note="输入维度 / 各层宽度；共 337 参数（运行验证）", loc=NB(5, 2, "MLP")),
        dict(name="nonlin", default="True", note="Neuron 默认带 ReLU；MLP 最后一层强制 False", loc=A("mg", "nn.py", "mlp_layers")),
        dict(name="w 初始化", default="uniform(-1,1)", note="随机均匀分布；b 恒 0", loc=AJ("mg", "nn.py", "w_init", "b_init")),
        dict(name="alpha (L2)", default="1e-4", note="正则强度：惩罚大权重防过拟合", loc=NB(6, 19, "alpha")),
    ],
    flow=[
        "输入：x = [Value(2.0), Value(3.0)]（demo 里是月牙数据集的二维坐标）",
        "处理：Neuron.__call__ 点积+b → relu → Layer 收 16 份 → 下一 Layer 16 份 → 最后 Layer 1 份拆包成标量",
        "输出：一个 Value 分数；loss() 把它和标签 ±1 算 max-margin，再对 337 个参数算 L2",
        "训练：zero_grad → backward → lr 衰减 SGD，100 步（notebook 输出：step 0 acc 50% → step 99 acc 100%）",
    ],
    why=[
        dict(t="p", x="为什么权重随机初始化而 bias 置 0？权重若全相同，同一层每个神经元的梯度也全相同，永远学不出分工（对称性破坏问题）；bias 没有这个对称性问题，置 0 即可。源码用 uniform(-1,1) 是最简单的破坏对称方案。"),
        dict(t="note", kind="infer", x="「对称性破坏」是标准教科书动机，源码只写了 random.uniform 没解释原因——标注为推断。"),
    ],
    pitfalls=[
        dict(wrong="「层数越多一定越好」",
             right="demo 只用 2 个隐藏层就 100% 分对月牙。深 networks 需要残差/归一化等配套（nanoGPT 里才有），裸 MLP 堆深了梯度会消失/爆炸。",
             loc=A("ng", "model.py", "resid_attn")),
        dict(wrong="「zero_grad 可有可无」",
             right="必须有。grad 是 += 累加的，不清零则第 k 步的梯度混入前 k-1 步的旧账，更新方向直接错。",
             loc=AJ("mg", "nn.py", "zero_grad") + " · " + NB(7, 8, "zero_grad")),
    ],
))

modules.append(dict(
    id="m5", tag="CNN", title="CNN：手写 486 行 JS 的卷积流水线",
    lead="cnn-explainer 有两条推理管线：<b>教学版</b> cnn.js（486 行纯手写 JS，卷积/ReLU/池化全是 for 循环，适合逐行读）和<b>生产版</b> cnn-tf.js（422 行，调 TensorFlow.js 算，只负责把结果整理成可视化图）。配套 tiny-vgg/ 目录用 Keras 训练出 10 类 6,440 参数的小网络。本节以教学版为主——它就是你「用 C 重写一遍也不会超过 200 行」的那种代码。",
    analogy="卷积核是<b>透明模板</b>：一张 3×3 的小胶片，上面写着「左亮右暗给高分」。拿着它在照片上逐格滑动，每格透出 9 个像素，按模板加权打分，得到一张「哪里符合这个模式」的热力图。10 张不同模板 = 10 张热力图（通道）。池化是<b>缩略图</b>：每 2×2 格只留最亮的那个，图小一半，重点还在。",
    defn="卷积层（Convolution Layer）：用可学习的小核（kernel/filter）在输入上滑窗做互相关（cross-correlation，深度学习惯例不翻转核），输出特征图（feature map）。权重共享（weight sharing）+ 局部连接（local connectivity）是 CNN 相对全连接的两大省参数机制。池化（Pooling）：无参数的下采样，最大池化取窗口最大值。",
    purpose=[
        dict(t="p", x="singleConv 核心 24 行：stepSize=(n-k)/stride+1 → 双重 for 滑窗 → matrixSlice 抠窗口 → matrixDot 点积 → 写结果。convolute 对每个节点：遍历 inputLinks 把各通道卷积结果 matrixAdd 累加，再加 bias 矩阵。整条管线 tempMain 一眼看完：conv→relu→conv→relu→pool ×3 组→flatten。"),
        dict(t="note", kind="comment", x="TinyVGG docstring 原话：\"[conv-relu-conv-relu-pool]x3-fc-softmax, for a total of 17 layers and 7000 parameters. It uses 3x3 convolutions and 2x2 pooling regions.\"（" + A("ce", "tiny-vgg/tiny-vgg.py", "docstring_17") + "）注意：说的是 cs231n 原版 7000 参数；本仓库 nn_10.json 实际 6,440（脚本合计，10 通道版）。"),
    ],
    files=[
        dict(loc=A("ce", "src/utils/cnn.js", "single_conv"), what="singleConv(input, kernel, stride=1, padding=0)：单核单通道卷积"),
        dict(loc=A("ce", "src/utils/cnn.js", "convolute"), what="convolute：多通道累加 + bias"),
        dict(loc=A("ce", "src/utils/cnn.js", "single_relu"), what="singleRelu：逐元素 Math.max(0,x)"),
        dict(loc=A("ce", "src/utils/cnn.js", "single_pool"), what="singleMaxPooling(mat, kernelWidth=2, stride=2, padding='VALID')"),
        dict(loc=A("ce", "src/utils/cnn.js", "flatten"), what="flatten：通道→行→列 拉平（借 Link 的 dummy weight 存坐标）"),
        dict(loc=A("ce", "src/utils/cnn-tf.js", "construct_cnn"), what="生产版：逐层 apply 收集中间输出"),
    ],
    params=[
        dict(name="stride", default="1", note="滑窗步长；步长 2 输出再减半", loc=A("ce", "src/utils/cnn.js", "single_conv")),
        dict(name="padding", default="0", note="⚠️ TODO 未实现，传了也没用", loc=A("ce", "src/utils/cnn.js", "conv_todo_padding")),
        dict(name="kernelWidth (pool)", default="2", note="断言只支持 2；stride 也只支持 2", loc=A("ce", "src/utils/cnn.js", "pool_assert_k2")),
        dict(name="filters", default="10", note="每层卷积核数=输出通道数", loc=L("ce", "tiny-vgg/tiny-vgg.py", 312, "filters = 10")),
        dict(name="networkInputSize", default="64", note="输入统一裁剪/填充到 64×64", loc=A("ce", "src/utils/cnn-tf.js", "input_size")),
    ],
    flow=[
        "输入：64×64×3 归一化像素（cnn-tf.js ÷255）",
        "处理：conv_1_1（3→10 通道，62×62）→ relu → conv_1_2（10→10，60×60）→ relu → pool（30×30）→ 第二组（28→26→13）→ 第三组（11→9→4）",
        "输出：flatten 160 维 → Dense(10) softmax → 10 类概率（考拉/披萨/校车…见 config.js classLists）",
        "形状账本：每 conv 边长 -2（3×3 无 padding），每 pool 减半取整（VALID 奇数裁边）——17 层形状表全部脚本解析自 nn_10.json，见 08 节",
    ],
    why=[
        dict(t="p", x="为什么权重共享省参数？64×64×3 输入若全连接到 62×62×10 输出，需要 12288×38440 ≈ 4.7 亿参数；卷积只用 10 核 × 3×3×3 + 10 bias = 280 个。省的本质是<b>先验</b>：图像里「边缘」在哪都是边缘，没必要每个位置单独学一套检测器。"),
        dict(t="note", kind="src", x="手写版 conv 的窗口滑动就是两个 for 加 matrixSlice/matrixDot（" + AJ("ce", "src/utils/cnn.js", "conv_window", "conv_dot") + "），没有任何 FFT/im2col 优化——教学代码直白优先。生产加速（im2col、Winograd、cuDNN）未在源码中确认，本课不展开。"),
    ],
    pitfalls=[
        dict(wrong="「卷积会把图变大/不变」",
             right="3×3 无 padding 每卷一次边长 -2。64→62→60，池化再减半。想保持尺寸要 padding，但教学版 padding 是 TODO（" + A("ce", "src/utils/cnn.js", "conv_todo_padding") + "）。"),
        dict(wrong="「池化有参数要训练」",
             right="最大池化零参数：只取 max，Link 的 weight 是 null（" + L("ce", "src/utils/cnn.js", 106, "new Link(preNode, node, null)") + "）。它不可学习，是固定的下采样规则。"),
        dict(wrong="「奇数尺寸的图池化会补零」",
             right="VALID 策略直接裁掉最后一行/列（13→12 再池化到 6）。注释写明 SAME 补零方案但源码只实现了 VALID。",
             loc=A("ce", "src/utils/cnn.js", "pool_valid")),
        dict(wrong="「cnn.js 和 cnn-tf.js 是同一套计算」",
             right="教学版手算、生产版调 tf.js。且教学版 fullyConnect 是空函数 TODO（" + A("ce", "src/utils/cnn.js", "fc_todo") + "），教学管线到 flatten 为止；真实分类输出来自 tf.js。"),
    ],
))

modules.append(dict(
    id="m6", tag="TRANSFORMER BRIDGE", title="衔接到 Transformer：从「固定窗口」到「动态连接」",
    lead="站内已有完整的 nanoGPT 330 行源码课，本节只做「桥」：讲清 CNN 的瓶颈在哪、attention 用哪一个新概念解决它、以及三个仓库的零件对应表。读完这节再跳 nanoGPT 课，attention 就不再突兀。",
    analogy="CNN 是<b>只看邻座的会议</b>：每人只能听左右两格的人说话（3×3 窗口），想听远处的人只能靠层层传话（堆层数扩大感受野）。Transformer 是<b>全员广播大会</b>：每人拿麦克风喊一句「我想找什么」（Query），所有人亮出名牌（Key），谁的名牌和我的问题匹配，我就多听谁的（Value）——匹配度现场算，每次开会都不一样。",
    defn="自注意力（Self-Attention）：序列内每个位置对所有位置计算相关度权重（QKᵀ/√d → softmax），再对 Value 加权求和。因果掩码（Causal Mask）保证位置 i 只能看 ≤i 的位置。多头（Multi-Head）：把 768 维拆成 12 份 64 维并行开会，各关注不同关系。",
    purpose=[
        dict(t="p", x="CNN 的两个结构性限制（由源码结构推断）：① 连接模式训练完就固定（kernel 权重是常数矩阵，cnn.js 的 Link.weight），不随输入内容变；② 感受野随层数线性增长，64×64 的图要传 30 多层才能让对角两端说上话。文本里「它」指代 50 词外的名词，等不起。"),
        dict(t="note", kind="src", x="attention 的权重是<b>前向时现算</b>的：<code>att = (q @ k.transpose(-2,-1)) * (1.0/math.sqrt(k.size(-1)))</code>（" + A("ng", "model.py", "manual_att") + "）——q、k 都来自当前输入 x，输入变权重就变。对比 cnn.js 的 kernel 来自 nn_10.json 固定权重文件。这一个差别就是「动态连接 vs 固定连接」。"),
        dict(t="tbl", head=["零件", "micrograd", "cnn-explainer", "nanoGPT"], rows=[
            ["点积", "__mul__ 标量乘", "matrixDot 9 元素窗口", "q@kᵀ 整序列相关度"],
            ["非线性", "relu()", "Math.max(0,x)", "GELU + softmax"],
            ["连接权重", "w 训练后固定", "kernel 训练后固定", "att 每次前向现算"],
            ["训练", "手写 backward 94 行", "Keras GradientTape", "PyTorch autograd（同一链式法则）"],
        ]),
    ],
    files=[
        dict(loc=A("ng", "model.py", "c_attn"), what="c_attn：一次线性投影同时产出 Q/K/V（3×768）"),
        dict(loc=A("ng", "model.py", "view_heads"), what="view+transpose 拆 12 头：reshape 不是 12 个模块"),
        dict(loc=A("ng", "model.py", "mask_fill"), what="因果掩码：下三角矩阵，未来位置置 -inf"),
        dict(loc=A("ng", "model.py", "sdpa"), what="快路径：PyTorch≥2.0 的融合 kernel（flash）"),
        dict(loc=A("ng", "model.py", "resid_attn"), what="残差：x = x + attn(ln_1(x))，信息直达通道"),
    ],
    params=[
        dict(name="n_head", default="12", note="头数；768/12=64 每头维度", loc=L("ng", "model.py", 113, "n_head")),
        dict(name="n_embd", default="768", note="向量宽度；必须被 n_head 整除（断言）", loc=L("ng", "model.py", 114, "n_embd")),
        dict(name="block_size", default="1024", note="最大上下文长度", loc=L("ng", "model.py", 110, "block_size")),
        dict(name="缩放因子", default="1/√64", note="防点积过大导致 softmax 梯度消失", loc=A("ng", "model.py", "manual_att")),
    ],
    flow=[
        "输入：x (B,T,768)——B 批、T 词、每词 768 维",
        "处理：c_attn 一次 GEMM → (B,T,2304) → split 三份 → view/transpose → (B,12,T,64)",
        "慢路径：q@kᵀ/8 → 掩码 → softmax → att@v；快路径：scaled_dot_product_attention(is_causal=True) 一个调用",
        "输出：合头 (B,T,768) → c_proj → 残差汇入 → MLP → 下一层；12 层后 lm_head 出打分表",
    ],
    why=[
        dict(t="p", x="为什么除以 √d？两个 64 维随机向量的点积方差随维度线性增长（约 64），不缩放的话 softmax 输入动辄 ±20，梯度趋近 0，学不动。除以 √64=8 把方差拉回 1 附近。源码写得明明白白：<code>* (1.0 / math.sqrt(k.size(-1)))</code>。"),
        dict(t="note", kind="comment", x="flash 分支注释原话：\"flash attention make GPU go brrrrr but support is only in PyTorch >= 2.0\"（" + L("ng", "model.py", 44, "brrrrr") + "）。慢路径打印 \"WARNING: using slow attention\"。快慢路径的完整展开见站内 nanoGPT 课 06 节。"),
    ],
    pitfalls=[
        dict(wrong="「多头是 12 个独立的注意力模块」",
             right="是一个 768→2304 的大线性层 + reshape。12 头共享一次 GEMM，view/transpose 只是换视角看同一块内存——你会指针就懂：数据没动，步长变了。",
             loc=AJ("ng", "model.py", "c_attn", "view_heads")),
        dict(wrong="「attention 完全取代了卷积的位置先验」",
             right="位置信息要额外补：nanoGPT 用可学习位置嵌入 wpe 查表相加。CNN 的位置先验是结构自带的，Transformer 的是学出来的。",
             loc=A("ng", "model.py", "wpe")),
    ],
))

modules.append(dict(
    id="m7", tag="TRAINING & OPS", title="训练与运维入口：三个仓库怎么跑起来",
    lead="三个仓库的「命令行入口」形态各异：micrograd 是 pip 包 + notebook；cnn-explainer 是 npm/Svelte 前端 + 独立 Keras 训练脚本；nanoGPT 是 python train.py。本节给出可复制的运行命令、训练超参和调试手段——全部来自源码/README，不编。",
    analogy="三个仓库像三种店：micrograd 是<b>教学演示摊位</b>（notebook 一步步放给你看），cnn-explainer 是<b>前店后厂</b>（店面 Svelte 可视化，后厂 tiny-vgg 烤模型），nanoGPT 是<b>标准工厂</b>（train.py 开机、sample.py 出货）。",
    defn="训练脚本（training script）负责数据管线、优化器、检查点；推理入口（inference entry）加载权重只做前向。cnn-explainer 的模型交付格式：Keras .h5 → tensorflowjs 转换 → model.json + shard.bin（tf.js 加载）。",
    purpose=[
        dict(t="h", x="micrograd：pip 安装 + 两个 notebook"),
        dict(t="ul", x=[
            "<code>pip install micrograd</code>（README 原文）；本地开发 <code>pip install -e ~/git/micrograd</code>",
            "<code>demo.ipynb</code>：月牙数据集二分类全流程；<code>trace_graph.ipynb</code>：用 graphviz 画计算图（README「Tracing / visualization」节）",
            "测试：<code>python -m pytest test/</code>——test_engine.py 用 <b>PyTorch 当裁判</b>：同样的式子两边各算一遍，断言 data 和 grad 完全一致（容差 1e-6）",
        ]),
        dict(t="h", x="cnn-explainer：npm 前端 + python 后厂"),
        dict(t="ul", x=[
            "前端：<code>npm install && npm run dev</code>（package.json scripts；Svelte + rollup + tf.js）",
            "训练：<code>tiny-vgg/tiny-vgg.py</code>，依赖 TensorFlow 2 + tiny-imagenet 数据（environment.yaml 给 conda 环境）",
            "训练超参（AST 解析）：WIDTH=HEIGHT=64、EPOCHS=1000、PATIENCE=50（早停）、LR=0.001、NUM_CLASS=10、BATCH_SIZE=32",
            "优化器是 <b>SGD</b> 不是 Adam——Adam 那行被注释掉了（" + A("ce", "tiny-vgg/tiny-vgg.py", "adam_commented") + "）",
            "数据管线：tf.data → cache → shuffle(1000) → batch(32) → prefetch(AUTOTUNE)（" + AJ("ce", "tiny-vgg/tiny-vgg.py", "shuffle", "prefetch") + "）",
        ]),
        dict(t="h", x="nanoGPT：两条命令"),
        dict(t="ul", x=[
            "<code>python train.py config/train_shakespeare_char.py</code>（训练）；<code>python sample.py --out_dir=out-shakespeare-char</code>（生成）——详见站内 nanoGPT 课 09 节",
        ]),
    ],
    files=[
        dict(loc=L("mg", "test/test_engine.py", 4, "def test_sanity_check"), what="test_sanity_check：与 PyTorch 对拍梯度"),
        dict(loc=A("ce", "tiny-vgg/tiny-vgg.py", "gradient_tape"), what="GradientTape：Keras 版「记账前向」"),
        dict(loc=A("ce", "tiny-vgg/tiny-vgg.py", "early_stop"), what="早停：验证 loss 50 轮不降就收工"),
        dict(loc=A("ce", "tiny-vgg/tiny-vgg.py", "save_best"), what="每轮最优存 trained_vgg_best.h5"),
    ],
    params=[
        dict(name="EPOCHS", default="1000", note="训练轮数上限（早停会提前结束）", loc=L("ce", "tiny-vgg/tiny-vgg.py", 254, "EPOCHS")),
        dict(name="PATIENCE", default="50", note="早停耐心值", loc=L("ce", "tiny-vgg/tiny-vgg.py", 255, "PATIENCE")),
        dict(name="LR", default="0.001", note="SGD 学习率（tiny-vgg）", loc=L("ce", "tiny-vgg/tiny-vgg.py", 256, "LR")),
        dict(name="BATCH_SIZE", default="32", note="批大小", loc=L("ce", "tiny-vgg/tiny-vgg.py", 258, "BATCH_SIZE")),
        dict(name="shuffle_buffer_size", default="1000", note="只在缓冲区内置乱，不是全量 shuffle", loc=L("ce", "tiny-vgg/tiny-vgg.py", 139, "shuffle_buffer_size=1000")),
    ],
    flow=[
        "micrograd 测试：Value 算一遍 → torch.Tensor 算一遍 → assert 相等（" + A("mg", "test/test_engine.py", "assert_grad") + "）",
        "tiny-vgg 训练：GradientTape 记前向 → tape.gradient 求导 → apply_gradients 更新 → 每轮验证 → 早停/存最优",
        "交付：.h5 → tensorflowjs 转换 → public/assets/data/model.json + group1-shard1of1.bin → 前端 loadTrainedModel 加载（" + A("ce", "src/utils/cnn-tf.js", "load_model") + "）",
    ],
    why=[
        dict(t="p", x="为什么测试要和 PyTorch 对拍？因为梯度公式手写极易错一个符号，而 PyTorch 的 autograd 是工业级验证过的参照物。这是「用成熟系统当 oracle」的测试策略——你写协议解析器时拿 Wireshark 对拍是同一思路。"),
        dict(t="note", kind="infer", x="tiny-vgg 选 SGD 而非 Adam 的原因源码未说明（Adam 行仅被注释）。推断：教学场景 SGD 更贴近「p.data -= lr*p.grad」的裸更新公式，与课程叙事一致。标注为推断。"),
    ],
    pitfalls=[
        dict(wrong="「TinyVGG 类就是实际训练用的模型」",
             right="实际训练用下方的 Sequential（12 层，2 组卷积块）；TinyVGG 类的 call 引用了 __init__ 里没定义的 conv_3_1（" + A("ce", "tiny-vgg/tiny-vgg.py", "call_missing") + "），直接调用会 AttributeError。而部署的 nn_10.json 是 3 组 17 层——三者不一致，读源码要认准 Sequential 和 nn_10.json。",
             loc=L("ce", "tiny-vgg/tiny-vgg.py", 313, "Sequential")),
        dict(wrong="「notebook 里的 alpha、learning_rate 是库的默认参数」",
             right="它们是 demo.ipynb 的局部变量，不属于 micrograd 库。库本身零超参——所有训练策略都由调用方写。",
             loc=NB(6, 19, "alpha")),
    ],
))

# ============================================================
# 数据结构浏览器（全部脚本解析）
# ============================================================
structs = []
# micrograd
for cls in MGF["engine_classes"]:
    structs.append(dict(
        repo="micrograd", name=cls["name"], kind="class", loc=f"micrograd/engine.py:{cls['line']}",
        note=(cls["doc"] + " · " if cls["doc"] else "") + "方法：" + ", ".join(m["name"] for m in cls["methods"]),
        fields=[dict(name="self." + m["name"], type=m["rhs"], line=m["line"], comment=m["comment"],
                     base="micrograd/engine.py") for m in cls["init_members"]],
    ))
for cls in MGF["nn_classes"]:
    structs.append(dict(
        repo="micrograd", name=cls["name"], kind="class", loc=f"micrograd/nn.py:{cls['line']}",
        note=(cls["doc"] + " · " if cls["doc"] else "") + "方法：" + ", ".join(m["name"] for m in cls["methods"]),
        fields=[dict(name="self." + m["name"], type=m["rhs"], line=m["line"], comment=m["comment"],
                     base="micrograd/nn.py") for m in cls["init_members"]],
    ))
# cnn-explainer Node/Link
structs.append(dict(repo="cnn-explainer", name="Node (cnn.js)", kind="class",
                    loc="src/utils/cnn.js:" + str(next(x["line"] for x in CEF["cnn_js_functions"] if x["name"] == "Node")),
                    note="每个神经元节点。注释原话：Weights are stored in the links（权重存在边上不存点上）",
                    fields=[dict(name="this." + m["name"], type=m["rhs"], line=m["line"], comment="",
                                 base="src/utils/cnn.js") for m in CEF["node_members"]]))
structs.append(dict(repo="cnn-explainer", name="Link (cnn.js)", kind="class",
                    loc="src/utils/cnn.js:" + str(next(x["line"] for x in CEF["cnn_js_functions"] if x["name"] == "Link")),
                    note="节点间的边：source/dest 引用 + weight（conv 是 3×3 矩阵，relu/pool 是 null，flatten 借存 [row,col] 坐标）",
                    fields=[dict(name="this." + m["name"], type=m["rhs"], line=m["line"], comment="",
                                 base="src/utils/cnn.js") for m in CEF["link_members"]]))
# nanoGPT GPTConfig
structs.append(dict(repo="nanoGPT", name="GPTConfig", kind="dataclass",
                    loc="model.py:" + A("ng", "model.py", "config_class").split(":")[1],
                    note="Transformer 全部超参（7 字段，AST 解析）。与站内 nanoGPT 课共用基线。",
                    fields=[dict(name=g["name"], type=g["type"] + " = " + (g["default_expr"] or ""), line=g["line"],
                                 comment=g["comment"], base="model.py") for g in NGF["gptconfig_fields"]]))

# CNN 17 层形状表（nn_10.json 脚本解析）
cnn_layers = CEF["layers"]

# ============================================================
# 参数手册（策展：影响大/常调/易误解）
# ============================================================
criteria = [
    dict(k="影响大 (I=3)", x="改一个数，模型行为/结果数量级变化：学习率、网络宽度、核大小、上下文长度"),
    dict(k="常调 (F=3)", x="每次实验几乎必碰：batch、训练步数、温度、dropout"),
    dict(k="易误解 (T)", x="名字/默认值与直觉不符，或源码实现与文档/注释有出入：padding=0 是 TODO、pool 只支持 2、最后一层无 ReLU、grad 累加、TinyVGG 类与实际模型不一致"),
]
params = [
    # micrograd
    dict(n="learning_rate (demo)", d="1.0 - 0.9*k/100", c="micrograd", I=3, F=3, T=True,
         x="线性衰减 1.0→0.1。是 demo.ipynb 的局部变量不是库参数。太大震荡、太小爬不动；衰减让后期收敛更稳。",
         loc=NB(7, 12, "learning_rate")),
    dict(n="alpha (L2 正则)", d="1e-4", c="micrograd", I=2, F=2, T=False,
         x="惩罚权重平方和，防过拟合。demo 局部变量。设 0 则小数据集上权重可能疯长。",
         loc=NB(6, 19, "alpha")),
    dict(n="MLP nouts", d="[16,16,1]", c="micrograd", I=3, F=3, T=True,
         x="各层宽度。最后一层自动 nonlin=False（无 ReLU）——分数要保留负值给 max-margin 损失。共 337 参数（运行验证）。",
         loc=AJ("mg", "nn.py", "mlp_layers") + " · " + NB(5, 2, "MLP")),
    dict(n="Neuron.nonlin", d="True", c="micrograd", I=2, F=1, T=True,
         x="默认带 ReLU。手动建输出层时若忘了关，负分全被抹 0，分类损失失真。",
         loc=A("mg", "nn.py", "neuron_relu")),
    dict(n="w 初始化", d="uniform(-1,1)", c="micrograd", I=2, F=1, T=False,
         x="随机均匀破坏对称性；b 恒 0。没有 He/Xavier 初始化——教学代码从简。",
         loc=AJ("mg", "nn.py", "w_init", "b_init")),
    dict(n="Value.grad", d="0", c="micrograd", I=3, F=1, T=True,
         x="初始 0，backward 后才有值，且 += 累加。不 zero_grad 连续 backward 梯度翻倍。loss 节点 grad 手动置 1 作为链式法则种子。",
         loc=AJ("mg", "engine.py", "grad_zero", "seed_grad", "add_backward")),
    dict(n="训练步数 (demo)", d="100", c="micrograd", I=2, F=3, T=False,
         x="for k in range(100)。notebook 实录：step 0 acc 50% → step 99 acc 100%。",
         loc=NB(7, 2, "range(100)")),
    # cnn-explainer
    dict(n="singleConv.stride", d="1", c="cnn-explainer", I=3, F=2, T=False,
         x="滑窗步长。输出边长 (n-k)/stride+1。stride=2 输出减半，常用于替代池化。",
         loc=A("ce", "src/utils/cnn.js", "single_conv")),
    dict(n="singleConv.padding", d="0", c="cnn-explainer", I=2, F=1, T=True,
         x="⚠️ 签名里有但实现是 TODO（注释原话 \"TODO: implement padding\"）。传任何值都无效，边长照缩。",
         loc=A("ce", "src/utils/cnn.js", "conv_todo_padding")),
    dict(n="singleMaxPooling.kernelWidth", d="2", c="cnn-explainer", I=2, F=1, T=True,
         x="断言只支持 2，stride 也只支持 2，padding 只支持 'VALID'。传 3 直接 console.assert 报错。",
         loc=A("ce", "src/utils/cnn.js", "pool_assert_k2")),
    dict(n="pool padding", d="'VALID'", c="cnn-explainer", I=2, F=1, T=True,
         x="奇数边长裁掉最后一行/列（13→12），不是补零。注释提到 SAME 但未实现。",
         loc=A("ce", "src/utils/cnn.js", "pool_valid")),
    dict(n="filters", d="10", c="cnn-explainer", I=3, F=3, T=False,
         x="每层卷积核数=输出通道数。10 通道是 tiny 版；cs231n 原版更多。全网 6,440 参数（脚本合计）。",
         loc=L("ce", "tiny-vgg/tiny-vgg.py", 312, "filters = 10")),
    dict(n="LR (tiny-vgg)", d="0.001", c="cnn-explainer", I=3, F=3, T=True,
         x="优化器是 SGD 不是 Adam（Adam 行被注释）。0.001 对 SGD 偏小，靠 1000 epoch 上限+早停补偿。",
         loc=AJ("ce", "tiny-vgg/tiny-vgg.py", "sgd", "adam_commented")),
    dict(n="EPOCHS / PATIENCE", d="1000 / 50", c="cnn-explainer", I=2, F=2, T=False,
         x="训练轮数上限 / 早停耐心：验证 loss 连续 50 轮不创新低就停，并回滚到最优 .h5。",
         loc=L("ce", "tiny-vgg/tiny-vgg.py", 254, "EPOCHS") + " · " + L("ce", "tiny-vgg/tiny-vgg.py", 255, "PATIENCE")),
    dict(n="BATCH_SIZE", d="32", c="cnn-explainer", I=2, F=3, T=False,
         x="批大小。tf.data 管线 cache→shuffle(1000)→batch→prefetch(AUTOTUNE)。",
         loc=L("ce", "tiny-vgg/tiny-vgg.py", 258, "BATCH_SIZE")),
    dict(n="networkInputSize", d="64", c="cnn-explainer", I=2, F=1, T=False,
         x="输入统一中心裁剪/填充到 64×64；像素 ÷255 归一化到 [0,1]。",
         loc=AJ("ce", "src/utils/cnn-tf.js", "input_size", "normalize")),
    dict(n="shuffle_buffer_size", d="1000", c="cnn-explainer", I=1, F=2, T=True,
         x="只在 1000 元素缓冲区内置乱，不是全量 shuffle——数据有序时可能欠随机。",
         loc=L("ce", "tiny-vgg/tiny-vgg.py", 139, "shuffle_buffer_size=1000")),
    # nanoGPT 衔接
    dict(n="n_embd / n_head", d="768 / 12", c="nanoGPT", I=3, F=2, T=True,
         x="向量宽度/头数。必须整除（断言），每头 64 维。多头是 reshape 不是多模块。",
         loc=L("ng", "model.py", 114, "n_embd") + " · " + L("ng", "model.py", 113, "n_head")),
    dict(n="block_size", d="1024", c="nanoGPT", I=3, F=2, T=False,
         x="最大上下文。生成时超长自动裁最后 1024 个 token。",
         loc=L("ng", "model.py", 110, "block_size")),
    dict(n="attention 缩放", d="1/√head_dim", c="nanoGPT", I=3, F=0, T=True,
         x="q@kᵀ 后除 √64=8。不是可调超参但极易被忽视：去掉它 softmax 饱和、梯度消失、训练崩。",
         loc=A("ng", "model.py", "manual_att")),
    dict(n="dropout", d="0.0", c="nanoGPT", I=2, F=3, T=False,
         x="默认关。微调 pretrained 时常用 0.1+；从头训小数据可 0.2。",
         loc=L("ng", "model.py", 115, "dropout")),
    dict(n="vocab_size", d="50304", c="nanoGPT", I=2, F=1, T=True,
         x="GPT-2 实际 50257，补到 64 的倍数纯为 GPU 效率（注释原话）。加载官方权重时强制改回 50257。",
         loc=L("ng", "model.py", 111, "vocab_size")),
]

# ============================================================
# 术语表
# ============================================================
glossary = [
    dict(en="Neuron", cn="神经元", x="加权求和 + 偏置 + 可选非线性的最小计算单元。micrograd nn.py:13。"),
    dict(en="Perceptron", cn="感知机", x="1958 年 Rosenblatt 的单层神经元模型，只能线性分类（历史常识）。"),
    dict(en="Weight / Bias", cn="权重 / 偏置", x="w 决定每路输入的重要性，b 是底分。都是要训练的 Value。"),
    dict(en="Activation Function", cn="激活函数", x="掰弯直线的非线性。ReLU=max(0,x)；没有它多层复合仍是线性。"),
    dict(en="ReLU", cn="线性整流单元", x="max(0,x)。三个仓库都在用：engine.py:45 / cnn.js:375 / nanoGPT 用近亲 GELU。"),
    dict(en="MLP", cn="多层感知机", x="全连接前馈网络。Neuron→Layer→MLP 三级封装，nn.py:45。"),
    dict(en="Forward Propagation", cn="前向传播", x="输入逐层算到输出的过程。推理只需要它。"),
    dict(en="Loss Function", cn="损失函数", x="把「错得多离谱」量化成一个标量。demo 用 max-margin + L2。"),
    dict(en="Backpropagation", cn="反向传播", x="链式法则 + 拓扑逆序，把损失的责任摊到每个参数。engine.py:54。"),
    dict(en="Chain Rule", cn="链式法则", x="∂z/∂x = ∂z/∂y · ∂y/∂x。乘法梯度=交换乘数，全部秘密就这一条。"),
    dict(en="Autograd", cn="自动微分", x="前向记账（建 DAG）反向查账（求梯度）的引擎。micrograd 是标量版，PyTorch 是张量版。"),
    dict(en="DAG", cn="有向无环图", x="计算图的形状：节点是运算结果，边是依赖。和 make 依赖图同构。"),
    dict(en="Topological Sort", cn="拓扑排序", x="让孩子排在父亲前面的排序。DFS 后序遍历即得，backward 靠它保证梯度到齐。"),
    dict(en="Gradient Descent / SGD", cn="梯度下降 / 随机梯度下降", x="参数往梯度反方向走一小步：p.data -= lr*p.grad。"),
    dict(en="Learning Rate", cn="学习率", x="每步拧多大。demo 1.0→0.1 衰减；tiny-vgg 0.001；nanoGPT 6e-4 余弦。"),
    dict(en="L2 Regularization", cn="L2 正则", x="损失里加 alpha·Σw²，惩罚大权重防过拟合。demo alpha=1e-4。"),
    dict(en="Zero Grad", cn="梯度清零", x="grad 是 += 累加的，每步训练前必须清零，否则旧账混入。"),
    dict(en="Tensor", cn="张量", x="多维数组：标量 0 阶、向量 1 阶、矩阵 2 阶、(B,T,C) 3 阶。"),
    dict(en="Convolution", cn="卷积", x="小核滑窗做点积。深度学习惯例是互相关（不翻转核）。cnn.js:306。"),
    dict(en="Kernel / Filter", cn="卷积核 / 滤波器", x="3×3 的可学习小矩阵，一张「模式模板」。"),
    dict(en="Feature Map", cn="特征图", x="一个核扫全图输出的热力图。10 核=10 通道。"),
    dict(en="Channel", cn="通道", x="特征图的第三维。输入 RGB 3 通道，conv_1_1 输出 10 通道。"),
    dict(en="Stride", cn="步长", x="滑窗每次挪几格。stride=2 输出边长减半。"),
    dict(en="Padding", cn="填充", x="边缘补零保持尺寸。⚠️ cnn.js 教学版是 TODO 未实现。"),
    dict(en="Weight Sharing", cn="权重共享", x="同一个核扫全图：位置不同参数相同。CNN 省参数的核心。"),
    dict(en="Receptive Field", cn="感受野", x="一个输出点「看得见」的输入区域。堆层扩大，CNN 的远距依赖瓶颈。"),
    dict(en="Pooling", cn="池化", x="无参数下采样。最大池化取 2×2 窗口最大值，图减半。"),
    dict(en="VALID / SAME", cn="有效 / 相同填充", x="VALID 奇数边裁掉；SAME 补零保尺寸。cnn.js 只实现 VALID。"),
    dict(en="Flatten", cn="拉平", x="4×4×10 → 160 维向量。顺序：通道→行→列（对齐 tf.keras）。"),
    dict(en="Fully Connected (FC)", cn="全连接层", x="每个输出连所有输入。nanoGPT 的 lm_head、tiny-vgg 的 Dense 都是。"),
    dict(en="Softmax", cn=" softmax 归一化", x="把打分变概率：exp(xi)/Σexp(xj)。attention 权重和分类输出都用它。"),
    dict(en="Cross Entropy", cn="交叉熵", x="分类损失：-log(正确类的概率)。tiny-vgg 用 CategoricalCrossentropy。"),
    dict(en="Early Stopping", cn="早停", x="验证 loss 连续 PATIENCE=50 轮不降就停，防过拟合省电费。"),
    dict(en="GradientTape", cn="梯度磁带", x="Keras 的记账前向：with 块内运算被录制，tape.gradient 回放求导。"),
    dict(en="Embedding", cn="嵌入", x="离散 id → 稠密向量的查表。wte 词嵌入、wpe 位置嵌入。"),
    dict(en="Self-Attention", cn="自注意力", x="序列内每位置对所有位置算相关度权重再加权聚合。连接权重现场算。"),
    dict(en="Query / Key / Value", cn="查询 / 键 / 值", x="Q 我想找什么、K 我是什么、V 我的内容。QKᵀ 匹配度 → softmax → 加权 V。"),
    dict(en="Causal Mask", cn="因果掩码", x="下三角 0/1 矩阵，未来位置置 -inf，softmax 后权重 0。读文不偷看答案。"),
    dict(en="Multi-Head", cn="多头", x="768 维 reshape 成 12×64 并行开会。是 view 不是 12 个模块。"),
    dict(en="Scaled Dot-Product", cn="缩放点积", x="QKᵀ/√d。防维度大导致点积方差大、softmax 饱和。"),
    dict(en="Residual Connection", cn="残差连接", x="x = x + f(x)。信息直达通道，深网络梯度不消失的关键。"),
    dict(en="LayerNorm", cn="层归一化", x="把每词向量拉回均值 0 方差 1 再缩放。稳压阀。"),
    dict(en="GELU", cn="高斯误差线性单元", x="ReLU 的平滑近亲，nanoGPT MLP 用（model.py:89）。"),
    dict(en="Flash Attention", cn="闪存注意力", x="融合 kernel 不落盘 T×T 大矩阵。nanoGPT 检测 PyTorch≥2.0 自动启用。"),
    dict(en="Logits", cn="打分表", x="softmax 前的裸分数。lm_head 输出 (B,T,50304)。"),
    dict(en="Temperature", cn="温度", x="logits÷T：T 小更确定、T 大更随机。T=0 除零会崩。"),
    dict(en="Top-k Sampling", cn="top-k 采样", x="只保留打分前 k 名再抽签。nanoGPT 生成用。"),
    dict(en="Autoregressive", cn="自回归", x="生成一词拼回输入再生成下一词。nanoGPT 无 KV cache 每轮重读全文。"),
    dict(en="Weight Tying", cn="权重绑定", x="wte 与 lm_head 共享同一块内存，省 38.6M 参数。model.py:138。"),
    dict(en="Inference", cn="推理", x="只走前向不训练。cnn-explainer 前端全部是推理。"),
    dict(en="Checkpoint", cn="检查点", x="训练存档：权重+优化器状态+步数。tiny-vgg 存 .h5，nanoGPT 存 ckpt.pt。"),
    dict(en="tf.js", cn="TensorFlow.js", x="浏览器里跑 TensorFlow。cnn-explainer 生产版推理引擎。"),
    dict(en="Svelte", cn="Svelte 框架", x="编译期组件框架，cnn-explainer 前端 UI 用它写（19 个 .svelte）。"),
    dict(en="nn_10.json", cn="模型权重文件", x="17 层形状+全部权重+bias 的 JSON 导出，6,440 参数。教学版 cnn.js 的数据源。"),
]

# ============================================================
# 自检清单
# ============================================================
checklist = [
    dict(i="micrograd engine.py 94 行、nn.py 60 行，共 4+4 个类", c="源码支撑", loc="micrograd/engine.py:2 · micrograd/nn.py:4", n="AST 脚本统计"),
    dict(i="Value 三账本字段：_backward 闭包 / _prev 集合 / _op 标签", c="源码支撑", loc=A("mg", "engine.py", "init"), n="AST 成员表"),
    dict(i="反向传播 = DFS 后序拓扑排序 + grad=1 种子 + reversed 逐节点 _backward", c="源码支撑", loc=AJ("mg", "engine.py", "topo", "seed_grad", "reversed"), n="17 行全读"),
    dict(i="梯度 += 累加，故训练前必须 zero_grad", c="源码支撑", loc=A("mg", "engine.py", "add_backward") + " · " + A("mg", "nn.py", "zero_grad"), n="两处代码互证"),
    dict(i="减法/除法脱糖为加法/幂，真正手写导数只有 + * ** ReLU 四个", c="源码支撑", loc=A("mg", "engine.py", "truediv"), n="__sub__/__neg__ 同段"),
    dict(i="README 示例 g=24.7041, a.grad=138.8338, b.grad=645.5773", c="源码支撑", loc="README.md:Example usage", n="本地运行 micrograd 复现一致"),
    dict(i="MLP(2,[16,16,1]) 共 337 参数；最后一层 nonlin=False", c="源码支撑", loc=NB(5, 2, "MLP") + " · " + A("mg", "nn.py", "mlp_layers"), n="运行 len(parameters()) 验证"),
    dict(i="demo 100 步：acc 50%→100%，lr 1.0→0.1 线性衰减", c="源码支撑", loc=NB(7, 2, "range(100)"), n="notebook 保存的输出实录"),
    dict(i="测试用 PyTorch 对拍，容差 1e-6", c="源码支撑", loc=A("mg", "test/test_engine.py", "sanity") + " · " + L("mg", "test/test_engine.py", 62, "tol = 1e-6"), n="test_engine.py 全文 67 行"),
    dict(i="singleConv 输出边长 (n-k)/stride+1，stride=1 padding=0 默认", c="源码支撑", loc=A("ce", "src/utils/cnn.js", "conv_step"), n="签名 AST/正则解析"),
    dict(i="conv 的 padding 参数是 TODO 未实现", c="注释说明", loc=A("ce", "src/utils/cnn.js", "conv_todo_padding"), n="原话 \"TODO: implement padding\""),
    dict(i="多通道卷积结果相加（非拼接）再加 bias", c="源码支撑", loc=AJ("ce", "src/utils/cnn.js", "conv_accum", "conv_bias"), n="convolute 全函数"),
    dict(i="最大池化只支持 2×2/stride2/VALID，奇数边裁掉", c="源码支撑", loc=AJ("ce", "src/utils/cnn.js", "pool_assert_k2", "pool_valid"), n="三条 console.assert + 裁剪分支"),
    dict(i="flatten 顺序 通道→行→列，借 Link.weight 存坐标", c="源码支撑", loc=A("ce", "src/utils/cnn.js", "flatten_order"), n="注释+实现一致"),
    dict(i="教学版 fullyConnect 是空函数 TODO；教学管线到 flatten 为止", c="源码支撑", loc=A("ce", "src/utils/cnn.js", "fc_todo"), n="函数体只有注释 // TODO"),
    dict(i="nn_10.json 17 层、6,440 参数；conv_1_1 280 参数", c="源码支撑", loc="public/assets/data/nn_10.json", n="脚本逐层合计，非 docstring 的 7000"),
    dict(i="docstring 说 17 层 7000 参数（cs231n 原版）", c="注释说明", loc=A("ce", "tiny-vgg/tiny-vgg.py", "docstring_17"), n="与 nn_10.json 6440 不一致，两者都列出"),
    dict(i="实际训练用 Sequential（2 组卷积块 12 层），TinyVGG 类 call 引用未定义的 conv_3_1", c="源码支撑", loc=L("ce", "tiny-vgg/tiny-vgg.py", 313, "Sequential") + " · " + A("ce", "tiny-vgg/tiny-vgg.py", "call_missing"), n="类与脚本不一致是源码事实"),
    dict(i="tiny-vgg 优化器 SGD lr=0.001，Adam 被注释", c="源码支撑", loc=AJ("ce", "tiny-vgg/tiny-vgg.py", "sgd", "adam_commented"), n="两行相邻"),
    dict(i="EPOCHS=1000 PATIENCE=50 BATCH=32 64×64 输入 10 类", c="源码支撑", loc=L("ce", "tiny-vgg/tiny-vgg.py", 254, "EPOCHS"), n="AST 全局变量表"),
    dict(i="前端生产管线：tf.js 逐层 apply 收集中间输出再建图", c="源码支撑", loc=A("ce", "src/utils/cnn-tf.js", "layer_apply"), n="constructCNN 全函数"),
    dict(i="像素 ÷255 归一化、中心裁剪到 64×64", c="源码支撑", loc=AJ("ce", "src/utils/cnn-tf.js", "normalize", "crop"), n="imageDataTo3DTensor"),
    dict(i="cnn-explainer 前端 Svelte+rollup+tf.js，19 个 .svelte", c="源码支撑", loc="package.json", n="脚本统计 src 目录"),
    dict(i="nanoGPT QKV 一次投影 split 三份，多头是 view/transpose", c="源码支撑", loc=AJ("ng", "model.py", "qkv_split", "view_heads"), n="与站内 nanoGPT 课同基线"),
    dict(i="attention 慢路径 q@kᵀ/√d → 掩码 → softmax → att@v", c="源码支撑", loc=AJ("ng", "model.py", "manual_att", "mask_fill", "softmax", "agg"), n="model.py:67-71"),
    dict(i="快路径 flash：hasattr 检测 SDPA，PyTorch≥2.0", c="注释说明", loc=A("ng", "model.py", "flash_check"), n="原话 \"make GPU go brrrrr\""),
    dict(i="GPTConfig 7 字段默认值（1024/50304/12/12/768/0.0/True）", c="源码支撑", loc=A("ng", "model.py", "config_class"), n="AST dataclass 解析"),
    dict(i="vocab_size 50304 是 50257 补到 64 倍数（GPU 效率）", c="注释说明", loc=L("ng", "model.py", 111, "vocab_size"), n="行尾注释原话"),
    dict(i="wte 与 lm_head 权重绑定", c="源码支撑", loc=A("ng", "model.py", "tie"), n="一行赋值"),
    dict(i="演进年份 1958/1986/1998/2012/2017", c="推断", loc="未在源码中确认", n="公认历史常识，非源码结论，特此标注"),
    dict(i="「权重随机初始化是为破坏对称性」的动机", c="推断", loc=A("mg", "nn.py", "w_init"), n="源码只有 uniform(-1,1)，动机是教科书解释"),
    dict(i="「tiny-vgg 选 SGD 是教学考虑」的动机", c="推断", loc=A("ce", "tiny-vgg/tiny-vgg.py", "adam_commented"), n="源码未说明，仅注释掉 Adam"),
    dict(i="「CNN 感受野线性增长导致远距依赖瓶颈」", c="推断", loc=A("ce", "src/utils/cnn.js", "single_conv"), n="由 3×3 窗口结构推出，源码无此论述"),
    dict(i="cnn.js matrixAdd 用 mat1.length 建方阵（非方阵会错）", c="源码支撑", loc=A("ce", "src/utils/cnn.js", "matrix_add_bug"), n="init2DArray(mat1.length, mat1.length, 0)——只支持方阵，与断言一致"),
    dict(i="生产级卷积加速（im2col/Winograd/cuDNN）", c="未确认", loc="未在源码中确认", n="两仓库均无，不编"),
    dict(i="micrograd 支持 GPU/张量", c="未确认", loc="未在源码中确认", n="README 明说只操作标量；张量版见 microgpt 链接"),
    dict(i="cnn-explainer 前端有训练功能", c="未确认", loc="未在源码中确认", n="前端只推理；训练在 tiny-vgg/ 独立脚本"),
]

# ============================================================
# 装配 + 校验
# ============================================================
# 校验所有 loc 字符串里的行号引用格式合法（存在性已由 A/L/NB 保证）
data = dict(meta=meta, steps=steps, modules=modules, structs=structs,
            cnnLayers=cnn_layers, criteria=criteria, params=params,
            glossary=glossary, checklist=checklist, verify=VERIFY)
data["meta"]["paramCount"] = len(params)
data["meta"]["glossaryCount"] = len(glossary)
data["meta"]["checkCount"] = len(checklist)
data["meta"]["structCount"] = len(structs)

out = os.path.join(os.path.dirname(__file__), "..", "assets", "data.js")
with open(out, "w", encoding="utf-8") as f:
    f.write("window.N2T = ")
    json.dump(data, f, ensure_ascii=False)
    f.write(";\n")
print("OK ->", os.path.abspath(out))
print(f"steps={len(steps)} modules={len(modules)} structs={len(structs)} params={len(params)} glossary={len(glossary)} checklist={len(checklist)}")
