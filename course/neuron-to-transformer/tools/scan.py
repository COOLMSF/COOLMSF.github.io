#!/usr/bin/env python3
"""扫描三个仓库，产出 data/facts.json。
所有行号 / 默认值 / 结构体成员 / 层形状表都由本脚本解析，禁止手抄。
- micrograd: AST 解析 engine.py / nn.py 的类、方法、self 成员、默认参数
- cnn-explainer: 正则解析 cnn.js / cnn-tf.js / config.js 的函数签名与默认参数、
  tiny-vgg.py AST 解析训练全局变量、nn_10.json 解析 17 层形状与权重形状
- nanoGPT: AST 解析 model.py 的 GPTConfig 字段与关键锚点
"""
import ast
import json
import os
import re
import subprocess

HOME = os.path.expanduser("~")
MG = os.path.join(HOME, "git/micrograd")
CE = os.path.join(HOME, "git/cnn-explainer")
NG = os.path.join(HOME, "git/nanoGPT")
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "facts.json")


def readlines(repo, path):
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        return f.read().splitlines()


def srclines(repo, path):
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        return f.read()


def gitmeta(repo):
    h = subprocess.check_output(["git", "-C", repo, "log", "-1", "--format=%h"], text=True).strip()
    d = subprocess.check_output(["git", "-C", repo, "log", "-1", "--format=%ad", "--date=short"], text=True).strip()
    return {"commit": h, "date": d}


def py_classes(repo, path):
    """AST: 类 -> {line,end,doc,methods:[{name,line,args:[{name,default}]}],init_members:[...]}"""
    src = srclines(repo, path)
    tree = ast.parse(src)
    lines = src.splitlines()
    out = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        cls = {"name": node.name, "line": node.lineno, "end": node.end_lineno,
               "doc": ast.get_docstring(node) or "", "methods": [], "init_members": []}
        for m in node.body:
            if isinstance(m, ast.FunctionDef):
                args = []
                defaults = m.args.defaults
                pos = m.args.args
                off = len(pos) - len(defaults)
                for i, a in enumerate(pos):
                    if a.arg == "self":
                        continue
                    d = None
                    if i >= off:
                        d = ast.unparse(defaults[i - off])
                    args.append({"name": a.arg, "default": d})
                cls["methods"].append({"name": m.name, "line": m.lineno, "args": args})
                if m.name == "__init__":
                    for st in ast.walk(m):
                        if isinstance(st, ast.Assign):
                            for t in st.targets:
                                if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                                    comment = ""
                                    ln = lines[st.lineno - 1]
                                    if "#" in ln:
                                        comment = ln.split("#", 1)[1].strip()
                                    cls["init_members"].append({
                                        "name": t.attr, "rhs": ast.unparse(st.value),
                                        "line": st.lineno, "comment": comment})
        out.append(cls)
    return out


def py_dataclass_fields(repo, path, cls_name):
    """AST: dataclass 类的 AnnAssign 字段 -> {name,type,default_expr,line,comment}"""
    src = srclines(repo, path)
    tree = ast.parse(src)
    lines = src.splitlines()
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == cls_name:
            out = []
            for st in node.body:
                if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name):
                    ln = lines[st.lineno - 1]
                    comment = ln.split("#", 1)[1].strip() if "#" in ln else ""
                    out.append({"name": st.target.id,
                                "type": ast.unparse(st.annotation),
                                "default_expr": ast.unparse(st.value) if st.value else None,
                                "line": st.lineno, "comment": comment})
            return out
    raise KeyError(cls_name)


def py_globals(repo, path):
    """模块级 Assign（含 AnnAssign）-> {name,default_expr,line,comment}"""
    src = srclines(repo, path)
    tree = ast.parse(src)
    lines = src.splitlines()
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    ln = lines[node.lineno - 1]
                    comment = ln.split("#", 1)[1].strip() if "#" in ln else ""
                    out.append({"name": t.id, "default_expr": ast.unparse(node.value),
                                "line": node.lineno, "comment": comment})
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            ln = lines[node.lineno - 1]
            comment = ln.split("#", 1)[1].strip() if "#" in ln else ""
            out.append({"name": node.target.id, "default_expr": ast.unparse(node.value),
                        "line": node.lineno, "comment": comment})
    return out


def find_lines(repo, path, patterns):
    """正则锚点：key -> {line, text}。patterns: {key: regex}，取第一个匹配行。"""
    lines = readlines(repo, path)
    out = {}
    for key, pat in patterns.items():
        rx = re.compile(pat)
        hit = None
        for i, ln in enumerate(lines, 1):
            if rx.search(ln):
                hit = {"line": i, "text": ln.strip()}
                break
        out[key] = hit
    return out


