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
.LFB32:
	.cfi_startproc
	stp	x29, x30, [sp, -96]!
	.cfi_def_cfa_offset 96
	.cfi_offset 29, -96
	.cfi_offset 30, -88
	mov	x29, sp
	stp	x23, x24, [sp, 48]
	.cfi_offset 23, -48
	.cfi_offset 24, -40
	uxtw	x23, w1
	mov	x1, 4
	stp	x19, x20, [sp, 16]
	.cfi_offset 19, -80
	.cfi_offset 20, -72
	mov	w19, w0
	mov	x0, x23
	stp	x21, x22, [sp, 32]
	.cfi_offset 21, -64
	.cfi_offset 22, -56
	mov	x22, x23
	stp	x25, x26, [sp, 64]
	.cfi_offset 25, -32
	.cfi_offset 26, -24
	bl	rc_vector
	mov	x20, x0
	mov	x1, 4
	mov	x0, x23
	bl	rc_vector
	mov	x26, x0
	cmp	w23, 4095
	bls	.L53
	mov	w2, 26125
	mov	w1, 62303
	str	x27, [sp, 80]
	.cfi_offset 27, -16
	add	x25, x20, 1024
	mov	x3, x20
	movk	w2, 0x19, lsl 16
	movk	w1, 0x3c6e, lsl 16
	mov	x27, x20
	.p2align 5,,15
.L6:
	madd	w19, w19, w2, w1
	lsr	w0, w19, 20
	str	w0, [x3], 4
	cmp	x3, x25
	bne	.L6
	movi	v27.4s, 0
	movi	v24.4s, 0x1
	add	x1, x20, 1008
	mov	x0, x20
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
	cmp	x1, x0
	bne	.L7
	ext	v30.16b, v25.16b, v23.16b, #8
	ext	v31.16b, v26.16b, v23.16b, #8
	add	x0, x20, 1016
	ldp	w2, w3, [x0]
	ldp	w4, w1, [x0, -8]
	orr	v30.16b, v30.16b, v25.16b
	orr	v31.16b, v31.16b, v26.16b
	cmp	w2, w3
	cset	w21, cc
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
	orr	w21, w21, w7
	fmov	w7, s23
	orr	w21, w21, w6
	eor	w21, w21, 1
	orr	w0, w0, w7
	orr	w0, w0, w5
	eor	w0, w0, 1
	orr	w21, w21, w0
	cbnz	w21, .L8
	addv	s31, v27.4s
	cmp	w4, w1
	cset	w24, eq
	cmp	w2, w1
	cinc	w24, w24, eq
	mov	x1, 4
	cmp	w2, w3
	fmov	w0, s31
	cinc	w0, w0, eq
	add	w24, w24, w0
	lsl	w24, w24, 1
	cmp	w24, 255
	cset	w0, hi
	add	w0, w0, 1
	ubfiz	x0, x0, 12, 2
	bl	calloc
	cbz	x0, .L8
	.p2align 5,,15
.L9:
	ldr	w1, [x27], 4
	lsl	x1, x1, 2
	ldr	w2, [x0, x1]
	add	w2, w2, 1
	str	w2, [x0, x1]
	cmp	x27, x25
	bne	.L9
	mov	w7, 26125
	mov	w1, 62303
	movk	w7, 0x19, lsl 16
	movk	w1, 0x3c6e, lsl 16
	sub	w6, w22, #260
	mov	w5, 59281
	madd	w9, w19, w7, w1
	and	w15, w6, -4
	mov	w4, 21300
	mov	w3, 256
	movk	w5, 0x979, lsl 16
	add	w15, w15, 260
	movk	w4, 0xaaf9, lsl 16
	madd	w8, w9, w7, w1
	madd	w7, w8, w7, w1
	.p2align 5,,15
.L12:
	lsr	w10, w9, 20
	lsr	w16, w8, 20
	madd	w19, w19, w5, w4
	ubfiz	x2, x10, 2, 12
	ubfiz	x12, x16, 2, 12
	madd	w9, w9, w5, w4
	ldr	w1, [x0, x2]
	lsr	w14, w7, 20
	add	w18, w3, 1
	ubfiz	x11, x14, 2, 12
	lsr	w13, w19, 20
	str	w10, [x20, w3, uxtw 2]
	ubfiz	x10, x13, 2, 12
	add	w17, w3, 2
	str	w16, [x20, x18, lsl 2]
	add	w16, w3, 3
	add	w3, w3, 4
	madd	w8, w8, w5, w4
	str	w14, [x20, x17, lsl 2]
	madd	w7, w7, w5, w4
	add	w1, w1, 1
	str	w13, [x20, x16, lsl 2]
	str	w1, [x0, x2]
	ldr	w2, [x0, x12]
	add	w2, w2, 1
	str	w2, [x0, x12]
	ldr	w2, [x0, x11]
	add	w2, w2, 1
	str	w2, [x0, x11]
	ldr	w2, [x0, x10]
	add	w2, w2, 1
	str	w2, [x0, x10]
	cmp	w3, w15
	bne	.L12
	and	w1, w6, -4
	add	w1, w1, 260
	cmp	w22, w1
	bls	.L14
	add	x2, x20, 4
	sub	w5, w22, #1
	add	x3, x20, w1, uxtw 2
	mov	w7, 26125
	mov	w6, 62303
	sub	w5, w5, w1
	movk	w7, 0x19, lsl 16
	add	x5, x5, w1, uxtw
	movk	w6, 0x3c6e, lsl 16
	add	x5, x2, x5, lsl 2
	mov	w2, w19
	.p2align 5,,15
