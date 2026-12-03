"""Generate directed bridge canaries, extending T1999/T2013 with all flags and SIMD lanes."""
from pathlib import Path
D=Path(__file__).resolve().parent
s='''.text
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
'''
for n in range(8,16):s+=f' mov x{n},#{n}\n'
for n in range(32):s+=f' movi v{n}.16b,#{n+1}\n'
s+=''' mov x0,#42
 msr nzcv,x5
 mov x16,x5
 bl _recomp_call_shim
 str x19,[sp,#240]
 mrs x16,nzcv
 ldr x17,[sp,#224]
 cmp x16,x17
 b.ne .Lbad
 cmp x26,#0x108
 b.ne .Lbad
 tst sp,#15
 b.ne .Lbad
'''.replace(' tst sp,#15',' mov x16,sp\n tst x16,#15')
for n in range(8,16):s+=f' cmp x{n},#{n}\n b.ne .Lbad\n'
for n,offset in [(24,256),(23,264),(22,272)]:s+=f' ldr x16,[sp,#{offset}]\n cmp x{n},x16\n b.ne .Lbad\n'
s+=' cmp x20,#20\n b.ne .Lbad\n cmp x21,#21\n b.ne .Lbad\n cmp x29,#29\n b.ne .Lbad\n cmp x27,#0x777\n b.ne .Lbad\n cmp x25,x28\n b.ne .Lbad\n'
for n in range(32):
 for lane in range(2):
  # d0 may be an explicit FP result; all other 504 SIMD bytes must match.
  if n==0 and lane==0:
   s+=' umov x16,v0.d[0]\n ldr x17,[sp,#232]\n cmp x16,x17\n b.ne .Lbad\n';continue
  if n==0 and lane==1:
   s+=' ldr x16,[sp,#232]\n ldr x17,=0x0101010101010101\n cmp x16,x17\n cset x17,eq\n neg x17,x17\n and x17,x17,#0x0101010101010101\n umov x16,v0.d[1]\n cmp x16,x17\n b.ne .Lbad\n';continue
  val=int.from_bytes(bytes([n+1])*8,'little');s+=f' umov x16,v{n}.d[{lane}]\n ldr x17,={val}\n cmp x16,x17\n b.ne .Lbad\n'
s+=''' b .Lgood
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
'''
checks=s.count('b.ne .Lbad');parts=s.split('b.ne .Lbad');s=parts[0]+''.join('b.ne .Lbad'+str(i)+parts[i] for i in range(1,len(parts)));s+='\n.text\n'+''.join('.Lbad'+str(i)+': mov x0,#'+str(i)+'\n bl bank_fail\n' for i in range(1,checks+1));s+=s.replace('test_enter_trampoline','test_enter_external').replace('bl _recomp_call_shim','bl _recomp_dispatch_external').replace('.L','.LE');(D/'registers.S').write_text(s)
