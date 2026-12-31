#!/usr/bin/env python3
"""讲解内容的小工具：统一块类型，所有 loc 字符串都必须经过 refs 校验。"""
from refs import R, RJ, L, E, CLI, CONST, FACTS


def P(x):
    return dict(t="p", x=x)


def UL(*items):
    return dict(t="ul", x=list(items))


def NOTE(kind, x):
    return dict(t="note", kind=kind, x=x)


def F(loc, what):
    return dict(loc=loc, what=what)


def PA(name, default, note, loc):
    return dict(name=name, default=default, note=note, loc=loc)


def PIT(wrong, right, loc):
    return dict(wrong=wrong, right=right, loc=loc)


# 高频复用的版本/规模事实（全部来自 scan.py）
M = FACTS["meta"]
