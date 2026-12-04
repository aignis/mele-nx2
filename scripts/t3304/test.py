"""Coordinator-only ARM64 bank. E3 CP/writer callbacks are controlled doubles."""
import io,tarfile,subprocess,json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3304';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3304');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
c=subprocess.check_output(G+['rev-parse','e1/t3304-phase-coordinator'],text=True).strip()
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'runtime/switch/source','tests/t3304'])))as t:t.extractall(S,filter='data')
units=['tests/t3304/bank.c']+['runtime/switch/source/'+n+'.c'for n in ['lift_capture_context','lift_off_bench','lift_autobench','lift_capture_exit']]
cmd=['aarch64-linux-gnu-gcc','-std=c11','-D_POSIX_C_SOURCE=200809L','-O2','-I'+str(S/'runtime/switch/source')]+[str(S/u)for u in units]+['-o',str(B/'bank')]
subprocess.run(cmd,check=True);rows=[]
for case in ['ok','early','transition-timeout','missing-C3','drain-timeout']:
 d=O/case;d.mkdir(exist_ok=True)
 import os
 env=dict(os.environ,BANK_OUT=str(d));r=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],env=env,capture_output=True,text=True)
 (d/'qemu.log').write_text(r.stdout+r.stderr);r.check_returncode();print(r.stdout,end='');rows.append(dict(case=case,status='PASS'))
(O/'bank.json').write_text(json.dumps(dict(commit=c,command=cmd,cases=rows,scope='Coordinator with controlled E3 callbacks; no claim of real CP tickets, transition interval discard or writer implementation.',sources={u:hashlib.sha256((S/u).read_bytes()).hexdigest()for u in units}),indent=2))
