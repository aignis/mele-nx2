"""Compose independent OFF/ON Thor candidate retaining F1's 509 other inputs."""
import io
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile

R=Path('/mnt/v/masseffect/me1-sw2');C=sys.argv[1]
T=Path('/tmp/me1-build/t2087')/('thor-'+C[:8]);S=T/'source'
O=R/'out/t2087-light-bridge/thor';O.mkdir(parents=True,exist_ok=True);S.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts']))) as f:f.extractall(S,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
incs=['-I'+str(p) for p in [S/'runtime/switch/source',S/'runtime/switch/savedata',S/'runtime/bare',S/'runtime/bare/gnm',S/'scripts/t2039',Path('/home/icasula/e2-t1178-hle-thor/runtime/switch/source'),R/'out/codex-imports/final',R/'out/pd3-gen',R/'out/lift-gen']]
for n in ['lift_dispatch','lift_threads','sw_gnm_driver','sw_trampoline']:
 src=S/'runtime/switch/source'/(n+('.S' if n=='sw_trampoline' else '.c'))
 args=[]
 if n=='lift_threads':
  src=T/'lift_threads.c';spec=dict(name='Thor-HLE-scalar-block-only',script=dict(git_path='scripts/t2087/transform_threads.py',local_path=str(S/'scripts/t2087/transform_threads.py')),inputs=[dict(git_path=p,local_path=str(S/p)) for p in ['scripts/t2039/lift_threads.c','runtime/switch/source/lift_threads.c']],outputs=[str(src)],command=[sys.executable,str(S/'scripts/t2087/transform_threads.py'),str(S/'scripts/t2039/lift_threads.c'),str(S/'runtime/switch/source/lift_threads.c'),str(src)])
 elif n=='sw_gnm_driver':
  src=T/'sw_gnm_driver.c';spec=dict(name='Thor-effective-gnm-generation',script=dict(git_path='scripts/patch_pm4_driver.py',local_path=str(S/'scripts/patch_pm4_driver.py')),inputs=[dict(git_path=p,local_path=str(S/p)) for p in ['runtime/bare/gnm/gnm_driver.c','runtime/host/Makefile','runtime/host/host_timer_patch.sed']],outputs=[str(src)],command=['make','-C',str(S/'runtime/host'),'BUILD='+str(T),str(src)])
 if n in ['lift_threads','sw_gnm_driver']:
  sp=T/(n+'-transform.json');sp.write_text(json.dumps(spec));args=['--generated-source',str(src),'--transform-spec',str(sp)]
 else:args=['--source',str(src.relative_to(S))+'='+str(src)]
 obj=O/(n+'.o');dep=T/(n+'.d')
 cmd=['aarch64-linux-gnu-gcc','-g','-O2','-falign-functions=16','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_SERVICE_TEST','-DLIFT_LIGHT_GNM=1','-DLIFT_HLE_PROFILER_OFF=1','-ffunction-sections','-fdata-sections',*incs,'-c',str(src),'-o',str(obj),'-MMD','-MF',str(dep)]
 if n=='sw_gnm_driver':cmd+=['-mgeneral-regs-only','-fno-tree-loop-distribute-patterns','-fno-strict-aliasing']
 wrapped=[sys.executable,str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(O/(n+'.receipt.json')),'--source-repo',str(R),'--source-commit',C,*args,'--depfile',str(dep),'--depfile-repo-root',str(S),'--',*cmd]
 p=subprocess.run(wrapped,cwd=T,capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr)
 if p.returncode:raise SystemExit(p.stdout+p.stderr)
 receipt=json.loads((O/(n+'.receipt.json')).read_text())
 for x in receipt['sources']+receipt['headers']:
  if x.get('origin')!='generated':assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
 print('PASS_LINUX_COMPILE',n,flush=True)
m=json.loads((R/'out/t2048-thor-f1/manifest.json').read_text())
expected={x['path']:x['sha256'] for x in m['retained_inputs']}
cmd=[];inputs=[];replaced=[]
for p in m['link_command']:
 q=p
 if p.endswith(('.o','.a')):
  if p in expected:assert sha(p)==expected[p],p
  if Path(p).name in ['lift_dispatch.o','lift_threads.o','sw_gnm_driver.o','sw_trampoline.o']:
   q=str(O/Path(p).name);replaced.append(dict(previous=p,selected=q,sha256=sha(q)))
  inputs.append(dict(path=q,sha256=sha(q)))
 cmd.append(q)
assert len(replaced)==4
exe=O/'lift-host-thor-light-gnm';assert not exe.exists()
cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr)
assert p.returncode==0,p.stderr[-3000:]
def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
s=syms(exe);old=syms(Path(m['binary']['path']))
for x in m['application_probes']+m['task_probes']:
 x['host_pc']=hex(s[x['symbol']]+int(x['host_pc'],16)-old[x['symbol']])
x=m['ret_probe'];x['host_pc']=hex(s[x['success_symbol']]+0x11c);x['success_host_pc']=hex(s[x['success_symbol']])
m.update(task='T2087',source_commit=C,binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=inputs,link_command=cmd,replacements=replaced)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
print('LINKED_CANDIDATE_NOT_RUN',m['binary'],flush=True)
