#!/usr/bin/env python3
"""Real subsystem locks, nested callbacks and monotonic condvars on host/AArch64."""
from pathlib import Path
import argparse,subprocess,json,hashlib,time,resource
p=argparse.ArgumentParser();p.add_argument('output',type=Path);p.add_argument('--arch',choices=['host','aarch64','all'],default='all');p.add_argument('--wait-free',action='store_true');a=p.parse_args()
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
r=Path(__file__).resolve().parents[2];s=r/'runtime/switch/source';out=a.output;out.mkdir(parents=True,exist_ok=False)
base=['lift_sync'];variants={
 'mutex_cond':[r/'tests/lift_sync/mutex_cond.c',s/'lift_sync.c'],
 'subsystems':[r/'tests/lift_sync/subsystems.c']+[s/(n+'.c') for n in base+['lift_heap','lift_heap_core','lift_equeue','lift_videoout','lift_render_job','lift_pm4_queue']],
 'videoout':[r/'runtime/switch/test/test_videoout.c',s/'lift_videoout.c',s/'lift_sync.c'],
 'equeue':[r/'runtime/switch/test/test_equeue.c',s/'lift_equeue.c',s/'lift_videoout.c',s/'lift_sync.c'],
 'pm4':[r/'runtime/switch/test/test_pm4_queue.c',s/'lift_pm4_queue.c',s/'lift_sync.c'],
 'render_job':[r/'runtime/switch/test/test_render_job.c',s/'lift_render_job.c',s/'lift_sync.c']}
# A retained pm4 mutex at the yield point must be caught before scheduler reentry.
legacy=(s/'lift_pm4_queue.c').read_text();old='lift_mutex_unlock(&g_pm4_lock); lift_sync_assert_unlocked();\n                    me1_yield();\n                    lift_mutex_lock(&g_pm4_lock);'
assert legacy.count(old)==1
(out/'retained-pm4.c').write_text(legacy.replace(old,'lift_sync_assert_unlocked();\n                    me1_yield();'))
variants['negative-retained-pm4']=[r/'tests/lift_sync/subsystems.c',out/'retained-pm4.c']+[s/(n+'.c') for n in base+['lift_heap','lift_heap_core','lift_equeue','lift_videoout','lift_render_job']]
heap=(s/'lift_heap.c').read_text();old='return __atomic_load_n(&g_published_top,__ATOMIC_ACQUIRE);'
assert heap.count(old)==1
(out/'retained-heap-top.c').write_text(heap.replace(old,'lift_mutex_lock(&g_heap_lock); uint64_t top=g_ready ? g_heap.top : 0; lift_mutex_unlock(&g_heap_lock); return top;'))
variants['negative-retained-heap-top']=[r/'tests/lift_sync/subsystems.c',out/'retained-heap-top.c']+[s/(n+'.c') for n in base+['lift_heap_core','lift_equeue','lift_videoout','lift_render_job','lift_pm4_queue']]
old=' lift_mutex_unlock(&g_heap_lock);\n heap_notify_flush(&notes);'
assert heap.count(old)==4
(out/'retained-heap-notify.c').write_text(heap.replace(old,' heap_notify_flush(&notes);\n lift_mutex_unlock(&g_heap_lock);'))
variants['negative-retained-heap-notify']=[r/'tests/lift_sync/subsystems.c',out/'retained-heap-notify.c']+[s/(n+'.c') for n in base+['lift_heap_core','lift_equeue','lift_videoout','lift_render_job','lift_pm4_queue']]
reports=[]
for arch in (['host','aarch64'] if a.arch=='all' else [a.arch]):
 if arch=='aarch64':
  while True:
   probe=subprocess.run(['pgrep','-x','qemu-aarch64-st'],capture_output=True,text=True)
   if probe.returncode==1:break
   if not a.wait_free or probe.returncode!=0:raise RuntimeError('QEMU_BUSY '+probe.stdout)
   time.sleep(3)
 for name,files in variants.items():
  exe=out/(arch+'-'+name);cmd=[('gcc' if arch=='host' else 'aarch64-linux-gnu-gcc'),'-pthread','-O2','-g','-DLIFT_SYNC_CHECKS','-DME1_HOST_BENCH','-I'+str(s),'-I'+str(r/'runtime/bare')]
  if arch=='aarch64':cmd+=['-static','-no-pie']
  if name in ('videoout','equeue'):cmd+=['-DLIFT_VIDEOOUT_TEST']
  if name=='pm4':cmd+=['-DLIFT_PM4_TEST']
  cmd+=list(map(str,files))+['-o',str(exe)]
  p=subprocess.run(cmd,cwd=out,capture_output=True,text=True);(out/(exe.name+'-build.log')).write_text(p.stdout+p.stderr)
  if p.returncode:raise RuntimeError('BUILD '+exe.name)
  for arg in ([None,'rank','yield','cond'] if name=='mutex_cond' else [None]):
   run=(['qemu-aarch64-static','-cpu','max'] if arch=='aarch64' else [])+[str(exe)]+([arg] if arg else [])
   negative=arg is not None or name.startswith('negative-')
   started=time.monotonic()
   p=subprocess.run(run,cwd=out,capture_output=True,text=True,timeout=120 if negative else 30)
   tag=exe.name+('-'+arg if arg else '');(out/(tag+'.log')).write_text(p.stdout+p.stderr)
   assert p.returncode in ((-6,134) if negative else (0,)),(tag,p.returncode,p.stdout,p.stderr)
   reports.append(dict(name=tag,rc=p.returncode,expected='SIGABRT' if negative else 0,elapsed_seconds=time.monotonic()-started,watchdog_seconds=120 if negative else 30,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),compile=cmd,run=run))
   print(tag,'PASS',p.returncode,flush=True)
(out/'results.json').write_text(json.dumps(reports,indent=2)+'\n')
