"""Fail-closed source overlay: original instructions remain byte-for-byte text."""
from pathlib import Path
import re,json,hashlib,argparse
ENTRY=re.compile(r'^(_fn_0x([0-9a-f]+)):$')
def hook(kind,fn):
 return f'    // PF BEGIN\n    stp x29, x30, [sp, #-16]!\n    bl pf_bridge\n    .word {kind}, 0\n    .quad {fn}\n    ldp x29, x30, [sp], #16\n    // PF END\n'
CERTIFIED_CALLS={"_recomp_guest_context_v2", "_recomp_indirect_call", "lift_spin_yield_asm", "lift_fixed720_stub"}
def transform(text, certified=()):
 out=[];fn=0;counts=dict(entries=0,returns=0,unknown=0,tails=0)
 for line in text.splitlines(keepends=True):
  m=ENTRY.fullmatch(line.strip());ins=line.strip().split('//')[0].strip()
  if m:
   fn=int(m[2],16);out.extend([line,hook(1,fn)]);counts['entries']+=1;continue
  if fn and re.fullmatch(r'ret(?:\s+x30)?',ins):
   out.append(hook(2,fn));counts['returns']+=1
  # All unresolved transfers and escapes are invalidated BEFORE execution.
  # Known direct guest tails are validated by entry SP equality.
  tail=re.fullmatch(r'b\s+_fn_0x([0-9a-f]+)',ins)
  if fn and tail:
   out.append(hook(9,int(tail[1],16)));counts["tails"]+=1
  # The import trampoline HLE_RETURN restores its frame and returns to LR.
  # Retire the import stub frame before entering HLE; never certify arbitrary BR.
  indirect_tail=bool(re.fullmatch(r"b\s+_recomp_indirect_jump",ins))
  if fn and indirect_tail:
   out.append(hook(9,fn));counts["tails"]+=1
  shim_return=bool(re.fullmatch(r'b\s+_recomp_call_shim',ins))
  if fn and shim_return:
   out.append(hook(2,fn));counts['returns']+=1
  cross_label=re.search(r'L_fn_0x([0-9a-f]+)_loc_',ins)
  cross_function=bool(cross_label and int(cross_label[1],16)!=fn)
  conditional_external=bool(re.match(r'(?:cbz|cbnz|tbz|tbnz)\s+',ins) and not ins.rsplit(',',1)[-1].strip().startswith('L'))
  unsafe_call=bool(re.match(r'bl\s+',ins) and not re.fullmatch(r'bl\s+_fn_0x[0-9a-f]+',ins) and ins.split()[-1] not in CERTIFIED_CALLS.union(certified))
  if fn and not (shim_return or indirect_tail) and (cross_function or conditional_external or unsafe_call or re.match(r'blr\s+',ins) or (re.match(r'ret\b',ins) and not re.fullmatch(r'ret(?:\s+x30)?',ins)) or re.match(r'(?:eret|brk|hlt|svc)\b',ins) or re.match(r'br\s+',ins) or re.match(r'b(?:\.[a-z]+)?\s+',ins) and not re.match(r'b\s+(?:L\w*|_fn_0x[0-9a-f]+)$',ins) and not re.match(r'b\.[a-z]+\s+L\w+$',ins)):
   out.append(hook(3,fn));counts['unknown']+=1
  out.append(line)
 result=''.join(out)
 assert re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',result,flags=re.S)==text
 return result,counts
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('destination',type=Path);o=a.parse_args();o.destination.mkdir(parents=True,exist_ok=True)
 report=[]
 for f in sorted(o.source.glob('*.s')):
  raw=f.read_text();new,c=transform(raw);dest=o.destination/f.name;dest.write_text(new)
  report.append(dict(name=f.name,input_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),**c))
 assert report
 (o.destination/'coverage.json').write_text(json.dumps(report,indent=2)+'\n')
 print('transformed',len(report),'sources', {k:sum(v[k] for v in report) for k in ['entries','returns','unknown']})
