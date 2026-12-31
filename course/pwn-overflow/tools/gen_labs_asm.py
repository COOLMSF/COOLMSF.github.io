#!/usr/bin/env python3
"""在非 Linux 主机上用 clang 交叉生成 stack_demo 的 x86-64 Linux 汇编。

产物：labs/build/stack_demo.s、labs/build/stack_demo_canary.s
这不是链接后的可执行文件；它只用于让「栈帧偏移」「fs:0x28 读 canary」等
结构性事实可以由脚本从真实编译产物解析，而不是手抄。
"""
from pathlib import Path
import subprocess
import sys

COURSE = Path(__file__).resolve().parent.parent
LABS = COURSE / "labs"
OUT = LABS / "build"
SHIM = LABS / "shim-linux-asm"

TARGETS = [
    ("stack_demo.s", ["-fno-stack-protector"]),
    ("stack_demo_canary.s", ["-fstack-protector-all"]),
]

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, flags in TARGETS:
        cmd = [
            "clang", "--target=x86_64-unknown-linux-gnu", "-O0",
            "-fno-pie", "-fno-asynchronous-unwind-tables", "-masm=att",
            "-I", str(SHIM), *flags, "-S", str(LABS / "stack_demo.c"),
            "-o", str(OUT / name),
        ]
        print("+", " ".join(cmd))
        subprocess.run(cmd, check=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
