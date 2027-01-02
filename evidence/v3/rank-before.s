	.arch armv8-a+crypto
	.file	"now.c"
	.text
	.section	.rodata.str1.8,"aMS",@progbits,1
	.align	3
.LC0:
	.string	"index out of bounds"
	.text
	.align	2
	.p2align 5,,15
	.type	__ra_job_sort, %function
__ra_job_sort:
.LFB31:
	.cfi_startproc
	stp	x29, x30, [sp, -112]!
	.cfi_def_cfa_offset 112
	.cfi_offset 29, -112
	.cfi_offset 30, -104
	mov	x29, sp
	stp	x23, x24, [sp, 48]
	.cfi_offset 23, -64
	.cfi_offset 24, -56
	uxtw	x23, w1
	mov	x1, 4
	stp	x21, x22, [sp, 32]
	.cfi_offset 21, -80
	.cfi_offset 22, -72
	mov	w22, w0
	mov	x0, x23
	stp	x19, x20, [sp, 16]
	.cfi_offset 19, -96
	.cfi_offset 20, -88
	mov	w20, 26125
	movk	w20, 0x19, lsl 16
	stp	x25, x26, [sp, 64]
	stp	x27, x28, [sp, 80]
	.cfi_offset 25, -48
	.cfi_offset 26, -40
	.cfi_offset 27, -32
	.cfi_offset 28, -24
	mov	x28, x23
	bl	rc_vector
	mov	x1, 4
	mov	x24, x0
	mov	x0, x23
	bl	rc_vector
	mov	w1, 62303
	mov	x26, x0
	movk	w1, 0x3c6e, lsl 16
	madd	w19, w22, w20, w1
	madd	w21, w19, w20, w1
	madd	w20, w21, w20, w1
	cmp	w23, 4095
	bls	.L2
	mov	w1, 59281
	mov	w0, 21300
	add	x27, x24, 1024
	mov	x4, x24
	movk	w1, 0x979, lsl 16
	movk	w0, 0xaaf9, lsl 16
	b	.L3
	.p2align 2,,3
.L28:
	mov	w19, w21
	mov	w21, w25
.L3:
	lsr	w3, w19, 20
	mov	w25, w20
	madd	w20, w22, w1, w0
	mov	w22, w19
	str	w3, [x4], 4
	cmp	x27, x4
	bne	.L28
	movi	v27.4s, 0
	movi	v24.4s, 0x1
	add	x1, x24, 1008
	mov	x0, x24
	mov	v26.16b, v27.16b
	mov	v25.16b, v27.16b
	mov	v23.16b, v27.16b
.L7:
	ldr	q28, [x0, 4]
	ldr	q31, [x0], 16
	cmhi	v29.4s, v28.4s, v31.4s
	cmhi	v30.4s, v31.4s, v28.4s
	cmeq	v31.4s, v31.4s, v28.4s
	and	v29.16b, v24.16b, v29.16b
	and	v30.16b, v24.16b, v30.16b
	sub	v27.4s, v27.4s, v31.4s
	orr	v25.16b, v25.16b, v29.16b
	orr	v26.16b, v26.16b, v30.16b
	cmp	x0, x1
	bne	.L7
	ext	v30.16b, v25.16b, v23.16b, #8
	ext	v31.16b, v26.16b, v23.16b, #8
	add	x0, x24, 1016
	ldp	w2, w3, [x0]
	ldp	w4, w1, [x0, -8]
	orr	v30.16b, v30.16b, v25.16b
	orr	v31.16b, v31.16b, v26.16b
	cmp	w2, w3
	cset	w22, cc
	ext	v29.16b, v30.16b, v23.16b, #4
	ext	v23.16b, v31.16b, v23.16b, #4
	cmp	w4, w1
	ccmp	w2, w1, 2, cs
	cset	w6, hi
	cmp	w2, w3
	cset	w0, hi
	cmp	w4, w1
	orr	v30.16b, v29.16b, v30.16b
	orr	v23.16b, v23.16b, v31.16b
	ccmp	w2, w1, 0, ls
	cset	w5, cc
	fmov	w7, s30
	orr	w22, w22, w7
	fmov	w7, s23
	orr	w22, w22, w6
	eor	w22, w22, 1
	orr	w0, w0, w7
	orr	w0, w0, w5
	eor	w0, w0, 1
	orr	w22, w22, w0
	cbnz	w22, .L9
	addv	s31, v27.4s
	cmp	w4, w1
	cset	w4, eq
	cmp	w2, w1
	cinc	w4, w4, eq
	mov	x1, 4
	cmp	w2, w3
	fmov	w0, s31
	cinc	w0, w0, eq
	add	w4, w4, w0
	lsl	w4, w4, 1
	cmp	w4, 255
	cset	w0, hi
	add	w0, w0, 1
	ubfiz	x0, x0, 12, 2
	str	w4, [sp, 108]
	bl	calloc
	cbz	x0, .L9
	ldr	w4, [sp, 108]
	mov	x2, x24
	.p2align 5,,15
