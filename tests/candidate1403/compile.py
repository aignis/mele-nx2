import json,subprocess,hashlib,argparse
from pathlib import Path
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--only',default='');x=a.parse_args();r=json.loads((x.base/'native-receipt.json').read_text());changed=[]
for row in r['objects']:
 c=row['command'].copy();n=Path(c[c.index('-c')+1]).name
 if n not in ['texture_cache.cpp','tile_manager.cpp','image.cpp'] or (x.only and n!=x.only):continue
 c.insert(1,'-I'+str(x.out/'source'));c[c.index('-c')+1]=str(x.out/'source'/n);c[c.index('-o')+1]=str(x.out/row['member']);c[c.index('-MF')+1]=str(x.out/row['member'])+'.d'
 with (x.out/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(x.out/row['member'])],text=True)
 changed.append(dict(member=row['member'],command=c,sha256=hashlib.sha256((x.out/row['member']).read_bytes()).hexdigest()))

if x.only and (x.out/'compiled.json').exists():
 old=json.loads((x.out/'compiled.json').read_text());changed=[r for r in old if r['member'] not in {v['member'] for v in changed}]+changed
(x.out/'compiled.json').write_text(json.dumps(changed,indent=2));print('PASS',len(changed),'AArch64 objects')
