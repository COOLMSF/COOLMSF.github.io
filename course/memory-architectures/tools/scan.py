#!/usr/bin/env python3
"""从固定源码提交生成课程的结构性事实。禁止在网页中手抄行号或默认值。"""
import ast
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = Path.home() / "git"
OUT = ROOT / "data" / "facts.json"
PROJECTS = {
    "knnlm": ("knnlm", "https://github.com/urvashik/knnlm"),
    "ttt": ("ttt-lm-pytorch", "https://github.com/test-time-training/ttt-lm-pytorch"),
    "titans": ("titans-pytorch", "https://github.com/lucidrains/titans-pytorch"),
    "mamba": ("mamba", "https://github.com/state-spaces/mamba"),
    "rwkv": ("RWKV-LM", "https://github.com/BlinkDL/RWKV-LM"),
    "engram": ("Engram", "https://github.com/deepseek-ai/Engram"),
}
BASELINES = {
    "knnlm": "8afab92bfcc8be28eccdf41fb82582a80977346e",
    "ttt": "cd831db10c8c9a0f6340f02da5613316a8a92b67",
    "titans": "35a549f137548d48aecc26e33c6f8a34a6efc97c",
    "mamba": "e9594ce1c732d97440f0332fdc43170a2294dbfa",
    "rwkv": "2eebb381a6160837ac45896c60d6963ef3cda929",
    "engram": "fb7f84a21f91223715394a33a1dc24bbfb7f788e",
}
FILES = {
    "knnlm": ["build_dstore.py", "fairseq/knnlm.py", "fairseq/sequence_scorer.py", "fairseq/tasks/language_modeling.py"],
    "ttt": ["ttt.py", "README.md"],
    "titans": ["titans_pytorch/neural_memory.py", "titans_pytorch/mac_transformer.py", "titans_pytorch/memory_models.py", "README.md"],
    "mamba": ["mamba_ssm/modules/mamba_simple.py", "mamba_ssm/ops/selective_scan_interface.py"],
    "rwkv": ["RWKV-v7/rwkv_v7_demo.py", "RWKV-v7/rwkv_v7_numpy.py"],
    "engram": ["engram_demo_v1.py", "README.md"],
}
ANCHORS = {
    "knnlm": {
        "build_dstore.py": {"ivf_pq": r"index = faiss\.IndexIVFPQ", "nprobe": r"index\.nprobe", "batch_add": r"index\.add_with_ids"},
        "fairseq/knnlm.py": {"memmap": r"self\.keys = np\.memmap", "index_search": r"self\.index\.search", "l2_recompute": r"l2 = torch\.sum", "target_aggregate": r"yhat_knn_prob = torch\.logsumexp"},
        "fairseq/sequence_scorer.py": {"interpolate": r"probs = combine_knn_and_vocab_probs", "coeff": r"coeffs\[1\] = np\.log\(coeff\)", "query": r"queries = bd\[1\]\[self\.args\.knn_keytype\]"},
    },
    "ttt": {"README.md": {"official": r"This is the official PyTorch model implementation", "tutorial": r"naive implementation of TTT layers for tutorial purposes", "no_training": r"do not recommend training"},
            "ttt.py": {
        "cache": r"class TTTCache", "cache_fields": r"self\.ttt_params_dict = defaultdict", "cache_update": r"def update\(self, py_tree",
        "scan": r"def scan\(", "eta": r"def get_eta", "reshape": r"def get_ttt_inputs", "split_batch": r"reminder_len = L %",
        "dual_condition": r"use_dual_form = cache_params is None", "linear_update": r"W1_last = W1_init", "linear_scan": r"batch_params_dict, XQW_batch = scan",
        "block": r"class Block\(nn\.Module\)", "generate_input": r"def prepare_inputs_for_generation", "next_token": r"input_ids = input_ids\[:, -1\]",
    }},
    "titans": {
        "titans_pytorch/neural_memory.py": {"state": r"NeuralMemState = namedtuple", "grad": r"self\.per_sample_grad_fn = vmap", "surprise": r"surprises = grads\.mul\(-1\)", "momentum": r"momentum = self\.assoc_scan", "decay": r"update = self\.assoc_scan\(1\. - decay_factor", "retrieve": r"def retrieve_memories", "retrieve_call": r"values = functional_call\(self\.memory_model", "store": r"def store_memories", "boundary": r"weights = last_update"},
        "titans_pytorch/mac_transformer.py": {"persistent": r"self\.persistent_memory =", "mac": r"class MemoryAsContextTransformer", "insert_memory": r"mem = NeuralMemory", "flex": r"use_flex_attn = x\.is_cuda", "cache": r"next_neural_mem_cache = mem\.forward"},
        "README.md": {"unofficial": r"Unofficial implementation of \[Titans\]"},
    },
    "mamba": {
        "mamba_ssm/modules/mamba_simple.py": {"forward": r"def forward\(self, hidden_states", "step_entry": r"out, _, _ = self\.step", "fast_condition": r"if self\.use_fast_path and causal_conv1d_fn is not None", "step": r"def step\(self, hidden_states", "conv_fallback": r"conv_state\.copy_\(torch\.roll", "ssm_update": r"ssm_state\.copy_\(ssm_state \* dA", "cache_alloc": r"def allocate_inference_cache", "ssm_shape": r"batch_size, self\.d_model \* self\.expand, self\.d_state", "reset": r"if initialize_states:"},
        "mamba_ssm/ops/selective_scan_interface.py": {"cuda_check": r"def _check_selective_scan_cuda", "scan_fn": r"def selective_scan_fn", "reference": r"def selective_scan_ref", "recurrence": r"x = deltaA\[:, :, i\]", "checkpoint": r"if checkpoint_lvl >= 1"},
    },
    "rwkv": {
        "RWKV-v7/rwkv_v7_numpy.py": {"state": r"state = \(np\.zeros", "matrix_update": r"S = S \* w\.mT", "read": r"y = S @ r", "token_step": r"def RWKV7\("},
        "RWKV-v7/rwkv_v7_demo.py": {"gpt_mode": r"This will load RWKV-7", "cuda_switch": r"USE_CUDA_KERNEL =", "extension": r"load\(name=\"wkv7\"", "fallback_state": r"state = torch\.zeros\(\(B, H, N, N\)", "fallback_update": r"state = state \* w\[", "learning_rate": r"a = torch\.sigmoid", "time_mix": r"class RWKV_Tmix_x070", "gpt_forward": r"def forward\(self, idx\)"},
    },
    "engram": {
        "README.md": {"official": r"official implementation for the paper", "conditional_memory": r"conditional memory.*as a complementary sparsity axis", "demo": r"mocks standard components"},
        "engram_demo_v1.py": {"config": r"class EngramConfig", "hash": r"class NgramHashMapping", "hash_mix": r"head_hash = mix % mod", "embedding": r"class MultiHeadEmbedding", "gate": r"gate = \(normed_key \* normed_query\)", "attn_mock": r"self\.attn = lambda", "moe_mock": r"self\.moe", "forward": r"class Engram\(nn\.Module\)"}},
}


