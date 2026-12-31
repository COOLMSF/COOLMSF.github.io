#!/usr/bin/env python3
"""扫描本地固定源码快照，生成课程的结构性事实 data/facts.json。

数据来源（均在 ~/git 下，另有课程自带 labs/）：
  - glibc-2.35 / glibc-2.31：malloc/malloc.c、栈保护相关文件
  - how2heap：README 技术表 + 所选实验文件
  - labs/build/*.s：由 clang 交叉编译生成的真实 x86-64 Linux 汇编

原则：本脚本只做「解析 → 记录行号/字段/偏移/常量」，不写讲解结论。
讲解结论在 tools/content.py，由 tools/build_data.py 装配并逐条校验原行。
"""
from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent
GIT = Path.home() / "git"
OUT = COURSE / "data" / "facts.json"

ROOTS = {
    "glibc-2.35": GIT / "glibc-2.35",
    "glibc-2.31": GIT / "glibc-2.31",
    "how2heap": GIT / "how2heap",
    "course": COURSE,
}

# 需要从 malloc.c 抽取的宏（实际值按 x86-64、默认配置计算）
CONST_NAMES_35 = [
    "DEFAULT_MXFAST", "MAX_FAST_SIZE", "DEFAULT_TRIM_THRESHOLD", "DEFAULT_TOP_PAD",
    "DEFAULT_MMAP_THRESHOLD_MIN", "DEFAULT_MMAP_THRESHOLD", "DEFAULT_MMAP_MAX",
    "FASTBIN_CONSOLIDATION_THRESHOLD", "TCACHE_MAX_BINS", "TCACHE_FILL_COUNT",
    "MAX_TCACHE_COUNT", "CHUNK_HDR_SZ", "MINSIZE", "MIN_CHUNK_SIZE", "NBINS",
    "NSMALLBINS", "NFASTBINS", "SMALLBIN_WIDTH", "MIN_LARGE_SIZE", "BINMAPSIZE",
]
CONST_NAMES_31 = [c for c in CONST_NAMES_35 if c != "MAX_TCACHE_COUNT"]

# 已知值（由源码表达式在 x86-64 LP64、默认配置下计算）
CONST_VALUES = {
    "SIZE_SZ": 8,
    "MALLOC_ALIGNMENT": 16,
    "DEFAULT_MXFAST": 128,
    "MAX_FAST_SIZE": 160,
    "DEFAULT_TRIM_THRESHOLD": 128 * 1024,
    "DEFAULT_TOP_PAD": 0,
    "DEFAULT_MMAP_THRESHOLD_MIN": 128 * 1024,
    "DEFAULT_MMAP_THRESHOLD": 128 * 1024,
    "DEFAULT_MMAP_THRESHOLD_MAX": 4 * 1024 * 1024 * 8,
    "DEFAULT_MMAP_MAX": 65536,
    "FASTBIN_CONSOLIDATION_THRESHOLD": 65536,
    "TCACHE_MAX_BINS": 64,
    "TCACHE_FILL_COUNT": 7,
    "MAX_TCACHE_COUNT": 65535,
    "CHUNK_HDR_SZ": 16,
    "MINSIZE": 32,
    "MIN_CHUNK_SIZE": 32,
    "NBINS": 128,
    "NSMALLBINS": 64,
    "NFASTBINS": 10,
    "SMALLBIN_WIDTH": 16,
    "MIN_LARGE_SIZE": 1024,
    "BINMAPSIZE": 4,
}

STRUCTS = [
    ("glibc-2.35", "malloc/malloc.c", "malloc_chunk"),
    ("glibc-2.35", "malloc/malloc.c", "malloc_state"),
    ("glibc-2.35", "malloc/malloc.c", "malloc_par"),
    ("glibc-2.35", "malloc/malloc.c", "tcache_entry"),
    ("glibc-2.35", "malloc/malloc.c", "tcache_perthread_struct"),
    ("glibc-2.31", "malloc/malloc.c", "malloc_chunk"),
    ("glibc-2.31", "malloc/malloc.c", "malloc_state"),
    ("glibc-2.31", "malloc/malloc.c", "malloc_par"),
    ("glibc-2.31", "malloc/malloc.c", "tcache_entry"),
    ("glibc-2.31", "malloc/malloc.c", "tcache_perthread_struct"),
]

