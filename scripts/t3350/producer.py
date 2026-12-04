"""Actual capture/profile/segments/breakdown/joint/frame/image/exit in ARM64 QEMU.
Only scene, presentation input and OS thread queries are controlled fixtures.
"""
import io,tarfile,subprocess,json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3350/producer';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3350/producer');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
c=subprocess.check_output(G+['rev-parse','e2/t3350-closure'],text=True).strip()
selected=json.loads((R/'out/t3350/final-objects.json').read_text());pins={}
units=['r0v3_capture.o','t3018_profile.o','t3039_cpu_sample.o','t3161_joint.o','t3187_frame.o']
for row in selected['objects']:
 if row['member']not in units:continue
 rec=json.loads(Path(row['receipt']).read_text())
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git':continue
  gp=x['git_path'];dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',x['commit']+':'+gp]));pins[gp]=x['commit']
# Use the selected CPU ABI header last; older receipts contain the pre-scope shape.
row=next(x for x in selected['objects']if x['member']=='t3039_cpu_sample.o')
for x in json.loads(Path(row['receipt']).read_text())['headers']:
 if x.get('git_path','').endswith('t3039_sample.h'):
  gp=x['git_path'];(S/gp).write_bytes(subprocess.check_output(G+['show',x['commit']+':'+gp]));pins[gp]=x['commit']
for gp in ['runtime/switch/source/lift_capture_exit.c','runtime/switch/source/lift_capture_exit.h','runtime/switch/source/lift_session.h']:
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));pins[gp]=c
for gp in ['runtime/switch/source/t2736/capture.cpp','runtime/switch/source/lift_capture_context.c','runtime/switch/source/lift_capture_context.h','runtime/switch/source/lift_off_bench.c','runtime/switch/source/lift_off_bench.h','runtime/switch/source/lift_autobench.c','runtime/switch/source/lift_autobench.h','tests/t3350/producer.cpp','tests/t3350/scene_adapter.c','runtime/switch/source/lift_scene_observe.c','runtime/switch/source/lift_scene_calibration_abi.h','runtime/switch/source/lift_scene_result.h','runtime/switch/source/t3187_frame.cpp','runtime/switch/source/t3318_clock.h','runtime/switch/source/t3161_joint.cpp','runtime/switch/source/t3161_joint.h','runtime/switch/source/lift_joint_capture.h','runtime/switch/source/t2736/cpu_sample.cpp','runtime/switch/source/t2736/segments.inc']:
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));pins[gp]=c
# Coordinator source dependencies pinned to its accredited producer test.
for gp in []:
 (S/gp).write_bytes(subprocess.check_output(G+['show','78aeba31:'+gp]));pins[gp]='78aeba31'
probe=B/'exit_probe.c';probe.write_text('#include "'+str(S/'runtime/switch/source/lift_capture_exit.c')+'"\nvoid bank_counts(unsigned *e,unsigned*s,unsigned*f,unsigned*o){*e=atomic_load(&expected);*s=atomic_load(&started);*f=atomic_load(&finished);*o=atomic_load(&opened);}' )
C=[S/'runtime/switch/source'/(n+'.c')for n in ['lift_capture_context','lift_off_bench','lift_autobench','lift_scene_observe']]+[probe,S/'tests/t3350/scene_adapter.c']
CPP=[S/'runtime/switch/source/t2736'/n for n in ['capture.cpp','profile.cpp','cpu_sample.cpp']]+[S/'runtime/switch/source'/n for n in ['t3161_joint.cpp','t3187_frame.cpp']]+[S/'tests/t3350/producer.cpp','tests/t3350/scene_adapter.c','runtime/switch/source/lift_scene_observe.c','runtime/switch/source/lift_scene_calibration_abi.h','runtime/switch/source/lift_scene_result.h']
inc=['-I'+str(S/'runtime/switch/source'),'-I'+str(S/'renderer/base133/layers/01')];objects=[]
for i,src in enumerate(C+CPP):
 obj=B/(str(i)+'.o');objects.append(str(obj))
 cmd=['aarch64-linux-gnu-gcc','-std=c11','-D_GNU_SOURCE']if src in C else ['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu']
 p=subprocess.run(cmd+['-O1','-g','-pthread']+inc+['-c',str(src),'-o',str(obj)],capture_output=True,text=True);(O/(str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
import os
natural=os.environ.get('T3324_NATURAL')=='1'
elf=B/('natural.elf'if natural else 'producer.elf');subprocess.run(['aarch64-linux-gnu-gcc','-pthread',*(['-Wl,--wrap=clock_gettime']if not natural else []),*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(elf)],check=True)
for case in (['complete']if natural else ['complete']):
 import time
 d=O/(('natural-'if natural else '')+case+'-'+str(time.time_ns()));d.mkdir(exist_ok=True)
 p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(elf),case],cwd=d,capture_output=True,text=True,timeout=30);(d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];print('PASS',case,p.stdout,flush=True)
 counters=json.loads((d/'counters.json').read_text());assert [counters[k]for k in ['expected','started','finished','opened','finalize']]==[11,11,11,0,1]
 files=[x for x in d.iterdir()if x.name not in ['counters.json','qemu.log']and x.is_file()]
 if case=='complete':
  assert len(files)==13
  joint=[json.loads(l)for l in (d/'joint-main.jsonl').read_text().splitlines()];assert [x['cut']for x in joint if x['kind']=='cut']==[0,1,2,3]
  assert joint[-1]['post_done_cut'] and joint[-1]['done3_cut_count']==3
  cpu=json.loads(next(d.glob('*.cpu.json')).read_text());assert all(x['ticket']!=99 for x in cpu['observations'])
 (d/'inventory.json').write_text(json.dumps(dict(case=case,counters=counters,artifacts=[dict(path=str(x),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest())for x in files]),indent=2))
(O/'sources.json').write_text(json.dumps({gp:dict(commit=rev,sha256=hashlib.sha256((S/gp).read_bytes()).hexdigest())for gp,rev in pins.items()},indent=2))


