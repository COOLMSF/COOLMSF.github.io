#!/usr/bin/env python3
"""扫描 NCCL 源码：参数（NCCL_PARAM / DEFINE_NCCL_PARAM）、文件行数、关键锚点。
输出 data/params.raw.json 与 data/scan.json。不手抄任何字段/默认值。"""
import json, os, re, sys

ROOT = os.environ.get("NCCL_ROOT", os.path.expanduser("~/git/nccl"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

SRC_EXT = (".cc", ".h", ".cu", ".cuh", ".c")

def iter_src():
    for base, dirs, files in os.walk(os.path.join(ROOT, "src")):
        dirs[:] = [d for d in dirs if d not in (".git",)]
        for f in sorted(files):
            if f.endswith(SRC_EXT):
                yield os.path.join(base, f)

def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")

def split_args(s):
    """split top-level comma args respecting parens/quotes"""
    out, depth, cur, q = [], 0, [], None
    for ch in s:
        if q:
            cur.append(ch)
            if ch == q and (len(cur) < 2 or cur[-2] != "\\"):
                q = None
            continue
        if ch in "\"'":
            q = ch; cur.append(ch); continue
        if ch in "([{":
            depth += 1; cur.append(ch); continue
        if ch in ")]}":
            depth -= 1; cur.append(ch); continue
        if ch == "," and depth == 0:
            out.append("".join(cur).strip()); cur = []; continue
        cur.append(ch)
    if "".join(cur).strip():
        out.append("".join(cur).strip())
    return out

def scan_params():
    params = []
    for p in iter_src():
        try:
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        lines = text.split("\n")
        # NCCL_PARAM(name, "ENV", default)
        for m in re.finditer(r"\bNCCL_PARAM\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*,", text):
            start = m.start()
            line = text.count("\n", 0, start) + 1
            # find matching close paren
            i = m.end(); depth = 1; q = None
            while i < len(text) and depth:
                c = text[i]
                if q:
                    if c == q and text[i-1] != "\\": q = None
                elif c in "\"'": q = c
                elif c == "(": depth += 1
                elif c == ")": depth -= 1
                i += 1
            inner = text[m.end(): i-1]
            args = split_args(inner)
            if len(args) < 2: continue
            env_lit, default = args[0].strip(), ",".join(args[1:]).strip()
            env = env_lit.strip('"')
            if not env.startswith("NCCL_"):
                env = "NCCL_" + env
            params.append({
                "key": env, "accessor": "ncclParam" + m.group(1) + "()",
                "kind": "NCCL_PARAM", "type": "", "flags": [], "desc": "",
                "default": default, "file": rel(p), "line": line,
            })
        # DEFINE_NCCL_PARAM(var, type, KEY, default, flags, parser, desc)
        for m in re.finditer(r"\bDEFINE_NCCL_PARAM\s*\(", text):
            start = m.start(); line = text.count("\n", 0, start) + 1
            i = m.end(); depth = 1; q = None
            while i < len(text) and depth:
                c = text[i]
                if q:
                    if c == q and text[i-1] != "\\": q = None
                elif c in "\"'": q = c
                elif c == "(": depth += 1
                elif c == ")": depth -= 1
                i += 1
            inner = text[m.end(): i-1]
            args = split_args(inner)
            if len(args) < 7: continue
            var, typ, key, default, flags, parser, desc = args[:7]
            key = key.strip()
            if not key.startswith("NCCL_"): continue
            flag_list = re.findall(r"NCCL_PARAM_FLAG_([A-Z_]+)", flags)
            params.append({
                "key": key, "accessor": var + "()", "kind": "DEFINE_NCCL_PARAM",
                "type": typ.strip(), "flags": flag_list,
                "desc": " ".join(desc.strip().strip('"').split()) if desc.strip().startswith('"') else desc,
                "default": " ".join(default.split()), "file": rel(p), "line": line,
            })
    # dedupe by key (same key may be referenced but definition unique); keep first
    seen, uniq = set(), []
    for x in params:
        if x["key"] in ("NCCL_env",):
            continue
        if x["key"] in seen:
            x["dup"] = True
        else:
            seen.add(x["key"]); uniq.append(x)
    return uniq, params

def scan_env_docs():
    p = os.path.join(ROOT, "docs/userguide/source/env.rst")
    docs = {}
    if not os.path.exists(p): return docs
    lines = open(p, encoding="utf-8", errors="replace").read().split("\n")
    i = 0
    while i < len(lines):
        l = lines[i].strip()
        nxt = lines[i+1].strip() if i + 1 < len(lines) else ""
        if re.fullmatch(r"NCCL_[A-Z0-9_]+", l) and nxt and set(nxt) <= set("-") and len(nxt) >= 5:
            name = l; start = i + 2; j = start
            buf = []
            while j < len(lines):
                s = lines[j]
                if j + 1 < len(lines) and re.fullmatch(r"NCCL_[A-Z0-9_]+", s.strip()) and set(lines[j+1].strip() or "x") <= set("-") and len(lines[j+1].strip()) >= 5:
                    break
                if j + 1 < len(lines) and re.fullmatch(r"[=\-^~\"'`#*+]{3,}", lines[j+1].strip()) and s.strip() and len(s.strip()) < 60 and not s.strip().startswith(("..","``",":")) and j > start and lines[j-1].strip()=="" :
                    # next section level heading
                    break
                buf.append(s); j += 1
            text = "\n".join(buf).strip()
            # first paragraph as summary
            para = []
            for s in buf:
                t = s.strip()
                if not t:
                    if para: break
                    continue
                if t.startswith(("..", ":")): continue
                if re.match(r"^\(since [^)]+\)$", t): continue
                para.append(t)
            docs[name] = {"doc_line": i + 1, "doc_summary": " ".join(para)[:420], "doc_len": len(text)}
            i = j
        else:
            i += 1
    return docs

def scan_env_refs():
    """Every NCCL_* string literal in src, with first few file:line locations."""
    refs = {}
    for p in iter_src():
        try:
            text = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for m in re.finditer(r'"(NCCL_[A-Z0-9_]+)"', text):
            key = m.group(1)
            line = text.count("\n", 0, m.start()) + 1
            lst = refs.setdefault(key, [])
            if len(lst) < 4:
                lst.append(f"{rel(p)}:{line}")
    return refs

def main():
    params, allp = scan_params()
    docs = scan_env_docs()
    # attach doc
    for x in params:
        d = docs.get(x["key"])
        x["documented"] = bool(d)
        if d: x["doc_line"] = d["doc_line"]; x["doc_summary"] = d["doc_summary"]
    ndoc_only = [k for k in docs if k not in {x["key"] for x in params}]

    files = {}
    for p in iter_src():
        r = rel(p)
        try:
            n = sum(1 for _ in open(p, "rb"))
        except OSError:
            continue
        files[r] = n
    scan = {
        "repo": ROOT, "version": "2.32.7",
        "src_files": len(files), "src_lines": sum(files.values()),
        "params_total": len(params),
        "params_macro": sum(1 for x in params if x["kind"] == "NCCL_PARAM"),
        "params_define": sum(1 for x in params if x["kind"] == "DEFINE_NCCL_PARAM"),
        "params_documented": sum(1 for x in params if x["documented"]),
        "docs_env_headings": len(docs),
        "docs_only": ndoc_only,
        "files": files,
    }
    env_refs = scan_env_refs()
    os.makedirs(OUT, exist_ok=True)
    json.dump(docs, open(os.path.join(OUT, "env_docs.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(env_refs, open(os.path.join(OUT, "env_refs.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(params, open(os.path.join(OUT, "params.raw.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(scan, open(os.path.join(OUT, "scan.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in scan.items() if k not in ("files",)}, ensure_ascii=False, indent=1))
    print("sample:", json.dumps(params[:3], ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
