"""T1550: exact assembly overlay, conservative flags-dead continuation certificate."""
import re,hashlib
GUARD='#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH\n'
def imm(r,v):
 return [f'    movz {r}, #{v&65535}\n']+[f'    movk {r}, #{(v>>s)&65535}, lsl #{s}\n' for s in (16,32,48) if v>>s]
# Certificate stops at the first unconditional full x86 flag definition.
# Reads, partial definitions, calls, control transfers and unknown opcodes reject.
# This intentionally refuses live-in flags instead of guessing carry polarity.
FULL={'ADD','SUB','CMP','NEG'}
NEUTRAL={'MOV','MOVABS','MOVZX','MOVSX','MOVSXD','LEA','PUSH','POP','NOP','MOVAPS','MOVUPS','MOVAPD','MOVUPD','MOVDQA','MOVDQU','MOVSS','MOVSD','MOVQ','MOVD','PXOR','XORPS','XORPD','PAND','POR','PADDQ','PADDD','PSUBQ','PSUBD','PSHUFD','PSHUFB','PUNPCKLQDQ','PUNPCKHQDQ','UNPCKLPS','UNPCKHPS','CVTSI2SS','CVTSI2SD'}
def certificate(body):
 ops=[]
 for m in re.finditer(r'^\s*// 0x([0-9a-f]+): ([A-Z0-9]+)(.*)$',body,re.M):
  pc,op,args=m.groups();ops.append((pc,op))
  if op in FULL:
   following=body[m.end():];end=re.search(r'^\s*// 0x',following,re.M)
   emitted=following[:end.start()] if end else following
   if re.search(r'^\s*(?:adds|subs) ',emitted,re.M) and re.search(r'strb .*#0x9c\]',emitted) and re.search(r'strb .*#0x9d\]',emitted):
    return dict(certified=True,first_full_definition='0x'+pc,walk=ops,live_in_flags=[],emitted_full_definition=True)
   return dict(certified=False,reason='omitted-or-unproven-emitted-flags',walk=ops)
  if op not in NEUTRAL:return dict(certified=False,reason='unproven-before-full-definition',walk=ops)
 return dict(certified=False,reason='no-full-definition',walk=ops)
def transform(text):
 out=[];rows=[];proof=[];owner=None;pc=None;hooks=[]
 funcs=list(re.finditer(r'^_fn_0x([0-9a-f]+):',text,re.M))
 frames=set()
 for n,m in enumerate(funcs):
  body=text[m.end():funcs[n+1].start() if n+1<len(funcs) else len(text)]
  clean=re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',body,flags=re.S)
  ins=[x.strip() for x in clean.splitlines() if x.strip() and not x.lstrip().startswith(('.', '//','L'))]
  if ins and re.fullmatch(r'str\s+x30,\s*\[sp,\s*#-16\]!',ins[0]):frames.add(int(m[1],16))
 labels=list(re.finditer(r'^L_fn_0x([0-9a-f]+)_loc_0x([0-9a-f]+):',text,re.M))
 for m in labels:
  own,rip=[int(x,16) for x in m.groups()]
  end=min(next((x.start() for x in funcs if x.start()>m.start()),len(text)),m.end()+16384)
  c=certificate(text[m.end():end]);c.update(owner=own,rip=rip,symbol=m[0][:-1])
  if own not in frames:c.update(certified=False,reason='unproven-native-frame')
  proof.append(c)
  if c['certified']:rows.append(c)
 for line in text.splitlines(keepends=True):
  m=re.match(r'^_fn_0x([0-9a-f]+):',line)
  if m:owner=int(m[1],16)
  m=re.match(r'\s*// 0x([0-9a-f]+):',line)
  if m:pc=int(m[1],16)
  ins=line.strip()
  if ins=='bl _recomp_indirect_call':
   assert owner is not None and pc is not None
   out +=[GUARD]+imm('x1',owner)+imm('x2',pc)+['    bl _lift_bounded_call\n','#else\n',line,'#endif\n'];hooks.append((owner,pc,'CALL'));continue
  # Hook only native-frame pop immediately belonging to indirect tail transfer.
  # The caller validates every legacy tail sequence structurally before output.
  if re.fullmatch(r'ldr\s+x30,\s*\[sp\],\s*#16',ins):
   suffix=text[text.index(line):] if False else ''
  out.append(line)
 # Match exact baseline tail pair; no resolved CBZ/local branch is edited.
 new=''.join(out);owner=pc=None;out=[];ls=new.splitlines(keepends=True)
 for i,line in enumerate(ls):
  m=re.match(r'^_fn_0x([0-9a-f]+):',line)
  if m:owner=int(m[1],16)
  m=re.match(r'\s*// 0x([0-9a-f]+):',line)
  if m:pc=int(m[1],16)
  if re.fullmatch(r'\s*ldr\s+x30,\s*\[sp\],\s*#16\s*',line) and re.match(r'(?:    // PF BEGIN\n.*?    // PF END\n)?    b _recomp_indirect_jump\n', ''.join(ls[i+1:i+10]),re.S):
   assert owner in frames and pc is not None,(owner,pc)
   out +=[GUARD]+imm('x1',owner)+imm('x2',pc)+['    b _lift_bounded_jump_live\n',f'L_bounded_normal_{owner:x}_{pc:x}:\n','#endif\n'];hooks.append((owner,pc,'JMP'))
  out.append(line)
 out.append(GUARD)
 for c in sorted(rows,key=lambda x:(x['rip'],x['owner'])):
  rip,own=c['rip'],c['owner']
  out +=[f'.section lift_safe_v2_row.{rip:016x}.{own:016x}.2,"a",%progbits\n','.balign 8\n',f'.quad 0x{rip:x}, 0x{own:x}\n',f'.quad {c["symbol"]} - .\n','.word 2, 0x32500002\n']
 for own,site,kind in hooks:
  if kind=='JMP':
   out +=[f'.section lift_bounded_v2_tail.{own:016x}.{site:016x},"a",%progbits\n','.balign 8\n',f'.quad 0x{own:x}, 0x{site:x}\n',f'.quad L_bounded_normal_{own:x}_{site:x} - .\n','.quad 0x32544c494154\n']
 out.append('#endif\n')
 assert sum(l.strip()=='b _recomp_indirect_jump' for l in text.splitlines())==sum(x[2]=='JMP' for x in hooks),'unhooked tail transfer'
 assert not any(re.match(r'\s*(?:br|blr) x',l) for l in text.splitlines()),'unmodeled raw indirect transfer'
 return ''.join(out),dict(hooks=hooks,rows=rows,proof=proof,soft_flags=False)