def js_functions(repo, path):
    """JS 顶层函数/类：name, line, signature, defaults（从签名解析 name=value）"""
    lines = readlines(repo, path)
    out = []
    rx_fn = re.compile(r"^(?:export\s+)?(?:const|function)\s+(\w+)\s*=?\s*(?:async\s*)?\(([^)]*)\)\s*(?:=>|\{)")
    rx_cls = re.compile(r"^(?:export\s+)?class\s+(\w+)")
    for i, ln in enumerate(lines, 1):
        m = rx_fn.match(ln)
        if m:
            name, sig = m.group(1), m.group(2)
            defaults = []
            for part in sig.split(","):
                part = part.strip()
                if "=" in part:
                    k, v = part.split("=", 1)
                    defaults.append({"name": k.strip(), "default": v.strip()})
            out.append({"kind": "function", "name": name, "line": i,
                        "signature": "(" + sig + ")", "defaults": defaults})
            continue
        m = rx_cls.match(ln)
        if m:
            out.append({"kind": "class", "name": m.group(1), "line": i, "signature": "", "defaults": []})
    # constructor 行
    for i, ln in enumerate(lines, 1):
        m = re.match(r"^\s+constructor\(([^)]*)\)", ln)
        if m:
            out.append({"kind": "constructor", "name": "constructor", "line": i,
                        "signature": "(" + m.group(1) + ")", "defaults": []})
    return out


def js_members(repo, path, cls_name):
    """constructor 里的 this.x = 赋值"""
    lines = readlines(repo, path)
    out = []
    in_cls = False
    for i, ln in enumerate(lines, 1):
        if re.match(r"^class\s+" + cls_name, ln):
            in_cls = True
        elif re.match(r"^class\s+", ln) and in_cls:
            break
        if in_cls:
            m = re.match(r"^\s+this\.(\w+)\s*=\s*(.+?);?\s*$", ln)
            if m:
                out.append({"name": m.group(1), "rhs": m.group(2).rstrip(";"), "line": i})
    return out


def count_py(repo):
    files, total = [], 0
    for root, dirs, fs in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
        for f in fs:
            if f.endswith(".py"):
                p = os.path.relpath(os.path.join(root, f), repo)
                n = len(readlines(repo, p))
                files.append({"path": p, "lines": n})
                total += n
    return files, total


