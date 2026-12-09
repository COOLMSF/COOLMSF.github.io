#!/usr/bin/env python3
"""
线代课 · 结构性事实扫描器（三课共用，输出各自的 facts.json）
所有行号 / 默认值 / 字段表都从这里生成，禁止手抄。
用法: python3 scan.py <linalg-token|linalg-attention|linalg-svd>

基线:
  ~/git/nanoGPT           master 3adf61e
  ~/git/LLMs-from-scratch main   c62fc7c
  ~/git/flash-attention   main   c3d14b2
  ~/git/llama.cpp         master 422534b
"""
import ast
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
REPOS = {
    "nanoGPT": f"{HOME}/git/nanoGPT",
    "LLMs-from-scratch": f"{HOME}/git/LLMs-from-scratch",
    "flash-attention": f"{HOME}/git/flash-attention",
    "llama.cpp": f"{HOME}/git/llama.cpp",
}


def git_info(repo):
    return subprocess.check_output(
        ["git", "-C", repo, "log", "-1", "--format=%h|%ad", "--date=short"], text=True
    ).strip().split("|")


def read_lines(repo, path):
    with open(os.path.join(repo, path), encoding="utf-8") as f:
        return f.read().splitlines()


def find_line(repo, path, pattern, occurrence=1, regex=False):
    """按文本/正则定位行号（1-based）。找不到抛异常，禁止编造。"""
    lines = read_lines(repo, path)
    hits = []
    for i, l in enumerate(lines, 1):
        ok = re.search(pattern, l) if regex else (pattern in l)
        if ok:
            hits.append(i)
    if len(hits) < occurrence:
        raise ValueError(f"anchor not found: {repo}/{path} :: {pattern!r} (occ {occurrence})")
    return hits[occurrence - 1]


def anchors_from_spec(repo, path, spec):
    """spec: {key: (pattern, occurrence, regex?)} → {key: {line, text}}"""
    lines = read_lines(repo, path)
    out = {}
    for key, sp in spec.items():
        pat, occ = sp[0], sp[1] if len(sp) > 1 else 1
        rx = sp[2] if len(sp) > 2 else False
        ln = find_line(repo, path, pat, occ, rx)
        out[key] = {"line": ln, "text": lines[ln - 1].strip()}
    return out


# ---------------------------------------------------------------- nanoGPT
def scan_nanogpt():
    repo = REPOS["nanoGPT"]
    src = "\n".join(read_lines(repo, "model.py"))
    tree = ast.parse(src)
    lines = src.splitlines()

    classes = []
    init_members = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            methods = [{"name": m.name, "line": m.lineno, "end": m.end_lineno}
                       for m in node.body if isinstance(m, ast.FunctionDef)]
            classes.append({"name": node.name, "line": node.lineno,
                            "end": node.end_lineno, "methods": methods})
            members = []
            for m in node.body:
                if isinstance(m, ast.FunctionDef) and m.name == "__init__":
                    for st in ast.walk(m):
                        if isinstance(st, ast.Assign):
                            for t in st.targets:
                                if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                                    raw = lines[st.lineno - 1]
                                    members.append({
                                        "name": t.attr, "rhs": ast.unparse(st.value),
                                        "line": st.lineno,
                                        "comment": raw.split("#", 1)[1].strip() if "#" in raw else None,
                                    })
            if members:
                init_members[node.name] = members

    gptconfig = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "GPTConfig":
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    raw = lines[item.lineno - 1]
                    gptconfig.append({
                        "name": item.target.id, "type": ast.unparse(item.annotation),
                        "default": ast.unparse(item.value) if item.value else None,
                        "line": item.lineno,
                        "comment": raw.split("#", 1)[1].strip() if "#" in raw else None,
                    })

    spec = {
        "c_attn": ("self.c_attn = nn.Linear",),
        "c_proj_attn": ("self.c_proj = nn.Linear(config.n_embd, config.n_embd",),
        "flash_detect": ("self.flash = hasattr",),
        "mask_buffer": ('register_buffer("bias"',),
        "qkv_split": ("self.c_attn(x).split",),
        "head_reshape_k": ("k = k.view",),
        "head_reshape_q": ("q = q.view",),
        "head_reshape_v": ("v = v.view",),
        "sdpa": ("scaled_dot_product_attention(q, k, v",),
        "qk_score": ("att = (q @ k.transpose",),
        "mask_fill": ("masked_fill",),
        "softmax": ("att = F.softmax",),
        "attn_dropout": ("att = self.attn_dropout",),
        "av_agg": ("y = att @ v",),
        "head_merge": ("y = y.transpose(1, 2).contiguous",),
        "out_proj": ("y = self.resid_dropout(self.c_proj(y))",),
        "mlp_fc": ("self.c_fc    = nn.Linear",),
        "mlp_gelu": ("self.gelu",),
        "mlp_proj": ("self.c_proj  = nn.Linear",),
        "residual_attn": ("x = x + self.attn",),
        "residual_mlp": ("x = x + self.mlp",),
        "wte": ("wte = nn.Embedding",),
        "wpe": ("wpe = nn.Embedding",),
        "lm_head": ("self.lm_head = nn.Linear",),
        "weight_tying": ("self.transformer.wte.weight = self.lm_head.weight",),
        "tok_emb": ("tok_emb = self.transformer.wte(idx)",),
        "pos_emb": ("pos_emb = self.transformer.wpe(pos)",),
        "emb_add": ("drop(tok_emb + pos_emb)",),
        "block_loop": ("for block in self.transformer.h",),
        "ln_f": ("x = self.transformer.ln_f(x)",),
        "logits_train": ("logits = self.lm_head(x)",),
        "cross_entropy": ("F.cross_entropy",),
        "logits_infer": ("self.lm_head(x[:, [-1], :])",),
        "layernorm_call": ("F.layer_norm",),
        "init_normal": ("torch.nn.init.normal_(module.weight",),
        "init_scaled": ("std=0.02/math.sqrt(2 * config.n_layer)",),
        "assert_heads": ("assert config.n_embd % config.n_head == 0",),
    }
    return {
        "commit": git_info(repo),
        "classes": classes,
        "init_members": init_members,
        "gptconfig": gptconfig,
        "anchors": {"model.py": anchors_from_spec(repo, "model.py", spec)},
        "model_lines": len(lines),
    }