def literal(node):
    if node is None:
        return "(继承父类)"
    if isinstance(node, (ast.Constant, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.UnaryOp, ast.BinOp)):
        try:
            return repr(ast.literal_eval(node))
        except (ValueError, TypeError):
            pass
    return ast.unparse(node)


def find_class(tree, name):
    return next((x for x in ast.walk(tree) if isinstance(x, ast.ClassDef) and x.name == name), None)


def parameters(tree, class_name=None, function_name="__init__"):
    scopes = [find_class(tree, class_name)] if class_name else list(tree.body)
    for scope in scopes:
        if scope is None:
            continue
        body = scope.body if hasattr(scope, "body") else []
        for fn in body:
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name == function_name:
                args = fn.args.posonlyargs + fn.args.args
                ndefaults = len(fn.args.defaults)
                pairs = [(a, None) for a in args[:-ndefaults]] if ndefaults else [(a, None) for a in args]
                if ndefaults:
                    pairs += list(zip(args[-ndefaults:], fn.args.defaults))
                pairs += [(a, d) for a, d in zip(fn.args.kwonlyargs, fn.args.kw_defaults)]
                return [{"name": a.arg, "default": literal(d), "line": d.lineno if d else a.lineno,
                         "type": ast.unparse(a.annotation) if a.annotation else ""} for a, d in pairs if a.arg != "self"]
    raise KeyError(f"not found: {class_name}.{function_name}")


def dataclass_fields(tree, name):
    cls = find_class(tree, name)
    result = []
    for node in cls.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            result.append({"name": node.target.id, "default": literal(node.value), "line": node.lineno,
                           "type": ast.unparse(node.annotation)})
    return result


def namedtuple_fields(tree, name):
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            if isinstance(node.value, ast.Call) and len(node.value.args) > 1 and isinstance(node.value.args[1], (ast.List, ast.Tuple)):
                return [{"name": ast.literal_eval(x), "line": x.lineno} for x in node.value.args[1].elts]
    raise KeyError(name)


def find_function(tree, class_name, function_name):
    if class_name:
        cls = find_class(tree, class_name)
        return next(x for x in cls.body if isinstance(x, ast.FunctionDef) and x.name == function_name)
    return next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == function_name)


