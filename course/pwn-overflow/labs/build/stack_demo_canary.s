	.file	"stack_demo.c"
	.text
	.globl	win                             # -- Begin function win
	.p2align	4
	.type	win,@function
win:                                    # @win
# %bb.0:
	pushq	%rbp
	movq	%rsp, %rbp
	subq	$16, %rsp
	movq	%fs:40, %rax
	movq	%rax, -8(%rbp)
	movl	$.L.str, %edi
	callq	puts
	movq	%fs:40, %rax
	movq	-8(%rbp), %rcx
	cmpq	%rcx, %rax
	jne	.LBB0_2
# %bb.1:
	addq	$16, %rsp
	popq	%rbp
	retq
.LBB0_2:
	callq	__stack_chk_fail@PLT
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
	subq	$80, %rsp
	movq	%fs:40, %rax
	movq	%rax, -8(%rbp)
	xorl	%edi, %edi
	movl	%edi, -60(%rbp)                 # 4-byte Spill
	leaq	-48(%rbp), %rsi
	movq	%rsi, -72(%rbp)                 # 8-byte Spill
	movl	$128, %edx
	callq	read
	movq	-72(%rbp), %rdx                 # 8-byte Reload
	movq	%rax, %rcx
	movl	-60(%rbp), %eax                 # 4-byte Reload
	movq	%rcx, -56(%rbp)
	movq	-56(%rbp), %rsi
	movl	$.L.str.1, %edi
                                        # kill: def $al killed $al killed $eax
	callq	printf
	movq	%fs:40, %rax
	movq	-8(%rbp), %rcx
	cmpq	%rcx, %rax
	jne	.LBB1_2
# %bb.1:
	addq	$80, %rsp
	popq	%rbp
	retq
.LBB1_2:
	callq	__stack_chk_fail@PLT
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
	movq	%fs:40, %rax
	movq	%rax, -8(%rbp)
	movl	$0, -12(%rbp)
	movq	stdout(%rip), %rdi
	xorl	%eax, %eax
	movl	%eax, %ecx
	movl	$2, %edx
	movq	%rcx, %rsi
	callq	setvbuf
	callq	vuln
	movl	$.L.str.2, %edi
	callq	puts
	movq	%fs:40, %rax
	movq	-8(%rbp), %rcx
	cmpq	%rcx, %rax
	jne	.LBB2_2
# %bb.1:
	xorl	%eax, %eax
	addq	$16, %rsp
	popq	%rbp
	retq
.LBB2_2:
	callq	__stack_chk_fail@PLT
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
	.addrsig_sym __stack_chk_fail
	.addrsig_sym stdout