.L17:
	madd	w2, w2, w7, w6
	lsr	w4, w2, 20
	str	w4, [x3], 4
	cmp	x5, x3
	bne	.L17
	mov	w5, 26125
	mov	w2, 62303
	movk	w5, 0x19, lsl 16
	movk	w2, 0x3c6e, lsl 16
	.p2align 5,,15
.L18:
	madd	w19, w19, w5, w2
	add	w1, w1, 1
	lsr	w3, w19, 20
	lsl	x3, x3, 2
	ldr	w4, [x0, x3]
	add	w4, w4, 1
	str	w4, [x0, x3]
	cmp	w22, w1
	bne	.L18
.L14:
	cmp	w24, 255
	bls	.L21
	mov	x1, 0
	add	x5, x0, 16384
	.p2align 5,,15
.L22:
	ldr	w2, [x0, x1]
	str	w21, [x0, x1]
	add	w21, w21, w2
	str	w21, [x5, x1]
	add	x1, x1, 4
	cmp	x1, 16384
	bne	.L22
	lsr	w10, w22, 1
	and	w9, w22, 1
	sub	w6, w22, #1
	mov	x3, 0
	lsr	w22, w22, 1
	.p2align 5,,15
.L23:
	ldr	w1, [x20, x3, lsl 2]
	sub	w8, w6, w3
	sub	w7, w6, w3
	lsl	x1, x1, 2
	ldr	w2, [x0, x1]
	add	w4, w2, 1
	str	w3, [x26, w2, uxtw 2]
	add	x3, x3, 1
	ldr	w2, [x20, x8, lsl 2]
	str	w4, [x0, x1]
	lsl	x2, x2, 2
	ldr	w1, [x5, x2]
	sub	w1, w1, #1
	str	w1, [x5, x2]
	str	w7, [x26, w1, uxtw 2]
	cmp	x22, x3
	bne	.L23
	cbnz	w9, .L60
.L57:
	bl	free
	ldr	x27, [sp, 80]
	.cfi_restore 27
.L19:
	adrp	x25, .LC0
	mov	x21, 0
	mov	w19, 0
	add	x25, x25, :lo12:.LC0
	.p2align 5,,15
.L29:
	ldr	w22, [x26, x21, lsl 2]
	lsl	w0, w19, 5
	sub	w19, w0, w19
	uxtw	x24, w22
	cmp	x23, x24
	bls	.L61
.L30:
	ldr	w0, [x20, x24, lsl 2]
	add	x21, x21, 1
	eor	w22, w22, w0
	add	w19, w22, w19
	cmp	x23, x21
	beq	.L1
.L62:
	cmp	x23, x21
	bhi	.L29
	mov	x0, x25
	bl	fail
	ldr	w22, [x26, x21, lsl 2]
	lsl	w0, w19, 5
	sub	w19, w0, w19
	uxtw	x24, w22
	cmp	x23, x24
	bhi	.L30
.L61:
	mov	x0, x25
	add	x21, x21, 1
	bl	fail
	ldr	w0, [x20, x24, lsl 2]
	eor	w22, w22, w0
	add	w19, w22, w19
	cmp	x23, x21
	bne	.L62
.L1:
	mov	w0, w19
	ldp	x21, x22, [sp, 32]
	ldp	x19, x20, [sp, 16]
	ldp	x23, x24, [sp, 48]
	ldp	x25, x26, [sp, 64]
	ldp	x29, x30, [sp], 96
	.cfi_restore 30
	.cfi_restore 29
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
.L60:
	.cfi_def_cfa_offset 96
	.cfi_offset 19, -80
	.cfi_offset 20, -72
	.cfi_offset 21, -64
	.cfi_offset 22, -56
	.cfi_offset 23, -48
	.cfi_offset 24, -40
	.cfi_offset 25, -32
	.cfi_offset 26, -24
	.cfi_offset 27, -16
	.cfi_offset 29, -96
	.cfi_offset 30, -88
	ldr	w1, [x20, x22, lsl 2]
	ldr	w1, [x0, x1, lsl 2]
	str	w10, [x26, x1, lsl 2]
	bl	free
	ldr	x27, [sp, 80]
	.cfi_remember_state
	.cfi_restore 27
	b	.L19
	.p2align 2,,3
