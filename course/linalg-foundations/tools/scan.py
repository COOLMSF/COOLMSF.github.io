#!/usr/bin/env python3
"""
大模型线代课 · 地基四课 结构性事实扫描器（四课共用）
所有行号 / 默认值 / 字段表 / 数值例都从这里生成，禁止手抄。
用法: python3 scan.py <linalg-foundations|linalg-solve|linalg-eigen|linalg-jacobian>

基线:
  ~/git/ggml      master 4b32604 (v1.2.0)
  ~/git/micrograd master 7bc720e
"""
import ast
import json
import os
import re
import subprocess
import sys

HOME = os.path.expanduser("~")
REPOS = {
    "ggml": f"{HOME}/git/ggml",
    "micrograd": f"{HOME}/git/micrograd",
}


def git_info(repo):
    return subprocess.check_output(
        ["git", "-C", repo, "log", "-1", "--format=%h|%ad", "--date=short"], text=True
    ).strip().split("|")


def read_lines(repo, path):
    with open(os.path.join(REPOS[repo], path), encoding="utf-8") as f:
        return f.read().splitlines()


def anchors_from_spec(repo, path, spec):
    """spec: {key: (pattern, occurrence?, regex?)} → {key: {line, text}}"""
    lines = read_lines(repo, path)
    out = {}
    for key, sp in spec.items():
        pat, occ = sp[0], sp[1] if len(sp) > 1 else 1
        rx = sp[2] if len(sp) > 2 else False
        hits = [i for i, l in enumerate(lines, 1)
                if (re.search(pat, l) if rx else pat in l)]
        if len(hits) < occ:
            raise ValueError(f"anchor not found: {repo}/{path} :: {pat!r} occ{occ}")
        ln = hits[occ - 1]
        out[key] = {"line": ln, "text": lines[ln - 1].strip()}
    return out


def nb_anchors(repo, path, cell, spec):
    """notebook 锚点：cell 序号(0-based) + cell 内行号(1-based)"""
    nb = json.load(open(os.path.join(REPOS[repo], path), encoding="utf-8"))
    src = nb["cells"][cell]["source"]
    out = {}
    for key, sp in spec.items():
        pat, occ = sp[0], sp[1] if len(sp) > 1 else 1
        hits = [i for i, l in enumerate(src, 1) if pat in l]
        if len(hits) < occ:
            raise ValueError(f"nb anchor not found: {path} cell{cell} :: {pat!r}")
        out[key] = {"cell": cell, "line": hits[occ - 1], "text": src[hits[occ - 1] - 1].strip()}
    return out


# ---------------------------------------------------------------- ggml 公共
GGML_H = "include/ggml.h"
GGML_C = "src/ggml.c"
OPS = "src/ggml-cpu/ops.cpp"
CPU = "src/ggml-cpu/ggml-cpu.c"
VEC = "src/ggml-cpu/vec.cpp"
VECH = "src/ggml-cpu/vec.h"
IMPL = "src/ggml-impl.h"
CPUI = "src/ggml-cpu/ggml-cpu-impl.h"
BLAS = "src/ggml-blas/ggml-blas.cpp"
OPT = "src/ggml-opt.cpp"
OPT_H = "include/ggml-opt.h"
TEST = "tests/test-backend-ops.cpp"
SIMPLE = "examples/simple/simple-ctx.cpp"
MN_C = "examples/mnist/mnist-common.cpp"
MN_H = "examples/mnist/mnist-common.h"
MN_T = "examples/mnist/mnist-train.cpp"