def main():
    facts = {"repos": {}}

    # ---------- micrograd ----------
    mg_files, mg_lines = count_py(MG)
    mg_engine = py_classes(MG, "micrograd/engine.py")
    mg_nn = py_classes(MG, "micrograd/nn.py")
    mg_globals = {}
    # demo.ipynb: 训练超参从 cell 源码正则提取（行号=cell 内行号）
    nb = json.load(open(os.path.join(MG, "demo.ipynb"), encoding="utf-8"))
    demo_params = []
    for ci, cell in enumerate(nb["cells"]):
        if cell["cell_type"] != "code":
            continue
        for li, ln in enumerate(cell["source"], 1):
            for pat, name in [
                (r"^model = MLP\((.+)\)", "MLP 结构"),
                (r"^\s*alpha = (.+)", "L2 正则 alpha"),
                (r"^for k in range\((\d+)\)", "训练步数"),
                (r"^\s*learning_rate = (.+)", "学习率调度"),
            ]:
                m = re.match(pat, ln)
                if m:
                    demo_params.append({"name": name, "expr": m.group(1).strip(),
                                        "cell": ci, "line_in_cell": li, "text": ln.rstrip()})
    facts["repos"]["micrograd"] = {
        "meta": gitmeta(MG), "py_files": mg_files, "py_lines": mg_lines,
        "engine_classes": mg_engine, "nn_classes": mg_nn,
        "demo_params": demo_params,
        "anchors": {
            "engine.py": find_lines(MG, "micrograd/engine.py", {
                "value_class": r"^class Value",
                "init": r"def __init__\(self, data",
                "grad_zero": r"self\.grad = 0",
                "prev": r"self\._prev = set",
                "add": r"def __add__",
                "add_backward": r"self\.grad \+= out\.grad",
                "mul": r"def __mul__",
                "mul_backward": r"self\.grad \+= other\.data \* out\.grad",
                "pow": r"def __pow__",
                "relu": r"def relu",
                "relu_backward": r"self\.grad \+= \(out\.data > 0\)",
                "backward": r"def backward\(self\)",
                "topo": r"def build_topo",
                "seed_grad": r"self\.grad = 1",
                "reversed": r"for v in reversed\(topo\)",
                "truediv": r"def __truediv__",
            }),
            "nn.py": find_lines(MG, "micrograd/nn.py", {
                "module": r"^class Module",
                "zero_grad": r"def zero_grad",
                "neuron": r"^class Neuron",
                "w_init": r"self\.w = \[Value\(random\.uniform",
                "b_init": r"self\.b = Value\(0\)",
                "neuron_call": r"act = sum\(\(wi\*xi",
                "neuron_relu": r"return act\.relu\(\) if self\.nonlin",
                "layer": r"^class Layer",
                "layer_single": r"return out\[0\] if len\(out\) == 1",
                "mlp": r"^class MLP",
                "mlp_layers": r"self\.layers = \[Layer",
                "mlp_call": r"for layer in self\.layers",
            }),
            "test/test_engine.py": find_lines(MG, "test/test_engine.py", {
                "sanity": r"def test_sanity_check",
                "torch_compare": r"import torch",
                "assert_grad": r"assert xmg\.grad == xpt\.grad",
                "more_ops": r"def test_more_ops",
            }),
        },
    }

    # ---------- cnn-explainer ----------
    ce_cnn_js = js_functions(CE, "src/utils/cnn.js")
    ce_cnntf_js = js_functions(CE, "src/utils/cnn-tf.js")
    ce_node_members = js_members(CE, "src/utils/cnn.js", "Node")
    ce_link_members = js_members(CE, "src/utils/cnn.js", "Link")
    ce_vgg_globals = py_globals(CE, "tiny-vgg/tiny-vgg.py")
    nn10 = json.load(open(os.path.join(CE, "public/assets/data/nn_10.json"), encoding="utf-8"))
    ce_layers = []
    for i, l in enumerate(nn10):
        entry = {"index": i, "name": l["name"], "input_shape": l.get("input_shape"),
                 "output_shape": l["output_shape"], "num_neurons": l["num_neurons"]}
        if l.get("weights"):
            w0 = l["weights"][0]
            if isinstance(w0.get("weights"), list):
                shape = []
                x = w0["weights"]
                while isinstance(x, list):
                    shape.append(len(x))
                    x = x[0] if x else None
                entry["kernel_shape"] = shape
            entry["bias_example"] = w0.get("bias")
            entry["num_kernels"] = len(l["weights"])
        ce_layers.append(entry)
    # 参数量合计（conv 层 kernel 元素数 + bias 数 + 输出层）
    total_params = 0
    for l in nn10:
        for w in l.get("weights", []):
            total_params += 1  # bias
            x = w.get("weights")
            n = 1
            while isinstance(x, list):
                n *= len(x)
                x = x[0] if x else None
            if isinstance(w.get("weights"), list):
                total_params += n
    facts["repos"]["cnn-explainer"] = {
        "meta": gitmeta(CE),
        "cnn_js_functions": ce_cnn_js, "cnntf_js_functions": ce_cnntf_js,
        "node_members": ce_node_members, "link_members": ce_link_members,
        "vgg_globals": ce_vgg_globals, "layers": ce_layers,
        "total_params_nn10": total_params,
        "anchors": {
            "src/utils/cnn.js": find_lines(CE, "src/utils/cnn.js", {
                "node_class": r"^class Node",
                "link_class": r"^class Link",
                "construct_json": r"const constructNNFromJSON",
                "single_conv": r"export const singleConv",
                "conv_todo_padding": r"// TODO: implement padding",
                "conv_step": r"let stepSize = \(input\.length - kernel\.length\)",
                "conv_window": r"let curWindow = matrixSlice\(input",
                "conv_dot": r"let dot = matrixDot\(curWindow, kernel\)",
                "convolute": r"const convolute = \(curLayer\)",
                "conv_accum": r"newOutput = matrixAdd\(newOutput, curConvResult\)",
                "conv_bias": r"let biasMatrix = init2DArray",
                "single_relu": r"const singleRelu",
                "relu_max": r"result\[i\]\[j\] = Math\.max\(0, mat\[i\]\[j\]\)",
                "single_pool": r"export const singleMaxPooling",
                "pool_assert_k2": r"console\.assert\(kernelWidth === 2",
                "pool_valid": r"if \(mat\.length % 2 === 1 && padding === 'VALID'\)",
                "pool_max": r"result\[r\]\[c\] = matrixMax\(curWindow\)",
                "flatten": r"const flatten = \(curLayer\)",
                "flatten_order": r"channel -> row -> column",
                "fc_todo": r"const fullyConnect",
                "matrix_add_bug": r"let result = init2DArray\(mat1\.length, mat1\.length, 0\)",
                "temp_main": r"export const tempMain",
            }),
            "src/utils/cnn-tf.js": find_lines(CE, "src/utils/cnn-tf.js", {
                "input_size": r"const networkInputSize = 64",
                "construct_outputs": r"const constructCNNFromOutputs",
                "construct_cnn": r"export const constructCNN = async",
                "layer_apply": r"let curTensor = model\.layers\[l\]\.apply\(preTensor\)",
                "transpose_chw": r"output = output\.transpose\(\[2, 0, 1\]\)",
                "normalize": r"curEntry /= 255",
                "load_model": r"export const loadTrainedModel",
                "crop": r"const cropCentralSquare",
            }),
            "tiny-vgg/tiny-vgg.py": find_lines(CE, "tiny-vgg/tiny-vgg.py", {
                "tinyvgg_class": r"^class TinyVGG",
                "docstring_17": r"for a total of 17 layers and",
                "call_missing": r"x = self\.conv_3_1\(x\)",
                "sequential": r"tiny_vgg = Sequential\(\[",
                "conv1": r"Conv2D\(filters, \(3, 3\), input_shape=",
                "dense_out": r"Dense\(NUM_CLASS, activation='softmax', name='output'\)",
                "loss": r"loss_object = tf\.keras\.losses\.CategoricalCrossentropy",
                "sgd": r"optimizer = tf\.keras\.optimizers\.SGD",
                "adam_commented": r"# optimizer = tf\.keras\.optimizers\.Adam",
                "gradient_tape": r"with tf\.GradientTape\(\) as tape",
                "apply_grads": r"optimizer\.apply_gradients",
                "early_stop": r"if no_improvement_epochs >= PATIENCE",
                "save_best": r"tiny_vgg\.save\('trained_vgg_best\.h5'\)",
                "shuffle": r"dataset = dataset\.shuffle\(buffer_size=shuffle_buffer_size\)",
                "prefetch": r"dataset = dataset\.prefetch",
            }),
            "src/config.js": find_lines(CE, "src/config.js", {
                "class_lists": r"classLists:",
                "num_layers": r"numLayers",
            }),
        },
    }

    # ---------- nanoGPT（衔接段引用，基线与站内 nanogpt 课一致） ----------
    ng_config = py_dataclass_fields(NG, "model.py", "GPTConfig")
    facts["repos"]["nanoGPT"] = {
        "meta": gitmeta(NG),
        "gptconfig_fields": ng_config,
        "anchors": {
            "model.py": find_lines(NG, "model.py", {
                "csa_class": r"^class CausalSelfAttention",
                "c_attn": r"self\.c_attn = nn\.Linear",
                "flash_check": r"self\.flash = hasattr",
                "tril": r"torch\.tril\(torch\.ones",
                "qkv_split": r"q, k, v\s*=\s*self\.c_attn\(x\)\.split",
                "view_heads": r"k = k\.view\(B, T, self\.n_head",
                "sdpa": r"scaled_dot_product_attention\(q, k, v",
                "manual_att": r"att = \(q @ k\.transpose\(-2, -1\)\)",
                "mask_fill": r"att = att\.masked_fill",
                "softmax": r"att = F\.softmax\(att, dim=-1\)",
                "agg": r"y = att @ v",
                "mlp_class": r"^class MLP",
                "gelu": r"x = self\.gelu\(x\)",
                "block_class": r"^class Block",
                "resid_attn": r"x = x \+ self\.attn\(self\.ln_1\(x\)\)",
                "resid_mlp": r"x = x \+ self\.mlp\(self\.ln_2\(x\)\)",
                "gpt_class": r"^class GPT\b",
                "wte": r"wte = nn\.Embedding",
                "wpe": r"wpe = nn\.Embedding",
                "tie": r"self\.transformer\.wte\.weight = self\.lm_head\.weight",
                "config_class": r"^class GPTConfig",
            }),
        },
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)
    # 摘要
    for repo, d in facts["repos"].items():
        unresolved = []
        for file, anchors in d.get("anchors", {}).items():
            for k, v in anchors.items():
                if not v:
                    unresolved.append(f"{file}:{k}")
        print(f"{repo}: meta={d['meta']} unresolved={unresolved}")
    print("nn10 total params:", facts["repos"]["cnn-explainer"]["total_params_nn10"])
    print("facts ->", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
