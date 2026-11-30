"""Opt-in source overlay; OFF is byte-equivalent, no continuation becomes a function."""
from pathlib import Path
import re,json,hashlib,argparse
GUARD='#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH\n'
def imm(reg,value):
 return [f'    movz {reg}, #{value&65535}\n']+[f'    movk {reg}, #{(value>>shift)&65535}, lsl #{shift}\n' for shift in (16,32,48) if value>>shift]
def transform(text,veneers=()):
 safe_generated='_lift_safe_jump_live' in text or '_lift_safe_call' in text
 # Prove the existing 16-byte native owner frame before enabling local routes.
 clean=re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',text,flags=re.S)
 certified=set()
 for m in re.finditer(r'^_fn_0x([0-9a-f]+):\s*\n(.*?)(?=^\.globl _fn_|\Z)',clean,re.M|re.S):
  instructions=[l.strip() for l in m[2].splitlines() if l.strip() and not l.lstrip().startswith(('.', '//','L'))]
  if instructions and re.fullmatch(r'str\s+x30,\s*\[sp,\s*#-16\]!',instructions[0]):certified.add(int(m[1],16))
 rows=[];seen=set();out=[];owner=None;pc=None;op='';jumps=calls=0
 if not safe_generated:out +=[GUARD,'#error Legacy translations are OFF-only; use conservative safe-dispatch lifter output before ON\n','#endif\n']
 for line in text.splitlines(keepends=True):
  m=re.match(r'^_fn_0x([0-9a-f]+):',line)
  if m:owner=int(m[1],16);rows.append((owner,owner,f'_fn_0x{owner:x}',1));seen.add((owner,owner,1))
  m=re.match(r'^L_fn_0x([0-9a-f]+)_loc_0x([0-9a-f]+):',line)
  if m:
   own,rip=map(lambda s:int(s,16),m.groups());assert own==owner,'cross-owner continuation label';key=(rip,own,2)
   if own in certified and key not in seen:rows.append((rip,own,line.strip()[:-1],2));seen.add(key)
  m=re.match(r'\s*// 0x([0-9a-f]+): (.*)',line)
  if m:pc=int(m[1],16);op=m[2]
  ins=line.strip()
  if not safe_generated and owner is not None and pc is not None and op.startswith('JMP ') and not op.startswith(('JMP .','JMP 0x')) and re.fullmatch(r'ldr\s+x30,\s*\[sp\],\s*#16',ins):
   assert owner in certified,('uncertified live frame',hex(owner),hex(pc))
   out +=[GUARD]+imm('x1',owner)+imm('x2',pc)+['    b _lift_safe_jump_live\n','#endif\n'];jumps+=1
  if not safe_generated and owner is not None and ins=='bl _recomp_indirect_call':
   assert pc is not None
   out +=[GUARD]+imm('x1',owner)+imm('x2',pc)+['    bl _lift_safe_call\n','#else\n',line,'#endif\n'];calls+=1;continue
  out.append(line)
 if safe_generated:
  assert '// LIFT_SAFE_DISPATCH_ABI 1 CONSERVATIVE_FLAGS' in text,'missing conservative emitter ABI stamp'
  assert '_recomp_indirect_jump' not in text and '_recomp_indirect_call' not in text,'mixed safe/legacy dispatch is not certified'
  jumps=len(re.findall(r'^\s*b _lift_safe_jump_live$',text,re.M));calls=len(re.findall(r'^\s*bl _lift_safe_call$',text,re.M))
 for v in veneers:
  assert safe_generated,'CALL veneers require conservative safe-lifter output'
  rip=int(v['target'],0);own=int(v['owner'],0);symbol=v['symbol']
  assert (rip,own,2) in seen,'veneer target is not a certified local block'
  assert re.fullmatch(r'_lift_safe_veneer_[A-Za-z0-9_]+',symbol),'veneer must be a dedicated typed symbol'
  assert v['abi']=='call-veneer-v1' and v['native_frame_bytes']==16 and v['guest_return_bytes']==8
  assert v['source_sha256']==hashlib.sha256(text.encode()).hexdigest(),'stale veneer source binding'
  proof=Path(v['proof_path']);assert proof.is_file() and hashlib.sha256(proof.read_bytes()).hexdigest()==v['proof_sha256'],'missing/stale veneer regression'
  assert (rip,own,3) not in seen,'ambiguous veneer manifest'
  rows.append((rip,own,symbol,3));seen.add((rip,own,3))
 out.append(GUARD)
 for rip,own,label,kind in sorted(rows):
  out +=[f'.section lift_safe_row.{rip:016x}.{own:016x}.{kind},"a",%progbits\n','.balign 8\n',f'.quad 0x{rip:x}, 0x{own:x}, {label}\n',f'.word {kind}, {kind}\n']
 out.append('#endif\n')
 return ''.join(out),dict(jump_hooks=jumps,call_hooks=calls,entries=sum(r[3]==1 for r in rows),continuations=sum(r[3]==2 for r in rows),certified_owner_frames=len(certified),safe_generated=safe_generated,call_veneers=len(veneers),rows=[dict(rip=hex(r),owner=hex(o),symbol=l,kind=k,abi=k) for r,o,l,k in sorted(rows)])
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('destination',type=Path);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--veneer-manifest',type=Path);a=p.parse_args();text=a.source.read_text();new,r=transform(text,json.loads(a.veneer_manifest.read_text()) if a.veneer_manifest else ());a.destination.write_text(new);r.update(source=str(a.source),input_sha256=hashlib.sha256(a.source.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(a.destination.read_bytes()).hexdigest(),off_by_default=True);a.manifest.write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k!='rows'})
if __name__=='__main__':main()
