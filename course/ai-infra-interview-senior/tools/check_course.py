#!/usr/bin/env python3
"""高级课构建期自检：回读源码、核对锚点 / 结构体 / 参数 / 题目 / 术语 / 自检清单，
并校验外部参考（refs）与高级岗新增结构（六层全景 / 18+8 步 / 十大模块 / 4 个高级题块）。

用法：python3 tools/check_course.py
退出码 0 = 全部通过；1 = 有失败项（逐条打印）。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GIT_ROOT = os.path.expanduser("~/git")

facts = json.load(open(os.path.join(ROOT, "data", "facts.json"), encoding="utf-8"))
course = json.load(open(os.path.join(ROOT, "data", "course.json"), encoding="utf-8"))
meta = course["meta"]
anchors = meta["anchors"]
repos = facts["repos"]

fails, warns, oks = [], [], []


def ok(msg):
    oks.append(msg)


def fail(msg):
    fails.append(msg)


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


# ---------------------------------------------------------------------------
# 1) 仓库提交仍与 facts.json 一致
# ---------------------------------------------------------------------------
for key, r in repos.items():
    if not r.get("exists"):
        fail(f"repo missing: {key}")
        continue
    p = os.path.join(GIT_ROOT, r["dir"])
    if r.get("commit") in ("unknown", "tarball", ""):
        warns.append(f"repo {key}: 非 git 仓库（commit={r.get('commit')}），跳过提交一致性校验；其余锚点仍逐行回读")
        continue
    try:
        head = subprocess.check_output(["git", "rev-parse", "--short=12", "HEAD"], cwd=p, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception as e:
        fail(f"git rev-parse failed for {key}: {e}")
        continue
    if head != r["commit"]:
        fail(f"repo {key}: facts commit {r['commit']} != current HEAD {head}，请重跑 tools/scan.py 并重新生成数据")
    else:
        ok(f"repo {key} @ {head}")

# ---------------------------------------------------------------------------
# 2) 锚点逐条回读
# ---------------------------------------------------------------------------
for aid, a in anchors.items():
    path = os.path.join(GIT_ROOT, repos[a["repo"]]["dir"], a["path"])
    if not os.path.exists(path):
        fail(f"anchor {aid}: file missing {a['path']}")
        continue
    lines = read_lines(path)
    line = a.get("line")
    if not line or line < 1 or line > len(lines):
        fail(f"anchor {aid}: line {line} out of range ({len(lines)} lines)")
        continue
    cur = lines[line - 1].strip()
    sym = a.get("symbol", "")
    kind = a.get("kind", "")
    if a.get("snippet") and cur[:200] != a["snippet"]:
        fail(f"anchor {aid}: snippet drift at {a['path']}:{line}\n    facts : {a['snippet'][:90]}\n    actual: {cur[:90]}")
    if kind == "class":
        if not re.match(r"^class\s+" + re.escape(sym) + r"\b", cur):
            fail(f"anchor {aid}: line {line} is not a class def of {sym}: {cur[:80]}")
    elif kind == "def":
        if not re.search(r"^\s*(async\s+)?def\s+" + re.escape(sym) + r"\s*\(", cur):
            fail(f"anchor {aid}: line {line} is not a def of {sym}: {cur[:80]}")
    elif kind == "text":
        if sym and sym not in cur:
            fail(f"anchor {aid}: line {line} does not contain {sym!r}: {cur[:80]}")
    if a.get("display") != f"{a['path']}:{line}":
        fail(f"anchor {aid}: display mismatch {a.get('display')}")
ok(f"anchors re-read: {len(anchors)}")

# ---------------------------------------------------------------------------
# 3) 结构体字段回读
# ---------------------------------------------------------------------------
struct_fields = 0
for cls, s in facts["structs"].items():
    if s.get("error"):
        fail(f"struct {cls}: {s['error']}")
        continue
    path = os.path.join(GIT_ROOT, repos[s["repo"]]["dir"], s["file"])
    lines = read_lines(path)
    for f in s["fields"]:
        struct_fields += 1
        ln = f["line"]
        if ln < 1 or ln > len(lines) or not re.match(r"^\s*" + re.escape(f["name"]) + r"\s*[:=]", lines[ln - 1]):
            fail(f"struct {cls}.{f['name']}: not declared at {s['file']}:{ln}")
        if f.get("default"):
            dv = f["default"].replace("...", "")
            if dv not in lines[ln - 1] and f["name"] + ":" not in lines[ln - 1]:
                warns.append(f"struct {cls}.{f['name']}: default {dv!r} not literally on line {ln} (可能跨行)")
    if len(course["structs"].get(cls, {}).get("fields", [])) != len(s["fields"]):
        fail(f"struct {cls}: course.json field count mismatch")
ok(f"struct fields re-read: {struct_fields}")

# ---------------------------------------------------------------------------
# 4) SGLang 字段回读
# ---------------------------------------------------------------------------
for f in facts["sglang_fields"]:
    path = os.path.join(GIT_ROOT, repos["sglang"]["dir"], f["file"])
    lines = read_lines(path)
    ln = f["line"]
    if ln < 1 or ln > len(lines) or not re.match(r"^\s*" + re.escape(f["name"]) + r":\s*A\[", lines[ln - 1]):
        fail(f"sglang field {f['name']}: not declared at {f['file']}:{ln}")
ok(f"sglang fields re-read: {len(facts['sglang_fields'])}")

# ---------------------------------------------------------------------------
# 5) 参数手册回读
# ---------------------------------------------------------------------------
for p in course["params"]:
    path = os.path.join(GIT_ROOT, repos["vllm" if p["project"] == "vLLM" else "sglang"]["dir"], p["file"])
    lines = read_lines(path)
    ln = p["line"]
    if p["project"] == "vLLM":
        pat = r"^\s*" + re.escape(p["name"]) + r"\s*[:=]"
    else:
        pat = r"^\s*" + re.escape(p["name"]) + r":\s*A\["
    if ln < 1 or ln > len(lines) or not re.match(pat, lines[ln - 1]):
        fail(f"param {p['name']}: not declared at {p['file']}:{ln}")
    if p.get("resolved_anchor"):
        ra = anchors[p["resolved_anchor"]]
        if repos[ra["repo"]]["commit"] != ra["commit"]:
            fail(f"param {p['name']}: resolved anchor commit mismatch")
    for t in p["tags"]:
        if t not in ("影响大", "常调", "易误解"):
            fail(f"param {p['name']}: bad tag {t}")
ok(f"params re-read: {len(course['params'])}")

# ---------------------------------------------------------------------------
# 6) 外部参考：结构、URL、引用完整性
# ---------------------------------------------------------------------------
refs = meta.get("refs", [])
ref_urls = set()
for r in refs:
    for k in ("id", "kind", "kindLabel", "title", "org", "url"):
        if not r.get(k):
            fail(f"ref {r.get('id')}: missing {k}")
    if r["kind"] not in ("paper", "docs", "repo", "blog"):
        fail(f"ref {r['id']}: bad kind {r['kind']}")
    if not re.match(r"^https?://", r["url"]):
        fail(f"ref {r['id']}: url not http(s): {r['url']}")
    if r["url"] in ref_urls:
        fail(f"duplicate ref url: {r['url']}")
    ref_urls.add(r["url"])
ok(f"refs checked: {len(refs)}")

# ---------------------------------------------------------------------------
# 7) 课程结构与引用完整性
# ---------------------------------------------------------------------------
blob = json.dumps(course, ensure_ascii=False)
used = set(re.findall(r'data-a=\\?"([^"\\]+)', blob))
missing = sorted(a for a in used if a not in anchors)
if missing:
    fail("unknown anchor ids referenced: " + ", ".join(missing))
else:
    ok(f"citations resolved: {len(used)} distinct anchors used")

used_refs = set(re.findall(r'refchip\\?" href=\\?"([^"\\]+)', blob))
bad_refs = sorted(u for u in used_refs if u not in ref_urls)
if bad_refs:
    fail("ref links not registered in meta.refs: " + ", ".join(bad_refs))
else:
    ok(f"external refs resolved: {len(used_refs)} links")

if "{C(" in blob or "{R(" in blob:
    fail("unrendered {C(...)}/{R(...)} placeholder remains in course.json")

# counts
c = meta["counts"]
expect = {
    "anchors": len(anchors), "refs": len(refs), "modules": len(course["modules"]),
    "steps": len(course["steps"]), "fastSteps": len(course["fastPath"]["steps"]),
    "questions": len(course["qbank"]), "params": len(course["params"]),
    "structs": len(course["structs"]),
    "structFields": sum(len(s["fields"]) for s in course["structs"].values()),
    "glossary": len(course["glossary"]), "checks": len(course["checks"]),
    "sglangFields": len(facts["sglang_fields"]), "calculators": len(course["calculators"]),
}
for k, v in expect.items():
    if c.get(k) != v:
        fail(f"meta.counts[{k}] = {c.get(k)} != actual {v}")

if len(course["modules"]) != 10:
    fail(f"expected 10 modules, got {len(course['modules'])}")
if len(course["steps"]) != 18:
    fail(f"expected 18 slow-path steps, got {len(course['steps'])}")
if len(course["fastPath"]["steps"]) != 8:
    fail(f"expected 8 fast-path steps, got {len(course['fastPath']['steps'])}")

# 全景图
arch = course["arch"]
layers = arch.get("layers", [])
n_nodes = sum(len(l.get("nodes", [])) for l in layers)
if len(layers) != 6:
    fail(f"arch expected 6 layers, got {len(layers)}")
if n_nodes != 36:
    fail(f"arch expected 36 nodes, got {n_nodes}")
for l in layers:
    for n in l.get("nodes", []):
        if n.get("module") not in ("m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9", "m10", "tips"):
            fail(f"arch node {n.get('label')}: bad module target {n.get('module')}")
ok(f"arch checked: {len(layers)} layers / {n_nodes} nodes")

# 路线图
if len(course.get("roadmap", [])) < 5:
    fail("roadmap too short")
for r in course.get("roadmap", []):
    if not r.get("items"):
        fail(f"roadmap phase empty: {r.get('phase')}")

# 标题/导语字段
for k in ("eyebrow", "howto", "roadmapTitle"):
    if not meta.get(k):
        fail(f"meta.{k} missing")
if len(meta.get("howto", [])) < 4:
    fail("meta.howto too short")
for x in meta.get("howto", []):
    if len(x) != 3 or not x[0] or not x[1] or not x[2].startswith("#/"):
        fail(f"meta.howto bad item: {x}")

# 十个模块的六件事
for m in course["modules"]:
    for key in ("analogy", "definition", "role", "files", "paramNotes", "dataflow", "why", "pitfalls", "interview", "anchorIds"):
        if not m.get(key):
            fail(f"module {m.get('id')}: missing/empty {key}")
    for hid in m["anchorIds"]:
        if hid not in anchors:
            fail(f"module {m['id']}: bad anchorId {hid}")
    for f in m["files"]:
        if f["id"] not in anchors:
            fail(f"module {m['id']}: bad file anchor {f['id']}")
        if not f.get("note"):
            fail(f"module {m['id']}: file {f.get('id')} missing note")
    for qa in m["interview"]:
        if not qa.get("q") or not qa.get("a"):
            fail(f"module {m['id']}: empty interview qa")
    if len(m["interview"]) < 3:
        fail(f"module {m['id']}: interview too short ({len(m['interview'])})")
    if m.get("cred") not in ("source", "comment", "docs", "infer", "unconfirmed"):
        fail(f"module {m['id']}: bad cred {m.get('cred')}")
ok(f"modules six-things checked: {len(course['modules'])}")

# 步骤
for path_name, steps in (("slow", course["steps"]), ("fast", course["fastPath"]["steps"])):
    ids = [s["id"] for s in steps]
    if len(ids) != len(set(ids)):
        fail(f"{path_name}: duplicate step ids")
    allowed_cred = {"source", "comment", "docs", "infer", "unconfirmed"}
    for s in steps:
        if s.get("cred") not in allowed_cred:
            fail(f"step {s['id']}: bad cred {s.get('cred')}")
        if not s.get("anchors"):
            fail(f"step {s['id']}: no anchors")
        for aid in s["anchors"]:
            if aid not in anchors:
                fail(f"step {s['id']}: bad anchor {aid}")
        for key in ("title", "input", "process", "output", "ask", "answer", "trap"):
            if not s.get(key):
                fail(f"step {s['id']}: missing {key}")
ok(f"steps checked: {len(course['steps'])}+{len(course['fastPath']['steps'])}")

# 题库
qids = [q["id"] for q in course["qbank"]]
if len(qids) != len(set(qids)):
    fail("duplicate question ids")
qmeta = course["qbankMeta"]
for q in course["qbank"]:
    if q["cat"] not in qmeta["categories"]:
        fail(f"question {q['id']}: bad category {q['cat']}")
    if q["type"] not in qmeta["types"]:
        fail(f"question {q['id']}: bad type {q['type']}")
    if q["diff"] not in qmeta["diffs"]:
        fail(f"question {q['id']}: bad diff {q['diff']}")
    if not q.get("answer"):
        fail(f"question {q['id']}: empty answer")
    if not q.get("q"):
        fail(f"question {q['id']}: empty question")
    for a in q.get("anchors", []):
        if a["id"] not in anchors:
            fail(f"question {q['id']}: bad anchor {a['id']}")
ok(f"qbank checked: {len(course['qbank'])}")

# 术语表
for g in course["glossary"]:
    for k in ("term", "en", "def", "say"):
        if not g.get(k):
            fail(f"glossary {g.get('term')}: missing {k}")

# 自检清单
allowed_status = {"源码明确实现", "注释说明", "官方文档", "推断", "未确认"}
for ck in course["checks"]:
    if ck["status"] not in allowed_status:
        fail(f"check bad status: {ck['status']}")
    if not ck.get("t") or not ck.get("detail"):
        fail("check missing text/detail")
    for aid in re.findall(r'data-a="([^"]+)"', ck["detail"]):
        if aid not in anchors:
            fail(f"check refers unknown anchor {aid}")
ok(f"checks validated: {len(course['checks'])}")

# 面试作战室（tips）：高级岗新增四块
T = course["tips"]
for k in ("profile", "rounds", "intro", "star", "frameworks", "followups", "coding",
          "askBack", "salary", "redFlags", "postmortem", "systemDesign", "judgment",
          "deepDive", "leveling"):
    if not T.get(k):
        fail(f"tips missing {k}")
sd = T.get("systemDesign", {})
for k in ("title", "steps", "exampleTitle", "example", "warning"):
    if not sd.get(k):
        fail(f"tips.systemDesign missing {k}")
if len(sd.get("steps", [])) < 5:
    fail("tips.systemDesign.steps too short")
jd = T.get("judgment", {})
for k in ("title", "principles", "cases"):
    if not jd.get(k):
        fail(f"tips.judgment missing {k}")
if len(jd.get("cases", [])) < 3:
    fail("tips.judgment.cases too short")
for cc in jd.get("cases", []):
    if not cc.get("q") or not cc.get("take"):
        fail("tips.judgment case missing q/take")
dd = T.get("deepDive", {})
if len(dd.get("questions", [])) < 5:
    fail("tips.deepDive.questions too short")
for q in dd.get("questions", []):
    for k in ("q", "why", "hint"):
        if not q.get(k):
            fail(f"tips.deepDive question missing {k}")
lv = T.get("leveling", {})
if len(lv.get("rows", [])) < 3:
    fail("tips.leveling.rows too short")
for r in lv.get("rows", []):
    if len(r) != 4:
        fail("tips.leveling row should have 4 columns")
ok("tips (senior playbook) checked")

# 计算器
for calc in course["calculators"]:
    for key in ("id", "title", "desc", "inputs", "formula", "hint"):
        if not calc.get(key):
            fail(f"calculator {calc.get('id')}: missing {key}")
    if calc.get("cred") not in ("infer", "unconfirmed", "docs"):
        fail(f"calculator {calc['id']}: cred should be infer/docs")
    for inp in calc["inputs"]:
        if not inp.get("key") or not inp.get("label"):
            fail(f"calculator {calc['id']}: bad input {inp}")
ok("calculators checked")

# 主观空话守卫
for vague in ("性能很高", "性能高", "性能很好", "非常快", "大幅提升效率"):
    if vague in blob:
        idx = blob.find(vague)
        warns.append(f"vague phrase found: {vague} ... {blob[max(0, idx - 30):idx + 30]}")

# assets exist
for rel in ("index.html", "assets/style.css", "assets/app.js", "assets/data.js", "data/course.json", "data/facts.json"):
    if not os.path.exists(os.path.join(ROOT, rel)):
        fail(f"missing asset {rel}")

# ---------------------------------------------------------------------------
print(f"OK   : {len(oks)} checks groups passed")
for w in warns[:20]:
    print("WARN :", w)
if len(warns) > 20:
    print(f"WARN : ... {len(warns) - 20} more warnings")
if fails:
    print(f"FAIL : {len(fails)}")
    for f in fails[:40]:
        print("  ✗", f)
    if len(fails) > 40:
        print(f"  ... {len(fails) - 40} more failures")
    sys.exit(1)
print("ALL CHECKS PASSED")
sys.exit(0)