def scan_ggml_common():
    """四课都要用的 ggml 基础锚点 + 宏 + 常量"""
    r = "ggml"
    a = {}
    a[GGML_H] = anchors_from_spec(r, GGML_H, {
        "max_dims":      ("#define GGML_MAX_DIMS",),
        "max_src":       ("#define GGML_MAX_SRC",),
        "max_op_params": ("#define GGML_MAX_OP_PARAMS",),
        "max_name":      ("#   define GGML_MAX_NAME",),
        "graph_size":    ("#define GGML_DEFAULT_GRAPH_SIZE",),
        "n_threads":     ("#define GGML_DEFAULT_N_THREADS",),
        "mem_align16":   ("#define GGML_MEM_ALIGN 16",),
        "tensor_struct": ("struct ggml_tensor {",),
        "ne_field":      ("int64_t ne[GGML_MAX_DIMS];",),
        "nb_field":      ("size_t  nb[GGML_MAX_DIMS];",),
        "nb_comment1":   ("// nb[0] = ggml_type_size(type)",),
        "nb_comment2":   ("// nb[1] = nb[0]   * (ne[0] / ggml_blck_size(type)) + padding",),
        "nb_comment3":   ("// nb[i] = nb[i-1] * ne[i-1]",),
        "op_field":      ("enum ggml_op op;",),
        "src_field":     ("struct ggml_tensor * src[GGML_MAX_SRC];",),
        "view_src":      ("struct ggml_tensor * view_src;",),
        "view_offs":     ("size_t               view_offs;",),
        "data_field":    ("void * data;",),
        "name_field":    ("char name[GGML_MAX_NAME];",),
        "tensor_size":   ("static const size_t GGML_TENSOR_SIZE",),
        "init_params":   ("struct ggml_init_params {",),
        "is_contig_api": ("GGML_API bool ggml_is_contiguous  (",),
        "dup_api":       ("ggml_dup_tensor (struct ggml_context",),
        "mul_mat_api":   ("ggml_mul_mat(",),
        "cont_api":      ("ggml_cont(",),
        "view1d_api":    ("ggml_view_1d(",),
        "view2d_api":    ("ggml_view_2d(",),
        "solve_tri_api": ("ggml_solve_tri(",),
        "permute_api":   ("ggml_permute(",),
        "transpose_api": ("ggml_transpose(",),
        "acc_api":       ("ggml_acc(",),
        "add_api":       ("ggml_add(",),
        "mul_api":       ("ggml_mul(",),
        "sum_api":       ("ggml_sum(",),
        "sum_rows_api":  ("ggml_sum_rows(",),
        "repeat_api":    ("ggml_repeat(",),
        "relu_api":      ("ggml_relu(",),
        "scale_api":     ("ggml_scale(",),
        "get_rows_api":  ("ggml_get_rows(",),
        "reshape2d_api": ("ggml_reshape_2d(",),
        "tensor_overhead": ("ggml_tensor_overhead(void)",),
        "graph_overhead": ("ggml_graph_overhead(void)",),
        "new_graph_api": ("ggml_new_graph       (struct ggml_context",),
        "macro_locals1": ("#define GGML_TENSOR_LOCALS_1",),
        "macro_locals":  ("#define GGML_TENSOR_LOCALS(",),
        "macro_unary":   ("#define GGML_TENSOR_UNARY_OP_LOCALS",),
        "macro_binary":  ("#define GGML_TENSOR_BINARY_OP_LOCALS \\",),
    })
    a[GGML_C] = anchors_from_spec(r, GGML_C, {
        "ctx_struct":    ("struct ggml_context {",),
        "ctx_mem_size":  ("size_t mem_size;",),
        "ctx_no_alloc":  ("bool   no_alloc;",),
        "nbytes":        ("size_t ggml_nbytes(",),
        "blck_size":     ("int64_t ggml_blck_size(",),
        "type_size":     ("size_t ggml_type_size(",),
        "row_size":      ("size_t ggml_row_size(",),
        "contig_m_n":    ("static bool ggml_is_contiguous_m_n(",),
        "is_contig":     ("bool ggml_is_contiguous(",),
        "is_contig0":    ("bool ggml_is_contiguous_0(",),
        "new_tensor_impl": ("static struct ggml_tensor * ggml_new_tensor_impl(",),
        "view_flatten":  ("if (view_src != NULL && view_src->view_src != NULL)",),
        "view_data":     ("void * data = view_src != NULL ? view_src->data : NULL;",),
        "nb_default":    ("result->nb[0] = ggml_type_size(type);",),
        "nb1_calc":      ("result->nb[1] = result->nb[0]*(result->ne[0]/ggml_blck_size(type));",),
        "view_bounds":   ("GGML_ASSERT(view_src == NULL || view_size == 0 || view_size + view_offs <= ggml_nbytes(view_src));",),
        "dup_tensor":    ("struct ggml_tensor * ggml_dup_tensor(",),
        "view_tensor":   ("struct ggml_tensor * ggml_view_tensor(",),
        "acc_fn":        ("struct ggml_tensor * ggml_acc(",),
        "acc_inplace":   ("struct ggml_tensor * ggml_acc_inplace(",),
        "can_mul_mat":   ("static inline bool ggml_can_mul_mat(",),
        "mul_mat_dim":   ("(t0->ne[0]           == t1->ne[0])",),
        "mul_mat_bcast": ("(t1->ne[2]%t0->ne[2] == 0)",),
        "mul_mat_fn":    ("struct ggml_tensor * ggml_mul_mat(",),
        "mul_mat_ext":   ("struct ggml_tensor * ggml_mul_mat_ext(",),
        "mul_mat_shape": ("const int64_t ne[4] = { a->ne[1], b->ne[1], b->ne[2], b->ne[3] };",),
        "mul_mat_notrans": ("GGML_ASSERT(!ggml_is_transposed(a));",),
        "cont_impl":     ("static struct ggml_tensor * ggml_cont_impl(",),
        "cont_dup":      ("struct ggml_tensor * result = ggml_dup_tensor(ctx, a);",),
        "cont_fn":       ("struct ggml_tensor * ggml_cont(",),
        "view_impl":     ("static struct ggml_tensor * ggml_view_impl(",),
        "view_assert_nb0": ("GGML_ASSERT(nb == NULL || a->nb[0] == ggml_type_size(a->type));",),
        "view1d":        ("struct ggml_tensor * ggml_view_1d(",),
        "view2d":        ("struct ggml_tensor * ggml_view_2d(",),
        "view2d_nb":     ("const size_t  nb[4] = { ggml_type_size(a->type), nb1, nb1*ne1, nb1*ne1 };",),
        "permute":       ("struct ggml_tensor * ggml_permute(",),
        "permute_view":  ("struct ggml_tensor * result = ggml_view_tensor(ctx, a);", 1),
        "permute_ne":    ("ne[axis0] = a->ne[0];",),
        "permute_nb":    ("nb[axis0] = a->nb[0];",),
        "transpose":     ("struct ggml_tensor * ggml_transpose(",),
        "transpose_ne":  ("result->ne[0] = a->ne[1];",),
        "transpose_nb":  ("result->nb[0] = a->nb[1];",),
        "solve_tri":     ("struct ggml_tensor * ggml_solve_tri(",),
        "tri_square":    ("GGML_ASSERT(a->ne[0] == a->ne[1]);",),
        "tri_variant":   ("GGML_ASSERT(lower && left && !uni);",),
        "tri_todo":      ("// TODO: support other variants",),
        "build_expand":  ("void ggml_build_forward_expand(",),
        "new_object":    ("static struct ggml_object * ggml_new_object(",),
        "obj_alloc":     ("struct ggml_object * const obj_new = ggml_new_object(ctx, GGML_OBJECT_TYPE_TENSOR,",),
        "data_after_hdr": ("/*.data         =*/ obj_alloc_size > 0 ? (void *)(result + 1) : data,",),
        "reshape2d":     ("struct ggml_tensor * ggml_reshape_2d(",),
        "reshape_contig": ("GGML_ASSERT(ggml_is_contiguous(a));", 3),
        "acc_impl":      ("static struct ggml_tensor * ggml_acc_impl(",),
        "opt_adamw_fn":  ("struct ggml_tensor * ggml_opt_step_adamw(",),
        "opt_sgd_fn":    ("struct ggml_tensor * ggml_opt_step_sgd(",),
        "adamw_ne7":     ("GGML_ASSERT(ggml_nelements(adamw_params) == 7);",),
        "sgd_ne2":       ("GGML_ASSERT(ggml_nelements(params) == 2);",),
        "param_flag":    ("GGML_ASSERT(a->flags & GGML_TENSOR_FLAG_PARAM);",),
    })
    a[CPU] = anchors_from_spec(r, CPU, {
        "mul_mat_fwd":   ("void ggml_compute_forward_mul_mat(",),
        "one_chunk":     ("static void ggml_compute_forward_mul_mat_one_chunk(",),
        "blck0":         ("const int64_t blck_0 = 16;",),
        "blck1":         ("const int64_t blck_1 = 16;",),
        "blck_comment":  ("// block-tiling attempt",),
        "false_share":   ("// attempt to reduce false-sharing",),
        "tmp32":         ("float tmp[32];",),
        "llamafile_if":  ("#if GGML_USE_LLAMAFILE",),
        "llamafile_call": ("if (!llamafile_sgemm(params,",),
        "tiled_try":     ("if (ggml_compute_forward_mul_mat_tiled(params, dst))",),
        "src1_convert":  ("if (src1->type != vec_dot_type)",),
        "graph_thread":  ("static thread_ret_t ggml_graph_compute_thread(",),
        "graph_plan":    ("struct ggml_cplan ggml_graph_plan(",),
        "graph_compute": ("enum ggml_status ggml_graph_compute(",),
        "compute_ctx":   ("enum ggml_status ggml_graph_compute_with_ctx(",),
        "n_tasks":       ("static int ggml_get_n_tasks(",),
        "vec_dot_f32_trait": (".vec_dot                  = (ggml_vec_dot_t) ggml_vec_dot_f32,",),
        "vec_dot_call":  ("vec_dot(ne00, &tmp[(ir0 - iir0) * num_rows_per_vec_dot]",),
    })
    a[VEC] = anchors_from_spec(r, VEC, {
        "vec_dot_f32":   ("void ggml_vec_dot_f32(",),
        "simd_if":       ("#if defined(GGML_SIMD)",),
        "sve_if":        ("#if defined(__ARM_FEATURE_SVE)",),
        "scalar_loop":   ("for (int i = 0; i < n; ++i)", 1),
        "scalar_fma":    ("sumf += (ggml_float)(x[i]*y[i]);",),
        "scalar_cmt":    ("// scalar",),
        "f32_vec_fma":   ("sum[j] = GGML_F32_VEC_FMA(sum[j], ax[j], ay[j]);",),
        "leftovers":     ("// leftovers",),
    })
    a["src/ggml-cpu/simd-mappings.h"] = anchors_from_spec(r, "src/ggml-cpu/simd-mappings.h", {
        "neon_if":       ("#elif defined(__ARM_NEON) && defined(__ARM_FEATURE_FMA) && defined(__ARM_FP16_FORMAT_IEEE)",),
        "simd_def":      ("#define GGML_SIMD", 2),
        "f32_step":      ("#define GGML_F32_STEP 16",),
        "f32_epr":       ("#define GGML_F32_EPR  4",),
        "f32x4_fma":     ("#define GGML_F32x4_FMA(a, b, c) vfmaq_f32(a, b, c)",),
        "vec_fma_alias": ("#define GGML_F32_VEC_FMA    GGML_F32x4_FMA",),
        "f32_arr":       ("#define GGML_F32_ARR (GGML_F32_STEP/GGML_F32_EPR)",),
    })
    a[VECH] = anchors_from_spec(r, VECH, {
        "vec_add":       ("inline static void ggml_vec_add_f32",),
        "vec_mad":       ("inline static void ggml_vec_mad_f32(",),
    })
    a[IMPL] = anchors_from_spec(r, IMPL, {
        "cgraph":        ("struct ggml_cgraph {",),
        "cg_nodes":      ("struct ggml_tensor ** nodes;",),
        "cg_grads":      ("struct ggml_tensor ** grads;",),
        "cg_grad_accs":  ("struct ggml_tensor ** grad_accs;",),
        "cg_leafs":      ("struct ggml_tensor ** leafs;",),
        "cg_size":       ("int size;",),
    })
    a[OPS] = anchors_from_spec(r, OPS, {
        "cont_fwd":      ("void ggml_compute_forward_cont(",),
        "cont_dup":      ("ggml_compute_forward_dup(params, dst);", 2),
        "dup_fwd":       ("void ggml_compute_forward_dup(",),
        "acc_fwd":       ("static void ggml_compute_forward_acc_f32(",),
        "acc_memcpy":    ("memcpy(", 1),
        "acc_barrier":   ("ggml_barrier(params->threadpool);", 1),
        "acc_vadd":      ("ggml_vec_add_f32(nc,",),
        "acc_vdsp":      ("vDSP_vadd(",),
        "acc_accel_if":  ("#ifdef GGML_USE_ACCELERATE", 1),
        "tri_fwd":       ("static void ggml_compute_forward_solve_tri_f32(",),
        "tri_fwd_disp":  ("void ggml_compute_forward_solve_tri(",),
        "tri_a_comment": ("// A (lower triangular)",),
        "tri_k":         ("const int64_t k = ne10;",),
        "tri_n":         ("const int64_t n = ne11;",),
        "tri_nr":        ("const int64_t nr = ne02 * ne03 * k;",),
        "tri_par_comment": ("// we're parallelizing on columns here",),
        "tri_row_loop":  ("for (int64_t i00 = 0; i00 < n; ++i00)",),
        "tri_inner":     ("for (int64_t t = 0; t < i00; ++t)",),
        "tri_sum":       ("sum += A_batch[i00 * n + t] * X_batch[t * k + i01];",),
        "tri_diag":      ("const float diag = A_batch[i00 * n + i00];",),
        "tri_zero_assert": ('assert(diag != 0.0f && "Zero diagonal in triangular matrix");',),
        "tri_subst":     ("X_batch[i00 * k + i01] = (B_batch[i00 * k + i01] - sum) / diag;",),
        "sgd_fwd":       ("static void ggml_compute_forward_opt_step_sgd_f32(",),
        "sgd_alpha":     ("const float   alpha            = sgd_params_ptr[0];",),
        "sgd_keep":      ("const float   keep             = 1.f - alpha * sgd_params_ptr[1];",),
        "sgd_update":    ("w[i00] = w[i00] * keep - alpha * g[i00];",),
        "sgd_f32_only":  ('GGML_ABORT("fatal error - sgd is F32 only");',),
        "adamw_fwd":     ("static void ggml_compute_forward_opt_step_adamw_f32(",),
        "adamw_alpha":   ("const float alpha  = adamw_params_ptr[0];",),
        "adamw_beta1":   ("const float beta1  = adamw_params_ptr[1];",),
        "adamw_beta2":   ("const float beta2  = adamw_params_ptr[2];",),
        "adamw_eps":     ("const float eps    = adamw_params_ptr[3];",),
        "adamw_wd":      ("const float wd     = adamw_params_ptr[4];",),
        "adamw_m":       ("m[i00] = m[i00]*beta1 +        g[i00]*(1.0f - beta1);",),
        "adamw_v":       ("v[i00] = v[i00]*beta2 + g[i00]*g[i00]*(1.0f - beta2);",),
        "adamw_update":  ("w[i00] = w[i00] * keep - alpha * mh / vh;",),
        "mul_mat_fwd_call": ("ggml_compute_forward_mul_mat(params, &dst);",),
    })
    a[BLAS] = anchors_from_spec(r, BLAS, {
        "ctx_nthreads":  ("int n_threads = GGML_DEFAULT_N_THREADS;",),
        "mul_mat":       ("static void ggml_backend_blas_mul_mat(",),
        "sgemm_call":    ("cblas_sgemm(CblasRowMajor, CblasNoTrans, CblasTrans,",),
        "sgemm_dims":    ("ne1, ne01, ne10,",),
        "supports_op":   ("static bool ggml_backend_blas_device_supports_op(",),
        "min_batch":     ("const int64_t min_batch = 32;",),
        "min_batch_todo": ("// TODO: find the optimal value",),
        "blas_comment":  ("// BLAS usually is only faster for large matrices",),
        "blas_cond":     ("(ne0 >= min_batch && ne1 >= min_batch && ne10 >= min_batch)",),
        "cpu_fallback":  ("// default back to CPU fast path",),
        "accel_if":      ("#if defined(GGML_BLAS_USE_ACCELERATE)",),
        "openblas_if":   ("#if defined(GGML_BLAS_USE_OPENBLAS)",),
        "openblas_set":  ("openblas_set_num_threads(ctx->n_threads);",),
        "graph_compute": ("static enum ggml_status ggml_backend_blas_graph_compute(",),
        "view_noop":     ("case GGML_OP_VIEW:",),
    })
    a[OPT] = anchors_from_spec(r, OPT, {
        "default_fn":    ("ggml_opt_optimizer_params ggml_opt_get_default_optimizer_params(",),
        "adamw_alpha":   ("result.adamw.alpha = 0.001f;",),
        "adamw_beta1":   ("result.adamw.beta1 = 0.9f;",),
        "adamw_beta2":   ("result.adamw.beta2 = 0.999f;",),
        "adamw_eps":     ("result.adamw.eps   = 1e-8f;",),
        "adamw_wd":      ("result.adamw.wd    = 0.0f;",),
        "sgd_alpha":     ("result.sgd.alpha   = 1e-3f;",),
        "sgd_wd":        ("result.sgd.wd      = 0.0f;",),
        "beta1h":        ("const float beta1h = 1.0f / (1.0f - powf(opt_pars.adamw.beta1, opt_ctx->iter));",),
        "beta2h":        ("const float beta2h = 1.0f / (1.0f - powf(opt_pars.adamw.beta2, opt_ctx->iter));",),
        "opt_fit":       ("void ggml_opt_fit(",),
        "opt_epoch":     ("void ggml_opt_epoch(",),
        "opt_period":    ("const int64_t opt_period       = nbatch_logical / nbatch_physical;",),
        "shuffle":       ("ggml_opt_dataset_shuffle(opt_ctx, dataset, -1);",),
        "graph_reset":   ("ggml_graph_reset(opt_ctx->gb_grad);",),
        "build_loss":    ("ggml_build_forward_expand(opt_ctx->gf, opt_ctx->loss);",),
    })
    a[TEST] = anchors_from_spec(r, TEST, {
        "tri_case":      ("struct test_solve_tri : public test_case {",),
        "tri_flops":     ("return n * (n + 1) * k * batch;",),
        "tri_flops_cmt": ("// n * (n + 1) / 2 non-zero elements of lhs, 2 flops each, for each col of rhs",),
        "tri_build":     ("ggml_tensor * out = ggml_solve_tri(ctx, a, b, true, true, false);",),
        "tril_init":     ("static void init_tensor_tril(",),
        "tril_diag_cmt": ("// note: avoid zeros in the diagonal",),
        "tril_call":     ("init_tensor_tril(t, 0.1, 1.0f);",),
        "tri_reg1":      ("test_cases.emplace_back(new test_solve_tri());",),
        "tri_reg2":      ("new test_solve_tri(GGML_TYPE_F32, { 11, 11, 1, 1 }, { 5, 11, 1, 1 })",),
        "tri_reg3":      ("new test_solve_tri(GGML_TYPE_F32, { 17, 17, 2, 4 }, { 9, 17, 2, 4 })",),
    })
    a[SIMPLE] = anchors_from_spec(r, SIMPLE, {
        "ctx_size":      ("ctx_size += rows_A * cols_A * ggml_type_size(GGML_TYPE_F32);",),
        "overhead":      ("ctx_size += 2 * ggml_tensor_overhead(),",),
        "no_alloc_note": ("/*.no_alloc   =*/ false,",),
        "new_a":         ("model.a = ggml_new_tensor_2d(model.ctx, GGML_TYPE_F32, cols_A, rows_A);",),
        "memcpy_a":      ("memcpy(model.a->data, a, ggml_nbytes(model.a));",),
        "new_graph":     ("struct ggml_cgraph  * gf = ggml_new_graph(model.ctx);",),
        "abT_comment":   ("// result = a*b^T",),
        "mul_mat":       ("struct ggml_tensor * result = ggml_mul_mat(model.ctx, model.a, model.b);",),
        "expand":        ("ggml_build_forward_expand(gf, result);",),
        "n_threads":     ("int n_threads = 1;",),
        "compute":       ("ggml_graph_compute_with_ctx(model.ctx, gf, n_threads);",),
        "rows_A":        ("const int rows_A = 4, cols_A = 2;",),
        "matrix_A":      ("float matrix_A[rows_A * cols_A] = {",),
        "matrix_B":      ("float matrix_B[rows_B * cols_B] = {",),
        "rows_B":        ("const int rows_B = 3, cols_B = 2;",),
        "expected":      ("// [ 60.00 55.00 50.00 110.00",),
    })
    a[MN_H] = anchors_from_spec(r, MN_H, {
        "hw":            ("#define MNIST_HW       28",),
        "ninput":        ("#define MNIST_NINPUT",),
        "nclasses":      ("#define MNIST_NCLASSES 10",),
        "nhidden":       ("#define MNIST_NHIDDEN  500",),
        "nbatch":        ("const int nbatch_logical;",),
    })
    a[MN_C] = anchors_from_spec(r, MN_C, {
        "fc1":           ("model.fc1_weight = ggml_new_tensor_2d(model.ctx_static, GGML_TYPE_F32, MNIST_NINPUT,  MNIST_NHIDDEN);",),
        "fc2":           ("model.fc2_weight = ggml_new_tensor_2d(model.ctx_static, GGML_TYPE_F32, MNIST_NHIDDEN, MNIST_NCLASSES);",),
        "init_std":      ("std::normal_distribution<float> nd{0.0f, 1e-2f};",),
        "fwd_fc1":       ("ggml_tensor * fc1 = ggml_relu(model.ctx_compute, ggml_add(model.ctx_compute,",),
        "fwd_mm1":       ("ggml_mul_mat(model.ctx_compute, model.fc1_weight, model.images),",),
        "fwd_mm2":       ("ggml_mul_mat(model.ctx_compute, model.fc2_weight, fc1),",),
        "train":         ("void mnist_model_train(",),
        "fit_call":      ("ggml_opt_fit(model.backend_sched, model.ctx_compute, model.images, model.logits, dataset,",),
        "adamw_use":     ("GGML_OPT_LOSS_TYPE_CROSS_ENTROPY, GGML_OPT_OPTIMIZER_TYPE_ADAMW,",),
        "eval":          ("ggml_opt_result_t mnist_model_eval(",),
    })
    a[MN_T] = anchors_from_spec(r, MN_T, {
        "epochs":        ("mnist_model_train(model, dataset, /*nepoch =*/ 30, /*val_split =*/ 0.05f);",),
    })
    a["CMakeLists.txt"] = anchors_from_spec(r, "CMakeLists.txt", {
        "apple_blas":    ("set(GGML_BLAS_DEFAULT ON)",),
        "apple_vendor":  ('set(GGML_BLAS_VENDOR_DEFAULT "Apple")',),
        "else_blas_off": ("set(GGML_BLAS_DEFAULT OFF)",),
        "blas_option":   ("option(GGML_BLAS ",),
        "llamafile_off": ("set(GGML_LLAMAFILE_DEFAULT OFF)",),
        "llamafile_opt": ("option(GGML_LLAMAFILE",),
    })
    a["src/ggml-cpu/CMakeLists.txt"] = anchors_from_spec(r, "src/ggml-cpu/CMakeLists.txt", {
        "llamafile_def": ("target_compile_definitions(${GGML_CPU_NAME} PRIVATE GGML_USE_LLAMAFILE)",),
        "llamafile_if":  ("if (GGML_LLAMAFILE)",),
    })
    return a


