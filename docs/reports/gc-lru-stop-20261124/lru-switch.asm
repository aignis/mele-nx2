
/home/icasula/e3-gc-lru-stop-20261124/lru-switch.o:     file format elf64-littleaarch64


Disassembly of section .text._ZNSt11_Deque_baseIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EED2Ev:

0000000000000000 <_ZNSt11_Deque_baseIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EED1Ev>:
   0:	f9400002 	ldr	x2, [x0]
   4:	b4000302 	cbz	x2, 64 <_ZNSt11_Deque_baseIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EED1Ev+0x64>
   8:	a9bd7bfd 	stp	x29, x30, [sp, #-48]!
   c:	910003fd 	mov	x29, sp
  10:	a90153f3 	stp	x19, x20, [sp, #16]
  14:	f9402414 	ldr	x20, [x0, #72]
  18:	f90013f5 	str	x21, [sp, #32]
  1c:	f9401413 	ldr	x19, [x0, #40]
  20:	91002294 	add	x20, x20, #0x8
  24:	aa0003f5 	mov	x21, x0
  28:	eb14027f 	cmp	x19, x20
  2c:	540000e2 	b.cs	48 <_ZNSt11_Deque_baseIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EED1Ev+0x48>  // b.hs, b.nlast
  30:	f8408660 	ldr	x0, [x19], #8
  34:	d2804001 	mov	x1, #0x200                 	// #512
  38:	94000000 	bl	0 <_ZdlPvm>
  3c:	eb13029f 	cmp	x20, x19
  40:	54ffff88 	b.hi	30 <_ZNSt11_Deque_baseIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EED1Ev+0x30>  // b.pmore
  44:	f94002a2 	ldr	x2, [x21]
  48:	aa0203e0 	mov	x0, x2
  4c:	f94006a1 	ldr	x1, [x21, #8]
  50:	f94013f5 	ldr	x21, [sp, #32]
  54:	a94153f3 	ldp	x19, x20, [sp, #16]
  58:	d37df021 	lsl	x1, x1, #3
  5c:	a8c37bfd 	ldp	x29, x30, [sp], #48
  60:	14000000 	b	0 <_ZdlPvm>
  64:	d65f03c0 	ret

Disassembly of section .text._ZN6Common22LeastRecentlyUsedCacheIjyEC2Ev:

0000000000000000 <_ZN6Common22LeastRecentlyUsedCacheIjyEC1Ev>:
   0:	4f00041f 	movi	v31.4s, #0x0
   4:	a9bd7bfd 	stp	x29, x30, [sp, #-48]!
   8:	910003fd 	mov	x29, sp
   c:	a90153f3 	stp	x19, x20, [sp, #16]
  10:	aa0003f3 	mov	x19, x0
  14:	a9025bf5 	stp	x21, x22, [sp, #32]
  18:	ad00fc1f 	stp	q31, q31, [x0, #16]
  1c:	ad01fc1f 	stp	q31, q31, [x0, #48]
  20:	d2800100 	mov	x0, #0x8                   	// #8
  24:	f9000660 	str	x0, [x19, #8]
  28:	d2800800 	mov	x0, #0x40                  	// #64
  2c:	94000000 	bl	0 <_Znwm>
  30:	aa0003f4 	mov	x20, x0
  34:	f9000274 	str	x20, [x19]
  38:	d2804000 	mov	x0, #0x200                 	// #512
  3c:	94000000 	bl	0 <_Znwm>
  40:	4f00041f 	movi	v31.4s, #0x0
  44:	91006295 	add	x21, x20, #0x18
  48:	a9028275 	stp	x21, x0, [x19, #40]
  4c:	91080002 	add	x2, x0, #0x200
  50:	a904fe75 	stp	x21, xzr, [x19, #72]
  54:	91014275 	add	x21, x19, #0x50
  58:	f9000e80 	str	x0, [x20, #24]
  5c:	f9000a60 	str	x0, [x19, #16]
  60:	a9018a60 	stp	x0, x2, [x19, #24]
  64:	a9038a60 	stp	x0, x2, [x19, #56]
  68:	d2800100 	mov	x0, #0x8                   	// #8
  6c:	ad037e7f 	stp	q31, q31, [x19, #96]
  70:	ad047e7f 	stp	q31, q31, [x19, #128]
  74:	f90006a0 	str	x0, [x21, #8]
  78:	d2800800 	mov	x0, #0x40                  	// #64
  7c:	94000000 	bl	0 <_Znwm>
  80:	aa0003f4 	mov	x20, x0
  84:	f9002a74 	str	x20, [x19, #80]
  88:	91006016 	add	x22, x0, #0x18
  8c:	d2804000 	mov	x0, #0x200                 	// #512
  90:	94000000 	bl	0 <_Znwm>
  94:	f9000e80 	str	x0, [x20, #24]
  98:	91080002 	add	x2, x0, #0x200
  9c:	a9068a60 	stp	x0, x2, [x19, #104]
  a0:	f9003e76 	str	x22, [x19, #120]
  a4:	a9088a60 	stp	x0, x2, [x19, #136]
  a8:	f9004e76 	str	x22, [x19, #152]
  ac:	f9000aa0 	str	x0, [x21, #16]
  b0:	f9001aa0 	str	x0, [x21, #48]
  b4:	a90a7e7f 	stp	xzr, xzr, [x19, #160]
  b8:	a94153f3 	ldp	x19, x20, [sp, #16]
  bc:	a9425bf5 	ldp	x21, x22, [sp, #32]
  c0:	a8c37bfd 	ldp	x29, x30, [sp], #48
  c4:	d65f03c0 	ret
  c8:	94000000 	bl	0 <__cxa_begin_catch>
  cc:	94000000 	bl	0 <__cxa_rethrow>
  d0:	94000000 	bl	0 <__cxa_begin_catch>
  d4:	94000000 	bl	0 <__cxa_rethrow>
  d8:	aa0003f4 	mov	x20, x0
  dc:	aa1303e0 	mov	x0, x19
  e0:	94000000 	bl	0 <_ZN6Common22LeastRecentlyUsedCacheIjyEC1Ev>
  e4:	aa1403e0 	mov	x0, x20
  e8:	94000000 	bl	0 <_Unwind_Resume>
  ec:	aa0003f4 	mov	x20, x0
  f0:	94000000 	bl	0 <__cxa_end_catch>
  f4:	aa1403e0 	mov	x0, x20
  f8:	94000000 	bl	0 <__cxa_begin_catch>
  fc:	a9400660 	ldp	x0, x1, [x19]
 100:	d37df021 	lsl	x1, x1, #3
 104:	94000000 	bl	0 <_ZdlPvm>
 108:	a9007e7f 	stp	xzr, xzr, [x19]
 10c:	94000000 	bl	0 <__cxa_rethrow>
 110:	aa0003f4 	mov	x20, x0
 114:	94000000 	bl	0 <__cxa_end_catch>
 118:	aa1403e0 	mov	x0, x20
 11c:	94000000 	bl	0 <__cxa_begin_catch>
 120:	f94006a1 	ldr	x1, [x21, #8]
 124:	f9402a60 	ldr	x0, [x19, #80]
 128:	d37df021 	lsl	x1, x1, #3
 12c:	94000000 	bl	0 <_ZdlPvm>
 130:	f9002a7f 	str	xzr, [x19, #80]
 134:	f90006bf 	str	xzr, [x21, #8]
 138:	94000000 	bl	0 <__cxa_rethrow>
 13c:	aa0003f3 	mov	x19, x0
 140:	94000000 	bl	0 <__cxa_end_catch>
 144:	aa1303e0 	mov	x0, x19
 148:	94000000 	bl	0 <_Unwind_Resume>
 14c:	aa0003f4 	mov	x20, x0
 150:	94000000 	bl	0 <__cxa_end_catch>
 154:	17ffffe2 	b	dc <_ZN6Common22LeastRecentlyUsedCacheIjyEC1Ev+0xdc>

Disassembly of section .text._ZNSt11_Deque_baseImSaImEED2Ev:

0000000000000000 <_ZNSt11_Deque_baseImSaImEED1Ev>:
   0:	f9400002 	ldr	x2, [x0]
   4:	b4000302 	cbz	x2, 64 <_ZNSt11_Deque_baseImSaImEED1Ev+0x64>
   8:	a9bd7bfd 	stp	x29, x30, [sp, #-48]!
   c:	910003fd 	mov	x29, sp
  10:	a90153f3 	stp	x19, x20, [sp, #16]
  14:	f9402414 	ldr	x20, [x0, #72]
  18:	f90013f5 	str	x21, [sp, #32]
  1c:	f9401413 	ldr	x19, [x0, #40]
  20:	91002294 	add	x20, x20, #0x8
  24:	aa0003f5 	mov	x21, x0
  28:	eb14027f 	cmp	x19, x20
  2c:	540000e2 	b.cs	48 <_ZNSt11_Deque_baseImSaImEED1Ev+0x48>  // b.hs, b.nlast
  30:	f8408660 	ldr	x0, [x19], #8
  34:	d2804001 	mov	x1, #0x200                 	// #512
  38:	94000000 	bl	0 <_ZdlPvm>
  3c:	eb13029f 	cmp	x20, x19
  40:	54ffff88 	b.hi	30 <_ZNSt11_Deque_baseImSaImEED1Ev+0x30>  // b.pmore
  44:	f94002a2 	ldr	x2, [x21]
  48:	aa0203e0 	mov	x0, x2
  4c:	f94006a1 	ldr	x1, [x21, #8]
  50:	f94013f5 	ldr	x21, [sp, #32]
  54:	a94153f3 	ldp	x19, x20, [sp, #16]
  58:	d37df021 	lsl	x1, x1, #3
  5c:	a8c37bfd 	ldp	x29, x30, [sp], #48
  60:	14000000 	b	0 <_ZdlPvm>
  64:	d65f03c0 	ret

Disassembly of section .text._ZNSt5dequeImSaImEE17_M_reallocate_mapEmb:

0000000000000000 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb>:
   0:	a9ba7bfd 	stp	x29, x30, [sp, #-96]!
   4:	910003fd 	mov	x29, sp
   8:	a90153f3 	stp	x19, x20, [sp, #16]
   c:	aa0003f3 	mov	x19, x0
  10:	a9025bf5 	stp	x21, x22, [sp, #32]
  14:	a90363f7 	stp	x23, x24, [sp, #48]
  18:	aa0103f8 	mov	x24, x1
  1c:	a9046bf9 	stp	x25, x26, [sp, #64]
  20:	12001c5a 	and	w26, w2, #0xff
  24:	f9401401 	ldr	x1, [x0, #40]
  28:	f9402402 	ldr	x2, [x0, #72]
  2c:	f9400415 	ldr	x21, [x0, #8]
  30:	cb010059 	sub	x25, x2, x1
  34:	9343ff34 	asr	x20, x25, #3
  38:	91000694 	add	x20, x20, #0x1
  3c:	8b180294 	add	x20, x20, x24
  40:	eb1406bf 	cmp	x21, x20, lsl #1
  44:	54000289 	b.ls	94 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x94>  // b.plast
  48:	cb1402b5 	sub	x21, x21, x20
  4c:	d37df318 	lsl	x24, x24, #3
  50:	f9400017 	ldr	x23, [x0]
  54:	d341feb5 	lsr	x21, x21, #1
  58:	f240035f 	tst	x26, #0x1
  5c:	91002042 	add	x2, x2, #0x8
  60:	d37df2b6 	lsl	x22, x21, #3
  64:	8b150f15 	add	x21, x24, x21, lsl #3
  68:	9a9612b6 	csel	x22, x21, x22, ne	// ne = any
  6c:	cb010042 	sub	x2, x2, x1
  70:	8b1602f4 	add	x20, x23, x22
  74:	eb14003f 	cmp	x1, x20
  78:	54000629 	b.ls	13c <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x13c>  // b.plast
  7c:	f100205f 	cmp	x2, #0x8
  80:	5400084d 	b.le	188 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x188>
  84:	aa1403e0 	mov	x0, x20
  88:	94000000 	bl	0 <memmove>
  8c:	f8766ae0 	ldr	x0, [x23, x22]
  90:	1400001d 	b	104 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x104>
  94:	eb1802bf 	cmp	x21, x24
  98:	91000aa0 	add	x0, x21, #0x2
  9c:	9a9822b6 	csel	x22, x21, x24, cs	// cs = hs, nlast
  a0:	a90507e2 	stp	x2, x1, [sp, #80]
  a4:	8b0002d6 	add	x22, x22, x0
  a8:	cb1402d4 	sub	x20, x22, x20
  ac:	d37df318 	lsl	x24, x24, #3
  b0:	d37df2c0 	lsl	x0, x22, #3
  b4:	94000000 	bl	0 <_Znwm>
  b8:	a94507e2 	ldp	x2, x1, [sp, #80]
  bc:	d341fe94 	lsr	x20, x20, #1
  c0:	aa0003f7 	mov	x23, x0
  c4:	f240035f 	tst	x26, #0x1
  c8:	d37df280 	lsl	x0, x20, #3
  cc:	8b140f14 	add	x20, x24, x20, lsl #3
  d0:	9a801280 	csel	x0, x20, x0, ne	// ne = any
  d4:	8b0002f4 	add	x20, x23, x0
  d8:	91002042 	add	x2, x2, #0x8
  dc:	cb010042 	sub	x2, x2, x1
  e0:	f100205f 	cmp	x2, #0x8
  e4:	5400040d 	b.le	164 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x164>
  e8:	aa1403e0 	mov	x0, x20
  ec:	94000000 	bl	0 <memmove>
  f0:	f9400260 	ldr	x0, [x19]
  f4:	d37df2a1 	lsl	x1, x21, #3
  f8:	94000000 	bl	0 <_ZdlPvm>
  fc:	a9005a77 	stp	x23, x22, [x19]
 100:	f9400280 	ldr	x0, [x20]
 104:	91080002 	add	x2, x0, #0x200
 108:	a9018a60 	stp	x0, x2, [x19, #24]
 10c:	8b190280 	add	x0, x20, x25
 110:	f9002660 	str	x0, [x19, #72]
 114:	f8796a80 	ldr	x0, [x20, x25]
 118:	f9001674 	str	x20, [x19, #40]
 11c:	91080001 	add	x1, x0, #0x200
 120:	a9038660 	stp	x0, x1, [x19, #56]
 124:	a94153f3 	ldp	x19, x20, [sp, #16]
 128:	a9425bf5 	ldp	x21, x22, [sp, #32]
 12c:	a94363f7 	ldp	x23, x24, [sp, #48]
 130:	a9446bf9 	ldp	x25, x26, [sp, #64]
 134:	a8c67bfd 	ldp	x29, x30, [sp], #96
 138:	d65f03c0 	ret
 13c:	d3430843 	lsl	x3, x2, #61
 140:	91002320 	add	x0, x25, #0x8
 144:	cb020063 	sub	x3, x3, x2
 148:	8b030000 	add	x0, x0, x3
 14c:	8b000280 	add	x0, x20, x0
 150:	f100205f 	cmp	x2, #0x8
 154:	5400010d 	b.le	174 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x174>
 158:	94000000 	bl	0 <memmove>
 15c:	f9400280 	ldr	x0, [x20]
 160:	17ffffe9 	b	104 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x104>
 164:	54fffc61 	b.ne	f0 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0xf0>  // b.any
 168:	f9400020 	ldr	x0, [x1]
 16c:	f9000280 	str	x0, [x20]
 170:	17ffffe0 	b	f0 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0xf0>
 174:	54fffc61 	b.ne	100 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x100>  // b.any
 178:	f9400021 	ldr	x1, [x1]
 17c:	f9000001 	str	x1, [x0]
 180:	f9400280 	ldr	x0, [x20]
 184:	17ffffe0 	b	104 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x104>
 188:	54fffbc1 	b.ne	100 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x100>  // b.any
 18c:	f9400020 	ldr	x0, [x1]
 190:	f9000280 	str	x0, [x20]
 194:	17ffffdc 	b	104 <_ZNSt5dequeImSaImEE17_M_reallocate_mapEmb+0x104>

Disassembly of section .text._ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb:

0000000000000000 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb>:
   0:	a9ba7bfd 	stp	x29, x30, [sp, #-96]!
   4:	910003fd 	mov	x29, sp
   8:	a90153f3 	stp	x19, x20, [sp, #16]
   c:	aa0003f3 	mov	x19, x0
  10:	a9025bf5 	stp	x21, x22, [sp, #32]
  14:	a90363f7 	stp	x23, x24, [sp, #48]
  18:	aa0103f8 	mov	x24, x1
  1c:	a9046bf9 	stp	x25, x26, [sp, #64]
  20:	12001c5a 	and	w26, w2, #0xff
  24:	f9401401 	ldr	x1, [x0, #40]
  28:	f9402402 	ldr	x2, [x0, #72]
  2c:	f9400415 	ldr	x21, [x0, #8]
  30:	cb010059 	sub	x25, x2, x1
  34:	9343ff34 	asr	x20, x25, #3
  38:	91000694 	add	x20, x20, #0x1
  3c:	8b180294 	add	x20, x20, x24
  40:	eb1406bf 	cmp	x21, x20, lsl #1
  44:	54000289 	b.ls	94 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x94>  // b.plast
  48:	cb1402b5 	sub	x21, x21, x20
  4c:	d37df318 	lsl	x24, x24, #3
  50:	f9400017 	ldr	x23, [x0]
  54:	d341feb5 	lsr	x21, x21, #1
  58:	f240035f 	tst	x26, #0x1
  5c:	91002042 	add	x2, x2, #0x8
  60:	d37df2b6 	lsl	x22, x21, #3
  64:	8b150f15 	add	x21, x24, x21, lsl #3
  68:	9a9612b6 	csel	x22, x21, x22, ne	// ne = any
  6c:	cb010042 	sub	x2, x2, x1
  70:	8b1602f4 	add	x20, x23, x22
  74:	eb14003f 	cmp	x1, x20
  78:	54000629 	b.ls	13c <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x13c>  // b.plast
  7c:	f100205f 	cmp	x2, #0x8
  80:	5400084d 	b.le	188 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x188>
  84:	aa1403e0 	mov	x0, x20
  88:	94000000 	bl	0 <memmove>
  8c:	f8766ae0 	ldr	x0, [x23, x22]
  90:	1400001d 	b	104 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x104>
  94:	eb1802bf 	cmp	x21, x24
  98:	91000aa0 	add	x0, x21, #0x2
  9c:	9a9822b6 	csel	x22, x21, x24, cs	// cs = hs, nlast
  a0:	a90507e2 	stp	x2, x1, [sp, #80]
  a4:	8b0002d6 	add	x22, x22, x0
  a8:	cb1402d4 	sub	x20, x22, x20
  ac:	d37df318 	lsl	x24, x24, #3
  b0:	d37df2c0 	lsl	x0, x22, #3
  b4:	94000000 	bl	0 <_Znwm>
  b8:	a94507e2 	ldp	x2, x1, [sp, #80]
  bc:	d341fe94 	lsr	x20, x20, #1
  c0:	aa0003f7 	mov	x23, x0
  c4:	f240035f 	tst	x26, #0x1
  c8:	d37df280 	lsl	x0, x20, #3
  cc:	8b140f14 	add	x20, x24, x20, lsl #3
  d0:	9a801280 	csel	x0, x20, x0, ne	// ne = any
  d4:	8b0002f4 	add	x20, x23, x0
  d8:	91002042 	add	x2, x2, #0x8
  dc:	cb010042 	sub	x2, x2, x1
  e0:	f100205f 	cmp	x2, #0x8
  e4:	5400040d 	b.le	164 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x164>
  e8:	aa1403e0 	mov	x0, x20
  ec:	94000000 	bl	0 <memmove>
  f0:	f9400260 	ldr	x0, [x19]
  f4:	d37df2a1 	lsl	x1, x21, #3
  f8:	94000000 	bl	0 <_ZdlPvm>
  fc:	a9005a77 	stp	x23, x22, [x19]
 100:	f9400280 	ldr	x0, [x20]
 104:	91080002 	add	x2, x0, #0x200
 108:	a9018a60 	stp	x0, x2, [x19, #24]
 10c:	8b190280 	add	x0, x20, x25
 110:	f9002660 	str	x0, [x19, #72]
 114:	f8796a80 	ldr	x0, [x20, x25]
 118:	f9001674 	str	x20, [x19, #40]
 11c:	91080001 	add	x1, x0, #0x200
 120:	a9038660 	stp	x0, x1, [x19, #56]
 124:	a94153f3 	ldp	x19, x20, [sp, #16]
 128:	a9425bf5 	ldp	x21, x22, [sp, #32]
 12c:	a94363f7 	ldp	x23, x24, [sp, #48]
 130:	a9446bf9 	ldp	x25, x26, [sp, #64]
 134:	a8c67bfd 	ldp	x29, x30, [sp], #96
 138:	d65f03c0 	ret
 13c:	d3430843 	lsl	x3, x2, #61
 140:	91002320 	add	x0, x25, #0x8
 144:	cb020063 	sub	x3, x3, x2
 148:	8b030000 	add	x0, x0, x3
 14c:	8b000280 	add	x0, x20, x0
 150:	f100205f 	cmp	x2, #0x8
 154:	5400010d 	b.le	174 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x174>
 158:	94000000 	bl	0 <memmove>
 15c:	f9400280 	ldr	x0, [x20]
 160:	17ffffe9 	b	104 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x104>
 164:	54fffc61 	b.ne	f0 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0xf0>  // b.any
 168:	f9400020 	ldr	x0, [x1]
 16c:	f9000280 	str	x0, [x20]
 170:	17ffffe0 	b	f0 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0xf0>
 174:	54fffc61 	b.ne	100 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x100>  // b.any
 178:	f9400021 	ldr	x1, [x1]
 17c:	f9000001 	str	x1, [x0]
 180:	f9400280 	ldr	x0, [x20]
 184:	17ffffe0 	b	104 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x104>
 188:	54fffbc1 	b.ne	100 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x100>  // b.any
 18c:	f9400020 	ldr	x0, [x1]
 190:	f9000280 	str	x0, [x20]
 194:	17ffffdc 	b	104 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE17_M_reallocate_mapEmb+0x104>

Disassembly of section .text._ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_:

0000000000000000 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_>:
   0:	a9bd7bfd 	stp	x29, x30, [sp, #-48]!
   4:	910003fd 	mov	x29, sp
   8:	a90153f3 	stp	x19, x20, [sp, #16]
   c:	f90013f5 	str	x21, [sp, #32]
  10:	9100c015 	add	x21, x0, #0x30
  14:	a9420402 	ldp	x2, x1, [x0, #32]
  18:	f9400eb4 	ldr	x20, [x21, #24]
  1c:	f94006a4 	ldr	x4, [x21, #8]
  20:	f100029f 	cmp	x20, #0x0
  24:	cb010281 	sub	x1, x20, x1
  28:	9a9f07e3 	cset	x3, ne	// ne = any
  2c:	9343fc21 	asr	x1, x1, #3
  30:	cb030021 	sub	x1, x1, x3
  34:	f9401803 	ldr	x3, [x0, #48]
  38:	cb040063 	sub	x3, x3, x4
  3c:	9345fc63 	asr	x3, x3, #5
  40:	8b011061 	add	x1, x3, x1, lsl #4
  44:	f9400803 	ldr	x3, [x0, #16]
  48:	cb030042 	sub	x2, x2, x3
  4c:	8b821421 	add	x1, x1, x2, asr #5
  50:	92ff0002 	mov	x2, #0x7ffffffffffffff     	// #576460752303423487
  54:	eb02003f 	cmp	x1, x2
  58:	54000380 	b.eq	c8 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_+0xc8>  // b.none
  5c:	a9400801 	ldp	x1, x2, [x0]
  60:	aa0003f3 	mov	x19, x0
  64:	cb010281 	sub	x1, x20, x1
  68:	cb810c41 	sub	x1, x2, x1, asr #3
  6c:	f100043f 	cmp	x1, #0x1
  70:	54000229 	b.ls	b4 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_+0xb4>  // b.plast
  74:	d2804000 	mov	x0, #0x200                 	// #512
  78:	94000000 	bl	0 <_Znwm>
  7c:	aa1403e1 	mov	x1, x20
  80:	f8008c20 	str	x0, [x1, #8]!
  84:	f9401a60 	ldr	x0, [x19, #48]
  88:	a9007c1f 	stp	xzr, xzr, [x0]
  8c:	a9017c1f 	stp	xzr, xzr, [x0, #16]
  90:	f9400680 	ldr	x0, [x20, #8]
  94:	f9000ea1 	str	x1, [x21, #24]
  98:	91080001 	add	x1, x0, #0x200
  9c:	a90086a0 	stp	x0, x1, [x21, #8]
  a0:	f94013f5 	ldr	x21, [sp, #32]
  a4:	f9001a60 	str	x0, [x19, #48]
  a8:	a94153f3 	ldp	x19, x20, [sp, #16]
  ac:	a8c37bfd 	ldp	x29, x30, [sp], #48
  b0:	d65f03c0 	ret
  b4:	52800002 	mov	w2, #0x0                   	// #0
  b8:	d2800021 	mov	x1, #0x1                   	// #1
  bc:	94000000 	bl	0 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_>
  c0:	f9402674 	ldr	x20, [x19, #72]
  c4:	17ffffec 	b	74 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_+0x74>
  c8:	90000000 	adrp	x0, 0 <_ZNSt5dequeIN6Common22LeastRecentlyUsedCacheIjyE4ItemESaIS3_EE16_M_push_back_auxIJEEEvDpOT_>
  cc:	91000000 	add	x0, x0, #0x0
  d0:	94000000 	bl	0 <_ZSt20__throw_length_errorPKc>

Disassembly of section .text._ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy:

0000000000000000 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy>:
   0:	a9bc7bfd 	stp	x29, x30, [sp, #-64]!
   4:	2a0103e5 	mov	w5, w1
   8:	aa0003e4 	mov	x4, x0
   c:	910003fd 	mov	x29, sp
  10:	f9403003 	ldr	x3, [x0, #96]
  14:	f9404001 	ldr	x1, [x0, #128]
  18:	eb03003f 	cmp	x1, x3
  1c:	54000420 	b.eq	a0 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0xa0>  // b.none
  20:	91014007 	add	x7, x0, #0x50
  24:	91018008 	add	x8, x0, #0x60
  28:	f9400066 	ldr	x6, [x3]
  2c:	f94010e0 	ldr	x0, [x7, #32]
  30:	d1002000 	sub	x0, x0, #0x8
  34:	eb00007f 	cmp	x3, x0
  38:	54000a60 	b.eq	184 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x184>  // b.none
  3c:	91002063 	add	x3, x3, #0x8
  40:	f90008e3 	str	x3, [x7, #16]
  44:	a9410c87 	ldp	x7, x3, [x4, #16]
  48:	cb0300e3 	sub	x3, x7, x3
  4c:	ab8314c3 	adds	x3, x6, x3, asr #5
  50:	540008c4 	b.mi	168 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x168>  // b.first
  54:	f1003c7f 	cmp	x3, #0xf
  58:	5400076c 	b.gt	144 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x144>
  5c:	d37be8c3 	lsl	x3, x6, #5
  60:	8b0300e0 	add	x0, x7, x3
  64:	a9017c1f 	stp	xzr, xzr, [x0, #16]
  68:	8b0300e3 	add	x3, x7, x3
  6c:	f9405080 	ldr	x0, [x4, #160]
  70:	b9000065 	str	w5, [x3]
  74:	f9000462 	str	x2, [x3, #8]
  78:	b4000620 	cbz	x0, 13c <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x13c>
  7c:	f9405480 	ldr	x0, [x4, #168]
  80:	b4000080 	cbz	x0, 90 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x90>
  84:	f9000c60 	str	x0, [x3, #24]
  88:	f9000803 	str	x3, [x0, #16]
  8c:	f900087f 	str	xzr, [x3, #16]
  90:	f9005483 	str	x3, [x4, #168]
  94:	aa0603e0 	mov	x0, x6
  98:	a8c47bfd 	ldp	x29, x30, [sp], #64
  9c:	d65f03c0 	ret
  a0:	9100400a 	add	x10, x0, #0x10
  a4:	a944300b 	ldp	x11, x12, [x0, #64]
  a8:	a9412548 	ldp	x8, x9, [x10, #16]
  ac:	a9433401 	ldp	x1, x13, [x0, #48]
  b0:	f100019f 	cmp	x12, #0x0
  b4:	f9400807 	ldr	x7, [x0, #16]
  b8:	cb090183 	sub	x3, x12, x9
  bc:	9a9f07e6 	cset	x6, ne	// ne = any
  c0:	9343fc63 	asr	x3, x3, #3
  c4:	cb070108 	sub	x8, x8, x7
  c8:	cb060063 	sub	x3, x3, x6
  cc:	cb0d0026 	sub	x6, x1, x13
  d0:	9345fcc6 	asr	x6, x6, #5
  d4:	8b0310c3 	add	x3, x6, x3, lsl #4
  d8:	8b881468 	add	x8, x3, x8, asr #5
  dc:	d1008163 	sub	x3, x11, #0x20
  e0:	aa0803e6 	mov	x6, x8
  e4:	eb03003f 	cmp	x1, x3
  e8:	540007a0 	b.eq	1dc <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x1dc>  // b.none
  ec:	a9007c3f 	stp	xzr, xzr, [x1]
  f0:	91008021 	add	x1, x1, #0x20
  f4:	a93f7c3f 	stp	xzr, xzr, [x1, #-16]
  f8:	f9001801 	str	x1, [x0, #48]
  fc:	eb0101bf 	cmp	x13, x1
 100:	54000680 	b.eq	1d0 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x1d0>  // b.none
 104:	a93f7c3f 	stp	xzr, xzr, [x1, #-16]
 108:	f9400543 	ldr	x3, [x10, #8]
 10c:	cb0300e3 	sub	x3, x7, x3
 110:	ab831503 	adds	x3, x8, x3, asr #5
 114:	54000305 	b.pl	174 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x174>  // b.nfrst
 118:	aa2303e0 	mvn	x0, x3
 11c:	aa6013e0 	mvn	x0, x0, lsr #4
 120:	cb001063 	sub	x3, x3, x0, lsl #4
 124:	f8607920 	ldr	x0, [x9, x0, lsl #3]
 128:	8b031403 	add	x3, x0, x3, lsl #5
 12c:	f9405080 	ldr	x0, [x4, #160]
 130:	b9000065 	str	w5, [x3]
 134:	f9000462 	str	x2, [x3, #8]
 138:	b5fffa20 	cbnz	x0, 7c <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x7c>
 13c:	f9005083 	str	x3, [x4, #160]
 140:	17ffffcf 	b	7c <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x7c>
 144:	9344fc61 	asr	x1, x3, #4
 148:	f9401489 	ldr	x9, [x4, #40]
 14c:	cb011060 	sub	x0, x3, x1, lsl #4
 150:	f8617921 	ldr	x1, [x9, x1, lsl #3]
 154:	8b001420 	add	x0, x1, x0, lsl #5
 158:	a9017c1f 	stp	xzr, xzr, [x0, #16]
 15c:	b7fffde3 	tbnz	x3, #63, 118 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x118>
 160:	9344fc60 	asr	x0, x3, #4
 164:	17ffffef 	b	120 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x120>
 168:	aa2303e1 	mvn	x1, x3
 16c:	aa6113e1 	mvn	x1, x1, lsr #4
 170:	17fffff6 	b	148 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x148>
 174:	f1003c7f 	cmp	x3, #0xf
 178:	54ffff4c 	b.gt	160 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x160>
 17c:	d37be903 	lsl	x3, x8, #5
 180:	17ffffba 	b	68 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x68>
 184:	f9400ce0 	ldr	x0, [x7, #24]
 188:	d2804001 	mov	x1, #0x200                 	// #512
 18c:	a9011be7 	stp	x7, x6, [sp, #16]
 190:	f90013e4 	str	x4, [sp, #32]
 194:	b9002fe5 	str	w5, [sp, #44]
 198:	a90323e2 	stp	x2, x8, [sp, #48]
 19c:	94000000 	bl	0 <_ZdlPvm>
 1a0:	f9400be7 	ldr	x7, [sp, #16]
 1a4:	f9401fe8 	ldr	x8, [sp, #56]
 1a8:	f94014e0 	ldr	x0, [x7, #40]
 1ac:	91002001 	add	x1, x0, #0x8
 1b0:	f9400403 	ldr	x3, [x0, #8]
 1b4:	91080060 	add	x0, x3, #0x200
 1b8:	a9008103 	stp	x3, x0, [x8, #8]
 1bc:	f9401be2 	ldr	x2, [sp, #48]
 1c0:	a94193e6 	ldp	x6, x4, [sp, #24]
 1c4:	f9000d01 	str	x1, [x8, #24]
 1c8:	b9402fe5 	ldr	w5, [sp, #44]
 1cc:	17ffff9d 	b	40 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x40>
 1d0:	f85f8181 	ldur	x1, [x12, #-8]
 1d4:	91080021 	add	x1, x1, #0x200
 1d8:	17ffffcb 	b	104 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0x104>
 1dc:	a90123e8 	stp	x8, x8, [sp, #16]
 1e0:	f90013e0 	str	x0, [sp, #32]
 1e4:	b9002fe5 	str	w5, [sp, #44]
 1e8:	a9032be2 	stp	x2, x10, [sp, #48]
 1ec:	94000000 	bl	0 <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy>
 1f0:	b9402fe5 	ldr	w5, [sp, #44]
 1f4:	a9432be2 	ldp	x2, x10, [sp, #48]
 1f8:	f94013e4 	ldr	x4, [sp, #32]
 1fc:	a9411be8 	ldp	x8, x6, [sp, #16]
 200:	f9400887 	ldr	x7, [x4, #16]
 204:	f9400d49 	ldr	x9, [x10, #24]
 208:	f940248c 	ldr	x12, [x4, #72]
 20c:	a9433481 	ldp	x1, x13, [x4, #48]
 210:	17ffffbb 	b	fc <_ZN6Common22LeastRecentlyUsedCacheIjyE6InsertEjy+0xfc>

Disassembly of section .text.startup:

0000000000000000 <main>:
   0:	d2826c0c 	mov	x12, #0x1360                	// #4960
   4:	cb2c63ff 	sub	sp, sp, x12
   8:	a9007bfd 	stp	x29, x30, [sp]
   c:	910003fd 	mov	x29, sp
  10:	a90153f3 	stp	x19, x20, [sp, #16]
  14:	52800013 	mov	w19, #0x0                   	// #0
  18:	910463f4 	add	x20, sp, #0x118
  1c:	a9025bf5 	stp	x21, x22, [sp, #32]
  20:	2a0003f5 	mov	w21, w0
  24:	aa1403e0 	mov	x0, x20
  28:	a90363f7 	stp	x23, x24, [sp, #48]
  2c:	a9046bf9 	stp	x25, x26, [sp, #64]
  30:	94000000 	bl	0 <main>
  34:	d503201f 	nop
  38:	d503201f 	nop
  3c:	d503201f 	nop
  40:	2a1303e1 	mov	w1, w19
  44:	aa1403e0 	mov	x0, x20
  48:	d2800002 	mov	x2, #0x0                   	// #0
  4c:	94000000 	bl	0 <main>
  50:	11000673 	add	w19, w19, #0x1
  54:	7109267f 	cmp	w19, #0x249
  58:	54ffff41 	b.ne	40 <main+0x40>  // b.any
  5c:	f940dfe0 	ldr	x0, [sp, #440]
  60:	52800001 	mov	w1, #0x0                   	// #0
  64:	b40028c0 	cbz	x0, 57c <main+0x57c>
  68:	f9400402 	ldr	x2, [x0, #8]
  6c:	f100005f 	cmp	x2, #0x0
  70:	5400286c 	b.gt	57c <main+0x57c>
  74:	11000421 	add	w1, w1, #0x1
  78:	f9400800 	ldr	x0, [x0, #16]
  7c:	7108043f 	cmp	w1, #0x201
  80:	54ffff21 	b.ne	64 <main+0x64>  // b.any
  84:	710006bf 	cmp	w21, #0x1
  88:	540027ac 	b.gt	57c <main+0x57c>
  8c:	90000000 	adrp	x0, 0 <main>
  90:	52800022 	mov	w2, #0x1                   	// #1
  94:	91000000 	add	x0, x0, #0x0
  98:	94000000 	bl	0 <printf>
  9c:	91014280 	add	x0, x20, #0x50
  a0:	52800013 	mov	w19, #0x0                   	// #0
  a4:	94000000 	bl	0 <main>
  a8:	aa1403e0 	mov	x0, x20
  ac:	94000000 	bl	0 <main>
  b0:	aa1403e0 	mov	x0, x20
  b4:	94000000 	bl	0 <main>
  b8:	d503201f 	nop
  bc:	d503201f 	nop
  c0:	2a1303e1 	mov	w1, w19
  c4:	aa1403e0 	mov	x0, x20
  c8:	d2800002 	mov	x2, #0x0                   	// #0
  cc:	94000000 	bl	0 <main>
  d0:	11000673 	add	w19, w19, #0x1
  d4:	710a027f 	cmp	w19, #0x280
  d8:	54ffff41 	b.ne	c0 <main+0xc0>  // b.any
  dc:	f940dfe0 	ldr	x0, [sp, #440]
  e0:	b40020e0 	cbz	x0, 4fc <main+0x4fc>
  e4:	52800002 	mov	w2, #0x0                   	// #0
  e8:	52800004 	mov	w4, #0x0                   	// #0
  ec:	52800001 	mov	w1, #0x0                   	// #0
  f0:	f9400403 	ldr	x3, [x0, #8]
  f4:	f100007f 	cmp	x3, #0x0
  f8:	54001fec 	b.gt	4f4 <main+0x4f4>
  fc:	11000421 	add	w1, w1, #0x1
 100:	7101005f 	cmp	w2, #0x40
 104:	54001640 	b.eq	3cc <main+0x3cc>  // b.none
 108:	aa0003e3 	mov	x3, x0
 10c:	f9400800 	ldr	x0, [x0, #16]
 110:	b9400063 	ldr	w3, [x3]
 114:	7100fc7f 	cmp	w3, #0x3f
 118:	54000188 	b.hi	148 <main+0x148>  // b.pmore
 11c:	11000484 	add	w4, w4, #0x1
 120:	b4001ea0 	cbz	x0, 4f4 <main+0x4f4>
 124:	f9400403 	ldr	x3, [x0, #8]
 128:	f100007f 	cmp	x3, #0x0
 12c:	54001e4c 	b.gt	4f4 <main+0x4f4>
 130:	aa0003e3 	mov	x3, x0
 134:	11000421 	add	w1, w1, #0x1
 138:	f9400800 	ldr	x0, [x0, #16]
 13c:	b9400063 	ldr	w3, [x3]
 140:	7100fc7f 	cmp	w3, #0x3f
 144:	54fffec9 	b.ls	11c <main+0x11c>  // b.plast
 148:	11000442 	add	w2, w2, #0x1
 14c:	b5fffd20 	cbnz	x0, f0 <main+0xf0>
 150:	7102043f 	cmp	w1, #0x81
 154:	54001d41 	b.ne	4fc <main+0x4fc>  // b.any
 158:	7101009f 	cmp	w4, #0x40
 15c:	54001d01 	b.ne	4fc <main+0x4fc>  // b.any
 160:	7101005f 	cmp	w2, #0x40
 164:	54001cc1 	b.ne	4fc <main+0x4fc>  // b.any
 168:	34001ca0 	cbz	w0, 4fc <main+0x4fc>
 16c:	91014280 	add	x0, x20, #0x50
 170:	52800013 	mov	w19, #0x0                   	// #0
 174:	94000000 	bl	0 <main>
 178:	aa1403e0 	mov	x0, x20
 17c:	94000000 	bl	0 <main>
 180:	aa1403e0 	mov	x0, x20
 184:	94000000 	bl	0 <main>
 188:	2a1303e1 	mov	w1, w19
 18c:	aa1403e0 	mov	x0, x20
 190:	d2800002 	mov	x2, #0x0                   	// #0
 194:	94000000 	bl	0 <main>
 198:	11000673 	add	w19, w19, #0x1
 19c:	7109267f 	cmp	w19, #0x249
 1a0:	54ffff41 	b.ne	188 <main+0x188>  // b.any
 1a4:	f940dfe0 	ldr	x0, [sp, #440]
 1a8:	b4001ba0 	cbz	x0, 51c <main+0x51c>
 1ac:	52800001 	mov	w1, #0x0                   	// #0
 1b0:	14000004 	b	1c0 <main+0x1c0>
 1b4:	f9400800 	ldr	x0, [x0, #16]
 1b8:	11000421 	add	w1, w1, #0x1
 1bc:	b4000080 	cbz	x0, 1cc <main+0x1cc>
 1c0:	f9400402 	ldr	x2, [x0, #8]
 1c4:	f100005f 	cmp	x2, #0x0
 1c8:	54ffff6d 	b.le	1b4 <main+0x1b4>
 1cc:	7109243f 	cmp	w1, #0x249
 1d0:	54001a61 	b.ne	51c <main+0x51c>  // b.any
 1d4:	91014280 	add	x0, x20, #0x50
 1d8:	94000000 	bl	0 <main>
 1dc:	aa1403e0 	mov	x0, x20
 1e0:	94000000 	bl	0 <main>
 1e4:	910183e0 	add	x0, sp, #0x60
 1e8:	a90e7fff 	stp	xzr, xzr, [sp, #224]
 1ec:	d2800013 	mov	x19, #0x0                   	// #0
 1f0:	a90f7fff 	stp	xzr, xzr, [sp, #240]
 1f4:	a9107fff 	stp	xzr, xzr, [sp, #256]
 1f8:	94000000 	bl	0 <main>
 1fc:	a9505be1 	ldp	x1, x22, [sp, #256]
 200:	a94e67f5 	ldp	x21, x25, [sp, #224]
 204:	a94f63f7 	ldp	x23, x24, [sp, #240]
 208:	910183e0 	add	x0, sp, #0x60
 20c:	d2800002 	mov	x2, #0x0                   	// #0
 210:	a90e67f5 	stp	x21, x25, [sp, #224]
 214:	a90f63f7 	stp	x23, x24, [sp, #240]
 218:	a9105be1 	stp	x1, x22, [sp, #256]
 21c:	2a1303e1 	mov	w1, w19
 220:	94000000 	bl	0 <main>
 224:	f8337a80 	str	x0, [x20, x19, lsl #3]
 228:	91000673 	add	x19, x19, #0x1
 22c:	a94e67f5 	ldp	x21, x25, [sp, #224]
 230:	a94f63f7 	ldp	x23, x24, [sp, #240]
 234:	a9505be1 	ldp	x1, x22, [sp, #256]
 238:	f109267f 	cmp	x19, #0x249
 23c:	54fffe61 	b.ne	208 <main+0x208>  // b.any
 240:	4f00041f 	movi	v31.4s, #0x0
 244:	aa0103f3 	mov	x19, x1
 248:	5280001a 	mov	w26, #0x0                   	// #0
 24c:	b4000461 	cbz	x1, 2d8 <main+0x2d8>
 250:	f9400420 	ldr	x0, [x1, #8]
 254:	f100001f 	cmp	x0, #0x0
 258:	5400040c 	b.gt	2d8 <main+0x2d8>
 25c:	b9400020 	ldr	w0, [x1]
 260:	f9400825 	ldr	x5, [x1, #16]
 264:	f8607a83 	ldr	x3, [x20, x0, lsl #3]
 268:	a94703e1 	ldp	x1, x0, [sp, #112]
 26c:	cb000020 	sub	x0, x1, x0
 270:	ab801460 	adds	x0, x3, x0, asr #5
 274:	54000a04 	b.mi	3b4 <main+0x3b4>  // b.first
 278:	f1003c1f 	cmp	x0, #0xf
 27c:	540003ec 	b.gt	2f8 <main+0x2f8>
 280:	8b031420 	add	x0, x1, x3, lsl #5
 284:	f9400c01 	ldr	x1, [x0, #24]
 288:	b4000061 	cbz	x1, 294 <main+0x294>
 28c:	f9400802 	ldr	x2, [x0, #16]
 290:	f9000822 	str	x2, [x1, #16]
 294:	f9400802 	ldr	x2, [x0, #16]
 298:	eb00027f 	cmp	x19, x0
 29c:	b4000882 	cbz	x2, 3ac <main+0x3ac>
 2a0:	54000900 	b.eq	3c0 <main+0x3c0>  // b.none
 2a4:	f9000c41 	str	x1, [x2, #24]
 2a8:	eb16001f 	cmp	x0, x22
 2ac:	54000320 	b.eq	310 <main+0x310>  // b.none
 2b0:	3d80041f 	str	q31, [x0, #16]
 2b4:	d10022e0 	sub	x0, x23, #0x8
 2b8:	eb0002bf 	cmp	x21, x0
 2bc:	54000380 	b.eq	32c <main+0x32c>  // b.none
 2c0:	f80086a3 	str	x3, [x21], #8
 2c4:	1100075a 	add	w26, w26, #0x1
 2c8:	7108035f 	cmp	w26, #0x200
 2cc:	54000840 	b.eq	3d4 <main+0x3d4>  // b.none
 2d0:	aa0503e1 	mov	x1, x5
 2d4:	b5fffbe1 	cbnz	x1, 250 <main+0x250>
 2d8:	90000003 	adrp	x3, 0 <main>
 2dc:	90000002 	adrp	x2, 0 <main>
 2e0:	90000000 	adrp	x0, 0 <main>
 2e4:	91000063 	add	x3, x3, #0x0
 2e8:	91000042 	add	x2, x2, #0x0
 2ec:	91000000 	add	x0, x0, #0x0
 2f0:	52800401 	mov	w1, #0x20                  	// #32
 2f4:	94000000 	bl	0 <__assert_func>
 2f8:	9344fc01 	asr	x1, x0, #4
 2fc:	f94047e2 	ldr	x2, [sp, #136]
 300:	cb011000 	sub	x0, x0, x1, lsl #4
 304:	f8617841 	ldr	x1, [x2, x1, lsl #3]
 308:	8b001420 	add	x0, x1, x0, lsl #5
 30c:	17ffffde 	b	284 <main+0x284>
 310:	f9400c16 	ldr	x22, [x0, #24]
 314:	b4fffcf6 	cbz	x22, 2b0 <main+0x2b0>
 318:	f9000adf 	str	xzr, [x22, #16]
 31c:	3d80041f 	str	q31, [x0, #16]
 320:	d10022e0 	sub	x0, x23, #0x8
 324:	eb0002bf 	cmp	x21, x0
 328:	54fffcc1 	b.ne	2c0 <main+0x2c0>  // b.any
 32c:	f9406fe0 	ldr	x0, [sp, #216]
 330:	f100031f 	cmp	x24, #0x0
 334:	9a9f07e1 	cset	x1, ne	// ne = any
 338:	cb000300 	sub	x0, x24, x0
 33c:	f94063e2 	ldr	x2, [sp, #192]
 340:	9343fc00 	asr	x0, x0, #3
 344:	cb010000 	sub	x0, x0, x1
 348:	cb1902a1 	sub	x1, x21, x25
 34c:	9343fc21 	asr	x1, x1, #3
 350:	8b001820 	add	x0, x1, x0, lsl #6
 354:	f9406be1 	ldr	x1, [sp, #208]
 358:	cb020021 	sub	x1, x1, x2
 35c:	8b810c00 	add	x0, x0, x1, asr #3
 360:	92fc0001 	mov	x1, #0x1fffffffffffffff    	// #2305843009213693951
 364:	eb01001f 	cmp	x0, x1
 368:	540014c0 	b.eq	600 <main+0x600>  // b.none
 36c:	a94b07e0 	ldp	x0, x1, [sp, #176]
 370:	cb000300 	sub	x0, x24, x0
 374:	cb800c20 	sub	x0, x1, x0, asr #3
 378:	f100041f 	cmp	x0, #0x1
 37c:	54000a29 	b.ls	4c0 <main+0x4c0>  // b.plast
 380:	d2804000 	mov	x0, #0x200                 	// #512
 384:	a9050fe5 	stp	x5, x3, [sp, #80]
 388:	94000000 	bl	0 <_Znwm>
 38c:	f8008f00 	str	x0, [x24, #8]!
 390:	91080017 	add	x23, x0, #0x200
 394:	4f00041f 	movi	v31.4s, #0x0
 398:	aa0003f9 	mov	x25, x0
 39c:	a9450fe5 	ldp	x5, x3, [sp, #80]
 3a0:	f90002a3 	str	x3, [x21]
 3a4:	aa0003f5 	mov	x21, x0
 3a8:	17ffffc7 	b	2c4 <main+0x2c4>
 3ac:	9a9f1273 	csel	x19, x19, xzr, ne	// ne = any
 3b0:	17ffffbe 	b	2a8 <main+0x2a8>
 3b4:	aa2003e1 	mvn	x1, x0
 3b8:	aa6113e1 	mvn	x1, x1, lsr #4
 3bc:	17ffffd0 	b	2fc <main+0x2fc>
 3c0:	aa0203f3 	mov	x19, x2
 3c4:	f9000c5f 	str	xzr, [x2, #24]
 3c8:	17ffffb8 	b	2a8 <main+0x2a8>
 3cc:	52800020 	mov	w0, #0x1                   	// #1
 3d0:	17ffff60 	b	150 <main+0x150>
 3d4:	b4000b53 	cbz	x19, 53c <main+0x53c>
 3d8:	aa1303e0 	mov	x0, x19
 3dc:	52800001 	mov	w1, #0x0                   	// #0
 3e0:	14000004 	b	3f0 <main+0x3f0>
 3e4:	f9400800 	ldr	x0, [x0, #16]
 3e8:	11000421 	add	w1, w1, #0x1
 3ec:	b4000080 	cbz	x0, 3fc <main+0x3fc>
 3f0:	f9400402 	ldr	x2, [x0, #8]
 3f4:	f100005f 	cmp	x2, #0x0
 3f8:	54ffff6d 	b.le	3e4 <main+0x3e4>
 3fc:	7101243f 	cmp	w1, #0x49
 400:	540009e1 	b.ne	53c <main+0x53c>  // b.any
 404:	9102c3e0 	add	x0, sp, #0xb0
 408:	a90e67f5 	stp	x21, x25, [sp, #224]
 40c:	a90f63f7 	stp	x23, x24, [sp, #240]
 410:	a9105bf3 	stp	x19, x22, [sp, #256]
 414:	94000000 	bl	0 <main>
 418:	910183e0 	add	x0, sp, #0x60
 41c:	a90e67f5 	stp	x21, x25, [sp, #224]
 420:	a90f63f7 	stp	x23, x24, [sp, #240]
 424:	94000000 	bl	0 <main>
 428:	aa1403e0 	mov	x0, x20
 42c:	94000000 	bl	0 <main>
 430:	aa1403e0 	mov	x0, x20
 434:	d2800002 	mov	x2, #0x0                   	// #0
 438:	52800001 	mov	w1, #0x0                   	// #0
 43c:	94000000 	bl	0 <main>
 440:	d2800022 	mov	x2, #0x1                   	// #1
 444:	aa1403e0 	mov	x0, x20
 448:	2a0203e1 	mov	w1, w2
 44c:	94000000 	bl	0 <main>
 450:	f940dfe0 	ldr	x0, [sp, #440]
 454:	b4000840 	cbz	x0, 55c <main+0x55c>
 458:	52800001 	mov	w1, #0x0                   	// #0
 45c:	14000004 	b	46c <main+0x46c>
 460:	f9400800 	ldr	x0, [x0, #16]
 464:	11000421 	add	w1, w1, #0x1
 468:	b4000080 	cbz	x0, 478 <main+0x478>
 46c:	f9400402 	ldr	x2, [x0, #8]
 470:	f100005f 	cmp	x2, #0x0
 474:	54ffff6d 	b.le	460 <main+0x460>
 478:	7100043f 	cmp	w1, #0x1
 47c:	54000701 	b.ne	55c <main+0x55c>  // b.any
 480:	91014280 	add	x0, x20, #0x50
 484:	94000000 	bl	0 <main>
 488:	aa1403e0 	mov	x0, x20
 48c:	94000000 	bl	0 <main>
 490:	90000000 	adrp	x0, 0 <main>
 494:	91000000 	add	x0, x0, #0x0
 498:	94000000 	bl	0 <puts>
 49c:	a9407bfd 	ldp	x29, x30, [sp]
 4a0:	52800000 	mov	w0, #0x0                   	// #0
 4a4:	a94153f3 	ldp	x19, x20, [sp, #16]
 4a8:	d2826c0c 	mov	x12, #0x1360                	// #4960
 4ac:	a9425bf5 	ldp	x21, x22, [sp, #32]
 4b0:	a94363f7 	ldp	x23, x24, [sp, #48]
 4b4:	a9446bf9 	ldp	x25, x26, [sp, #64]
 4b8:	8b2c63ff 	add	sp, sp, x12
 4bc:	d65f03c0 	ret
 4c0:	9102c3e0 	add	x0, sp, #0xb0
 4c4:	52800002 	mov	w2, #0x0                   	// #0
 4c8:	d2800021 	mov	x1, #0x1                   	// #1
 4cc:	a9050fe5 	stp	x5, x3, [sp, #80]
 4d0:	a90e67f5 	stp	x21, x25, [sp, #224]
 4d4:	a90f63f7 	stp	x23, x24, [sp, #240]
 4d8:	a9105bf3 	stp	x19, x22, [sp, #256]
 4dc:	94000000 	bl	0 <main>
 4e0:	a9450fe5 	ldp	x5, x3, [sp, #80]
 4e4:	a94e67f5 	ldp	x21, x25, [sp, #224]
 4e8:	a94f63f7 	ldp	x23, x24, [sp, #240]
 4ec:	a9505bf3 	ldp	x19, x22, [sp, #256]
 4f0:	17ffffa4 	b	380 <main+0x380>
 4f4:	52800000 	mov	w0, #0x0                   	// #0
 4f8:	17ffff16 	b	150 <main+0x150>
 4fc:	90000003 	adrp	x3, 0 <main>
 500:	90000002 	adrp	x2, 0 <main>
 504:	90000000 	adrp	x0, 0 <main>
 508:	91000063 	add	x3, x3, #0x0
 50c:	91000042 	add	x2, x2, #0x0
 510:	91000000 	add	x0, x0, #0x0
 514:	528002e1 	mov	w1, #0x17                  	// #23
 518:	94000000 	bl	0 <__assert_func>
 51c:	90000003 	adrp	x3, 0 <main>
 520:	90000002 	adrp	x2, 0 <main>
 524:	90000000 	adrp	x0, 0 <main>
 528:	91000063 	add	x3, x3, #0x0
 52c:	91000042 	add	x2, x2, #0x0
 530:	91000000 	add	x0, x0, #0x0
 534:	52800361 	mov	w1, #0x1b                  	// #27
 538:	94000000 	bl	0 <__assert_func>
 53c:	90000003 	adrp	x3, 0 <main>
 540:	90000002 	adrp	x2, 0 <main>
 544:	90000000 	adrp	x0, 0 <main>
 548:	91000063 	add	x3, x3, #0x0
 54c:	91000042 	add	x2, x2, #0x0
 550:	91000000 	add	x0, x0, #0x0
 554:	52800401 	mov	w1, #0x20                  	// #32
 558:	94000000 	bl	0 <__assert_func>
 55c:	90000003 	adrp	x3, 0 <main>
 560:	90000002 	adrp	x2, 0 <main>
 564:	90000000 	adrp	x0, 0 <main>
 568:	91000063 	add	x3, x3, #0x0
 56c:	91000042 	add	x2, x2, #0x0
 570:	91000000 	add	x0, x0, #0x0
 574:	528004a1 	mov	w1, #0x25                  	// #37
 578:	94000000 	bl	0 <__assert_func>
 57c:	90000003 	adrp	x3, 0 <main>
 580:	90000002 	adrp	x2, 0 <main>
 584:	90000000 	adrp	x0, 0 <main>
 588:	91000063 	add	x3, x3, #0x0
 58c:	91000042 	add	x2, x2, #0x0
 590:	91000000 	add	x0, x0, #0x0
 594:	52800181 	mov	w1, #0xc                   	// #12
 598:	94000000 	bl	0 <__assert_func>
 59c:	aa0003f4 	mov	x20, x0
 5a0:	9102c3e0 	add	x0, sp, #0xb0
 5a4:	a90e67f5 	stp	x21, x25, [sp, #224]
 5a8:	a90f63f7 	stp	x23, x24, [sp, #240]
 5ac:	a9105bf3 	stp	x19, x22, [sp, #256]
 5b0:	94000000 	bl	0 <main>
 5b4:	910183e0 	add	x0, sp, #0x60
 5b8:	a90e67f5 	stp	x21, x25, [sp, #224]
 5bc:	a90f63f7 	stp	x23, x24, [sp, #240]
 5c0:	94000000 	bl	0 <main>
 5c4:	aa1403e0 	mov	x0, x20
 5c8:	94000000 	bl	0 <_Unwind_Resume>
 5cc:	aa0003f3 	mov	x19, x0
 5d0:	91014280 	add	x0, x20, #0x50
 5d4:	94000000 	bl	0 <main>
 5d8:	aa1403e0 	mov	x0, x20
 5dc:	94000000 	bl	0 <main>
 5e0:	aa1303e0 	mov	x0, x19
 5e4:	94000000 	bl	0 <_Unwind_Resume>
 5e8:	a94e67f5 	ldp	x21, x25, [sp, #224]
 5ec:	aa0003f4 	mov	x20, x0
 5f0:	a94f63f7 	ldp	x23, x24, [sp, #240]
 5f4:	a9505bf3 	ldp	x19, x22, [sp, #256]
 5f8:	17ffffea 	b	5a0 <main+0x5a0>
 5fc:	17fffff4 	b	5cc <main+0x5cc>
 600:	90000000 	adrp	x0, 0 <main>
 604:	91000000 	add	x0, x0, #0x0
 608:	94000000 	bl	0 <_ZSt20__throw_length_errorPKc>
 60c:	17fffff7 	b	5e8 <main+0x5e8>
 610:	17ffffef 	b	5cc <main+0x5cc>
 614:	17ffffee 	b	5cc <main+0x5cc>