# 用于目录页跳转的函数锚点：(repo, path, 正则)
FUNC_ANCHORS = {
    "glibc-2.35": [
        ("malloc/malloc.c", r"^__libc_malloc \(size_t bytes\)"),
        ("malloc/malloc.c", r"^__libc_free \(void \*mem\)"),
        ("malloc/malloc.c", r"^_int_malloc \(mstate av, size_t bytes\)"),
        ("malloc/malloc.c", r"^_int_free \(mstate av, mchunkptr p, int have_lock\)"),
        ("malloc/malloc.c", r"^unlink_chunk \(mstate av, mchunkptr p\)"),
        ("malloc/malloc.c", r"^sysmalloc \(INTERNAL_SIZE_T nb, mstate av\)"),
        ("malloc/malloc.c", r"malloc_consolidate\s*\(mstate av\)"),
        ("malloc/malloc.c", r"^tcache_put \(mchunkptr chunk, size_t tc_idx\)"),
        ("malloc/malloc.c", r"^tcache_get \(size_t tc_idx\)"),
        ("malloc/malloc.c", r"^tcache_init\(void\)"),
    ],
    "glibc-2.31": [
        ("malloc/malloc.c", r"^__libc_malloc \(size_t bytes\)"),
        ("malloc/malloc.c", r"^__libc_free \(void \*mem\)"),
        ("malloc/malloc.c", r"^_int_malloc \(mstate av, size_t bytes\)"),
        ("malloc/malloc.c", r"^_int_free \(mstate av, mchunkptr p, int have_lock\)"),
        ("malloc/malloc.c", r"^unlink_chunk \(mstate av, mchunkptr p\)"),
        ("malloc/malloc.c", r"^sysmalloc \(INTERNAL_SIZE_T nb, mstate av\)"),
        ("malloc/malloc.c", r"^tcache_put \(mchunkptr chunk, size_t tc_idx\)"),
        ("malloc/malloc.c", r"^tcache_get \(size_t tc_idx\)"),
        ("malloc/malloc.c", r"^tcache_init\(void\)"),
    ],
}

# 课程重点讲解的 how2heap 实验（路径相对仓库根）
H2H_FILES = [
    "first_fit.c",
    "glibc_2.23/house_of_force.c",
    "glibc_2.23/unsorted_bin_attack.c",
    "glibc_2.31/fastbin_dup.c",
    "glibc_2.31/fastbin_dup_into_stack.c",
    "glibc_2.31/tcache_poisoning.c",
    "glibc_2.31/tcache_house_of_spirit.c",
    "glibc_2.31/house_of_botcake.c",
    "glibc_2.31/unsafe_unlink.c",
    "glibc_2.31/house_of_einherjar.c",
    "glibc_2.31/overlapping_chunks.c",
    "glibc_2.31/large_bin_attack.c",
    "glibc_2.31/tcache_stashing_unlink_attack.c",
    "glibc_2.31/fastbin_reverse_into_tcache.c",
    "glibc_2.35/tcache_poisoning.c",
    "glibc_2.35/decrypt_safe_linking.c",
    "glibc_2.35/house_of_water.c",
]


def rel_lines(rel: str) -> list[str]:
    repo, _, rest = rel.partition("/")
    path = ROOTS[repo] / rest
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", " ", text)
    return text.strip()


def line_offset(lines: list[str], index0: int) -> int:
    """把 0 基下标换成 1 基行号。"""
    return index0 + 1


