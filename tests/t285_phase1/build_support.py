#!/usr/bin/env python3
from pathlib import Path
import subprocess,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t285';D=OUT/'support';D.mkdir(exist_ok=True);UP=Path('/home/icasula/e3-t5-f952-20261123/upstream');results=[]
for source in (UP/'externals/miniz').glob('*.c'):
 obj=D/(source.name+'.o');cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(OUT/'sysroot'),'-O2','-ffunction-sections','-fdata-sections','-I'+str(source.parent),'-I'+str(UP.parent/'build/externals/miniz'),'-c',str(source),'-o',str(obj)]
 with (D/(source.name+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(command=cmd,object=str(obj),rc=r.returncode));print(source.name,r.returncode,flush=True)
flags=json.loads((OUT/'flags.json').read_text())
for source in (UP/'externals/spdlog/src').rglob('*.cpp'):
 if source.name in ['os_windows.cpp','wincolor_sink.cpp']:continue
 obj=D/(source.name+'.o');cmd=['/usr/bin/clang++-19',*flags,'-c',str(source),'-o',str(obj)]
 with (D/(source.name+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 results.append(dict(command=cmd,object=str(obj),rc=r.returncode));print(source.name,r.returncode,flush=True)
(D/'results.json').write_text(json.dumps(results,indent=2));assert all(x['rc']==0 for x in results)
