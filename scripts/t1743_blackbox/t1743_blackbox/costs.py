"""Local cost only: real capture/forwarding, CPU Vulkan service double."""
from pathlib import Path
import subprocess,sys,json,shutil,statistics
S=Path(sys.argv[1]);W=Path('/tmp/me1-build/t1743-blackbox-tests');D=W/'source';O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/renderer-lab/blackbox/tests');B=json.loads((S/'scripts/t1749/inputs.json').read_text());vk='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include';rows=[]
for mode in ('baseline','candidate'):
 target=W/('bench-'+mode);target.mkdir(exist_ok=True)
 for p in D.iterdir():
  if p.is_file():shutil.copyfile(p,target/p.name)
 if mode=='baseline':
  for name in ('blackbox116.h','commands116.h','capture116.h'):
   f=next(f for f in B['files'].values() if f['project'] and Path(f['git_path']).name==name);shutil.copyfile(S/f['git_path'],target/name)
 shutil.copyfile(S/'scripts/t1743_blackbox/bench.cpp',target/'bench.cpp');exe=W/('bench-'+mode+'.exe');cmd=['g++','-std=c++23','-O2','-pthread','-I'+str(target),'-I'+vk,str(target/'bench.cpp'),'-o',str(exe)];p=subprocess.run(cmd,capture_output=True,text=True);(O/('bench-'+mode+'.build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];p=subprocess.run([str(exe)],capture_output=True,text=True);assert p.returncode==0,p.stderr;(O/('bench-'+mode+'.run.log')).write_text(p.stdout+p.stderr)
 for line in p.stdout.splitlines():
  trial,options,ns,dispatch,commands=map(int,line.split());assert dispatch==commands==(0 if mode=='candidate' and options==2 else 10000);rows.append(dict(mode=mode,trial=trial,options=options,ns=ns,dispatches=dispatch,command_records=commands,vulkan_forwards=10000))
report=dict(status='PASS',iterations_per_sample=10000,rows=rows,median_ns={mode+'-'+str(opt):statistics.median(r['ns'] for r in rows if r['mode']==mode and r['options']==opt) for mode in ('baseline','candidate') for opt in (0,2)},limits=['Host microbenchmark: one compute capture with eight bindings + copyBuffer + event + observation per iteration','Includes new mode checks and retained registry behavior; Vulkan service double only','No flush/GPU/game work and no global FPS/speedup estimate; timings depend on CPU contention'])
(O/'costs.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'},indent=2))
