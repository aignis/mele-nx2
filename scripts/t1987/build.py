"""Compile only the five T1987 units with F0 flags and T1658 receipts. No link."""
from pathlib import Path
import subprocess,shlex,json,os,sys,hashlib,tarfile,io
root=Path('/mnt/v/masseffect/wt-e1-plan-runtime'); canonical=Path('/mnt/v/masseffect/me1-sw2');out=canonical/'out/t1987-hle-routing';tmp=Path('/tmp/me1-build/t1987');out.mkdir(parents=True,exist_ok=True);tmp.mkdir(parents=True,exist_ok=True)
commit=sys.argv[1]
os.environ['GIT_DIR']=str(canonical/'.git/worktrees/wt-e1-plan-runtime');os.environ['GIT_WORK_TREE']=str(root)
snapshot=tmp/('source-'+commit[:8]);snapshot.mkdir(exist_ok=True)
archive=subprocess.check_output(['git','archive',commit,'runtime'],cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(snapshot,filter='data')
out=out/'objects'/commit[:8];out.mkdir(parents=True,exist_ok=True)
frozen='/tmp/me1-build/t1958/final-src';here=root/'scripts/t1987'
units=json.loads((canonical/'out/t1958-rebuild/replay-plan.json').read_text())['units']; results=[]
for u in units:
 if u['unit'] not in ['sw_libc_shims.o','lift_dispatch.o','lift_heap.o','lift_videoout.o','lift_equeue.o']:continue
 line=next(x for x in u['command'].splitlines() if x.startswith('aarch64-none-elf-gcc '));cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 for i,x in enumerate(cmd):
  for suffix in ['/runtime/switch/source','/runtime/bare','/runtime/switch/savedata','/runtime/switch/profiler']:
   if x=='-I'+frozen+suffix:cmd[i]='-I'+str(snapshot)+suffix
 src=Path(cmd[cmd.index('-c')+1].replace(frozen,str(snapshot)));cmd[cmd.index('-c')+1]=str(src)
 obj=out/u['unit'];dep=tmp/(u['unit']+'.d');cmd[cmd.index('-o')+1]=str(obj)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dep)
 else:cmd+=['-MF',str(dep)]
 cmd+=['-fstack-usage']
 wrapped=[sys.executable,str(here/'compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(out/(u['unit']+'.receipt.json')),'--source-repo',str(root),'--source-commit',commit,'--source',str(src.relative_to(snapshot))+'='+str(src),'--depfile',str(dep),'--depfile-repo-root',str(snapshot),'--',*cmd]
 p=subprocess.run(wrapped,cwd=u['cwd'],capture_output=True,text=True);(out/(u['unit']+'.log')).write_text(p.stdout+p.stderr);print(u['unit'],p.returncode,flush=True)
 if p.returncode: print((p.stdout+p.stderr)[-3000:]);sys.exit(p.returncode)
 receipt=json.loads((out/(u['unit']+'.receipt.json')).read_text())
 for entry in receipt['sources']+receipt['headers']:
  assert entry['git_blob_sha256']==entry['sha256_before']==entry['sha256_after'],entry['local_path']
 results.append({'object':u['unit'],'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'receipt':str(out/(u['unit']+'.receipt.json'))})
(out/'objects.json').write_text(json.dumps({'commit':commit,'objects':results},indent=2));print('PASS five Switch objects')