.L21:
	.cfi_restore_state
	mov	x1, x0
	add	x3, x0, 16384
	.p2align 5,,15
.L25:
	ldr	w2, [x1]
	str	w21, [x1], 4
	add	w21, w21, w2
	cmp	x3, x1
	bne	.L25
	cbz	w22, .L26
	mov	x1, 0
	.p2align 5,,15
.L27:
	ldr	w2, [x20, x1, lsl 2]
	lsl	x2, x2, 2
	ldr	w3, [x0, x2]
	add	w4, w3, 1
	str	w1, [x26, w3, uxtw 2]
	add	x1, x1, 1
	str	w4, [x0, x2]
	cmp	x23, x1
	bne	.L27
	b	.L57
	.p2align 2,,3
.L53:
	.cfi_restore 27
	mov	w4, 26125
	mov	w1, 62303
	movk	w4, 0x19, lsl 16
	movk	w1, 0x3c6e, lsl 16
	mov	w0, 0
	madd	w6, w19, w4, w1
	madd	w5, w6, w4, w1
	madd	w4, w5, w4, w1
	cmp	w23, 3
	bls	.L63
.L3:
	sub	w7, w22, #4
	add	w2, w0, 4
	sub	w7, w7, w0
	mov	w3, 59281
	and	w14, w7, -4
	mov	w1, 21300
	mov	w15, w2
	movk	w3, 0x979, lsl 16
	add	w14, w14, w2
	movk	w1, 0xaaf9, lsl 16
	b	.L11
	.p2align 2,,3
.L64:
	add	w2, w2, 4
.L11:
	lsr	w8, w6, 20
	madd	w19, w19, w3, w1
	lsr	w13, w5, 20
	add	w12, w0, 1
	lsr	w11, w4, 20
	madd	w6, w6, w3, w1
	add	w10, w0, 2
	str	w8, [x20, w0, uxtw 2]
	add	w8, w0, 3
	lsr	w9, w19, 20
	str	w13, [x20, x12, lsl 2]
	madd	w5, w5, w3, w1
	str	w11, [x20, x10, lsl 2]
	madd	w4, w4, w3, w1
	mov	w0, w2
	str	w9, [x20, x8, lsl 2]
	cmp	w14, w2
	bne	.L64
	and	w1, w7, -4
	add	w1, w1, w15
	cmp	w22, w1
	bls	.L5
.L4:
	add	x3, x20, 4
	sub	w2, w22, #1
	add	x0, x20, w1, uxtw 2
	sub	w2, w2, w1
	mov	w4, 26125
	add	x1, x2, w1, uxtw
	add	x1, x3, x1, lsl 2
	mov	w3, 62303
	movk	w4, 0x19, lsl 16
	movk	w3, 0x3c6e, lsl 16
	.p2align 5,,15
.L15:
	madd	w19, w19, w4, w3
	lsr	w2, w19, 20
	str	w2, [x0], 4
	cmp	x0, x1
	bne	.L15
	mov	w1, w22
	mov	w4, 0
	mov	w3, 0
	mov	x2, x26
	mov	x0, x20
	bl	rc_order
	b	.L19
	.p2align 2,,3
.L8:
	.cfi_offset 27, -16
	mov	w4, 26125
	mov	w1, 62303
	ldr	x27, [sp, 80]
	.cfi_remember_state
	.cfi_restore 27
	movk	w4, 0x19, lsl 16
	movk	w1, 0x3c6e, lsl 16
	mov	w0, 256
	madd	w6, w19, w4, w1
	madd	w5, w6, w4, w1
	madd	w4, w5, w4, w1
	b	.L3
.L26:
	.cfi_restore_state
	bl	free
	ldr	x27, [sp, 80]
	.cfi_restore 27
	mov	w19, 0
	b	.L1
.L63:
	mov	w1, 0
	cbnz	w23, .L4
.L5:
	mov	w4, 0
	mov	w3, 0
	mov	x2, x26
	mov	w1, w22
	mov	x0, x20
	bl	rc_order
	cbnz	w22, .L19
	mov	w19, 0
	b	.L1
	.cfi_endproc
.LFE32:
	.size	__ra_job_sort, .-__ra_job_sort
	.section	.text.startup,"ax",@progbits
	.align	2
	.p2align 5,,15
	.global	main
	.type	main, %function
main:
.LFB33:
	.cfi_startproc
	b	rc_run_jobs
	.cfi_endproc
.LFE33:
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