def scan_micrograd():
    r = "micrograd"
    a = {}
    # AST 解析 engine.py 与 nn.py：类/方法行号 + __init__ 成员
    for path in ("micrograd/engine.py", "micrograd/nn.py"):
        src = "\n".join(read_lines(r, path))
        tree = ast.parse(src)
        lines = src.splitlines()
        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                methods = [{"name": m.name, "line": m.lineno, "end": m.end_lineno}
                           for m in node.body if isinstance(m, ast.FunctionDef)]
                members = []
                for m in node.body:
                    if isinstance(m, ast.FunctionDef) and m.name == "__init__":
                        for stmt in ast.walk(m):
                            if isinstance(stmt, ast.Assign):
                                for t in stmt.targets:
                                    if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                                        members.append({
                                            "name": t.attr,
                                            "line": stmt.lineno,
                                            "expr": ast.get_source_segment(src, stmt).strip(),
                                        })
                classes.append({"name": node.name, "line": node.lineno,
                                "end": node.end_lineno, "methods": methods, "members": members})
        a[path] = {"classes": classes, "anchors": anchors_from_spec(r, path, MG_SPECS[path])}
    # demo.ipynb / trace_graph.ipynb 锚点
    a["demo.ipynb"] = {}
    a["demo.ipynb"].update(nb_anchors(r, "demo.ipynb", 4, {
        "make_moons": ("from sklearn.datasets import make_moons",),
        "data":       ("X, y = make_moons(n_samples=100, noise=0.1)",),
    }))
    a["demo.ipynb"].update(nb_anchors(r, "demo.ipynb", 5, {
        "mlp":        ("model = MLP(2, [16, 16, 1])",),
    }))
    a["demo.ipynb"].update(nb_anchors(r, "demo.ipynb", 6, {
        "loss_def":   ("def loss(batch_size=None):",),
        "inputs":     ("inputs = [list(map(Value, xrow)) for xrow in Xb]",),
        "scores":     ("scores = list(map(model, inputs))",),
        "hinge":      ("losses = [(1 + -yi*scorei).relu() for yi, scorei in zip(yb, scores)]",),
        "data_loss":  ("data_loss = sum(losses) * (1.0 / len(losses))",),
        "reg_alpha":  ("alpha = 1e-4",),
        "reg_loss":   ("reg_loss = alpha * sum((p*p for p in model.parameters()))",),
        "total_loss": ("total_loss = data_loss + reg_loss",),
    }))
    a["demo.ipynb"].update(nb_anchors(r, "demo.ipynb", 7, {
        "loop":       ("for k in range(100):",),
        "forward":    ("total_loss, acc = loss()",),
        "zero_grad":  ("model.zero_grad()",),
        "backward":   ("total_loss.backward()",),
        "lr":         ("learning_rate = 1.0 - 0.9*k/100",),
        "update":     ("p.data -= learning_rate * p.grad",),
    }))
    a["trace_graph.ipynb"] = nb_anchors(r, "trace_graph.ipynb", 2, {
        "trace":      ("def trace(root):",),
        "draw":       ("def draw_dot(root",),
    })
    return a