def parse_struct(rel: str, name: str) -> dict:
    lines = rel_lines(rel)
    start = None
    for i, line in enumerate(lines):
        if re.match(rf"^\s*(?:typedef\s+)?struct\s+{re.escape(name)}\s*(\{{)?\s*$", line) or \
           re.match(rf"^\s*struct\s+{re.escape(name)}\s*\{{", line):
            # 对 typedef struct tcache_entry 这种写法，下一个非空行应为 '{'
            j = i
            while j < len(lines) and j < i + 3:
                if "{" in lines[j]:
                    start = j
                    break
                j += 1
            if start is not None:
                break
    if start is None:
        raise RuntimeError(f"struct {name} not found in {rel}")
    depth = 0
    end = None
    for j in range(start, len(lines)):
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0 and "}" in lines[j]:
            end = j
            break
    if end is None:
        raise RuntimeError(f"struct {name} not closed in {rel}")

    fields = []
    cond_stack: list[str] = []
    buf = ""
    buf_line = start + 1
    in_block = False
    for idx in range(start + 1, end):
        raw = lines[idx]
        # 去掉块注释（可能跨行），得到这一行的纯代码部分
        code = ""
        rest = raw
        while rest:
            if in_block:
                if "*/" in rest:
                    rest = rest.split("*/", 1)[1]
                    in_block = False
                else:
                    rest = ""
            else:
                if "/*" in rest:
                    before, after = rest.split("/*", 1)
                    code += before
                    if "*/" in after:
                        rest = after.split("*/", 1)[1]
                    else:
                        in_block = True
                        rest = ""
                else:
                    code += rest
                    rest = ""
        s = code.strip()
        if s.startswith("#"):
            if re.match(r"#\s*if", s):
                cond_stack.append(s[1:].strip())
            elif re.match(r"#\s*else", s) and cond_stack:
                cond_stack[-1] = "else:" + s
            elif re.match(r"#\s*endif", s) and cond_stack:
                cond_stack.pop()
            continue
        if not s or s.startswith("//"):
            continue
        if not buf:
            buf_line = idx + 1
        buf += " " + s
        if ";" not in buf:
            continue
        stmt = buf.strip().rstrip(";").strip()
        buf = ""
        if not stmt:
            continue
        # 字段行注释（只取同一行里的 /* ... */）
        m_comment = re.search(r"/\*(.*?)\*/", raw)
        comment = m_comment.group(1).strip() if m_comment else ""
        cond = cond_stack[-1] if cond_stack else ""
        if stmt.startswith("__libc_lock_define"):
            fields.append({"name": "mutex", "type": "__libc_lock_define (, mutex)", "array": "",
                           "line": buf_line, "comment": comment, "cond": cond})
            continue
        m = re.match(r"^(?P<type>.*?)(?P<name>[A-Za-z_]\w*)\s*(?P<arr>\[[^\]]*\])?$", stmt)
        if not m:
            raise RuntimeError(f"cannot parse field {stmt!r} in {name}")
        ftype = m.group("type").strip()
        if not ftype:
            raise RuntimeError(f"empty type for {stmt!r}")
        fields.append({"name": m.group("name"), "type": ftype,
                       "array": (m.group("arr") or ""), "line": buf_line,
                       "comment": comment, "cond": cond})

    decl_line = start + 1
    if not re.search(rf"struct\s+{re.escape(name)}\b", lines[start]):
        if start > 0 and re.search(rf"struct\s+{re.escape(name)}\b", lines[start - 1]):
            decl_line = start
    result = {
        "repo": rel.split("/")[0],
        "path": "/".join(rel.split("/")[1:]),
        "name": name,
        "loc": f"{rel}:{decl_line}",
        "declLine": decl_line,
        "startLine": start + 1,
        "endLine": end + 1,
        "fields": fields,
    }
    return result


BASE_SIZES = {
    "INTERNAL_SIZE_T": 8, "size_t": 8, "uintptr_t": 8, "int": 4, "unsigned int": 4,
    "unsigned long": 8, "long": 8, "uint16_t": 2, "mfastbinptr": 8, "mchunkptr": 8,
    "mbinptr": 8, "char *": 8, "__libc_lock_define (, mutex)": 4,
}
ARRAY_COUNTS = {"TCACHE_MAX_BINS": 64, "NFASTBINS": 10, "BINMAPSIZE": 4,
                "NBINS * 2 - 2": 254}


def type_size(t: str) -> int:
    t = t.strip()
    if "*" in t:
        return 8
    if t in BASE_SIZES:
        return BASE_SIZES[t]
    raise KeyError(t)


def add_layout(st: dict) -> None:
    """按 x86-64 LP64 规则计算字段偏移；条件字段仍按其所在位置计算。"""
    off = 0
    max_align = 1
    for f in st["fields"]:
        size = type_size(f["type"])
        if f["array"]:
            inner = f["array"].strip("[]").strip()
            if inner.isdigit():
                count = int(inner)
            elif inner in ARRAY_COUNTS:
                count = ARRAY_COUNTS[inner]
            else:
                raise KeyError(inner)
            total = size * count
        else:
            total = size
        align = min(size, 8)
        max_align = max(max_align, align)
        off = (off + align - 1) // align * align
        f["offset"] = off
        f["size"] = total
        off += total
    st["size"] = (off + max_align - 1) // max_align * max_align
    st["layoutBasis"] = "x86-64 LP64：指针与 INTERNAL_SIZE_T 为 8 字节，int 4 字节，uint16_t 2 字节；按字段顺序对齐计算"