# ---------------------------------------------------------------- ch03 notebook
def scan_ch03():
    repo = REPOS["LLMs-from-scratch"]
    nbpath = "ch03/01_main-chapter-code/ch03.ipynb"
    nb = json.load(open(os.path.join(repo, nbpath), encoding="utf-8"))
    code_cells = []
    ci = 0
    for c in nb["cells"]:
        if c["cell_type"] != "code":
            continue
        src_lines = "".join(c["source"]).splitlines()
        code_cells.append({"idx": ci, "lines": src_lines})
        ci += 1

    def cell_line(cidx, pattern, occurrence=1):
        lines = code_cells[cidx]["lines"]
        hits = [i for i, l in enumerate(lines, 1) if pattern in l]
        if len(hits) < occurrence:
            raise ValueError(f"ch03 cell#{cidx} anchor not found: {pattern!r}")
        ln = hits[occurrence - 1]
        return {"cell": cidx, "line": ln, "text": lines[ln - 1].strip()}

    anchors = {
        "inputs_tensor": cell_line(1, "inputs = torch.tensor"),
        "dot_product": cell_line(2, "torch.dot(x_i, query)"),
        "naive_norm": cell_line(4, "attn_scores_2 / attn_scores_2.sum()"),
        "softmax_naive": cell_line(5, "torch.exp(x) / torch.exp(x).sum"),
        "torch_softmax": cell_line(6, "torch.softmax(attn_scores_2"),
        "wq_rand": cell_line(15, "W_query = torch.nn.Parameter"),
        "q_proj": cell_line(16, "query_2 = x_2 @ W_query"),
        "keys_batch": cell_line(17, "keys = inputs @ W_key"),
        "scores_row": cell_line(19, "attn_scores_2 = query_2 @ keys.T"),
        "scale_sqrt": cell_line(20, "attn_scores_2 / d_k**0.5"),
        "sa_v1_class": cell_line(22, "class SelfAttention_v1"),
        "sa_v1_ctx": cell_line(22, "context_vec = attn_weights @ values"),
        "sa_v2_class": cell_line(23, "class SelfAttention_v2"),
        "sa_v2_linear": cell_line(23, "nn.Linear(d_in, d_out, bias=qkv_bias)"),
        "mask_tril": cell_line(25, "torch.tril(torch.ones"),
        "mask_neg_inf": cell_line(27, "-torch.inf") if any("-torch.inf" in l for l in code_cells[27]["lines"]) else cell_line(28, "-torch.inf"),
        "causal_class": cell_line(33, "class CausalAttention"),
        "causal_triu": cell_line(33, "torch.triu"),
        "causal_masked_fill": cell_line(33, "masked_fill"),
        "mha_wrapper": cell_line(34, "class MultiHeadAttentionWrapper"),
        "mha_class": cell_line(35, "class MultiHeadAttention"),
        "mha_assert": cell_line(35, "d_out must be divisible"),
        "mha_head_dim": cell_line(35, "self.head_dim = d_out // num_heads"),
        "mha_out_proj": cell_line(35, "self.out_proj = nn.Linear"),
        "mha_view": cell_line(35, ".view(b, num_tokens, self.num_heads, self.head_dim)"),
        "mha_scores": cell_line(35, "attn_scores = queries @ keys.transpose(2, 3)"),
        "mha_context": cell_line(35, "context_vec = (attn_weights @ values)"),
    }
    return {
        "commit": git_info(repo),
        "notebook": nbpath,
        "code_cell_count": len(code_cells),
        "anchors": anchors,
        "cells": {str(c["idx"]): c["lines"] for c in code_cells
                  if c["idx"] in {1, 2, 4, 5, 15, 16, 17, 19, 20, 22, 23, 33, 35}},
    }


