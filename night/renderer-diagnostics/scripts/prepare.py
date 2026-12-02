"""Freeze effective per-TU dependencies and apply a compile-time diagnostic-only delta."""
from pathlib import Path
import json,shutil,hashlib,re
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/night-20261201/renderer-diagnostics';F=OUT/'frozen';F.mkdir(exist_ok=True)
merged=Path('/home/icasula/e2-t1404-merged');gpu=ROOT/'out/124-terminal-fixed/candidate-inputs/gpu'
rows=json.loads((merged/'merged-receipt.json').read_text())['objects'];later={x['member']:x for x in json.loads((gpu/'receipt.json').read_text())['objects']}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def body_guard(s,name,ret='return;'):
 pat=r'\b'+name+r'\([^;{}]*\)\s*\{'
 # signatures include default {}: use function opening line instead
 start=s.index('inline '+('Resource ' if name=='Use' else '')) if False else 0
 matches=list(re.finditer(r'\b'+name+r'\(',s));m=matches[0];depth=1;i=m.end()
 while depth:
  if s[i]=='(':depth+=1
  if s[i]==')':depth-=1
  i+=1
 pos=s.index('{',i)+1
 return s[:pos]+'\n if constexpr (ME1_RENDERER_DIAGNOSTICS_OFF) '+ret+'\n'+s[pos:]
def patch(name,s):
 if name in ['blackbox116.h','va1354.h']:s='#include "renderer_diagnostics_mode.h"\n'+s
 if name=='blackbox116.h':
  for n in ['Observed','EventFor','Create','Address','Life']:s=body_guard(s,n)
  s=body_guard(s,'Use','return {};')
  s=s.replace('void Publish(T& value) {','void Publish(T& value) {\n  if constexpr (ME1_RENDERER_DIAGNOSTICS_OFF) return;')
  # Lookup is diagnostic only; keep API for reference and test callers.
  s=s.replace('Resource out{.kind=kind,.handle=handle};','Resource out{.kind=kind,.handle=handle};\n if constexpr (ME1_RENDERER_DIAGNOSTICS_OFF) return out;')
 if name in ['capture116.h','render116.h']:
  s=body_guard(s,'Capture' if name=='capture116.h' else 'Rendering')
 if name=='commands116.h':
  s=body_guard(s,'RecordCommand')
  # Only guard the diagnostic prefix in each Command method. The Vulkan statement is unchanged.
  base=s.index('struct Command {');head=s[:base];tail=s[base:]
  starts=list(re.finditer(r' void \w+\([^\n]*\) \{',tail))
  for m in reversed(starts):
   begin=m.end();end=tail.index('cb.',begin)
   tail=tail[:begin]+'\n if constexpr (!ME1_RENDERER_DIAGNOSTICS_OFF) {'+tail[begin:end]+'}\n '+tail[end:]
  s=head+tail
 if name=='va1354.h':
  for n in ['Write','Emit','Dump','Start','GuardLog']:s=body_guard(s,n)
 if name.endswith('.cpp'):
  pattern=r'Blackbox116::(?:Capture|Rendering|Create|Address|Life|Observed)\('
  for m in reversed(list(re.finditer(pattern,s))):
   # All selected calls are statements; no Vulkan forwarding is selected.
   s=s[:m.start()]+'if constexpr (!ME1_RENDERER_DIAGNOSTICS_OFF) '+s[m.start():]
 return s
meta=[]
for row in rows:
 member=row['member'];r=later.get(member,row);cmd=r['command'];source=Path(cmd[cmd.index('-c')+1]);dep=(gpu/(member+'.d')) if member in later else merged/(member+'.d')
 paths=[Path(x) for x in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()]
 local=[p for p in paths if '/source/' in str(p) and p.suffix in ['.h','.hpp','.cpp']]
 d=F/member;d.mkdir(exist_ok=True);orig=[]
 for p in local:
  assert p.exists(),p
  target=d/p.name
  if target.exists():assert target.read_bytes()==p.read_bytes(),(p,target)
  shutil.copy2(p,target);orig.append(dict(original=str(p),frozen=str(target.relative_to(OUT)),sha256=sha(p)))
 assert (d/source.name).exists(),source
 for p in d.iterdir():p.write_text(patch(p.name,p.read_text()))
 (d/'renderer_diagnostics_mode.h').write_text('#pragma once\n#ifndef ME1_RENDERER_DIAGNOSTICS_OFF\n#define ME1_RENDERER_DIAGNOSTICS_OFF 0\n#endif\n')
 # Ensure non-header call sites see the same option even if includes are indirect.
 cmd=cmd.copy();cmd.insert(1,'-I'+str(d));cmd.insert(2,'-DME1_RENDERER_DIAGNOSTICS_OFF=1')
 cmd[cmd.index('-c')+1]=str(d/source.name)
 meta.append(dict(member=member,source=str((d/source.name).relative_to(OUT)),command=cmd,originals=orig,reference_object_sha256=r['sha256']))
(OUT/'inputs.json').write_text(json.dumps(meta,indent=2))
print('Frozen',len(meta),'translation units; buffer',next(x for x in meta if x['member'].endswith('__buffer.cpp.o'))['originals'][0])
