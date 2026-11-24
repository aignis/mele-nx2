
/home/icasula/e3-gc-submit-switch-20261124/probe.o:     file format elf64-littleaarch64


Disassembly of section .text:

0000000000000000 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>:
   0:	52800020 	mov	w0, #0x1                   	// #1
   4:	29010101 	stp	w1, w0, [x8, #8]
   8:	90000000 	adrp	x0, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
   c:	f900011f 	str	xzr, [x8]
  10:	3dc0001f 	ldr	q31, [x0]
  14:	d2a00020 	mov	x0, #0x10000               	// #65536
  18:	f9001100 	str	x0, [x8, #32]
  1c:	3d80051f 	str	q31, [x8, #16]
  20:	d65f03c0 	ret

0000000000000024 <probe>:
  24:	d10983ff 	sub	sp, sp, #0x260
  28:	90000001 	adrp	x1, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
  2c:	a9027bfd 	stp	x29, x30, [sp, #32]
  30:	910083fd 	add	x29, sp, #0x20
  34:	a90353f3 	stp	x19, x20, [sp, #48]
  38:	aa0003f3 	mov	x19, x0
  3c:	f9400020 	ldr	x0, [x1]
  40:	a9045bf5 	stp	x21, x22, [sp, #64]
  44:	91000400 	add	x0, x0, #0x1
  48:	f9000020 	str	x0, [x1]
  4c:	d2a00021 	mov	x1, #0x10000               	// #65536
  50:	a90907e0 	stp	x0, x1, [sp, #144]
  54:	d2a00040 	mov	x0, #0x20000               	// #131072
  58:	a90a07e0 	stp	x0, x1, [sp, #160]
  5c:	128fffe1 	mov	w1, #0xffff8000            	// #-32768
  60:	f9005be0 	str	x0, [sp, #176]
  64:	90000000 	adrp	x0, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
  68:	a90563f7 	stp	x23, x24, [sp, #80]
  6c:	fd40001f 	ldr	d31, [x0]
  70:	910183e0 	add	x0, sp, #0x60
  74:	a90c03f3 	stp	x19, x0, [sp, #192]
  78:	90000000 	adrp	x0, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
  7c:	91000000 	add	x0, x0, #0x0
  80:	fd005fff 	str	d31, [sp, #184]
  84:	f9006be0 	str	x0, [sp, #208]
  88:	910383e0 	add	x0, sp, #0xe0
  8c:	f90073ff 	str	xzr, [sp, #224]
  90:	94000000 	bl	0 <_Z14svcGetThreadIdPmj>
  94:	35000a20 	cbnz	w0, 1d8 <probe+0x1b4>
  98:	f94073e0 	ldr	x0, [sp, #224]
  9c:	b40009e0 	cbz	x0, 1d8 <probe+0x1b4>
  a0:	90000017 	adrp	x23, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
  a4:	910002f7 	add	x23, x23, #0x0
  a8:	c8dffee1 	ldar	x1, [x23]
  ac:	eb00003f 	cmp	x1, x0
  b0:	54000981 	b.ne	1e0 <probe+0x1bc>  // b.any
  b4:	90000018 	adrp	x24, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
  b8:	91000318 	add	x24, x24, #0x0
  bc:	c8dfff00 	ldar	x0, [x24]
  c0:	128fffe1 	mov	w1, #0xffff8000            	// #-32768
  c4:	a90dffe0 	stp	x0, xzr, [sp, #216]
  c8:	910383e0 	add	x0, sp, #0xe0
  cc:	94000000 	bl	0 <_Z14svcGetThreadIdPmj>
  d0:	7100001f 	cmp	w0, #0x0
  d4:	f94073e0 	ldr	x0, [sp, #224]
  d8:	910243e3 	add	x3, sp, #0x90
  dc:	9a9f0000 	csel	x0, x0, xzr, eq	// eq = none
  e0:	c89fff03 	stlr	x3, [x24]
  e4:	c89ffee0 	stlr	x0, [x23]
  e8:	aa1303e1 	mov	x1, x19
  ec:	9101a3f5 	add	x21, sp, #0x68
  f0:	52800604 	mov	w4, #0x30                  	// #48
  f4:	d2800002 	mov	x2, #0x0                   	// #0
  f8:	52800160 	mov	w0, #0xb                   	// #11
  fc:	94000000 	bl	0 <lift_session_trace_emit>
 100:	a94c8be0 	ldp	x0, x2, [sp, #200]
 104:	910383e8 	add	x8, sp, #0xe0
 108:	52800001 	mov	w1, #0x0                   	// #0
 10c:	d63f0040 	blr	x2
 110:	f9404be0 	ldr	x0, [sp, #144]
 114:	910383e3 	add	x3, sp, #0xe0
 118:	52800504 	mov	w4, #0x28                  	// #40
 11c:	d2800002 	mov	x2, #0x0                   	// #0
 120:	aa1303e1 	mov	x1, x19
 124:	f90073e0 	str	x0, [sp, #224]
 128:	52800180 	mov	w0, #0xc                   	// #12
 12c:	94000000 	bl	0 <lift_session_trace_emit>
 130:	910383e0 	add	x0, sp, #0xe0
 134:	128fffe1 	mov	w1, #0xffff8000            	// #-32768
 138:	f90073ff 	str	xzr, [sp, #224]
 13c:	94000000 	bl	0 <_Z14svcGetThreadIdPmj>
 140:	2a0003f3 	mov	w19, w0
 144:	350000c0 	cbnz	w0, 15c <probe+0x138>
 148:	f94073e0 	ldr	x0, [sp, #224]
 14c:	b4000080 	cbz	x0, 15c <probe+0x138>
 150:	c8dffee1 	ldar	x1, [x23]
 154:	eb00003f 	cmp	x1, x0
 158:	540004c0 	b.eq	1f0 <probe+0x1cc>  // b.none
 15c:	f9404be0 	ldr	x0, [sp, #144]
 160:	f90073e0 	str	x0, [sp, #224]
 164:	f94063e1 	ldr	x1, [sp, #192]
 168:	d2800040 	mov	x0, #0x2                   	// #2
 16c:	f2c00060 	movk	x0, #0x3, lsl #32
 170:	9101a3f5 	add	x21, sp, #0x68
 174:	910383e3 	add	x3, sp, #0xe0
 178:	52800304 	mov	w4, #0x18                  	// #24
 17c:	d2800002 	mov	x2, #0x0                   	// #0
 180:	a90effe0 	stp	x0, xzr, [sp, #232]
 184:	528001a0 	mov	w0, #0xd                   	// #13
 188:	94000000 	bl	0 <lift_session_trace_emit>
 18c:	f9406ff3 	ldr	x19, [sp, #216]
 190:	910383e0 	add	x0, sp, #0xe0
 194:	128fffe1 	mov	w1, #0xffff8000            	// #-32768
 198:	f90073ff 	str	xzr, [sp, #224]
 19c:	94000000 	bl	0 <_Z14svcGetThreadIdPmj>
 1a0:	7100001f 	cmp	w0, #0x0
 1a4:	f94073e0 	ldr	x0, [sp, #224]
 1a8:	9a9f0000 	csel	x0, x0, xzr, eq	// eq = none
 1ac:	c89fff13 	stlr	x19, [x24]
 1b0:	f100027f 	cmp	x19, #0x0
 1b4:	9a9f1000 	csel	x0, x0, xzr, ne	// ne = any
 1b8:	c89ffee0 	stlr	x0, [x23]
 1bc:	a9427bfd 	ldp	x29, x30, [sp, #32]
 1c0:	52800020 	mov	w0, #0x1                   	// #1
 1c4:	a94353f3 	ldp	x19, x20, [sp, #48]
 1c8:	a9445bf5 	ldp	x21, x22, [sp, #64]
 1cc:	a94563f7 	ldp	x23, x24, [sp, #80]
 1d0:	910983ff 	add	sp, sp, #0x260
 1d4:	d65f03c0 	ret
 1d8:	90000017 	adrp	x23, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
 1dc:	910002f7 	add	x23, x23, #0x0
 1e0:	90000018 	adrp	x24, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
 1e4:	d2800000 	mov	x0, #0x0                   	// #0
 1e8:	91000318 	add	x24, x24, #0x0
 1ec:	17ffffb5 	b	c0 <probe+0x9c>
 1f0:	c8dfff14 	ldar	x20, [x24]
 1f4:	b4fffb54 	cbz	x20, 15c <probe+0x138>
 1f8:	29451680 	ldp	w0, w5, [x20, #40]
 1fc:	90000002 	adrp	x2, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
 200:	f9400a87 	ldr	x7, [x20, #16]
 204:	91000042 	add	x2, x2, #0x0
 208:	f9401a84 	ldr	x4, [x20, #48]
 20c:	d2803001 	mov	x1, #0x180                 	// #384
 210:	a9401a83 	ldp	x3, x6, [x20]
 214:	b90013e0 	str	w0, [sp, #16]
 218:	f9401280 	ldr	x0, [x20, #32]
 21c:	f90007e0 	str	x0, [sp, #8]
 220:	f9400e80 	ldr	x0, [x20, #24]
 224:	f90003e0 	str	x0, [sp]
 228:	910383e0 	add	x0, sp, #0xe0
 22c:	94000000 	bl	0 <snprintf>
 230:	b9402a80 	ldr	w0, [x20, #40]
 234:	34fff940 	cbz	w0, 15c <probe+0x138>
 238:	90000016 	adrp	x22, 0 <_ZZN2T87GcTrace5ScopeIZ5probeEUljE_EC4EmmmmmjRS2_ENUlPvjE_4_FUNES5_j>
 23c:	910002d6 	add	x22, x22, #0x0
 240:	a9438a80 	ldp	x0, x2, [x20, #56]
 244:	aa1503e8 	mov	x8, x21
 248:	2a1303e1 	mov	w1, w19
 24c:	d63f0040 	blr	x2
 250:	a9479fe6 	ldp	x6, x7, [sp, #120]
 254:	2a1303e4 	mov	w4, w19
 258:	f9400283 	ldr	x3, [x20]
 25c:	aa1603e2 	mov	x2, x22
 260:	b94077e5 	ldr	w5, [sp, #116]
 264:	d2803001 	mov	x1, #0x180                 	// #384
 268:	f94047e0 	ldr	x0, [sp, #136]
 26c:	f90003e0 	str	x0, [sp]
 270:	910383e0 	add	x0, sp, #0xe0
 274:	11000673 	add	w19, w19, #0x1
 278:	94000000 	bl	0 <snprintf>
 27c:	b9402a80 	ldr	w0, [x20, #40]
 280:	6b00027f 	cmp	w19, w0
 284:	54fffde3 	b.cc	240 <probe+0x21c>  // b.lo, b.ul, b.last
 288:	17ffffb5 	b	15c <probe+0x138>
 28c:	f9406ff3 	ldr	x19, [sp, #216]
 290:	aa0003f4 	mov	x20, x0
 294:	128fffe1 	mov	w1, #0xffff8000            	// #-32768
 298:	aa1503e0 	mov	x0, x21
 29c:	f90037ff 	str	xzr, [sp, #104]
 2a0:	94000000 	bl	0 <_Z14svcGetThreadIdPmj>
 2a4:	7100001f 	cmp	w0, #0x0
 2a8:	f94037e0 	ldr	x0, [sp, #104]
 2ac:	9a9f0000 	csel	x0, x0, xzr, eq	// eq = none
 2b0:	c89fff13 	stlr	x19, [x24]
 2b4:	f100027f 	cmp	x19, #0x0
 2b8:	9a9f1000 	csel	x0, x0, xzr, ne	// ne = any
 2bc:	c89ffee0 	stlr	x0, [x23]
 2c0:	aa1403e0 	mov	x0, x20
 2c4:	94000000 	bl	0 <_Unwind_Resume>