MG_SPECS = {
    "micrograd/engine.py": {
        "value_class":  ("class Value:",),
        "docstring":    ('""" stores a single scalar value and its gradient """',),
        "init":         ("def __init__(self, data, _children=(), _op=''):",),
        "grad_zero":    ("self.grad = 0",),
        "bw_noop":      ("self._backward = lambda: None",),
        "prev":         ("self._prev = set(_children)",),
        "op":           ("self._op = _op",),
        "add":          ("def __add__(self, other):",),
        "add_out":      ("out = Value(self.data + other.data, (self, other), '+')",),
        "add_bw_self":  ("self.grad += out.grad",),
        "add_bw_other": ("other.grad += out.grad",),
        "mul":          ("def __mul__(self, other):",),
        "mul_out":      ("out = Value(self.data * other.data, (self, other), '*')",),
        "mul_bw_self":  ("self.grad += other.data * out.grad",),
        "mul_bw_other": ("other.grad += self.data * out.grad",),
        "pow":          ("def __pow__(self, other):",),
        "pow_bw":       ("self.grad += (other * self.data**(other-1)) * out.grad",),
        "relu":         ("def relu(self):",),
        "relu_out":     ("out = Value(0 if self.data < 0 else self.data, (self,), 'ReLU')",),
        "relu_bw":      ("self.grad += (out.data > 0) * out.grad",),
        "backward":     ("def backward(self):",),
        "topo_cmt":     ("# topological order all of the children in the graph",),
        "build_topo":   ("def build_topo(v):",),
        "topo_append":  ("topo.append(v)",),
        "chain_cmt":    ("# go one variable at a time and apply the chain rule to get its gradient",),
        "seed":         ("self.grad = 1",),
        "reverse":      ("for v in reversed(topo):",),
        "call_bw":      ("v._backward()",),
        "neg":          ("def __neg__(self):",),
        "sub":          ("def __sub__(self, other):",),
        "sub_impl":     ("return self + (-other)",),
        "div":          ("def __truediv__(self, other):",),
        "div_impl":     ("return self * other**-1",),
    },
    "micrograd/nn.py": {
        "module":       ("class Module:",),
        "zero_grad":    ("def zero_grad(self):",),
        "zero_impl":    ("p.grad = 0",),
        "neuron":       ("class Neuron(Module):",),
        "w_init":       ("self.w = [Value(random.uniform(-1,1)) for _ in range(nin)]",),
        "b_init":       ("self.b = Value(0)",),
        "nonlin":       ("self.nonlin = nonlin",),
        "call":         ("def __call__(self, x):", 1),
        "act":          ("act = sum((wi*xi for wi,xi in zip(self.w, x)), self.b)",),
        "act_relu":     ("return act.relu() if self.nonlin else act",),
        "params":       ("return self.w + [self.b]",),
        "layer":        ("class Layer(Module):",),
        "neurons":      ("self.neurons = [Neuron(nin, **kwargs) for _ in range(nout)]",),
        "layer_call":   ("out = [n(x) for n in self.neurons]",),
        "mlp":          ("class MLP(Module):",),
        "sz":           ("sz = [nin] + nouts",),
        "layers":       ("self.layers = [Layer(sz[i], sz[i+1], nonlin=i!=len(nouts)-1) for i in range(len(nouts))]",),
        "mlp_call":     ("for layer in self.layers:",),
    },
}


