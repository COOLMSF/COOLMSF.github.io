# -*- coding: utf-8 -*-
"""内容装配用的小工具：把章节写成 dict，build_data.py 负责渲染引用。"""

def p(x): return {"t": "p", "x": x}
def h(x): return {"t": "h", "x": x}
def ul(*items): return {"t": "ul", "x": list(items)}
def code(x): return {"t": "code", "x": x}
def src(x): return {"t": "note", "kind": "src", "x": x}
def cmt(x): return {"t": "note", "kind": "comment", "x": x}
def inf(x): return {"t": "note", "kind": "infer", "x": x}
def unk(x): return {"t": "note", "kind": "unk", "x": x}
def warn(x): return {"t": "note", "kind": "warn", "x": x}

def tbl(head, rows):
    return {"t": "tbl", "head": head, "rows": rows}

def f(loc, what, chk=None):
    """关键文件条目；chk 为人工校准时用于自检的期望关键词（可为空）。"""
    return {"loc": loc, "what": what, "chk": chk}

def pm(name, default, note, loc, chk=None):
    return {"name": name, "default": default, "note": note, "loc": loc, "chk": chk}
