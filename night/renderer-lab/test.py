from pathlib import Path
import subprocess,json,time
L=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-lab');D=L/'source';W=Path('/tmp/me1-build/t1745-lab-tests');W.mkdir(exist_ok=True)
results=[]
for src in ['state_test.cpp','forwarding.cpp']:
 for mode in ['plain','sanitized']:
  cmd=['g++','-std=c++23','-O1','-g','-pthread','-I'+str(L/'frozen/backend.cpp.o'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include','-DVULKAN_HPP_NO_STRUCT_CONSTRUCTORS',str(D/src),'-o',str(W/(src+mode))]
  if mode=='sanitized':cmd+=['-fsanitize=address,undefined','-fno-omit-frame-pointer']
  p=subprocess.run(cmd,capture_output=True,text=True);(W/(src+mode+'.build.log')).write_text(p.stderr);assert p.returncode==0,p.stderr[-3000:]
  q=subprocess.run([str(W/(src+mode))],capture_output=True,text=True,timeout=60);(W/(src+mode+'.run.log')).write_text(q.stdout+q.stderr);assert q.returncode==0,q.stderr
  results.append(dict(source=src,mode=mode,command=cmd,passed=True,stdout=q.stdout));print('PASS',src,mode,flush=True)
(L/'lab-tests.json').write_text(json.dumps(results,indent=2))
