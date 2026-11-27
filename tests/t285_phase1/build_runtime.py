#!/usr/bin/env python3
from pathlib import Path
import json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t285';BUILD=OUT/'host';BUILD.mkdir(exist_ok=True)
shutil.copyfile('/home/icasula/e1-t22-two-core-game/paced-build/filelist.txt',BUILD/'filelist.txt')
corpus=sorted(Path('/home/icasula/e1-t22-two-core-evidence/qemu-corpus').glob('*.o'));assert len(corpus)==466
cmd=['make','-C',str(ROOT/'runtime/host'),'-j3','all','BUILD='+str(BUILD),'TARGET='+str(BUILD/'lift-host'),'ARTIFACT_ROOT=/home/icasula/e2-t200-nro19','CORPUS='+' '.join(map(str,corpus)),'VC_LINUX=1','VC_MOCK=0','HOST_ROOT=assets','OODLE=1','HEAP=1','HOST_AUDIO_PACED=1','T257=1','JOBDUMP=1','EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE -DLIFT_LOADING_MEMORY']
if '--objects-only' in __import__('sys').argv:
 # make -n gives the final target list without invoking a failing partial link.
 result=subprocess.run(cmd+['-n'],capture_output=True,text=True)
 if result.returncode:print(result.stderr);raise SystemExit(result.returncode)
 objects=[]
 import shlex
 for line in result.stdout.splitlines():
  if 'gcc ' in line and ' -c ' in line:
   words=shlex.split(line);objects.append(words[words.index('-o')+1])
 cmd[cmd.index('all'):cmd.index('all')+1]=objects
else:
 results=json.loads((OUT/'compile-results.json').read_text());assert all(x['rc']==0 for x in results)
 sysroot=OUT/'sysroot';lib=sysroot/'usr/lib/aarch64-linux-gnu';llvm=sysroot/'usr/lib/llvm-19/lib'
 objs=[x['object'] for x in results]+[str(x) for x in (OUT/'support').glob('*.o')]
 glslang=list((OUT/'glslang').rglob('*.a'))
 cmd += ['VC_OBJECTS='+' '.join(objs),'VC_LIBS=-Wl,--start-group '+' '.join(map(str,glslang))+' -lc++ -lc++abi -lc++experimental -lm -ldl -lvulkan -l:libz.so.1 -Wl,--end-group',f'LDFLAGS=--sysroot={sysroot} -pthread -no-pie -Wl,--gc-sections,--wrap=read,--wrap=write,--wrap=memset -L{lib} -L{llvm} -Wl,-rpath-link,{lib} -Wl,-rpath-link,{llvm} -Wl,-Map={BUILD}/lift-host.map']
(OUT/'runtime-command.json').write_text(json.dumps(cmd,indent=2))
with (OUT/('runtime-objects.log' if '--objects-only' in __import__('sys').argv else 'runtime-build.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
print('runtime',r.returncode,flush=True)
raise SystemExit(r.returncode)
