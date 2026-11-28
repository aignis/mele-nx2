#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,subprocess
r=Path(__file__).resolve().parents[2];out=r/'out/t718/switch';tree=out/'tree'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
objects=[]
for p in sorted(out.glob('*.o')):
 deps=Path(str(p)+'.d').read_text()
 assert str(tree/'t718_image_recovery.h') in deps
 assert '/home/icasula/e2-integration-me1/out/' not in deps
 assert '/home/icasula/e3-t529-nro49-build/' not in deps
 for dep in deps.replace(chr(92)+chr(10),' ').split():
  f=Path(dep)
  if not f.is_file() or not f.is_relative_to(tree):continue
  rel=f.relative_to(tree)
  candidates=[r/'renderer/switch_videocore'/d/rel for d in ['nro32/src','include','diagnostics']]
  candidates=[c for c in candidates if c.exists()]
  if candidates:assert sha(f)==sha(candidates[-1]),str(f)
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(p)],text=True)
 assert 'T718::active' in nm
 if p.name.endswith('__image.cpp.o'):assert b'[T718] image=' in p.read_bytes()
 objects.append({'object':str(p),'sha256':sha(p),'bytes':p.stat().st_size,'command':str(p)+'.json','deps':str(p)+'.d'})
assert len(objects)==2
receipt={'base':'a7bf8a98','commit':subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip(),'status':'PASS','objects':objects,'scope':'Two changed Switch TUs from one tree; shared T249/T514 and ABI headers unchanged; no NRO/FTP or physical validation'}
(out.parent/'delivery.json').write_text(json.dumps(receipt,indent=2)+chr(10))
print('PASS two uniform Switch objects; '+str(out.parent/'delivery.json'))
