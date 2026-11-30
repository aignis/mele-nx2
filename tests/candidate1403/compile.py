import json,subprocess,hashlib,argparse
from pathlib import Path
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--out',type=Path,required=True);x=a.parse_args();r=json.loads((x.base/'native-receipt.json').read_text());changed=[]
for row in r['objects']:
 c=row['command'].copy();n=Path(c[c.index('-c')+1]).name
 if n not in ['texture_cache.cpp','tile_manager.cpp','image.cpp']:continue
 c.insert(1,'-I'+str(x.out/'source'));c[c.index('-c')+1]=str(x.out/'source'/n);c[c.index('-o')+1]=str(x.out/row['member']);c[c.index('-MF')+1]=str(x.out/row['member'])+'.d'
 with (x.out/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(x.out/row['member'])],text=True)
 changed.append(dict(member=row['member'],command=c,sha256=hashlib.sha256((x.out/row['member']).read_bytes()).hexdigest()))
(x.out/'compiled.json').write_text(json.dumps(changed,indent=2));print('PASS',len(changed),'AArch64 objects')