# ---------------------------------------------------------------- 数值复算
def numeric_foundations():
    """第 0 课：simple-ctx 的 A·B^T、stride 布局、view 偏移。输入先从源码断言。"""
    lines = read_lines("ggml", SIMPLE)
    # 从源码解析 matrix_A / matrix_B（禁止手抄）
    def grab(start_pat, count):
        i0 = next(i for i, l in enumerate(lines) if start_pat in l)
        nums = []
        for l in lines[i0 + 1:]:
            nums += [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", l)]
            if len(nums) >= count:
                break
        assert len(nums) == count
        return nums[:count]
    A = grab("float matrix_A[rows_A * cols_A]", 8)   # 4x2 行主序
    B = grab("float matrix_B[rows_B * cols_B]", 6)   # 3x2 行主序
    A42 = [A[i*2:(i+1)*2] for i in range(4)]
    B32 = [B[i*2:(i+1)*2] for i in range(3)]
    # ggml 语义 result = a * b^T：ne={3,4}，C[i][j] = B[i]·A[j]
    C = [[sum(B32[i][k]*A42[j][k] for k in range(2)) for j in range(4)] for i in range(3)]
    # 源码注释里的期望值（前 4 个数）
    exp_line = next(l for l in lines if "// [ 60.00" in l)
    exp_first = [float(x) for x in re.findall(r"\d+\.\d+", exp_line)]
    assert [round(x, 2) for x in C[0]] == exp_first, (C[0], exp_first)
    # stride 演算：f32 4x2（ggml ne={2,4}）
    stride = {"nb0": 4, "nb1": 4*2, "nb2": 4*2*4, "nb3": 4*2*4}
    # view_2d 取 A 的第 1、2 行（offset=nb1*1=8 字节，ne0=2, ne1=2, nb1=8）
    view = {"offset_bytes": 8, "ne": [2, 2, 1, 1], "nb": [4, 8, 16, 16],
            "values": A[2:6]}
    # transpose 后 ne/nb 互换
    transpose = {"ne_before": [2, 4, 1, 1], "nb_before": [4, 8, 32, 32],
                 "ne_after": [4, 2, 1, 1], "nb_after": [8, 4, 32, 32]}
    # 行列式/面积例（2x2 教学矩阵，纯教学数值，非源码数据）
    M = [[2, 1], [1, 3]]
    det = M[0][0]*M[1][1] - M[0][1]*M[1][0]
    return {
        "A": A42, "B": B32, "C": C,
        "expected_first_row": exp_first,
        "stride_f32_2x4": stride, "view_example": view, "transpose_example": transpose,
        "det_example": {"M": M, "det": det, "area_scale": det},
    }


def numeric_solve():
    """解方程课：高斯消元 + 前代回代，纯 Python 复算；ggml solve_tri 输入同构。"""
    # 教学 3x3 系统（教学数值）：
    # 2x + y - z = 8; -3x - y + 2z = -11; -2x + y + 2z = -3  → x=2,y=3,z=-1
    A = [[2.0, 1.0, -1.0], [-3.0, -1.0, 2.0], [-2.0, 1.0, 2.0]]
    b = [8.0, -11.0, -3.0]
    import copy
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    steps = []
    n = 3
    for col in range(n):
        # 部分主元
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if piv != col:
            M[col], M[piv] = M[piv], M[col]
            steps.append({"kind": "swap", "rows": [col, piv], "matrix": copy.deepcopy(M)})
        for r in range(col+1, n):
            f = M[r][col]/M[col][col]
            for c in range(col, n+1):
                M[r][c] -= f*M[col][c]
            steps.append({"kind": "elim", "row": r, "pivot": col, "factor": f,
                          "matrix": copy.deepcopy(M)})
    x = [0.0]*n
    for i in range(n-1, -1, -1):
        s = sum(M[i][j]*x[j] for j in range(i+1, n))
        x[i] = (M[i][n]-s)/M[i][i]
    assert [round(v, 6) for v in x] == [2.0, 3.0, -1.0]
    # 下三角前代（与 ggml_compute_forward_solve_tri_f32 相同的公式）
    L = [[2.0, 0.0, 0.0], [1.0, 3.0, 0.0], [4.0, -1.0, 2.0]]
    rhs = [4.0, 11.0, 3.0]
    y = [0.0]*3
    tri_steps = []
    for i in range(3):
        s = sum(L[i][t]*y[t] for t in range(i))
        y[i] = (rhs[i]-s)/L[i][i]
        tri_steps.append({"i": i, "sum": s, "diag": L[i][i], "x": y[i]})
    # 验证 L·y == rhs
    assert all(abs(sum(L[i][j]*y[j] for j in range(3)) - rhs[i]) < 1e-9 for i in range(3))
    # 病态例：Hilbert 3x3 条件数（教学数值，用无穷范数）
    H = [[1/(i+j+1) for j in range(3)] for i in range(3)]
    def mat_inv3(m):
        det = (m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])
               - m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])
               + m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]))
        cof = [[ (m[1][1]*m[2][2]-m[1][2]*m[2][1]), -(m[1][0]*m[2][2]-m[1][2]*m[2][0]), (m[1][0]*m[2][1]-m[1][1]*m[2][0])],
               [-(m[0][1]*m[2][2]-m[0][2]*m[2][1]), (m[0][0]*m[2][2]-m[0][2]*m[2][0]), -(m[0][0]*m[2][1]-m[0][1]*m[2][0])],
               [ (m[0][1]*m[1][2]-m[0][2]*m[1][1]), -(m[0][0]*m[1][2]-m[0][2]*m[1][0]), (m[0][0]*m[1][1]-m[0][1]*m[1][0])]]
        return [[cof[j][i]/det for j in range(3)] for i in range(3)]
    Hinv = mat_inv3(H)
    def inf_norm(m):
        return max(sum(abs(v) for v in row) for row in m)
    cond = inf_norm(H)*inf_norm(Hinv)
    # flop 公式与 test-backend-ops 一致: n*(n+1)*k*batch
    flop = lambda n, k, batch: n*(n+1)*k*batch
    return {
        "system": {"A": A, "b": b, "x": x},
        "elim_steps": steps,
        "tri": {"L": L, "b": rhs, "x": y, "steps": tri_steps},
        "hilbert": {"H": H, "cond_inf": cond},
        "flops": {"formula": "n*(n+1)*k*batch",
                  "cases": [{"n": 10, "k": 3, "batch": 12, "flops": flop(10, 3, 12)},
                            {"n": 11, "k": 5, "batch": 1, "flops": flop(11, 5, 1)},
                            {"n": 17, "k": 9, "batch": 8, "flops": flop(17, 9, 8)}]},
        "gauss_flops_n3": sum((n-c)*(n-c+1)*2 for c in range(n-1)) ,
    }


