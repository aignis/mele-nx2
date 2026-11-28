"""T834 fixture sandbox: exact contiguous helper and PF/AF stores only.
This selector never informs the optimizer or its independent carry verifier.
"""
import re
HELPER=('stp x16, x30, [sp, #-16]!', 'bl _recomp_guest_context_v2', 'mov x6, x16', 'ldp x16, x30, [sp], #16')
PF='strb w4, [x6, #0x9c]'; AF='strb w5, [x6, #0x9d]'
OPS=set('mov movz movn movk add adds sub subs cmp cmn tst and ands orr eor bic bics mvn neg negs lsl lsr asr ror lslv lsrv asrv rorv ubfx sbfx bfi bfxil uxtb uxth uxtw sxtb sxth sxtw adc adcs sbc sbcs cfinv cset csetm csel csinc csinv csneg rmif setf8 setf16 mrs msr extr mul madd msub'.split())
def accept(body):
 lines=[line.partition('//')[0].strip() for line in body.splitlines()];lines=[s for s in lines if s]
 if not lines:return False
 i=0
 while i<len(lines):
  if tuple(lines[i:i+4])==HELPER:
   i+=4
   if i>=len(lines) or lines[i]!=PF:return False
   i+=1
   if i<len(lines) and lines[i]==AF:i+=1
   continue
  s=lines[i];op=s.split()[0]
  if op not in OPS or any(c in s for c in '[]!:;\\') or re.search(r'\bsp\b',s):return False
  if op in ('mrs','msr') and not re.fullmatch(r'(?:mrs x\d+, nzcv|msr nzcv, x(?:\d+|zr))',s):return False
  i+=1
 return True
