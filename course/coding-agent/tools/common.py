#!/usr/bin/env python3
"""build_data.py 与内容片段共用的小构造函数。"""
from refs import R, T, P, S, FACTS


def P_(x):
    return dict(t="p", x=x)


def UL(x):
    return dict(t="ul", x=x)


def note(kind, x, loc=None):
    return dict(t="note", kind=kind, x=x + (f"<br><code>{loc}</code>" if loc else ""))


def f(loc, what):
    return dict(loc=loc, what=what)


def pit(wrong, right, loc=None):
    return dict(wrong=wrong, right=right, loc=loc)


def mp(name, note_text):
    q = P(name)
    return dict(name=name, n=name, default=q["default"], d=q["default"], c="", note=note_text, x=note_text, loc=q["loc"])


def cp(name, c, x, I=2, F=1, trap=False):
    q = P(name)
    return dict(name=name, n=name, default=q["default"], d=q["default"], c=c, note=x, x=x, I=I, F=F, T=trap, rated=None, loc=q["loc"])


def step(n, phase, actor, title, io, why, loc, fast=False, modes=None, base=False, fastNote=None):
    return dict(n=n, phase=phase, actor=actor, title=title, io=io, why=why, loc=loc,
                fast=fast, modes=modes or [], base=base, fastNote=fastNote)


def module(id, tag, title, lead, analogy, definition, purpose, files, params, flow, why, pitfalls):
    return dict(id=id, tag=tag, title=title, lead=lead, analogy=analogy, **{"def": definition},
                purpose=purpose, files=files, params=params, flow=flow, why=why, pitfalls=pitfalls)
