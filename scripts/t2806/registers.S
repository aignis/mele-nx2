.text
.global test_enter_trampoline
test_enter_trampoline:
 sub sp,sp,#288
 stp x19,x20,[sp]
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 stp q8,q9,[sp,#96]
 stp q10,q11,[sp,#128]
 stp q12,q13,[sp,#160]
 stp q14,q15,[sp,#192]
 str x5,[sp,#224]
 str x6,[sp,#232]
 stp x2,x3,[sp,#256]
 str x4,[sp,#272]
 mov x28,x0
 mov x25,x0
 mov x27,#0x777
 mov x24,x2
 mov x23,x3
 mov x22,x4
 mov x26,#0x100
 mov x20,#20
 mov x21,#21
 mov x29,#29
 mov x8,#8
 mov x9,#9
 mov x10,#10
 mov x11,#11
 mov x12,#12
 mov x13,#13
 mov x14,#14
 mov x15,#15
 movi v0.16b,#1
 movi v1.16b,#2
 movi v2.16b,#3
 movi v3.16b,#4
 movi v4.16b,#5
 movi v5.16b,#6
 movi v6.16b,#7
 movi v7.16b,#8
 movi v8.16b,#9
 movi v9.16b,#10
 movi v10.16b,#11
 movi v11.16b,#12
 movi v12.16b,#13
 movi v13.16b,#14
 movi v14.16b,#15
 movi v15.16b,#16
 movi v16.16b,#17
 movi v17.16b,#18
 movi v18.16b,#19
 movi v19.16b,#20
 movi v20.16b,#21
 movi v21.16b,#22
 movi v22.16b,#23
 movi v23.16b,#24
 movi v24.16b,#25
 movi v25.16b,#26
 movi v26.16b,#27
 movi v27.16b,#28
 movi v28.16b,#29
 movi v29.16b,#30
 movi v30.16b,#31
 movi v31.16b,#32
 mov x0,#42
 msr nzcv,x5
 mov x16,x5
 bl _recomp_call_shim
 str x19,[sp,#240]
 mrs x16,nzcv
 ldr x17,[sp,#224]
 cmp x16,x17
 b.ne .Lbad1
 cmp x26,#0x108
 b.ne .Lbad2
 mov x16,sp
 tst x16,#15
 b.ne .Lbad3
 cmp x8,#8
 b.ne .Lbad4
 cmp x9,#9
 b.ne .Lbad5
 cmp x10,#10
 b.ne .Lbad6
 cmp x11,#11
 b.ne .Lbad7
 cmp x12,#12
 b.ne .Lbad8
 cmp x13,#13
 b.ne .Lbad9
 cmp x14,#14
 b.ne .Lbad10
 cmp x15,#15
 b.ne .Lbad11
 ldr x16,[sp,#256]
 cmp x24,x16
 b.ne .Lbad12
 ldr x16,[sp,#264]
 cmp x23,x16
 b.ne .Lbad13
 ldr x16,[sp,#272]
 cmp x22,x16
 b.ne .Lbad14
 cmp x20,#20
 b.ne .Lbad15
 cmp x21,#21
 b.ne .Lbad16
 cmp x29,#29
 b.ne .Lbad17
 cmp x27,#0x777
 b.ne .Lbad18
 cmp x25,x28
 b.ne .Lbad19
 umov x16,v0.d[0]
 ldr x17,[sp,#232]
 cmp x16,x17
 b.ne .Lbad20
 ldr x16,[sp,#232]
 ldr x17,=0x0101010101010101
 cmp x16,x17
 cset x17,eq
 neg x17,x17
 and x17,x17,#0x0101010101010101
 umov x16,v0.d[1]
 cmp x16,x17
 b.ne .Lbad21
 umov x16,v1.d[0]
 ldr x17,=144680345676153346
 cmp x16,x17
 b.ne .Lbad22
 umov x16,v1.d[1]
 ldr x17,=144680345676153346
 cmp x16,x17
 b.ne .Lbad23
 umov x16,v2.d[0]
 ldr x17,=217020518514230019
 cmp x16,x17
 b.ne .Lbad24
 umov x16,v2.d[1]
 ldr x17,=217020518514230019
 cmp x16,x17
 b.ne .Lbad25
 umov x16,v3.d[0]
 ldr x17,=289360691352306692
 cmp x16,x17
 b.ne .Lbad26
 umov x16,v3.d[1]
 ldr x17,=289360691352306692
 cmp x16,x17
 b.ne .Lbad27
 umov x16,v4.d[0]
 ldr x17,=361700864190383365
 cmp x16,x17
 b.ne .Lbad28
 umov x16,v4.d[1]
 ldr x17,=361700864190383365
 cmp x16,x17
 b.ne .Lbad29
 umov x16,v5.d[0]
 ldr x17,=434041037028460038
 cmp x16,x17
 b.ne .Lbad30
 umov x16,v5.d[1]
 ldr x17,=434041037028460038
 cmp x16,x17
 b.ne .Lbad31
 umov x16,v6.d[0]
 ldr x17,=506381209866536711
 cmp x16,x17
 b.ne .Lbad32
 umov x16,v6.d[1]
 ldr x17,=506381209866536711
 cmp x16,x17
 b.ne .Lbad33
 umov x16,v7.d[0]
 ldr x17,=578721382704613384
 cmp x16,x17
 b.ne .Lbad34
 umov x16,v7.d[1]
 ldr x17,=578721382704613384
 cmp x16,x17
 b.ne .Lbad35
 umov x16,v8.d[0]
 ldr x17,=651061555542690057
 cmp x16,x17
 b.ne .Lbad36
 umov x16,v8.d[1]
 ldr x17,=651061555542690057
 cmp x16,x17
 b.ne .Lbad37
 umov x16,v9.d[0]
 ldr x17,=723401728380766730
 cmp x16,x17
 b.ne .Lbad38
 umov x16,v9.d[1]
 ldr x17,=723401728380766730
 cmp x16,x17
 b.ne .Lbad39
 umov x16,v10.d[0]
 ldr x17,=795741901218843403
 cmp x16,x17
 b.ne .Lbad40
 umov x16,v10.d[1]
 ldr x17,=795741901218843403
 cmp x16,x17
 b.ne .Lbad41
 umov x16,v11.d[0]
 ldr x17,=868082074056920076
 cmp x16,x17
 b.ne .Lbad42
 umov x16,v11.d[1]
 ldr x17,=868082074056920076
 cmp x16,x17
 b.ne .Lbad43
 umov x16,v12.d[0]
 ldr x17,=940422246894996749
 cmp x16,x17
 b.ne .Lbad44
 umov x16,v12.d[1]
 ldr x17,=940422246894996749
 cmp x16,x17
 b.ne .Lbad45
 umov x16,v13.d[0]
 ldr x17,=1012762419733073422
 cmp x16,x17
 b.ne .Lbad46
 umov x16,v13.d[1]
 ldr x17,=1012762419733073422
 cmp x16,x17
 b.ne .Lbad47
 umov x16,v14.d[0]
 ldr x17,=1085102592571150095
 cmp x16,x17
 b.ne .Lbad48
 umov x16,v14.d[1]
 ldr x17,=1085102592571150095
 cmp x16,x17
 b.ne .Lbad49
 umov x16,v15.d[0]
 ldr x17,=1157442765409226768
 cmp x16,x17
 b.ne .Lbad50
 umov x16,v15.d[1]
 ldr x17,=1157442765409226768
 cmp x16,x17
 b.ne .Lbad51
 umov x16,v16.d[0]
 ldr x17,=1229782938247303441
 cmp x16,x17
 b.ne .Lbad52
 umov x16,v16.d[1]
 ldr x17,=1229782938247303441
 cmp x16,x17
 b.ne .Lbad53
 umov x16,v17.d[0]
 ldr x17,=1302123111085380114
 cmp x16,x17
 b.ne .Lbad54
 umov x16,v17.d[1]
 ldr x17,=1302123111085380114
 cmp x16,x17
 b.ne .Lbad55
 umov x16,v18.d[0]
 ldr x17,=1374463283923456787
 cmp x16,x17
 b.ne .Lbad56
 umov x16,v18.d[1]
 ldr x17,=1374463283923456787
 cmp x16,x17
 b.ne .Lbad57
 umov x16,v19.d[0]
 ldr x17,=1446803456761533460
 cmp x16,x17
 b.ne .Lbad58
 umov x16,v19.d[1]
 ldr x17,=1446803456761533460
 cmp x16,x17
 b.ne .Lbad59
 umov x16,v20.d[0]
 ldr x17,=1519143629599610133
 cmp x16,x17
 b.ne .Lbad60
 umov x16,v20.d[1]
 ldr x17,=1519143629599610133
 cmp x16,x17
 b.ne .Lbad61
 umov x16,v21.d[0]
 ldr x17,=1591483802437686806
 cmp x16,x17
 b.ne .Lbad62
 umov x16,v21.d[1]
 ldr x17,=1591483802437686806
 cmp x16,x17
 b.ne .Lbad63
 umov x16,v22.d[0]
 ldr x17,=1663823975275763479
 cmp x16,x17
 b.ne .Lbad64
 umov x16,v22.d[1]
 ldr x17,=1663823975275763479
 cmp x16,x17
 b.ne .Lbad65
 umov x16,v23.d[0]
 ldr x17,=1736164148113840152
 cmp x16,x17
 b.ne .Lbad66
 umov x16,v23.d[1]
 ldr x17,=1736164148113840152
 cmp x16,x17
 b.ne .Lbad67
 umov x16,v24.d[0]
 ldr x17,=1808504320951916825
 cmp x16,x17
 b.ne .Lbad68
 umov x16,v24.d[1]
 ldr x17,=1808504320951916825
 cmp x16,x17
 b.ne .Lbad69
 umov x16,v25.d[0]
 ldr x17,=1880844493789993498
 cmp x16,x17
 b.ne .Lbad70
 umov x16,v25.d[1]
 ldr x17,=1880844493789993498
 cmp x16,x17
 b.ne .Lbad71
 umov x16,v26.d[0]
 ldr x17,=1953184666628070171
 cmp x16,x17
 b.ne .Lbad72
 umov x16,v26.d[1]
 ldr x17,=1953184666628070171
 cmp x16,x17
 b.ne .Lbad73
 umov x16,v27.d[0]
 ldr x17,=2025524839466146844
 cmp x16,x17
 b.ne .Lbad74
 umov x16,v27.d[1]
 ldr x17,=2025524839466146844
 cmp x16,x17
 b.ne .Lbad75
 umov x16,v28.d[0]
 ldr x17,=2097865012304223517
 cmp x16,x17
 b.ne .Lbad76
 umov x16,v28.d[1]
 ldr x17,=2097865012304223517
 cmp x16,x17
 b.ne .Lbad77
 umov x16,v29.d[0]
 ldr x17,=2170205185142300190
 cmp x16,x17
 b.ne .Lbad78
 umov x16,v29.d[1]
 ldr x17,=2170205185142300190
 cmp x16,x17
 b.ne .Lbad79
 umov x16,v30.d[0]
 ldr x17,=2242545357980376863
 cmp x16,x17
 b.ne .Lbad80
 umov x16,v30.d[1]
 ldr x17,=2242545357980376863
 cmp x16,x17
 b.ne .Lbad81
 umov x16,v31.d[0]
 ldr x17,=2314885530818453536
 cmp x16,x17
 b.ne .Lbad82
 umov x16,v31.d[1]
 ldr x17,=2314885530818453536
 cmp x16,x17
 b.ne .Lbad83
 b .Lgood
.Lbad:
 brk #6
.Lgood:
 ldr x0,[sp,#240]
 ldp q8,q9,[sp,#96]
 ldp q10,q11,[sp,#128]
 ldp q12,q13,[sp,#160]
 ldp q14,q15,[sp,#192]
 ldp x19,x20,[sp]
 ldp x21,x22,[sp,#16]
 ldp x23,x24,[sp,#32]
 ldp x25,x26,[sp,#48]
 ldp x27,x28,[sp,#64]
 ldp x29,x30,[sp,#80]
 add sp,sp,#288
 ret
.section .note.GNU-stack,"",%progbits

.text
.Lbad1: mov x0,#1
 bl bank_fail
.Lbad2: mov x0,#2
 bl bank_fail
.Lbad3: mov x0,#3
 bl bank_fail
.Lbad4: mov x0,#4
 bl bank_fail
.Lbad5: mov x0,#5
 bl bank_fail
.Lbad6: mov x0,#6
 bl bank_fail
.Lbad7: mov x0,#7
 bl bank_fail
.Lbad8: mov x0,#8
 bl bank_fail
.Lbad9: mov x0,#9
 bl bank_fail
.Lbad10: mov x0,#10
 bl bank_fail
.Lbad11: mov x0,#11
 bl bank_fail
.Lbad12: mov x0,#12
 bl bank_fail
.Lbad13: mov x0,#13
 bl bank_fail
.Lbad14: mov x0,#14
 bl bank_fail
.Lbad15: mov x0,#15
 bl bank_fail
.Lbad16: mov x0,#16
 bl bank_fail
.Lbad17: mov x0,#17
 bl bank_fail
.Lbad18: mov x0,#18
 bl bank_fail
.Lbad19: mov x0,#19
 bl bank_fail
.Lbad20: mov x0,#20
 bl bank_fail
.Lbad21: mov x0,#21
 bl bank_fail
.Lbad22: mov x0,#22
 bl bank_fail
.Lbad23: mov x0,#23
 bl bank_fail
.Lbad24: mov x0,#24
 bl bank_fail
.Lbad25: mov x0,#25
 bl bank_fail
.Lbad26: mov x0,#26
 bl bank_fail
.Lbad27: mov x0,#27
 bl bank_fail
.Lbad28: mov x0,#28
 bl bank_fail
.Lbad29: mov x0,#29
 bl bank_fail
.Lbad30: mov x0,#30
 bl bank_fail
.Lbad31: mov x0,#31
 bl bank_fail
.Lbad32: mov x0,#32
 bl bank_fail
.Lbad33: mov x0,#33
 bl bank_fail
.Lbad34: mov x0,#34
 bl bank_fail
.Lbad35: mov x0,#35
 bl bank_fail
.Lbad36: mov x0,#36
 bl bank_fail
.Lbad37: mov x0,#37
 bl bank_fail
.Lbad38: mov x0,#38
 bl bank_fail
.Lbad39: mov x0,#39
 bl bank_fail
.Lbad40: mov x0,#40
 bl bank_fail
.Lbad41: mov x0,#41
 bl bank_fail
.Lbad42: mov x0,#42
 bl bank_fail
.Lbad43: mov x0,#43
 bl bank_fail
.Lbad44: mov x0,#44
 bl bank_fail
.Lbad45: mov x0,#45
 bl bank_fail
.Lbad46: mov x0,#46
 bl bank_fail
.Lbad47: mov x0,#47
 bl bank_fail
.Lbad48: mov x0,#48
 bl bank_fail
.Lbad49: mov x0,#49
 bl bank_fail
.Lbad50: mov x0,#50
 bl bank_fail
.Lbad51: mov x0,#51
 bl bank_fail
.Lbad52: mov x0,#52
 bl bank_fail
.Lbad53: mov x0,#53
 bl bank_fail
.Lbad54: mov x0,#54
 bl bank_fail
.Lbad55: mov x0,#55
 bl bank_fail
.Lbad56: mov x0,#56
 bl bank_fail
.Lbad57: mov x0,#57
 bl bank_fail
.Lbad58: mov x0,#58
 bl bank_fail
.Lbad59: mov x0,#59
 bl bank_fail
.Lbad60: mov x0,#60
 bl bank_fail
.Lbad61: mov x0,#61
 bl bank_fail
.Lbad62: mov x0,#62
 bl bank_fail
.Lbad63: mov x0,#63
 bl bank_fail
.Lbad64: mov x0,#64
 bl bank_fail
.Lbad65: mov x0,#65
 bl bank_fail
.Lbad66: mov x0,#66
 bl bank_fail
.Lbad67: mov x0,#67
 bl bank_fail
.Lbad68: mov x0,#68
 bl bank_fail
.Lbad69: mov x0,#69
 bl bank_fail
.Lbad70: mov x0,#70
 bl bank_fail
.Lbad71: mov x0,#71
 bl bank_fail
.Lbad72: mov x0,#72
 bl bank_fail
.Lbad73: mov x0,#73
 bl bank_fail
.Lbad74: mov x0,#74
 bl bank_fail
.Lbad75: mov x0,#75
 bl bank_fail
.Lbad76: mov x0,#76
 bl bank_fail
.Lbad77: mov x0,#77
 bl bank_fail
.Lbad78: mov x0,#78
 bl bank_fail
.Lbad79: mov x0,#79
 bl bank_fail
.Lbad80: mov x0,#80
 bl bank_fail
.Lbad81: mov x0,#81
 bl bank_fail
.Lbad82: mov x0,#82
 bl bank_fail
.Lbad83: mov x0,#83
 bl bank_fail
.text
.global test_enter_external
test_enter_external:
 sub sp,sp,#288
 stp x19,x20,[sp]
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 stp q8,q9,[sp,#96]
 stp q10,q11,[sp,#128]
 stp q12,q13,[sp,#160]
 stp q14,q15,[sp,#192]
 str x5,[sp,#224]
 str x6,[sp,#232]
 stp x2,x3,[sp,#256]
 str x4,[sp,#272]
 mov x28,x0
 mov x25,x0
 mov x27,#0x777
 mov x24,x2
 mov x23,x3
 mov x22,x4
 mov x26,#0x100
 mov x20,#20
 mov x21,#21
 mov x29,#29
 mov x8,#8
 mov x9,#9
 mov x10,#10
 mov x11,#11
 mov x12,#12
 mov x13,#13
 mov x14,#14
 mov x15,#15
 movi v0.16b,#1
 movi v1.16b,#2
 movi v2.16b,#3
 movi v3.16b,#4
 movi v4.16b,#5
 movi v5.16b,#6
 movi v6.16b,#7
 movi v7.16b,#8
 movi v8.16b,#9
 movi v9.16b,#10
 movi v10.16b,#11
 movi v11.16b,#12
 movi v12.16b,#13
 movi v13.16b,#14
 movi v14.16b,#15
 movi v15.16b,#16
 movi v16.16b,#17
 movi v17.16b,#18
 movi v18.16b,#19
 movi v19.16b,#20
 movi v20.16b,#21
 movi v21.16b,#22
 movi v22.16b,#23
 movi v23.16b,#24
 movi v24.16b,#25
 movi v25.16b,#26
 movi v26.16b,#27
 movi v27.16b,#28
 movi v28.16b,#29
 movi v29.16b,#30
 movi v30.16b,#31
 movi v31.16b,#32
 mov x0,#42
 msr nzcv,x5
 mov x16,x5
 bl _recomp_dispatch_external
 str x19,[sp,#240]
 mrs x16,nzcv
 ldr x17,[sp,#224]
 cmp x16,x17
 b.ne .LEbad1
 cmp x26,#0x108
 b.ne .LEbad2
 mov x16,sp
 tst x16,#15
 b.ne .LEbad3
 cmp x8,#8
 b.ne .LEbad4
 cmp x9,#9
 b.ne .LEbad5
 cmp x10,#10
 b.ne .LEbad6
 cmp x11,#11
 b.ne .LEbad7
 cmp x12,#12
 b.ne .LEbad8
 cmp x13,#13
 b.ne .LEbad9
 cmp x14,#14
 b.ne .LEbad10
 cmp x15,#15
 b.ne .LEbad11
 ldr x16,[sp,#256]
 cmp x24,x16
 b.ne .LEbad12
 ldr x16,[sp,#264]
 cmp x23,x16
 b.ne .LEbad13
 ldr x16,[sp,#272]
 cmp x22,x16
 b.ne .LEbad14
 cmp x20,#20
 b.ne .LEbad15
 cmp x21,#21
 b.ne .LEbad16
 cmp x29,#29
 b.ne .LEbad17
 cmp x27,#0x777
 b.ne .LEbad18
 cmp x25,x28
 b.ne .LEbad19
 umov x16,v0.d[0]
 ldr x17,[sp,#232]
 cmp x16,x17
 b.ne .LEbad20
 ldr x16,[sp,#232]
 ldr x17,=0x0101010101010101
 cmp x16,x17
 cset x17,eq
 neg x17,x17
 and x17,x17,#0x0101010101010101
 umov x16,v0.d[1]
 cmp x16,x17
 b.ne .LEbad21
 umov x16,v1.d[0]
 ldr x17,=144680345676153346
 cmp x16,x17
 b.ne .LEbad22
 umov x16,v1.d[1]
 ldr x17,=144680345676153346
 cmp x16,x17
 b.ne .LEbad23
 umov x16,v2.d[0]
 ldr x17,=217020518514230019
 cmp x16,x17
 b.ne .LEbad24
 umov x16,v2.d[1]
 ldr x17,=217020518514230019
 cmp x16,x17
 b.ne .LEbad25
 umov x16,v3.d[0]
 ldr x17,=289360691352306692
 cmp x16,x17
 b.ne .LEbad26
 umov x16,v3.d[1]
 ldr x17,=289360691352306692
 cmp x16,x17
 b.ne .LEbad27
 umov x16,v4.d[0]
 ldr x17,=361700864190383365
 cmp x16,x17
 b.ne .LEbad28
 umov x16,v4.d[1]
 ldr x17,=361700864190383365
 cmp x16,x17
 b.ne .LEbad29
 umov x16,v5.d[0]
 ldr x17,=434041037028460038
 cmp x16,x17
 b.ne .LEbad30
 umov x16,v5.d[1]
 ldr x17,=434041037028460038
 cmp x16,x17
 b.ne .LEbad31
 umov x16,v6.d[0]
 ldr x17,=506381209866536711
 cmp x16,x17
 b.ne .LEbad32
 umov x16,v6.d[1]
 ldr x17,=506381209866536711
 cmp x16,x17
 b.ne .LEbad33
 umov x16,v7.d[0]
 ldr x17,=578721382704613384
 cmp x16,x17
 b.ne .LEbad34
 umov x16,v7.d[1]
 ldr x17,=578721382704613384
 cmp x16,x17
 b.ne .LEbad35
 umov x16,v8.d[0]
 ldr x17,=651061555542690057
 cmp x16,x17
 b.ne .LEbad36
 umov x16,v8.d[1]
 ldr x17,=651061555542690057
 cmp x16,x17
 b.ne .LEbad37
 umov x16,v9.d[0]
 ldr x17,=723401728380766730
 cmp x16,x17
 b.ne .LEbad38
 umov x16,v9.d[1]
 ldr x17,=723401728380766730
 cmp x16,x17
 b.ne .LEbad39
 umov x16,v10.d[0]
 ldr x17,=795741901218843403
 cmp x16,x17
 b.ne .LEbad40
 umov x16,v10.d[1]
 ldr x17,=795741901218843403
 cmp x16,x17
 b.ne .LEbad41
 umov x16,v11.d[0]
 ldr x17,=868082074056920076
 cmp x16,x17
 b.ne .LEbad42
 umov x16,v11.d[1]
 ldr x17,=868082074056920076
 cmp x16,x17
 b.ne .LEbad43
 umov x16,v12.d[0]
 ldr x17,=940422246894996749
 cmp x16,x17
 b.ne .LEbad44
 umov x16,v12.d[1]
 ldr x17,=940422246894996749
 cmp x16,x17
 b.ne .LEbad45
 umov x16,v13.d[0]
 ldr x17,=1012762419733073422
 cmp x16,x17
 b.ne .LEbad46
 umov x16,v13.d[1]
 ldr x17,=1012762419733073422
 cmp x16,x17
 b.ne .LEbad47
 umov x16,v14.d[0]
 ldr x17,=1085102592571150095
 cmp x16,x17
 b.ne .LEbad48
 umov x16,v14.d[1]
 ldr x17,=1085102592571150095
 cmp x16,x17
 b.ne .LEbad49
 umov x16,v15.d[0]
 ldr x17,=1157442765409226768
 cmp x16,x17
 b.ne .LEbad50
 umov x16,v15.d[1]
 ldr x17,=1157442765409226768
 cmp x16,x17
 b.ne .LEbad51
 umov x16,v16.d[0]
 ldr x17,=1229782938247303441
 cmp x16,x17
 b.ne .LEbad52
 umov x16,v16.d[1]
 ldr x17,=1229782938247303441
 cmp x16,x17
 b.ne .LEbad53
 umov x16,v17.d[0]
 ldr x17,=1302123111085380114
 cmp x16,x17
 b.ne .LEbad54
 umov x16,v17.d[1]
 ldr x17,=1302123111085380114
 cmp x16,x17
 b.ne .LEbad55
 umov x16,v18.d[0]
 ldr x17,=1374463283923456787
 cmp x16,x17
 b.ne .LEbad56
 umov x16,v18.d[1]
 ldr x17,=1374463283923456787
 cmp x16,x17
 b.ne .LEbad57
 umov x16,v19.d[0]
 ldr x17,=1446803456761533460
 cmp x16,x17
 b.ne .LEbad58
 umov x16,v19.d[1]
 ldr x17,=1446803456761533460
 cmp x16,x17
 b.ne .LEbad59
 umov x16,v20.d[0]
 ldr x17,=1519143629599610133
 cmp x16,x17
 b.ne .LEbad60
 umov x16,v20.d[1]
 ldr x17,=1519143629599610133
 cmp x16,x17
 b.ne .LEbad61
 umov x16,v21.d[0]
 ldr x17,=1591483802437686806
 cmp x16,x17
 b.ne .LEbad62
 umov x16,v21.d[1]
 ldr x17,=1591483802437686806
 cmp x16,x17
 b.ne .LEbad63
 umov x16,v22.d[0]
 ldr x17,=1663823975275763479
 cmp x16,x17
 b.ne .LEbad64
 umov x16,v22.d[1]
 ldr x17,=1663823975275763479
 cmp x16,x17
 b.ne .LEbad65
 umov x16,v23.d[0]
 ldr x17,=1736164148113840152
 cmp x16,x17
 b.ne .LEbad66
 umov x16,v23.d[1]
 ldr x17,=1736164148113840152
 cmp x16,x17
 b.ne .LEbad67
 umov x16,v24.d[0]
 ldr x17,=1808504320951916825
 cmp x16,x17
 b.ne .LEbad68
 umov x16,v24.d[1]
 ldr x17,=1808504320951916825
 cmp x16,x17
 b.ne .LEbad69
 umov x16,v25.d[0]
 ldr x17,=1880844493789993498
 cmp x16,x17
 b.ne .LEbad70
 umov x16,v25.d[1]
 ldr x17,=1880844493789993498
 cmp x16,x17
 b.ne .LEbad71
 umov x16,v26.d[0]
 ldr x17,=1953184666628070171
 cmp x16,x17
 b.ne .LEbad72
 umov x16,v26.d[1]
 ldr x17,=1953184666628070171
 cmp x16,x17
 b.ne .LEbad73
 umov x16,v27.d[0]
 ldr x17,=2025524839466146844
 cmp x16,x17
 b.ne .LEbad74
 umov x16,v27.d[1]
 ldr x17,=2025524839466146844
 cmp x16,x17
 b.ne .LEbad75
 umov x16,v28.d[0]
 ldr x17,=2097865012304223517
 cmp x16,x17
 b.ne .LEbad76
 umov x16,v28.d[1]
 ldr x17,=2097865012304223517
 cmp x16,x17
 b.ne .LEbad77
 umov x16,v29.d[0]
 ldr x17,=2170205185142300190
 cmp x16,x17
 b.ne .LEbad78
 umov x16,v29.d[1]
 ldr x17,=2170205185142300190
 cmp x16,x17
 b.ne .LEbad79
 umov x16,v30.d[0]
 ldr x17,=2242545357980376863
 cmp x16,x17
 b.ne .LEbad80
 umov x16,v30.d[1]
 ldr x17,=2242545357980376863
 cmp x16,x17
 b.ne .LEbad81
 umov x16,v31.d[0]
 ldr x17,=2314885530818453536
 cmp x16,x17
 b.ne .LEbad82
 umov x16,v31.d[1]
 ldr x17,=2314885530818453536
 cmp x16,x17
 b.ne .LEbad83
 b .LEgood
.LEbad:
 brk #6
.LEgood:
 ldr x0,[sp,#240]
 ldp q8,q9,[sp,#96]
 ldp q10,q11,[sp,#128]
 ldp q12,q13,[sp,#160]
 ldp q14,q15,[sp,#192]
 ldp x19,x20,[sp]
 ldp x21,x22,[sp,#16]
 ldp x23,x24,[sp,#32]
 ldp x25,x26,[sp,#48]
 ldp x27,x28,[sp,#64]
 ldp x29,x30,[sp,#80]
 add sp,sp,#288
 ret
.section .note.GNU-stack,"",%progbits

.text
.LEbad1: mov x0,#1
 bl bank_fail
.LEbad2: mov x0,#2
 bl bank_fail
.LEbad3: mov x0,#3
 bl bank_fail
.LEbad4: mov x0,#4
 bl bank_fail
.LEbad5: mov x0,#5
 bl bank_fail
.LEbad6: mov x0,#6
 bl bank_fail
.LEbad7: mov x0,#7
 bl bank_fail
.LEbad8: mov x0,#8
 bl bank_fail
.LEbad9: mov x0,#9
 bl bank_fail
.LEbad10: mov x0,#10
 bl bank_fail
.LEbad11: mov x0,#11
 bl bank_fail
.LEbad12: mov x0,#12
 bl bank_fail
.LEbad13: mov x0,#13
 bl bank_fail
.LEbad14: mov x0,#14
 bl bank_fail
.LEbad15: mov x0,#15
 bl bank_fail
.LEbad16: mov x0,#16
 bl bank_fail
.LEbad17: mov x0,#17
 bl bank_fail
.LEbad18: mov x0,#18
 bl bank_fail
.LEbad19: mov x0,#19
 bl bank_fail
.LEbad20: mov x0,#20
 bl bank_fail
.LEbad21: mov x0,#21
 bl bank_fail
.LEbad22: mov x0,#22
 bl bank_fail
.LEbad23: mov x0,#23
 bl bank_fail
.LEbad24: mov x0,#24
 bl bank_fail
.LEbad25: mov x0,#25
 bl bank_fail
.LEbad26: mov x0,#26
 bl bank_fail
.LEbad27: mov x0,#27
 bl bank_fail
.LEbad28: mov x0,#28
 bl bank_fail
.LEbad29: mov x0,#29
 bl bank_fail
.LEbad30: mov x0,#30
 bl bank_fail
.LEbad31: mov x0,#31
 bl bank_fail
.LEbad32: mov x0,#32
 bl bank_fail
.LEbad33: mov x0,#33
 bl bank_fail
.LEbad34: mov x0,#34
 bl bank_fail
.LEbad35: mov x0,#35
 bl bank_fail
.LEbad36: mov x0,#36
 bl bank_fail
.LEbad37: mov x0,#37
 bl bank_fail
.LEbad38: mov x0,#38
 bl bank_fail
.LEbad39: mov x0,#39
 bl bank_fail
.LEbad40: mov x0,#40
 bl bank_fail
.LEbad41: mov x0,#41
 bl bank_fail
.LEbad42: mov x0,#42
 bl bank_fail
.LEbad43: mov x0,#43
 bl bank_fail
.LEbad44: mov x0,#44
 bl bank_fail
.LEbad45: mov x0,#45
 bl bank_fail
.LEbad46: mov x0,#46
 bl bank_fail
.LEbad47: mov x0,#47
 bl bank_fail
.LEbad48: mov x0,#48
 bl bank_fail
.LEbad49: mov x0,#49
 bl bank_fail
.LEbad50: mov x0,#50
 bl bank_fail
.LEbad51: mov x0,#51
 bl bank_fail
.LEbad52: mov x0,#52
 bl bank_fail
.LEbad53: mov x0,#53
 bl bank_fail
.LEbad54: mov x0,#54
 bl bank_fail
.LEbad55: mov x0,#55
 bl bank_fail
.LEbad56: mov x0,#56
 bl bank_fail
.LEbad57: mov x0,#57
 bl bank_fail
.LEbad58: mov x0,#58
 bl bank_fail
.LEbad59: mov x0,#59
 bl bank_fail
.LEbad60: mov x0,#60
 bl bank_fail
.LEbad61: mov x0,#61
 bl bank_fail
.LEbad62: mov x0,#62
 bl bank_fail
.LEbad63: mov x0,#63
 bl bank_fail
.LEbad64: mov x0,#64
 bl bank_fail
.LEbad65: mov x0,#65
 bl bank_fail
.LEbad66: mov x0,#66
 bl bank_fail
.LEbad67: mov x0,#67
 bl bank_fail
.LEbad68: mov x0,#68
 bl bank_fail
.LEbad69: mov x0,#69
 bl bank_fail
.LEbad70: mov x0,#70
 bl bank_fail
.LEbad71: mov x0,#71
 bl bank_fail
.LEbad72: mov x0,#72
 bl bank_fail
.LEbad73: mov x0,#73
 bl bank_fail
.LEbad74: mov x0,#74
 bl bank_fail
.LEbad75: mov x0,#75
 bl bank_fail
.LEbad76: mov x0,#76
 bl bank_fail
.LEbad77: mov x0,#77
 bl bank_fail
.LEbad78: mov x0,#78
 bl bank_fail
.LEbad79: mov x0,#79
 bl bank_fail
.LEbad80: mov x0,#80
 bl bank_fail
.LEbad81: mov x0,#81
 bl bank_fail
.LEbad82: mov x0,#82
 bl bank_fail
.LEbad83: mov x0,#83
 bl bank_fail