.L10:
	ldr	w1, [x2], 4
	lsl	x1, x1, 2
	ldr	w3, [x0, x1]
	add	w3, w3, 1
	str	w3, [x0, x1]
	cmp	x2, x27
	bne	.L10
	mov	x1, 1028
	mov	w11, 59281
	mov	w10, 21300
	sub	w9, w28, #257
	add	x9, x1, w9, uxtw 2
	mov	w6, w20
	mov	w5, w25
	add	x9, x24, x9
	mov	w1, w21
	mov	w3, w19
	movk	w11, 0x979, lsl 16
	movk	w10, 0xaaf9, lsl 16
	.p2align 5,,15
.L11:
	lsr	w7, w1, 20
	mov	w8, w6
	madd	w6, w3, w11, w10
	mov	w3, w1
	mov	w1, w5
	mov	w5, w8
	str	w7, [x2], 4
	cmp	x9, x2
	bne	.L11
	mov	w8, 59281
	mov	w7, 21300
	mov	w2, 256
	movk	w8, 0x979, lsl 16
	movk	w7, 0xaaf9, lsl 16
	.p2align 5,,15
.L12:
	lsr	w1, w21, 20
	madd	w5, w19, w8, w7
	mov	w6, w2
	lsl	x1, x1, 2
	add	w2, w2, 1
	ldr	w3, [x0, x1]
	mov	w19, w21
	mov	w21, w25
	mov	w25, w20
	mov	w20, w5
	add	w3, w3, 1
	str	w3, [x0, x1]
	cmp	w28, w2
	bne	.L12
	cmp	w4, 255
	bls	.L13
	mov	x1, 0
	add	x7, x0, 16384
	.p2align 5,,15
.L14:
	ldr	w3, [x0, x1]
	str	w22, [x0, x1]
	add	w22, w22, w3
	str	w22, [x7, x1]
	add	x1, x1, 4
	cmp	x1, 16384
	bne	.L14
	mov	x1, 0
	lsr	w11, w2, 1
	lsr	w10, w2, 1
	.p2align 5,,15
.L15:
	ldr	w3, [x24, x1, lsl 2]
	sub	w9, w6, w1
	sub	w8, w6, w1
	lsl	x3, x3, 2
	ldr	w4, [x0, x3]
	add	w5, w4, 1
	str	w1, [x26, w4, uxtw 2]
	add	x1, x1, 1
	ldr	w4, [x24, x9, lsl 2]
	str	w5, [x0, x3]
	lsl	x4, x4, 2
	ldr	w3, [x7, x4]
	sub	w3, w3, #1
	str	w3, [x7, x4]
	str	w8, [x26, w3, uxtw 2]
	cmp	x10, x1
	bne	.L15
	tbz	x2, 0, .L48
	ldr	w1, [x24, x10, lsl 2]
	ldr	w1, [x0, x1, lsl 2]
	str	w11, [x26, x1, lsl 2]
.L48:
	bl	free
	b	.L21
	.p2align 2,,3
.L2:
	mov	w0, 0
	cbz	w23, .L50
.L5:
	sub	w4, w28, #1
	uxtw	x1, w0
	sub	w4, w4, w0
	add	x0, x24, 4
	add	x3, x24, x1, lsl 2
	add	x4, x4, x1
	mov	w5, 59281
	mov	w1, 21300
	add	x4, x0, x4, lsl 2
	movk	w5, 0x979, lsl 16
	movk	w1, 0xaaf9, lsl 16
	.p2align 5,,15
.L20:
	lsr	w0, w19, 20
	mov	w2, w20
	madd	w20, w22, w5, w1
	mov	w22, w19
	mov	w19, w21
	mov	w21, w2
	str	w0, [x3], 4
	cmp	x3, x4
	bne	.L20
	mov	w1, w28
	mov	w4, 0
	mov	w3, 0
	mov	x2, x26
	mov	x0, x24
	bl	rc_order
.L21:
	adrp	x25, .LC0
	mov	x20, 0
	mov	w19, 0
	add	x25, x25, :lo12:.LC0
	.p2align 5,,15
.L23:
	ldr	w21, [x26, x20, lsl 2]
	lsl	w1, w19, 5
	sub	w19, w1, w19
	uxtw	x22, w21
	cmp	x23, x22
	bls	.L51
.L24:
	ldr	w0, [x24, x22, lsl 2]
	add	x20, x20, 1
	eor	w21, w21, w0
	add	w19, w21, w19
	cmp	x23, x20
	beq	.L1
.L52:
	cmp	x23, x20
	bhi	.L23
	mov	x0, x25
	bl	fail
	ldr	w21, [x26, x20, lsl 2]
	lsl	w1, w19, 5
	sub	w19, w1, w19
	uxtw	x22, w21
	cmp	x23, x22
	bhi	.L24
.L51:
	mov	x0, x25
	add	x20, x20, 1
	bl	fail
	ldr	w0, [x24, x22, lsl 2]
	eor	w21, w21, w0
	add	w19, w21, w19
	cmp	x23, x20
	bne	.L52
.L1:
	ldp	x21, x22, [sp, 32]
	mov	w0, w19
	ldp	x19, x20, [sp, 16]
	ldp	x23, x24, [sp, 48]
	ldp	x25, x26, [sp, 64]
	ldp	x27, x28, [sp, 80]
	ldp	x29, x30, [sp], 112
	.cfi_remember_state
	.cfi_restore 30
	.cfi_restore 29
	.cfi_restore 27
	.cfi_restore 28
	.cfi_restore 25
	.cfi_restore 26
	.cfi_restore 23
	.cfi_restore 24
	.cfi_restore 21
	.cfi_restore 22
	.cfi_restore 19
	.cfi_restore 20
	.cfi_def_cfa_offset 0
	ret
	.p2align 2,,3
.L13:
	.cfi_restore_state
	mov	x1, x0
	add	x4, x0, 16384
	.p2align 5,,15
.L18:
	ldr	w3, [x1]
	str	w22, [x1], 4
	add	w22, w22, w3
	cmp	x1, x4
	bne	.L18
	mov	x1, 0
	.p2align 5,,15
.L19:
	ldr	w3, [x24, x1, lsl 2]
	lsl	x3, x3, 2
	ldr	w4, [x0, x3]
	add	w5, w4, 1
	str	w1, [x26, w4, uxtw 2]
	add	x1, x1, 1
	str	w5, [x0, x3]
	cmp	w2, w1
	bhi	.L19
	bl	free
	b	.L21
	.p2align 2,,3
.L9:
	mov	w22, w19
	mov	w0, 256
	mov	w19, w21
	mov	w21, w25
	b	.L5
	.p2align 2,,3
.L50:
	mov	x2, x26
	mov	x0, x24
	mov	w4, 0
	mov	w3, 0
	mov	w1, 0
	mov	w19, 0
	bl	rc_order
	b	.L1
	.cfi_endproc
.LFE31:
	.size	__ra_job_sort, .-__ra_job_sort
	.section	.text.startup,"ax",@progbits
	.align	2
	.p2align 5,,15
	.global	main
	.type	main, %function
main:
.LFB32:
	.cfi_startproc
	b	rc_run_jobs
	.cfi_endproc
.LFE32:
	.size	main, .-main
	.global	rc_entries
	.section	.rodata.str1.8
	.align	3
.LC1:
	.string	"sort"
	.section	.data.rel.ro.local,"aw"
	.align	3
	.type	rc_entries, %object
	.size	rc_entries, 48
rc_entries:
	.xword	.LC1
	.word	2
	.zero	4
	.xword	__ra_job_sort
	.xword	0
	.word	0
	.zero	4
	.xword	0
	.ident	"GCC: (Debian 14.2.0-19) 14.2.0"
	.section	.note.GNU-stack,"",@progbits
