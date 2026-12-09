#!/usr/bin/env python3
"""生成 drawio 嵌入 Demo：MapReduce 架构图（图层切换 + 点击形状展开说明 + 暗色跟随）。
图的 XML 手写为 drawio 原生格式；viewer 用官方 viewer-static.min.js（可自托管）。"""
import json, os

BASE = os.path.expanduser("~/git/mapreduce-course/drawio-demo")
os.makedirs(BASE, exist_ok=True)

# mxGraphModel: root 里 0/1 是固定骨架层；后续 cell parent=图层id 实现图层归属
# 图层：L_base 基础架构 / L_crash 容错路径 / L_src 源码落点标注
def esc_attr(v):
    # HTML label 作为 XML 属性值需整体转义（drawio 惯例：value 存转义后的 HTML）
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def cell(id, value, style, x, y, w, h, parent="1", vertex=True, link=None, tooltip=None):
    if link:
        value = f'<a href="{link}">{value}</a>'
    attrs = f'id="{id}" value="{esc_attr(value)}" style="{style}" parent="{parent}" vertex="1"'
    if tooltip:
        attrs += f' tooltip="{esc_attr(tooltip)}"'
    return f'<mxCell {attrs}><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'

def edge(id, src, dst, style="edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#888888;", parent="1", label=""):
    return f'<mxCell id="{id}" value="{label}" style="{style}" parent="{parent}" source="{src}" target="{dst}" edge="1"><mxGeometry relative="1" as="geometry"/></mxCell>'

# 点击形状 → data:action/json 切换说明文字单元格的显隐（无需外部 JS！）
def toggle_link(*ids):
    payload = json.dumps({"actions": [{"toggle": {"cells": ids}}]}, separators=(',', ':'))
    return "data:action/json," + payload

cells = []
# ---- 图层定义（parent=0 的 cell 即 layer）----
cells.append('<mxCell id="L_base" value="基础架构" parent="0"/>')
cells.append('<mxCell id="L_crash" value="容错路径" parent="0"/>')
cells.append('<mxCell id="L_src" value="源码落点" parent="0"/>')

BLUE = "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontSize=14;fontStyle=1;"
ORANGE = "rounded=1;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;fontSize=14;fontStyle=1;"
GREEN = "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;fontSize=14;fontStyle=1;"
RED = "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;fontSize=14;fontStyle=1;"
NOTE = "rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;fontSize=12;align=left;spacing=8;"
SRC = "text;html=1;fontSize=11;fontColor=#666666;align=left;"

# ---- 基础架构层 ----
cells.append(cell("coord", "Coordinator / Master", BLUE, 320, 40, 200, 50, "L_base",
                  link=toggle_link("note_coord"), tooltip="点击查看：协调者的职责与源码落点"))
cells.append(cell("w0", "Worker-0 (Map)", BLUE, 60, 170, 160, 46, "L_base", link=toggle_link("note_w0")))
cells.append(cell("w1", "Worker-1 (Map)", RED, 330, 170, 160, 46, "L_base", link=toggle_link("note_w1")))
cells.append(cell("w2", "Worker-2 (Reduce)", GREEN, 600, 170, 170, 46, "L_base", link=toggle_link("note_w2")))
cells.append(cell("imd", "中间文件 M×R 桶", ORANGE, 200, 300, 170, 46, "L_base", link=toggle_link("note_imd")))
cells.append(cell("out", "mr-out-0..R-1", GREEN, 500, 300, 170, 46, "L_base"))
cells.append(edge("e1", "coord", "w0", parent="L_base", label="派任务"))
cells.append(edge("e2", "coord", "w1", parent="L_base"))
cells.append(edge("e3", "coord", "w2", parent="L_base"))
cells.append(edge("e4", "w0", "imd", parent="L_base", label="写桶"))
cells.append(edge("e5", "w1", "imd", parent="L_base"))
cells.append(edge("e6", "imd", "w2", "edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#d79b00;strokeWidth=2;", "L_base", "Shuffle 拉取+排序"))
cells.append(edge("e7", "w2", "out", parent="L_base"))

# ---- 说明卡片（默认 visible=0 隐藏，点击对应形状 toggle 显示）----
notes = [
    ("note_coord", "Coordinator：只派活不干活。任务表一份+加锁。骨架 src/mr/coordinator.go:52 MakeCoordinator（留白）；完整版 master/master.go:14 Master。单点大脑换全局视野，代价是它挂了全作业重跑。", 40, 420),
    ("note_w0", "Map Worker：领分片→跑用户 Map→按分区函数写 R 个桶。骨架 ihash(key)%nReduce（FNV-1a & 0x7fffffff 清符号位，worker.go:18）；BWbwchen 却是 round-robin（worker.go:81）——同 key 散桶，需 merge 二阶段。", 40, 420),
    ("note_w1", "会崩溃的 Worker：crash.so 33% 概率 os.Exit(1)、33% 睡 0~10s（mrapps/crash.go:20-32）。崩溃≠任务失败：任务重派，Map 是确定性函数重算安全。", 40, 420),
    ("note_w2", "Reduce Worker：拉走全部属于自己的桶→sort→双指针分组→Reduce→写 mr-out-N。参考实现 mrsequential.go:59-84：排序后同 key 必相邻，qsort+线性扫描。", 40, 420),
    ("note_imd", "中间文件：M mapper × R 桶。文档要求临时文件+原子 rename 防半截读；BWbwchen 默认写 /dev/shm（tmpfs，掉电即丢）且直接 os.Create 覆写（worker.go:175,180）——两个教学级偏差。", 40, 420),
]
for id_, text, x, y in notes:
    c = cell(id_, text, NOTE, x, y, 740, 70, "L_base")
    c = c.replace('vertex="1"', 'vertex="1" visible="0"')
    cells.append(c)

