#!/usr/bin/env python3
"""运行/复刻源码逻辑，产出交互演示所需的已验证数值 -> data/verify.json。
- micrograd：README 表达式前向+反向、Neuron 手算例、MLP 参数量
- cnn.js：等价 Python 复刻 singleConv/singleMaxPooling（4×4 演示矩阵）
- nn_10.json：conv_1_1 第一个核第一通道真实权重
所有网页交互演示的数值必须来自这里，不许手写。"""
import json
import os
import random
import sys

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.join(HOME, "git/micrograd"))
from micrograd.engine import Value  # noqa: E402
from micrograd.nn import Neuron, MLP  # noqa: E402

out = {}

# ---- micrograd README 表达式 ----
a = Value(-4.0); b = Value(2.0)
c = a + b; d = a * b + b**3
c += c + 1; c += 1 + c + (-a)
d += d * 2 + (b + a).relu(); d += 3 * d + (b - a).relu()
e = c - d; f = e**2; g = f / 2.0; g += 10.0 / f
fwd = round(g.data, 4)
g.backward()
out["readme_expr"] = {"g": fwd, "a_grad": round(a.grad, 4), "b_grad": round(b.grad, 4)}
assert out["readme_expr"] == {"g": 24.7041, "a_grad": 138.8338, "b_grad": 645.5773}

# ---- 简单教学表达式 a*b+c 的逐步账本（网页动画用） ----
x = Value(2.0); y = Value(-3.0); z = Value(10.0)
t = x * y          # -6
u = t + z          # 4
v = u.relu()       # 4
v.backward()
out["simple_expr"] = {
    "inputs": {"x": 2.0, "y": -3.0, "z": 10.0},
    "forward": {"t=x*y": t.data, "u=t+z": u.data, "v=relu(u)": v.data},
    "grads": {"v": v.grad, "u": u.grad, "t": t.grad, "z": z.grad, "x": x.grad, "y": y.grad},
}

# ---- Neuron 手算例（固定种子） ----
random.seed(42)
n = Neuron(2, nonlin=False)
xx = [Value(2.0), Value(3.0)]
act = n(xx)
out["neuron_demo"] = {
    "w": [round(w.data, 6) for w in n.w], "b": n.b.data,
    "x": [2.0, 3.0], "act": round(act.data, 6),
    "relu_out": round(max(0, act.data), 6),
}

# ---- MLP 参数量 ----
m = MLP(2, [16, 16, 1])
out["mlp_params"] = len(m.parameters())
assert out["mlp_params"] == 337

# ---- cnn.js 等价复刻（singleConv / singleMaxPooling 的 Python 镜像） ----
def conv(inp, k, stride=1):
    n = len(inp); kn = len(k); step = (n - kn) // stride + 1
    o = [[0] * step for _ in range(step)]
    for r in range(step):
        for cc in range(step):
            s = 0
            for i in range(kn):
                for j in range(kn):
                    s += inp[r * stride + i][cc * stride + j] * k[i][j]
            o[r][cc] = s
    return o


def relu(m):
    return [[max(0, v) for v in row] for row in m]


def pool(m):
    n = len(m) // 2 * 2  # VALID: 奇数裁边
    return [[max(m[r * 2 + i][c * 2 + j] for i in range(2) for j in range(2))
             for c in range(n // 2)] for r in range(n // 2)]


inp = [[1, 2, 3, 0], [0, 1, 2, 3], [3, 0, 1, 2], [2, 3, 0, 1]]
kern = [[1, 0, -1], [1, 0, -1], [1, 0, -1]]  # 竖直边缘核
cv = conv(inp, kern)
out["conv_demo"] = {"input": inp, "kernel": kern, "conv": cv,
                    "relu": relu(cv), "pool": pool(relu(cv)),
                    "out_size": len(cv)}
assert cv == [[-2, -2], [2, -2]]

# ---- 真实权重样例（nn_10.json conv_1_1 kernel0 channel0） ----
nn10 = json.load(open(os.path.join(HOME, "git/cnn-explainer/public/assets/data/nn_10.json"), encoding="utf-8"))
w0 = nn10[0]["weights"][0]
out["real_kernel"] = {"layer": nn10[0]["name"],
                      "channel0": [[round(v, 3) for v in row] for row in w0["weights"][0]],
                      "bias": round(w0["bias"], 4)}

# ---- 各层参数量 ----
layer_params = []
for l in nn10:
    if not l.get("weights"):
        continue
    n = 0
    for w in l["weights"]:
        x = w["weights"]; cnt = 1
        while isinstance(x, list):
            cnt *= len(x); x = x[0] if x else None
        n += cnt + 1
    layer_params.append({"name": l["name"], "params": n})
out["layer_params"] = layer_params
out["total_params"] = sum(x["params"] for x in layer_params)
assert out["total_params"] == 6440

# ---- attention 缩放演示：64 维随机点积的方差（固定种子，说明 1/√d 动机） ----
random.seed(7)
dots = []
for _ in range(2000):
    q = [random.gauss(0, 1) for _ in range(64)]
    k = [random.gauss(0, 1) for _ in range(64)]
    dots.append(sum(a * b for a, b in zip(q, k)))
mean = sum(dots) / len(dots)
var = sum((d - mean) ** 2 for d in dots) / len(dots)
out["attn_scale"] = {"dim": 64, "dot_var": round(var, 1), "scaled_var": round(var / 64, 2),
                     "note": "2000 次标准正态随机向量点积，方差≈64；除以√64后≈1"}

dst = os.path.join(os.path.dirname(__file__), "..", "data", "verify.json")
with open(dst, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("verify OK ->", os.path.abspath(dst))
print(json.dumps({k: out[k] for k in ("readme_expr", "mlp_params", "total_params", "attn_scale")}, ensure_ascii=False))