def numeric_eigen():
    """特征值课：幂迭代 / PageRank / PCA，全部纯 Python 复算。"""
    import math
    # 教学矩阵 A=[[2,1],[1,2]]：特征值 3、1，特征向量 (1,1)/√2、(1,-1)/√2
    A = [[2.0, 1.0], [1.0, 2.0]]
    v = [1.0, 0.0]
    iters = []
    for it in range(8):
        w = [A[0][0]*v[0]+A[0][1]*v[1], A[1][0]*v[0]+A[1][1]*v[1]]
        norm = math.hypot(*w)
        rayleigh = (v[0]*w[0]+v[1]*w[1])/(v[0]*v[0]+v[1]*v[1])
        iters.append({"iter": it+1, "v": v[:], "Av": w, "norm": norm, "rayleigh": rayleigh})
        v = [x/norm for x in w]
    lam1 = iters[-1]["rayleigh"]
    assert abs(lam1-3.0) < 1e-4
    # PageRank：4 节点有向图（教学数值），d=0.85
    # 边：0→1,0→2, 1→2, 2→0, 3→2
    links = {0: [1, 2], 1: [2], 2: [0], 3: [2]}
    N = 4
    d = 0.85
    r = [1.0/N]*N
    pr_iters = []
    for it in range(30):
        nr = [(1-d)/N]*N
        for src, dsts in links.items():
            for dst in dsts:
                nr[dst] += d*r[src]/len(dsts)
        pr_iters.append({"iter": it+1, "r": nr[:]})
        r = nr
    assert abs(sum(r)-1.0) < 1e-9
    # PCA：6 个二维点（教学数值），协方差矩阵 2x2 特征分解（解析公式）
    pts = [[2.5, 2.4], [0.5, 0.7], [2.2, 2.9], [1.9, 2.2], [3.1, 3.0], [2.3, 2.7]]
    mx = sum(p[0] for p in pts)/len(pts)
    my = sum(p[1] for p in pts)/len(pts)
    X = [[p[0]-mx, p[1]-my] for p in pts]
    cov = [[sum(x[i]*x[j] for x in X)/(len(X)-1) for j in range(2)] for i in range(2)]
    tr = cov[0][0]+cov[1][1]
    det = cov[0][0]*cov[1][1]-cov[0][1]*cov[1][0]
    disc = math.sqrt(tr*tr/4-det)
    l1, l2 = tr/2+disc, tr/2-disc
    pc1 = [cov[0][1], l1-cov[0][0]] if abs(cov[0][1]) > 1e-12 else [1.0, 0.0]
    n1 = math.hypot(*pc1)
    pc1 = [x/n1 for x in pc1]
    proj = [x[0]*pc1[0]+x[1]*pc1[1] for x in X]
    var_ratio = l1/(l1+l2)
    return {
        "power": {"A": A, "iters": iters, "lambda1": lam1, "lambda2": 1.0,
                  "eigvec1": [1/math.sqrt(2)]*2},
        "pagerank": {"links": links, "d": d, "N": N, "iters": pr_iters, "final": r},
        "pca": {"pts": pts, "mean": [mx, my], "centered": X, "cov": cov,
                "lambda1": l1, "lambda2": l2, "pc1": pc1, "proj": proj,
                "var_ratio": var_ratio},
    }