def relative_file(path):
    if path.parent.name == "RWKV-v7":
        return "RWKV-v7/" + path.name
    if path.parent.name == "fairseq" and path.name == "knnlm.py":
        return "fairseq/knnlm.py"
    if path.parent.name == "modules":
        return "mamba_ssm/modules/" + path.name
    return path.name


def instance_fields(path, class_name, function_name, names):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    fn = find_function(tree, class_name, function_name)
    result = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self" and target.attr in names:
                    result.append({"name": target.attr, "value": ast.unparse(node.value), "line": node.lineno, "file": relative_file(path)})
    if {x["name"] for x in result} != set(names):
        raise ValueError(f"Missing fields in {path}: {set(names)-{x['name'] for x in result}}")
    return result


def call_shapes(path, class_name, function_name, names, occurrence=1):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    if occurrence == 2:
        # RWKV 的同名 fallback 函数：直接定位 else 分支中的第二个定义。
        fn = [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef) and x.name == function_name][1]
    else:
        fn = find_function(tree, class_name, function_name)
    result = [{"name": t.id, "value": ast.unparse(node.value), "line": node.lineno, "file": relative_file(path)}
              for node in ast.walk(fn) if isinstance(node, ast.Assign)
              for t in node.targets if isinstance(t, ast.Name) and t.id in names and isinstance(node.value, ast.Call)]
    if {x["name"] for x in result} != set(names):
        raise ValueError(f"Missing shapes in {path}: {set(names)-{x['name'] for x in result}}")
    return result


def state_shapes(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "state" for t in node.targets):
            values = node.value.elts
            return [{"name": f"state[{i}]", "parent": "state", "value": ast.unparse(x), "line": x.lineno, "file": relative_file(path)} for i, x in enumerate(values)]
    raise ValueError(f"Missing state tuple: {path}")


