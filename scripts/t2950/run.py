"""Isolated T2938 startup with exact T2915 lowering; no upstream worktree edits."""
from pathlib import Path
import subprocess,json,hashlib,shutil,importlib.util,fcntl,argparse,re
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False)
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2938-v2';proof=json.loads((prior/'receipt.json').read_text());s=out/'source';shutil.copytree(prior/'source',s)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in proof['inputs'].items():assert sha(s/n)==h,n
original=dict(proof['inputs']);git=['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2']
raw=subprocess.check_output([*git,'show','4f43876f:scripts/t2915/emit.py']);(s/'emit.py').write_bytes(raw)
spec=importlib.util.spec_from_file_location('emit',s/'emit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
candidate,stats=mod.emit((s/'tree.cpp').read_text());(s/'candidate.cpp').write_text(candidate)
(s/'contract.h').write_text('#pragma once\n#include "machine.h"\ninline void t2893_dispatch(){}\n')
machine=(s/'machine.h').read_text();needle='memcpy(c->mem_base+address,&value,sizeof value);'
assert needle in machine;machine=machine.replace(needle,'printf("WRITE pc=%llx address=%llx size=%zu value=%llx\\n",(unsigned long long)c->rip,(unsigned long long)address,sizeof(T),(unsigned long long)value);'+needle);(s/'machine.h').write_text(machine)
bank=(s/'tests/t2938/bank.cpp').read_text()
pos=bank.index('static bool step(')
dump='static void dump(const char*where,GuestContext&c){\n printf("STATE %s",where);\n#define REG(n) printf(" " #n "=%llx",(unsigned long long)c.n)\n REG(rip);REG(rax);REG(rbx);REG(rcx);REG(rdx);REG(rsi);REG(rdi);REG(rbp);REG(rsp);REG(r8);REG(r9);REG(r10);REG(r11);REG(r12);REG(r13);REG(r14);REG(r15);REG(cf);REG(pf);REG(af);REG(zf);REG(sf);REG(of);\n#undef REG\n printf("\\n");\n}\nstatic void observe(const Route&r,const LiftHleCall&,bool entering){printf("IMPORT %s site=%llx name=%s\\n",entering?"enter":"exit",(unsigned long long)r.site,r.name);}\nextern "C" uint64_t candidate_budget(GuestContext*,uint64_t);\n'
dump=dump.replace('static void observe(', 'static GuestContext*observed_context;\nstatic void observe(').replace('r.site,r.name);}', 'r.site,r.name);dump(entering?"hle-enter":"hle-exit",*observed_context);}')
bank=bank[:pos]+dump+bank[pos:]
bank=bank.replace('return dispatch_emitted(e,c,tree_step);',"""#ifdef BLOCK_MODE
 uint64_t n=candidate_budget(&c,e.quota);assert(n&&n<=e.quota);for(uint64_t i=0;i<n;i++)e.tick();return true;
#else
 return dispatch_emitted(e,c,tree_step);
#endif""")
bank=bank.replace('static uint64_t provider(Executor&,','static uint64_t provider(Executor&executor,')
bank=bank.replace(' const uint64_t expected[]',' dump("import-enter",executor.context);\n const uint64_t expected[]')
bank=bank.replace('e.quota=64;','e.quota=64;observed_context=&c;')
bank=bank.replace('provider,nullptr','provider,observe').replace(' e.run_until(0x20,0x2faffd0);',' e.run_until(0x20,0x2faffd0);dump("final",c);printf("QUOTA remaining=%u\\n",e.quota);')
(s/'bank.cpp').write_text(bank)
build=Path('/home/icasula/me1-build/t2950')/out.name;build.mkdir(parents=True,exist_ok=False)
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=240);(out/name).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.stderr[-4000:]);return r
oldsource=str(prior/'source');oldbuild='/tmp/me1-build/t2938/t2938-v2'
for i,cmd in enumerate(proof['commands'][:-1]):
 cmd=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)) for x in cmd];run(cmd,'compile-'+str(i)+'.log')
link=[x.replace(oldsource,str(s)).replace(oldbuild,str(build)).replace(str(prior/'qemu.elf'),str(out/'instruction.elf')) for x in proof['commands'][-1]]
link=[str(s/'bank.cpp') if x==str(s/'tests/t2938/bank.cpp') else x for x in link];link.insert(1,'-I'+str(s/'tests/t2938'));link.insert(-2,str(s/'candidate.cpp'));run(link,'instruction-link.log')
block=[x.replace(str(out/'instruction.elf'),str(out/'block.elf')) for x in link];block.insert(1,'-DBLOCK_MODE');run(block,'block-link.log')
logs={}
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for mode in ['instruction','block']:
  r=run(['qemu-aarch64-static','-cpu','max',out/(mode+'.elf'),'entry'],mode+'.log');logs[mode]=[l for l in r.stdout.splitlines() if not l.startswith('STEP ') and not (l.startswith('PASS ') and 'steps=' in l)]
assert logs['instruction']==logs['block'], 'observable traces differ'
assert sum(l.startswith('REGISTER ') for l in logs['block'])==2
assert any(l.startswith('STATE final rip=20 ') for l in logs['block'])
inputs={str(p.relative_to(s)):sha(p) for p in s.rglob('*') if p.is_file() and '__pycache__' not in str(p)}
receipt=dict(task='T2950',status='PASS_CONTINUOUS_STARTUP_INSTRUCTION_BLOCK_PARITY',origin='T2938/b48faa7ac5e752d6ee3a301a3950705e5b6009de, out/t2938-v2',original_inputs=original,compiled=inputs,emitter=dict(commit='4f43876f68250e3485cb58fd06a3aa5a433d0fde',sha256=sha(s/'emit.py'),stats=stats),commands=commands,binaries={m:sha(out/(m+'.elf')) for m in ['instruction','block']},comparison=logs['block'],dependency='Executor emitted_step adapter only exposes single instruction; isolated BLOCK_MODE adds candidate_budget with exact quota debit. Production adapter/general lowering integration remains pending.',limits=['Startup 0x80 through CALL to 0x20 only; no constructor instruction or callbacks executed.','Same T2938 providers and instruction emitter; no full boot or new temporal performance claim.','Original T2931 timed binaries preserved unchanged. Source provenance inherited from T2938 receipt.'])
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],stats=stats)))
