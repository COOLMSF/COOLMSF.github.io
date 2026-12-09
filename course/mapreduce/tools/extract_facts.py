#!/usr/bin/env python3
"""从两个 MapReduce 仓库源码提取结构性事实（函数/结构体/常量/参数默认值+行号）。
禁止手抄：所有行号、默认值均由本脚本正则解析生成。"""
import json, re, os, sys

SKELETON = os.path.expanduser("~/git/mapreduce-6824")
FULL     = os.path.expanduser("~/git/mapreduce-bw")

func_re   = re.compile(r'^func\s+(?:\((\w+)\s+\*?(\w+)\)\s+)?(\w+)\s*\(')
type_re   = re.compile(r'^type\s+(\w+)\s+(struct|interface)\s*\{')
const_re  = re.compile(r'^\s*(\w+)\s*(?:(int|string|bool)\s*)?=\s*(.+?)\s*(?://.*)?$')
flag_re   = re.compile(r'rootCmd\.PersistentFlags\(\)\.(\w+)VarP?\(&(\w+),\s*"([^"]+)"(?:,\s*"([^"]+)")?,\s*([^,]+),\s*"([^"]*)"')
timeout_re= re.compile(r'context\.WithTimeout\(context\.Background\(\),\s*([^)]+)\)')
chan_re   = re.compile(r'make\(chan\s+([\w\[\]]+)(?:,\s*(\d+))?\)')
ticker_re = re.compile(r'time\.NewTicker\(([^)]+)\)')
sleep_re  = re.compile(r'time\.Sleep\(([^)]+)\)')

def scan_file(root, rel):
    path = os.path.join(root, rel)
    out = {"file": rel, "funcs": [], "types": [], "consts": [], "flags": [],
           "timeouts": [], "chans": [], "tickers": [], "sleeps": []}
    with open(path) as f:
        lines = f.readlines()
    in_const = False
    for i, line in enumerate(lines, 1):
        s = line.rstrip("\n")
        m = func_re.match(s)
        if m:
            recv, rtype, name = m.groups()
            out["funcs"].append({"name": name, "recv_type": rtype, "line": i})
        m = type_re.match(s)
        if m:
            out["types"].append({"name": m.group(1), "kind": m.group(2), "line": i})
        if re.match(r'^const\s*\(', s): in_const = True; continue
        if in_const:
            if s.strip() == ")": in_const = False; continue
            m = const_re.match(s)
            if m and m.group(1) not in ("iota",):
                out["consts"].append({"name": m.group(1), "value": m.group(3), "line": i})
        m = flag_re.search(s)
        if m:
            kind, var, long_, short_, default, usage = m.groups()
            out["flags"].append({"flag": long_, "short": short_ or "", "kind": kind,
                                 "default": default.strip(), "usage": usage, "line": i})
        m = timeout_re.search(s)
        if m: out["timeouts"].append({"value": m.group(1).strip(), "line": i})
        m = chan_re.search(s)
        if m: out["chans"].append({"elem": m.group(1), "buffer": m.group(2) or "0(无缓冲)", "line": i})
        m = ticker_re.search(s)
        if m: out["tickers"].append({"interval": m.group(1), "line": i})
        m = sleep_re.search(s)
        if m: out["sleeps"].append({"value": m.group(1), "line": i})
    return out

skeleton_files = ["src/mr/coordinator.go", "src/mr/worker.go", "src/mr/rpc.go",
                  "src/mr/util.go", "src/mr/mr_test.go",
                  "src/main/mrsequential.go", "src/main/mrcoordinator.go", "src/main/mrworker.go",
                  "src/mrapps/wc.go", "src/mrapps/crash.go", "src/mrapps/indexer.go",
                  "src/mrapps/mtiming.go", "src/mrapps/rtiming.go", "src/mrapps/jobcount.go",
                  "src/mrapps/early_exit.go", "src/mrapps/nocrash.go"]
full_files = ["master/master.go", "master/mainInterface.go", "master/mapTaskInfo.go",
              "master/reduceTaskInfo.go", "master/workerInfo.go", "master/workerhealth.go",
              "master/rpcClient.go", "worker/worker.go", "worker/mainInterface.go",
              "worker/rpcClient.go", "worker/kv.go", "worker/emit.go",
              "util.go", "singleMachine.go", "cmd/main.go", "mrapps/wc.go", "mrapps/merge.go"]

data = {"skeleton": {"repo": "mit 6.5840-golabs-2026 (git://g.csail.mit.edu)", "root": SKELETON,
                     "files": [scan_file(SKELETON, f) for f in skeleton_files]},
        "full": {"repo": "BWbwchen/MapReduce", "root": FULL,
                 "files": [scan_file(FULL, f) for f in full_files]}}

# 行号统计
def count_lines(root, files):
    return {f: sum(1 for _ in open(os.path.join(root, f))) for f in files}
data["skeleton"]["line_counts"] = count_lines(SKELETON, skeleton_files)
data["full"]["line_counts"] = count_lines(FULL, full_files)

# 特殊事实：crash.go 概率、ihash、nReduce=10 硬编码
def grab(root, rel, pattern):
    res = []
    for i, line in enumerate(open(os.path.join(root, rel)), 1):
        if re.search(pattern, line):
            res.append({"line": i, "text": line.strip()})
    return res

data["special_facts"] = {
  "crash_prob": grab(SKELETON, "src/mrapps/crash.go", r'rr\.Int64\(\)|big\.NewInt|maxms'),
  "nReduce_hardcode": grab(SKELETON, "src/main/mrcoordinator.go", r'MakeCoordinator'),
  "ihash": grab(SKELETON, "src/mr/worker.go", r'fnv|0x7fffffff|ihash'),
  "round_robin_partition": grab(FULL, "worker/worker.go", r'i = \(i \+ 1\) % wr\.nReduce'),
  "dev_shm": grab(FULL, "worker/worker.go", r'/dev/shm|output/imd'),
  "health_dead_comment": grab(FULL, "master/workerhealth.go", r'3 continuous|thought'),
  "worker_port": grab(FULL, "util.go", r':1000'),
  "map_call_timeout": grab(FULL, "master/rpcClient.go", r'20\*time\.Second|5\*time\.Millisecond'),
}

# git 基线
import subprocess
def git_head(root):
    try:
        return subprocess.check_output(["git","-C",root,"log","-1","--format=%h %ad %s","--date=short"],text=True).strip()
    except Exception:
        return "tarball snapshot (GitHub master, commit b3b9f77 2023-11-07 via API)"
data["skeleton"]["baseline"] = git_head(SKELETON)
data["full"]["baseline"] = git_head(FULL)

out = os.path.expanduser("~/git/mapreduce-course/facts.json")
json.dump(data, open(out, "w"), ensure_ascii=False, indent=1)
nf = sum(len(f["funcs"]) for side in ("skeleton","full") for f in data[side]["files"])
nt = sum(len(f["types"]) for side in ("skeleton","full") for f in data[side]["files"])
nfl= sum(len(f["flags"]) for side in ("skeleton","full") for f in data[side]["files"])
print(f"OK -> {out}: {nf} funcs, {nt} types, {nfl} CLI flags, "
      f"{sum(len(f['timeouts']) for s in ('skeleton','full') for f in data[s]['files'])} timeouts")