# ---------------------------------------------------------------- flash-attention
def scan_flash():
    repo = REPOS["flash-attention"]
    py = "flash_attn/flash_attn_interface.py"
    sm = "csrc/flash_attn/src/softmax.h"
    spec_py = {
        "func_def": ("def flash_attn_func(",),
        "scale_default": ("softmax_scale=None,", 3),
        "causal_default": ("causal=False,", 3),
        "window_default": ("window_size=(-1, -1),", 3),
        "softcap_default": ("softcap=0.0, # 0.0 means deactivated",),
        "scale_fallback": ("softmax_scale = q.shape[-1] ** (-0.5)", 3),
        "doc_scale": ("Default to 1 / sqrt(headdim)", 3),
        "doc_causal_align": ("causal mask is aligned to the bottom right", 2),
        "doc_mqa": ("Supports multi-query and grouped-query attention", 2),
    }
    spec_sm = {
        "rescale_fn": ("void softmax_rescale_o(",),
        "is_first": ("if (Is_first) {",),
        "max_prev_copy": ("cute::copy(row_max, scores_max_prev)",),
        "rescale_factor": ("float scores_scale = exp2f((scores_max_prev(mi) - scores_max_cur)",),
        "rescale_sum": ("row_sum(mi) *= scores_scale",),
        "rescale_o": ("acc_o_rowcol(mi, ni) *= scores_scale",),
        "exp2_trick": ("tensor(mi, ni) = exp2f(tensor(mi, ni) * scale - max_scaled)",),
        "ffma_comment": ("instruction instead of fadd and fmul separately",),
        "neg_inf_guard": ("max(mi) == -INFINITY ? 0.f",),
        "normalize_fn": ("TensorT normalize_softmax_lse(",),
        "lse": ("lse(mi) = (sum == 0.f || sum != sum)",),
        "scale_exp2_fn": ("void scale_apply_exp2(",),
    }
    fk = "csrc/flash_attn/src/flash_fwd_kernel.h"
    spec_fk = {
        "rowblock_fn": ("inline __device__ void compute_attn_1rowblock(",),
        "nblock_loop": ("for (; n_block >= n_block_min; --n_block) {",),
        "apply_mask": ("mask.template apply_mask<Is_causal, Is_even_MN>(",),
        "rescale_first": ("softmax.template softmax_rescale_o</*Is_first=*/true",),
        "rescale_next": ("softmax.template softmax_rescale_o</*Is_first=*/false",),
        "gemm_rs_pv": ("FLASH_NAMESPACE::gemm_rs(acc_o, tOrP, tOrVt",),
        "normalize": ("Tensor lse = softmax.template normalize_softmax_lse<Is_dropout>(",),
        "prefetch_k": ("FLASH_NAMESPACE::copy</*Is_even_MN=*/true, Is_even_K>(gmem_tiled_copy_QKV, tKgK(_, _, _, n_block - 1)",),
    }
    return {
        "commit": git_info(repo),
        "anchors": {
            py: anchors_from_spec(repo, py, spec_py),
            sm: anchors_from_spec(repo, sm, spec_sm),
            fk: anchors_from_spec(repo, fk, spec_fk),
        },
    }


