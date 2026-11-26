#!/usr/bin/env python3
import argparse,subprocess,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';t=Path(__file__).resolve().parent
src=a.out/'fast.c';src.write_text((s/'lift_fast_libc.c').read_text().split('/* Tier 2 counts only calls actually served by a native wrapper. */')[0])
commands=[]
def run(c):
 commands.append(list(map(str,c)));q=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=60)
 (a.out/(str(len(commands))+'.log')).write_text(q.stdout+q.stderr);q.check_returncode();return q.stdout
flags=['-O2','-g','-DLIFT_SYNC_CHECKS','-DLIFT_T221_GC','-I'+str(s),'-pthread']
for name,source in [('guard',s/'lift_gc_guard.c'),('sync',s/'lift_sync.c'),('writer',src)]:run(['gcc','-std=c11',*flags,'-D_GNU_SOURCE','-fno-builtin','-DLIFT_VIDEOCORE','-c',source,'-o',a.out/(name+'.o')])
run(['g++','-std=c++20',*flags,t/'guard.cpp',a.out/'guard.o',a.out/'sync.o',a.out/'writer.o','-Wl,--wrap=memmove','-o',a.out/'guard'])
results=[run([a.out/'guard']) for _ in range(5)]
(a.out/'commands.json').write_text(json.dumps(commands,indent=2))
(a.out/'results.json').write_text(json.dumps(results,indent=2));print(results[-1])
