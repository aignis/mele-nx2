from pathlib import Path
import subprocess,json,hashlib,shutil,importlib.util,fcntl,argparse,resource
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--commit',required=True);a=p.parse_args();resource.setrlimit(resource.RLIMIT_CORE,(0,0))
out=a.out;out.mkdir(parents=True,exist_ok=False)
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2966-v1';proof=json.loads((prior/'receipt.json').read_text());s=out/'source';shutil.copytree(prior/'source',s)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in proof['inputs'].items():assert sha(s/n)==h,n
original=dict(proof['inputs']);git=['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2']
blob=lambda c,p:subprocess.check_output([*git,'show',c+':'+p])
assert Path(__file__).read_bytes()==blob(a.commit,'scripts/t2979/run.py')
assert blob('7486e6c3','tests/t2966/bank.cpp')==(s/'tests/t2966/bank.cpp').read_bytes()
(s/'runtime/cpp/emitted_step.h').write_bytes(blob(a.commit,'runtime/cpp/emitted_step.h'))
raw=blob('4f43876f','scripts/t2915/emit.py')
# Derive observation boundaries from the preserved bank, not a PC list.
import re
fixture=(s/'tests/t2966/bank.cpp').read_text()
step_source=fixture[fixture.index('static bool step('):fixture.index('static AtexitRegistry')]
observers=sorted({int(x,16) for x in re.findall(r'if\(c\.rip==(0x[0-9a-f]+)\)',step_source)})
assert observers
raw=raw.replace(b'target=int(m[1],16)',('target=int(m[1],16)\n  if target in '+repr(observers)+':continue').encode())
# Export the emitter's own graph; this does not change emitted instructions.
needle=b" return '\\n'.join(out)"
assert raw.count(needle)==1
raw=raw.replace(needle,b" globals()['cfg_bodies']=bodies;globals()['cfg_normal']=normal\n"+needle)
(s/'emit.py').write_bytes(raw)
spec=importlib.util.spec_from_file_location('emit',s/'emit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
candidate,stats=mod.emit((s/'tree.cpp').read_text());(s/'candidate.cpp').write_text(candidate)
assert mod.emit((s/'tree.cpp').read_text())[0]==candidate
baseline=root/'out/t2976';bp=json.loads((baseline/'receipt.json').read_text())
assert sha(baseline/'source/candidate.cpp')==bp['compiled']['candidate.cpp']
assert (s/'candidate.cpp').read_bytes()==(baseline/'source/candidate.cpp').read_bytes()
graph=[]
for pc,body in mod.cfg_bodies.items():
 chain=[pc]
 while chain[-1] in mod.cfg_normal:chain.append(mod.cfg_normal[chain[-1]][0])
 graph.append(dict(pc=hex(pc),linear_target=hex(mod.cfg_normal[pc][0]) if pc in mod.cfg_normal else None,block_if_budget_sufficient=[hex(x) for x in chain],emitted_constant_targets=sorted(set(re.findall(r'(?:ctx->rip\s*=|call_target\s*=)\s*(0x[0-9a-f]+)ULL',body)))))
(out/'cfg.json').write_text(json.dumps(dict(source_sha256=sha(s/'tree.cpp'),emitter_sha256=sha(s/'emit.py'),observer_entries=[hex(x) for x in observers],nodes=graph,notes='Emitter-derived linear edges and terminal-inclusive chains. Constant targets are conservative and may include unreachable emitted fallthroughs; indirect targets resolved at runtime.'),indent=2)+'\n')
(s/'contract.h').write_text('#pragma once\n#include "machine.h"\ninline void t2893_dispatch(){}\n')
bank=(s/'tests/t2966/bank.cpp').read_text();extra=blob(a.commit,'scripts/t2979/checkpoints.inc').decode()
bank=bank.replace('static bool step(',extra+'\nstatic bool step(')
bank=bank.replace('bool ok=dispatch_emitted(e,c,tree_step);','const auto start_pc=c.rip;const unsigned before_quota=e.quota;bool ok=dispatch_emitted(e,c,tree_step);')
bank=bank.replace('const auto start_pc=c.rip;const unsigned before_quota=e.quota;bool ok=dispatch_emitted(e,c,tree_step);',"""const auto start_pc=c.rip;const unsigned before_quota=e.quota;bool ok;
#ifdef BLOCK_MODE
 ok=dispatch_emitted(e,c,candidate_budget);
#else
 ok=dispatch_emitted(e,c,tree_step);
#endif""")
bank=bank.replace('continuous=true;Executor e{c,step,resolve,provider,nullptr};','continuous=true;Executor e{c,step,resolve,provider,observe};')
# Snapshot every common run_until boundary, before its existing assertions.
import re
bank=re.sub(r'e.run_until\(([^;]+)\);',r'e.run_until(\1);checkpoint(e,c);',bank)
bank=bank.replace(' return ok;', ' ++emitted_dispatches;executed_guest+=before_quota-e.quota;printf("DISPATCH start=%llx next=%llx guest=%u remaining=%u\\n",(unsigned long long)start_pc,(unsigned long long)c.rip,before_quota-e.quota,e.quota);return ok;')
(s/'bank.cpp').write_text(bank)
inputs_before={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
build=Path('/tmp/me1-build/t2979')/out.name;build.mkdir(parents=True,exist_ok=False)
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/name).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.stderr[-4000:]);return r
oldsource=str(prior/'source');oldbuild='/tmp/me1-build/t2966/t2966-v1'
for i,cmd in enumerate(proof['commands'][:-1]):
 cmd=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)) for x in cmd];run(cmd,'compile-'+str(i)+'.log')
