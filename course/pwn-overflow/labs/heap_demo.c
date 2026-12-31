/*
 * heap_demo.c — 堆溢出改写相邻 chunk 元数据（Linux x86-64 + glibc）
 *
 * 编译：make heap_demo
 * 预期：free(b) 时 glibc 发现 b 的 size 已被破坏，输出
 *       "free(): invalid size" 并 abort。不同 glibc 版本提示可能略有差异。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* 从用户指针反推 chunk 头：chunk = mem - 0x10（x86-64） */
static void show_chunk(const char *name, char *p)
{
    unsigned long *hdr = (unsigned long *)p - 2;
    printf("%-18s user=%p chunk=%p prev_size=%#lx size=%#lx\n",
           name, (void *)p, (void *)hdr, hdr[0], hdr[1]);
}

int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0);

    char *a = malloc(0x28);  /* request 0x28 -> chunk 0x30 */
    char *b = malloc(0x28);
    char *c = malloc(0x28);
    show_chunk("a", a);
    show_chunk("b", b);
    show_chunk("c", c);

    strcpy(a, "AAAA");       /* a 处于 in-use 状态 */
    show_chunk("b(before)", b);

    /* 漏洞模拟：a 的可用区只有 0x28 字节，却写入 0x30 字节。
       a 用户区偏移 0x28 处正是 b 的 size 字段。 */
    memset(a, 'A', 0x30);
    show_chunk("b(after overflow)", b);

    free(b);                 /* glibc 检查到非法 size，abort */
    puts("not reached: glibc should have aborted");
    return 0;
}
