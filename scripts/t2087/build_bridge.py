"""Compile changed runtime objects with effective Switch flags and receipts."""
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile

root=Path('/mnt/v/masseffect/me1-sw2')
commit=sys.argv[1]
tmp=Path('/tmp/me1-build/t2087')/commit[:8]
snapshot=tmp/'source'
out=root/'out/t2087-light-bridge'/commit[:8]
snapshot.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
archive=subprocess.check_output(['git','archive',commit,'runtime','scripts'],cwd=root)
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:tar.extractall(snapshot,filter='data')
units=json.loads((root/'out/t1958-rebuild/replay-plan.json').read_text())['units']
frozen='/tmp/me1-build/t1958/final-src'
for u in units:
 if u['unit'] not in ['lift_dispatch.o','lift_threads.o','sw_trampoline.o']:continue
 line=next(x for x in u['command'].splitlines() if x.startswith('aarch64-none-elf-gcc '))
 cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 for i,x in enumerate(cmd):
  for suffix in ['/runtime/switch/source','/runtime/bare','/runtime/switch/savedata','/runtime/switch/profiler']:
   if x=='-I'+frozen+suffix:cmd[i]='-I'+str(snapshot)+suffix
 src=Path(cmd[cmd.index('-c')+1].replace(frozen,str(snapshot)))
 cmd[cmd.index('-c')+1]=str(src)
 obj=out/u['unit'];dep=tmp/(u['unit']+'.d');cmd[cmd.index('-o')+1]=str(obj)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(dep)
 else:cmd+=['-MF',str(dep)]
 cmd+=['-DLIFT_LIGHT_GNM=1']
 wrapper=[sys.executable,str(snapshot/'scripts/t1987/compile_with_receipt.py'),
          '--object',str(obj),'--output-receipt',str(out/(u['unit']+'.receipt.json')),
          '--source-repo',str(root),'--source-commit',commit,
          '--source',str(src.relative_to(snapshot))+'='+str(src),
          '--depfile',str(dep),'--depfile-repo-root',str(snapshot),'--',*cmd]
 p=subprocess.run(wrapper,cwd=u['cwd'],capture_output=True,text=True)
 (out/(u['unit']+'.log')).write_text(p.stdout+p.stderr)
 if p.returncode:raise SystemExit(p.stdout+p.stderr)
 receipt=json.loads((out/(u['unit']+'.receipt.json')).read_text())
 for entry in receipt['sources']+receipt['headers']:
  if entry.get('origin')!='generated':assert entry['git_blob_sha256']==entry['sha256_before']==entry['sha256_after'],entry['local_path']
 print('PASS_COMPILE_SOURCE_BLOBS',u['unit'],flush=True)