link=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)).replace(str(prior/'qemu.elf'),str(out/'instruction.elf')) for x in proof['commands'][-1]]
link=[str(s/'bank.cpp') if x==str(s/'tests/t2966/bank.cpp') else x for x in link];link.insert(-2,str(s/'candidate.cpp'));run(link,'instruction-link.log')
block=[x.replace(str(out/'instruction.elf'),str(out/'block.elf')) for x in link];block.insert(1,'-DBLOCK_MODE');run(block,'block-link.log')
logs={};runs=[];first=None;dispatch_counts={}
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for hz in [16777219,1000000000]:
  for mode in ['instruction','block']:
   cmd=['qemu-aarch64-static','-cpu','max',str(out/(mode+'.elf')),'entry',str(prior/'relocations.bin'),str(hz)]
   r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);name=f'{mode}-{hz}.log';(out/name).write_text(r.stdout+r.stderr)
   counts=[dict(zip(['dispatched','guest'],map(int,re.findall(r'=(\d+)',l)))) for l in r.stdout.splitlines() if l.startswith('COUNT ')]
   assert len(counts)==6 and counts[-1]['guest']==158,(mode,hz,counts,r.stderr)
   dispatch_counts[f'{mode}-{hz}']=counts
   dispatches=[l for l in r.stdout.splitlines() if l.startswith('DISPATCH ')]
   assert len(dispatches)==counts[-1]['dispatched']
   rows=[l for l in r.stdout.splitlines() if not l.startswith(('TAIL_STEP ','COUNT ','DISPATCH '))]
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
  assert [l for l in lhs if l.startswith('CHECK ')]==[l for l in (baseline/f'instruction-{hz}.log').read_text().splitlines() if l.startswith('CHECK ')]
  assert dispatch_counts[f'instruction-{hz}'][-1]['dispatched']==158
  assert dispatch_counts[f'block-{hz}'][-1]['dispatched']<158
for n in ['instruction','block']:
 (out/(n+'-trace.txt')).write_text('\n'.join(l for hz in [16777219,1000000000] for l in logs.get((n,hz),[]))+'\n')
inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
assert inputs==inputs_before
receipt=dict(task='T2979',status='FIRST_DISAGREEMENT' if first else 'PASS_CONTINUOUS_BLOCK_PARITY',commit=a.commit,dispatch_counts=dispatch_counts,cfg_sha256=sha(out/'cfg.json'),candidate_identical_to_T2976=True,origin='T2966/7486e6c3, T2976/65339930',header_origin='T2969/500737d1',original_inputs=original,compiled=inputs,emitter=dict(commit='4f43876f',transformation='observation boundaries derived from preserved step fixture; graph exported without changing lowering',stats=stats),commands=commands,runs=runs,first_disagreement=first,binaries={m:sha(out/(m+'.elf')) for m in ['instruction','block']},limits=['QEMU only; no Switch or performance claim.','T2966 fixtures and providers unchanged, zero executed callbacks and three pending registrations.','Observer split at 24b23 preserves existing directed tail assertion.','All stack bytes 2fae000..2fb0000 compared at common run_until boundaries; HLE observer compares entry/return; quota compared at common run_until boundaries.'])
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],first=first,stats=stats)))