def parse_define(lines: list[str], name: str) -> dict | None:
    pat = re.compile(rf"^\s*#\s*define\s+{re.escape(name)}\b(.*)$")
    for i, line in enumerate(lines):
        m = pat.match(line)
        if not m:
            continue
        rest = m.group(1).rstrip()
        collected = [rest]
        j = i
        while collected[-1].rstrip().endswith("\\") and j + 1 < len(lines):
            j += 1
            collected.append(lines[j])
        raw = " ".join(x.rstrip("\\").strip() for x in collected).strip()
        return {"name": name, "raw": raw, "line": i + 1, "endLine": j + 1}
    return None


def scan_constants(repo: str) -> list[dict]:
    out = []
    names = CONST_NAMES_35 if repo == "glibc-2.35" else CONST_NAMES_31
    lines = rel_lines(f"{repo}/malloc/malloc.c")
    for name in names:
        d = parse_define(lines, name)
        if not d:
            if name == "DEFAULT_MMAP_THRESHOLD_MAX":
                # 64 位分支（#  define 形式）
                for i, line in enumerate(lines):
                    if "DEFAULT_MMAP_THRESHOLD_MAX" in line and "4 * 1024 * 1024 * sizeof(long)" in line:
                        d = {"name": name, "raw": line.split("DEFAULT_MMAP_THRESHOLD_MAX", 1)[1].strip(),
                             "line": i + 1, "endLine": i + 1}
                        break
            if not d:
                continue
        d.update({
            "repo": repo, "path": "malloc/malloc.c",
            "loc": f"{repo}/malloc/malloc.c:{d['line']}",
            "value": CONST_VALUES.get(name),
        })
        if name == "NFASTBINS":
            d["note"] = "宏依赖 fastbin_index/request2size；x86-64 默认展开为 10"
        if name == "MIN_CHUNK_SIZE":
            d["note"] = "offsetof(struct malloc_chunk, fd_nextsize) = 0x20"
        if name == "MINSIZE":
            d["note"] = "((MIN_CHUNK_SIZE + MALLOC_ALIGN_MASK) & ~MALLOC_ALIGN_MASK) = 0x20"
        if name == "DEFAULT_MMAP_THRESHOLD_MAX":
            d["note"] = "64 位分支：4 * 1024 * 1024 * sizeof(long) = 32 MiB"
        out.append(d)
    # 其余文件里的 SIZE_SZ / MALLOC_ALIGNMENT
    extra = [
        ("glibc-2.35", "sysdeps/generic/malloc-size.h", "SIZE_SZ"),
        ("glibc-2.35", "sysdeps/generic/malloc-alignment.h", "MALLOC_ALIGNMENT"),
        ("glibc-2.31", "malloc/malloc-internal.h", "SIZE_SZ"),
        ("glibc-2.31", "sysdeps/generic/malloc-alignment.h", "MALLOC_ALIGNMENT"),
    ]
    for rp, rel, name in extra:
        lines2 = rel_lines(f"{rp}/{rel}")
        d = parse_define(lines2, name)
        if not d:
            continue
        d.update({"repo": rp, "path": rel, "loc": f"{rp}/{rel}:{d['line']}",
                  "value": CONST_VALUES.get(name)})
        out.append(d)
    return out


def scan_functions() -> dict:
    out = {}
    for repo, specs in FUNC_ANCHORS.items():
        lines = rel_lines(f"{repo}/malloc/malloc.c")
        items = []
        for path, pattern in specs:
            found = None
            for i, line in enumerate(lines):
                if re.search(pattern, line):
                    found = i + 1
                    break
            if found is None:
                raise RuntimeError(f"function anchor not found: {repo} {pattern}")
            name = re.search(r"(\w+)\s*\(", lines[found - 1]).group(1)
            items.append({"name": name, "line": found,
                          "loc": f"{repo}/malloc/malloc.c:{found}",
                          "code": lines[found - 1].strip()})
        out[repo] = items
    return out


