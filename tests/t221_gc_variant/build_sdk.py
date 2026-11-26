#!/usr/bin/env python3
import argparse,json,subprocess,hashlib,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[2];base=Path('/home/icasula/e2-t200-nro19/out/t200/library');platform=Path('/home/icasula/e2-t180-nro18/out/t180/overlay');upstream=Path('/home/icasula/e3-t5-f952-20261123/upstream')
def run(cmd,log):
 with (a.out/log).open('w') as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True)
run(['python3',r/'scripts/t221_gc_overlay.py','--source',base/'overlay','--platform',platform,'--upstream',upstream,'--output',a.out/'overlay'],'overlay.log')
manifest=json.loads((base/'manifest.json').read_text());cmd=manifest['objects'][0]['command'];flags=cmd[1:cmd.index('-c')]
flags=['-DLIFT_T221_GC','-I'+str(r/'renderer/switch_videocore/diagnostics'),'-I'+str(r/'runtime/switch/source'),'-I'+str(r/'renderer/switch_videocore/abi'),*flags]
rows=[]
for rel,member in [('src/video_core/buffer_cache/buffer_cache.cpp','src__video_core__buffer_cache__buffer_cache.cpp.o'),('src/video_core/texture_cache/texture_cache.cpp','src__video_core__texture_cache__texture_cache.cpp.o'),('abi/backend.cpp','backend.cpp.o')]:
 command=[cmd[0],*flags,'-c',str(a.out/'overlay'/rel),'-o',str(a.out/member)]
 run(command,member+'.log');rows.append({'source':str(a.out/'overlay'/rel),'member':member,'command':command,'sha256':hashlib.sha256((a.out/member).read_bytes()).hexdigest()})
(a.out/'objects.json').write_text(json.dumps(rows,indent=2));print('PASS SDK three renderer units; no archive composed before native real-cache validation')
