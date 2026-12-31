# Pwn 溢出课 · 实验靶场（Linux x86-64）

> 仅用于本地靶场与授权教学。

## 文件

| 文件 | 作用 |
|---|---|
| `stack_demo.c` | 32 字节缓冲区 `read` 128 字节的栈溢出靶场；`win()` 是 ret2text 目标 |
| `heap_demo.c` | 越界写相邻 chunk 的 `size`，观察 glibc 的合法性检查 |
| `Makefile` | 生成无 Canary / 有 Canary / 可执行栈 / 堆溢出四种变体 |
| `exploit_stack.py` | 无 Canary 版本的 pwntools 模板（偏移来自 `build/stack_demo.s`） |
| `build/stack_demo.s` | 无 Canary 版本的 x86-64 汇编（由 `tools/gen_labs_asm.py` 生成） |
| `build/stack_demo_canary.s` | 有 Canary 版本的 x86-64 汇编（同上） |
| `shim-linux-asm/` | 仅用于非 Linux 主机交叉生成汇编的最小 libc 声明，不参与正常 Linux 编译 |

## 在 Linux 上运行

```bash
make                     # 生成四个可执行文件
checksec --file=stack_demo
./stack_demo             # 手动输入测试
python3 exploit_stack.py # 需要 pwntools
gdb ./stack_demo_canary  # 观察 fs:0x28 与 __stack_chk_fail
```

偏移速查（来自 `build/*.s`，由 `tools/scan.py` 解析）：

| 变体 | buf 起点 | Canary 距 buf | saved rbp 距 buf | ret 距 buf |
|---|---|---|---|---|
| 无 Canary (`-fno-stack-protector`) | `rbp-0x20` | 无 | 0x20 (32) | 0x28 (40) |
| 有 Canary (`-fstack-protector-all`) | `rbp-0x30` | 0x28 (40) | 0x30 (48) | 0x38 (56) |
