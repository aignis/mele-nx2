"""Check every code-mapped instruction in AArch64 ELF; fail on any bl pf_bridge.
ELF64 ET_REL uses all relocations (including non-CALL26) as a stricter check.
Usage: python3 verify_elf.py candidate.elf --json result.json
"""
from pathlib import Path
import argparse,json,struct,bisect
from elf import Elf
from build import sha

def check(path):
 e=Elf(path);sy=e.symbols();bridges={s['value'] for s in sy if s['idx']!=0 and (s['name']=='pf_bridge' or 'pf_bridge' in s['name'] and 'veneer' in s['name'])};hits=[];words=0
 if e.type==1:
  hits=e.refs('pf_bridge');mode='ET_REL all symbol relocations (stricter than BL only)'
 else:
  assert e.type in (2,3);mode='all SHF_EXECINSTR code ranges using ELF $x/$d mapping symbols'
  assert sy, 'unstripped symbol table required'
  for idx,sec in enumerate(e.sections):
   if not sec[2]&4:continue
   maps=sorted({(s['value'],s['name'][:2]) for s in sy if s['idx']==idx and s['name'][:2] in ('$x','$d')})
   if not maps or maps[0][0]>sec[3]:maps.insert(0,(sec[3],'$x')) # conservatively scan unmapped prefixes as instructions
   funcs=sorted({(s['value'],s['name']) for s in sy if s['idx']==idx and (s['info']&15==2 or s['info']>>4==1 or s['name'].startswith('_fn_0x'))});locs=[s[0] for s in funcs]
   for n,(addr,kind) in enumerate(maps):
    end=maps[n+1][0] if n+1<len(maps) else sec[3]+sec[5]
    if kind!='$x':continue
    assert addr%4==0 and end%4==0
    for pc in range(addr,end,4):
     words+=1;w=struct.unpack_from('<I',e.data,sec[4]+pc-sec[3])[0]
     if w&0xfc000000!=0x94000000:continue
     imm=w&0x3ffffff;imm=imm-(1<<26) if imm&(1<<25) else imm;target=pc+4*imm
     if target in bridges:
      k=bisect.bisect_right(locs,pc)-1;name=funcs[k][1] if k>=0 else '?'
      hits.append(dict(pc=hex(pc),target=hex(target),caller=name,guest=name.startswith('_fn_0x')))
 return dict(elf=str(path),sha256=sha(path),mode=mode,code_words_scanned=words,pf_bridge_calls=len(hits),corpus_calls=sum(h.get('guest',False) for h in hits),pass_zero_calls=not hits,hits=hits)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('elf',type=Path);ap.add_argument('--json',type=Path);a=ap.parse_args();r=check(a.elf)
 if a.json:a.json.write_text(json.dumps(r,indent=2)+'\n')
 print(json.dumps({k:v for k,v in r.items() if k!='hits'}));raise SystemExit(0 if r['pass_zero_calls'] else 1)
