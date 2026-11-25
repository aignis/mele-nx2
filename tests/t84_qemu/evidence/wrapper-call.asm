
/home/icasula/e2-integration-09-b5-2c0-oom/out/t84/build/lift-host-t84:     file format elf64-littleaarch64


Disassembly of section .init:

Disassembly of section .plt:

Disassembly of section .text:

0000000000403010 <host_shim_hit>:
  403010:	d10343ff 	sub	sp, sp, #0xd0
  403014:	9004ee63 	adrp	x3, a1cf000 <tunable_list+0xa90>
  403018:	f9461c63 	ldr	x3, [x3, #3128]
  40301c:	a9077bfd 	stp	x29, x30, [sp, #112]
  403020:	9101c3fd 	add	x29, sp, #0x70
  403024:	a90853f3 	stp	x19, x20, [sp, #128]
  403028:	aa0203f4 	mov	x20, x2
  40302c:	a9095bf5 	stp	x21, x22, [sp, #144]
  403030:	aa0103f5 	mov	x21, x1
  403034:	a90a63f7 	stp	x23, x24, [sp, #160]
  403038:	d344feb6 	lsr	x22, x21, #4
  40303c:	9004efd7 	adrp	x23, a1fb000 <nc_shim.3+0x73e0>
  403040:	a90b6bf9 	stp	x25, x26, [sp, #176]
  403044:	aa0003fa 	mov	x26, x0
  403048:	9004ef98 	adrp	x24, a1f3000 <nc_name.2+0x73e0>
  40304c:	a90c73fb 	stp	x27, x28, [sp, #192]
  403050:	f9400060 	ldr	x0, [x3]
  403054:	f90037e0 	str	x0, [sp, #104]
  403058:	d2800000 	mov	x0, #0x0                   	// #0
  40305c:	94001fe2 	bl	40afe4 <lift_hle_enter>
  403060:	d350fea0 	lsr	x0, x21, #16
  403064:	4a0002d6 	eor	w22, w22, w0
  403068:	913082e0 	add	x0, x23, #0xc20
  40306c:	92402ed6 	and	x22, x22, #0xfff
  403070:	f8767800 	ldr	x0, [x0, x22, lsl #3]
  403074:	eb0002bf 	cmp	x21, x0
  403078:	540000a1 	b.ne	40308c <host_shim_hit+0x7c>  // b.any
  40307c:	91308300 	add	x0, x24, #0xc20
  403080:	f8767800 	ldr	x0, [x0, x22, lsl #3]
  403084:	eb00035f 	cmp	x26, x0
  403088:	54004440 	b.eq	403910 <host_shim_hit+0x900>  // b.none
  40308c:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  403090:	f946d800 	ldr	x0, [x0, #3504]
  403094:	b9400001 	ldr	w1, [x0]
  403098:	34000221 	cbz	w1, 4030dc <host_shim_hit+0xcc>
  40309c:	9004ee62 	adrp	x2, a1cf000 <tunable_list+0xa90>
  4030a0:	f947d842 	ldr	x2, [x2, #4016]
  4030a4:	52800003 	mov	w3, #0x0                   	// #0
  4030a8:	91004044 	add	x4, x2, #0x10
  4030ac:	14000005 	b	4030c0 <host_shim_hit+0xb0>
  4030b0:	11000463 	add	w3, w3, #0x1
  4030b4:	91008084 	add	x4, x4, #0x20
  4030b8:	6b01007f 	cmp	w3, w1
  4030bc:	54000100 	b.eq	4030dc <host_shim_hit+0xcc>  // b.none
  4030c0:	f9400080 	ldr	x0, [x4]
  4030c4:	eb00035f 	cmp	x26, x0
  4030c8:	54ffff41 	b.ne	4030b0 <host_shim_hit+0xa0>  // b.any
  4030cc:	d37b7c63 	ubfiz	x3, x3, #5, #32
  4030d0:	8b030042 	add	x2, x2, x3
  4030d4:	f9400c59 	ldr	x25, [x2, #24]
  4030d8:	b5000219 	cbnz	x25, 403118 <host_shim_hit+0x108>
  4030dc:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  4030e0:	f9453c00 	ldr	x0, [x0, #2680]
  4030e4:	9004ee63 	adrp	x3, a1cf000 <tunable_list+0xa90>
  4030e8:	f9457c63 	ldr	x3, [x3, #2808]
  4030ec:	b9400001 	ldr	w1, [x0]
  4030f0:	8b011061 	add	x1, x3, x1, lsl #4
  4030f4:	eb03003f 	cmp	x1, x3
  4030f8:	540000e0 	b.eq	403114 <host_shim_hit+0x104>  // b.none
  4030fc:	f9400460 	ldr	x0, [x3, #8]
  403100:	eb00035f 	cmp	x26, x0
  403104:	54001c00 	b.eq	403484 <host_shim_hit+0x474>  // b.none
  403108:	91004063 	add	x3, x3, #0x10
  40310c:	eb03003f 	cmp	x1, x3
  403110:	54ffff61 	b.ne	4030fc <host_shim_hit+0xec>  // b.any
  403114:	d2800019 	mov	x25, #0x0                   	// #0
  403118:	aa1503e0 	mov	x0, x21
  40311c:	97fff911 	bl	401560 <me1_import_by_entry>
  403120:	b4001bc0 	cbz	x0, 403498 <host_shim_hit+0x488>
  403124:	f940141b 	ldr	x27, [x0, #40]
  403128:	f9400c00 	ldr	x0, [x0, #24]
  40312c:	f90017e0 	str	x0, [sp, #40]
  403130:	b4001bbb 	cbz	x27, 4034a4 <host_shim_hit+0x494>
  403134:	aa1503e0 	mov	x0, x21
  403138:	97fff952 	bl	401680 <me1_name_for>
  40313c:	f100001f 	cmp	x0, #0x0
  403140:	9a9b1013 	csel	x19, x0, x27, ne	// ne = any
  403144:	aa1303e0 	mov	x0, x19
  403148:	f004e021 	adrp	x1, a00a000 <me1_identity_table+0x97b8>
  40314c:	91392021 	add	x1, x1, #0xe48
  403150:	9401189c 	bl	4493c0 <strcmp>
  403154:	7100001f 	cmp	w0, #0x0
  403158:	9004e001 	adrp	x1, a003000 <me1_identity_table+0x27b8>
  40315c:	aa1303e0 	mov	x0, x19
  403160:	1a9f17f9 	cset	w25, eq	// eq = none
  403164:	91306021 	add	x1, x1, #0xc18
  403168:	94011896 	bl	4493c0 <strcmp>
  40316c:	340000c0 	cbz	w0, 403184 <host_shim_hit+0x174>
  403170:	f004e041 	adrp	x1, a00e000 <me1_identity_table+0xd7b8>
  403174:	aa1303e0 	mov	x0, x19
  403178:	912ae021 	add	x1, x1, #0xab8
  40317c:	94011891 	bl	4493c0 <strcmp>
  403180:	35000040 	cbnz	w0, 403188 <host_shim_hit+0x178>
  403184:	321f0339 	orr	w25, w25, #0x2
  403188:	aa1303e0 	mov	x0, x19
  40318c:	d004e021 	adrp	x1, a009000 <me1_identity_table+0x87b8>
  403190:	912ae021 	add	x1, x1, #0xab8
  403194:	9401188b 	bl	4493c0 <strcmp>
  403198:	7100001f 	cmp	w0, #0x0
  40319c:	321e0321 	orr	w1, w25, #0x4
  4031a0:	1a990039 	csel	w25, w1, w25, eq	// eq = none
  4031a4:	aa1303e0 	mov	x0, x19
  4031a8:	9004e001 	adrp	x1, a003000 <me1_identity_table+0x27b8>
  4031ac:	91240021 	add	x1, x1, #0x900
  4031b0:	94011884 	bl	4493c0 <strcmp>
  4031b4:	7100001f 	cmp	w0, #0x0
  4031b8:	321d0321 	orr	w1, w25, #0x8
  4031bc:	aa1303e0 	mov	x0, x19
  4031c0:	1a990039 	csel	w25, w1, w25, eq	// eq = none
  4031c4:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  4031c8:	91122021 	add	x1, x1, #0x488
  4031cc:	94011ad5 	bl	449d20 <strstr>
  4031d0:	aa0003fb 	mov	x27, x0
  4031d4:	b4002de0 	cbz	x0, 403790 <host_shim_hit+0x780>
  4031d8:	321c0339 	orr	w25, w25, #0x10
  4031dc:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  4031e0:	aa1303e0 	mov	x0, x19
  4031e4:	91128021 	add	x1, x1, #0x4a0
  4031e8:	94011ace 	bl	449d20 <strstr>
  4031ec:	b4002880 	cbz	x0, 4036fc <host_shim_hit+0x6ec>
  4031f0:	321b0339 	orr	w25, w25, #0x20
  4031f4:	aa1303e0 	mov	x0, x19
  4031f8:	9004e041 	adrp	x1, a00b000 <me1_identity_table+0xa7b8>
  4031fc:	91382021 	add	x1, x1, #0xe08
  403200:	94011870 	bl	4493c0 <strcmp>
  403204:	7100001f 	cmp	w0, #0x0
  403208:	321a0321 	orr	w1, w25, #0x40
  40320c:	1a990039 	csel	w25, w1, w25, eq	// eq = none
  403210:	aa1303e0 	mov	x0, x19
  403214:	9004e041 	adrp	x1, a00b000 <me1_identity_table+0xa7b8>
  403218:	91390021 	add	x1, x1, #0xe40
  40321c:	94011869 	bl	4493c0 <strcmp>
  403220:	7100001f 	cmp	w0, #0x0
  403224:	32190321 	orr	w1, w25, #0x80
  403228:	aa1303e0 	mov	x0, x19
  40322c:	1a990039 	csel	w25, w1, w25, eq	// eq = none
  403230:	aa1303fb 	mov	x27, x19
  403234:	9004e041 	adrp	x1, a00b000 <me1_identity_table+0xa7b8>
  403238:	91214021 	add	x1, x1, #0x850
  40323c:	94011861 	bl	4493c0 <strcmp>
  403240:	34002100 	cbz	w0, 403660 <host_shim_hit+0x650>
  403244:	12003f23 	and	w3, w25, #0xffff
  403248:	1200033c 	and	w28, w25, #0x1
  40324c:	9004ef42 	adrp	x2, a1eb000 <nc_nid.1+0x73e0>
  403250:	91308042 	add	x2, x2, #0xc20
  403254:	913082f7 	add	x23, x23, #0xc20
  403258:	91308318 	add	x24, x24, #0xc20
  40325c:	9004ef01 	adrp	x1, a1e3000 <nc_flags.0+0x13e0>
  403260:	d004eee0 	adrp	x0, a1e1000 <recomp_indirect_cache+0xf5f0>
  403264:	91308021 	add	x1, x1, #0xc20
  403268:	91308000 	add	x0, x0, #0xc20
  40326c:	f8367853 	str	x19, [x2, x22, lsl #3]
  403270:	f94017e2 	ldr	x2, [sp, #40]
  403274:	f8367af5 	str	x21, [x23, x22, lsl #3]
  403278:	f8367b1a 	str	x26, [x24, x22, lsl #3]
  40327c:	78367803 	strh	w3, [x0, x22, lsl #1]
  403280:	f8367822 	str	x2, [x1, x22, lsl #3]
  403284:	d004eef7 	adrp	x23, a1e1000 <recomp_indirect_cache+0xf5f0>
  403288:	912f42f8 	add	x24, x23, #0xbd0
  40328c:	91005301 	add	x1, x24, #0x14
  403290:	52800020 	mov	w0, #0x1                   	// #1
  403294:	9400becb 	bl	432dc0 <__aarch64_ldadd4_relax>
  403298:	11000416 	add	w22, w0, #0x1
  40329c:	91002300 	add	x0, x24, #0x8
  4032a0:	f900001b 	str	x27, [x0]
  4032a4:	f9000f15 	str	x21, [x24, #24]
  4032a8:	b4001133 	cbz	x19, 4034cc <host_shim_hit+0x4bc>
  4032ac:	f9401683 	ldr	x3, [x20, #40]
  4032b0:	9004e060 	adrp	x0, a00f000 <me1_identity_table+0xe7b8>
  4032b4:	aa1503e2 	mov	x2, x21
  4032b8:	911c2000 	add	x0, x0, #0x708
  4032bc:	aa1303e1 	mov	x1, x19
  4032c0:	94002d90 	bl	40e900 <lift_trace>
  4032c4:	3500115c 	cbnz	w28, 4034ec <host_shim_hit+0x4dc>
  4032c8:	912f42e0 	add	x0, x23, #0xbd0
  4032cc:	b9402000 	ldr	w0, [x0, #32]
  4032d0:	7100001f 	cmp	w0, #0x0
  4032d4:	7a4012c0 	ccmp	w22, w0, #0x0, ne	// ne = any
  4032d8:	540047c8 	b.hi	403bd0 <host_shim_hit+0xbc0>  // b.pmore
  4032dc:	37081bd9 	tbnz	w25, #1, 403654 <host_shim_hit+0x644>
  4032e0:	9004ee78 	adrp	x24, a1cf000 <tunable_list+0xa90>
  4032e4:	f945d318 	ldr	x24, [x24, #2976]
  4032e8:	aa1403e1 	mov	x1, x20
  4032ec:	aa1303e0 	mov	x0, x19
  4032f0:	d2bc0003 	mov	x3, #0xe0000000            	// #3758096384
  4032f4:	f9400302 	ldr	x2, [x24]
  4032f8:	940025fa 	bl	40cae0 <lift_vc_bridge_capture_submit>
  4032fc:	2a0003f6 	mov	w22, w0
  403300:	37f83b60 	tbnz	w0, #31, 403a6c <host_shim_hit+0xa5c>
  403304:	721a0b3f 	tst	w25, #0x1c0
  403308:	54001600 	b.eq	4035c8 <host_shim_hit+0x5b8>  // b.none
  40330c:	f940169c 	ldr	x28, [x20, #40]
  403310:	12a40000 	mov	w0, #0xdfffffff            	// #-536870913
  403314:	f9400e82 	ldr	x2, [x20, #24]
  403318:	eb00039f 	cmp	x28, x0
  40331c:	54001ac9 	b.ls	403674 <host_shim_hit+0x664>  // b.plast
  403320:	f9009a9f 	str	xzr, [x20, #304]
  403324:	340038d6 	cbz	w22, 403a3c <host_shim_hit+0xa2c>
  403328:	d280001b 	mov	x27, #0x0                   	// #0
  40332c:	f004e001 	adrp	x1, a006000 <me1_identity_table+0x57b8>
  403330:	aa1303e0 	mov	x0, x19
  403334:	9128c021 	add	x1, x1, #0xa30
  403338:	94011822 	bl	4493c0 <strcmp>
  40333c:	34003420 	cbz	w0, 4039c0 <host_shim_hit+0x9b0>
  403340:	f004e001 	adrp	x1, a006000 <me1_identity_table+0x57b8>
  403344:	aa1303e0 	mov	x0, x19
  403348:	91220021 	add	x1, x1, #0x880
  40334c:	9401181d 	bl	4493c0 <strcmp>
  403350:	34003380 	cbz	w0, 4039c0 <host_shim_hit+0x9b0>
  403354:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403358:	aa1303e0 	mov	x0, x19
  40335c:	91176021 	add	x1, x1, #0x5d8
  403360:	94011818 	bl	4493c0 <strcmp>
  403364:	34002a40 	cbz	w0, 4038ac <host_shim_hit+0x89c>
  403368:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  40336c:	aa1303e0 	mov	x0, x19
  403370:	9117a021 	add	x1, x1, #0x5e8
  403374:	94011813 	bl	4493c0 <strcmp>
  403378:	340029a0 	cbz	w0, 4038ac <host_shim_hit+0x89c>
  40337c:	d503201f 	nop
  403380:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  403384:	f9475800 	ldr	x0, [x0, #3760]
  403388:	9004ee61 	adrp	x1, a1cf000 <tunable_list+0xa90>
  40338c:	f947d021 	ldr	x1, [x1, #4000]
  403390:	f100001f 	cmp	x0, #0x0
  403394:	fa401824 	ccmp	x1, #0x0, #0x4, ne	// ne = any
  403398:	54000060 	b.eq	4033a4 <host_shim_hit+0x394>  // b.none
  40339c:	b9400020 	ldr	w0, [x1]
  4033a0:	350037c0 	cbnz	w0, 403a98 <host_shim_hit+0xa88>
  4033a4:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  4033a8:	f946b800 	ldr	x0, [x0, #3440]
  4033ac:	b40000a0 	cbz	x0, 4033c0 <host_shim_hit+0x3b0>
  4033b0:	36180099 	tbz	w25, #3, 4033c0 <host_shim_hit+0x3b0>
  4033b4:	f9401680 	ldr	x0, [x20, #40]
  4033b8:	f10fa01f 	cmp	x0, #0x3e8
  4033bc:	54003a09 	b.ls	403afc <host_shim_hit+0xaec>  // b.plast
  4033c0:	f9409a83 	ldr	x3, [x20, #304]
  4033c4:	aa1403e2 	mov	x2, x20
  4033c8:	aa1503e1 	mov	x1, x21
  4033cc:	aa1303e0 	mov	x0, x19
  4033d0:	94002d4d 	bl	40e904 <lift_trace_hle>
  4033d4:	37201f59 	tbnz	w25, #4, 4037bc <host_shim_hit+0x7ac>
  4033d8:	372823d9 	tbnz	w25, #5, 403850 <host_shim_hit+0x840>
  4033dc:	b004ee77 	adrp	x23, a1d0000 <.got.plt+0x18>
  4033e0:	910102e0 	add	x0, x23, #0x40
  4033e4:	b9400016 	ldr	w22, [x0]
  4033e8:	34000316 	cbz	w22, 403448 <host_shim_hit+0x438>
  4033ec:	510006c1 	sub	w1, w22, #0x1
  4033f0:	2a1603e0 	mov	w0, w22
  4033f4:	910102e2 	add	x2, x23, #0x40
  4033f8:	9400be46 	bl	432d10 <__aarch64_cas4_relax>
  4033fc:	6b16001f 	cmp	w0, w22
  403400:	2a0003f6 	mov	w22, w0
  403404:	54ffff21 	b.ne	4033e8 <host_shim_hit+0x3d8>  // b.any
  403408:	34000200 	cbz	w0, 403448 <host_shim_hit+0x438>
  40340c:	a9419a87 	ldp	x7, x6, [x20, #24]
  403410:	aa1503e4 	mov	x4, x21
  403414:	f9401685 	ldr	x5, [x20, #40]
  403418:	aa1303e2 	mov	x2, x19
  40341c:	f94017e3 	ldr	x3, [sp, #40]
  403420:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403424:	f9409a80 	ldr	x0, [x20, #304]
  403428:	f90003e0 	str	x0, [sp]
  40342c:	911aa021 	add	x1, x1, #0x6a8
  403430:	52800040 	mov	w0, #0x2                   	// #2
  403434:	94012b6b 	bl	44e1e0 <___printf_chk>
  403438:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  40343c:	f9456000 	ldr	x0, [x0, #2752]
  403440:	f9400000 	ldr	x0, [x0]
  403444:	9400d4bb 	bl	438730 <_IO_fflush>
  403448:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  40344c:	f9461c00 	ldr	x0, [x0, #3128]
  403450:	f94037e2 	ldr	x2, [sp, #104]
  403454:	f9400001 	ldr	x1, [x0]
  403458:	eb010042 	subs	x2, x2, x1
  40345c:	d2800001 	mov	x1, #0x0                   	// #0
  403460:	54003b61 	b.ne	403bcc <host_shim_hit+0xbbc>  // b.any
  403464:	a9477bfd 	ldp	x29, x30, [sp, #112]
  403468:	a94853f3 	ldp	x19, x20, [sp, #128]
  40346c:	a9495bf5 	ldp	x21, x22, [sp, #144]
  403470:	a94a63f7 	ldp	x23, x24, [sp, #160]
  403474:	a94b6bf9 	ldp	x25, x26, [sp, #176]
  403478:	a94c73fb 	ldp	x27, x28, [sp, #192]
  40347c:	910343ff 	add	sp, sp, #0xd0
  403480:	14001ee8 	b	40b020 <lift_hle_leave>
  403484:	f8410479 	ldr	x25, [x3], #16
  403488:	b4ffe379 	cbz	x25, 4030f4 <host_shim_hit+0xe4>
  40348c:	aa1503e0 	mov	x0, x21
  403490:	97fff834 	bl	401560 <me1_import_by_entry>
  403494:	b5ffe480 	cbnz	x0, 403124 <host_shim_hit+0x114>
  403498:	9004e060 	adrp	x0, a00f000 <me1_identity_table+0xe7b8>
  40349c:	91120000 	add	x0, x0, #0x480
  4034a0:	f90017e0 	str	x0, [sp, #40]
  4034a4:	aa1503e0 	mov	x0, x21
  4034a8:	97fff876 	bl	401680 <me1_name_for>
  4034ac:	aa0003f3 	mov	x19, x0
  4034b0:	b5ffe4a0 	cbnz	x0, 403144 <host_shim_hit+0x134>
  4034b4:	b5003599 	cbnz	x25, 403b64 <host_shim_hit+0xb54>
  4034b8:	5280001c 	mov	w28, #0x0                   	// #0
  4034bc:	d280001b 	mov	x27, #0x0                   	// #0
  4034c0:	52800003 	mov	w3, #0x0                   	// #0
  4034c4:	52800019 	mov	w25, #0x0                   	// #0
  4034c8:	17ffff61 	b	40324c <host_shim_hit+0x23c>
  4034cc:	f9401683 	ldr	x3, [x20, #40]
  4034d0:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  4034d4:	9004e060 	adrp	x0, a00f000 <me1_identity_table+0xe7b8>
  4034d8:	911be021 	add	x1, x1, #0x6f8
  4034dc:	911c2000 	add	x0, x0, #0x708
  4034e0:	aa1503e2 	mov	x2, x21
  4034e4:	94002d07 	bl	40e900 <lift_trace>
  4034e8:	340022fc 	cbz	w28, 403944 <host_shim_hit+0x934>
  4034ec:	a9437284 	ldp	x4, x28, [x20, #48]
  4034f0:	d29fff03 	mov	x3, #0xfff8                	// #65528
  4034f4:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  4034f8:	f945d000 	ldr	x0, [x0, #2976]
  4034fc:	f2bbffe3 	movk	x3, #0xdfff, lsl #16
  403500:	d2800007 	mov	x7, #0x0                   	// #0
  403504:	f9400002 	ldr	x2, [x0]
  403508:	d100c081 	sub	x1, x4, #0x30
  40350c:	f9404a80 	ldr	x0, [x20, #144]
  403510:	f9001be0 	str	x0, [sp, #48]
  403514:	eb03003f 	cmp	x1, x3
  403518:	54000048 	b.hi	403520 <host_shim_hit+0x510>  // b.pmore
  40351c:	f8616847 	ldr	x7, [x2, x1]
  403520:	d2900000 	mov	x0, #0x8000                	// #32768
  403524:	f2a04b20 	movk	x0, #0x259, lsl #16
  403528:	8b000040 	add	x0, x2, x0
  40352c:	d2bc0003 	mov	x3, #0xe0000000            	// #3758096384
  403530:	d2800005 	mov	x5, #0x0                   	// #0
  403534:	f9558001 	ldr	x1, [x0, #11008]
  403538:	91002020 	add	x0, x1, #0x8
  40353c:	eb03001f 	cmp	x0, x3
  403540:	54000048 	b.hi	403548 <host_shim_hit+0x538>  // b.pmore
  403544:	f8616845 	ldr	x5, [x2, x1]
  403548:	91002386 	add	x6, x28, #0x8
  40354c:	d2bc0000 	mov	x0, #0xe0000000            	// #3758096384
  403550:	d2800018 	mov	x24, #0x0                   	// #0
  403554:	eb0000df 	cmp	x6, x0
  403558:	54000048 	b.hi	403560 <host_shim_hit+0x550>  // b.pmore
  40355c:	f87c6858 	ldr	x24, [x2, x28]
  403560:	a90487e7 	stp	x7, x1, [sp, #72]
  403564:	9004ee7b 	adrp	x27, a1cf000 <tunable_list+0xa90>
  403568:	f9456b7b 	ldr	x27, [x27, #2768]
  40356c:	f9002fe5 	str	x5, [sp, #88]
  403570:	f9400360 	ldr	x0, [x27]
  403574:	a90393e0 	stp	x0, x4, [sp, #56]
  403578:	940020d6 	bl	40b8d0 <me1_current_slot>
  40357c:	b9001be0 	str	w0, [sp, #24]
  403580:	a9441fe4 	ldp	x4, x7, [sp, #64]
  403584:	f9000bf8 	str	x24, [sp, #16]
  403588:	f9401be6 	ldr	x6, [sp, #48]
  40358c:	aa1503e3 	mov	x3, x21
  403590:	f9401fe0 	ldr	x0, [sp, #56]
  403594:	9004e062 	adrp	x2, a00f000 <me1_identity_table+0xe7b8>
  403598:	a94517e1 	ldp	x1, x5, [sp, #80]
  40359c:	a90017e1 	stp	x1, x5, [sp]
  4035a0:	91136042 	add	x2, x2, #0x4d8
  4035a4:	9004ee78 	adrp	x24, a1cf000 <tunable_list+0xa90>
  4035a8:	f9456318 	ldr	x24, [x24, #2752]
  4035ac:	aa1c03e5 	mov	x5, x28
  4035b0:	52800041 	mov	w1, #0x2                   	// #2
  4035b4:	94012ac3 	bl	44e0c0 <___fprintf_chk>
  4035b8:	f9400300 	ldr	x0, [x24]
  4035bc:	9400d45d 	bl	438730 <_IO_fflush>
  4035c0:	b5ffe853 	cbnz	x19, 4032c8 <host_shim_hit+0x2b8>
  4035c4:	140000e4 	b	403954 <host_shim_hit+0x944>
  4035c8:	37102319 	tbnz	w25, #2, 403a28 <host_shim_hit+0xa18>
  4035cc:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  4035d0:	f9460400 	ldr	x0, [x0, #3080]
  4035d4:	910183fb 	add	x27, sp, #0x60
  4035d8:	b40000c0 	cbz	x0, 4035f0 <host_shim_hit+0x5e0>
  4035dc:	aa1403e1 	mov	x1, x20
  4035e0:	aa1b03e2 	mov	x2, x27
  4035e4:	aa1303e0 	mov	x0, x19
  4035e8:	94000b82 	bl	4063f0 <lift_heap_dispatch>
  4035ec:	350000c0 	cbnz	w0, 403604 <host_shim_hit+0x5f4>
  4035f0:	aa1b03e2 	mov	x2, x27
  4035f4:	aa1403e1 	mov	x1, x20
  4035f8:	aa1303e0 	mov	x0, x19
  4035fc:	9400285e 	bl	40d774 <lift_videoout_dispatch>
  403600:	34001ca0 	cbz	w0, 403994 <host_shim_hit+0x984>
  403604:	f94033fb 	ldr	x27, [sp, #96]
  403608:	f9009a9b 	str	x27, [x20, #304]
  40360c:	34ffe916 	cbz	w22, 40332c <host_shim_hit+0x31c>
  403610:	b500285b 	cbnz	x27, 403b18 <host_shim_hit+0xb08>
  403614:	f004e001 	adrp	x1, a006000 <me1_identity_table+0x57b8>
  403618:	aa1303e0 	mov	x0, x19
  40361c:	9128c021 	add	x1, x1, #0xa30
  403620:	94011768 	bl	4493c0 <strcmp>
  403624:	35001b40 	cbnz	w0, 40398c <host_shim_hit+0x97c>
  403628:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  40362c:	aa1303e0 	mov	x0, x19
  403630:	91176021 	add	x1, x1, #0x5d8
  403634:	94011763 	bl	4493c0 <strcmp>
  403638:	340013c0 	cbz	w0, 4038b0 <host_shim_hit+0x8a0>
  40363c:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403640:	aa1303e0 	mov	x0, x19
  403644:	9117a021 	add	x1, x1, #0x5e8
  403648:	9401175e 	bl	4493c0 <strcmp>
  40364c:	34001320 	cbz	w0, 4038b0 <host_shim_hit+0x8a0>
  403650:	17ffff4c 	b	403380 <host_shim_hit+0x370>
  403654:	f9401680 	ldr	x0, [x20, #40]
  403658:	94002217 	bl	40beb4 <me1_thread_exit>
  40365c:	17ffff21 	b	4032e0 <host_shim_hit+0x2d0>
  403660:	32180320 	orr	w0, w25, #0x100
  403664:	1200033c 	and	w28, w25, #0x1
  403668:	12003c03 	and	w3, w0, #0xffff
  40366c:	2a0003f9 	mov	w25, w0
  403670:	17fffef7 	b	40324c <host_shim_hit+0x23c>
  403674:	91000403 	add	x3, x0, #0x1
  403678:	cb1c0061 	sub	x1, x3, x28
  40367c:	eb01005f 	cmp	x2, x1
  403680:	54002169 	b.ls	403aac <host_shim_hit+0xa9c>  // b.plast
  403684:	f9009a9f 	str	xzr, [x20, #304]
  403688:	d280001b 	mov	x27, #0x0                   	// #0
  40368c:	35000056 	cbnz	w22, 403694 <host_shim_hit+0x684>
  403690:	d280001b 	mov	x27, #0x0                   	// #0
  403694:	12a40000 	mov	w0, #0xdfffffff            	// #-536870913
  403698:	eb00039f 	cmp	x28, x0
  40369c:	fa5c9360 	ccmp	x27, x28, #0x0, ls	// ls = plast
  4036a0:	54ffe461 	b.ne	40332c <host_shim_hit+0x31c>  // b.any
  4036a4:	f9400e82 	ldr	x2, [x20, #24]
  4036a8:	91000400 	add	x0, x0, #0x1
  4036ac:	cb1c0000 	sub	x0, x0, x28
  4036b0:	eb00005f 	cmp	x2, x0
  4036b4:	54ffe3c8 	b.hi	40332c <host_shim_hit+0x31c>  // b.pmore
  4036b8:	37380139 	tbnz	w25, #7, 4036dc <host_shim_hit+0x6cc>
  4036bc:	f9401281 	ldr	x1, [x20, #32]
  4036c0:	12a40000 	mov	w0, #0xdfffffff            	// #-536870913
  4036c4:	eb00003f 	cmp	x1, x0
  4036c8:	54000168 	b.hi	4036f4 <host_shim_hit+0x6e4>  // b.pmore
  4036cc:	91000400 	add	x0, x0, #0x1
  4036d0:	cb010000 	sub	x0, x0, x1
  4036d4:	eb02001f 	cmp	x0, x2
  4036d8:	540000e3 	b.cc	4036f4 <host_shim_hit+0x6e4>  // b.lo, b.ul, b.last
  4036dc:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  4036e0:	f945ac00 	ldr	x0, [x0, #2904]
  4036e4:	88dffc00 	ldar	w0, [x0]
  4036e8:	f100005f 	cmp	x2, #0x0
  4036ec:	7a401804 	ccmp	w0, #0x0, #0x4, ne	// ne = any
  4036f0:	54002261 	b.ne	403b3c <host_shim_hit+0xb2c>  // b.any
  4036f4:	f9409a9b 	ldr	x27, [x20, #304]
  4036f8:	17ffff0d 	b	40332c <host_shim_hit+0x31c>
  4036fc:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403700:	aa1303e0 	mov	x0, x19
  403704:	9112a021 	add	x1, x1, #0x4a8
  403708:	94011986 	bl	449d20 <strstr>
  40370c:	b5ffd720 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  403710:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403714:	aa1303e0 	mov	x0, x19
  403718:	9112c021 	add	x1, x1, #0x4b0
  40371c:	94011981 	bl	449d20 <strstr>
  403720:	b5ffd680 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  403724:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403728:	aa1303e0 	mov	x0, x19
  40372c:	9112e021 	add	x1, x1, #0x4b8
  403730:	9401197c 	bl	449d20 <strstr>
  403734:	b5ffd5e0 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  403738:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  40373c:	aa1303e0 	mov	x0, x19
  403740:	91130021 	add	x1, x1, #0x4c0
  403744:	94011977 	bl	449d20 <strstr>
  403748:	b5ffd540 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  40374c:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403750:	aa1303e0 	mov	x0, x19
  403754:	91132021 	add	x1, x1, #0x4c8
  403758:	94011972 	bl	449d20 <strstr>
  40375c:	b5ffd4a0 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  403760:	aa1303e0 	mov	x0, x19
  403764:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403768:	91134021 	add	x1, x1, #0x4d0
  40376c:	9401196d 	bl	449d20 <strstr>
  403770:	aa00037b 	orr	x27, x27, x0
  403774:	b5ffd3fb 	cbnz	x27, 4031f0 <host_shim_hit+0x1e0>
  403778:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  40377c:	aa1303e0 	mov	x0, x19
  403780:	91124021 	add	x1, x1, #0x490
  403784:	94011967 	bl	449d20 <strstr>
  403788:	b5ffd340 	cbnz	x0, 4031f0 <host_shim_hit+0x1e0>
  40378c:	17fffe9a 	b	4031f4 <host_shim_hit+0x1e4>
  403790:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403794:	aa1303e0 	mov	x0, x19
  403798:	91124021 	add	x1, x1, #0x490
  40379c:	94011961 	bl	449d20 <strstr>
  4037a0:	b5ffd1c0 	cbnz	x0, 4031d8 <host_shim_hit+0x1c8>
  4037a4:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  4037a8:	aa1303e0 	mov	x0, x19
  4037ac:	91126021 	add	x1, x1, #0x498
  4037b0:	9401195c 	bl	449d20 <strstr>
  4037b4:	b5ffd120 	cbnz	x0, 4031d8 <host_shim_hit+0x1c8>
  4037b8:	17fffe89 	b	4031dc <host_shim_hit+0x1cc>
  4037bc:	912f42e1 	add	x1, x23, #0xbd0
  4037c0:	52800020 	mov	w0, #0x1                   	// #1
  4037c4:	91009021 	add	x1, x1, #0x24
  4037c8:	9400bd7e 	bl	432dc0 <__aarch64_ldadd4_relax>
  4037cc:	11000416 	add	w22, w0, #0x1
  4037d0:	710102df 	cmp	w22, #0x40
  4037d4:	54000069 	b.ls	4037e0 <host_shim_hit+0x7d0>  // b.plast
  4037d8:	f2402edf 	tst	x22, #0xfff
  4037dc:	54ffdfe1 	b.ne	4033d8 <host_shim_hit+0x3c8>  // b.any
  4037e0:	f9401e9b 	ldr	x27, [x20, #56]
  4037e4:	d2bc0000 	mov	x0, #0xe0000000            	// #3758096384
  4037e8:	d280001c 	mov	x28, #0x0                   	// #0
  4037ec:	91002361 	add	x1, x27, #0x8
  4037f0:	eb00003f 	cmp	x1, x0
  4037f4:	54000068 	b.hi	403800 <host_shim_hit+0x7f0>  // b.pmore
  4037f8:	f9400300 	ldr	x0, [x24]
  4037fc:	f87b681c 	ldr	x28, [x0, x27]
  403800:	94002034 	bl	40b8d0 <me1_current_slot>
  403804:	f9401681 	ldr	x1, [x20, #40]
  403808:	f90003e1 	str	x1, [sp]
  40380c:	2a0003e5 	mov	w5, w0
  403810:	aa1c03e7 	mov	x7, x28
  403814:	f9409a81 	ldr	x1, [x20, #304]
  403818:	f90007e1 	str	x1, [sp, #8]
  40381c:	aa1b03e6 	mov	x6, x27
  403820:	2a1603e2 	mov	w2, w22
  403824:	aa1503e4 	mov	x4, x21
  403828:	aa1303e3 	mov	x3, x19
  40382c:	52800040 	mov	w0, #0x2                   	// #2
  403830:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403834:	91182021 	add	x1, x1, #0x608
  403838:	94012a6a 	bl	44e1e0 <___printf_chk>
  40383c:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  403840:	f9456000 	ldr	x0, [x0, #2752]
  403844:	f9400000 	ldr	x0, [x0]
  403848:	9400d3ba 	bl	438730 <_IO_fflush>
  40384c:	362fdc99 	tbz	w25, #5, 4033dc <host_shim_hit+0x3cc>
  403850:	912f42e1 	add	x1, x23, #0xbd0
  403854:	52800020 	mov	w0, #0x1                   	// #1
  403858:	9100a021 	add	x1, x1, #0x28
  40385c:	9400bd59 	bl	432dc0 <__aarch64_ldadd4_relax>
  403860:	11000416 	add	w22, w0, #0x1
  403864:	710102df 	cmp	w22, #0x40
  403868:	54000069 	b.ls	403874 <host_shim_hit+0x864>  // b.plast
  40386c:	f2402edf 	tst	x22, #0xfff
  403870:	54ffdb61 	b.ne	4033dc <host_shim_hit+0x3cc>  // b.any
  403874:	94002017 	bl	40b8d0 <me1_current_slot>
  403878:	2a0003e3 	mov	w3, w0
  40387c:	f9409a85 	ldr	x5, [x20, #304]
  403880:	2a1603e2 	mov	w2, w22
  403884:	aa1303e4 	mov	x4, x19
  403888:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  40388c:	52800040 	mov	w0, #0x2                   	// #2
  403890:	9119e021 	add	x1, x1, #0x678
  403894:	94012a53 	bl	44e1e0 <___printf_chk>
  403898:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  40389c:	f9456000 	ldr	x0, [x0, #2752]
  4038a0:	f9400000 	ldr	x0, [x0]
  4038a4:	9400d3a3 	bl	438730 <_IO_fflush>
  4038a8:	17fffecd 	b	4033dc <host_shim_hit+0x3cc>
  4038ac:	b5ffd6bb 	cbnz	x27, 403380 <host_shim_hit+0x370>
  4038b0:	a9420281 	ldp	x1, x0, [x20, #32]
  4038b4:	9004ee62 	adrp	x2, a1cf000 <tunable_list+0xa90>
  4038b8:	f945ac42 	ldr	x2, [x2, #2904]
  4038bc:	88dffc42 	ldar	w2, [x2]
  4038c0:	f100003f 	cmp	x1, #0x0
  4038c4:	7a401844 	ccmp	w2, #0x0, #0x4, ne	// ne = any
  4038c8:	54ffd5c0 	b.eq	403380 <host_shim_hit+0x370>  // b.none
  4038cc:	12a40002 	mov	w2, #0xdfffffff            	// #-536870913
  4038d0:	eb02001f 	cmp	x0, x2
  4038d4:	54000a08 	b.hi	403a14 <host_shim_hit+0xa04>  // b.pmore
  4038d8:	91000443 	add	x3, x2, #0x1
  4038dc:	cb000063 	sub	x3, x3, x0
  4038e0:	eb03003f 	cmp	x1, x3
  4038e4:	54001588 	b.hi	403b94 <host_shim_hit+0xb84>  // b.pmore
  4038e8:	8b010001 	add	x1, x0, x1
  4038ec:	d2a80002 	mov	x2, #0x40000000            	// #1073741824
  4038f0:	eb02003f 	cmp	x1, x2
  4038f4:	54000909 	b.ls	403a14 <host_shim_hit+0xa04>  // b.plast
  4038f8:	d2a80002 	mov	x2, #0x40000000            	// #1073741824
  4038fc:	eb02001f 	cmp	x0, x2
  403900:	9a822000 	csel	x0, x0, x2, cs	// cs = hs, nlast
  403904:	cb000021 	sub	x1, x1, x0
  403908:	940022fa 	bl	40c4f0 <lift_vc_invalidate_memory>
  40390c:	17fffe9d 	b	403380 <host_shim_hit+0x370>
  403910:	9004ef42 	adrp	x2, a1eb000 <nc_nid.1+0x73e0>
  403914:	91308042 	add	x2, x2, #0xc20
  403918:	d004eee1 	adrp	x1, a1e1000 <recomp_indirect_cache+0xf5f0>
  40391c:	91308021 	add	x1, x1, #0xc20
  403920:	9004ef00 	adrp	x0, a1e3000 <nc_flags.0+0x13e0>
  403924:	91308000 	add	x0, x0, #0xc20
  403928:	f8767853 	ldr	x19, [x2, x22, lsl #3]
  40392c:	78767839 	ldrh	w25, [x1, x22, lsl #1]
  403930:	f8767800 	ldr	x0, [x0, x22, lsl #3]
  403934:	aa1303fb 	mov	x27, x19
  403938:	1200033c 	and	w28, w25, #0x1
  40393c:	f90017e0 	str	x0, [sp, #40]
  403940:	17fffe51 	b	403284 <host_shim_hit+0x274>
  403944:	9004ee7b 	adrp	x27, a1cf000 <tunable_list+0xa90>
  403948:	f9456b7b 	ldr	x27, [x27, #2768]
  40394c:	9004ee78 	adrp	x24, a1cf000 <tunable_list+0xa90>
  403950:	f9456318 	ldr	x24, [x24, #2752]
  403954:	aa1a03e4 	mov	x4, x26
  403958:	f9400360 	ldr	x0, [x27]
  40395c:	aa1503e3 	mov	x3, x21
  403960:	52800041 	mov	w1, #0x2                   	// #2
  403964:	9004e062 	adrp	x2, a00f000 <me1_identity_table+0xe7b8>
  403968:	91154042 	add	x2, x2, #0x550
  40396c:	940129d5 	bl	44e0c0 <___fprintf_chk>
  403970:	f9400300 	ldr	x0, [x24]
  403974:	9400d36f 	bl	438730 <_IO_fflush>
  403978:	9004e060 	adrp	x0, a00f000 <me1_identity_table+0xe7b8>
  40397c:	91160000 	add	x0, x0, #0x580
  403980:	97fffd7c 	bl	402f70 <lift_placeholder_hit>
  403984:	f9009a9f 	str	xzr, [x20, #304]
  403988:	17fffeb0 	b	403448 <host_shim_hit+0x438>
  40398c:	d280001b 	mov	x27, #0x0                   	// #0
  403990:	17fffe6c 	b	403340 <host_shim_hit+0x330>
  403994:	aa1b03e2 	mov	x2, x27
  403998:	aa1403e1 	mov	x1, x20
  40399c:	aa1303e0 	mov	x0, x19
  4039a0:	940002d0 	bl	4044e0 <lift_equeue_dispatch>
  4039a4:	35ffe300 	cbnz	w0, 403604 <host_shim_hit+0x5f4>
  4039a8:	9104c282 	add	x2, x20, #0x130
  4039ac:	aa1403e1 	mov	x1, x20
  4039b0:	aa1303e0 	mov	x0, x19
  4039b4:	9400bc7b 	bl	432ba0 <__wrap_hle_dispatch_frame>
  4039b8:	aa0003fb 	mov	x27, x0
  4039bc:	17ffff13 	b	403608 <host_shim_hit+0x5f8>
  4039c0:	f100037f 	cmp	x27, #0x0
  4039c4:	54ffcc8d 	b.le	403354 <host_shim_hit+0x344>
  4039c8:	f9400a80 	ldr	x0, [x20, #16]
  4039cc:	eb00037f 	cmp	x27, x0
  4039d0:	54ffcd88 	b.hi	403380 <host_shim_hit+0x370>  // b.pmore
  4039d4:	f9400e80 	ldr	x0, [x20, #24]
  4039d8:	9004ee61 	adrp	x1, a1cf000 <tunable_list+0xa90>
  4039dc:	f945ac21 	ldr	x1, [x1, #2904]
  4039e0:	88dffc21 	ldar	w1, [x1]
  4039e4:	34ffcce1 	cbz	w1, 403380 <host_shim_hit+0x370>
  4039e8:	12a40001 	mov	w1, #0xdfffffff            	// #-536870913
  4039ec:	eb01001f 	cmp	x0, x1
  4039f0:	54000128 	b.hi	403a14 <host_shim_hit+0xa04>  // b.pmore
  4039f4:	91000422 	add	x2, x1, #0x1
  4039f8:	cb000042 	sub	x2, x2, x0
  4039fc:	eb02037f 	cmp	x27, x2
  403a00:	54000ce8 	b.hi	403b9c <host_shim_hit+0xb8c>  // b.pmore
  403a04:	8b000361 	add	x1, x27, x0
  403a08:	d2a80002 	mov	x2, #0x40000000            	// #1073741824
  403a0c:	eb02003f 	cmp	x1, x2
  403a10:	54fff748 	b.hi	4038f8 <host_shim_hit+0x8e8>  // b.pmore
  403a14:	9004ee61 	adrp	x1, a1cf000 <tunable_list+0xa90>
  403a18:	f9469021 	ldr	x1, [x1, #3360]
  403a1c:	d2800020 	mov	x0, #0x1                   	// #1
  403a20:	9400bd0c 	bl	432e50 <__aarch64_ldadd8_relax>
  403a24:	17fffe57 	b	403380 <host_shim_hit+0x370>
  403a28:	b9402a80 	ldr	w0, [x20, #40]
  403a2c:	9400214d 	bl	40bf60 <me1_sema_delete>
  403a30:	350006c0 	cbnz	w0, 403b08 <host_shim_hit+0xaf8>
  403a34:	f9009a9f 	str	xzr, [x20, #304]
  403a38:	35ffdef6 	cbnz	w22, 403614 <host_shim_hit+0x604>
  403a3c:	f004e001 	adrp	x1, a006000 <me1_identity_table+0x57b8>
  403a40:	aa1303e0 	mov	x0, x19
  403a44:	9128c021 	add	x1, x1, #0xa30
  403a48:	9401165e 	bl	4493c0 <strcmp>
  403a4c:	35fffa00 	cbnz	w0, 40398c <host_shim_hit+0x97c>
  403a50:	aa1303e0 	mov	x0, x19
  403a54:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403a58:	d280001b 	mov	x27, #0x0                   	// #0
  403a5c:	91176021 	add	x1, x1, #0x5d8
  403a60:	94011658 	bl	4493c0 <strcmp>
  403a64:	35ffc820 	cbnz	w0, 403368 <host_shim_hit+0x358>
  403a68:	17ffff92 	b	4038b0 <host_shim_hit+0x8a0>
  403a6c:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  403a70:	f9456800 	ldr	x0, [x0, #2768]
  403a74:	aa1303e3 	mov	x3, x19
  403a78:	9004e062 	adrp	x2, a00f000 <me1_identity_table+0xe7b8>
  403a7c:	52800041 	mov	w1, #0x2                   	// #2
  403a80:	9116e042 	add	x2, x2, #0x5b8
  403a84:	f9400000 	ldr	x0, [x0]
  403a88:	9401298e 	bl	44e0c0 <___fprintf_chk>
  403a8c:	92800000 	mov	x0, #0xffffffffffffffff    	// #-1
  403a90:	f9009a80 	str	x0, [x20, #304]
  403a94:	17fffe6d 	b	403448 <host_shim_hit+0x438>
  403a98:	f9409a82 	ldr	x2, [x20, #304]
  403a9c:	aa1403e1 	mov	x1, x20
  403aa0:	aa1303e0 	mov	x0, x19
  403aa4:	94000c30 	bl	406b64 <lift_heap_observe>
  403aa8:	17fffe3f 	b	4033a4 <host_shim_hit+0x394>
  403aac:	f9401281 	ldr	x1, [x20, #32]
  403ab0:	373805f9 	tbnz	w25, #7, 403b6c <host_shim_hit+0xb5c>
  403ab4:	eb00003f 	cmp	x1, x0
  403ab8:	540001a8 	b.hi	403aec <host_shim_hit+0xadc>  // b.pmore
  403abc:	cb010063 	sub	x3, x3, x1
  403ac0:	eb03005f 	cmp	x2, x3
  403ac4:	54000148 	b.hi	403aec <host_shim_hit+0xadc>  // b.pmore
  403ac8:	f9400300 	ldr	x0, [x24]
  403acc:	8b010001 	add	x1, x0, x1
  403ad0:	8b1c0000 	add	x0, x0, x28
  403ad4:	97fff1f7 	bl	4002b0 <.plt+0x40>
  403ad8:	f9009a9c 	str	x28, [x20, #304]
  403adc:	35000556 	cbnz	w22, 403b84 <host_shim_hit+0xb74>
  403ae0:	aa1c03fb 	mov	x27, x28
  403ae4:	f940169c 	ldr	x28, [x20, #40]
  403ae8:	17fffeeb 	b	403694 <host_shim_hit+0x684>
  403aec:	f9009a9f 	str	xzr, [x20, #304]
  403af0:	35ffdd16 	cbnz	w22, 403690 <host_shim_hit+0x680>
  403af4:	b5fffa5c 	cbnz	x28, 403a3c <host_shim_hit+0xa2c>
  403af8:	17fffef2 	b	4036c0 <host_shim_hit+0x6b0>
  403afc:	94001e2a 	bl	40b3a4 <me1_yield>
  403b00:	d503201f 	nop
  403b04:	17fffe2f 	b	4033c0 <host_shim_hit+0x3b0>
  403b08:	d280007b 	mov	x27, #0x3                   	// #3
  403b0c:	f2b0005b 	movk	x27, #0x8002, lsl #16
  403b10:	f9009a9b 	str	x27, [x20, #304]
  403b14:	34000096 	cbz	w22, 403b24 <host_shim_hit+0xb14>
  403b18:	9400251e 	bl	40cf90 <lift_vc_bridge_submit_failed>
  403b1c:	f9409a9b 	ldr	x27, [x20, #304]
  403b20:	17fffe03 	b	40332c <host_shim_hit+0x31c>
  403b24:	f004e001 	adrp	x1, a006000 <me1_identity_table+0x57b8>
  403b28:	aa1303e0 	mov	x0, x19
  403b2c:	9128c021 	add	x1, x1, #0xa30
  403b30:	94011624 	bl	4493c0 <strcmp>
  403b34:	34fff4a0 	cbz	w0, 4039c8 <host_shim_hit+0x9b8>
  403b38:	17fffe02 	b	403340 <host_shim_hit+0x330>
  403b3c:	8b020381 	add	x1, x28, x2
  403b40:	d2a80000 	mov	x0, #0x40000000            	// #1073741824
  403b44:	eb00003f 	cmp	x1, x0
  403b48:	54000369 	b.ls	403bb4 <host_shim_hit+0xba4>  // b.plast
  403b4c:	eb00039f 	cmp	x28, x0
  403b50:	9a802380 	csel	x0, x28, x0, cs	// cs = hs, nlast
  403b54:	cb000021 	sub	x1, x1, x0
  403b58:	94002266 	bl	40c4f0 <lift_vc_invalidate_memory>
  403b5c:	f9409a9b 	ldr	x27, [x20, #304]
  403b60:	17fffdf3 	b	40332c <host_shim_hit+0x31c>
  403b64:	aa1903f3 	mov	x19, x25
  403b68:	17fffd77 	b	403144 <host_shim_hit+0x134>
  403b6c:	f9400300 	ldr	x0, [x24]
  403b70:	12001c21 	and	w1, w1, #0xff
  403b74:	8b1c0000 	add	x0, x0, x28
  403b78:	97fff1c2 	bl	400280 <.plt+0x10>
  403b7c:	f9009a9c 	str	x28, [x20, #304]
  403b80:	34fffb16 	cbz	w22, 403ae0 <host_shim_hit+0xad0>
  403b84:	b500011c 	cbnz	x28, 403ba4 <host_shim_hit+0xb94>
  403b88:	f940169c 	ldr	x28, [x20, #40]
  403b8c:	d280001b 	mov	x27, #0x0                   	// #0
  403b90:	17fffec1 	b	403694 <host_shim_hit+0x684>
  403b94:	91000441 	add	x1, x2, #0x1
  403b98:	17ffff58 	b	4038f8 <host_shim_hit+0x8e8>
  403b9c:	91000421 	add	x1, x1, #0x1
  403ba0:	17ffff56 	b	4038f8 <host_shim_hit+0x8e8>
  403ba4:	940024fb 	bl	40cf90 <lift_vc_bridge_submit_failed>
  403ba8:	f940169c 	ldr	x28, [x20, #40]
  403bac:	f9409a9b 	ldr	x27, [x20, #304]
  403bb0:	17fffeb9 	b	403694 <host_shim_hit+0x684>
  403bb4:	9004ee61 	adrp	x1, a1cf000 <tunable_list+0xa90>
  403bb8:	f9469021 	ldr	x1, [x1, #3360]
  403bbc:	d2800020 	mov	x0, #0x1                   	// #1
  403bc0:	9400bca4 	bl	432e50 <__aarch64_ldadd8_relax>
  403bc4:	f9409a9b 	ldr	x27, [x20, #304]
  403bc8:	17fffdd9 	b	40332c <host_shim_hit+0x31c>
  403bcc:	940129b9 	bl	44e2b0 <__stack_chk_fail>
  403bd0:	aa1303e3 	mov	x3, x19
  403bd4:	2a1603e2 	mov	w2, w22
  403bd8:	9004e061 	adrp	x1, a00f000 <me1_identity_table+0xe7b8>
  403bdc:	52800040 	mov	w0, #0x2                   	// #2
  403be0:	91164021 	add	x1, x1, #0x590
  403be4:	9401297f 	bl	44e1e0 <___printf_chk>
  403be8:	9004ee60 	adrp	x0, a1cf000 <tunable_list+0xa90>
  403bec:	f9456000 	ldr	x0, [x0, #2752]
  403bf0:	f9400000 	ldr	x0, [x0]
  403bf4:	9400d2cf 	bl	438730 <_IO_fflush>
  403bf8:	52800520 	mov	w0, #0x29                  	// #41
  403bfc:	94012185 	bl	44c210 <_exit>

Disassembly of section .fini:
