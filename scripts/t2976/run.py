from pathlib import Path
import subprocess,json,hashlib,shutil,importlib.util,fcntl,argparse,resource
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
out=a.out;out.mkdir(parents=True,exist_ok=False)
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2966-v1';proof=json.loads((prior/'receipt.json').read_text());s=out/'source';shutil.copytree(prior/'source',s)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in proof['inputs'].items():assert sha(s/n)==h,n
original=dict(proof['inputs']);git=['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2']
blob=lambda c,p:subprocess.check_output([*git,'show',c+':'+p])
assert blob('7486e6c3','tests/t2966/bank.cpp')==(s/'tests/t2966/bank.cpp').read_bytes()
(s/'runtime/cpp/emitted_step.h').write_bytes(blob(a.commit,'runtime/cpp/emitted_step.h'))
raw=blob('4f43876f','scripts/t2915/emit.py')
# Preserve observer entry at 24b23. Other stops are already control-transfer
# boundaries in the existing terminal-inclusive lowering.
raw=raw.replace(b'target=int(m[1],16)',b'target=int(m[1],16)\n  if target==0x24b23:continue')
(s/'emit.py').write_bytes(raw)
spec=importlib.util.spec_from_file_location('emit',s/'emit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
candidate,stats=mod.emit((s/'tree.cpp').read_text());(s/'candidate.cpp').write_text(candidate)
(s/'contract.h').write_text('#pragma once\n#include "machine.h"\ninline void t2893_dispatch(){}\n')
bank=(s/'tests/t2966/bank.cpp').read_text();extra=blob(a.commit,'scripts/t2976/checkpoints.inc').decode()
bank=bank.replace('static bool step(',extra+'\nstatic bool step(')
bank=bank.replace('bool ok=dispatch_emitted(e,c,tree_step);',"""bool ok;
#ifdef BLOCK_MODE
 ok=dispatch_emitted(e,c,candidate_budget);
#else
 ok=dispatch_emitted(e,c,tree_step);
#endif""")
bank=bank.replace('continuous=true;Executor e{c,step,resolve,provider,nullptr};','continuous=true;Executor e{c,step,resolve,provider,observe};')
# Snapshot every common run_until boundary, before its existing assertions.
import re
bank=re.sub(r'e.run_until\(([^;]+)\);',r'e.run_until(\1);checkpoint(e,c);',bank)
(s/'bank.cpp').write_text(bank)
build=Path('/tmp/me1-build/t2976')/out.name;build.mkdir(parents=True,exist_ok=False)
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/name).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.stderr[-4000:]);return r
oldsource=str(prior/'source');oldbuild='/tmp/me1-build/t2966/t2966-v1'
for i,cmd in enumerate(proof['commands'][:-1]):
 cmd=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)) for x in cmd];run(cmd,'compile-'+str(i)+'.log')
link=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)).replace(str(prior/'qemu.elf'),str(out/'instruction.elf')) for x in proof['commands'][-1]]
link=[str(s/'bank.cpp') if x==str(s/'tests/t2966/bank.cpp') else x for x in link];link.insert(-2,str(s/'candidate.cpp'));run(link,'instruction-link.log')
block=[x.replace(str(out/'instruction.elf'),str(out/'block.elf')) for x in link];block.insert(1,'-DBLOCK_MODE');run(block,'block-link.log')
logs={};runs=[];first=None
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for hz in [16777219,1000000000]:
  for mode in ['instruction','block']:
   cmd=['qemu-aarch64-static','-cpu','max',str(out/(mode+'.elf')),'entry',str(prior/'relocations.bin'),str(hz)]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);name=f'{mode}-{hz}.log';(out/name).write_text(r.stdout+r.stderr)
   rows=[l for l in r.stdout.splitlines() if not l.startswith('TAIL_STEP ')]
   logs[mode,hz]=rows;runs.append(dict(mode=mode,hz=hz,returncode=r.returncode,log=name,sha256=sha(out/name)))
   if r.returncode and first is None:first=dict(mode=mode,hz=hz,reason='process failure',tail=rows[-3:],stderr=r.stderr)
  lhs,rhs=logs['instruction',hz],logs['block',hz]
  if lhs!=rhs and first is None:
   i=next((i for i,(l,r) in enumerate(zip(lhs,rhs)) if l!=r),min(len(lhs),len(rhs)))
   first=dict(hz=hz,row=i,instruction=lhs[i:i+1],block=rhs[i:i+1])
  if first:break
  assert any(l.startswith('T2966_PASS') for l in rhs)
  expected=next(l for l in (prior/f'entry-{hz}.log').read_text().splitlines() if l.startswith('FACTORS '))
  assert expected in rhs
for n in ['instruction','block']:
 (out/(n+'-trace.txt')).write_text('\n'.join(l for hz in [16777219,1000000000] for l in logs.get((n,hz),[]))+'\n')
inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
receipt=dict(task='T2976',status='FIRST_DISAGREEMENT' if first else 'PASS_CONTINUOUS_BLOCK_PARITY',commit=a.commit,origin='T2966/7486e6c3, out/t2966-v1',header_origin='T2969/500737d1',original_inputs=original,compiled=inputs,emitter=dict(commit='4f43876f',transformation='one explicit observer boundary at 24b23',stats=stats),commands=commands,runs=runs,first_disagreement=first,binaries={m:sha(out/(m+'.elf')) for m in ['instruction','block']},limits=['QEMU only; no Switch or performance claim.','T2966 fixtures and providers unchanged, zero executed callbacks and three pending registrations.','Observer split at 24b23 preserves existing directed tail assertion.','All stack bytes 2fae000..2fb0000 compared at common run_until boundaries; HLE observer includes remaining quota.'])
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],first=first,stats=stats)))