# ---------------------------------------------------------------- llama.cpp quants
def scan_quants():
    repo = REPOS["llama.cpp"]
    common = "ggml/src/ggml-common.h"
    quants = "ggml/src/ggml-quants.c"
    ggml_c = "ggml/src/ggml.c"
    ggml_h = "ggml/include/ggml.h"
    cpuq = "ggml/src/ggml-cpu/quants.c"
    cpuc = "ggml/src/ggml-cpu/ggml-cpu.c"

    spec_common = {
        "qk_k": ("#define QK_K 256",),
        "k_scale_size": ("#define K_SCALE_SIZE 12",),
        "qk4_0": ("#define QK4_0 32",),
        "qk8_0": ("#define QK8_0 32",),
        "q4_0_struct": ("} block_q4_0;",),
        "q4_0_d": ("ggml_half d;           // delta", 2),
        "q4_0_qs": ("uint8_t qs[QK4_0 / 2];",),
        "q4_0_assert": ("static_assert(sizeof(block_q4_0)",),
        "q8_0_struct": ("} block_q8_0;",),
        "q4_k_comment_bpw": ("// Effectively 4.5 bits per weight",),
        "q4_k_comment_affine": ("// weight is represented as x = a * q + b", 2),
        "q4_k_struct": ("} block_q4_K;",),
        "q4_k_scales": ("uint8_t scales[K_SCALE_SIZE];",),
        "q4_k_qs": ("uint8_t qs[QK_K/2];",),
        "q4_k_assert": ("static_assert(sizeof(block_q4_K)",),
        "q6_k_struct": ("} block_q6_K;",),
        "q2_k_comment_bpw": ("// Effectively 2.625 bits per weight",),
        "q3_k_comment_bpw": ("// Effectively 3.4375 bits per weight",),
    }
    spec_quants = {
        "q4_0_ref": ("void quantize_row_q4_0_ref(",),
        "q4_0_amax": ("float amax = 0.0f; // absolute max",),
        "q4_0_d": ("const float d  = max / -8;",),
        "q4_0_id": ("const float id = d ? 1.0f/d : 0.0f;", 1),
        "q4_0_store_d": ("y[i].d = GGML_FP32_TO_FP16(d);", 3),
        "q4_0_round": ("const uint8_t xi0 = MIN(15, (int8_t)(x0 + 8.5f));",),
        "q4_0_pack": ("y[i].qs[j] |= xi1 << 4;", 1),
        "q4_1_d": ("const float d  = (max - min) / ((1 << 4) - 1);",),
        "q8_0_ref": ("void quantize_row_q8_0_ref(",),
        "q4_0_deq": ("void dequantize_row_q4_0(",),
        "make_qx": ("static float make_qx_quants(",),
        "make_qkx1": ("static float make_qkx1_quants(",),
        "make_qkx2": ("static float make_qkx2_quants(",),
        "q4_k_ref": ("void quantize_row_q4_K_ref(",),
        "q4_k_weights": ("weights[l] = av_x + fabsf(x[32*j + l]);",),
        "q4_k_search": ("scales[j] = make_qkx2_quants(32, 15,",),
        "q4_k_inv_scale": ("float inv_scale = max_scale > 0 ? 63.f/max_scale : 0.f;", 1),
        "q4_k_6bit": ("ls = MIN(63, ls);", 1),
        "q4_k_store_d": ("y[i].d = GGML_FP32_TO_FP16(max_scale/63.f);", 1),
        "q4_k_affine": ("int l = nearest_int((x[32*j + ii] + dm)/d);", 1),
        "q4_k_clamp": ("l = MAX(0, MIN(15, l));", 1),
        "q4_k_deq": ("void dequantize_row_q4_K(",),
    }
    spec_c = {
        "q4_0_traits": ('.type_name                = "q4_0",',),
        "q4_k_traits": ('.type_name                = "q4_K",',),
    }
    spec_cpuc = {
        "q4_k_vecdot": (".vec_dot                  = ggml_vec_dot_q4_K_q8_K,",),
        "q4_0_vecdot": (".vec_dot                  = ggml_vec_dot_q4_0_q8_0,",),
        "q4_k_cpu_traits": ("[GGML_TYPE_Q4_K] = {",),
    }
    spec_h = {
        "type_f32": ("GGML_TYPE_F32     = 0,",),
        "type_f16": ("GGML_TYPE_F16     = 1,",),
        "type_q4_0": ("GGML_TYPE_Q4_0    = 2,",),
        "type_q8_0": ("GGML_TYPE_Q8_0    = 8,",),
        "type_q4_k": ("GGML_TYPE_Q4_K    = 12,",),
    }
    spec_cpu = {
        "vecdot_generic": ("void ggml_vec_dot_q4_K_q8_K_generic(",),
    }

    # 解析所有 block_* 结构体：字段表 + static_assert 尺寸
    lines = read_lines(repo, common)
    blocks = []
    i = 0
    while i < len(lines):
        m = re.match(r"typedef struct \{", lines[i])
        if m:
            start = i + 1
            j = i + 1
            fields = []
            depth = 0
            while j < len(lines):
                l = lines[j]
                em = re.match(r"\} (block_\w+);", l)
                if em and depth == 0:
                    break
                if "union {" in l or re.search(r"struct \{", l):
                    depth += 1
                if depth > 0 and l.strip().startswith("}"):
                    depth -= 1
                fm = re.match(r"\s*(ggml_half2?|uint8_t|int8_t|uint16_t|uint32_t|int16_t|ggml_half)\s+(\w+)(\[[^\]]*\])?\s*;", l)
                if fm:
                    comment = l.split("//", 1)[1].strip() if "//" in l else None
                    fields.append({"type": fm.group(1), "name": fm.group(2),
                                   "array": fm.group(3), "line": j + 1, "comment": comment})
                j += 1
            if j < len(lines):
                em = re.match(r"\} (block_\w+);", lines[j])
                if em:
                    name = em.group(1)
                    size = None
                    bpw = None
                    # 向下找 static_assert / 向上找 bits per weight 注释
                    for k in range(j + 1, min(j + 3, len(lines))):
                        if "static_assert" in lines[k]:
                            size = lines[k].strip()
                    for k in range(max(0, i - 6), i):
                        bm = re.search(r"Effectively ([\d.]+) bits per weight", lines[k])
                        if bm:
                            bpw = float(bm.group(1))
                    blocks.append({"name": name, "line": i + 1, "end": j + 1,
                                   "fields": fields, "assert": size, "bpw_comment": bpw})
                    i = j
        i += 1

    # type_traits 表: 提取 q4_0/q8_0/q4_K/q6_K 条目
    clines = read_lines(repo, ggml_c)
    traits = []
    for idx, l in enumerate(clines):
        m = re.search(r'\.type_name\s+= "(\w+)",', l)
        if m and m.group(1) in {"f32", "f16", "q4_0", "q4_1", "q8_0", "q2_K", "q3_K", "q4_K", "q5_K", "q6_K"}:
            entry = {"type_name": m.group(1), "line": idx + 1}
            for k in range(idx + 1, min(idx + 8, len(clines))):
                for key in ("blck_size", "type_size", "is_quantized"):
                    km = re.search(rf"\.{key}\s+= ([^,]+),", clines[k])
                    if km:
                        entry[key] = km.group(1).strip()
            traits.append(entry)

    return {
        "commit": git_info(repo),
        "anchors": {
            common: anchors_from_spec(repo, common, spec_common),
            quants: anchors_from_spec(repo, quants, spec_quants),
            ggml_c: anchors_from_spec(repo, ggml_c, spec_c),
            ggml_h: anchors_from_spec(repo, ggml_h, spec_h),
            cpuq: anchors_from_spec(repo, cpuq, spec_cpu),
            cpuc: anchors_from_spec(repo, cpuc, spec_cpuc),
        },
        "blocks": blocks,
        "type_traits": traits,
    }



