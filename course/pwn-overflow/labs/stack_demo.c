/*
 * stack_demo.c — x86-64 栈溢出靶场（Linux x86-64 + glibc）
 *
 * 编译（见 Makefile）：
 *   make stack_demo          无 Canary、无 PIE：返回地址可被直接覆盖
 *   make stack_demo_canary   开启 Canary：覆盖时触发 __stack_chk_fail
 *
 * 仅用于本地靶场与授权教学，请勿用于未授权目标。
 */
#include <stdio.h>
#include <unistd.h>

/* ret2text 的目标：正常情况下不会被调用 */
__attribute__((noinline))
void win(void)
{
    puts("[+] win() reached: control flow hijacked");
}

__attribute__((noinline))
void vuln(void)
{
    char buf[32];
    /* 漏洞点：缓冲区只有 32 字节，却允许读入最多 128 字节 */
    ssize_t n = read(0, buf, 128);
    printf("read %zd bytes into buf at %p\n", n, (void *)buf);
}

int main(void)
{
    setvbuf(stdout, NULL, _IONBF, 0); /* 关闭 stdout 缓冲，输出顺序更直观 */
    vuln();
    puts("normal return from vuln()");
    return 0;
}
