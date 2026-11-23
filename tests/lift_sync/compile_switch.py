#!/usr/bin/env python3
"""Compile final libnx wrappers/subsystems (C and C++), scan ISA; no link/NRO."""
from pathlib import Path
import subprocess,sys,json,re,hashlib
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';reports=[]
variants=[(n,s/(n+'.c'),'gcc') for n in ['lift_sync','lift_heap','lift_equeue','lift_videoout','lift_render_job','lift_pm4_queue']]
variants += [('sdk-probe-c',r/'tests/lift_sync/switch_probe.c','gcc'),('sdk-probe-cpp',r/'tests/lift_sync/switch_probe.c','g++'),('render-cpp',s/'lift_render_job.c','g++')]
variants += [('spin-asm',s/'lift_spin_yield.S','gcc'),('thread-entry-asm',r/'runtime/bare/threads.S','gcc')]
variants += [('vc-'+n,s/(n+'.c'),'gcc') for n in ['lift_heap','lift_videoout','lift_videocore_bridge','lift_fast_libc','lift_render_job']]
for name,src,cc in variants:
 obj=out/(name+'.o');cmd=[prefix+cc,'-O2','-g','-ffunction-sections','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-I/opt/devkitpro/libnx/include','-I'+str(s),'-I'+str(r/'runtime/bare')]
 if name.startswith('vc-'):cmd+=['-DLIFT_VIDEOCORE']
 if cc=='g++':cmd+=['-std=gnu++17','-x','c++']
 cmd+=['-c',str(src),'-o',str(obj)]
 p=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'-build.log')).write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError('BUILD '+name)
 dis=subprocess.check_output([prefix+'objdump','-d',str(obj)],text=True);(out/(name+'.dis')).write_text(dis)
 forbidden={n:len(re.findall(r'\b'+n+r'\b',dis,re.I)) for n in ['axflag','xaflag','cntvct_el0','gcspr_el0','tpidr2_el0']};forbidden['mrs_tpidr_el0']=len(re.findall(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',dis,re.I));assert not any(forbidden.values()),(name,forbidden)
 undef=subprocess.check_output([prefix+'nm','-u',str(obj)],text=True);(out/(name+'-undefined.txt')).write_text(undef)
 if cc=='g++':assert not re.search(r'\b_Z\w*(?:mutex|condvar|svcSignal)',undef),undef
 reports.append(dict(name=name,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),command=cmd,forbidden=forbidden,undefined=undef))
 print(name,'PASS',flush=True)
(out/'manifest.json').write_text(json.dumps(reports,indent=2)+'\n')
