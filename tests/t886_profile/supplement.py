#!/usr/bin/env python3
# Bounded supplement for STT_NOTYPE assembly globals omitted by existing Resolver.
# Never changes its primary report or treats interior labels as functions.
from pathlib import Path
import sys,struct,json,collections,bisect,subprocess
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'));from symbolize_arm64 import read_elf_symbols
o=r/'out/t886_profile';elf=o/'profile.elf';sections,tables,digest=read_elf_symbols(elf);global_exec=[]
for syms,strings in tables:
 for off,info,other,idx,value,size in struct.iter_unpack('<IBBHQQ',syms):
  if not off or not 0<idx<len(sections) or not sections[idx][2]&4 or info>>4 not in [1,2]:continue
  end=strings.find(b'\0',off);name=strings[off:end].decode();global_exec.append((value,name,idx))
global_exec=sorted(set(global_exec));ranges=[]
for i,(value,name,idx) in enumerate(global_exec):
 if not name.startswith('_recomp_'):continue
 end=next((v for v,n,ix in global_exec[i+1:] if ix==idx and v>value),sections[idx][3]+sections[idx][5]);ranges.append(dict(start=value,end=end,name=name))
(o/'asm-ranges.json').write_text(json.dumps(dict(symbol_digest=digest,ranges=ranges,rule='explicit _recomp_ assembly global to next executable global in same section; NOTYPE attribution supplement'),indent=2))
for window in [1,2]:
 case=o/str(window);d=json.loads((case/'analysis.json').read_text());functions=collections.Counter();known=0;unresolved=0
 for rec in d['records']:
  name=rec['function'];pc=int(rec['elf_pc'],16)
  if not name:
   hits=[x for x in ranges if x['start']<=pc<x['end']]
   if len(hits)==1:name=hits[0]['name'];known+=1
  if name:functions[name]+=1
  else:unresolved+=1
 supplement=dict(additionally_resolved=known,still_unknown=unresolved,coverage=(d['accepted']-unresolved)/d['accepted'],functions=functions.most_common(),limit='bounded assembly-symbol attribution; not CPU time; code ownership alone does not identify polling')
 (case/'supplement.json').write_text(json.dumps(supplement,indent=2));print(window,known,unresolved,supplement['coverage'],functions.most_common(15))
# Save auditable instruction ranges for the dominant assembly unknowns.
with (o/'asm-disassembly.txt').open('w') as f:
 for row in ranges:
  if row['name'] in ['_recomp_guest_context_v2','_recomp_indirect_call','_recomp_indirect_jump','_recomp_call_shim']:
   subprocess.run(['aarch64-linux-gnu-objdump','-d','--start-address='+hex(row['start']),'--stop-address='+hex(row['end']),str(elf)],stdout=f,check=True)