def parse_stack_asm(filename: str) -> dict:
    rel = f"labs/build/{filename}"
    path = COURSE / rel
    lines = path.read_text(encoding="utf-8").splitlines()

    def find(pattern: str, start: int = 0, end: int | None = None) -> int | None:
        end = end or len(lines)
        for i in range(start, end):
            if re.search(pattern, lines[i]):
                return i + 1
        return None

    funcs = {}
    for i, line in enumerate(lines):
        m = re.match(r"^([A-Za-z_.]\w*):\s*(#.*)?$", line)
        if m and not m.group(1).startswith(".L"):
            end = len(lines)
            for j in range(i + 1, len(lines)):
                if lines[j].startswith(".Lfunc_end"):
                    end = j
                    break
            funcs[m.group(1)] = (i + 1, end + 1)

    if "vuln" not in funcs:
        raise RuntimeError(f"vuln not found in {rel}")
    fs, fe = funcs["vuln"]
    block = "\n".join(lines[fs - 1:fe])
    m_buf = re.search(r"leaq\s+-(\d+)\(%rbp\), %rsi", block)
    if not m_buf:
        raise RuntimeError(f"buf leaq not found in {rel}")
    buf_off = int(m_buf.group(1))

    sub_line = find(r"subq\s+\$\d+, %rsp", fs - 1, fe)
    sub_size = int(re.search(r"subq\s+\$(\d+), %rsp", lines[sub_line - 1]).group(1))

    # buf leaq 的精确行号
    buf_line = None
    for i in range(fs - 1, fe):
        if re.search(r"leaq\s+-%d\(%%rbp\), %%rsi" % buf_off, lines[i]):
            buf_line = i + 1
            break

    canary = {"present": False}
    l_fs = find(r"%fs:(40|0x28)", fs - 1, fe)
    if l_fs:
        c_off = None
        store_line = None
        for i in range(l_fs, min(l_fs + 2, fe)):
            m = re.search(r"movq\s+%rax, -(\d+)\(%rbp\)", lines[i])
            if m:
                c_off = int(m.group(1))
                store_line = i + 1
                break
        canary = {
            "present": True,
            "tcbOffset": 0x28,
            "rbpOffset": c_off,
            "bufToCanary": buf_off - c_off,
            "loadLine": l_fs,
            "storeLine": store_line,
            "compareLine": find(r"cmpq\s+%rcx, %rax", fs - 1, fe),
            "jneLine": find(r"jne\s+\.L", fs - 1, fe),
            "failCallLine": find(r"callq\s+__stack_chk_fail@PLT", fs - 1, fe),
            "epilogueReloadLine": find(r"movq\s+%fs:(40|0x28), %rax", l_fs, fe),
            "epilogueCompareLine": find(r"movq\s+-%d\(%%rbp\), %%rcx" % c_off, l_fs, fe),
        }
        # 确认 epilogue 的 reload 行是 l_fs 之后的那一次
        if canary["epilogueReloadLine"] == l_fs:
            canary["epilogueReloadLine"] = find(r"movq\s+%fs:(40|0x28), %rax", l_fs, fe)

    read_call = find(r"callq\s+read\b", fs - 1, fe)
    printf_call = find(r"callq\s+printf\b", fs - 1, fe)
    ret_line = find(r"^\s*retq\s*$", fs - 1, fe)
    leave_line = find(r"popq\s+%rbp", fs - 1, fe)

    layout = {
        "bufAtRbpMinus": buf_off,
        "savedRbpFromBuf": buf_off,
        "retFromBuf": buf_off + 8,
        "frameSub": sub_size,
        "canary": canary,
        "retLine": ret_line,
        "readCallLine": read_call,
        "printfCallLine": printf_call,
        "prologue": {
            "pushRbpLine": find(r"pushq\s+%rbp", fs - 1, fe),
            "movRspRbpLine": find(r"movq\s+%rsp, %rbp", fs - 1, fe),
            "subLine": sub_line,
            "bufLeaqLine": buf_line,
        },
    }
    return {
        "repo": "course", "path": rel, "file": filename, "func": "vuln",
        "funcStart": fs, "funcEnd": fe,
        "functions": {k: {"start": v[0], "end": v[1]} for k, v in funcs.items()},
        "layout": layout,
        "lineCount": len(lines),
        "generatedBy": "tools/gen_labs_asm.py（clang --target=x86_64-unknown-linux-gnu -O0 -S）",
    }


