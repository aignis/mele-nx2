"""Fixture-level structured-control audit; not a general shader uniformity prover."""
from pathlib import Path
import struct,json,sys,hashlib
p=Path(sys.argv[1]);w=struct.unpack('<%dI'%(p.stat().st_size//4),p.read_bytes());ops=[];i=5
while i<len(w):
 n=w[i]>>16;ops.append((w[i]&65535,list(w[i+1:i+n])));i+=n
blocks={};block=None;consts={};defs={}
no_result={0,3,4,5,6,7,8,10,14,15,16,17,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,39,41,42,43,44,45,46,48,49,50,51,52,54,56,59,62,63,64,71,72,74,75,224,225,246,247,248,249,250,251,252,253,254,255,256,257,317,330}
for code,args in ops:
 if code==43:consts[args[1]]=args[2]
 if code==248:block=args[0];blocks[block]=[]
 if block is not None:blocks[block].append((code,args))
 if code not in no_result and len(args)>1:defs[args[1]]=args[4:] if code==12 else args[2:]
assert (71,[49,11,27]) in ops # LocalInvocationId
varying={49}
while True:
 old=len(varying)
 for key,refs in defs.items():
  if any(v in varying for v in refs):varying.add(key)
 if len(varying)==old:break
successors={b:next((args[1:3] if op==250 else args[:1] for op,args in reversed(body) if op in [249,250]),[]) for b,body in blocks.items()};divergent=set();regions=[]
for b,body in blocks.items():
 merge=next((args[0] for op,args in body if op==247),None);branch=next((args for op,args in body if op==250),None)
 if merge is None or branch is None or branch[0] not in varying:continue
 stack=branch[1:3].copy();seen=set()
 while stack:
  n=stack.pop()
  if n==merge or n in seen:continue
  seen.add(n);stack.extend(successors[n])
 divergent|=seen;regions.append({'header':b,'predicate':branch[0],'merge':merge,'interior':sorted(seen)})
barriers=[{'block':b,'execution_scope':consts[args[0]],'memory_scope':consts[args[1]],'semantics':consts[args[2]]} for b,body in blocks.items() for op,args in body if op==224]
assert len(barriers)==4 and all(x['block'] not in divergent and x['execution_scope']==2 and x['memory_scope']==2 and x['semantics']&0x108==0x108 for x in barriers)
assert all(args[0] not in varying for b in [87,89] for op,args in blocks[b] if op==250)
print(json.dumps({'shader':str(p.resolve()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'barriers':barriers,'divergent_selections':regions,'scope':'op70 fixture LocalInvocationId SSA dependency check; loop branches 87/89 uniform in this fixture only','execution_mode_4461':'SignedZeroInfNanPreserve 32; NOT subgroup size','sources':['https://github.khronos.org/SPIRV-Registry/extensions/KHR/SPV_KHR_float_controls.html','https://registry.khronos.org/SPIR-V/specs/unified1/SPIRV.html']},indent=2))