def numeric_jacobian():
    """雅可比课：用 micrograd 真实源码跑一个算图，梯度由源码算，再手工雅可比对照。"""
    sys.path.insert(0, REPOS["micrograd"])
    from micrograd.engine import Value  # 真实源码，不是复制品
    # 与 karpathy README 同款例子: a=-2, b=3, d=a*b, e=a+b, f=d*e → f=-6
    a, b = Value(-2.0), Value(3.0)
    dd = a*b
    e = a+b
    f = dd*e
    f.backward()
    # 手工链式法则对照
    assert f.data == -6.0
    assert abs(a.grad - (-3.0)) < 1e-12   # df/da = b*e + d = 3*1 + (-6) = -3
    assert abs(b.grad - (-2.0)) < 1e-12   # df/db = a*e + d = -2*1 + (-6)... = -2? 验算见下
    # df/db = a*e + d*1 = (-2)(1) + (-6) = -8？重新算：f=(ab)(a+b)
    # df/da = b(a+b) + ab = b(2a+b) = 3(-4+3) = -3 ✓
    # df/db = a(a+b) + ab = a(a+2b) = -2(-2+6) = -8
    # 上面断言若失败会直接抛错——以源码算出的为准
    return {}


def numeric_jacobian_real():
    sys.path.insert(0, REPOS["micrograd"])
    from micrograd.engine import Value
    a, b = Value(-2.0), Value(3.0)
    dd = a*b
    e = a+b
    f = dd*e
    f.backward()
    manual_a = b.data*(2*a.data+b.data)   # b(2a+b)
    manual_b = a.data*(a.data+2*b.data)   # a(a+2b)
    assert f.data == -6.0
    assert abs(a.grad-manual_a) < 1e-12 and abs(b.grad-manual_b) < 1e-12
    # 神经元例：w=[2,-3], x=[1.5,-0.5], b=0.5 → act=2*1.5+(-3)(-0.5)+0.5=5 → relu=5
    w = [Value(2.0), Value(-3.0)]
    x = [Value(1.5), Value(-0.5)]
    bias = Value(0.5)
    act = sum((wi*xi for wi, xi in zip(w, x)), bias)
    out = act.relu()
    out.backward()
    # relu'(5)=1 → dw_i = x_i, db=1；雅可比 J_relu=[1]（正区间）
    assert out.data == 5.0
    assert abs(w[0].grad-1.5) < 1e-12 and abs(w[1].grad-(-0.5)) < 1e-12
    # 负区间例：act=-1 → relu=0，梯度全 0
    act2 = Value(-1.0)
    o2 = act2.relu()
    o2.backward()
    assert o2.data == 0.0 and act2.grad == 0.0
    # 分叉累加例：x 用两次 y=x*x → dy/dx=2x
    xv = Value(3.0)
    y = xv*xv
    y.backward()
    assert y.data == 9.0 and xv.grad == 6.0
    return {
        "readme_example": {
            "a": -2.0, "b": 3.0,
            "nodes": [
                {"name": "a", "data": a.data, "grad": a.grad},
                {"name": "b", "data": b.data, "grad": b.grad},
                {"name": "d=a*b", "data": dd.data, "grad": dd.grad},
                {"name": "e=a+b", "data": e.data, "grad": e.grad},
                {"name": "f=d*e", "data": f.data, "grad": f.grad},
            ],
            "manual_da": manual_a, "manual_db": manual_b,
            "jacobian_rows": {
                "d": {"da": b.data, "db": a.data},
                "e": {"da": 1.0, "db": 1.0},
                "f": {"dd": e.data, "de": dd.data},
            },
        },
        "neuron_example": {
            "w": [2.0, -3.0], "x": [1.5, -0.5], "b": 0.5,
            "act": act.data, "out": out.data,
            "grads": {"w0": w[0].grad, "w1": w[1].grad, "b": bias.grad,
                      "x0": x[0].grad, "x1": x[1].grad},
            "relu_jacobian_pos": 1.0,
        },
        "dead_relu": {"act": -1.0, "out": 0.0, "grad": 0.0, "relu_jacobian_neg": 0.0},
        "fork_example": {"x": 3.0, "y": 9.0, "grad": 6.0,
                         "note": "x 分叉进乘法两侧，梯度 3+3=6，对应 += 累加"},
    }


