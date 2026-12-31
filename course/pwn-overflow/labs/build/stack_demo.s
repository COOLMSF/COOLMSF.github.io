	.file	"stack_demo.c"
	.text
	.globl	win                             # -- Begin function win
	.p2align	4
	.type	win,@function
win:                                    # @win
# %bb.0:
	pushq	%rbp
	movq	%rsp, %rbp
	movabsq	$.L.str, %rdi
	callq	puts
	popq	%rbp
	retq
.Lfunc_end0:
	.size	win, .Lfunc_end0-win
                                        # -- End function
	.globl	vuln                            # -- Begin function vuln
	.p2align	4
	.type	vuln,@function
vuln:                                   # @vuln
# %bb.0:
	pushq	%rbp
	movq	%rsp, %rbp
	subq	$48, %rsp
	leaq	-32(%rbp), %rsi
	xorl	%edi, %edi
	movl	$128, %edx
	callq	read
	movq	%rax, -40(%rbp)
	movq	-40(%rbp), %rsi
	leaq	-32(%rbp), %rdx
	movabsq	$.L.str.1, %rdi
	movb	$0, %al
	callq	printf
	addq	$48, %rsp
	popq	%rbp
	retq
.Lfunc_end1:
	.size	vuln, .Lfunc_end1-vuln
                                        # -- End function
	.globl	main                            # -- Begin function main
	.p2align	4
	.type	main,@function
main:                                   # @main
# %bb.0:
	pushq	%rbp
	movq	%rsp, %rbp
	subq	$16, %rsp
	movl	$0, -4(%rbp)
	movq	stdout, %rdi
	xorl	%eax, %eax
	movl	%eax, %ecx
	movl	$2, %edx
	movq	%rcx, %rsi
	callq	setvbuf
	callq	vuln
	movabsq	$.L.str.2, %rdi
	callq	puts
	xorl	%eax, %eax
	addq	$16, %rsp
	popq	%rbp
	retq
.Lfunc_end2:
	.size	main, .Lfunc_end2-main
                                        # -- End function
	.type	.L.str,@object                  # @.str
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str:
	.asciz	"[+] win() reached: control flow hijacked"
	.size	.L.str, 41

	.type	.L.str.1,@object                # @.str.1
.L.str.1:
	.asciz	"read %zd bytes into buf at %p\n"
	.size	.L.str.1, 31

	.type	.L.str.2,@object                # @.str.2
.L.str.2:
	.asciz	"normal return from vuln()"
	.size	.L.str.2, 26

	.ident	"Apple clang version 21.0.0 (clang-2100.1.1.101)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
	.addrsig_sym puts
	.addrsig_sym vuln
	.addrsig_sym read
	.addrsig_sym printf
	.addrsig_sym setvbuf
	.addrsig_sym stdout
