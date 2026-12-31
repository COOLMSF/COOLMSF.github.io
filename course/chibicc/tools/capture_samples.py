#!/usr/bin/env python3
"""实跑采样器：在 macOS 上用 open_memstream 垫片编译 chibicc，
对 4 个最小 C 程序真实执行 `chibicc -S` / `-E`，把输出写入 data/samples.json。
这些文本不是手抄的，是程序真实输出（x86-64 Linux 汇编文本，用 macOS 的 clang 编译出来的 chibicc 生成）。
"""
import json
import os
import shutil
import subprocess
import tempfile

REPO = os.path.expanduser("~/git/chibicc")
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "samples.json")

SHIM = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct { char **ptr; size_t *sizeloc; char *buf; size_t len, cap; } MSC;
static int ms_write(void *c, const char *buf, int n) {
  MSC *k = c;
  if (k->len + (size_t)n + 1 > k->cap) {
    size_t nc = (k->cap ? k->cap * 2 : 4096);
    while (nc < k->len + (size_t)n + 1) nc *= 2;
    k->buf = realloc(k->buf, nc); k->cap = nc;
  }
  memcpy(k->buf + k->len, buf, (size_t)n); k->len += (size_t)n; k->buf[k->len] = 0;
  *(k->ptr) = k->buf; *(k->sizeloc) = k->len;
  return n;
}
static int ms_close(void *c) {
  MSC *k = c;
  if (!k->buf) { k->buf = calloc(1, 1); k->cap = 1; }
  k->buf[k->len] = 0; *(k->ptr) = k->buf; *(k->sizeloc) = k->len; free(k); return 0;
}
FILE *open_memstream(char **ptr, size_t *sizeloc) {
  MSC *c = calloc(1, sizeof *c); c->ptr = ptr; c->sizeloc = sizeloc;
  *ptr = NULL; *sizeloc = 0;
  return funopen(c, NULL, ms_write, NULL, ms_close);
}
'''

SRCS = ["main.c", "tokenize.c", "preprocess.c", "parse.c", "type.c", "codegen.c",
        "hashmap.c", "strings.c", "unicode.c"]

SAMPLES = [
    ("t1", "int main() {\n  return 42;\n}\n", "-S", "空括号 main()：被当作可变参数函数，多了 __va_area__ 与 14 条寄存器保存指令"),
    ("t4", "int main(void) {\n  return 42;\n}\n", "-S", "写成 main(void)：不是可变参数，栈帧从 144 字节缩到 16"),
    ("t2", "int g = 7;\nint add(int a, int b) {\n  return a + b;\n}\nint main() {\n  return add(2, 3);\n}\n", "-S", "全局变量 + 函数调用：实参从右往左算并压栈，再弹进 rdi/rsi"),
    ("t3", "#define SQ(x) ((x)*(x))\nint v = SQ(3);\n", "-E", "预处理展开：宏替换后的 token 被原样还原成文本"),
]


def main():
    tmp = tempfile.mkdtemp(prefix="chibicc-samples-")
    try:
        for f in SRCS + ["chibicc.h"]:
            shutil.copy(os.path.join(REPO, f), tmp)
        shim = os.path.join(tmp, "_shim.c")
        open(shim, "w").write(SHIM)
        exe = os.path.join(tmp, "chibicc")
        subprocess.run(["clang", "-std=c11", "-g", "-fno-common", "-w", "-o", exe] + SRCS + [shim],
                       cwd=tmp, check=True)
        out = {}
        for name, src, mode, note in SAMPLES:
            c = os.path.join(tmp, name + ".c")
            open(c, "w").write(src)
            if mode == "-S":
                s = os.path.join(tmp, name + ".s")
                subprocess.run([exe, "-S", "-o", s, c], cwd=tmp, check=True)
                text = open(s).read()
            else:
                text = subprocess.check_output([exe, "-E", "-o", "-", c], cwd=tmp, text=True)
            text = text.replace(tmp, "/work")
            out[name] = dict(src=src, mode=mode, out=text, note=note, lines=len(text.splitlines()))
        # -### 与 --help 也顺手采一条
        c = os.path.join(tmp, "t1.c")
        p = subprocess.run([exe, "-###", "-c", "-o", "t1.o", c], cwd=tmp, capture_output=True, text=True)
        h3 = "\n".join(p.stderr.strip().splitlines()[:2]).replace(tmp, "/work")
        out["hash3"] = dict(src="", mode="-###", out=h3, rc=p.returncode,
                            note="打印 cc1 与 as 两条将执行的命令行；但 -### 打印后并不提前返回，后面照常 fork/exec（本机 macOS 的 as 不认 ELF 伪指令，故退出码非 0）",
                            lines=len(h3.splitlines()))
        p = subprocess.run([exe, "--help"], cwd=tmp, capture_output=True, text=True)
        out["help"] = dict(src="", mode="--help", out=p.stderr.strip(), rc=p.returncode, note="usage 只有一行", lines=1)

        # 实跑对照：-O2 是否改变输出（预期：逐字节相同，-O* 被忽略）
        a = subprocess.check_output([exe, "-S", "-o", "-", c], cwd=tmp, text=True)
        b = subprocess.check_output([exe, "-S", "-O2", "-o", "-", c], cwd=tmp, text=True)
        out["optO"] = dict(src="int main() {\n  return 42;\n}\n", mode="-S 对比 -S -O2",
                           out="逐字节相同" if a == b else "不同", same=(a == b),
                           note="-O* 在 parse_args 的忽略清单里：加 -O2 后生成的汇编与不加完全一致", lines=0)

        # 实跑对照：2*3+4 是否在生成期折叠
        foldc = os.path.join(tmp, "fold.c")
        open(foldc, "w").write("int main(void) {\n  return 2*3+4;\n}\n")
        fold = subprocess.check_output([exe, "-S", "-o", "-", foldc], cwd=tmp, text=True).replace(tmp, "/work")
        out["fold"] = dict(src="int main(void) {\n  return 2*3+4;\n}\n", mode="-S", out=fold,
                           note="不做常量折叠：2*3+4 仍生成 mov $4 压栈、mov $3 压栈、mov $2、imul、add 五段指令", lines=len(fold.splitlines()))

        # 实跑对照：-idirafter <dir> 单独使用（本 commit 疑似实现疏漏）
        d1 = os.path.join(tmp, "inc1")
        os.makedirs(d1, exist_ok=True)
        open(os.path.join(d1, "zz.h"), "w").write("int from_inc1;\n")
        p = subprocess.run([exe, "-idirafter", d1, "-E", "-xc", "-"], cwd=tmp, input='#include "zz.h"\n',
                           capture_output=True, text=True)
        out["idirafter"] = dict(src='#include "zz.h"\n', mode="-idirafter <dir> -E",
                                out=(p.stdout.strip() or p.stderr.strip().splitlines()[-1]).replace(tmp, "/work"),
                                rc=p.returncode,
                                note="单独给 -idirafter <dir> 找不到 dir 里的头文件：main.c 把 argv[i++]（也就是 -idirafter 这个字面量）压进列表，目录参数被吃掉了",
                                lines=1)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("OK ->", OUT)
        for k, v in out.items():
            print(f"  {k}: {v['lines']} 行")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