# ---------------------------------------------------------------- 主入口
def main():
    course = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    out = {"course": course,
           "repos": {k: dict(zip(("commit", "date"), git_info(v))) for k, v in REPOS.items()}}
    if course == "linalg-foundations":
        out["ggml"] = {"anchors": scan_ggml_common()}
        out["numeric"] = numeric_foundations()
    elif course == "linalg-solve":
        out["ggml"] = {"anchors": scan_ggml_common()}
        out["numeric"] = numeric_solve()
    elif course == "linalg-eigen":
        out["ggml"] = {"anchors": scan_ggml_common()}
        out["numeric"] = numeric_eigen()
    elif course == "linalg-jacobian":
        out["ggml"] = {"anchors": scan_ggml_common()}
        out["micrograd"] = scan_micrograd()
        out["numeric"] = numeric_jacobian_real()
    else:
        raise SystemExit(f"unknown course {course}")
    dst = os.path.join(here, "..", "data", "facts.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    # 统计
    na = sum(len(v) for v in out["ggml"]["anchors"].values())
    if "micrograd" in out:
        na += sum(len(v["anchors"]) for k, v in out["micrograd"].items() if isinstance(v, dict) and "anchors" in v)
        na += sum(len(v) for k, v in out["micrograd"].items() if isinstance(v, dict) and "cell" not in str(v)[:50] and k.endswith(".ipynb"))
    print(f"{course}: {na} anchors → {dst}")


if __name__ == "__main__":
    main()