def scan_lora():
    repo = REPOS["llama.cpp"]
    ad = "src/llama-adapter.h"
    gr = "src/llama-graph.cpp"
    ex = "tools/export-lora/export-lora.cpp"
    qt = "src/llama-quant.cpp"
    spec_ad = {
        "lora_weight_struct": ("struct llama_adapter_lora_weight {",),
        "a_tensor": ("ggml_tensor * a = nullptr;",),
        "b_tensor": ("ggml_tensor * b = nullptr;",),
        "get_scale": ("float get_scale(float alpha, float adapter_scale) const {",),
        "rank_from_b": ("const float rank  = (float) b->ne[0];",),
        "alpha_over_r": ("const float scale = alpha ? adapter_scale * alpha / rank : adapter_scale;",),
        "alpha_member": ("float alpha;",),
    }
    spec_gr = {
        "build_lora_mm": ("ggml_tensor * llm_graph_context::build_lora_mm(",),
        "base_mm": ("ggml_tensor * res = ggml_mul_mat_ext(",),
        "lora_scale": ("const float scale = lw->get_scale(lora.first->alpha, adapter_scale);",),
        "lora_ba": ("ggml_tensor * ab_cur = ggml_mul_mat(",),
        "lora_inner_a": ("ggml_mul_mat(ctx0, lw->a, cur)",),
        "lora_scale_op": ("ab_cur = ggml_scale(ctx0, ab_cur, scale);",),
        "lora_add": ("res = ggml_add(ctx0, res, ab_cur);",),
        "wq_lora": ("Qcur = build_lora_mm(layer.wq, cur);",),
    }
    spec_ex = {
        "read_alpha": ('alpha = get_kv_f32(ctx_gguf, "adapter.lora.alpha");',),
        "export_scale": ("const float scale = alpha ? adapters[i]->scale * alpha / rank : adapters[i]->scale;",),
        "export_delta_scale": ("delta = ggml_scale(ctx0, delta, scale);",),
    }
    spec_qt = {
        "q4km_q6k": ("use_more_bits(qs.i_attention_wv, qs.n_attention_wv)) { new_type = GGML_TYPE_Q6_K; }",),
        "q4ks_q5k": ("ftype == LLAMA_FTYPE_MOSTLY_Q4_K_S && qs.i_attention_wv < 4",),
        "comment_70b": ("// 8x smaller compared to attn_q.weight.",),
        "expert_q8": ("// for the 8-expert model, bumping this to Q8_0 trades just ~128MB",),
    }
    return {
        "commit": git_info(repo),
        "anchors": {
            ad: anchors_from_spec(repo, ad, spec_ad),
            gr: anchors_from_spec(repo, gr, spec_gr),
            ex: anchors_from_spec(repo, ex, spec_ex),
            qt: anchors_from_spec(repo, qt, spec_qt),
        },
    }



