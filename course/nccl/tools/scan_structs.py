#!/usr/bin/env python3
"""从 NCCL 源码解析核心结构体字段表（名字/类型/行号）。输出 data/structs.raw.json"""
import json, os, re

ROOT = os.environ.get("NCCL_ROOT", os.path.expanduser("~/git/nccl"))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

TARGETS = [
    ("ncclComm", "src/include/comm.h"),
    ("ncclSharedResources", "src/include/comm.h"),
    ("ncclChannel", "src/include/comm.h"),
    ("ncclTaskColl", "src/include/comm.h"),
    ("ncclKernelPlan", "src/include/comm.h"),
    ("ncclProxyOp", "src/include/proxy.h"),
    ("ncclProxyState", "src/include/proxy.h"),
    ("ncclConnInfo", "src/include/device.h"),
    ("ncclRing", "src/include/device.h"),
    ("ncclTree", "src/include/device.h"),
    ("ncclPeerInfo", "src/include/transport.h"),
    ("ncclTuningResult_t", "src/include/tuning.h"),
]

def find_struct(lines, name):
    pat = re.compile(r"^\s*(?:typedef\s+)?struct\s+(?:alignas\([^)]*\)\s+)?%s\s*\{" % re.escape(name))
    for i, l in enumerate(lines):
        if pat.search(l):
            return i
    # also "struct X\n{" style
    for i, l in enumerate(lines):
        if re.match(r"^\s*struct\s+%s\s*$" % re.escape(name), l) and "{" in lines[i+1]:
            return i
    return -1

def parse_fields(lines, start):
    """start: 0-based line of 'struct X {'. returns (fields, end_line_1based)"""
    depth = 0
    began = False
    buf = []          # list of (text, line_no)
    fields = []
    i = start
    while i < len(lines):
        l = lines[i]
        # strip line comments for brace counting but keep original for parsing
        code = l.split("//")[0]
        if not began:
            # count from the '{' on the header line
            pos = code.find("{")
            if pos >= 0:
                began = True
                seg = code[pos+1:]
                depth = 1 + seg.count("{") - seg.count("}")
                if seg.strip():
                    buf.append((seg.strip(), i + 1))
            i += 1
            continue
        # inside struct
        stripped = code.strip()
        if stripped:
            buf.append((stripped, i + 1))
        depth += code.count("{") - code.count("}")
        # statement ends at ';' when back to depth 1 and no pending nested braces
        joined = " ".join(t for t, _ in buf)
        if depth == 1 and ";" in joined and stripped.endswith(";"):
            # split buffer into statements by ';'
            stmts = []
            cur, curline = [], None
            for t, ln in buf:
                parts = t.split(";")
                for k, p in enumerate(parts):
                    if p.strip():
                        if curline is None: curline = ln
                        cur.append(p.strip())
                    if k < len(parts) - 1:
                        stmts.append((" ".join(cur).strip(), curline))
                        cur, curline = [], None
            for s, ln in stmts:
                if not s: continue
                s = re.sub(r"\s+", " ", s).strip()
                fields.append(parse_one(s, ln))
            buf = []
        if depth == 0:
            break
        i += 1
    return fields, i + 1

def parse_one(s, line):
    raw = s
    # strip inline block comments
    s = re.sub(r"/\*.*?\*/", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    name = ""; typ = s
    m = re.match(r"^(.*?)\(\s*\*\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\s*\(", s)
    if m:
        typ, name = (m.group(1).strip() + " (*)(...)"), m.group(2)
        return {"name": name, "type": typ, "line": line, "decl": raw}
    # split top-level commas
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "<([": depth += 1
        elif ch in ">)]": depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur).strip()); cur = []; continue
        cur.append(ch)
    parts.append("".join(cur).strip())
    DECL = re.compile(r"^(.*?)([A-Za-z_][A-Za-z0-9_]*)\s*((?:\[[^\]]*\])*)\s*(?::\s*\d+)?$")
    if len(parts) == 1:
        m = DECL.match(parts[0])
        if m:
            typ = m.group(1).strip(); name = m.group(2) + m.group(3)
        else:
            name = parts[0]; typ = ""
        return {"name": name, "type": typ, "line": line, "decl": raw}
    first = parts[0]
    m = DECL.match(first)
    base = m.group(1).strip() if m else ""
    out = []
    for idx, p in enumerate(parts):
        mm = DECL.match(p)
        if not mm: continue
        n = mm.group(2) + mm.group(3)
        t = base if idx > 0 or not mm.group(1).strip() else mm.group(1).strip()
        out.append({"name": n, "type": t, "line": line, "decl": raw if idx == 0 else p})
    return out

def main():
    res = []
    cache = {}
    for name, rel in TARGETS:
        p = os.path.join(ROOT, rel)
        if rel not in cache:
            cache[rel] = open(p, encoding="utf-8", errors="replace").read().split("\n")
        lines = cache[rel]
        st = find_struct(lines, name)
        if st < 0:
            print("NOT FOUND", name, rel); continue
        fields, end = parse_fields(lines, st)
        flat = []
        for f in fields:
            if isinstance(f, list):
                flat.extend(f)
            else:
                flat.append(f)
        res.append({"name": name, "file": rel, "line": st + 1, "end_line": end, "fields": flat})
        print(f"{name}: {len(flat)} fields, lines {st+1}-{end}")

    # Also record line windows for hand-cited field groups
    json.dump(res, open(os.path.join(OUT, "structs.raw.json"), "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