# ---- 容错路径层（默认隐藏，toolbar 可开）----
cells.append(edge("ce1", "w1", "coord", "edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#b85450;strokeWidth=2;dashed=1;", "L_crash", "20s RPC 超时"))
cells.append(cell("crashnote", "重派链：client.Map 超时→false→worker 标 UNKNOWN→crashChan→orDone→availableWorkers(1)→taskStates.Load→重发（master/master.go:218-255）。注意：健康巡检函数体被注释（workerhealth.go:22-33），真正兜底的是这个 20s 超时。", NOTE, 40, 510, 740, 70, "L_crash"))
cells.append(edge("ce2", "coord", "w0", "edgeStyle=orthogonalEdgeStyle;rounded=1;strokeColor=#b85450;strokeWidth=2;dashed=1;", "L_crash", "任务重派"))

# ---- 源码落点层 ----
src_labels = [
    ("s1", "src/main/mrcoordinator.go:23 · nReduce=10 硬编码", 540, 45),
    ("s2", "src/mr/worker.go:18 ihash", 40, 225),
    ("s3", "src/mrapps/crash.go:23 rr<330", 330, 225),
    ("s4", "worker/worker.go:190 Reduce", 600, 225),
    ("s5", "worker/worker.go:175 /dev/shm", 180, 355),
]
for id_, text, x, y in src_labels:
    cells.append(cell(id_, text, SRC, x, y, 260, 20, "L_src"))

xml = ('<mxGraphModel dx="800" dy="600" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="850" pageHeight="620" math="0" shadow="0">'
       '<root><mxCell id="0"/>' + "".join(cells) + '</root></mxGraphModel>')

# 保存 .drawio 源文件（可直接拖进 app.diagrams.net 编辑）
open(f"{BASE}/mapreduce-arch.drawio", "w").write('<mxfile host="demo"><diagram id="mr" name="MapReduce 架构">' + xml + '</diagram></mxfile>')

config = {
    "highlight": "#2563eb",
    "nav": True,
    "resize": True,
    "toolbar": "zoom layers lightbox",
    "toolbar-nohide": True,
    "layers": ["0"],          # 初始只显示基础架构层
    "auto-fit": True,
    "check-visible-state": False,
    "dark-mode": "auto",
    "xml": xml,
}
cfg_json = json.dumps(config, ensure_ascii=False).replace("&", "&amp;").replace('"', "&quot;")

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>drawio × GitHub Pages 可行性 Demo · MapReduce 架构图</title>
<style>
body{{font-family:-apple-system,"PingFang SC",sans-serif;max-width:960px;margin:0 auto;padding:20px;line-height:1.7;background:#f7f8fa;color:#1a2233}}
@media(prefers-color-scheme:dark){{body{{background:#0f1420;color:#e6eaf2}}.card{{background:#171e2e;border-color:#2a3550}}}}
h1{{font-size:22px}}
.card{{background:#fff;border:1px solid #dde3ec;border-radius:12px;padding:16px 20px;margin:14px 0}}
.tip{{font-size:13px;color:#5a6478}}
code{{background:#eef1f5;padding:.1em .4em;border-radius:4px;font-size:.88em}}
@media(prefers-color-scheme:dark){{code{{background:#1f2839}}}}
.mxgraph{{max-width:100%}}
</style>
</head>
<body>
<h1>drawio × GitHub Pages 可行性 Demo</h1>
<div class="card">
<p><b>试这几下：</b></p>
<p>① 点击 <b>Coordinator / Worker / 中间文件</b> 任意节点 → 图下方弹出源码说明卡片（纯 drawio <code>data:action/json</code> toggle，零外部 JS）<br>
② 工具栏 <b>图层按钮</b> → 勾选「容错路径」看崩溃重派红色虚线；勾选「源码落点」看行号标注<br>
③ 工具栏 +/- 缩放、lightbox 全屏；系统暗色模式下图形自动跟随（<code>dark-mode:auto</code>）</p>
<p class="tip">viewer 脚本本地自托管（5.1MB，已下载验证），不依赖 diagrams.net 在线服务——GitHub Pages 完全够用。源文件 <code>mapreduce-arch.drawio</code> 可拖进 app.diagrams.net 继续编辑。</p>
</div>
<div class="mxgraph" style="max-width:100%;border:1px solid transparent;" data-mxgraph="{cfg_json}"></div>
<script src="viewer-static.min.js"></script>
</body>
</html>"""
open(f"{BASE}/index.html", "w").write(html)
print("OK:", BASE)