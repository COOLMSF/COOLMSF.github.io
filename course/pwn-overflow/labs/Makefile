# Pwn 溢出课 · Linux x86-64 实验靶场
# 需要：gcc、binutils；可选 checksec / gdb(+pwndbg) / python3 + pwntools
CC      ?= gcc
CFLAGS  ?= -O0 -g -Wall -Wextra
SHIM    := shim-linux-asm

.PHONY: all asm clean
all: stack_demo stack_demo_canary stack_demo_execstack heap_demo

# 无 Canary、无 PIE：用来观察返回地址被直接覆盖
stack_demo: stack_demo.c
	$(CC) $(CFLAGS) -fno-stack-protector -no-pie -o $@ $<

# 开启 Canary（保留 PIE 关闭，便于只看 Canary 的影响）
stack_demo_canary: stack_demo.c
	$(CC) $(CFLAGS) -fstack-protector-all -no-pie -o $@ $<

# 额外打开可执行栈（-z execstack）：用于演示 NX 被关闭后的 shellcode 路径
stack_demo_execstack: stack_demo.c
	$(CC) $(CFLAGS) -fno-stack-protector -no-pie -z execstack -o $@ $<

# 堆溢出改写相邻 chunk 的 size 字段
heap_demo: heap_demo.c
	$(CC) $(CFLAGS) -no-pie -o $@ $<

# 在非 Linux 主机上用 clang 交叉生成 x86-64 汇编（验证栈帧布局用）
asm:
	python3 ../tools/gen_labs_asm.py

clean:
	rm -f stack_demo stack_demo_canary stack_demo_execstack heap_demo
