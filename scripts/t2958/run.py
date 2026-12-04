from pathlib import Path
import subprocess,json,hashlib,shutil,argparse,fcntl,resource,sys
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--adapter-commit');p.add_argument('--budget-interface',action='store_true');a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
root=Path('/mnt/v/masseffect/me1-sw2');prior=root/'out/t2950/joint-v2';proof=json.loads((prior/'receipt.json').read_text());s=out/'source';s.mkdir();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['machine.h','recomp_context.h','tree.cpp','candidate.cpp','contract.h']:
 assert sha(prior/'source'/name)==proof['compiled'][name];shutil.copyfile(prior/'source'/name,s/name)
for name in ['emitted_step.h','hle_reentry.h','hle_reentry.cpp']:
 old=prior/'source/runtime/cpp'/name;assert sha(old)==proof['compiled']['runtime/cpp/'+name];shutil.copyfile(old,s/name)
if a.adapter_commit:
 git=['/mnt/c/Program Files/Git/cmd/git.exe','-C','V:/masseffect/me1-sw2']
 a.adapter_commit=subprocess.check_output([*git,'rev-parse',a.adapter_commit+'^{commit}'],text=True).strip()
 (s/'emitted_step.h').write_bytes(subprocess.check_output([*git,'show',a.adapter_commit+':runtime/cpp/emitted_step.h']))
shutil.copyfile(Path(__file__).with_name('bank.cpp'),s/'bank.cpp')
cmd=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-static','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-ffunction-sections','-fdata-sections','-I'+str(s),'-I'+str(prior/'source/runtime/switch/source'),'-I'+str(prior/'source/runtime/bare'),str(s/'hle_reentry.cpp'),str(s/'tree.cpp'),str(s/'candidate.cpp'),str(s/'bank.cpp'),'-Wl,--gc-sections','-o',str(out/'quota.elf')]
if a.budget_interface:cmd.insert(1,'-DUSE_BUDGET_INTERFACE')
r=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
# The public signature accepts void(*)(GuestContext*) only. Confirm the direct
# uint64_t(*)(GuestContext*,uint64_t) budget entry cannot be passed unchanged.
(s/'direct.cpp').write_text('#include "emitted_step.h"\nextern "C" uint64_t candidate_budget(GuestContext*,uint64_t);\nvoid test(lift_cpp::Executor&e,GuestContext&c){lift_cpp::dispatch_emitted(e,c,candidate_budget);}\n')
direct=cmd[:cmd.index(str(s/'hle_reentry.cpp'))]+['-fsyntax-only',str(s/'direct.cpp')];d=subprocess.run(direct,capture_output=True,text=True);(out/'direct-interface.log').write_text(d.stdout+d.stderr)
runs=[];first=None
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for pc,quotas in [(0x80,range(17)),(0x99,[0,1,2,3,8]),(0xa1,[0,1,2,8]),(0x400a71b0,[0,1,8])]:
  for q in quotas:
   for mode in [0,1]:
    c=['qemu-aarch64-static','-cpu','max',str(out/'quota.elf'),hex(pc),str(q),str(mode)];r=subprocess.run(c,capture_output=True,text=True,timeout=60);name=f'{pc:x}-q{q}-m{mode}.log';(out/name).write_text(r.stdout+r.stderr)
    if q==0:valid=r.returncode!=0 and 'quota exhausted' in r.stderr and 'CASE ' not in r.stdout and 'WRITE ' not in r.stdout
    else:valid=r.returncode==0 and 'registers=PASS memory=PASS quota=PASS' in r.stdout
    mismatch=not valid
    if mismatch and first is None:first=dict(pc=hex(pc),quota=q,mode=mode,log=name,result=r.stdout)
    runs.append(dict(pc=hex(pc),quota=q,mode=mode,returncode=r.returncode,quota_mismatch=mismatch,log=name,sha256=sha(out/name)))
assert len(runs)==58
receipt=dict(task='T2958',status='FAIL_REGRESSION' if first else 'PASS_REGRESSION',adapter_commit=a.adapter_commit,budget_interface=a.budget_interface,first_discrepancy=first,runs=runs,command=cmd,binary_sha256=sha(out/'quota.elf'),compiled={p.name:sha(p) for p in s.iterdir() if p.is_file()},adapter_sha256=sha(s/'emitted_step.h'),source='T2950 ed227349 / out/t2950/joint-v2',boundary_cases=dict(provider='PC80 q>=10 ->1cf6380; PC99 q>=2 ->1cf6390',callback='Actual emitted provider RET at 400a71b0 seeded with return target 300000; q8 retains7, callback not executed'),limits=['No runtime edits. Void bridge captures offered quota before real dispatch_emitted; records returned count but deliberately does not repair runtime accounting.','Callback return target is an explicit bank fixture, not a physical callback capture.','Quota zero preserves real fail-closed rejection; not silent success.','Full GuestContext and 64MiB memory compared against same-count instruction path. No timing binaries modified.'])
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status=receipt['status'],first=first,cases=len(runs),mismatches=sum(x['quota_mismatch'] for x in runs))))

sys.exit(1 if first else 0)