def numeric_facts():
    """纯 Python 复算 ch03 的数值例（inputs 来自 cell#1，seed=123 的权重无法离线复现，
    这里只复算不依赖随机种子的部分：点积/归一化/softmax）。"""
    import math
    inputs = [[0.43, 0.15, 0.89], [0.55, 0.87, 0.66], [0.57, 0.85, 0.64],
              [0.22, 0.58, 0.33], [0.77, 0.25, 0.10], [0.05, 0.80, 0.55]]
    # 校验 inputs 与源码一致
    repo = REPOS["LLMs-from-scratch"]
    lines = read_lines(repo, "ch03/01_main-chapter-code/ch03.ipynb")
    src = "\n".join(lines)
    for row in inputs:
        for v in row:
            assert str(v) in src, f"input value {v} not in notebook"
    q = inputs[1]
    scores = [sum(a*b for a, b in zip(x, q)) for x in inputs]
    norm = [s/sum(scores) for s in scores]
    mx = max(scores)
    exps = [math.exp(s-mx) for s in scores]
    sm = [e/sum(exps) for e in exps]
    scaled = [s/math.sqrt(3) for s in scores]
    mx2 = max(scaled)
    e2 = [math.exp(s-mx2) for s in scaled]
    sm2 = [e/sum(e2) for e in e2]
    r4 = lambda xs: [round(x, 4) for x in xs]
    return {
        "inputs": inputs, "query_idx": 1,
        "dot_scores": r4(scores), "naive_norm": r4(norm),
        "softmax": r4(sm), "scaled_scores": r4(scaled), "softmax_scaled": r4(sm2),
        "sqrt_dk": round(math.sqrt(3), 4),
    }


def main():
    course = sys.argv[1] if len(sys.argv) > 1 else "linalg-token"
    outdir = os.path.join(os.path.dirname(__file__), "..", "data")
    os.makedirs(outdir, exist_ok=True)
    facts = {"course": course, "numeric": numeric_facts()}
    if course in ("linalg-token", "linalg-attention"):
        facts["nanoGPT"] = scan_nanogpt()
        facts["ch03"] = scan_ch03()
    if course == "linalg-attention":
        facts["flash"] = scan_flash()
    if course == "linalg-svd":
        facts["quants"] = scan_quants()
        facts["lora"] = scan_lora()
    path = os.path.join(outdir, "facts.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)
    print(f"OK {path}: nanoGPT={facts.get('nanoGPT',{}).get('commit')} "
          f"ch03={facts.get('ch03',{}).get('commit')} "
          f"flash={facts.get('flash',{}).get('commit')} "
          f"quants={facts.get('quants',{}).get('commit')}")


if __name__ == "__main__":
    main()