def main():
    facts = {"schema": 1, "repos": {}, "anchors": {}, "parameters": {}, "structures": {}}
    for project, (folder, url) in PROJECTS.items():
        repo = GIT / folder
        commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        if commit != BASELINES[project]:
            raise ValueError(f"Baseline changed for {project}: {commit}; review sources before rebuilding")
        date = subprocess.check_output(["git", "-C", str(repo), "log", "-1", "--format=%cs"], text=True).strip()
        facts["repos"][project] = {"folder": str(repo), "url": url, "commit": commit, "date": date}
        facts["anchors"][project] = {}
        for file in FILES[project]:
            text = (repo / file).read_text(encoding="utf-8")
            facts["anchors"][project][file] = {}
            if file in ANCHORS.get(project, {}):
                for label, pattern in ANCHORS[project][file].items():
                    match = re.search(pattern, text, flags=re.MULTILINE)
                    if not match:
                        raise ValueError(f"Missing anchor {project}/{file}:{label}")
                    line = text[:match.start()].count("\n") + 1
                    facts["anchors"][project][file][label] = {"line": line, "text": text.splitlines()[line-1].strip()}
            if file.endswith(".py"):
                tree = ast.parse(text, filename=file)
                symbols = []
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                        symbols.append({"name": node.name, "kind": type(node).__name__, "line": node.lineno, "end": node.end_lineno})
                        if isinstance(node, ast.ClassDef):
                            for method in node.body:
                                if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                    symbols.append({"name": f"{node.name}.{method.name}", "kind": "method", "line": method.lineno, "end": method.end_lineno})
                facts.setdefault("symbols", {}).setdefault(project, {})[file] = symbols
        facts["parameters"][project] = {}
    facts["parameters"]["knnlm"]["build_dstore"] = cli_parameters(GIT / "knnlm/build_dstore.py")
    facts["parameters"]["knnlm"]["LanguageModelingTask"] = cli_parameters(GIT / "knnlm/fairseq/tasks/language_modeling.py", ["knn-keytype", "probe", "k", "dstore-size", "dstore-filename", "indexfile", "lmbda", "knn-sim-func", "faiss-metric-type", "dstore-fp16", "move-dstore-to-mem"])
    facts["parameters"]["ttt"]["TTTConfig"] = parameters(ast.parse((GIT / "ttt-lm-pytorch/ttt.py").read_text()), "TTTConfig")
    facts["parameters"]["mamba"]["Mamba"] = parameters(ast.parse((GIT / "mamba/mamba_ssm/modules/mamba_simple.py").read_text()), "Mamba")
    facts["parameters"]["titans"]["NeuralMemory"] = parameters(ast.parse((GIT / "titans-pytorch/titans_pytorch/neural_memory.py").read_text()), "NeuralMemory")
    facts["parameters"]["titans"]["MemoryAsContextTransformer"] = parameters(ast.parse((GIT / "titans-pytorch/titans_pytorch/mac_transformer.py").read_text()), "MemoryAsContextTransformer")
    facts["parameters"]["rwkv"]["RWKV7_Demo"] = script_assignments(GIT / "RWKV-LM/RWKV-v7/rwkv_v7_demo.py", ["MODEL_PATH", "args.n_layer", "args.n_embd", "D_DECAY_LORA", "D_AAA_LORA", "D_MV_LORA", "D_GATE_LORA", "args.vocab_size", "args.head_size_a", "USE_CUDA_KERNEL", "DTYPE"])
    facts["parameters"]["engram"]["EngramConfig"] = dataclass_fields(ast.parse((GIT / "Engram/engram_demo_v1.py").read_text()), "EngramConfig")
    facts["parameters"]["engram"]["BackBoneConfig"] = dataclass_fields(ast.parse((GIT / "Engram/engram_demo_v1.py").read_text()), "BackBoneConfig")
    facts["structures"]["ttt.TTTCache"] = instance_fields(
        GIT / "ttt-lm-pytorch/ttt.py", "TTTCache", "__init__",
        ["seqlen_offset", "mini_batch_size", "ttt_params_dict", "ttt_param_names", "conv_states_dic"])
    facts["structures"]["titans.NeuralMemState"] = [dict(x, file="titans_pytorch/neural_memory.py") for x in namedtuple_fields(ast.parse((GIT / "titans-pytorch/titans_pytorch/neural_memory.py").read_text()), "NeuralMemState")]
    facts["structures"]["knnlm.KNN_Dstore"] = instance_fields(
        GIT / "knnlm/fairseq/knnlm.py", "KNN_Dstore", "__init__",
        ["dimension", "k", "dstore_size", "metric_type", "sim_func", "dstore_fp16", "index"])
    facts["structures"]["mamba.inference_cache"] = call_shapes(
        GIT / "mamba/mamba_ssm/modules/mamba_simple.py", "Mamba", "allocate_inference_cache",
        ["conv_state", "ssm_state"])
    facts["structures"]["rwkv.state"] = state_shapes(GIT / "RWKV-LM/RWKV-v7/rwkv_v7_numpy.py")
    facts["structures"]["rwkv.RWKV7_OP.state"] = call_shapes(
        GIT / "RWKV-LM/RWKV-v7/rwkv_v7_demo.py", None, "RWKV7_OP", ["state"], occurrence=2)
    facts["structures"]["engram.EngramConfig"] = dataclass_fields(
        ast.parse((GIT / "Engram/engram_demo_v1.py").read_text()), "EngramConfig")
    for key, fields in facts["structures"].items():
        for field in fields:
            project = key.split(".")[0]
            if "file" in field:
                lines = (GIT / PROJECTS[project][0] / field["file"]).read_text().splitlines()
                if not 1 <= field["line"] <= len(lines):
                    raise ValueError(f"Field line outside file: {key}.{field['name']}")
                # 字段存在性由其 AST 父节点保证；多行 tuple 的第二个元素不重复变量名。
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "repos": len(facts["repos"]),
                      "anchors": sum(len(a) for p in facts["anchors"].values() for a in p.values()),
                      "parameters": sum(len(x) for p in facts["parameters"].values() for x in p.values()),
                      "structures": sum(len(x) for x in facts["structures"].values())}, ensure_ascii=False))


def cli_parameters(path, selected=None):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != "add_argument" or not node.args:
            continue
        try:
            name = ast.literal_eval(node.args[0])
        except (ValueError, TypeError):
            continue
        if selected and name.lstrip("-") not in selected:
            continue
        kw = {x.arg: x.value for x in node.keywords}
        if not selected and not name.startswith("--"):
            continue
        result.append({"name": name, "default": literal(kw.get("default")) if "default" in kw else ("False (store_true)" if "action" in kw and ast.unparse(kw["action"]) == "'store_true'" else "(必填/None)"),
                       "line": node.lineno, "type": ast.unparse(kw["type"]) if "type" in kw else ""})
    return result


def script_assignments(path, names):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    result = []
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            name = ast.unparse(target)
            if name in names:
                result.append({"name": name, "default": ast.unparse(node.value), "line": node.lineno, "type": "module global"})
    if len(result) != len(names):
        raise ValueError(f"Missing globals in {path}: {set(names)-{x['name'] for x in result}}")
    return result


def anchor(facts, project, file, label):
    return facts["anchors"][project][file][label]


if __name__ == "__main__":
    main()