def parse_h2h_readme() -> list[dict]:
    lines = rel_lines("how2heap/README.md")
    rows = []
    for i, line in enumerate(lines):
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] in ("File", "------") or set(cells[0]) <= {"-"}:
            continue
        m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", cells[0])
        if not m:
            continue
        rows.append({
            "name": m.group(1), "path": m.group(2), "line": i + 1,
            "desc": cells[2] if len(cells) > 2 else "",
            "versions": cells[3] if len(cells) > 3 else "",
            "challenge": cells[5] if len(cells) > 5 else "",
        })
    return rows


def h2h_file_fact(rel: str) -> dict:
    path = ROOTS["how2heap"] / rel
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    vuln_lines = [i + 1 for i, l in enumerate(lines) if "VULNERABILITY" in l]
    return {"path": rel, "lines": len(lines), "size": path.stat().st_size,
            "vulnLines": vuln_lines, "loc": f"how2heap/{rel}"}


def git_info(repo: str) -> dict:
    root = ROOTS[repo]
    if repo == "how2heap":
        commit = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"]).decode().strip()
        date = subprocess.check_output(["git", "-C", str(root), "log", "-1", "--format=%cI"]).decode().strip()
        return {"commit": commit, "date": date}
    return {}


def main() -> int:
    facts: dict = {"generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    facts["sources"] = {
        "glibc-2.35": {"url": "https://github.com/bminor/glibc", "ref": "glibc-2.35",
                       "kind": "tag tarball (codeload.github.com/bminor/glibc)", "date": "2022-02-03"},
        "glibc-2.31": {"url": "https://github.com/bminor/glibc", "ref": "glibc-2.31",
                       "kind": "tag tarball (codeload.github.com/bminor/glibc)", "date": "2020-02-01"},
        "how2heap": {"url": "https://github.com/shellphish/how2heap", **git_info("how2heap"),
                     "ref": "master snapshot"},
        "course": {"url": "https://coolmsf.github.io/course/pwn-overflow/", "ref": "本课程 labs/"},
    }

    # 1) 结构体
    structs = {}
    for repo, path, name in STRUCTS:
        st = parse_struct(f"{repo}/{path}", name)
        add_layout(st)
        structs[f"{repo}:{name}"] = st
    # 自检：已知布局锚点
    ms = structs["glibc-2.35:malloc_state"]
    top_off = next(f["offset"] for f in ms["fields"] if f["name"] == "top")
    bins_off = next(f["offset"] for f in ms["fields"] if f["name"] == "bins")
    assert top_off == 0x60, hex(top_off)
    assert bins_off == 0x70, hex(bins_off)
    mc = structs["glibc-2.35:malloc_chunk"]
    assert mc["size"] == 0x30
    tp = structs["glibc-2.35:tcache_perthread_struct"]
    assert tp["size"] == 0x280
    facts["structs"] = structs

    # 2) 常量
    facts["constants"] = scan_constants("glibc-2.35") + scan_constants("glibc-2.31")

    # 3) 函数定位
    facts["functions"] = scan_functions()

    # 4) 汇编解析
    facts["asm"] = {
        "noCanary": parse_stack_asm("stack_demo.s"),
        "canary": parse_stack_asm("stack_demo_canary.s"),
    }

    # 5) how2heap
    facts["how2heap"] = {
        "commit": git_info("how2heap")["commit"],
        "readme": parse_h2h_readme(),
        "files": [h2h_file_fact(p) for p in H2H_FILES],
    }

    # 6) 版本差异的文本化检查（存在性）
    m35 = (ROOTS["glibc-2.35"] / "malloc/malloc.c").read_text(encoding="utf-8", errors="replace")
    m31 = (ROOTS["glibc-2.31"] / "malloc/malloc.c").read_text(encoding="utf-8", errors="replace")
    facts["diffChecks"] = {
        "protect_ptr_in_2_35": "PROTECT_PTR" in m35,
        "protect_ptr_in_2_31": "PROTECT_PTR" in m31,
        "free_hook_calls_in_2_35": m35.count("__free_hook"),
        "free_hook_refs_in_2_31": m31.count("__free_hook"),
        "tcache_key_is_uintptr_2_35": "uintptr_t tcache_key" in m35,
        "tcache_key_is_tcache_ptr_2_31": "struct tcache_perthread_struct *key" in m31,
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(facts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
    print("structs:", len(structs), "constants:", len(facts["constants"]),
          "functions:", sum(len(v) for v in facts["functions"].values()),
          "h2h files:", len(facts["how2heap"]["files"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
