"""Actual capture/profile/segments/breakdown/joint/frame/image/exit in ARM64 QEMU.
Only scene, presentation input and OS thread queries are controlled fixtures.
"""
import io,tarfile,subprocess,json,hashlib,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3453/producer';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3453/producer');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
c=subprocess.check_output(G+['rev-parse','entrega/3453-producer-wiring'],text=True).strip()
selected=json.loads((R/'out/t3350/final-objects.json').read_text());pins={}
units=['r0v3_capture.o','t3018_profile.o','t3039_cpu_sample.o','t3161_joint.o','t3187_frame.o','lift_session.o','lift_profile_integration.o']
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
for gp in ['scripts/t3453/provider.cpp','runtime/switch/source/lift_profile_integration.c','runtime/switch/source/lift_session.c','runtime/switch/source/lift_overlay.c','runtime/switch/source/lift_overlay.h','runtime/switch/source/lift_capture_exit.c','runtime/switch/source/lift_capture_exit.h','runtime/switch/source/lift_session.h']:
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));pins[gp]=c
for gp in ['runtime/switch/source/t2736/capture.cpp','runtime/switch/source/lift_capture_context.c','runtime/switch/source/lift_capture_context.h','runtime/switch/source/lift_off_bench.c','runtime/switch/source/lift_off_bench.h','runtime/switch/source/lift_autobench.c','runtime/switch/source/lift_autobench.h','scripts/t3453/producer.cpp','scripts/t3453/scene_adapter.c','runtime/switch/source/lift_scene_observe.c','runtime/switch/source/lift_scene_calibration_abi.h','runtime/switch/source/lift_scene_result.h','runtime/switch/source/t3187_frame.cpp','runtime/switch/source/t3318_clock.h','runtime/switch/source/t3161_joint.cpp','runtime/switch/source/t3161_joint.h','runtime/switch/source/lift_joint_capture.h','runtime/switch/source/t2736/cpu_sample.cpp','runtime/switch/source/t2736/segments.inc']:
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));pins[gp]=c
for gp in ['renderer/base133/layers/01/t3333_present_cuts.h','renderer/base133/layers/01/t3059_present.h','renderer/base133/layers/01/t8_frame_profile.h','renderer/switch_videocore/include/t8_diag_switches.h']:
 dest=S/gp;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));pins[gp]=c
# Coordinator source dependencies pinned to its accredited producer test.
for gp in []:
 (S/gp).write_bytes(subprocess.check_output(G+['show','78aeba31:'+gp]));pins[gp]='78aeba31'
probe=B/'exit_probe.c';probe.write_text('#include "'+str(S/'runtime/switch/source/lift_capture_exit.c')+'"\nvoid bank_counts(unsigned *e,unsigned*s,unsigned*f,unsigned*o){*e=atomic_load(&expected);*s=atomic_load(&started);*f=atomic_load(&finished);*o=atomic_load(&opened);}' )
C=[S/'runtime/switch/source'/(n+'.c')for n in ['lift_capture_context','lift_off_bench','lift_autobench','lift_scene_observe','lift_overlay','lift_session','lift_profile_integration']]+[probe,S/'scripts/t3453/scene_adapter.c']
CPP=[S/'runtime/switch/source/t2736'/n for n in ['capture.cpp','profile.cpp','cpu_sample.cpp']]+[S/'runtime/switch/source'/n for n in ['t3161_joint.cpp','t3187_frame.cpp']]+[S/'scripts/t3453/producer.cpp',S/'scripts/t3453/provider.cpp']
inc=['-I'+str(S/'runtime/switch/source'),'-I'+str(S/'renderer/base133/layers/01'),'-I'+str(S/'runtime/switch/profiler')];objects=[]
for i,src in enumerate(C+CPP):
 obj=B/(str(i)+'.o');objects.append(str(obj))
 cmd=['aarch64-linux-gnu-gcc','-std=c11','-D_GNU_SOURCE']if src in C else ['clang++-19','--target=aarch64-linux-gnu','-std=c++23','-nostdinc++','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13','-isystem','/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu/include/c++/13/aarch64-linux-gnu']
 p=subprocess.run(cmd+['-DLIFT_T73_SIX_CORE','-O1','-g','-pthread','-ffunction-sections','-fdata-sections']+inc+['-c',str(src),'-o',str(obj)],capture_output=True,text=True);(O/(str(i)+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
import os
natural=os.environ.get('T3324_NATURAL')=='1'
elf=B/('natural.elf'if natural else 'producer.elf');subprocess.run(['aarch64-linux-gnu-gcc','-pthread','-Wl,--gc-sections',*(['-Wl,--wrap=clock_gettime']if not natural else []),*objects,'/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a','-lm','-o',str(elf)],check=True)
shutil.copyfile(elf,O/'producer.arm64.elf')
(O/'binary.json').write_text(json.dumps(dict(commit=c,sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),path=str(O/'producer.arm64.elf'),scope='ARM64 QEMU bank, not NRO'),indent=2))
results=[]
for case,reason in {'complete':'complete','missing-C3':'joint_timeout_missing_tickets_or_C3','consumed-success':'complete','invalid-config':'arm_rejected','reject':'arm_rejected','bad-mode':'arm_rejected','unconsumed-timeout':'arm_request_not_consumed_timeout','no-admission-timeout':'joint_no_admission_timeout'}.items():
 import time
 d=B/(case+'-'+str(time.time_ns()));d.mkdir();saved=O/d.name
 p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(elf),case],cwd=d,capture_output=True,text=True,timeout=30)
 (d/'qemu.log').write_text(p.stdout+p.stderr);shutil.copytree(d,saved);assert p.returncode==0,(case,p.stderr[-3000:])
 run=Path(next(l[4:]for l in p.stdout.splitlines()if l.startswith('DIR=')));run=d/run
 lines=(run/'emergency.log').read_text().splitlines();control=[dict(item.split('=',1)for item in line.split()[1:])for line in lines if line.startswith('CAPTURE_CONTROL ')]
 final=control[-1];assert final['phase']=='5' and final['close_reason']==reason,(case,final)
 assert (final['acquisition_success']=='1')==(reason=='complete')
 assert any(x['event']=='arm_request'for x in control)
 results.append(dict(case=case,reason=reason,result=final,log=str(saved/run.relative_to(d)/'emergency.log')));print('PASS',case,reason,flush=True)
(O/'tests.json').write_text(json.dumps(dict(status='PASS',commit=c,cases=results,scope='Real session/SAMPLER and presentation-cut publication; controlled OS/GPU inputs; real capture.cpp request/poll/arm/r0v3_begin/admit and runtime T3436 coordinator; actual profile/segments/joint/frame/exit writers. T3350 scene/presentation/OS adapters; no NRO or physical run.'),indent=2))
(O/'sources.json').write_text(json.dumps({gp:dict(commit=rev,sha256=hashlib.sha256((S/gp).read_bytes()).hexdigest())for gp,rev in pins.items()},indent=2))
