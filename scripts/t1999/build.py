"""Compile the five T1999 units with F0 flags and T1658 receipts. No link."""
from pathlib import Path
import subprocess,shlex,json,os,sys,hashlib,tarfile,io
canonical=Path('/mnt/v/masseffect/me1-sw2');root=canonical;out=canonical/'out/t1999-terminal-counters';tmp=Path('/tmp/me1-build/t1999');out.mkdir(parents=True,exist_ok=True);tmp.mkdir(parents=True,exist_ok=True)
commit=sys.argv[1]
os.environ['GIT_DIR']=str(canonical/'.git');os.environ['GIT_WORK_TREE']=str(root)
snapshot=tmp/('source-'+commit[:8]);snapshot.mkdir(exist_ok=True)
archive=subprocess.check_output(['git','archive',commit,'runtime','scripts','tools'],cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(snapshot,filter='data')
out=out/'objects'/commit[:8];out.mkdir(parents=True,exist_ok=True)
frozen='/tmp/me1-build/t1958/final-src';here=Path(__file__).resolve().parent
units=json.loads((canonical/'out/t1958-rebuild/replay-plan.json').read_text())['units']; results=[]
for u in units:
 if u['unit'] not in ['lift_dispatch.o','sw_trampoline.o','lift_nro_io.o','runtime_lift.o','dispatch_gen.o']:continue
 line=next(x for x in u['command'].splitlines() if x.startswith('aarch64-none-elf-gcc '));cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 for i,x in enumerate(cmd):
  for suffix in ['/runtime/switch/source','/runtime/bare','/runtime/switch/savedata','/runtime/switch/profiler']:
   if x=='-I'+frozen+suffix:cmd[i]='-I'+str(snapshot)+suffix
 extra=[]
 if u['unit']=='dispatch_gen.o':
  src=tmp/'dispatch_gen_patched.c'
  spec={'name':'sealed-table-T1999','script':{'git_path':'scripts/patch_dispatch_counter.py','local_path':str(snapshot/'scripts/patch_dispatch_counter.py')},'inputs':[{'local_path':frozen+'/out/lift-gen/dispatch_gen.c'},{'git_path':'scripts/t1999/transform.py','local_path':str(snapshot/'scripts/t1999/transform.py')}], 'outputs':[str(src)], 'command':[sys.executable,str(snapshot/'scripts/t1999/transform.py'),str(snapshot/'scripts/patch_dispatch_counter.py'),frozen+'/out/lift-gen/dispatch_gen.c',str(src)]}
  sp=tmp/'transform.json';sp.write_text(json.dumps(spec));extra=['--generated-source',str(src),'--transform-spec',str(sp)]
 else:
  src=Path(cmd[cmd.index('-c')+1].replace(frozen,str(snapshot)))
  extra=['--source',str(src.relative_to(snapshot))+'='+str(src)]
 cmd[cmd.index('-c')+1]=str(src)
 obj=out/u['unit'];dep=tmp/(u['unit']+'.d');cmd[cmd.index('-o')+1]=str(obj)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dep)
 else:cmd+=['-MF',str(dep)]
 cmd+=['-fstack-usage']
 wrapped=[sys.executable,str(snapshot/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(out/(u['unit']+'.receipt.json')),'--source-repo',str(root),'--source-commit',commit,*extra,'--depfile',str(dep),'--depfile-repo-root',str(snapshot),'--',*cmd]
 p=subprocess.run(wrapped,cwd=u['cwd'],capture_output=True,text=True);(out/(u['unit']+'.log')).write_text(p.stdout+p.stderr);print(u['unit'],p.returncode,flush=True)
 if p.returncode: print((p.stdout+p.stderr)[-3000:]);sys.exit(p.returncode)
 receipt=json.loads((out/(u['unit']+'.receipt.json')).read_text())
 for entry in receipt['sources']+receipt['headers']:
  if entry.get('origin')!='generated': assert entry['git_blob_sha256']==entry['sha256_before']==entry['sha256_after'],entry['local_path']
 results.append({'object':u['unit'],'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'receipt':str(out/(u['unit']+'.receipt.json'))})
(out/'objects.json').write_text(json.dumps({'commit':commit,'objects':results},indent=2));print('PASS five Switch objects')
