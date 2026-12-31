#!/usr/bin/env python3
"""课程内容：讲解文字 + 源码引用声明。结构性事实来自 data/facts.json；
本文件中的每一条引用都由 Ctx 回读原文件校验，行号不手抄。"""
from __future__ import annotations

from refs import Ctx

M35 = "glibc-2.35"
M31 = "glibc-2.31"
H2H = "how2heap"


# =========================================================================
# 1. 主流程动画（4 条路线，每条 2 种模式）
# =========================================================================
def build_flows(C: Ctx) -> list[dict]:
    f = C.facts
    a_no = f["asm"]["noCanary"]
    a_can = f["asm"]["canary"]
    p_no, p_can = a_no["path"], a_can["path"]
    l_no, l_can = a_no["layout"], a_can["layout"]

    stack_main = [
        {"title": "read 把输入写进 32 字节的 buf",
         "text": f"<code>vuln()</code> 的栈帧里，<code>buf</code> 位于 <code>rbp-0x{l_no['bufAtRbpMinus']:x}</code>，只有 32 字节；"
                 f"但 <code>read(0, buf, 128)</code> 允许写入最多 128 字节。<code>leaq</code> 把 buf 地址放进第 2 个参数 <code>rsi</code>，"
                 f"第 3 个参数 <code>edx=128</code> 是写入上限。",
         "refs": [C.course(p_no, l_no["prologue"]["bufLeaqLine"], must="leaq"),
                  C.course(p_no, l_no["readCallLine"], must="read")]},
        {"title": "前 32 字节只填满 buf",
         "text": f"输入字节 0..31 落在 <code>buf[0..31]</code> 内。此时还没有碰到任何控制数据，程序行为完全正常——"
                 f"这解释了为什么小输入不会崩溃，也说明溢出需要“足够长”的输入。",
         "refs": [C.course(p_no, l_no["prologue"]["subLine"], must="subq")]},
        {"title": "偏移 0x20..0x27：覆盖 saved rbp",
         "text": f"继续写，第 32..39 字节越过 <code>buf</code> 的末尾，踩到栈上保存的调用者帧指针 <code>saved rbp</code>。"
                 f"函数尾声 <code>popq %rbp</code> 会把这个值装回 <code>rbp</code>；本例只把它当填充，进阶用法是“栈迁移”。",
         "refs": [C.course(p_no, l_no["prologue"]["bufLeaqLine"], must="leaq"),
                  C.course(p_no, l_no["retLine"], must="retq")]},
        {"title": "偏移 0x28..0x2f：覆盖返回地址",
         "text": f"第 40..47 字节正好覆盖 <code>vuln</code> 的返回地址——<code>callq vuln</code> 时 CPU 压入栈的那个地址。"
                 f"脚本解析汇编得到：buf 到返回地址的距离是 <b>0x{l_no['retFromBuf']:x}（{l_no['retFromBuf']} 字节）</b>。",
         "refs": [C.course(p_no, l_no["retLine"], must="retq"),
                  C.course("labs/stack_demo.c", 26, must="read")]},
        {"title": "函数返回：retq 从栈顶弹出 RIP",
         "text": f"<code>vuln</code> 结尾恢复栈（<code>addq $48, %rsp</code>）、弹出 <code>rbp</code>，然后执行 <code>retq</code>。"
                 f"<code>retq</code> 会从栈顶取 8 字节写进指令指针 <code>rip</code>——我们覆盖的 8 字节于是变成下一条指令的地址。",
         "refs": [C.course(p_no, 35, must="addq"), C.course(p_no, 36, must="popq"),
                  C.course(p_no, 37, must="retq")]},
        {"title": "落到 win()：控制流被劫持",
         "text": f"如果返回地址被改成 <code>win()</code> 的地址，<code>retq</code> 之后 CPU 就开始执行 <code>win()</code>。"
                 f"因为用 <code>-no-pie</code> 编译，<code>win</code> 的地址固定；payload 就是 <code>b'A'*0x{l_no['retFromBuf']:x} + p64(win)</code>。"
                 f"这就是 <b>ret2text</b>。",
         "refs": [C.course(p_no, 6, must="win:"),
                  C.course("labs/exploit_stack.py", 18, must="sendline")]},
    ]

    stack_branch = [
        {"title": "编译器在栈上多放一个 8 字节哨兵",
         "text": f"用 <code>-fstack-protector-all</code> 重新编译后，<code>vuln</code> 的汇编多出两行："
                 f"<code>movq %fs:40, %rax</code>（从线程 TCB 读 stack guard）和 <code>movq %rax, -8(%rbp)</code>（存到 rbp-0x8）。"
                 f"同时 <code>buf</code> 移到 <code>rbp-0x{l_can['bufAtRbpMinus']:x}</code>，距 Canary <b>0x{l_can['canary']['bufToCanary']:x}（{l_can['canary']['bufToCanary']} 字节）</b>。",
         "refs": [C.course(p_can, l_can["canary"]["loadLine"], must="%fs:40"),
                  C.course(p_can, l_can["canary"]["storeLine"], must="-8(%rbp)"),
                  C.course(p_can, l_can["prologue"]["bufLeaqLine"], must="leaq")]},
        {"title": "溢出到偏移 0x28 就撞上 Canary",
         "text": f"buf 仍是 32 字节，但 buf 末尾到 Canary 之间还有 8 字节空隙；写第 40..47 字节时踩坏 Canary。"
                 f"如果不知道 Canary 的值，就无法“跨过”它去覆盖后面的 saved rbp 和返回地址。",
         "refs": [C.course(p_can, l_can["canary"]["storeLine"], must="-8(%rbp)")]},
        {"title": "函数返回前重新读取并比较",
         "text": "函数尾声再次从 <code>%fs:40</code> 读出哨兵，与栈上的副本做 <code>cmpq</code>；不相等就 <code>jne</code> 到失败分支。"
                 "注意：检查发生在 <code>leave/ret</code> 之前，所以被覆盖的返回地址还没机会生效。",
         "refs": [C.course(p_can, l_can["canary"]["epilogueReloadLine"], must="%fs:40"),
                  C.course(p_can, l_can["canary"]["epilogueCompareLine"], must="%rcx"),
                  C.course(p_can, l_can["canary"]["compareLine"], must="cmpq"),
                  C.course(p_can, l_can["canary"]["jneLine"], must="jne")]},
        {"title": "失败分支调用 __stack_chk_fail",
         "text": "比较失败后汇编调用 <code>__stack_chk_fail@PLT</code>；glibc 里的 <code>__stack_chk_fail</code> 只做一件事："
                 "<code>__fortify_fail(\"stack smashing detected\")</code>，后者循环调用 <code>__libc_message(do_abort, ...)</code> 终止程序。",
         "refs": [C.course(p_can, l_can["canary"]["failCallLine"], must="__stack_chk_fail"),
                  C.line(M35, "debug/stack_chk_fail.c", 22, must="__stack_chk_fail"),
                  C.line(M35, "debug/stack_chk_fail.c", 24, must="stack smashing detected"),
                  C.line(M35, "debug/fortify_fail.c", 26, must="__libc_message")]},
        {"title": "绕过思路：先泄漏，再原样写回",
         "text": "常见思路不是“猜”Canary，而是先通过另一个信息泄漏（越界读、格式化字符串、未初始化栈）拿到它，"
                 "再在溢出 payload 的 0x28 偏移处原样写回，之后继续覆盖 saved rbp 与返回地址。"
                 "另外，Canary 的最低字节被清为 0（见来源行），这解释了为什么字符串函数很难直接读出它。"
                 "【推断：属通用利用方法，不是 glibc 源码结论】",
         "refs": [C.line(M35, "sysdeps/generic/dl-osinfo.h", 40, must="0xff"),
                  C.span(M35, "csu/libc-start.c", 312, 314, must=["_dl_setup_stack_chk_guard", "THREAD_SET_STACK_GUARD"])],
         "basis": "推断"},
        {"title": "即使保住 Canary：NX 下改走 ret2libc / ROP",
         "text": "如果 NX 打开（栈不可执行），把返回地址指回栈上 shellcode 不再可行；改为返回到程序或 libc 里已有的函数。"
                 "64 位 System V 调用约定下第一个参数放在 <code>rdi</code>，所以典型链是："
                 "<code>pop rdi; ret</code> → <code>&amp;\"/bin/sh\"</code> → <code>system</code>（或 one-gadget）。"
                 "这要求先泄漏 libc 基址与相关地址，属于通用 ROP 技术。【推断：本课未在 Linux 上实际打通该链】",
         "refs": [C.course("labs/exploit_stack.py", 13, must="ELF")],
         "basis": "推断"},
    ]

    malloc_fast = [
        {"title": "__libc_malloc 先算 chunk 大小与桶号",
         "text": "<code>__libc_malloc(bytes)</code> 先用 <code>checked_request2size()</code> 把请求大小加上头部并对齐成 chunk 大小 <code>tbytes</code>，"
                 "再用 <code>csize2tidx(tbytes)</code> 算出 tcache 桶号 <code>tc_idx</code>。"
                 "示例：<code>malloc(0x50)</code> → <code>nb=0x60</code> → <code>tc_idx=4</code>。",
         "refs": [C.span(M35, "malloc/malloc.c", 3299, 3304, must=["checked_request2size", "csize2tidx"])]},
        {"title": "确保本线程的 tcache 已初始化",
         "text": "<code>MAYBE_INIT_TCACHE()</code> 在 <code>tcache == NULL</code> 时调用 <code>tcache_init()</code>："
                 "从 arena 申请一块 <code>sizeof(tcache_perthread_struct)</code>（0x280 字节）的内存，赋给线程局部变量 <code>tcache</code> 并清零。"
                 "所以这 0x280 字节通常位于堆的开头附近，也是“堆风水”要避开的区域。",
         "refs": [C.line(M35, "malloc/malloc.c", 3306, must="MAYBE_INIT_TCACHE"),
                  C.span(M35, "malloc/malloc.c", 3239, 3240, must="tcache_perthread_struct"),
                  C.span(M35, "malloc/malloc.c", 3263, 3264, must=["tcache =", "memset"])]},
        {"title": "tcache 命中：O(1) 弹出表头",
         "text": "如果 <code>tc_idx &lt; mp_.tcache_bins</code>（64）且 <code>tcache-&gt;counts[tc_idx] &gt; 0</code>，就调用 <code>tcache_get(tc_idx)</code>："
                 "取出链表头 <code>e</code>，把 entries 改成 <code>REVEAL_PTR(e-&gt;next)</code>（2.35 解码；2.31 直接是 <code>e-&gt;next</code>），"
                 "计数减 1，清空 <code>e-&gt;key</code>。",
         "refs": [C.span(M35, "malloc/malloc.c", 3309, 3315, must="tcache_get"),
                  C.span(M35, "malloc/malloc.c", 3191, 3199, must=["tcache_get", "REVEAL_PTR", "e->key = 0"])]},
        {"title": "返回用户指针（不经 arena 锁）",
         "text": "<code>tcache_get</code> 返回的 <code>e</code> 本身就是用户区指针（<code>chunk2mem(chunk)</code> 的结果）。"
                 "整条快路径不获取 arena 锁，也不进入 <code>_int_malloc</code>——这就是 tcache 快的原因，也是堆利用里最常被篡改的链表。",
         "refs": [C.line(M35, "malloc/malloc.c", 3314, must="return tag_new_usable"),
                  C.line(M35, "malloc/malloc.c", 3199, must="return (void *) e")]},
    ]

    malloc_slow = [
        {"title": "tcache 未命中：进入 _int_malloc",
         "text": "tcache 为空（或大小超出 64 个桶）时，代码走到 <code>_int_malloc</code>。单线程下直接传入 <code>&amp;main_arena</code>；"
                 "多线程先用 <code>arena_get()</code> 取一个 arena，失败还会换一个重试。",
         "refs": [C.span(M35, "malloc/malloc.c", 3319, 3329, must=["SINGLE_THREAD_P", "_int_malloc (&main_arena", "arena_get"])]},
        {"title": "先看 fastbin（仅小 chunk）",
         "text": "若 <code>nb &lt;= get_max_fast()</code>（默认 0x80），按 <code>fastbin_index(nb)</code> 找到 <code>fastbinsY[idx]</code>。"
                 "表头就是 victim；摘下它时用 <code>REVEAL_PTR(victim-&gt;fd)</code> 解码，并检查下一个指针是否对齐。"
                 "拿走后，若 tcache 还没满，会继续把同桶的 fastbin 块搬进 tcache（最多到 7 个）。",
         "refs": [C.span(M35, "malloc/malloc.c", 3838, 3858, must=["get_max_fast", "REVEAL_PTR (victim->fd)", "memory corruption (fast)"]),
                  C.span(M35, "malloc/malloc.c", 3863, 3883, must=["tcache_count", "tcache_put (tc_victim, tc_idx)"])]},
        {"title": "smallbin：精确尺寸，从尾部取",
         "text": "若 <code>in_smallbin_range(nb)</code>（x86-64 下 chunk &lt; 1024 字节），进入对应 small bin，取 <code>last(bin)</code> 即 <code>bin-&gt;bk</code>。"
                 "先检查 <code>bck-&gt;fd == victim</code>（否则报 “smallbin double linked list corrupted”），再摘链；同样会把剩余块搬进 tcache。",
         "refs": [C.span(M35, "malloc/malloc.c", 3901, 3913, must=["in_smallbin_range", "smallbin double linked list corrupted", "bck->fd = bin"]),
                  C.span(M35, "malloc/malloc.c", 3927, 3941, must=["tcache_put (tc_victim, tc_idx)"])]},
        {"title": "unsorted bin：给每块一次“优先录用”机会",
         "text": "从 <code>unsorted_chunks(av)-&gt;bk</code> 开始逐个检查。小块若正好是 last_remainder 且够大，就切一块返回；"
                 "若 <code>size == nb</code> 精确匹配，则优先把块放进 tcache（填满后才直接返回）；否则按尺寸归入 small/large bin。"
                 "2.35 在取块前增加了 size、next-&gt;prev_size、双向链表等多项校验。",
         "refs": [C.span(M35, "malloc/malloc.c", 3994, 4012, must=["unsorted_chunks (av)->bk", "invalid size (unsorted)", "unsorted double linked list corrupted"]),
                  C.span(M35, "malloc/malloc.c", 4058, 4071, must=["size == nb", "tcache_put (victim, tc_idx)"]),
                  C.span(M35, "malloc/malloc.c", 4087, 4097, must=["in_smallbin_range (size)", "largebin_index (size)"])]},
        {"title": "large bin 与 binmap：最佳适配 + 位图跳空",
         "text": "大请求进入 large bin，按尺寸排序查找最小的可用块；<code>binmap</code> 用位图记录哪些 bin 非空，跳过空桶。"
                 "找到后 <code>unlink_chunk</code> 摘链；剩余部分若 &lt; MINSIZE 就整块给出，否则切出 <code>nb</code> 并把余块放进 unsorted bin。",
         "refs": [C.span(M35, "malloc/malloc.c", 4256, 4260, must=["++idx", "binmap", "idx2bit"]),
                  C.line(M35, "malloc/malloc.c", 4307, must="unlink_chunk (av, victim)"),
                  C.span(M35, "malloc/malloc.c", 4318, 4345, must=["remainder = chunk_at_offset (victim, nb)", "set_foot (remainder, remainder_size)"])]},
        {"title": "使用 top chunk：从堆顶直接切",
         "text": "如果上面的 bin 都没有合适的块，就看 <code>av-&gt;top</code>。先检查 <code>size &gt; av-&gt;system_mem</code>（否则 “corrupted top size”）；"
                 "如果 top 够大（<code>size &gt;= nb + MINSIZE</code>），切出前 <code>nb</code> 字节给用户，剩下的成为新 top。",
         "refs": [C.span(M35, "malloc/malloc.c", 4369, 4388, must=["victim = av->top", "corrupted top size", "av->top = remainder"])]},
        {"title": "top 也不够：sysmalloc 向系统要内存",
         "text": "<code>sysmalloc(nb, av)</code> 走 <code>sbrk</code> 扩展主堆，或在满足条件时改用 <code>mmap</code>："
                 "当 <code>nb &gt;= mp_.mmap_threshold</code>（默认 128 KiB）且未超过 <code>n_mmaps_max</code> 时直接 mmap 并设置 M 标志。"
                 "拿到新内存后仍从 top 切分返回。",
         "refs": [C.span(M35, "malloc/malloc.c", 4405, 4410, must=["sysmalloc (nb, av)"]),
                  C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mmap_threshold", "n_mmaps_max"])]},
        {"title": "返回 chunk2mem：用户指针 = chunk + 0x10",
         "text": "最终返回给调用者的是 <code>chunk2mem(victim)</code>：在 chunk 地址上加 <code>CHUNK_HDR_SZ</code>（0x10）。"
                 "因此用户看到的指针向前 0x10 字节，就是 <code>prev_size</code> 与 <code>size</code>。",
         "refs": [C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"),
                  C.line(M35, "malloc/malloc.c", 4347, must="chunk2mem (victim)")]},
    ]

    free_fast = [
        {"title": "__libc_free：定位 chunk，mmapped 先分流",
         "text": "<code>free(NULL)</code> 直接返回；否则 <code>p = mem2chunk(mem)</code>，即用户指针减 0x10。"
                 "若 <code>chunk_is_mmapped(p)</code>（size 的 M 位为 1），走 <code>munmap_chunk</code> 释放，不进入 arena。",
         "refs": [C.span(M35, "malloc/malloc.c", 3356, 3368, must=["free(0) has no effect", "p = mem2chunk (mem)", "chunk_is_mmapped (p)"]),
                  C.span(M35, "malloc/malloc.c", 3372, 3381, must=["mmap_threshold", "munmap_chunk (p)"])]},
        {"title": "_int_free：先做合法性检查",
         "text": ">依次检查：<code>(uintptr_t)p &gt; (uintptr_t)-size</code> 或未对齐 → “free(): invalid pointer”；"
                 "<code>size &lt; MINSIZE</code> 或 size 未按 alignment 对齐 → “free(): invalid size”。"
                 "然后算出 <code>tc_idx = csize2tidx(size)</code>。这些检查正是 <code>heap_demo</code> 里改写相邻 size 后触发 abort 的原因。",
         "refs": [C.span(M35, "malloc/malloc.c", 4431, 4443, must=["free(): invalid pointer", "free(): invalid size"]),
                  C.line(M35, "malloc/malloc.c", 4449, must="csize2tidx (size)")]},
        {"title": "进 tcache：检查 key，再头插",
         "text": "当 <code>tcache != NULL</code> 且 <code>tc_idx &lt; mp_.tcache_bins</code>：如果 <code>e-&gt;key == tcache_key</code>，遍历该桶链表查重，"
                 "发现 <code>tmp == e</code> 就报 “free(): double free detected in tcache 2”。"
                 "若 <code>counts[tc_idx] &lt; mp_.tcache_count</code>（7），调用 <code>tcache_put</code>：写 <code>key</code>、"
                 "把旧表头编码后写入 <code>e-&gt;next</code>、更新 entries、计数加 1。",
         "refs": [C.span(M35, "malloc/malloc.c", 4450, 4483, must=["e->key == tcache_key", "double free detected in tcache 2", "tcache_put (p, tc_idx)"]),
                  C.span(M35, "malloc/malloc.c", 3175, 3186, must=["tcache_put (mchunkptr chunk, size_t tc_idx)", "PROTECT_PTR", "++(tcache->counts[tc_idx])"])]},
        {"title": "直接 return：快路径结束",
         "text": "<code>tcache_put(p, tc_idx); return;</code>——块留在当前线程的 tcache 中，既不合并相邻空闲块，也不进入 arena 的 bin。"
                 "这既解释了 tcache 的高性能，也解释了为什么 tcache 满之前的 double free / UAF 更“安静”。",
         "refs": [C.span(M35, "malloc/malloc.c", 4479, 4482, must=["tcache_put (p, tc_idx)", "return"])]},
    ]

    free_slow = [
        {"title": "tcache 满了：第 8 个同尺寸块继续往下走",
         "text": "如果 <code>tcache-&gt;counts[tc_idx] == mp_.tcache_count</code>（默认 7），tcache 分支不再 return，进入后续 fastbin 或普通释放路径。"
                 "所以“先填满 tcache”几乎出现在所有 fastbin/unsorted 技巧的开头。",
         "refs": [C.line(M35, "malloc/malloc.c", 4479, must="mp_.tcache_count"),
                  C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast")]},
        {"title": "fastbin 分支：小 chunk 的延迟合并站",
         "text": "若 <code>size &lt;= get_max_fast()</code>（默认 ≤ 0x80）且挨着 top 的规则未触发："
                 "先检查下一个 chunk 的 size 是否合法（否则 “free(): invalid next size (fast)”）；"
                 "再检查 <code>old == p</code>（否则 “double free or corruption (fasttop)”）；最后 <code>p-&gt;fd = PROTECT_PTR(&amp;p-&gt;fd, old); *fb = p</code> 头插。",
         "refs": [C.span(M35, "malloc/malloc.c", 4493, 4522, must=["get_max_fast", "free(): invalid next size (fast)"]),
                  C.span(M35, "malloc/malloc.c", 4538, 4541, must=["double free or corruption (fasttop)", "PROTECT_PTR (&p->fd, old)"])]},
        {"title": "普通释放：边界、top 与 inuse 检查",
         "text": "大块或 fastbin 未命中时：若 <code>p == av-&gt;top</code> → “(top)”；下一个 chunk 超出 arena → “(out)”；"
                 "若 <code>!prev_inuse(nextchunk)</code>（下一个块认为 p 已空闲）→ “(!prev)”；"
                 "下一个 chunk 的 size 非法 → “free(): invalid next size (normal)”。",
         "refs": [C.span(M35, "malloc/malloc.c", 4582, 4596, must=["double free or corruption (top)", "double free or corruption (out)", "double free or corruption (!prev)", "free(): invalid next size (normal)"])]},
        {"title": "向后合并：unlink 伪造的前一个空闲块",
         "text": "若 <code>!prev_inuse(p)</code>：读 <code>prev_size(p)</code> 回退到前一个 chunk，检查 <code>chunksize(p) == prevsize</code>（否则 “corrupted size vs. prev_size while consolidating”），"
                 "再调用 <code>unlink_chunk(av, p)</code> 把它从空闲链表摘下，并把大小加到当前块。unsafe unlink 就是攻击这一步。",
         "refs": [C.span(M35, "malloc/malloc.c", 4601, 4608, must=["if (!prev_inuse(p))", "corrupted size vs. prev_size while consolidating", "unlink_chunk (av, p)"]),
                  C.span(M35, "malloc/malloc.c", 1625, 1637, must=["unlink_chunk (mstate av, mchunkptr p)", "corrupted size vs. prev_size", "corrupted double-linked list"])]},
        {"title": "向前合并并插入 unsorted bin",
         "text": "若下一个块不是 top：若它空闲（<code>!nextinuse</code>）就 <code>unlink_chunk(nextchunk)</code> 并合并；否则清掉它的 PREV_INUSE 位。"
                 "然后把这个空闲块头插到 unsorted bin 链表：<code>p-&gt;fd = fwd; p-&gt;bk = bck; bck-&gt;fd = p; fwd-&gt;bk = p</code>；"
                 "写入前检查 <code>fwd-&gt;bk == bck</code>（否则 “free(): corrupted unsorted chunks”）。",
         "refs": [C.span(M35, "malloc/malloc.c", 4610, 4644, must=["if (!nextinuse)", "unlink_chunk (av, nextchunk)", "free(): corrupted unsorted chunks", "bck->fd = p", "set_foot"])]},
        {"title": "紧邻 top：直接并入 top，不进 unsorted",
         "text": "如果 <code>nextchunk == av-&gt;top</code>：<code>size += nextsize; set_head(p, size | PREV_INUSE); av-&gt;top = p;</code>。"
                 "被释放的块成为新的堆顶，不再挂任何 bin。",
         "refs": [C.span(M35, "malloc/malloc.c", 4652, 4656, must=["size += nextsize", "av->top = p"])]},
        {"title": "大块释放触发 fastbin 合并与 trim",
         "text": "若释放后块大小 <code>&gt;= FASTBIN_CONSOLIDATION_THRESHOLD</code>（65536）且 <code>have_fastchunks</code> 为真，才调用 <code>malloc_consolidate(av)</code> 清空 fastbins；"
                 "主 arena 若 <code>chunksize(av-&gt;top) &gt;= mp_.trim_threshold</code>（128 KiB）则 <code>systrim</code> 尝试把顶部内存还给系统。",
         "refs": [C.span(M35, "malloc/malloc.c", 4672, 4681, must=["FASTBIN_CONSOLIDATION_THRESHOLD", "malloc_consolidate(av)", "trim_threshold", "systrim(mp_.top_pad, av)"]),
                  C.line(M35, "malloc/malloc.c", 4714, must="malloc_consolidate")]},
    ]

    heap_main = [
        {"title": "准备两个同尺寸 chunk 并依次释放",
         "text": "how2heap 的 <code>tcache_poisoning.c</code>（glibc 2.31 版）：<code>a = malloc(128); b = malloc(128); free(a); free(b);</code>。"
                 "tcache 是头插，因此链表变成 <code>entries[idx] = b → a → NULL</code>。",
         "refs": [C.span(H2H, "glibc_2.31/tcache_poisoning.c", 22, 31, must=["malloc(128)", "free(a)", "free(b)", "Now the tcache list has"])]},
        {"title": "利用 UAF / 堆溢出改写 b 的 next",
         "text": "2.31 还没有 safe-linking，<code>tcache_entry.next</code> 就是明文指针；把 <code>b[0]</code> 改成目标地址 <code>&amp;stack_var</code>，"
                 "链表逻辑上变成 <code>b → &amp;stack_var</code>。",
         "refs": [C.line(H2H, "glibc_2.31/tcache_poisoning.c", 34, must="b[0] ="),
                  C.span(M31, "malloc/malloc.c", 2934, 2941, must=["tcache_get (size_t tc_idx)", "e->next"])]},
        {"title": "第一次 malloc：弹出 b，链表头变成目标",
         "text": "第一次 <code>malloc(128)</code> 命中 tcache：返回 <code>b</code>，同时 <code>tcache-&gt;entries[tc_idx] = e-&gt;next</code> —— 也就是我们写入的目标地址。"
                 "这一步本身没有任何合法性校验（2.31 的 <code>tcache_get</code> 只有取头、更新头和计数）。",
         "refs": [C.line(H2H, "glibc_2.31/tcache_poisoning.c", 37, must="1st malloc(128)"),
                  C.line(M31, "malloc/malloc.c", 3051, must="tcache_get (tc_idx)")]},
        {"title": "第二次 malloc：返回目标地址",
         "text": "<code>tcache_get</code> 直接把表头（我们的目标地址）当作 <code>tcache_entry*</code> 返回，不检查它是否在堆上；"
                 "于是 <code>malloc(128)</code> 返回 <code>&amp;stack_var</code>，程序获得指向目标区域的写权限（任意地址分配）。",
         "refs": [C.span(H2H, "glibc_2.31/tcache_poisoning.c", 40, 44, must=["2nd malloc(128)", "assert"])]},
        {"title": "收尾：把任意分配变成任意写 / 控制流劫持",
         "text": "拿到指向目标地址的指针后，写入什么由目标决定。经典目标是 2.31 中仍参与调用的 <code>__free_hook</code> / <code>__malloc_hook</code>："
                 "<code>__libc_free</code> 会先读 <code>__free_hook</code>，非空则调用它并返回。"
                 "2.35 的 NEWS 明确说这些 hook 已被移除、不再影响 glibc 功能，因此需要改找别的目标（如 exit handlers / FSOP）。"
                 "【推断：选择哪个目标属于利用策略，具体链未在本课跑通】",
         "refs": [C.span(M31, "malloc/malloc.c", 1845, 1852, must=["__free_hook", "__malloc_hook"]),
                  C.span(M31, "malloc/malloc.c", 3091, 3097, must=["__free_hook", "(*hook)(mem, RETURN_ADDRESS (0))"]),
                  C.span(M35, "NEWS", 514, 518, must=["now removed from the API", "no longer have any effect"])],
         "basis": "推断"},
    ]

    heap_safe = [
        {"title": "释放时 next 被 safe-linking 编码",
         "text": "2.35 的 <code>tcache_put</code> 不直接写旧表头，而是写 <code>PROTECT_PTR(&amp;e-&gt;next, entries[idx])</code>，"
                 "即 <code>(&amp;e-&gt;next &gt;&gt; 12) ^ 旧表头</code>。从内存里读到的 next 不再是明文指针。",
         "refs": [C.line(M35, "malloc/malloc.c", 3183, must="PROTECT_PTR"),
                  C.span(M35, "malloc/malloc.c", 349, 351, must=["PROTECT_PTR", ">> 12", "REVEAL_PTR"])]},
        {"title": "分配时解码，并检查返回地址对齐",
         "text": "<code>tcache_get</code> 用 <code>REVEAL_PTR(e-&gt;next)</code> 还原表头；并且在返回前新增检查 <code>aligned_OK(e)</code>，"
                 "不满足就报 “malloc(): unaligned tcache chunk detected”。这意味着投毒目标必须 16 字节对齐。",
         "refs": [C.line(M35, "malloc/malloc.c", 3196, must="REVEAL_PTR"),
                  C.span(M35, "malloc/malloc.c", 3194, 3195, must=["aligned_OK", "unaligned tcache chunk detected"])]},
        {"title": "要投毒，先知道 chunk 地址",
         "text": "因为编码键是 <code>&amp;e-&gt;next &gt;&gt; 12</code>，要写出能解码出 <code>target</code> 的值，必须知道 <code>e</code> 的地址。"
                 "how2heap 的 2.35 示例直接假设 <code>b</code> 的地址已知（注释写明“需要 heap leak”），然后写 "
                 "<code>b[0] = target ^ (b &gt;&gt; 12)</code>。",
         "refs": [C.span(H2H, "glibc_2.35/tcache_poisoning.c", 48, 52, must=["heap leak", "b[0] = (intptr_t)((long)target ^ (long)b >> 12)"])]},
        {"title": "第二次分配弹出目标",
         "text": "第一次 <code>malloc(128)</code> 返回 <code>b</code>，解码后表头变成 <code>target</code>；第二次 <code>malloc(128)</code> 若通过对齐检查，就返回 <code>target</code>。"
                 "与 2.31 的利用目标相同，门槛从“会写指针”变成“先泄漏堆地址”。",
         "refs": [C.span(H2H, "glibc_2.35/tcache_poisoning.c", 54, 61, must=["1st malloc(128)", "2nd malloc(128)", "assert"]),
                  C.span(M35, "malloc/malloc.c", 3309, 3315, must="tcache_get")]},
        {"title": "没有堆泄漏时：先从编码值解回明文",
         "text": "如果泄漏到的是被编码的 next，<code>decrypt_safe_linking.c</code> 给了特例：当指针与存储位置在同一页（页偏移为 0）时，"
                 "已知最低 12 位即可反推明文。它演示了 <code>free(a); free(b)</code> 后从 <code>b[0]</code> 还原 <code>a</code>。"
                 "【注意：该实验依赖页偏移已知；通用情形需要更多信息，本课未展开】",
         "refs": [C.span(H2H, "glibc_2.35/decrypt_safe_linking.c", 28, 39, must=["page-offset", "first 12 bit"]),
                  C.span(H2H, "glibc_2.35/decrypt_safe_linking.c", 44, 65, must=["free(a)", "decrypt(b[0])", "assert(plaintext == (long)a)"])]},
    ]

    return [
        {"id": "stack", "name": "栈溢出", "zh": "Stack Overflow", "color": "#c96a3b", "stage": "stack",
         "summary": "从 read 越界写，到覆盖 saved rbp 与返回地址，再到 ret2text / 保护分支。",
         "modes": [
             {"id": "main", "label": "主路径 · 无 Canary ret2text", "kind": "main",
              "hint": "6 步：输入 → 填满 buf → 覆盖 saved rbp → 覆盖 ret → retq → 跳转 win()", "steps": stack_main},
             {"id": "branch", "label": "保护分支 · Canary + NX", "kind": "slow",
              "hint": "6 步：Canary 入场 → 撞上 Canary → 比较失败 → __stack_chk_fail → 泄漏绕过 → ret2libc/ROP", "steps": stack_branch},
         ]},
        {"id": "malloc", "name": "malloc 分配", "zh": "Allocation Path", "color": "#2b7a78", "stage": "malloc",
         "summary": "__libc_malloc 如何先在 tcache 快路径返回，未命中时进入 _int_malloc 的逐级查找。",
         "modes": [
             {"id": "fast", "label": "快路径 · tcache 命中", "kind": "fast",
              "hint": "4 步：算 nb / tc_idx → 初始化 tcache → 弹出表头 → 返回用户指针", "steps": malloc_fast},
             {"id": "slow", "label": "慢路径 · _int_malloc", "kind": "slow",
              "hint": "8 步：fastbin → smallbin → unsorted → large bin/binmap → top → sysmalloc → 返回", "steps": malloc_slow},
         ]},
        {"id": "free", "name": "free 释放", "zh": "Free Path", "color": "#6a5a9c", "stage": "free",
         "summary": "free 先尝试放进本线程 tcache；满了之后才走 fastbin、合并、unsorted、top 与 trim。",
         "modes": [
             {"id": "fast", "label": "快路径 · 进入 tcache", "kind": "fast",
              "hint": "4 步：定位 chunk → 合法性检查 → 查 key / 容量 → tcache_put 后 return", "steps": free_fast},
             {"id": "slow", "label": "慢路径 · tcache 满后", "kind": "slow",
              "hint": "7 步：tcache 满 → fastbin → 边界检查 → 向后合并 → 向前合并/unsorted → 并入 top → consolidate/trim", "steps": free_slow},
         ]},
        {"id": "heapexp", "name": "堆利用", "zh": "tcache Poisoning", "color": "#a3544b", "stage": "heap",
         "summary": "把堆溢出/UAF 变成任意分配：对比 2.31 明文 next 与 2.35 safe-linking。",
         "modes": [
             {"id": "main", "label": "2.31 · 明文 next", "kind": "fast",
              "hint": "5 步：free(a), free(b) → 改 b->next → malloc 弹出 b → malloc 返回目标 → 选目标", "steps": heap_main},
             {"id": "safe", "label": "2.35 · safe-linking", "kind": "slow",
              "hint": "5 步：next 被编码 → 分配时解码+对齐检查 → 需要 heap leak → 计算编码值 → 返回目标", "steps": heap_safe},
         ]},
    ]


# =========================================================================
# 2. 数据结构浏览器
# =========================================================================
FIELD_DESC = {
    "malloc_chunk": {
        "mchunk_prev_size": "前一个 chunk 空闲时，这里保存它的 size（也就是“脚”）；当前一个 chunk 在使用中时，这 8 字节可以给前一个 chunk 的用户数据使用。",
        "mchunk_size": "本 chunk 的总大小（含 0x10 头）加上低 3 位标志：P（PREV_INUSE，0x1）、M（IS_MMAPPED，0x2）、A（NON_MAIN_ARENA，0x4）。",
        "fd": "空闲时指向下一个 chunk（双向链表）；在 tcache / fastbin 的单链表中，这里被当作 next 指针。",
        "bk": "空闲时指向上一个 chunk（双向链表）；small bin 取块时用 bin->bk 取尾部。",
        "fd_nextsize": "仅 large bin 使用：指向下一个更大的 chunk，构成跳表。",
        "bk_nextsize": "仅 large bin 使用：指向上一个更大的 chunk。",
    },
    "malloc_state": {
        "mutex": "arena 锁；多线程从同一个 arena 分配时互斥。tcache 快路径不拿这把锁。",
        "flags": "标志位：FASTCHUNKS_BIT、NONCONTIGUOUS_BIT 等（具体取值由 malloc_state 初始化与宏定义决定，本课未逐位展开）。",
        "have_fastchunks": "是否可能存在 fastbin 空闲块；只用于减少不必要的 malloc_consolidate 调用（源码注释明确说“approximate”）。",
        "fastbinsY": "10 个 fastbin 表头（NFASTBINS=10）；默认 get_max_fast()=0x80 只用到其中下标 0..6。",
        "top": "堆顶 chunk；malloc 最后从 top 切分，free 紧邻 top 时直接并入 top。",
        "last_remainder": "最近一次切分留下的余块；小请求在 unsorted 只有一个块时会优先尝试切开它。",
        "bins": "254 个指针 = 127 个 bin 的 fd/bk；bin 0 不存在，bin 1 是 unsorted，其余是 small/large bins。",
        "binmap": "位图：记录哪些 bin 非空，加速 large bin 查找（4 个 unsigned int 覆盖 128 个 bin）。",
        "next": "把所有 arena 串成链表。",
        "next_free": "空闲 arena 链表指针（受 free_list_lock 保护）。",
        "attached_threads": "挂在这个 arena 上的线程数；0 表示该 arena 在空闲链表中。",
        "system_mem": "本 arena 从系统获得的内存总量；用于边界校验（如 size > system_mem → “corrupted top size”）。",
        "max_system_mem": "system_mem 的历史最大值。",
    },
    "malloc_par": {
        "trim_threshold": "top 达到该阈值时 systrim 才考虑收缩堆（默认 128 KiB）。",
        "top_pad": "sbrk 扩容/收缩时额外保留的字节数（默认 0）。",
        "mmap_threshold": "大请求改用 mmap 的阈值（默认 128 KiB，未手动设置时会动态调整）。",
        "arena_test": "narenas 超过它之后才按核心数计算 arena 上限（64 位默认 NARENAS_FROM_NCORES(1)=8）。",
        "arena_max": "arena 数量硬上限；0 表示不直接设限。",
        "thp_pagesize": "透明大页支持（HAVE_TUNABLES 条件字段）；默认构建启用，具体值由 tunables 设置。",
        "hp_pagesize": "大页对齐页大小（HAVE_TUNABLES 条件字段）。",
        "hp_flags": "大页 mmap 标志（HAVE_TUNABLES 条件字段）。",
        "n_mmaps": "当前存活的 mmap 分配数。",
        "n_mmaps_max": "mmap 分配数上限（默认 65536）；达到后大请求也回到堆上。",
        "max_n_mmaps": "n_mmaps 历史最大值。",
        "no_dyn_threshold": "手动设置过 mmap/trim 阈值后置位，关闭动态阈值调整。",
        "mmapped_mem": "当前 mmap 分配的总字节数。",
        "max_mmapped_mem": "mmap 分配总字节数的历史最大值。",
        "sbrk_base": "sbrk 首次返回的地址（主堆起点）。",
        "tcache_bins": "启用的 tcache 桶数（默认 64，条件字段 USE_TCACHE）。",
        "tcache_max_bytes": "能进 tcache 的最大请求字节（0x408；条件字段 USE_TCACHE）。",
        "tcache_count": "每个桶的容量（默认 7；条件字段 USE_TCACHE）。",
        "tcache_unsorted_limit": "每次 malloc 从 unsorted 预填 tcache 的块数上限，0=不限制（条件字段 USE_TCACHE）。",
    },
    "tcache_entry": {
        "next": "同一 tcache 桶中的下一个 chunk（2.35 用 PROTECT_PTR 编码；2.31 为明文；覆盖它 = tcache poisoning）。",
        "key": "2.35：进程级随机数 tcache_key（uintptr_t），用于 double-free 检查；2.31：指向 tcache_perthread_struct 的指针。",
    },
    "tcache_perthread_struct": {
        "counts": "64 个 uint16_t 计数，记录每个桶当前有多少个 chunk（最多 65535，默认 7）。",
        "entries": "64 个 tcache_entry* 表头，指向每个桶的链表；整块结构 0x280 字节，位于堆上。",
    },
    "stack_frame": {
        "buf": "局部数组 char buf[32]；输入从这里开始向高地址写。",
        "padding": "编译器留下的对齐/临时槽位（本变体 8 字节，buf 末尾到 Canary 之间）。",
        "canary": "stack guard 副本：函数入口从 fs:0x28 读出并写入 rbp-0x8，返回前比较。",
        "saved_rbp": "调用者 main 的帧指针；popq %rbp 会把它装回 rbp。",
        "ret": "返回地址；retq 会把它弹出到 rip。",
    },
}


def _norm_struct(C: Ctx, key: str, title: str, kind: str, desc: str, note: str, fields_desc: dict) -> dict:
    st = C.facts["structs"][key]
    repo = st["repo"]
    fields = []
    for fld in st["fields"]:
        ref = C.line(repo, st["path"], fld["line"], must=fld["name"])
        v = {
            "name": fld["name"], "type": fld["type"], "array": fld["array"],
            "offset": fld["offset"], "size": fld["size"], "cond": fld["cond"],
            "desc": fields_desc.get(fld["name"], "未在讲解中单独展开。"),
            "ref": ref,
        }
        fields.append(v)
    return {
        "id": key, "title": title, "kind": kind, "repo": repo,
        "loc": st["loc"], "ref": C.line(repo, st["path"], st["declLine"], must=st["name"]),
        "sizeBytes": st["size"], "size": f"0x{st['size']:x}",
        "layoutBasis": st.get("layoutBasis", ""), "desc": desc, "note": note, "fields": fields,
    }


def _stack_struct(C: Ctx, variant: str, title: str, desc: str) -> dict:
    a = C.facts["asm"][variant]
    L = a["layout"]
    path = a["path"]
    fields = []
    fields.append({"name": "buf[0..31]", "type": "char[32]", "offset": 0, "size": 32,
                   "desc": FIELD_DESC["stack_frame"]["buf"], "cond": "",
                   "ref": C.course(path, L["prologue"]["bufLeaqLine"], must="leaq")})
    if L["canary"]["present"]:
        c_to = L["canary"]["bufToCanary"]
        gap = c_to - 32
        if gap > 0:
            fields.append({"name": "padding", "type": "char[]", "offset": 32, "size": gap,
                           "desc": FIELD_DESC["stack_frame"]["padding"], "cond": "",
                           "ref": C.course(path, L["canary"]["storeLine"], must="-8(%rbp)")})
        fields.append({"name": "canary", "type": "uint64_t", "offset": c_to, "size": 8,
                       "desc": FIELD_DESC["stack_frame"]["canary"], "cond": "",
                       "ref": C.course(path, L["canary"]["loadLine"], must="%fs:40")})
    fields.append({"name": "saved rbp", "type": "uint64_t", "offset": L["savedRbpFromBuf"], "size": 8,
                   "desc": FIELD_DESC["stack_frame"]["saved_rbp"], "cond": "",
                   "ref": C.course(path, L["prologue"]["movRspRbpLine"], must="%rsp, %rbp")})
    fields.append({"name": "return address", "type": "uint64_t", "offset": L["retFromBuf"], "size": 8,
                   "desc": FIELD_DESC["stack_frame"]["ret"], "cond": "",
                   "ref": C.course(path, L["retLine"], must="retq")})
    return {
        "id": f"stack_frame_{variant}", "title": title, "kind": "栈帧（由生成的汇编解析）",
        "repo": "course", "loc": path, "ref": C.course(path, L["prologue"]["pushRbpLine"], must="pushq"),
        "sizeBytes": L["retFromBuf"] + 8, "size": f"0x{L['retFromBuf'] + 8:x}",
        "layoutBasis": "偏移相对 buf 起点（不是 rbp）；x86-64，clang -O0 交叉生成汇编",
        "desc": desc,
        "note": "脚本 parse_stack_asm 从 labs/build/*.s 读取 leaq/movq/retq 指令得到偏移；编译优化级别或编译器更换后偏移可能不同。",
        "fields": fields,
    }


def build_structs(C: Ctx) -> list[dict]:
    out = [
        _norm_struct(C, "glibc-2.35:malloc_chunk", "struct malloc_chunk · chunk 头（2.35）", "chunk 头",
                     "每个 malloc 块的真实起点。返回给用户的指针是 chunk+0x10，向前 0x10 字节就是这两个 8 字节头。",
                     "字段注释取自源码行内注释；偏移由字段顺序按 x86-64 LP64 计算。", FIELD_DESC["malloc_chunk"]),
        _norm_struct(C, "glibc-2.35:malloc_state", "struct malloc_state · arena 账本（2.35）", "arena",
                     "一个 arena 的全部状态：锁、fastbins、top、last_remainder、bins、binmap、arena 链表与内存统计。",
                     "main_arena 是它的静态实例；条件字段未出现在此结构。", FIELD_DESC["malloc_state"]),
        _norm_struct(C, "glibc-2.35:malloc_par", "struct malloc_par · 全局参数（2.35）", "调参结构",
                     "mp_ 是唯一实例；保存 trim/mmap/arena/tcache 等参数。HAVE_TUNABLES 与 USE_TCACHE 是条件字段，默认构建启用。",
                     "条件字段的偏移按“默认构建启用 HAVE_TUNABLES/USE_TCACHE”连续布局计算，仅作阅读参考。", FIELD_DESC["malloc_par"]),
        _norm_struct(C, "glibc-2.35:tcache_entry", "tcache_entry · 空闲块叠加视图（2.35）", "tcache 节点",
                     "当 chunk 位于 tcache 时，用户区前 16 字节被解释为 next + key。",
                     "2.35 的 key 是进程级随机数 tcache_key；next 被 PROTECT_PTR 编码。", FIELD_DESC["tcache_entry"]),
        _norm_struct(C, "glibc-2.35:tcache_perthread_struct", "tcache_perthread_struct · 每线程 tcache（2.35）", "tcache 账本",
                     "counts[64] 与 entries[64]，共 0x280 字节；由 tcache_init() 在首次 malloc 时从 arena 申请，并清零。",
                     "tcache 是 __thread 变量，每个线程一份。", FIELD_DESC["tcache_perthread_struct"]),
        _norm_struct(C, "glibc-2.31:tcache_entry", "tcache_entry · 2.31 对照", "tcache 节点（旧版）",
                     "与 2.35 对比：next 是明文指针（无 PROTECT_PTR），key 是 struct tcache_perthread_struct *（指向 tcache 自身）。",
                     "2.31 没有安全链接；这是 2.31 上 tcache poisoning 可以直接写目标地址的原因。", FIELD_DESC["tcache_entry"]),
    ]
    out.append(_stack_struct(C, "noCanary", "栈帧（无 Canary）· 由 labs/build/stack_demo.s 解析",
                             "无 Canary 的 vuln 栈帧：buf 在 rbp-0x20，buf 后 0x20 字节是 saved rbp，再 8 字节是返回地址。"))
    out.append(_stack_struct(C, "canary", "栈帧（有 Canary）· 由 labs/build/stack_demo_canary.s 解析",
                             "开启 -fstack-protector-all 后：buf 在 rbp-0x30，Canary 在 rbp-0x8，距 buf 0x28。"))
    return out


# =========================================================================
# 3. 参数手册（精选 + 全量扫描事实）
# =========================================================================
PARAM_CRITERIA = {
    "影响大": "直接改变 chunk 尺寸、tc_idx、bin 归属、是否合并或是否走 mmap，从而影响利用原语能否成立。",
    "常调": "常见于编译选项、环境变量或 mallopt：调试、复现或改布局时会主动调整。",
    "易误解": "名字、默认值、作用域或实际触发条件容易被读错；列出来是为了纠正直觉。",
    "扫描事实": "由 tools/scan.py 自动解析出的宏、结构体与汇编偏移；不逐项写讲解，保留作核对。",
}


def build_params(C: Ctx) -> list[dict]:
    P = []

    def add(name, value, category, group, desc, impact, refs=None, source="源码明确", key=None):
        refs = refs or []
        P.append({"name": name, "value": value, "category": category, "group": group,
                  "desc": desc, "impact": impact, "refs": refs, "source": source,
                  "key": key or f"p{len(P):02d}", "order": len(P)})

    add("MINSIZE", "0x20（32 B）", "影响大", "glibc 2.35 · 常量",
        "最小 chunk 大小。request2size 会把任何请求向上取整到至少 0x20。",
        "malloc(0) / malloc(1) 也占 0x20 的 chunk；计算 heap 布局与 tcache idx 的起点。",
        [C.line(M35, "malloc/malloc.c", 1317, must="MINSIZE")])
    add("CHUNK_HDR_SZ", "0x10（16 B）", "易误解", "glibc 2.35 · 常量",
        "chunk 头是 prev_size + size 两个 8 字节字；chunk2mem 在 chunk 地址上加 0x10。",
        "用户指针向前 0x10 才是 chunk 起点；伪造 chunk 时 size 位于用户指针 - 0x8，而不是 - 0x10。",
        [C.line(M35, "malloc/malloc.c", 1300, must="CHUNK_HDR_SZ"),
         C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)")])
    add("DEFAULT_MXFAST", "0x80（128 B，chunk 大小）", "影响大", "glibc 2.35 · 常量",
        "get_max_fast() 的初始值（默认 fastbin 最大 chunk）；对应请求 ≤ 0x78。",
        "tcache 满后，size ≤ 0x80 的块进 fastbin；更大的块进入合并/unsorted 路径。",
        [C.line(M35, "malloc/malloc.c", 857, must="DEFAULT_MXFAST"),
         C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast")])
    add("MAX_FAST_SIZE", "0xa0（160 B）", "易误解", "glibc 2.35 · 常量",
        "fastbin 上限的可调上界（set_max_fast 会夹到 ≤ MAX_FAST_SIZE），不是默认值。",
        "把 M_MXFAST 调大也只能到 160 的请求；默认仍是 128 的 chunk 上限。",
        [C.line(M35, "malloc/malloc.c", 1752, must="MAX_FAST_SIZE")])
    add("TCACHE_FILL_COUNT", "7", "影响大", "glibc 2.35 · 常量",
        "每个 tcache 桶默认最多 7 个 chunk（mp_.tcache_count 初值）。",
        "第 8 个同尺寸 free 才会回落到 fastbin/unsorted；“先填满 tcache”是 almost all fastbin 技巧的前置步骤。",
        [C.line(M35, "malloc/malloc.c", 333, must="TCACHE_FILL_COUNT"),
         C.line(M35, "malloc/malloc.c", 1945, must="tcache_count = TCACHE_FILL_COUNT")])
    add("TCACHE_MAX_BINS", "64 个桶；chunk ≤ 0x410 / 请求 ≤ 0x408", "影响大", "glibc 2.35 · 常量",
        "tcache 覆盖 64 个桶；tidx2usize(63) = 0x408，对应 chunk 0x410。",
        "0x410 及以上的 chunk 永远不进 tcache，直接按 fastbin/unsorted/top 规则释放。",
        [C.span(M35, "malloc/malloc.c", 313, 315, must=["TCACHE_MAX_BINS", "MAX_TCACHE_SIZE"]),
         C.span(M35, "malloc/malloc.c", 1946, 1947, must=["tcache_bins = TCACHE_MAX_BINS", "tcache_max_bytes"])])
    add("MAX_TCACHE_COUNT", "65535（UINT16_MAX）", "易误解", "glibc 2.35 · 常量",
        "counts[] 是 uint16_t，这是通过 tunable 设置 tcache_count 时的上界；默认值仍是 7。",
        "源码注释说明该上限是为了避免 counts[] 溢出；不是默认容量。",
        [C.line(M35, "malloc/malloc.c", 337, must="MAX_TCACHE_COUNT")])
    add("DEFAULT_MMAP_THRESHOLD", "128 KiB（0x20000）", "影响大", "glibc 2.35 · 常量",
        "sysmalloc 在 nb ≥ mmap_threshold 且 n_mmaps < n_mmaps_max 时改用 mmap；未手动设置时，释放 mmapped chunk 会把阈值动态抬到该 chunk 大小。",
        "超大分配可能带 M 标志、free 时 munmap，不进入 main arena 的 bin，也不能用堆溢出关系分析。",
        [C.line(M35, "malloc/malloc.c", 1076, must="DEFAULT_MMAP_THRESHOLD"),
         C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mmap_threshold", "n_mmaps_max"]),
         C.span(M35, "malloc/malloc.c", 3372, 3379, must=["no_dyn_threshold", "mp_.mmap_threshold = chunksize (p)"])])
    add("DEFAULT_TRIM_THRESHOLD", "128 KiB", "常调", "glibc 2.35 · 常量",
        "释放大块并合并 fastbins 后，top ≥ trim_threshold 才调用 systrim 归还内存。",
        "“free 了大块内存就立刻还给系统”不成立；要看阈值与 top 大小。",
        [C.line(M35, "malloc/malloc.c", 924, must="DEFAULT_TRIM_THRESHOLD"),
         C.span(M35, "malloc/malloc.c", 4676, 4681, must=["trim_threshold", "systrim"])])
    add("DEFAULT_TOP_PAD", "0", "常调", "glibc 2.35 · 常量",
        "sbrk 扩容/收缩时额外保留的字节数；mp_.top_pad 初值。",
        "它改变 top 的余量，但默认是 0；不要把 top_pad 与 top chunk 的大小混为一谈。",
        [C.line(M35, "malloc/malloc.c", 957, must="DEFAULT_TOP_PAD")])
    add("DEFAULT_MMAP_MAX", "65536", "常调", "glibc 2.35 · 常量",
        "同时存活的 mmap 分配数上限（n_mmaps_max 初值）。",
        "达到上限后，即使超过阈值的大请求也会回到 brk 堆上。",
        [C.line(M35, "malloc/malloc.c", 1093, must="DEFAULT_MMAP_MAX")])
    add("FASTBIN_CONSOLIDATION_THRESHOLD", "65536（64 KiB）", "易误解", "glibc 2.35 · 常量",
        "只有释放合并后的大小 ≥ 64 KiB 且 have_fastchunks 为真时，_int_free 才调 malloc_consolidate。",
        "普通小 free 不会合并 fastbin；fastbin 里的块会一直“像在使用中一样”存在，直到大块释放/大请求触发 consolidate。",
        [C.line(M35, "malloc/malloc.c", 1767, must="FASTBIN_CONSOLIDATION_THRESHOLD"),
         C.span(M35, "malloc/malloc.c", 4672, 4675, must=["FASTBIN_CONSOLIDATION_THRESHOLD", "malloc_consolidate(av)"])])
    add("arena_test", "8（64 位下 NARENAS_FROM_NCORES(1)）", "易误解", "glibc 2.35 · 常量/arena.c",
        "narenas 超过 arena_test 后才按核心数计算 narenas_limit = 核心数 × 8（64 位）；它不是上限本身。",
        "单线程程序通常一直用 main_arena；多线程超过阈值后才创建新 arena。",
        [C.span(M35, "malloc/malloc.c", 1941, 1942, must=["NARENAS_FROM_NCORES", "arena_test = NARENAS_FROM_NCORES (1)"]),
         C.span(M35, "malloc/arena.c", 934, 947, must=["mp_.arena_max", "mp_.arena_test", "NARENAS_FROM_NCORES"])])
    add("arena_max", "0（不直接设限）", "常调", "glibc 2.35 · malloc_par / arena.c",
        "mp_.arena_max 非 0 时直接作为 narenas_limit；可用 M_ARENA_MAX 或 glibc.malloc.arena_max 设置。",
        "限制 arena 数可减少内存占用；对单线程利用通常不改变 main_arena 行为。",
        [C.line(M35, "malloc/malloc.c", 1881, must="arena_max"),
         C.span(M35, "malloc/arena.c", 934, 938, must=["mp_.arena_max", "narenas_limit = mp_.arena_max"]),
         C.span(M35, "elf/dl-tunables.list", 69, 74, must=["arena_max", "MALLOC_ARENA_MAX"])])
    add("tcache_unsorted_limit", "0（不限制）", "易误解", "glibc 2.35 · malloc_par",
        "每次 malloc 从 unsorted bin 最多取多少块来预填 tcache；0 表示没有限制。",
        "它不是“tcache 的容量”；容量是 tcache_count。",
        [C.line(M35, "malloc/malloc.c", 1948, must="tcache_unsorted_limit = 0"),
         C.span(M35, "malloc/malloc.c", 1914, 1916, must=["tcache_unsorted_limit"])])
    add("PROTECT_PTR / REVEAL_PTR（safe-linking）", "((pos >> 12) ^ ptr)", "影响大", "glibc 2.35 · 宏",
        "2.35 把 tcache/fastbin 的 next 与存储位置地址右移 12 位异或；REVEAL_PTR(ptr) 用 &ptr 作为 pos 再算一次。",
        "tcache poisoning / fastbin 利用不再能直接写目标地址：必须构造编码值（通常需要堆地址泄漏），且目标要 16 字节对齐。",
        [C.span(M35, "malloc/malloc.c", 349, 351, must=["PROTECT_PTR", ">> 12", "REVEAL_PTR"]),
         C.line(M35, "malloc/malloc.c", 3183, must="PROTECT_PTR"),
         C.line(M35, "malloc/malloc.c", 3196, must="REVEAL_PTR")])
    add("mallopt 参数编号", "M_MXFAST=1；M_TRIM_THRESHOLD=-1 … M_ARENA_MAX=-8", "常调", "glibc 2.35 · malloc.h",
        "mallopt 可设 trim/mmap/arena/perturb 等；M_NLBLKS/M_GRAIN/M_KEEP 在源码中标注 UNUSED。",
        "运行时调参入口；也可用 GLIBC_TUNABLES 或 MALLOC_* 环境别名。",
        [C.span(M35, "malloc/malloc.h", 120, 141, must=["M_MXFAST", "M_TRIM_THRESHOLD", "M_ARENA_MAX"])])
    add("stack_guard（Canary）", "8 字节；最低字节清 0", "易误解", "glibc 2.35 · 栈保护",
        "同一线程的所有栈帧从 fs:0x28 读同一个值；由 __libc_start_main 用 _dl_setup_stack_chk_guard(_dl_random) 初始化并清掉低字节；编译器生成的检查失败会调用 __stack_chk_fail。",
        "不是“每个函数一个随机值”；低字节为 0 使字符串函数读到它时停止，fork 子进程继承同一 canary。",
        [C.span(M35, "csu/libc-start.c", 312, 314, must=["_dl_setup_stack_chk_guard", "THREAD_SET_STACK_GUARD"]),
         C.span(M35, "sysdeps/x86_64/stackguard-macros.h", 3, 6, must=["STACK_CHK_GUARD", "%fs"]),
         C.line(M35, "sysdeps/generic/dl-osinfo.h", 40, must="0xff"),
         C.course("labs/build/stack_demo_canary.s", 36, must="%fs:40")])
    add("GLIBC_TUNABLES: glibc.malloc.*", "未设置时取源码默认值", "常调", "glibc 2.35 · dl-tunables.list",
        "tcache_count、tcache_max、tcache_unsorted_limit、mxfast、mmap_threshold、trim_threshold、top_pad、mmap_max、arena_max、arena_test 等；部分带环境别名（如 MALLOC_ARENA_MAX）。",
        "不改 glibc 源码即可改变阈值；复现不同布局时先看 tunables 是否被设置。",
        [C.span(M35, "elf/dl-tunables.list", 55, 94, must=["MALLOC_MMAP_THRESHOLD_", "tcache_count", "mxfast", "arena_max"])])
    add("NFASTBINS", "10", "易误解", "glibc 2.35 · 常量",
        "fastbinsY 数组长度 10，由 MAX_FAST_SIZE 经 fastbin_index(request2size(...)) + 1 推导。",
        "默认 get_max_fast()=0x80 只覆盖 index 0..6 共 7 个桶；数组长度不是默认可用桶数。",
        [C.span(M35, "malloc/malloc.c", 1752, 1754, must=["MAX_FAST_SIZE", "NFASTBINS"])])
    add("NBINS / NSMALLBINS", "128 / 64", "易误解", "glibc 2.35 · 常量",
        "bins 数组有 NBINS*2-2 = 254 个指针；bin 0 不存在，bin 1 是 unsorted，small bins 覆盖 chunk < 1024 B，其余为 large bins。",
        "算 bin 下标或读 arena 布局时不要把 bins 当成 128 个普通链表；bin 头是“伪装成 chunk 的 fd/bk 对”。",
        [C.span(M35, "malloc/malloc.c", 1572, 1577, must=["Bin 0 does not exist", "NBINS", "NSMALLBINS"]),
         C.line(M35, "malloc/malloc.c", 1852, must="bins[NBINS * 2 - 2]")])
    add("MALLOC_ALIGNMENT", "16 B", "影响大", "glibc 2.35 · 对齐",
        "64 位下 2*SIZE_SZ=16 且 long double 对齐为 16，因此 chunk 按 16 字节对齐；request2size 按 MALLOC_ALIGN_MASK 向上取整。",
        "tcache poisoning 的目标也要 16 字节对齐（2.35 会检查）；算偏移必须按 0x10 步进。",
        [C.span(M35, "sysdeps/generic/malloc-alignment.h", 27, 28, must=["MALLOC_ALIGNMENT", "__alignof__ (long double)"]),
         C.span(M35, "malloc/malloc.c", 1332, 1334, must=["SIZE_SZ + MALLOC_ALIGN_MASK", "~MALLOC_ALIGN_MASK"])])
    add("gcc -fstack-protector-all / -fno-stack-protector", "编译开关", "常调", "工具链（未在 glibc 源码中确认）",
        "控制编译器是否在函数出入口插入 fs:0x28 读写与比较；-all 对所有函数开启。",
        "只影响编译器生成代码；本课对应产物是 labs/build/stack_demo_canary.s 与 stack_demo.s。",
        [C.course("labs/build/stack_demo_canary.s", 36, must="%fs:40"),
         C.course("labs/build/stack_demo.s", 24, must="subq")], source="编译产物支撑（不来自 glibc 源码）")
    add("gcc -no-pie / -pie、-z execstack、-z relro -z now", "链接开关", "常调", "工具链（未在 glibc 源码中确认）",
        "分别决定 ELF 类型（EXEC/DYN）、PT_GNU_STACK 是否可执行、GOT 是否只读；这些由编译器/链接器/内核实现，glibc malloc 源码不定义。",
        "本课不把它们当作 glibc 源码事实；需要上机用 checksec/readelf 验证。",
        [], source="未在源码中确认（工具链/内核机制）")
    return P


def build_scanned_params(C: Ctx) -> list[dict]:
    """把扫描到的宏、结构体尺寸与汇编偏移作为“扫描事实”行加入参数手册。"""
    rows = []
    curated_names = {"MINSIZE", "CHUNK_HDR_SZ", "DEFAULT_MXFAST", "MAX_FAST_SIZE",
                     "TCACHE_FILL_COUNT", "TCACHE_MAX_BINS", "MAX_TCACHE_COUNT",
                     "DEFAULT_MMAP_THRESHOLD", "DEFAULT_TRIM_THRESHOLD", "DEFAULT_TOP_PAD",
                     "DEFAULT_MMAP_MAX", "FASTBIN_CONSOLIDATION_THRESHOLD", "NFASTBINS",
                     "NBINS", "NSMALLBINS", "MALLOC_ALIGNMENT"}
    for c in C.facts["constants"]:
        if c["name"] in curated_names:
            continue
        val = c.get("value")
        if val is None:
            continue
        ref = C.line(c["repo"], c["path"], c["line"], must=c["raw"].split()[0] if c["raw"] else c["name"])
        note = c.get("note", "")
        rows.append({
            "key": f"scan-const-{c['repo']}-{c['name']}-{c['line']}",
            "name": c["name"], "value": f"{val} (0x{val:x})" if isinstance(val, int) else str(val),
            "category": "扫描事实", "group": f"{c['repo']} · 常量",
            "desc": f"raw: `{c['raw']}`" + (f"；{note}" if note else ""),
            "impact": "脚本从源码解析；仅作核对，不逐项展开讲解。",
            "refs": [ref], "source": "源码明确（脚本解析）", "order": 1000 + len(rows),
        })
    # 结构体尺寸
    for key, st in C.facts["structs"].items():
        if not key.startswith("glibc-2.35:"):
            continue
        rows.append({
            "key": f"scan-size-{key}", "name": f"sizeof({st['name']})",
            "value": f"{st['size']} (0x{st['size']:x})", "category": "扫描事实",
            "group": "glibc 2.35 · 结构体尺寸",
            "desc": "按字段顺序与 x86-64 LP64 对齐规则计算（条件字段按默认构建生效）。",
            "impact": "脚本计算，不是编译器实测 sizeof；用于阅读偏移。",
            "refs": [C.line(st["repo"], st["path"], st["declLine"], must=st["name"])],
            "source": "推断（按布局规则计算）", "order": 1200 + len(rows),
        })
    # 汇编偏移
    for variant, label in [("noCanary", "无 Canary"), ("canary", "有 Canary")]:
        a = C.facts["asm"][variant]
        L = a["layout"]
        ref = C.course(a["path"], L["retLine"], must="retq")
        rows.append({
            "key": f"scan-asm-{variant}-ret", "name": f"[{label}] buf → ret 距离",
            "value": f"0x{L['retFromBuf']:x} ({L['retFromBuf']} 字节)", "category": "扫描事实",
            "group": "labs 汇编 · 栈帧偏移",
            "desc": "由 tools/scan.py 解析 leaq -N(%rbp) 与 retq 所在位置得到；见 stack_frame 结构。",
            "impact": "payload 的 padding 长度；换编译器/优化级别会变。",
            "refs": [ref], "source": "源码明确（编译产物）", "order": 1300 + len(rows),
        })
        if L["canary"]["present"]:
            rows.append({
                "key": f"scan-asm-{variant}-canary", "name": f"[{label}] buf → Canary 距离",
                "value": f"0x{L['canary']['bufToCanary']:x} ({L['canary']['bufToCanary']} 字节)",
                "category": "扫描事实", "group": "labs 汇编 · 栈帧偏移",
                "desc": "由汇编推算：buf 在 rbp-0x30、Canary 在 rbp-0x8。",
                "impact": "不知道 Canary 时溢出必踩这里；绕过需先泄漏。",
                "refs": [C.course(a["path"], L["canary"]["storeLine"], must="-8(%rbp)")],
                "source": "源码明确（编译产物）", "order": 1310 + len(rows),
            })
    return rows


# =========================================================================
# 4. 九个模块（每个模块：作用 / 关键文件 / 关键参数 / 数据流 / 动机 / 误区）
# =========================================================================
def build_modules(C: Ctx) -> list[dict]:
    M = []

    # ---------------------------------------------------------------- m1
    M.append({
        "id": "m1", "n": "01", "tag": "ARCHITECTURE / PROCESS & THREAD MODEL",
        "title": "一个进程的四块内存，和两块会被写坏的地方",
        "purpose": "先建立心智模型：ELF 进程的地址空间怎样摆放；函数调用如何塑造栈帧；<code>malloc</code> 返回的指针和 chunk 头是什么关系；为什么攻击目标总是“程序用来做决定的数据”。",
        "analogy": "把进程想成一条街：<b>栈</b>是每家店门口临时划出的卸货区——函数一进门就划一块，出门就收回，后进先出；<b>堆</b>是城郊仓库，<code>malloc</code> 按需切货箱，空闲箱挂到不同货架（bins）。<b>返回地址</b>是卸完货后司机要去的下一站地址，写在卸货区最里面；<b>chunk 头</b>是货箱上的尺寸标签。缓冲区溢出就是货堆过了界：压到邻店的路牌（saved rbp / 返回地址），或者压坏下一个货箱的标签（chunk 元数据）。",
        "definition": "x86-64 Linux 进程的虚拟地址空间从低到高通常分为：ELF 代码/只读数据（.text/.rodata）、数据段（.data/.bss）、堆（brk 向上增长）、mmap 区（libc.so、线程栈、大块 malloc）、栈（向低地址增长）。System V AMD64 调用约定：整数/指针参数依次放 <code>rdi</code>、<code>rsi</code>、<code>rdx</code>、<code>rcx</code>、<code>r8</code>、<code>r9</code>，返回值在 <code>rax</code>；<code>call</code> 把返回地址压栈，<code>ret</code> 从栈顶弹出到 <code>rip</code>；<code>-O0</code> 下 <code>rbp</code> 作帧指针，局部数组用负偏移寻址，数组向高地址越界就会撞向 saved rbp 与返回地址。堆侧：<code>malloc</code> 返回 <code>chunk+0x10</code>（<code>chunk2mem</code>），chunk 头两个 8 字节：<code>prev_size</code>、<code>size</code>（低 3 位是 A/M/P 标志）。",
        "diagram": "memoryLayout",
        "files": [
            {"label": "进程入口：_start 对齐栈后调用 __libc_start_main", "refs": [
                C.span(M35, "sysdeps/x86_64/start.S", 57, 118, must=["ENTRY (_start)", "and  $~15, %RSP_LP", "call *__libc_start_main@GOTPCREL(%rip)"]),
            ]},
            {"label": "栈帧与返回地址：实验生成的 x86-64 汇编", "refs": [
                C.span("course", "labs/build/stack_demo.s", 20, 37, must=["vuln:", "subq", "leaq\t-32(%rbp), %rsi", "read", "retq"]),
                C.span("course", "labs/build/stack_demo_canary.s", 31, 61, must=["subq\t$80, %rsp", "%fs:40", "__stack_chk_fail@PLT", "retq"]),
            ]},
            {"label": "chunk 头、用户指针与头部标志位", "refs": [
                C.span(M35, "malloc/malloc.c", 1153, 1164, must=["struct malloc_chunk {", "mchunk_prev_size", "mchunk_size", "fd_nextsize"]),
                C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"),
                C.line(M35, "malloc/malloc.c", 1310, must="mem2chunk(mem)"),
                C.span(M35, "malloc/malloc.c", 1227, 1246, must=["P (PREV_INUSE) bit", "A (NON_MAIN_ARENA)"]),
                C.span(M35, "malloc/malloc.c", 1269, 1271, must=["Chunks in fastbins are treated as allocated chunks"]),
            ]},
            {"label": "arena 与每线程 tcache 的归属", "refs": [
                C.span(M35, "malloc/malloc.c", 1830, 1852, must=["struct malloc_state", "fastbinsY[NFASTBINS]", "mchunkptr top;", "bins[NBINS * 2 - 2]"]),
                C.span(M35, "malloc/malloc.c", 1926, 1931, must=["static struct malloc_state main_arena", ".attached_threads = 1"]),
                C.span(M35, "malloc/malloc.c", 3144, 3145, must=["tcache_shutting_down", "static __thread tcache_perthread_struct *tcache = NULL"]),
            ]},
            {"label": "条件编译：USE_TCACHE 默认确实参与编译", "refs": [
                C.span(M35, "configure.ac", 311, 315, must=["experimental-malloc", "experimental_malloc=yes"]),
                C.span(M35, "malloc/Makefile", 290, 294, must=["ifeq ($(experimental-malloc),yes)", "-DUSE_TCACHE=1", "-DUSE_TCACHE=0"]),
            ]},
        ],
        "paramNames": ["MINSIZE", "CHUNK_HDR_SZ", "MALLOC_ALIGNMENT", "stack_guard（Canary）", "DEFAULT_MMAP_THRESHOLD"],
        "flow": [
            {"text": "<b>进程启动</b>：内核把 argc/argv/envp 放在初始栈顶，从 ELF 入口 <code>_start</code> 开始；<code>_start</code> 把栈按 16 字节对齐，把 <code>main</code> 地址放进 <code>rdi</code>，间接调用 <code>__libc_start_main</code>。", "refs": [C.line(M35, "sysdeps/x86_64/start.S", 89, must="and  $~15"), C.line(M35, "sysdeps/x86_64/start.S", 115, must="__libc_start_main")]},
            {"text": "<b>libc 初始化</b>：<code>__libc_start_main</code> 在早期用 <code>_dl_setup_stack_chk_guard(_dl_random)</code> 生成 canary，并通过 <code>THREAD_SET_STACK_GUARD</code> 写入线程 TCB，随后才调用 <code>main</code>。", "refs": [C.span(M35, "csu/libc-start.c", 312, 314, must=["_dl_setup_stack_chk_guard", "THREAD_SET_STACK_GUARD"])]},
            {"text": "<b>进入函数</b>：<code>main</code> 用 <code>callq vuln</code> 调用 <code>vuln</code> 时，CPU 把返回地址压到栈顶；<code>vuln</code> 执行 <code>pushq %rbp; movq %rsp,%rbp; subq $N,%rsp</code>，<code>buf</code> 就落在 <code>rbp-N</code> 附近。", "refs": [C.course("labs/build/stack_demo.s", 22, must="pushq"), C.course("labs/build/stack_demo.s", 23, must="movq\t%rsp, %rbp"), C.course("labs/build/stack_demo.s", 24, must="subq")]},
            {"text": "<b>外部字节入栈</b>：<code>leaq -32(%rbp), %rsi; movl $128, %edx; callq read</code> 把 stdin 的字节写进 <code>buf</code>；长度由 <code>edx</code> 决定，而不是 <code>buf</code> 的大小。", "refs": [C.course("labs/build/stack_demo.s", 25, must="leaq"), C.course("labs/build/stack_demo.s", 27, must="128"), C.course("labs/build/stack_demo.s", 28, must="callq\tread")]},
            {"text": "<b>函数返回</b>：<code>addq $48,%rsp</code> 释放局部空间，<code>popq %rbp</code> 恢复帧指针，<code>retq</code> 弹出栈顶 8 字节到 <code>rip</code>。", "refs": [C.course("labs/build/stack_demo.s", 35, must="addq"), C.course("labs/build/stack_demo.s", 36, must="popq"), C.course("labs/build/stack_demo.s", 37, must="retq")]},
            {"text": "<b>堆分配</b>：应用调用 <code>malloc(n)</code> → <code>__libc_malloc</code> → tcache 快路径或 <code>_int_malloc</code> → 返回 <code>chunk2mem(victim)</code>；用户写数据时，<code>mem-0x10</code> 处是 <code>prev_size</code>，<code>mem-0x8</code> 处是 <code>size</code>。", "refs": [C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"), C.span(M35, "malloc/malloc.c", 3319, 3329, must="SINGLE_THREAD_P")]},
        ],
        "why": "<p><b>为什么栈和堆要分开？</b>栈上对象的生命周期跟随函数调用，编译器在编译期就知道偏移，访问只需 <code>rbp</code> 加减立即数；堆对象的生命周期由程序员控制，大小运行时才知道，需要分配器和元数据。两种“动态决定”带来两种攻击面：栈靠覆盖返回地址改变控制流，堆靠篡改元数据改变分配器的决定。</p><p><b>为什么 chunk 头放在用户数据前面？</b>这样 <code>free(mem)</code> 只凭一个用户指针就能通过 <code>mem2chunk</code> 反推出头部，不需要额外的映射表；代价是负偏移越界写（<code>mem[-1]</code> 之类）就能改元数据，而且用户可以用“前一个 chunk 的尾部”覆盖下一个 chunk 的 <code>prev_size</code>（<code>malloc_usable_size</code> 因此比请求多出最多 8 字节）。</p><p><b>为什么 16 字节对齐？</b>x86-64 ABI 要求调用点的栈 16 字节对齐；glibc 的 <code>MALLOC_ALIGNMENT</code> 也是 16，所以 <code>request2size</code> 会把请求向上取整到 16 的倍数，再保证至少 <code>MINSIZE=0x20</code>。</p>",
        "pitfalls": [
            "<b>“栈向下增长，所以溢出向下写”</b>——栈帧向低地址扩展，但数组下标增大是向高地址写；<code>buf[32]</code> 之后紧接着是更高地址的 saved rbp、返回地址。",
            "<b>“malloc 返回 chunk 的起始地址”</b>——返回的是 <code>chunk+0x10</code>（<code>fd</code> 的位置）；<code>prev_size</code>/<code>size</code> 在返回指针之前。",
            "<b>“chunk 大小 = 请求大小”</b>——<code>malloc(0x28)</code> 得到 0x30 的 chunk；<code>malloc(0x408)</code> 是 tcache 上限，再大就进不了 tcache。",
            "<b>“read 会自己越界”</b>——<code>read</code> 严格按你给的长度写；漏洞是程序给了 128 的长度、却只准备了 32 字节的 <code>buf</code>。",
            "<b>“tcache 是全局的”</b>——<code>static __thread tcache_perthread_struct *tcache</code> 是线程局部的；跨线程 free 会落到对方线程的 tcache/arena 路径。",
        ],
    })

    # ---------------------------------------------------------------- m2
    M.append({
        "id": "m2", "n": "02", "tag": "MAIN FLOW / STEP ANIMATION",
        "title": "主流程：四条路线，从字节到控制流",
        "purpose": "把上一章的静态结构变成可执行的顺序：栈溢出如何一步步接管 RIP；<code>malloc</code>/<code>free</code> 如何切换快慢路径；堆溢出如何变成任意分配。每一步都指向固定版本源码或生成的汇编。",
        "analogy": "看动画时先抓住“谁在写、写到哪、写坏了会让谁做错误决定”：栈路线的决定者是 <code>retq</code>（它决定下一条指令地址）；堆路线的决定者是分配器（它依据 chunk 头、链表指针、<code>counts</code> 决定把哪块内存交出去）。",
        "definition": "四条路线：<b>stack</b>（栈溢出：主路径 ret2text / 保护分支 ret2libc+ROP）、<b>malloc</b>（tcache 快路径 / <code>_int_malloc</code> 慢路径）、<b>free</b>（进 tcache 快路径 / tcache 满后的 fastbin、合并、unsorted 慢路径）、<b>heapexp</b>（2.31 明文 tcache poisoning / 2.35 safe-linking）。切换路线与模式后，用“上一步 / 下一步 / 自动播放”逐步观察；播放速度可调。",
        "diagram": None,
        "extra": "<h3 class=\"sec\">先看两张输入 → 处理 → 输出卡片</h3><div class=\"cards\"><article class=\"card\"><span class=\"eyebrow\">STACK / INPUT → PROCESS → OUTPUT</span><p><b>输入</b>：stdin 的字节流，长度由 <code>read</code> 的第三个参数决定（本实验 128）。<br><b>处理</b>：CPU 按 <code>rsi</code> 指向的 <code>buf</code> 顺序写；超过 32 字节的部分落到 saved rbp，超过 40 字节的部分落到返回地址。<br><b>输出</b>：<code>retq</code> 把被覆盖的 8 字节装入 <code>rip</code>；若该值是 <code>win()</code>，控制流转移。</p></article><article class=\"card\"><span class=\"eyebrow\">HEAP / INPUT → PROCESS → OUTPUT</span><p><b>输入</b>：对已释放 tcache chunk 的再次写入（UAF/溢出），改的是用户区前 8 字节（<code>next</code>）。<br><b>处理</b>：<code>malloc</code> 从 <code>entries[tc_idx]</code> 弹出表头，并把表头更新为 <code>next</code>（2.31 明文；2.35 解码）。<br><b>输出</b>：下一次同尺寸 <code>malloc</code> 把 <code>next</code> 当成 chunk 返回——分配器的“决定”被改写了。</p></article></div>",
        "files": [
            {"label": "动画步骤引用的源码范围", "refs": [
                C.span(M35, "malloc/malloc.c", 3286, 3315, must=["__libc_malloc (size_t bytes)", "tcache_get (tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 4420, 4483, must=["_int_free", "tcache_put (p, tc_idx)"]),
                C.span(H2H, "glibc_2.31/tcache_poisoning.c", 22, 44, must=["free(a)", "b[0] =", "2nd malloc(128)"]),
                C.span(H2H, "glibc_2.35/tcache_poisoning.c", 45, 61, must=["heap leak", "2nd malloc(128)"]),
            ]},
        ],
        "paramNames": ["DEFAULT_MXFAST", "TCACHE_FILL_COUNT", "TCACHE_MAX_BINS", "FASTBIN_CONSOLIDATION_THRESHOLD", "PROTECT_PTR / REVEAL_PTR（safe-linking）"],
        "flow": [
            {"text": "<b>栈主路径</b>：<code>read</code> 写 128 字节 → 前 32 字节留在 <code>buf</code> → 0x20..0x27 覆盖 saved rbp → 0x28..0x2f 覆盖返回地址 → <code>retq</code> 跳到 <code>win</code>。", "refs": [C.course("labs/build/stack_demo.s", 37, must="retq")]},
            {"text": "<b>栈保护分支</b>：Canary 位于 <code>rbp-0x8</code>（距 buf 0x28）；溢出会踩坏它，函数尾声比较失败后调用 <code>__stack_chk_fail</code>，所以需要先泄漏再写回。", "refs": [C.course("labs/build/stack_demo_canary.s", 36, must="%fs:40"), C.course("labs/build/stack_demo_canary.s", 61, must="__stack_chk_fail")]},
            {"text": "<b>malloc 快路径</b>：<code>__libc_malloc</code> 算出 <code>tc_idx</code> 后，若 <code>counts[tc_idx] &gt; 0</code> 就 <code>tcache_get</code> 返回，不进入 <code>_int_malloc</code>。", "refs": [C.span(M35, "malloc/malloc.c", 3309, 3315, must="tcache_get")]},
            {"text": "<b>malloc 慢路径</b>：<code>_int_malloc</code> 依次尝试 fastbin → smallbin → unsorted → large bin/binmap → top → <code>sysmalloc</code>。", "refs": [C.line(M35, "malloc/malloc.c", 3838, must="get_max_fast"), C.line(M35, "malloc/malloc.c", 3901, must="in_smallbin_range"), C.line(M35, "malloc/malloc.c", 3994, must="unsorted_chunks"), C.line(M35, "malloc/malloc.c", 4369, must="av->top")]},
            {"text": "<b>free 快路径</b>：<code>_int_free</code> 通过 size 合法性检查后，若 tcache 未满就 <code>tcache_put</code> 并直接返回；满 7 个后才进入 fastbin 或合并/unsorted。", "refs": [C.span(M35, "malloc/malloc.c", 4479, 4482, must="tcache_put"), C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast")]},
            {"text": "<b>堆利用</b>：2.31 直接改 tcache 的 <code>next</code> 指向目标；2.35 的 <code>next</code> 被 <code>PROTECT_PTR</code> 编码，必须先有堆泄漏再编码 <code>target</code>。", "refs": [C.line(H2H, "glibc_2.31/tcache_poisoning.c", 34, must="b[0] ="), C.line(H2H, "glibc_2.35/tcache_poisoning.c", 50, must="b[0] ="), C.span(M35, "malloc/malloc.c", 349, 351, must="PROTECT_PTR")]},
        ],
        "why": "<p><b>为什么动画要提供快慢两种模式？</b>因为同一 API 的真实分支条件不同：<code>malloc</code> 日常绝大多数请求命中 tcache，但漏洞利用经常要构造“tcache 未命中”或“tcache 已满”的状态，才能进入 fastbin/unsorted 等路径；<code>free</code> 同理，前 7 个同尺寸块与第 8 个块走完全不同的代码。把这些阈值背下来，比背利用模板更有用。</p><p><b>为什么栈分支要单独演示 Canary？</b>Canary 的检查发生在 <code>retq</code> 之前，所以“覆盖返回地址”这个动作必须与“跨过 Canary”同时成立；理解这点才能明白为什么泄漏和写回是核心步骤。</p>",
        "pitfalls": [
            "<b>“tcache 是 malloc 的第一站，所以 free 一定进 tcache”</b>——只有 <code>tc_idx &lt; 64</code>、<code>tcache</code> 已初始化且 <code>counts &lt; 7</code> 才进；否则继续往下走。",
            "<b>“unsorted 是垃圾桶”</b>——它是“待分类区 + 优先录用区”：malloc 会先检查它，精确匹配/余块切分都可能在这里发生。",
            "<b>“fastbin 里的块已经 free 了，所以会合并”</b>——fastbin 块从分配器视角“仍像在使用中”，只有在 <code>malloc_consolidate</code>（大块释放/大请求/tcache 搬运动作等）才会合并。",
            "<b>“覆盖返回地址一定成功”</b>——有 Canary 时函数尾声会先检测并 abort；有 PIE/ASLR 时返回地址/目标函数地址不固定，需要泄漏。",
            "<b>“2.31 和 2.35 的 tcache 利用代码可以照抄”</b>——2.35 多了 <code>PROTECT_PTR</code>、<code>key</code> 随机化、分配时对齐检查；<code>__free_hook</code> 也从 2.34 起不再生效。",
        ],
    })

    # ---------------------------------------------------------------- m3
    M.append({
        "id": "m3", "n": "03", "tag": "HEAP STATE / CONFIG STORE",
        "title": "堆的“账本”：chunk、arena、bins、tcache 与参数",
        "purpose": "glibc 不靠一张全局映射表管理内存，而是把状态分散在 chunk 头、arena、空闲链表与线程本地 tcache 里。<b>堆溢出之所以能升级为任意写，就是因为这些账本和用户数据挨在一起。</b>",
        "analogy": "仓库管理员的三本账：① 每个货箱贴着标签（chunk 头里的 <code>prev_size</code>/<code>size</code>）；② 仓库分区（arena）里有 10 个临时筐（fastbins）、一个待分类区（unsorted）、几十层货架（small/large bins）和一个“堆顶余料区”（top）；③ 每个工人（线程）手边有一辆 64 格的小推车（tcache），每格最多放 7 件，拿取不用去抢仓库大门的那把锁（arena mutex）。",
        "definition": "<b>malloc_chunk</b>：空闲时 <code>fd/bk</code> 组成双向链表，large bin 还用 <code>fd_nextsize/bk_nextsize</code> 做跳表；<b>malloc_state</b>（arena）：<code>fastbinsY[10]</code>、<code>top</code>、<code>last_remainder</code>、<code>bins[254]</code>、<code>binmap[4]</code>；<b>malloc_par</b>（<code>mp_</code>）：阈值与容量；<b>tcache_perthread_struct</b>：<code>counts[64]</code> + <code>entries[64]</code>，共 0x280 字节，线程局部；<b>tcache_entry</b>：叠加在空闲 chunk 用户区上的 <code>next + key</code>。这些状态只在进程内存中存在，进程退出即消失——本课所谓“持久化”是“在进程生命周期内跨 malloc/free 保留”。",
        "diagram": "heapStructures",
        "files": [
            {"label": "四个核心结构体的定义", "refs": [
                C.span(M35, "malloc/malloc.c", 1153, 1164, must="struct malloc_chunk"),
                C.span(M35, "malloc/malloc.c", 1830, 1872, must=["struct malloc_state", "mchunkptr top;", "bins[NBINS * 2 - 2]"]),
                C.span(M35, "malloc/malloc.c", 1874, 1918, must=["struct malloc_par", "size_t tcache_count", "tcache_unsorted_limit"]),
                C.span(M35, "malloc/malloc.c", 3126, 3142, must=["typedef struct tcache_entry", "typedef struct tcache_perthread_struct", "uint16_t counts[TCACHE_MAX_BINS]"]),
            ]},
            {"label": "bins 的下标约定与 bin 头伪装", "refs": [
                C.span(M35, "malloc/malloc.c", 1552, 1577, must=["Bin 0 does not exist", "NBINS             128", "NSMALLBINS         64"]),
                C.span(M35, "malloc/malloc.c", 1540, 1543, must=["bin_at(m, i)", "offsetof (struct malloc_chunk, fd)"]),
            ]},
            {"label": "全局参数实例 mp_ 的默认值", "refs": [
                C.span(M35, "malloc/malloc.c", 1935, 1950, must=[".mmap_threshold = DEFAULT_MMAP_THRESHOLD", ".tcache_count = TCACHE_FILL_COUNT", ".tcache_bins = TCACHE_MAX_BINS", ".tcache_unsorted_limit = 0"]),
            ]},
            {"label": "tcache 的创建与线程退出时的归还", "refs": [
                C.span(M35, "malloc/malloc.c", 3235, 3265, must=["tcache_init(void)", "sizeof (tcache_perthread_struct)", "tcache = (tcache_perthread_struct *) victim", "memset (tcache, 0"]),
                C.span(M35, "malloc/malloc.c", 3202, 3231, must=["tcache_thread_shutdown", "tcache = NULL", "__libc_free (e)"]),
            ]},
            {"label": "2.31 与 2.35 的 tcache_entry 差异", "refs": [
                C.span(M31, "malloc/malloc.c", 2894, 2911, must=["typedef struct tcache_entry", "struct tcache_perthread_struct *key", "tcache_entry *entries[TCACHE_MAX_BINS]"]),
                C.span(M35, "malloc/malloc.c", 3126, 3131, must=["uintptr_t key;"]),
                C.span(M35, "malloc/malloc.c", 3147, 3148, must=["Process-wide key", "static uintptr_t tcache_key"]),
            ]},
        ],
        "paramNames": ["TCACHE_FILL_COUNT", "TCACHE_MAX_BINS", "MAX_TCACHE_COUNT", "DEFAULT_MXFAST", "MINSIZE", "DEFAULT_MMAP_THRESHOLD", "DEFAULT_TRIM_THRESHOLD", "arena_test", "arena_max", "tcache_unsorted_limit", "NBINS / NSMALLBINS"],
        "flow": [
            {"text": "首次 <code>malloc</code>：<code>MAYBE_INIT_TCACHE()</code> 发现 <code>tcache == NULL</code> → <code>tcache_init()</code> 向 arena 申请 0x280 字节 → <code>memset</code> 清零 → 之后所有小请求先查这张表。", "refs": [C.span(M35, "malloc/malloc.c", 3261, 3265, must=["tcache = (tcache_perthread_struct *) victim", "memset"])]},
            {"text": "空闲块入账：<code>free</code> 先把块挂到 tcache 桶（头插）；桶满后进 fastbin（单链头插）；再大或 fastbin 满/合并时进 unsorted bin（双向链表）；malloc 扫描时再把它们分拣到 small/large bins。", "refs": [C.line(M35, "malloc/malloc.c", 3184, must="tcache->entries[tc_idx] = e"), C.line(M35, "malloc/malloc.c", 4541, must="*fb = p"), C.line(M35, "malloc/malloc.c", 4638, must="bck->fd = p")]},
            {"text": "大块与阈值：<code>nb &gt;= mmap_threshold</code> 走 mmap（M 位）；释放 mmapped chunk 时可能在未关闭动态阈值的前提下抬高 <code>mmap_threshold</code> 与 <code>trim_threshold</code>。", "refs": [C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mmap_threshold", "n_mmaps_max"]), C.span(M35, "malloc/malloc.c", 3372, 3379, must=["no_dyn_threshold", "mp_.mmap_threshold = chunksize (p)"])]},
            {"text": "线程退出：<code>tcache_thread_shutdown()</code> 把每个桶的块逐个 <code>__libc_free</code>，再释放 <code>tcache_perthread_struct</code> 本身，让它们回到 arena 参与合并。", "refs": [C.span(M35, "malloc/malloc.c", 3218, 3231, must=["for (i = 0; i < TCACHE_MAX_BINS; ++i)", "__libc_free (e)", "__libc_free (tcache_tmp)"])]},
            {"text": "配置入口：<code>mp_</code> 初值来自宏，可被 <code>mallopt()</code> 或 <code>GLIBC_TUNABLES</code>/环境变量在启动后改写；<code>tcache_count</code> 等还参与 <code>__libc_malloc</code> 与 <code>_int_free</code> 的判断。", "refs": [C.span(M35, "malloc/malloc.c", 1935, 1950, must=".tcache_count = TCACHE_FILL_COUNT"), C.span(M35, "elf/dl-tunables.list", 81, 94, must=["tcache_max", "tcache_count", "mxfast"]), C.span(M35, "malloc/malloc.h", 133, 141, must=["M_TRIM_THRESHOLD", "M_ARENA_MAX"])]},
        ],
        "why": "<p><b>为什么用“嵌入在 chunk 里的链表”而不是外置哈希表？</b>分配器要尽量省内存、减少额外分配；空闲块的用户区本来就是空的，拿来存 <code>fd/bk</code> 不额外占空间，<code>free</code> 只需一个指针就能反推头部并找到链表位置。代价是——一旦溢出能写到空闲块的 <code>fd/bk</code> 或 <code>size</code>，就能直接操纵分配器。</p><p><b>为什么要有 tcache、fastbin、unsorted、small/large 这么多层？</b>每一层解决一个性能问题：tcache 避免多线程抢 arena 锁；fastbin 让短命小对象免去合并开销；unsorted 给刚释放的块“一次优先复用”的机会；small/large bins 提供按尺寸快速定位（small 每 bin 一个尺寸，large 用排序跳表 + binmap 位图跳过空桶）。这是“性能”在源码里的真实机制，而不是一句“glibc 分配快”。</p><p><b>为什么 tcache 是线程局部的？</b><code>static __thread tcache_perthread_struct *tcache</code> 每个线程一份，<code>__libc_malloc</code> 命中时连 arena 锁都不用拿。这带来速度，也带来一个利用细节：一个线程 <code>free</code> 的块进入它自己的 tcache，另一个线程可能看不到。</p>",
        "pitfalls": [
            "<b>bin 下标注记</b>：<code>bins[254]</code> 不是 254 个 bin，而是 127 个 bin 的 <code>fd/bk</code> 对；bin 0 不存在，bin 1 是 unsorted，small bins 共 64 个且覆盖 chunk &lt; 1024 字节。",
            "<b>“<code>tcache-&gt;counts</code> 能无限涨”</b>——每桶默认最多 7；<code>counts[]</code> 是 <code>uint16_t</code>，<code>do_set_tcache_count</code> 只接受 <code>&lt;= MAX_TCACHE_COUNT</code>（<code>UINT16_MAX</code>），更大的值会被拒绝（<code>malloc/malloc.c:5397</code>）。",
            "<b>“0x410 的块也能进 tcache”</b>——0x410 是 chunk 上限（<code>TCACHE_MAX_BINS=64</code> 覆盖到 chunk 0x410），请求上限是 0x408；0x420 起就不进 tcache。",
            "<b>“<code>mmap</code> 阈值永远 128 KiB”</b>——2.35 在释放更大的 mmapped chunk 时会动态把阈值抬高，直到达到 <code>DEFAULT_MMAP_THRESHOLD_MAX</code>；用 <code>mallopt</code> 设置 trim/top_pad/mmap_threshold/mmap_max 后 <code>no_dyn_threshold</code> 置位，才不再动态变化。",
            "<b>“结构体是持久化到磁盘的”</b>——这些账本只在进程地址空间内；崩溃或退出即消失（线程退出时 tcache 还会被主动清回 arena）。",
            "<b>条件字段</b>：<code>malloc_par</code> 里 <code>tcache_*</code> 字段包在 <code>#if USE_TCACHE</code> 中、<code>thp_pagesize</code> 等包在 <code>#if HAVE_TUNABLES</code> 中；默认构建启用它们（<code>USE_TCACHE</code> 由 <code>experimental-malloc=yes</code> 决定，见 <code>configure.ac:311-315</code>）。",
        ],
    })

    # ---------------------------------------------------------------- m4
    M.append({
        "id": "m4", "n": "04", "tag": "INPUT INTERFACE STACK / ATTACK SURFACE",
        "title": "字节从哪里进来：进程边界与分配器接口",
        "purpose": "把“对外协议栈”落到 Pwn 的现实：攻击者能控制的输入只有两类入口——<b>进程边界</b>（初始栈上的 argv/envp、stdin、socket 文件描述符）和 <b>分配器接口</b>（<code>malloc</code>/<code>free</code> 的参数与返回的内存布局）。溢出之所以成立，是某个入口把“长度”交给了外部，却把“容量”留在了内部。",
        "analogy": "园区有两道门。第一道是<b>大门</b>：货车（字节）只能从大门进——车牌（argv）、随车清单（envp）、传送带（stdin / socket fd）。第二道是<b>仓库收发窗口</b>：领料单（<code>malloc(n)</code>）只写“要 n 件”，窗口不检查你领走的箱子里后来装了什么。漏洞从来不是大门本身会造箱子，而是领了 32 件的箱子、却照着 128 件的单子往里塞。",
        "definition": "<b>进程边界（x86-64 Linux）</b>：内核把 <code>argc</code>、<code>argv</code> 指针数组、<code>envp</code> 指针数组和辅助向量放在初始栈顶；<code>_start</code> 用 <code>mov (%rsp), %esi</code> 取 <code>argc</code>、<code>mov %rsp, %rdx</code> 取 <code>argv</code>，再 <code>call __libc_start_main</code>。libc 侧的 <code>libc_start_call_main</code> 执行 <code>main (argc, argv, __environ)</code>。环境变量还会被 tunables 初始化读取：<code>GLIBC_TUNABLES</code> 里的 <code>glibc.malloc.*</code> 可在进程启动时改写 <code>mp_</code> 里的阈值。<b>分配器接口</b>：<code>malloc(bytes)</code> 经 <code>strong_alias (__libc_malloc, malloc)</code> 对应到 <code>__libc_malloc</code>，返回 <code>chunk2mem(p)</code>；<code>free(ptr)</code> 对应 <code>__libc_free</code>，用 <code>mem2chunk(mem)</code> 从用户指针反推 chunk 头。注意：TCP/IP 协议栈、socket 系统调用实现、内核 ABI 的细节<b>不在 glibc 源码中</b>，本课只用 fd 概念，不冒充源码结论。",
        "diagram": None,
        "files": [
            {"label": "进程入口：_start 从初始栈取 argc/argv 并调用 __libc_start_main", "refs": [
                C.span(M35, "sysdeps/x86_64/start.S", 57, 118, must=["ENTRY (_start)", "int argc, char *argv", "call *__libc_start_main@GOTPCREL(%rip)"]),
            ]},
            {"label": "libc 调用 main：第三个参数就是 __environ", "refs": [
                C.line(M35, "sysdeps/generic/libc_start_call_main.h", 23, must="main (argc, argv, __environ MAIN_AUXVEC_PARAM)"),
            ]},
            {"label": "环境变量配置入口：GLIBC_TUNABLES 与 glibc.malloc.*", "refs": [
                C.span(M35, "elf/dl-tunables.c", 286, 296, must=["tunable_is_name (GLIBC_TUNABLES, envname)"]),
                C.span(M35, "manual/tunables.texi", 109, 133, must=["glibc.malloc", "SUID and SGID binaries"]),
            ]},
            {"label": "分配器公开符号与内部实现：malloc/free 的别名定义", "refs": [
                C.span(M35, "malloc/malloc.c", 5909, 5910, must=["strong_alias (__libc_free, __free) strong_alias (__libc_free, free)", "strong_alias (__libc_malloc, __malloc) strong_alias (__libc_malloc, malloc)"]),
                C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"),
                C.line(M35, "malloc/malloc.c", 1310, must="mem2chunk(mem)"),
            ]},
            {"label": "靶场的输入边界：read(0, buf, 128) 读进 char buf[32]", "refs": [
                C.span("course", "labs/stack_demo.c", 20, 27, must=["char buf[32]", "read(0, buf, 128)"]),
                C.span("course", "labs/exploit_stack.py", 13, 19, must=["ELF(", "process(", "sendline("]),
            ]},
        ],
        "paramNames": ["MINSIZE", "DEFAULT_MMAP_THRESHOLD", "GLIBC_TUNABLES: glibc.malloc.*", "TCACHE_FILL_COUNT"],
        "flow": [
            {"text": "<b>入口一：初始栈</b>。<code>_start</code> 从 <code>(%rsp)</code> 读 <code>argc</code> 放进 <code>esi</code>，把 <code>%rsp</code> 当 <code>argv</code> 放进 <code>rdx</code>，把 <code>main</code> 的地址放进 <code>rdi</code>，经 GOT 间接调用 <code>__libc_start_main</code>。", "refs": [C.line(M35, "sysdeps/x86_64/start.S", 81, must="mov (%rsp), %esi"), C.line(M35, "sysdeps/x86_64/start.S", 87, must="mov %RSP_LP, %RDX_LP"), C.line(M35, "sysdeps/x86_64/start.S", 115, must="__libc_start_main")]},
            {"text": "<b>入口二：环境变量</b>。tunables 初始化逐个读取 <code>GLIBC_TUNABLES</code> 项，按名字分派到 <code>set_tcache_count</code> 等回调，把值写进 <code>mp_</code>；这些值在 <code>main</code> 之前就生效，因此会改变后面所有 <code>malloc/free</code> 的分支。", "refs": [C.line(M35, "elf/dl-tunables.c", 291, must="GLIBC_TUNABLES"), C.span(M35, "malloc/arena.c", 351, 365, must=["TUNABLE_GET (top_pad", "TUNABLE_GET (tcache_count", "TUNABLE_GET (mxfast"])]},
            {"text": "<b>进入 main</b>。libc 的启动代码执行 <code>main (argc, argv, __environ)</code>；<code>argv</code> 和 <code>envp</code> 指向的字符串同样是外部可写（对部署者/调用者而言）的输入。", "refs": [C.line(M35, "sysdeps/generic/libc_start_call_main.h", 23, must="__environ")]},
            {"text": "<b>入口三：字节流</b>。<code>read(fd, buf, n)</code> 把最多 <code>n</code> 字节从文件描述符搬进 <code>buf</code>；本课靶场里 <code>fd=0</code>（stdin），远程服务通常把已连接的 socket 描述符传进来。socket 如何建立、内核如何搬运，<b>未在 glibc 源码中确认</b>（不在本仓库范围）。", "refs": [C.line("course", "labs/build/stack_demo.s", 25, must="leaq"), C.line("course", "labs/build/stack_demo.s", 27, must="128"), C.line("course", "labs/build/stack_demo.s", 28, must="callq\tread")]},
            {"text": "<b>分配器接口</b>。<code>malloc(n)</code> 的公开符号通过 <code>strong_alias</code> 指向 <code>__libc_malloc</code>，返回值是 <code>chunk2mem(p)</code>；<code>free(ptr)</code> 指向 <code>__libc_free</code>，用 <code>mem2chunk</code> 找回 chunk 头。接口只传长度和指针，不传“内容是否可信”。", "refs": [C.span(M35, "malloc/malloc.c", 5909, 5910, must=["strong_alias (__libc_free, __free) strong_alias (__libc_free, free)", "strong_alias (__libc_malloc, malloc)"]), C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"), C.line(M35, "malloc/malloc.c", 1310, must="mem2chunk(mem)")]},
        ],
        "why": "<p><b>为什么先讲接口而不先讲利用？</b>因为每一个利用原语都对应一个“接口假设被打破”的瞬间：<code>read</code> 收到 128 字节超过 32 字节容量，是<b>长度契约</b>被打破；<code>free(p)</code> 信任 <code>p-8</code> 处的 size 和 <code>p</code> 处的 fd/bk，是<b>元数据契约</b>被打破。先认清契约签在哪，再看代码就知道该改哪几个字节。</p><p><b>为什么环境变量也算“输入接口”？</b>因为 <code>GLIBC_TUNABLES</code> 直接改 <code>mp_</code>：<code>tcache_count=0</code> 可以关掉 tcache，<code>mxfast</code> 可以改 fastbin 上限。这是源码里真实存在的路径（<code>malloc/arena.c:351-365</code>），不是猜测；同时手册也说明了 <code>glibc.malloc.check</code> 在 SUID/SGID 程序里默认禁用（<code>manual/tunables.texi:128-133</code>），说明 glibc 明确把环境变量视为需要设防的输入。",
        "pitfalls": [
            "<b>“argv 指向的字符串是 malloc 出来的”</b>——它们在初始栈上，由内核布置；glibc 只是把指针继续传下去。",
            "<b>“read 是带缓冲的 stdio 函数”</b>——<code>read</code> 直接按 fd 读，不经过 <code>FILE*</code> 缓冲；<code>stdio</code> 的缓冲是另一套机制，本题靶场把 <code>stdout</code> 关缓冲只为输出顺序直观（<code>labs/stack_demo.c:31</code>）。",
            "<b>“网络协议栈是 glibc 实现的”</b>——glibc 只提供系统调用封装与分配器；TCP/IP 在内核，本课未克隆内核源码，涉及内核的细节一律标注“未在源码中确认”。",
            "<b>“环境变量对 SUID 程序和普通程序一样有效”</b>——手册说 <code>glibc.malloc.check</code> 对 SUID/SGID 默认禁用；不同 tunable 的策略不一致，不能一概而论。",
            "<b>“malloc(0) 一定返回 NULL”</b>——按 <code>request2size</code> 的取整逻辑推断，0 字节请求会得到最小 chunk（至少 <code>MINSIZE</code>）；具体返回值未在本课实验中单独验证，标记为<b>推断</b>。",
        ],
    })

    # ---------------------------------------------------------------- m5
    M.append({
        "id": "m5", "n": "05", "tag": "EXECUTION ENGINE / RET + ALLOCATOR CORE",
        "title": "底层执行引擎：retq 与分配器核心循环",
        "purpose": "栈侧引擎是 CPU 的 <code>call</code>/<code>ret</code> 与函数尾声的 Canary 比较；堆侧引擎是 <code>_int_malloc</code> / <code>_int_free</code> 的条件判定与链表手术。看懂这两台引擎，就知道为什么“改 4 个字节”能换来一次任意地址分配。",
        "analogy": "栈引擎像<b>车站广播</b>：广播下一站（return address）来自一张纸条，纸条被换掉，乘客就去错站。Canary 像<b>纸条旁的防伪封条</b>，出门前广播员核对封条完好才发车。堆引擎像<b>仓库调度算法</b>：每次领料按固定优先级翻筐（tcache → fastbin → smallbin → unsorted → binmap → top → 向系统要地），每次归还也按优先级摆筐（tcache → fastbin → 合并 → unsorted → 并入 top）。",
        "definition": "<b>栈引擎</b>：<code>call</code> 把下一条指令地址压栈，<code>ret</code> 弹出栈顶 8 字节到 <code>rip</code>；<code>-O0</code> 函数用 <code>push %rbp; mov %rsp,%rbp; sub $N,%rsp</code> 建帧，尾声 <code>pop %rbp; ret</code>。有 Canary 时，序言把 <code>%fs:0x28</code>（TCB 里的 <code>stack_guard</code>）存到 <code>rbp-0x8</code>，尾声重新读出来 <code>cmp</code>，不等则 <code>call __stack_chk_fail@PLT</code>。<b>堆引擎</b>：<code>_int_malloc</code> 顺序为 fastbin → smallbin → unsorted → large bin（binmap）→ top → <code>sysmalloc</code>；<code>_int_free</code> 顺序为合法性检查 → tcache → fastbin → 前后向合并 → unsorted 或并入 top → 达到阈值时 <code>malloc_consolidate</code> 并可能 <code>systrim</code>。链表摘除统一走 <code>unlink_chunk</code>，它带两项一致性校验。",
        "diagram": None,
        "files": [
            {"label": "栈引擎：vuln 的无 Canary / 有 Canary 两版汇编", "refs": [
                C.span("course", "labs/build/stack_demo.s", 20, 37, must=["vuln:", "pushq\t%rbp", "leaq\t-32(%rbp), %rsi", "callq\tread", "retq"]),
                C.span("course", "labs/build/stack_demo_canary.s", 31, 61, must=["subq\t$80, %rsp", "%fs:40", "cmpq", "__stack_chk_fail@PLT", "retq"]),
            ]},
            {"label": "Canary 的生成与存放位置：dl_random 清零低字节，写入 TCB", "refs": [
                C.span(M35, "sysdeps/generic/dl-osinfo.h", 22, 48, must=["_dl_setup_stack_chk_guard", "ret.num &= ~(uintptr_t) 0xff"]),
                C.span(M35, "sysdeps/x86_64/stackguard-macros.h", 3, 6, must=["STACK_CHK_GUARD", "offsetof (tcbhead_t, stack_guard)"]),
                C.span(M35, "csu/libc-start.c", 312, 314, must=["_dl_setup_stack_chk_guard", "THREAD_SET_STACK_GUARD"]),
            ]},
            {"label": "Canary 失败路径：__stack_chk_fail → __fortify_fail → __libc_message(do_abort)", "refs": [
                C.span(M35, "debug/stack_chk_fail.c", 20, 25, must=["__stack_chk_fail (void)", "stack smashing detected"]),
                C.span(M35, "debug/fortify_fail.c", 20, 27, must=["__fortify_fail (const char *msg)", "__libc_message (do_abort"]),
            ]},
            {"label": "_int_malloc：fastbin / smallbin / unsorted / binmap / split / top / sysmalloc", "refs": [
                C.span(M35, "malloc/malloc.c", 3838, 3891, must=["get_max_fast ()", "REVEAL_PTR (victim->fd)", "tcache_put (tc_victim, tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 3901, 3948, must=["in_smallbin_range (nb)", "tcache_put (tc_victim, tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 3994, 4012, must=["unsorted_chunks (av)->bk", "malloc(): invalid size (unsorted)"]),
                C.span(M35, "malloc/malloc.c", 4058, 4071, must=["if (size == nb)", "tcache_put (victim, tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 4256, 4260, must=["av->binmap[block]"]),
                C.span(M35, "malloc/malloc.c", 4304, 4347, must=["unlink_chunk (av, victim)", "chunk2mem (victim)"]),
                C.span(M35, "malloc/malloc.c", 4369, 4388, must=["victim = av->top", "chunk2mem (victim)"]),
                C.span(M35, "malloc/malloc.c", 4405, 4410, must=["sysmalloc (nb, av)"]),
            ]},
            {"label": "_int_free：合法性检查 → tcache → fastbin → 合并 → unsorted/top → consolidate/trim", "refs": [
                C.span(M35, "malloc/malloc.c", 4431, 4443, must=["size = chunksize (p)", "free(): invalid pointer", "free(): invalid size"]),
                C.span(M35, "malloc/malloc.c", 4450, 4483, must=["tc_idx < mp_.tcache_bins", "e->key == tcache_key", "tcache_put (p, tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 4493, 4541, must=["get_max_fast ()", "double free or corruption (fasttop)", "PROTECT_PTR (&p->fd, old)"]),
                C.span(M35, "malloc/malloc.c", 4578, 4644, must=["double free or corruption (top)", "unlink_chunk (av, p)", "bck->fd = p"]),
                C.span(M35, "malloc/malloc.c", 4652, 4689, must=["av->top = p", "FASTBIN_CONSOLIDATION_THRESHOLD", "malloc_consolidate(av)", "systrim(mp_.top_pad, av)"]),
            ]},
            {"label": "unlink_chunk 的两项校验与 malloc_consolidate 的 REVEAL_PTR", "refs": [
                C.span(M35, "malloc/malloc.c", 1626, 1660, must=["unlink_chunk (mstate av, mchunkptr p)", "corrupted size vs. prev_size", "corrupted double-linked list"]),
                C.span(M35, "malloc/malloc.c", 4714, 4759, must=["malloc_consolidate(mstate av)", "REVEAL_PTR (p->fd)"]),
                C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mp_.mmap_threshold", "mp_.n_mmaps_max"]),
            ]},
        ],
        "paramNames": ["MINSIZE", "DEFAULT_MXFAST", "FASTBIN_CONSOLIDATION_THRESHOLD", "PROTECT_PTR / REVEAL_PTR（safe-linking）", "stack_guard（Canary）", "DEFAULT_MMAP_THRESHOLD"],
        "flow": [
            {"text": "<b>调用与建帧</b>：<code>callq vuln</code> 把返回地址压栈；<code>vuln</code> 执行 <code>pushq %rbp; movq %rsp, %rbp; subq $48, %rsp</code>；有 Canary 时再多两句：<code>movq %fs:40, %rax; movq %rax, -8(%rbp)</code>。", "refs": [C.course("labs/build/stack_demo.s", 22, must="pushq"), C.course("labs/build/stack_demo.s", 23, must="movq\t%rsp, %rbp"), C.course("labs/build/stack_demo.s", 24, must="subq"), C.course("labs/build/stack_demo_canary.s", 36, must="%fs:40"), C.course("labs/build/stack_demo_canary.s", 37, must="-8(%rbp)")]},
            {"text": "<b>数据写入</b>：<code>leaq -32(%rbp), %rsi; movl $128, %edx; callq read</code> 把字节写进栈帧；超过 32 字节后依次进入 saved rbp、返回地址（有 Canary 时先撞上 Canary）。", "refs": [C.course("labs/build/stack_demo.s", 25, must="leaq"), C.course("labs/build/stack_demo.s", 27, must="128"), C.course("labs/build/stack_demo.s", 28, must="callq\tread")]},
            {"text": "<b>尾声与返回</b>：无 Canary 直接 <code>addq $48, %rsp; popq %rbp; retq</code>；有 Canary 先重新 <code>movq %fs:40, %rax; cmpq -8(%rbp), %rdx; je</code>，不等则 <code>callq __stack_chk_fail@PLT</code>，而 <code>__stack_chk_fail</code> 调用 <code>__fortify_fail(\"stack smashing detected\")</code>，后者在循环里 <code>__libc_message(do_abort, ...)</code>，不返回。", "refs": [C.course("labs/build/stack_demo.s", 35, must="addq"), C.course("labs/build/stack_demo.s", 36, must="popq"), C.course("labs/build/stack_demo.s", 37, must="retq"), C.course("labs/build/stack_demo_canary.s", 54, must="cmpq"), C.course("labs/build/stack_demo_canary.s", 61, must="__stack_chk_fail@PLT"), C.line(M35, "debug/stack_chk_fail.c", 24, must="stack smashing detected"), C.line(M35, "debug/fortify_fail.c", 26, must="__libc_message (do_abort")]},
            {"text": "<b>malloc 引擎</b>：<code>_int_malloc</code> 先看 fastbin，再走 smallbin、unsorted 循环（含精确匹配与 tcache 填充）、binmap 找 large bin、切 top，都不行才 <code>sysmalloc</code>；<code>sysmalloc</code> 里 <code>nb &gt;= mp_.mmap_threshold</code> 且名额未满时走 <code>mmap</code>，否则用 <code>sbrk</code> 扩 top。", "refs": [C.line(M35, "malloc/malloc.c", 3838, must="get_max_fast ()"), C.line(M35, "malloc/malloc.c", 3901, must="in_smallbin_range (nb)"), C.line(M35, "malloc/malloc.c", 3994, must="unsorted_chunks (av)->bk"), C.line(M35, "malloc/malloc.c", 4259, must="av->binmap[block]"), C.line(M35, "malloc/malloc.c", 4369, must="victim = av->top"), C.line(M35, "malloc/malloc.c", 4407, must="sysmalloc (nb, av)"), C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mp_.mmap_threshold", "mp_.n_mmaps_max"])]},
            {"text": "<b>free 引擎</b>：先校验指针与 size，再尝试 tcache（<code>counts[tc_idx] &lt; mp_.tcache_count</code> 就 <code>tcache_put</code> 并返回）；否则 size ≤ <code>get_max_fast()</code> 进 fastbin；再否则做后向/前向合并、插入 unsorted 或并入 top；最后若 size ≥ <code>FASTBIN_CONSOLIDATION_THRESHOLD</code>，可能 <code>malloc_consolidate</code> 与 <code>systrim</code>。", "refs": [C.line(M35, "malloc/malloc.c", 4431, must="size = chunksize (p)"), C.line(M35, "malloc/malloc.c", 4479, must="mp_.tcache_count"), C.line(M35, "malloc/malloc.c", 4481, must="tcache_put (p, tc_idx)"), C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast ()"), C.line(M35, "malloc/malloc.c", 4607, must="unlink_chunk (av, p)"), C.line(M35, "malloc/malloc.c", 4638, must="bck->fd = p"), C.line(M35, "malloc/malloc.c", 4672, must="FASTBIN_CONSOLIDATION_THRESHOLD")]},
        ],
        "why": "<p><b>为什么 Canary 要放在序言/尾声而不是函数入口检查？</b>因为栈溢出发生在函数执行期间，只有在函数即将返回（控制流即将被栈上数据决定）时检查才有意义；序言存入、尾声比较，覆盖了“执行期间任何时刻写入”。存放位置选 <code>rbp-0x8</code>（帧内最高处）是因为局部数组按负偏移分配、越界写向高地址走，必然先穿过 Canary 才到 saved rbp。</p><p><b>为什么 <code>_int_malloc</code> 先翻 fastbin/smallbin 再扫 unsorted？</b>因为 fastbin/smallbin 里的块尺寸精确、结构简单、命中即返回，是最快路径；unsorted 要遍历并分拣，放进靠后。unsorted 段里对 <code>size</code>、<code>next-&gt;prev_size</code>、<code>bck-&gt;fd</code> 的连续校验（<code>malloc/malloc.c:4000-4012</code>）是 2.35 的真实检查清单，也是“为什么旧利用脚本在新版本会报 invalid size (unsorted)”的答案。</p><p><b>为什么 <code>unlink_chunk</code> 要校验 <code>fd-&gt;bk == p &amp;&amp; bk-&gt;fd == p</code>？</b>没有它，“把 p 的 fd/bk 伪造到目标地址”就能在摘链时写出两个任意指针（unsafe unlink）；有了它，伪造者必须先让目标地址附近存在互相指向的指针（如 how2heap 的 <code>unsafe_unlink.c</code> 所做），这是“机制写进源码”的安全成本，而不是一句“防住了”。</p>",
        "pitfalls": [
            "<b>“retq 会检查栈顶是不是合法地址”</b>——它只是把栈顶 8 字节装入 <code>rip</code>；跳到非法地址后的段错误来自 CPU/内核，这一步的行为<b>未在 glibc 源码中确认</b>（不归 glibc 管）。",
            "<b>“Canary 报错后程序还能继续”</b>——<code>__stack_chk_fail</code> 标注 <code>noreturn</code>，<code>__fortify_fail</code> 死循环调用 <code>__libc_message(do_abort, ...)</code>。",
            "<b>“fastbin 在 free 时立刻合并”</b>——<code>_int_free</code> 的 fastbin 分支只做头插（<code>*fb = p</code>）；合并发生在 <code>malloc_consolidate</code>，而后者只在达到阈值、大请求或 <code>mallopt</code> 等路径触发。",
            "<b>“unlink_chunk 只是摘链”</b>——它先查 <code>chunksize(p) != prev_size(next_chunk(p))</code> 与 <code>fd-&gt;bk != p || bk-&gt;fd != p</code>，不满足就 <code>malloc_printerr</code>。",
            "<b>“<code>sysmalloc</code> 总是用 brk”</b>——<code>av == NULL</code> 或 <code>nb &gt;= mp_.mmap_threshold</code> 且 <code>mp_.n_mmaps &lt; mp_.n_mmaps_max</code> 时优先 <code>sysmalloc_mmap</code>；阈值还会随大块释放动态抬高。",
            "<b>“有 Canary 只看 <code>rbp-0x8</code> 就行”</b>——不同编译器/优化级别布局不同；本课偏移全部来自 <code>labs/build/stack_demo_canary.s</code> 的指令解析，换编译器需重新生成（<code>tools/gen_labs_asm.py:26-29</code>）。",
        ],
    })

    # ---------------------------------------------------------------- m6
    M.append({
        "id": "m6", "n": "06", "tag": "FAST PATHS / ALLOCATOR ACCELERATION",
        "title": "高性能路径：tcache、fastbin、stash 与 binmap 的真实机制",
        "purpose": "把“glibc 分配快”翻译成源码里可以逐行指出来的机制：线程本地缓存免锁、单线程跳过 arena 锁、fastbin 头插 O(1)、搬运（stash）批量补货、unsorted 精确命中先填缓存、binmap 位图跳过空桶。每一条都能在 <code>malloc/malloc.c</code> 找到对应语句。",
        "analogy": "一个繁忙的零件仓库：<b>tcache</b> 是每个工人手边的 64 格推车，拿常用件不用去窗口排队；<b>fastbin</b> 是窗口旁的周转筐，只放小件、随手一丢不用登记；<b>stash</b> 是窗口发现推车空了一半，从货架上多抓几把塞进推车；<b>binmap</b> 是货架顶上的指示灯，灯不亮的货架整排跳过。",
        "definition": "<b>tcache 快路径</b>：<code>__libc_malloc</code> 先算 <code>tbytes = request2size(bytes)</code> 与 <code>tc_idx = csize2tidx(tbytes)</code>，<code>MAYBE_INIT_TCACHE()</code> 之后只要 <code>tc_idx &lt; mp_.tcache_bins &amp;&amp; tcache &amp;&amp; tcache-&gt;counts[tc_idx] &gt; 0</code>，就 <code>tcache_get(tc_idx)</code> 直接返回。<b>单线程路径</b>：<code>SINGLE_THREAD_P</code> 为真时直接调 <code>_int_malloc(&amp;main_arena, bytes)</code>，否则 <code>arena_get</code> 并在返回后解锁。<b>stash</b>：<code>_int_malloc</code> 在服务 fastbin / smallbin 请求时，如果 tcache 还没满，会把同桶里多余的块 <code>tcache_put</code> 进 tcache 而不全部返回。<b>binmap</b>：<code>BINMAPSIZE = NBINS / BITSPERMAP</code>（128 / 32 = 4 个 <code>unsigned int</code>），每个 bin 对应一位，<code>idx2block</code> / <code>idx2bit</code> 用于 O(1) 跳到下一个非空桶。",
        "diagram": None,
        "files": [
            {"label": "tcache 快路径与单线程路径：__libc_malloc", "refs": [
                C.span(M35, "malloc/malloc.c", 3296, 3325, must=["checked_request2size", "csize2tidx (tbytes)", "MAYBE_INIT_TCACHE", "tcache_get (tc_idx)", "SINGLE_THREAD_P"]),
                C.span(M35, "malloc/malloc.c", 3327, 3341, must=["arena_get (ar_ptr, bytes)", "__libc_lock_unlock (ar_ptr->mutex)"]),
            ]},
            {"label": "tcache 入桶与出桶：PROTECT_PTR 编码 next，取出时对齐检查", "refs": [
                C.span(M35, "malloc/malloc.c", 3175, 3200, must=["e->key = tcache_key", "e->next = PROTECT_PTR (&e->next, tcache->entries[tc_idx])", "tcache->entries[tc_idx] = e", "aligned_OK (e)", "REVEAL_PTR (e->next)", "e->key = 0"]),
            ]},
            {"label": "stash：服务 fastbin / smallbin 请求时把同桶余块搬进 tcache", "refs": [
                C.span(M35, "malloc/malloc.c", 3863, 3883, must=["tcache->counts[tc_idx] < mp_.tcache_count", "REVEAL_PTR (tc_victim->fd)", "tcache_put (tc_victim, tc_idx)"]),
                C.span(M35, "malloc/malloc.c", 3922, 3939, must=["tcache->counts[tc_idx] < mp_.tcache_count", "tcache_put (tc_victim, tc_idx)"]),
            ]},
            {"label": "unsorted 精确命中：先放 tcache，再继续扫描", "refs": [
                C.span(M35, "malloc/malloc.c", 4058, 4072, must=["if (size == nb)", "tcache_nb", "tcache_put (victim, tc_idx)", "return_cached = 1"]),
            ]},
            {"label": "binmap：每个 bin 一位，跳过空桶", "refs": [
                C.span(M35, "malloc/malloc.c", 1714, 1720, must=["BINMAPSHIFT", "BITSPERMAP", "BINMAPSIZE"]),
                C.span(M35, "malloc/malloc.c", 4256, 4272, must=["av->binmap[block]", "if (bit > map || bit == 0)", "++block >= BINMAPSIZE"]),
            ]},
            {"label": "加速机制的安全成本：safe-linking 与 key 查重", "refs": [
                C.span(M35, "malloc/malloc.c", 340, 351, must=["Safe-Linking", "PROTECT_PTR(pos, ptr)", "REVEAL_PTR(ptr)"]),
                C.span(M35, "malloc/malloc.c", 4452, 4459, must=["e->key == tcache_key", "This test succeeds on double free"]),
                C.span(M35, "malloc/malloc.c", 4540, 4541, must=["p->fd = PROTECT_PTR (&p->fd, old)", "*fb = p"]),
            ]},
        ],
        "paramNames": ["TCACHE_FILL_COUNT", "TCACHE_MAX_BINS", "DEFAULT_MXFAST", "PROTECT_PTR / REVEAL_PTR（safe-linking）", "NBINS / NSMALLBINS"],
        "flow": [
            {"text": "<b>第一步永远是 tcache</b>：算 <code>tc_idx</code>，查 <code>tcache-&gt;counts[tc_idx] &gt; 0</code>，命中就 <code>tcache_get</code> 返回；这一路上没有 <code>arena_get</code>、没有 <code>__libc_lock_lock</code>，这是多线程下减少锁竞争的直接原因。", "refs": [C.line(M35, "malloc/malloc.c", 3304, must="csize2tidx (tbytes)"), C.line(M35, "malloc/malloc.c", 3309, must="mp_.tcache_bins"), C.line(M35, "malloc/malloc.c", 3311, must="tcache->counts[tc_idx] > 0"), C.line(M35, "malloc/malloc.c", 3313, must="tcache_get (tc_idx)")]},
            {"text": "<b>未命中再拿 arena</b>：单线程走 <code>_int_malloc(&amp;main_arena, bytes)</code>；多线程 <code>arena_get</code> 选 arena，调用 <code>_int_malloc</code>，最后 <code>__libc_lock_unlock(ar_ptr-&gt;mutex)</code>。", "refs": [C.line(M35, "malloc/malloc.c", 3319, must="SINGLE_THREAD_P"), C.line(M35, "malloc/malloc.c", 3321, must="_int_malloc (&main_arena, bytes)"), C.line(M35, "malloc/malloc.c", 3327, must="arena_get (ar_ptr, bytes)"), C.line(M35, "malloc/malloc.c", 3340, must="__libc_lock_unlock")]},
            {"text": "<b>stash 批量补货</b>：请求 fastbin 尺寸时，若 tcache 有空间，一边取 <code>victim</code>，一边把链上后续块 <code>REVEAL_PTR</code> 解码后 <code>tcache_put</code>，直到 <code>counts[tc_idx]</code> 达到 <code>mp_.tcache_count</code> 或筐空；smallbin 分支同理。", "refs": [C.line(M35, "malloc/malloc.c", 3869, must="mp_.tcache_count"), C.line(M35, "malloc/malloc.c", 3875, must="REVEAL_PTR (tc_victim->fd)"), C.line(M35, "malloc/malloc.c", 3882, must="tcache_put (tc_victim, tc_idx)"), C.line(M35, "malloc/malloc.c", 3927, must="mp_.tcache_count"), C.line(M35, "malloc/malloc.c", 3939, must="tcache_put (tc_victim, tc_idx)")]},
            {"text": "<b>unsorted 精确命中先填缓存</b>：<code>size == nb</code> 时并不直接返回，而是 <code>tcache_put(victim, tc_idx)</code>、<code>return_cached = 1</code> 继续扫描；扫描结束后再从 tcache 里取出返回。", "refs": [C.line(M35, "malloc/malloc.c", 4058, must="if (size == nb)"), C.line(M35, "malloc/malloc.c", 4066, must="tcache_nb"), C.line(M35, "malloc/malloc.c", 4069, must="tcache_put (victim, tc_idx)"), C.line(M35, "malloc/malloc.c", 4070, must="return_cached = 1")]},
            {"text": "<b>binmap 跳桶</b>：<code>++idx</code> 后用 <code>idx2block</code> 取 <code>av-&gt;binmap[block]</code>，<code>bit</code> 大于 <code>map</code> 或为 0 说明本块已无置位，直接 <code>++block</code> 跳过整块；全空则 <code>goto use_top</code>。", "refs": [C.line(M35, "malloc/malloc.c", 4256, must="++idx"), C.line(M35, "malloc/malloc.c", 4259, must="av->binmap[block]"), C.line(M35, "malloc/malloc.c", 4265, must="if (bit > map || bit == 0)"), C.line(M35, "malloc/malloc.c", 4270, must="goto use_top")]},
            {"text": "<b>代价</b>：每次 tcache 入桶/出桶都做 <code>PROTECT_PTR</code>/<code>REVEAL_PTR</code> 的移位异或，出桶前做 <code>aligned_OK</code> 检查；<code>free</code> 命中 <code>key</code> 时还要遍历整条 tcache 链查重。安全与速度是同一段代码里的两项指标。", "refs": [C.line(M35, "malloc/malloc.c", 349, must="PROTECT_PTR(pos, ptr)"), C.line(M35, "malloc/malloc.c", 3194, must="aligned_OK (e)"), C.line(M35, "malloc/malloc.c", 3196, must="REVEAL_PTR (e->next)"), C.line(M35, "malloc/malloc.c", 4459, must="e->key == tcache_key")]},
        ],
        "why": "<p><b>为什么快路径要放在最前面、且判断条件这么短？</b>因为 <code>malloc</code> 是热路径，任何额外判断都是每次分配的固定成本；<code>__libc_malloc</code> 在进入 <code>_int_malloc</code> 之前只做“算索引、判非空、取出”三步（<code>malloc/malloc.c:3299-3315</code>），把最复杂的合并、分拣全部留在未命中后才执行。</p><p><b>为什么 stash 要把块搬进 tcache，而不是直接留在 bin 里？</b>因为下一次 <code>malloc</code> 八成还是同一尺寸：把一批块预先放进线程本地的 tcache，后续请求都走无锁快路径；这是用“一次多搬几块”换“后续多次免锁”的权衡。</p><p><b>为什么还要 binmap 位图？</b>large bins 有 63 个且多数为空；没有位图时找块要逐个检查 <code>bins</code> 的链表头，有位图后可以按 32 个 bin 一组跳过整块空区，把“找不到”的路径成本从线性降为常数级。</p>",
        "pitfalls": [
            "<b>“tcache 里的块同时还在 fastbin 里”</b>——不会：<code>_int_free</code> 的 tcache 分支成功就 <code>return</code>，否则才走 fastbin（<code>malloc/malloc.c:4479-4484</code>）。",
            "<b>“fastbin 的 fd 是明文指针”</b>——2.35 的 fastbin 也用了 safe-linking：入桶写 <code>PROTECT_PTR(&amp;p-&gt;fd, old)</code>（<code>:4540</code>），出桶读 <code>REVEAL_PTR(victim-&gt;fd)</code>（<code>:3851</code>）；2.31 才是明文。",
            "<b>“stash 只发生在 fastbin”</b>——smallbin 分配时也会把同桶余块搬进 tcache（<code>:3922-3939</code>）；unsorted 精确命中会先填 tcache（<code>:4058-4071</code>）。",
            "<b>“binmap 一位对应一个字节大小”</b>——一位对应一个 bin 下标；<code>BINMAPSHIFT=5</code> 表示每 32 个 bin 塞进一个 32 位 map 字，<code>BINMAPSIZE=4</code>。",
            "<b>“tcache 命中路径没有任何检查”</b>——有对齐检查（<code>:3194</code>）与解码（<code>:3196</code>）；这也是 2.35 下“随手把 next 改成任意地址”会触发 <code>malloc(): unaligned tcache chunk detected</code> 的原因。",
        ],
    })

    # ---------------------------------------------------------------- m7
    M.append({
        "id": "m7", "n": "07", "tag": "RESOURCE CONTROL / TUNING & LIMITS",
        "title": "资源控制：用阈值、容量与 arena 上限调节分配行为",
        "purpose": "glibc 把资源策略集中写在 <code>struct malloc_par mp_</code> 里：tcache 每桶容量与覆盖范围、fastbin 上限、mmap/trim/top_pad 阈值、arena 数量上限、合并触发阈值。这些字段初值来自宏，运行期可由 <code>mallopt</code> 或 <code>GLIBC_TUNABLES</code> 改写；理解它们，才能控制实验条件或复现旧版本行为。",
        "analogy": "分配器是仓库的<b>调度规则牌</b>：<code>tcache_count</code> 是每辆推车每格最多放几件；<code>mxfast</code> 是周转筐能装多大件；<code>mmap_threshold</code> 是“超过这个体积就别进仓库，直接租临时地”；<code>trim_threshold</code> 是“仓库空到多少就把地还给房东”；<code>arena_max</code> 是最多开几个收银台。规则牌可以开局前设定（环境变量），也可以营业中改（<code>mallopt</code>）。",
        "definition": "<b>默认值</b>：<code>DEFAULT_MXFAST = 64 * SIZE_SZ / 4</code>（64 位下 128 B）；<code>DEFAULT_TRIM_THRESHOLD = 128 * 1024</code>；<code>DEFAULT_TOP_PAD = 0</code>；<code>DEFAULT_MMAP_THRESHOLD = DEFAULT_MMAP_THRESHOLD_MIN = 128 * 1024</code>；<code>DEFAULT_MMAP_THRESHOLD_MAX</code> 在 64 位下另有取值；<code>DEFAULT_MMAP_MAX = 65536</code>；<code>FASTBIN_CONSOLIDATION_THRESHOLD = 65536UL</code>。<b>接口</b>：<code>mallopt(int param_number, int value)</code> 的公开编号见 <code>malloc/malloc.h</code>（<code>M_MXFAST</code>、<code>M_TRIM_THRESHOLD</code>、<code>M_TOP_PAD</code>、<code>M_MMAP_THRESHOLD</code>、<code>M_MMAP_MAX</code>、<code>M_ARENA_TEST</code>、<code>M_ARENA_MAX</code> 等）；<code>GLIBC_TUNABLES</code> 的 <code>glibc.malloc.*</code> 名称在 <code>elf/dl-tunables.list</code> 声明，经 <code>TUNABLE_GET</code> 在 <code>ptmalloc_init</code> 里分派到 <code>do_set_*</code>。",
        "diagram": None,
        "files": [
            {"label": "默认值所在：malloc_par 字段与 mp_ 初值", "refs": [
                C.span(M35, "malloc/malloc.c", 1874, 1918, must=["struct malloc_par", "size_t tcache_count", "tcache_unsorted_limit"]),
                C.span(M35, "malloc/malloc.c", 1935, 1950, must=[".mmap_threshold = DEFAULT_MMAP_THRESHOLD", ".tcache_count = TCACHE_FILL_COUNT", ".tcache_unsorted_limit = 0"]),
            ]},
            {"label": "宏默认值：mxfast / trim / top_pad / mmap / n_mmaps_max / 合并阈值", "refs": [
                C.line(M35, "malloc/malloc.c", 857, must="DEFAULT_MXFAST"),
                C.line(M35, "malloc/malloc.c", 924, must="DEFAULT_TRIM_THRESHOLD"),
                C.line(M35, "malloc/malloc.c", 957, must="DEFAULT_TOP_PAD"),
                C.line(M35, "malloc/malloc.c", 966, must="DEFAULT_MMAP_THRESHOLD_MIN"),
                C.line(M35, "malloc/malloc.c", 975, must="DEFAULT_MMAP_THRESHOLD_MAX"),
                C.line(M35, "malloc/malloc.c", 1076, must="DEFAULT_MMAP_THRESHOLD"),
                C.line(M35, "malloc/malloc.c", 1093, must="DEFAULT_MMAP_MAX"),
                C.line(M35, "malloc/malloc.c", 1767, must="FASTBIN_CONSOLIDATION_THRESHOLD"),
                C.line(M35, "malloc/malloc.c", 333, must="TCACHE_FILL_COUNT"),
                C.line(M35, "malloc/malloc.c", 337, must="MAX_TCACHE_COUNT"),
            ]},
            {"label": "mallopt 入口与 setter：先合并，再 switch 改写 mp_", "refs": [
                C.span(M35, "malloc/malloc.c", 5450, 5513, must=["__libc_mallopt (int param_number, int value)", "malloc_consolidate (av)", "case M_MXFAST:", "case M_ARENA_MAX:", "return res;"]),
                C.span(M35, "malloc/malloc.c", 5310, 5338, must=["do_set_trim_threshold", "do_set_top_pad", "do_set_mmap_threshold", "mp_.no_dyn_threshold = 1"]),
                C.span(M35, "malloc/malloc.c", 5382, 5426, must=["do_set_tcache_max", "do_set_tcache_count", "value <= MAX_TCACHE_COUNT", "do_set_mxfast", "value <= MAX_FAST_SIZE", "set_max_fast (value)"]),
                C.span(M35, "malloc/malloc.c", 5384, 5391, must=["mp_.tcache_bins = csize2tidx (request2size(value)) + 1"]),
            ]},
            {"label": "公开参数编号与 tunables 声明", "refs": [
                C.span(M35, "malloc/malloc.h", 120, 141, must=["M_MXFAST", "M_TRIM_THRESHOLD", "M_ARENA_TEST", "M_ARENA_MAX"]),
                C.span(M35, "elf/dl-tunables.list", 55, 94, must=["arena_max", "arena_test", "tcache_max", "tcache_count", "mxfast"]),
                C.span(M35, "malloc/arena.c", 351, 365, must=["TUNABLE_GET (top_pad", "TUNABLE_GET (tcache_count", "TUNABLE_GET (mxfast"]),
            ]},
            {"label": "阈值在何处被读取：tcache_count / get_max_fast / mmap / 合并 / arena 上限", "refs": [
                C.line(M35, "malloc/malloc.c", 4479, must="mp_.tcache_count"),
                C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast ()"),
                C.span(M35, "malloc/malloc.c", 2579, 2581, must=["mp_.mmap_threshold", "mp_.n_mmaps_max"]),
                C.span(M35, "malloc/malloc.c", 3372, 3381, must=["no_dyn_threshold", "mp_.mmap_threshold = chunksize (p)", "mp_.trim_threshold = 2 * mp_.mmap_threshold"]),
                C.span(M35, "malloc/malloc.c", 4672, 4689, must=["FASTBIN_CONSOLIDATION_THRESHOLD", "malloc_consolidate(av)", "mp_.trim_threshold"]),
                C.span(M35, "malloc/arena.c", 934, 959, must=["mp_.arena_max != 0", "narenas > mp_.arena_test", "NARENAS_FROM_NCORES (n)"]),
            ]},
        ],
        "paramNames": ["TCACHE_FILL_COUNT", "MAX_TCACHE_COUNT", "DEFAULT_MXFAST", "MAX_FAST_SIZE", "DEFAULT_MMAP_THRESHOLD", "DEFAULT_TRIM_THRESHOLD", "DEFAULT_TOP_PAD", "DEFAULT_MMAP_MAX", "FASTBIN_CONSOLIDATION_THRESHOLD", "arena_test", "arena_max", "tcache_unsorted_limit", "mallopt 参数编号", "GLIBC_TUNABLES: glibc.malloc.*"],
        "flow": [
            {"text": "<b>启动期</b>：<code>ptmalloc_init</code> 里依次 <code>TUNABLE_GET</code>，把环境变量里的 <code>glibc.malloc.*</code> 经回调写入 <code>mp_</code> 与 <code>perturb_byte</code>；未设置时保持 <code>mp_</code> 初值。", "refs": [C.span(M35, "malloc/arena.c", 351, 365, must=["TUNABLE_GET (top_pad", "TUNABLE_GET (tcache_count", "TUNABLE_GET (mxfast"])]},
            {"text": "<b>运行期改参</b>：<code>__libc_mallopt</code> 先对 <code>main_arena</code> 调 <code>malloc_consolidate(av)</code>（把 fastbin 清干净，避免改 <code>mxfast</code> 后桶归属错乱），再按 <code>param_number</code> 分派 setter。", "refs": [C.line(M35, "malloc/malloc.c", 5450, must="__libc_mallopt (int param_number, int value)"), C.line(M35, "malloc/malloc.c", 5463, must="malloc_consolidate (av)"), C.line(M35, "malloc/malloc.c", 5473, must="case M_MXFAST:"), C.line(M35, "malloc/malloc.c", 5512, must="return res;")]},
            {"text": "<b>每次分配/释放读取</b>：<code>_int_free</code> 用 <code>tcache-&gt;counts[tc_idx] &lt; mp_.tcache_count</code> 决定进不进 tcache、用 <code>size &lt;= get_max_fast()</code> 决定进不进 fastbin；<code>sysmalloc</code> 用 <code>nb &gt;= mp_.mmap_threshold &amp;&amp; mp_.n_mmaps &lt; mp_.n_mmaps_max</code> 决定是否 mmap。", "refs": [C.line(M35, "malloc/malloc.c", 4479, must="mp_.tcache_count"), C.line(M35, "malloc/malloc.c", 4493, must="get_max_fast ()"), C.line(M35, "malloc/malloc.c", 2580, must="mp_.mmap_threshold"), C.line(M35, "malloc/malloc.c", 2581, must="mp_.n_mmaps_max")]},
            {"text": "<b>动态阈值</b>：释放一个大于当前 <code>mmap_threshold</code> 的 mmapped 块时，若 <code>no_dyn_threshold == 0</code> 且块大小不超过 <code>DEFAULT_MMAP_THRESHOLD_MAX</code>，就把 <code>mmap_threshold</code> 抬到该块大小、<code>trim_threshold</code> 设为两倍；<code>mallopt</code> 设置阈值类参数会把 <code>no_dyn_threshold</code> 置 1，冻结动态调整。", "refs": [C.span(M35, "malloc/malloc.c", 3372, 3381, must=["no_dyn_threshold", "mp_.mmap_threshold = chunksize (p)", "mp_.trim_threshold = 2 * mp_.mmap_threshold"]), C.line(M35, "malloc/malloc.c", 5336, must="mp_.no_dyn_threshold = 1")]},
            {"text": "<b>大块释放后的回收与合并</b>：当释放合并后的 <code>size &gt;= FASTBIN_CONSOLIDATION_THRESHOLD</code> 时，若 <code>have_fastchunks</code> 为真则 <code>malloc_consolidate</code>；主 arena 的 top 超过 <code>mp_.trim_threshold</code> 时调 <code>systrim(mp_.top_pad, av)</code>。", "refs": [C.line(M35, "malloc/malloc.c", 4672, must="FASTBIN_CONSOLIDATION_THRESHOLD"), C.line(M35, "malloc/malloc.c", 4674, must="malloc_consolidate(av)"), C.line(M35, "malloc/malloc.c", 4679, must="mp_.trim_threshold"), C.line(M35, "malloc/malloc.c", 4680, must="systrim(mp_.top_pad, av)")]},
            {"text": "<b>arena 数量</b>：<code>arena_get2</code> 里若 <code>mp_.arena_max != 0</code> 就用它作上限；否则当 <code>narenas &gt; mp_.arena_test</code> 时按可用核数算 <code>NARENAS_FROM_NCORES(n)</code>；注释明确说 <code>arena_max</code> 一旦设置，<code>arena_test</code> 无关。", "refs": [C.line(M35, "malloc/arena.c", 936, must="mp_.arena_max != 0"), C.line(M35, "malloc/arena.c", 938, must="narenas > mp_.arena_test"), C.line(M35, "malloc/arena.c", 943, must="NARENAS_FROM_NCORES (n)"), C.line(M35, "malloc/arena.c", 954, must="arena_test is irrelevant")]},
        ],
        "why": "<p><b>为什么把容量与阈值做成运行时可调，而不是编译期常量？</b>同一个 libc 要服务不同的负载：短生命周期多线程程序希望 tcache 大一点、arena 少一点减少锁竞争；大内存程序希望 mmap 阈值低一点避免堆碎片；调试/复现时希望 <code>tcache_count=0</code> 关掉 tcache 回到 fastbin/unsorted 路径。tunables 与 <code>mallopt</code> 是把这些旋钮暴露出来的两套入口，初值仍在 <code>mp_</code> 里集中管理。</p><p><b>为什么 <code>mallopt</code> 改参数前要先 <code>malloc_consolidate</code>？</b>因为 fastbin 的桶下标是按当前 <code>get_max_fast()</code> 算出来的；如果直接缩小 <code>mxfast</code>，原本挂在更大桶里的块会落到新上限之外，后续合并/取块逻辑会错位。先合并清空 fastbin，再改上限，是一条源码里写明的顺序约束（注释：We must consolidate main arena before changing max_fast）。</p>",
        "pitfalls": [
            "<b>“mallopt 一改，已有对象的布局就变了”</b>——不会；它改的是后续分配/释放的判断阈值，已分配 chunk 与已存在的 tcache 链不动。",
            "<b>“M_MXFAST 可以随便调大”</b>——<code>do_set_mxfast</code> 检查 <code>value &lt;= MAX_FAST_SIZE</code>，超出直接返回 0（失败），不会静默截断。",
            "<b>“tcache_count 可以设成任意大”</b>——<code>do_set_tcache_count</code> 只接受 <code>value &lt;= MAX_TCACHE_COUNT</code>（<code>UINT16_MAX</code>），因为 <code>counts[]</code> 是 <code>uint16_t</code>；设置更大的值会被拒绝，而不是把计数撑爆。",
            "<b>“arena_max 和 arena_test 都能限流”</b>——二者不是叠加关系；源码注释说明设置 <code>arena_max</code> 后 <code>arena_test</code> 无关（<code>malloc/arena.c:953-955</code>）。",
            "<b>“调了 mmap_threshold 就永远固定”</b>——只有 <code>no_dyn_threshold</code> 被置 1 的 setter（trim/top_pad/mmap_threshold/mmap_max）才冻结动态调整；设 <code>tcache_count</code>/<code>mxfast</code> 不会。",
            "<b>“这些参数是安全边界”</b>——它们调的是资源策略，不提供内存安全保证；<code>tcache_count</code> 设为 0 只改变走向，溢出写 chunk 头照样能打坏分配器。",
        ],
    })

    # ---------------------------------------------------------------- m8
    M.append({
        "id": "m8", "n": "08", "tag": "CLI & OPS ENTRY / BUILD & RUN",
        "title": "命令行与运维入口：靶场、调试器、how2heap 与调参开关",
        "purpose": "把“怎么动手”讲清楚：用 <code>labs/Makefile</code> 编出四个靶场，用 <code>exploit_stack.py</code> 跑最小 ret2text，用 <code>checksec</code>/<code>gdb</code> 验证保护与栈布局；用 how2heap 的 <code>Makefile</code>、<code>glibc_run.sh</code>、<code>Dockerfile</code> 在指定 glibc 版本上跑利用实验；用 <code>GLIBC_TUNABLES</code> 与 <code>mallopt</code> 改分配器行为。",
        "analogy": "课程靶场是<b>模型驾驶舱</b>：四个编译目标对应四个开关（无保护 / 有 Canary / 可执行栈 / 堆溢出）；how2heap 是<b>按年代排列的参考机型库</b>，每台机器（glibc 版本）配了专用启动器；<code>GLIBC_TUNABLES</code> 是起飞前的配平表。",
        "definition": "<b>靶场（本课）</b>：<code>labs/Makefile</code> 的 <code>all</code> 目标编出 <code>stack_demo</code>（<code>-fno-stack-protector -no-pie</code>）、<code>stack_demo_canary</code>（<code>-fstack-protector-all -no-pie</code>）、<code>stack_demo_execstack</code>（<code>-z execstack</code>）、<code>heap_demo</code>；<code>asm</code> 目标在非 Linux 主机上交叉生成汇编（<code>gen_labs_asm.py</code>）。<b>how2heap</b>：<code>make v2.35</code> 编某一版本全部实验，默认 <code>H2H_USE_SYSTEM_LIBC=Y</code> 直接链接系统 libc；<code>H2H_USE_SYSTEM_LIBC=N</code> 时通过 <code>-Xlinker -rpath/-I ld-linux</code> 链接 <code>glibc-all-in-one</code> 里的目标 libc；<code>glibc_run.sh &lt;version&gt; &lt;target&gt;</code> 支持 <code>-gdb</code>、<code>-r2</code>、<code>-d</code>（Docker 调试环境）；<code>Dockerfile</code> 基于 <code>ubuntu:20.04</code>。<b>调参入口</b>：<code>mallopt()</code>（<code>malloc/malloc.h</code> 的 <code>M_*</code> 编号）、环境变量 <code>GLIBC_TUNABLES=glibc.malloc.tcache_count=0</code>（<code>manual/tunables.texi</code>）。外部工具 <code>checksec</code>、<code>gdb</code>、<code>ROPgadget</code>、<code>pwntools</code> 不在这些仓库源码内，用法标记为<b>未在源码中确认</b>。",
        "diagram": None,
        "files": [
            {"label": "靶场 Makefile：四个目标与编译开关", "refs": [
                C.span("course", "labs/Makefile", 7, 28, must=["all: stack_demo stack_demo_canary stack_demo_execstack heap_demo", "-fno-stack-protector -no-pie", "-fstack-protector-all -no-pie", "-z execstack", "heap_demo:", "gen_labs_asm.py"]),
            ]},
            {"label": "ret2text 模板与汇编生成器", "refs": [
                C.span("course", "labs/exploit_stack.py", 9, 19, must=["from pwn import ELF, context, p64, process", "padding = 0x28", "sendline", "interactive"]),
                C.span("course", "tools/gen_labs_asm.py", 17, 32, must=["stack_demo_canary.s", "--target=x86_64-unknown-linux-gnu", "-masm=att"]),
            ]},
            {"label": "how2heap 构建：版本列表、系统 libc / 指定 libc 两条路径", "refs": [
                C.span("how2heap", "Makefile", 3, 24, must=["VERSIONS :=", "H2H_USE_SYSTEM_LIBC := Y", "-std=c99 -g", "-ldl"]),
                C.span("how2heap", "Makefile", 46, 64, must=["ifeq ($(H2H_USE_SYSTEM_LIBC),Y)", "-Xlinker -rpath=", "ld-linux-x86-64.so.2"]),
                C.span("how2heap", "Makefile", 77, 89, must=["LIBC_FATAL_STDERR_=1", "test: v$(version)"]),
            ]},
            {"label": "how2heap 运行与调试入口：glibc_run.sh、Dockerfile、README 两种 setup", "refs": [
                C.span("how2heap", "glibc_run.sh", 20, 29, must=["Usage: $0 <version> <target>", "-gdb", "-r2", "-d"]),
                C.span("how2heap", "Dockerfile", 1, 9, must=["from ubuntu:20.04", "git clone --depth 1 https://github.com/shellphish/how2heap", "workdir /root/how2heap"]),
                C.span("how2heap", "README.md", 58, 71, must=["# Get Started", "make clean base", "link the binaries with your system libc"]),
            ]},
            {"label": "调参入口：mallopt 编号与 GLIBC_TUNABLES 手册", "refs": [
                C.span(M35, "malloc/malloc.h", 120, 141, must=["M_MXFAST", "M_ARENA_MAX"]),
                C.span(M35, "manual/tunables.texi", 14, 20, must=["GLIBC_TUNABLES=glibc.malloc.trim_threshold=128:glibc.malloc.check=3"]),
                C.span(M35, "malloc/malloc.c", 5450, 5513, must=["__libc_mallopt (int param_number, int value)", "case M_MXFAST:", "case M_ARENA_MAX:"]),
            ]},
        ],
        "paramNames": ["mallopt 参数编号", "GLIBC_TUNABLES: glibc.malloc.*", "TCACHE_FILL_COUNT", "DEFAULT_MXFAST", "gcc -fstack-protector-all / -fno-stack-protector", "gcc -no-pie / -pie、-z execstack、-z relro -z now"],
        "flow": [
            {"text": "<b>编靶场</b>：在 Linux x86-64 上进入 <code>labs</code> 执行 <code>make</code>（或指定目标 <code>make stack_demo_canary</code>）；四个二进制共享同一个 <code>stack_demo.c</code>/<code>heap_demo.c</code>，差别只在编译开关。<b>本课在 macOS 上未实际编译/运行这些 ELF</b>（只有汇编产物是由 clang 交叉生成的）。", "refs": [C.course("labs/Makefile", 11, must="stack_demo: stack_demo.c"), C.course("labs/Makefile", 12, must="-fno-stack-protector -no-pie"), C.course("labs/Makefile", 16, must="-fstack-protector-all -no-pie")]},
            {"text": "<b>看汇编</b>：在任意主机执行 <code>make asm</code>，<code>gen_labs_asm.py</code> 用 <code>clang --target=x86_64-unknown-linux-gnu -O0 -fno-pie -masm=att</code> 生成 <code>labs/build/stack_demo*.s</code>，供 <code>scan.py</code> 解析偏移。", "refs": [C.course("labs/Makefile", 27, must="asm:"), C.course("labs/Makefile", 28, must="gen_labs_asm.py"), C.course("tools/gen_labs_asm.py", 26, must="--target=x86_64-unknown-linux-gnu")]},
            {"text": "<b>跑 ret2text</b>：<code>python3 exploit_stack.py</code>（需 pwntools）：<code>ELF</code> 读 <code>win</code> 符号地址，<code>padding = 0x28</code>，<code>process</code> 启动靶场，<code>sendline(b'A'*padding + p64(win))</code> 覆盖返回地址。脚本注释已声明未在 macOS 主机执行，上机前先用 <code>checksec --file=stack_demo</code> 确认。", "refs": [C.course("labs/exploit_stack.py", 13, must="ELF("), C.course("labs/exploit_stack.py", 15, must="padding = 0x28"), C.course("labs/exploit_stack.py", 17, must="process("), C.course("labs/exploit_stack.py", 18, must="sendline(")]},
            {"text": "<b>跑 how2heap 单个实验</b>：<code>make v2.35</code> 编全部 2.35 实验；<code>./glibc_2.35/tcache_poisoning</code> 直接跑；或用 <code>./glibc_run.sh 2.35 tcache_poisoning -gdb</code> 在 gdb 中启动（<code>-r2</code> 换 radare2，<code>-d</code> 起 Docker 调试环境）。", "refs": [C.span("how2heap", "Makefile", 46, 50, must=["v$(version)"]), C.span("how2heap", "glibc_run.sh", 20, 29, must=["-gdb", "-r2", "-d"])]},
            {"text": "<b>换 libc 版本</b>：<code>H2H_USE_SYSTEM_LIBC=N make v2.35</code> 让链接器把二进制连到 <code>glibc-all-in-one/libs/2.35*</code> 的 <code>libc.so.6</code> 与 <code>ld-linux</code> 上；或按 README Method 2 用 <code>ubuntu:20.04</code> 容器编译（<code>Dockerfile</code>）。", "refs": [C.span("how2heap", "Makefile", 10, 12, must="H2H_USE_SYSTEM_LIBC := Y"), C.span("how2heap", "Makefile", 59, 63, must=["-Xlinker -rpath=", "libc.so.6"]), C.span("how2heap", "README.md", 78, 86, must=["H2H_USE_SYSTEM_LIBC=N make v2.23"]), C.span("how2heap", "Dockerfile", 1, 5, must=["ubuntu:20.04"])]},
            {"text": "<b>改分配器参数观察路径</b>：启动前设 <code>GLIBC_TUNABLES=glibc.malloc.tcache_count=0</code> 关掉 tcache；或在程序里 <code>mallopt(M_MXFAST, ...)</code> / <code>mallopt(M_MMAP_THRESHOLD, ...)</code>。手册列出了所有 <code>glibc.malloc.*</code> 名称与取值范围。", "refs": [C.line(M35, "manual/tunables.texi", 18, must="GLIBC_TUNABLES=glibc.malloc.trim_threshold"), C.span(M35, "manual/tunables.texi", 62, 66, must=["glibc.malloc.tcache_count", "glibc.malloc.tcache_max"]), C.line(M35, "malloc/malloc.c", 5473, must="case M_MXFAST:")]},
        ],
        "why": "<p><b>为什么靶场要提供四个编译目标，而不是一个？</b>因为保护机制是叠加的：同一份源码，<code>-fno-stack-protector -no-pie</code> 时返回地址就是固定的 <code>win</code> 地址（ret2text 最简形态）；加 <code>-fstack-protector-all</code> 后多出 Canary 检查；<code>-z execstack</code> 则关掉 NX、让栈上 shellcode 可执行。把变量逐个隔离，才能看清每条保护改了哪个字节、哪条指令。</p><p><b>为什么 how2heap 要维护 <code>glibc_2.xx/</code> 目录与 <code>VERSIONS</code> 列表？</b>因为分配器在不同版本间加了检查（safe-linking、对齐校验、unsorted 检查、移除 hook），同一份利用代码在不同版本结果不同；README 说每个技术都在对应 Ubuntu 发行版的 libc 上验证过（<code>README.md:4</code>），所以必须按版本构建与运行，不能拿系统 libc 跑所有实验。</p><p><b>为什么把调参放进入口章节？</b>因为很多实验现象取决于参数：<code>tcache_count=0</code> 时前 7 次 free 不再进 tcache，直接走 fastbin/unsorted；<code>M_MMAP_THRESHOLD</code> 决定大请求是分配在堆还是 mmap。知道开关在哪，才能复现别人的环境。</p>",
        "pitfalls": [
            "<b>“macOS 上 <code>make</code> 能编出这些靶场”</b>——不能直接得到 Linux x86-64 ELF；本课只验证了 clang 交叉生成汇编。真正的二进制需在 Linux 上编译（<code>labs/README.md</code> 已写明）。",
            "<b>“<code>exploit_stack.py</code> 已实测通过”</b>——脚本注释（<code>labs/exploit_stack.py:7</code>）明确写了未在 macOS 主机执行；本课未在 Linux 上运行 pwntools，因此实际交互结果<b>未在源码/实验中确认</b>。",
            "<b>“how2heap 默认用仓库对应版本 libc”</b>——<code>Makefile:10-12</code> 默认 <code>H2H_USE_SYSTEM_LIBC := Y</code>，直接链接系统 libc；要用历史版本需显式 <code>H2H_USE_SYSTEM_LIBC=N</code> 或 Docker。",
            "<b>“<code>glibc_run.sh</code> 只是运行脚本”</b>——它维护 <code>glibc-all-in-one</code> 子模块、下载/复制目标 libc、改写解释器，还负责起 gdb/radare2/Docker（<code>glibc_run.sh:20-29</code> 的帮助文本）。",
            "<b>“checksec / gdb / ROPgadget 是仓库一部分”</b>——它们是外部工具，不在本课克隆的仓库源码内，本课未对其源码取证。",
            "<b>“<code>make test</code> 失败就是利用失效”</b>——<code>test_poc</code> 最多重跑 21 次，要求退出码为 0（<code>Makefile:77-86</code>）；有些实验依赖地址随机化/对齐，偶发失败不等于技术不可用，需看具体输出。",
        ],
    })

    # ---------------------------------------------------------------- m9
    M.append({
        "id": "m9", "n": "09", "tag": "BUILD, TEST & DEBUG / EVIDENCE PIPELINE",
        "title": "构建、测试与调试：把结论钉在脚本上，而不是钉在记忆里",
        "purpose": "本课自己的工具链：交叉生成汇编 → 用 <code>scan.py</code> 解析字段偏移/宏值/汇编偏移生成 <code>data/facts.json</code> → <code>refs.py</code> 在装配期回读源码校验每一处行号锚文本 → <code>check_course.py</code> 检查页面与数据完整性。再加上 how2heap 的按版本构建测试、glibc 的条件编译开关与调试手段，构成“可复现、可审计”的证据链。",
        "analogy": "侦探办案不能靠口供，要靠<b>物证袋 + 编号 + 回执</b>：脚本解析出的 offset 是物证袋（facts.json），每个引用带路径/行号/原文是编号，装配时回读原文件核对锚文本是回执。任何人口头说“栈偏移 40”都不作数，必须能追到生成它的指令或宏。",
        "definition": "<b>事实生成</b>：<code>tools/scan.py</code> 解析 glibc 2.35/2.31 的 <code>malloc_chunk</code>、<code>malloc_state</code>、<code>malloc_par</code>、<code>tcache_entry</code>、<code>tcache_perthread_struct</code>（字段名/类型/偏移/注释/条件编译），扫描 46 条宏常量、19 个函数锚点，解析 <code>labs/build/*.s</code> 的栈帧布局，读取 how2heap README 的 37 行技术表，并用断言锁住关键事实（<code>top=0x60</code>、<code>bins=0x70</code>、<code>malloc_chunk=0x30</code>、<code>tcache_perthread_struct=0x280</code>）。<b>引用校验</b>：<code>refs.py</code> 的 <code>line/span/find/course</code> 每次调用都回读原文件，检查行号范围与 <code>must</code> 锚文本，不满足直接抛错，装配失败。<b>条件编译</b>：<code>USE_TCACHE</code> 由 <code>malloc/Makefile:290-294</code> 按 <code>experimental-malloc</code> 传 <code>-DUSE_TCACHE=1/0</code>，<code>configure.ac:311-315</code> 默认 <code>experimental_malloc=yes</code>；<code>HAVE_TUNABLES</code> 决定 <code>malloc_par</code> 是否包含 THP/大页字段。",
        "diagram": None,
        "files": [
            {"label": "汇编生成器：用交叉 clang 固定可解析的汇编输入", "refs": [
                C.span("course", "tools/gen_labs_asm.py", 1, 32, must=["--target=x86_64-unknown-linux-gnu", "-fno-asynchronous-unwind-tables", "-fstack-protector-all", "stack_demo_canary.s"]),
            ]},
            {"label": "事实解析器：结构体/常量/函数/汇编/how2heap 与断言", "refs": [
                C.span("course", "tools/scan.py", 146, 150, must=["def parse_struct"]),
                C.span("course", "tools/scan.py", 388, 392, must=["def parse_stack_asm"]),
                C.span("course", "tools/scan.py", 549, 554, must=['assert top_off == 0x60', 'assert bins_off == 0x70', 'assert mc["size"] == 0x30', 'assert tp["size"] == 0x280']),
                C.span("course", "tools/scan.py", 558, 568, must=["scan_constants(\"glibc-2.35\")", "scan_functions()", "parse_stack_asm"]),
            ]},
            {"label": "引用校验器：回读原文 + 锚文本 must", "refs": [
                C.span("course", "tools/refs.py", 61, 70, must=["anchor mismatch", "must"]),
                C.span("course", "tools/refs.py", 72, 79, must=["must"]),
            ]},
            {"label": "条件编译：USE_TCACHE 的构建开关", "refs": [
                C.span(M35, "configure.ac", 311, 315, must=["experimental-malloc", "experimental_malloc=yes"]),
                C.span(M35, "malloc/Makefile", 290, 294, must=["-DUSE_TCACHE=1", "-DUSE_TCACHE=0"]),
                C.span(M35, "malloc/malloc.c", 313, 337, must=["TCACHE_MAX_BINS", "TCACHE_FILL_COUNT", "MAX_TCACHE_COUNT"]),
            ]},
            {"label": "how2heap 的按版本构建/测试与 glibc 调试入口", "refs": [
                C.span("how2heap", "README.md", 73, 86, must=["symbol versioning issues", "H2H_USE_SYSTEM_LIBC=N make v2.23", "debug symbols"]),
                C.span("how2heap", "Makefile", 3, 8, must=["VERSIONS :=", "TECH_BINS :=", "ARCH := amd64"]),
                C.span("how2heap", "Makefile", 77, 89, must=["define test_poc", "LIBC_FATAL_STDERR_=1", "test: v$(version)"]),
                C.span("how2heap", "glibc_run.sh", 20, 29, must=["-gdb", "-r2", "-d", "-p"]),
            ]},
            {"label": "版本差异断言：两版 tcache 结构与 hook 引用数", "refs": [
                C.span(M31, "malloc/malloc.c", 2894, 2911, must=["struct tcache_perthread_struct *key", "tcache_entry *entries[TCACHE_MAX_BINS]"]),
                C.span(M35, "malloc/malloc.c", 3126, 3131, must=["uintptr_t key;"]),
                C.span(M35, "NEWS", 514, 518, must=["__malloc_hook", "__free_hook"]),
            ]},
        ],
        "paramNames": ["gcc -fstack-protector-all / -fno-stack-protector", "gcc -no-pie / -pie、-z execstack、-z relro -z now", "MALLOC_ALIGNMENT", "TCACHE_MAX_BINS"],
        "flow": [
            {"text": "<b>步骤 1：生成汇编</b>。<code>gen_labs_asm.py</code> 以固定 flags 调 clang 交叉编译 <code>stack_demo.c</code>，产出 <code>labs/build/stack_demo.s</code> 与 <code>stack_demo_canary.s</code>；固定 <code>-O0 -fno-pie -fno-asynchronous-unwind-tables -masm=att</code> 是为了让解析器读到稳定的 AT&amp;T 指令文本。", "refs": [C.span("course", "tools/gen_labs_asm.py", 25, 30, must=["--target=x86_64-unknown-linux-gnu", "-masm=att", "str(LABS / \"stack_demo.c\")"])]},
            {"text": "<b>步骤 2：解析事实</b>。<code>scan.py</code> 读结构体（剥离注释、按字段顺序与 x86-64 LP64 计算偏移，并断言关键偏移）、读宏常量、定位函数锚点、解析汇编里的 <code>leaq -32(%rbp)</code> / <code>%fs:40</code> / <code>retq</code> 得到栈帧偏移，输出 <code>data/facts.json</code>。", "refs": [C.span("course", "tools/scan.py", 549, 554, must=['assert top_off == 0x60', 'assert bins_off == 0x70', 'assert mc["size"] == 0x30', 'assert tp["size"] == 0x280']), C.span("course", "tools/scan.py", 558, 568, must=["facts[\"constants\"]", "facts[\"functions\"]", "facts[\"asm\"]"]), C.span("course", "tools/scan.py", 570, 590, must=["facts[\"how2heap\"]", "facts[\"diffChecks\"]"])]},
            {"text": "<b>步骤 3：装配并校验引用</b>。讲解文字在 <code>content.py</code> 里只写“路径 + 起止行 + must 锚文本”，由 <code>refs.py</code> 在装配时回读原文件逐条比对；任何行号漂移或锚文本消失都会让构建失败，因此页面上的行号不是手抄的。", "refs": [C.span("course", "tools/refs.py", 61, 70, must=["anchor mismatch", "must"]), C.span("course", "tools/refs.py", 72, 79, must=["must"])]},
            {"text": "<b>步骤 4：条件编译核对</b>。判断“某段代码是否真的参与编译”看 <code>configure.ac</code> 与 <code>malloc/Makefile</code>：<code>experimental_malloc=yes</code> 默认 → <code>-DUSE_TCACHE=1</code>；2.35 的 <code>NEWS</code> 明确写了 malloc hooks 已移除，且 <code>grep</code> 显示 <code>__free_hook</code> 在 2.35 的 <code>malloc.c</code> 里 0 次调用，2.31 有 2 处引用（由 <code>scan.py</code> 的 <code>diffChecks</code> 断言）。", "refs": [C.span(M35, "configure.ac", 311, 315, must=["experimental_malloc=yes"]), C.span(M35, "malloc/Makefile", 290, 294, must=["-DUSE_TCACHE=1"]), C.span(M35, "NEWS", 514, 518, must=["__malloc_hook", "__free_hook"])]},
            {"text": "<b>步骤 5：按版本测试 how2heap</b>。<code>make v2.35</code> 编对应目录全部实验；<code>make test version=2.35</code> 对每个实验最多重试 21 次直到退出码 0；<code>glibc_run.sh</code> 负责拉起 gdb / radare2 / Docker 调试环境。", "refs": [C.span("how2heap", "Makefile", 46, 50, must="v$(version)"), C.span("how2heap", "Makefile", 77, 89, must=["LIBC_FATAL_STDERR_=1", "test: v$(version)"]), C.span("how2heap", "glibc_run.sh", 20, 29, must=["-gdb", "-r2", "-d"])]},
        ],
        "why": "<p><b>为什么结构性事实必须脚本生成？</b>因为偏移、宏值、行号是最容易“看起来对”的信息：手抄一个 0x28、漏一个字段、换一个 glibc 小版本，页面就会传播错误。把 <code>parse_struct</code>、<code>parse_stack_asm</code>、<code>constants</code> 全部做成解析 + 断言，由真实源码与真实汇编产物产出 <code>facts.json</code>，错误会直接让构建报错，而不是混进讲解里。</p><p><b>为什么引用要带 <code>must</code> 锚文本？</b>只写行号会随上游文件改动而漂移；把“这一行必须出现的关键子串”写进引用，等价于给每个引用上了一道内容指纹。这样即使仓库更新，校验器也会告诉你具体哪条结论过期了。</p><p><b>为什么要单独记 <code>diffChecks</code>？</b>版本差异是本课最容易讲错的部分：2.35 的 tcache <code>key</code> 是随机 <code>uintptr_t</code>，2.31 是 <code>tcache_perthread_struct *</code>；2.35 有 <code>PROTECT_PTR</code>，2.31 没有；2.35 的 <code>malloc.c</code> 不再调用 hooks。把这些用脚本查出来的计数写进 facts，比口头断言可靠。</p>",
        "pitfalls": [
            "<b>“汇编是最终二进制”</b>——只是 <code>.s</code> 文本（<code>gen_labs_asm.py:1-6</code> 注释已说明不是链接后的可执行文件）；链接、动态段、实际 libc 行为需在 Linux 上验证。",
            "<b>“clang 与 gcc 生成的栈帧一样”</b>——不一定；本课偏移只对 <code>labs/build/*.s</code> 与生成它的 flags 负责，gcc 编译后偏移可能变化，<code>labs/README.md</code> 提醒以实际二进制为准。",
            "<b>“同样的利用代码在 2.31 与 2.35 通用”</b>——2.35 有 safe-linking、tcache 对齐检查、key 随机化，2.31 没有；how2heap 按版本分目录正是为此。",
            "<b>“本课已在 Linux 上跑通所有实验”</b>——本机为 macOS x86_64，未运行 Linux ELF 与 pwntools 交互；涉及运行结果的结论标注为<b>推断</b>或<b>未在源码中确认</b>。",
            "<b>“<code>malloc_par</code> 字段全版本相同”</b>——受 <code>USE_TCACHE</code>/<code>HAVE_TUNABLES</code> 条件编译影响；<code>scan.py</code> 解析字段时记录了 <code>cond</code> 字段，结构浏览器里会显示。",
            "<b>“<code>NEWS</code> 说 hooks 移除就等于源码里一行都没有”</b>——准确性取决于版本；本课用 <code>diffChecks</code> 统计 <code>__free_hook</code> 的引用/调用次数来核对，而不是只引 <code>NEWS</code> 文字。",
        ],
    })

    return M


# ===================================================================== glossary
def build_glossary(C: Ctx) -> list[dict]:
    G = []
    def add(term, en, desc, refs=None):
        G.append({"term": term, "en": en, "desc": desc, "refs": refs or []})

    add("栈溢出（Stack Overflow）", "Stack Buffer Overflow",
        "向栈上缓冲区写入超过其容量的字节，覆盖相邻的局部变量、saved rbp、Canary 或返回地址，从而改变控制流或数据。")
    add("堆溢出（Heap Overflow）", "Heap Overflow",
        "向堆上已分配的 chunk 写入超过请求长度的字节，覆盖下一个 chunk 的 <code>prev_size</code>/<code>size</code> 或空闲块的 <code>fd</code>/<code>bk</code>/<code>next</code> 等元数据。")
    add("返回地址（Return Address）", "Saved Return Address",
        "函数入口 <code>call</code> 压栈、尾声 <code>ret</code> 弹出的地址；在 <code>-O0</code> 下位于 <code>rbp+0x8</code>，在局部数组向高地址越界时被覆盖。",
        [C.course("labs/build/stack_demo.s", 37, must="retq")])
    add("栈帧（Stack Frame）", "Stack Frame / Activation Record",
        "一次函数调用在栈上的工作区：保存的 <code>rbp</code>、局部变量、Canary、参数溢出区等；<code>rbp</code> 作帧指针，局部数组以负偏移寻址。")
    add("金丝雀（Stack Canary）", "Stack Guard / Stack Canary",
        "进程启动时随机生成的一个字（低字节清零），写入 TCB（<code>fs:0x28</code>）并在有保护的函数序言复制到栈上，尾声比较，不等则调用 <code>__stack_chk_fail</code>。",
        [C.line(M35, "sysdeps/generic/dl-osinfo.h", 40, must="ret.num &= ~(uintptr_t) 0xff"), C.line(M35, "sysdeps/x86_64/stackguard-macros.h", 5, must="mov %%fs:%c1")])
    add("NX", "No-eXecute / DEP",
        "让栈、堆等数据页不可执行的硬件/内核保护，使栈上 shellcode 不能直接运行，需要 ret2libc/ROP 等复用已有代码；本课只在编译目标 <code>-z execstack</code> 里对比演示，内核强制细节未在 glibc 源码中确认。")
    add("PIE", "Position Independent Executable",
        "把主程序编译为位置无关代码，加载基址随机化；关闭 PIE（<code>-no-pie</code>）时 <code>win</code> 这类符号地址固定，最简 ret2text 才能直接写死地址。")
    add("ASLR", "Address Space Layout Randomization",
        "内核随机化栈、堆、mmap 基址的机制，使 libc/堆地址不可预测；由内核实现，本课源码范围之外，涉及内核的部分标为未确认。")
    add("ret2text", "Return-to-Text",
        "覆盖返回地址为程序中已有的代码地址（如 <code>win</code> 函数），无需注入代码；依赖无 PIE 或已泄漏地址。",
        [C.span("course", "labs/exploit_stack.py", 13, 18, must=["win = elf.symbols", "sendline"])])
    add("ret2libc", "Return-to-libc",
        "覆盖返回地址为 libc 中的函数（如 <code>system</code>），通常在 NX 开启、需要控制参数（<code>rdi</code>）时配合 ROP 使用；libc 基址需先泄漏。")
    add("ROP", "Return-Oriented Programming",
        "复用程序/libc 里以 <code>ret</code> 结尾的指令片段（gadget），在栈上排布一条“返回链”，逐段执行以设置寄存器、调用函数。外部工具 <code>ROPgadget</code> 的用法未在本课源码中取证。")
    add("GOT / PLT", "Global Offset Table / Procedure Linkage Table",
        "动态链接的间接跳转与地址表；部分 RELRO/Full RELRO 决定 GOT 是否可写，本课只把它们当作 ret2libc/ROP 的定位点，未展开 ELF 动态链接源码。")
    add("chunk", "Chunk",
        "glibc malloc 管理的基本单位，头部 0x10 字节（<code>prev_size</code>、<code>size</code>）加用户区；<code>malloc</code> 返回的是 <code>chunk+0x10</code>。",
        [C.span(M35, "malloc/malloc.c", 1153, 1164, must=["struct malloc_chunk", "mchunk_prev_size", "mchunk_size"]), C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)")])
    add("chunk2mem / mem2chunk", "chunk2mem / mem2chunk",
        "用户指针与 chunk 头指针之间的换算：<code>chunk2mem(p) = p + 2*SIZE_SZ</code>，<code>mem2chunk(mem) = mem - 2*SIZE_SZ</code>。",
        [C.line(M35, "malloc/malloc.c", 1304, must="chunk2mem(p)"), C.line(M35, "malloc/malloc.c", 1310, must="mem2chunk(mem)")])
    add("request2size / MINSIZE", "request2size / MINSIZE",
        "把用户请求字节数向上取整到 16 字节对齐并加上头部开销，最小不能小于 <code>MINSIZE=0x20</code>；<code>malloc(0x28)</code> 得到 0x30 的 chunk。",
        [C.span(M35, "malloc/malloc.c", 1331, 1334, must=["request2size(req)", "MINSIZE"]), C.line(M35, "malloc/malloc.c", 1317, must="MINSIZE")])
    add("arena", "malloc_state / Arena",
        "分配器的一本总账：<code>fastbinsY[10]</code>、<code>top</code>、<code>last_remainder</code>、<code>bins[254]</code>、<code>binmap[4]</code> 和互斥锁 <code>mutex</code>；主线程用全局 <code>main_arena</code>。",
        [C.span(M35, "malloc/malloc.c", 1830, 1852, must=["struct malloc_state", "mchunkptr top;", "bins[NBINS * 2 - 2]"]), C.span(M35, "malloc/malloc.c", 1926, 1931, must=["main_arena"])])
    add("fastbin", "Fastbin",
        "10 个单链表桶（默认索引 0..9），挂放不超过 <code>get_max_fast()</code>（默认 0x80）的小空闲块；块在 fastbin 中仍被视为“使用中”，不参与合并；2.35 的 <code>fd</code> 用 safe-linking 编码。",
        [C.span(M35, "malloc/malloc.c", 1269, 1271, must=["Chunks in fastbins are treated as allocated chunks"]), C.line(M35, "malloc/malloc.c", 4540, must="PROTECT_PTR (&p->fd, old)")])
    add("smallbin / largebin", "Smallbin / Largebin",
        "smallbin 共 64 个桶，每个桶对应一个固定 chunk 尺寸（&lt; 1024 字节）；largebin 存更大块，内部按大小排序并用 <code>fd_nextsize</code>/<code>bk_nextsize</code> 跳表。",
        [C.line(M35, "malloc/malloc.c", 1576, must="NBINS"), C.line(M35, "malloc/malloc.c", 1577, must="NSMALLBINS")])
    add("unsorted bin", "Unsorted Bin",
        "bin 1，新释放的非 fastbin 块先挂到这里；<code>malloc</code> 遍历它并按尺寸分拣到 small/large bins，或精确命中直接返回、切分 <code>last_remainder</code>。",
        [C.line(M35, "malloc/malloc.c", 3994, must="unsorted_chunks (av)->bk")])
    add("binmap", "Binmap",
        "长度为 <code>BINMAPSIZE=4</code> 的位图，每个 large bin 对应一位，用来跳过空桶；<code>idx2block</code>/<code>idx2bit</code> 做下标到位/字的换算。",
        [C.span(M35, "malloc/malloc.c", 1714, 1720, must=["BINMAPSHIFT", "BITSPERMAP", "BINMAPSIZE"]), C.line(M35, "malloc/malloc.c", 4259, must="av->binmap[block]")])
    add("top chunk", "Top Chunk / Wilderness",
        "arena 末端剩余的空闲空间，地址最高；<code>malloc</code> 在 bin 都无合适块时从 top 切分，不够则调用 <code>sysmalloc</code> 扩展（<code>sbrk</code> 或 <code>mmap</code>）。",
        [C.span(M35, "malloc/malloc.c", 4369, 4388, must=["victim = av->top", "chunk2mem (victim)"]), C.line(M35, "malloc/malloc.c", 2547, must="sysmalloc (INTERNAL_SIZE_T nb, mstate av)")])
    add("tcache", "Thread-Local Cache",
        "每线程一份的 64 格缓存：<code>counts[64]</code>（<code>uint16_t</code>）加 <code>entries[64]</code>（指针），整体 0x280 字节；<code>free</code> 优先入 tcache，<code>malloc</code> 优先从 tcache 取，命中路径不拿 arena 锁。",
        [C.span(M35, "malloc/malloc.c", 3126, 3142, must=["typedef struct tcache_entry", "typedef struct tcache_perthread_struct", "uint16_t counts[TCACHE_MAX_BINS]", "tcache_entry *entries[TCACHE_MAX_BINS]"]), C.line(M35, "malloc/malloc.c", 3145, must="static __thread tcache_perthread_struct *tcache")])
    add("tcache_entry", "tcache_entry",
        "把空闲 chunk 的用户区当作节点：<code>next</code> 指向下一块（2.35 用 safe-linking 编码），<code>key</code> 用来识别 double free（2.35 是随机 <code>uintptr_t</code>，2.31 是 <code>tcache_perthread_struct *</code>）。",
        [C.span(M35, "malloc/malloc.c", 3126, 3131, must=["tcache_entry *next;", "uintptr_t key;"]), C.span(M31, "malloc/malloc.c", 2894, 2900, must=["struct tcache_entry *next;", "struct tcache_perthread_struct *key;"])])
    add("tcache poisoning", "tcache poisoning",
        "改写已释放 tcache 块的 <code>next</code>，让下一次同尺寸 <code>malloc</code> 返回目标地址；2.35 起 <code>next</code> 被 <code>PROTECT_PTR</code> 保护，需要堆泄漏并按 <code>((pos &gt;&gt; 12) ^ target)</code> 编码，且目标需 16 字节对齐。",
        [C.line(H2H, "glibc_2.31/tcache_poisoning.c", 34, must="b[0] = (intptr_t)&stack_var"), C.line(H2H, "glibc_2.35/tcache_poisoning.c", 50, must="b[0] ="), C.span(M35, "malloc/malloc.c", 349, 351, must=["PROTECT_PTR(pos, ptr)", "REVEAL_PTR(ptr)"])])
    add("safe-linking", "Safe-Linking",
        "用 <code>((pos &gt;&gt; 12) ^ ptr)</code> 编码单链表 <code>next</code>（fastbin 与 tcache），把地址随机化里的位借来混淆指针；<code>REVEAL_PTR</code> 做逆运算。",
        [C.span(M35, "malloc/malloc.c", 340, 351, must=["Safe-Linking", "PROTECT_PTR(pos, ptr)", "REVEAL_PTR(ptr)"])])
    add("fastbin dup", "Fastbin Dup / Duplicate Free",
        "利用 fastbin 的 double-free 检查只比较表头（<code>old == p</code>），通过交替释放 <code>a, b, a</code> 让同一块在单链表里出现两次，从而两次 malloc 返回同一地址。",
        [C.line(M35, "malloc/malloc.c", 4538, must="old == p"), C.line(M35, "malloc/malloc.c", 4539, must="double free or corruption (fasttop)")])
    add("unsafe unlink", "Unsafe Unlink",
        "伪造空闲块的 <code>fd</code>/<code>bk</code> 使其指向目标附近，触发合并摘链时写出指针；现代 glibc 的 <code>unlink_chunk</code> 会检查 <code>fd-&gt;bk == p &amp;&amp; bk-&gt;fd == p</code>，故 how2heap 需要构造“互相指向”的假链。",
        [C.span(M35, "malloc/malloc.c", 1626, 1638, must=["unlink_chunk (mstate av, mchunkptr p)", "corrupted double-linked list", "fd->bk = bk"]), C.span(H2H, "glibc_2.35/unsafe_unlink.c", 49, 54, must=["free(chunk1_ptr)", "chunk0_ptr[3] ="])])
    add("tcache stashing unlink attack", "tcache Stashing Unlink Attack",
        "小桶（smallbin）分配触发 stash 时，若 <code>tcache-&gt;counts</code> 未满会调用 <code>tcache_put</code>；攻击者改写 <code>victim-&gt;bk</code> 可让 <code>tcache_put</code> 的写入落到目标地址，常需 <code>calloc</code> 触发（<code>calloc</code> 不走 tcache 快路径）。",
        [C.span(M35, "malloc/malloc.c", 3922, 3939, must=["tcache->counts[tc_idx] < mp_.tcache_count", "tcache_put (tc_victim, tc_idx)"]), C.span(H2H, "glibc_2.35/tcache_stashing_unlink_attack.c", 14, 22, must=["calloc", "stack_var[3]"])])
    add("house of spirit", "House of Spirit",
        "在可写区域（如栈）伪造一个带合法 <code>size</code> 的假 chunk，并让 <code>free</code> 收到指向它的指针；块进入 fastbin/tcache 后，下一次同尺寸 <code>malloc</code> 返回该伪造地址。",
        [C.span(H2H, "glibc_2.35/house_of_spirit.c", 38, 44, must=["free(victim)", "calloc(1, 0x30)"])])
    add("house of force", "House of Force",
        "覆盖 top chunk 的 <code>size</code> 为极大值，再通过一次超大 <code>malloc</code> 让 top 被“切”到目标地址附近，使下一次分配返回任意地址；受 top size 校验与版本补丁影响，how2heap 标注适用于 &lt; 2.29。",
        [C.span(H2H, "glibc_2.27/house_of_force.c", 45, 74, must=["top chunk"]) ])
    add("house of botcake", "House of Botcake",
        "结合 tcache 与 unsorted：先把 tcache 填满再释放 <code>victim</code> 触发与前一块的合并，随后从 tcache 取出一个块腾出空位，再释放同一地址绕过 <code>key</code> 查重，得到重复分配。",
        [C.span(H2H, "glibc_2.35/house_of_botcake.c", 56, 77, must=["free"])])
    add("house of einherjar", "House of Einherjar",
        "用单字节空字符溢出清掉下一块的 <code>PREV_INUSE</code> 并伪造 <code>prev_size</code>，使 <code>free</code> 向后合并到攻击者构造的假 chunk；假块需通过 <code>unlink_chunk</code> 的链表校验。",
        [C.span(H2H, "glibc_2.35/house_of_einherjar.c", 77, 136, must=["free"])])
    add("large bin attack", "Large Bin Attack",
        "利用 large bin 插入/排序时对 <code>fd_nextsize</code>/<code>bk_nextsize</code> 的写入，把堆地址或大值写到任意地址；2.30+ 增加了对 <code>bk_nextsize</code> 等的一致性检查，how2heap 的 <code>large_bin_attack.c</code> 展示了 2.35 下的可用路径。",
        [C.span(H2H, "glibc_2.35/large_bin_attack.c", 72, 91, must=["target"])])
    add("overlapping chunks", "Overlapping Chunks",
        "改写空闲块的 <code>size</code> 使其覆盖相邻仍在使用的 chunk，后续分配得到互相重叠的内存区域，可用于改指针/元数据；2.29 起 unsorted 检查收紧，how2heap 将其标注为 &lt; 2.29。")
    add("double free", "Double Free",
        "同一指针被释放两次；tcache 通过 <code>key</code> + 遍历链表查重，fastbin 通过 <code>old == p</code> 查表头，normal 路径通过 <code>p == av-&gt;top</code>、<code>!prev_inuse(nextchunk)</code> 等检查拦截。")
    add("use-after-free", "Use-After-Free (UAF)",
        "释放后继续使用指针读写已归还给分配器的内存；由于空闲块用户区被复用为 <code>next</code>/<code>fd</code>/<code>bk</code>，UAF 写就能直接改链表指针。")
    add("malloc_printerr", "malloc_printerr / malloc(): error messages",
        "分配器发现元数据不一致时打印的错误入口（如 <code>free(): invalid size</code>、<code>malloc(): unaligned tcache chunk detected</code>、<code>corrupted double-linked list</code>）；攻击脚本常见的报错就来自这里，可用来反推踩到了哪条检查。",
        [C.line(M35, "malloc/malloc.c", 4443, must="free(): invalid size"), C.line(M35, "malloc/malloc.c", 3195, must="unaligned tcache chunk")])
    add("ptmalloc2", "ptmalloc2",
        "glibc 使用的分配器实现（代码在 <code>malloc/malloc.c</code> 与 <code>malloc/arena.c</code> 等），采用 chunk + arena + bins + tcache 的多层结构；本课所有源码结论均指 glibc 2.35 与对照版 2.31。")
    add("GLIBC_TUNABLES / mallopt", "GLIBC_TUNABLES / mallopt",
        "两套运行期调参入口：环境变量 <code>GLIBC_TUNABLES=glibc.malloc.*</code> 在启动时经 <code>TUNABLE_GET</code> 写入 <code>mp_</code>；<code>mallopt(param, value)</code> 在程序内按 <code>M_*</code> 编号分派 setter。",
        [C.span(M35, "malloc/arena.c", 351, 365, must=["TUNABLE_GET (tcache_count", "TUNABLE_GET (mxfast"]), C.span(M35, "malloc/malloc.h", 133, 141, must=["M_TRIM_THRESHOLD", "M_ARENA_MAX"])])
    return G


# ===================================================================== checks
def build_checks(C: Ctx) -> list[dict]:
    """阶段 5 自检清单：逐条给出可信度与取证方式。"""
    K = []
    def add(item, verdict, basis, refs=None):
        K.append({"item": item, "verdict": verdict, "basis": basis, "refs": refs or []})

    add("结构体字段偏移（malloc_chunk 0x30、arena.top=0x60、bins=0x70、tcache_perthread_struct=0x280）",
        "源码明确",
        "由 tools/scan.py 解析 struct 定义并按 x86-64 LP64 计算，断言写在 scan.py:549-554；字段表在 data/facts.json。",
        [C.span("course", "tools/scan.py", 549, 554, must=["assert top_off == 0x60", "assert bins_off == 0x70"])])
    add("栈帧偏移（无 Canary：buf 到 ret 0x28；有 Canary：buf 到 Canary 0x28、到 ret 0x38）",
        "源码明确（对生成的汇编而言）",
        "解析 labs/build/stack_demo*.s 的 leaq/fs:40/retq 指令得到；不是从最终 ELF 实测，换编译器或优化级别需重新生成。",
        [C.course("labs/build/stack_demo.s", 25, must="leaq"), C.course("labs/build/stack_demo.s", 37, must="retq"), C.course("labs/build/stack_demo_canary.s", 37, must="-8(%rbp)")])
    add("Canary 低字节为 0、经 fs 段写入 TCB、失败调用 __stack_chk_fail",
        "源码明确",
        "dl-osinfo.h:40 清低字节；stackguard-macros.h:5 读 fs；libc-start.c:312-314 写入；stack_chk_fail.c:24 与 fortify_fail.c:26 给出失败路径。",
        [C.line(M35, "sysdeps/generic/dl-osinfo.h", 40, must="ret &=" if False else "ret.num &= ~(uintptr_t) 0xff"), C.line(M35, "debug/stack_chk_fail.c", 24, must="stack smashing detected")])
    add("tcache 快路径：counts[tc_idx] > 0 时 tcache_get 且不进入 arena 锁",
        "源码明确",
        "__libc_malloc:3309-3315 与 :3319-3327 的 SINGLE_THREAD_P / arena_get 对照。",
        [C.span(M35, "malloc/malloc.c", 3309, 3315, must="tcache_get (tc_idx)"), C.line(M35, "malloc/malloc.c", 3319, must="SINGLE_THREAD_P")])
    add("free 进 tcache 的条件：tc_idx < mp_.tcache_bins 且 counts < mp_.tcache_count；否则走 fastbin",
        "源码明确",
        "_int_free:4450 与 :4479-4484；fastbin 条件在 :4493。",
        [C.span(M35, "malloc/malloc.c", 4479, 4484, must=["mp_.tcache_count", "tcache_put (p, tc_idx)", "return;"])])
    add("2.35 的 tcache_entry.next 与 fastbin fd 使用 safe-linking；2.31 为明文",
        "源码明确（2.35）/ 源码明确（2.31 差异由 diffChecks 核对）",
        "PROTECT_PTR/REVEAL_PTR 定义在 2.35 malloc.c:349-351；_int_free:4540 编 fastbin；tcache_put:3183 编 next；diffChecks 断言 protect_ptr_in_2_35=true、protect_ptr_in_2_31=false。",
        [C.span(M35, "malloc/malloc.c", 349, 351, must=["PROTECT_PTR(pos, ptr)", "REVEAL_PTR(ptr)"]), C.line(M35, "malloc/malloc.c", 3183, must="PROTECT_PTR (&e->next")])
    add("2.35 的 tcache key 是随机 uintptr_t；2.31 是 tcache_perthread_struct *",
        "源码明确",
        "2.35 malloc.c:3126-3131 与 :3147-3148；2.31 malloc.c:2894-2911；scan.py 以 diffChecks 核对类型。",
        [C.span(M35, "malloc/malloc.c", 3147, 3148, must="static uintptr_t tcache_key"), C.span(M31, "malloc/malloc.c", 2894, 2900, must="struct tcache_perthread_struct *key;")])
    add("2.35 不再调用 __free_hook/__malloc_hook",
        "源码明确 + 注释说明",
        "NEWS:514-518 声明 hooks 移除；scan.py diffChecks 统计 2.35 malloc.c 中 __free_hook 调用数为 0、2.31 为 2。",
        [C.span(M35, "NEWS", 514, 518, must=["__malloc_hook", "__free_hook"])])
    add("USE_TCACHE 默认参与编译（experimental-malloc=yes → -DUSE_TCACHE=1）",
        "源码明确",
        "configure.ac:311-315 设默认值；malloc/Makefile:290-294 据此追加 -DUSE_TCACHE=1/0。",
        [C.span(M35, "configure.ac", 311, 315, must="experimental_malloc=yes"), C.span(M35, "malloc/Makefile", 290, 294, must="-DUSE_TCACHE=1")])
    add("mallopt 与 GLIBC_TUNABLES 写入同一组 mp_ 字段",
        "源码明确",
        "arena.c:351-365 的 TUNABLE_GET 调到 do_set_*；mallopt:5450-5513 按 M_* 调到同一批 setter（如 do_set_mxfast、do_set_tcache_count）。",
        [C.span(M35, "malloc/arena.c", 351, 365, must="TUNABLE_GET (tcache_count"), C.span(M35, "malloc/malloc.c", 5471, 5513, must=["case M_MXFAST:", "return res;"])])
    add("arena_max 设置后 arena_test 不再起作用；arena_test 触发按核数计算上限",
        "源码明确 + 注释说明",
        "arena.c:934-959 及其中注释原文：If arena_max is set the value of arena_test is irrelevant.",
        [C.span(M35, "malloc/arena.c", 934, 959, must=["arena_test is irrelevant", "NARENAS_FROM_NCORES (n)"])])
    add("释放大 mmapped 块会动态抬高 mmap_threshold / trim_threshold，mallopt 可冻结",
        "源码明确",
        "__libc_free:3372-3381 检查 no_dyn_threshold；do_set_* 在 :5316/:5326/:5336/:5346 置 no_dyn_threshold=1。",
        [C.span(M35, "malloc/malloc.c", 3372, 3381, must="mp_.trim_threshold = 2 * mp_.mmap_threshold"), C.line(M35, "malloc/malloc.c", 5336, must="mp_.no_dyn_threshold = 1")])
    add("how2heap 每条利用实验的适用版本与关键行",
        "源码明确（对 README 与实验 .c 文件）",
        "scan.py 解析 README 技术表 37 行与 17 个重点文件行数；引用时用 span 锚文本校验（2026-11-15 快照 commit 0205b88）。",
        [C.line("how2heap", "README.md", 26, must="large_bin_attack.c"), C.line("how2heap", "README.md", 33, must="tcache_poisoning.c"), C.line("how2heap", "README.md", 35, must="house_of_botcake.c")])
    add("tcache_poisoning 在 2.31 直接写明文 next；2.35 需堆泄漏后异或编码且目标 16 字节对齐",
        "源码明确（对实验代码）+ 源码明确（对 glibc 检查）",
        "2.31 实验 :34 直接赋值；2.35 实验 :24-31 对齐筛选、:50 异或编码；tcache_get:3194 对齐检查。",
        [C.span(H2H, "glibc_2.31/tcache_poisoning.c", 22, 44, must=["free(a)", "b[0] = (intptr_t)&stack_var", "2nd malloc(128)"]), C.line(H2H, "glibc_2.35/tcache_poisoning.c", 50, must="b[0] ="), C.line(M35, "malloc/malloc.c", 3194, must="aligned_OK (e)")])
    add("unsorted bin 的完整性检查（size、next->prev_size、bck->fd、prev_inuse）是 2.35 的真实代码",
        "源码明确",
        "_int_malloc:4000-4012 逐条 malloc_printerr。",
        [C.span(M35, "malloc/malloc.c", 4000, 4012, must=["malloc(): invalid size (unsorted)", "malloc(): unsorted double linked list corrupted", "malloc(): invalid next->prev_inuse (unsorted)"])])
    add("本课靶场二进制未在 macOS 上实际编译/运行；exploit_stack.py 未实际执行",
        "未确认",
        "本机为 macOS x86_64，Apple clang 21，无 Linux gcc/ELF 运行环境；只有交叉生成的汇编（labs/build/*.s）是真实产物。labs/README.md 与 exploit_stack.py:7 已注明需在 Linux 上验证。",
        [C.course("labs/exploit_stack.py", 7, must="未在 macOS 主机上执行")])
    add("gcc -O0 编译后的栈偏移与 clang 交叉生成结果是否一致",
        "未确认",
        "本课偏移取自 clang 交叉生成的 .s；未在 Linux 上用 gcc 编译同一份 stack_demo.c 实测对比。labs/README.md 提示以实际二进制为准。")
    add("网络 socket / TCP 协议栈细节、内核 ASLR 与页表行为",
        "未确认",
        "不在本课克隆的 glibc/how2heap 源码范围；课程只使用“fd 读入字节”的抽象，不宣称这些机制的源码行号。")
    add("checksec / gdb(+pwndbg) / ROPgadget / pwntools 的行为",
        "未确认",
        "外部工具，未在本次克隆的仓库中取证；仅引用课程脚本中的调用方式（exploit_stack.py:9,13,17）。",
        [C.span("course", "labs/exploit_stack.py", 9, 17, must=["from pwn import", "process("])])
    add("MALLOC_CHECK_ 与 glibc.malloc.check 对 SUID/SGID 的差异",
        "注释说明",
        "manual/tunables.texi:128-133 原文说 glibc.malloc.check 默认对 SUID/SGID 禁用，可用 /etc/suid-debug 重新启用；本课未对其它 tunable 逐一验证。",
        [C.span(M35, "manual/tunables.texi", 128, 133, must=["SUID and SGID binaries", "/etc/suid-debug"])])
    add("“<code>malloc(0)</code> 返回最小 chunk”与“未泄漏堆地址时 2.35 tcache poisoning 失败”属逻辑推断",
        "推断",
        "由 request2size / tc_idx 与 PROTECT_PTR 的输入要求推出；未做运行实验，故不标为源码明确事实。",
        [C.span(M35, "malloc/malloc.c", 1331, 1334, must="request2size(req)"), C.span(M35, "malloc/malloc.c", 349, 351, must="PROTECT_PTR(pos, ptr)")])
    return K


# ===================================================================== repos
def build_repos(facts: dict) -> list[dict]:
    s = facts["sources"]
    return [
        {"name": "glibc 2.35（主基线）", "repo": "bminor/glibc", "ref": s["glibc-2.35"]["ref"],
         "commit": s["glibc-2.35"]["date"], "kind": s["glibc-2.35"]["kind"],
         "local": "~/git/glibc-2.35", "url": s["glibc-2.35"]["url"],
         "use": "malloc/malloc.c 的 chunk/arena/tcache/参数、csu/libc-start.c 与 sysdeps 的 Canary、debug/*_fail.c、elf/dl-tunables.c 与 manual/tunables.texi"},
        {"name": "glibc 2.31（对照版）", "repo": "bminor/glibc", "ref": s["glibc-2.31"]["ref"],
         "commit": s["glibc-2.31"]["date"], "kind": s["glibc-2.31"]["kind"],
         "local": "~/git/glibc-2.31", "url": s["glibc-2.31"]["url"],
         "use": "对照 tcache_entry（明文 next、结构体指针 key）、hooks 仍生效、__libc_calloc 等差异；how2heap glibc_2.31 实验的配套 libc"},
        {"name": "how2heap", "repo": "shellphish/how2heap", "ref": s["how2heap"]["ref"],
         "commit": s["how2heap"]["commit"], "kind": "git clone（经 gitclone.com 镜像）",
         "local": "~/git/how2heap", "url": s["how2heap"]["url"],
         "use": "堆利用实验源码（glibc_2.23/2.31/2.35 等按版本分目录）、README 技术表、Makefile/glibc_run.sh/Dockerfile 构建运行入口"},
        {"name": "本课程靶场", "repo": "本页目录", "ref": s["course"]["ref"],
         "commit": "—", "kind": "随课程发布", "local": "course/pwn-overflow/labs",
         "url": s["course"]["url"],
         "use": "stack_demo.c / heap_demo.c / Makefile / exploit_stack.py / build/*.s（clang 交叉生成的汇编，供脚本解析栈帧）"},
    ]
