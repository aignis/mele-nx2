from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2]
DEFAULT=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project/runtime/bare/libc_shims.c')
BASE_SHA='31c211dfd72bf6afe6b279058f422c35d08744147e95a9489718d8685a0c3e8f'
assert hashlib.sha256(DEFAULT.read_bytes()).hexdigest()==BASE_SHA
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--shim',type=Path,default=DEFAULT);p.add_argument('--out',type=Path,default=R/'out/t981/baseline');p.add_argument('--support-project',type=Path,default=DEFAULT.parents[2]);a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
s=a.shim.read_text(encoding='utf-8-sig')
# Same verbatim section-extraction pattern as tests/t63/run.py; no production file writes.
helpers=s[s.index('#define SYNC_MAX'):s.index('/* ---- wide printf')]
start=s.index('    if (str_pref(name, "scePthreadMutex")')
end=s.index('    /* --- P-AUDIT',start)
dispatch=s[start:end]
(a.out/'sync_helpers.inc').write_text(helpers)
(a.out/'sync_dispatch.inc').write_text(dispatch)
src=a.support_project/'runtime/switch/source'
cmd=['gcc','-std=gnu11','-O1','-g','-pthread','-D_GNU_SOURCE','-DLIFT_SYNC_CHECKS','-I'+str(a.out),'-I'+str(a.support_project/'runtime/bare'),'-I'+str(src),str(R/'tests/t981/conditions.c'),str(src/'lift_sync.c'),'-o',str(a.out/'conditions')]
with (a.out/'build.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
report=dict(shim=str(a.shim),shim_sha256=sha(a.shim),baseline_sha256=BASE_SHA,commands=[cmd],support_sha256={n:sha(src/n) for n in ['lift_sync.h','lift_sync.c','lift_service_owner.h']},runs=[])
for i in range(3):
 v=subprocess.run([str(a.out/'conditions')],capture_output=True,text=True,timeout=12)
 (a.out/('run'+str(i)+'.log')).write_text(v.stdout+v.stderr)
 report['runs'].append(dict(index=i,returncode=v.returncode,stdout=v.stdout));assert v.returncode==0,v.stdout+v.stderr
# Verbatim production semaphore core and HLE result/writeback adapters.
threads=src/'lift_threads.c';t=threads.read_text()
(a.out/'sema_core.inc').write_text(t[t.index('#define SEMA_MAX'):t.index('/* Generic read-loop',t.index('#define SEMA_MAX'))])
begin=s.index('    if (str_eq(name, "sceKernelCancelSema"))')
stop=s.index('    if (str_eq(name, "sceKernelIsProspero"))',begin)
delete=next(l for l in s.splitlines() if l.strip().startswith('if (str_eq(name, "sceKernelDeleteSema"))'))
(a.out/'sema_hle.inc').write_text(s[begin:stop]+delete)
cmd2=cmd.copy();cmd2[cmd2.index(str(R/'tests/t981/conditions.c'))]=str(R/'tests/t981/semaphores.c');cmd2[-1]=str(a.out/'semaphores')
with (a.out/'sema-build.log').open('w') as f:subprocess.run(cmd2,stdout=f,stderr=subprocess.STDOUT,check=True)
report['commands'].append(cmd2);report['semaphore_source_sha256']=sha(threads)
for i in range(3):
 v=subprocess.run([str(a.out/'semaphores')],capture_output=True,text=True,timeout=12)
 (a.out/('sema-run'+str(i)+'.log')).write_text(v.stdout+v.stderr)
 report['runs'].append(dict(kind='semaphore',index=i,returncode=v.returncode,stdout=v.stdout));assert v.returncode==0,v.stdout+v.stderr
report['status']='PASS'
(a.out/'receipt.json').write_text(json.dumps(report,indent=2)+chr(10))
print(json.dumps(dict(status='PASS',shim_sha256=report['shim_sha256'],runs=6)))
