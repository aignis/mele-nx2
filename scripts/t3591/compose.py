"""T3591: add E1's error-only arbitration observer to exact corrected Blackbox; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3591';B=Path('/mnt/v/masseffect/build/t3591')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout
assert not (B/'switch.elf').exists(),'No overwrite'
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v'])
base=R/'out/t3557/BLACKBOX';base_nro=base/'T3557-BLACKBOX-OVERLAY-FIX-ME1.nro'
assert sha(base_nro)=='44072a5130d2fcbd34f6ceef544f91f3b228e3ccced339840d50ba8752e55e2d'
protected=list((R/'out/t3557').glob('*/*.nro'))+list((R/'out/t3569/CP').glob('*.nro'));assert len(protected)==4
before={str(p):sha(p)for p in protected};save(O/'protected-before.json',before)
obj=R/'out/t3567/lift_mutex_failure.o';receipt=R/'out/t3567/lift_mutex_failure.o.receipt.json';rec=load(receipt);hand=load(R/'out/t3567/handoff.json')
assert sha(obj)==rec['object']['sha256']==hand['sha256']=='67fdafa8a47713af3f5adca818bd6298142f08eda8927cdc7942c24364f8e8d8'
assert sha(receipt)==hand['receipt_sha256'];assert rec['compile_returncode']==0
rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
verified=[]
for x in rec['sources']+rec['headers']:
 assert x['sha256_before']==x['sha256_after']
 if x.get('origin')=='git':
  blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_before']==x['git_blob_sha256']
  verified.append(dict(commit=x['commit'],path=x['git_path'],sha256=x['sha256_before']))
base_sel=load(base/'link-selection.json');sel=copy.deepcopy(base_sel)
for p,h in sel['selected']['switch'].items():assert sha(p)==h,p
sel['selected']['switch'][str(obj)]=sha(obj)
assert {k:v for k,v in sel['selected']['switch'].items()if k!=str(obj)}==base_sel['selected']['switch']
sel['objects'].append(dict(member=obj.name,path=str(obj),sha256=sha(obj),receipt=str(receipt),receipt_sha256=sha(receipt)))
cmd=list(base_sel['commands']['switch']);cmd.insert(1,str(obj));cmd.insert(2,'-Wl,--wrap=svcArbitrateLock');cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
sel.update(task='T3591',commands={'switch':cmd},classification='DIAGNOSTIC_ONLY_ERROR_AND_ABORT_PRESERVED',delta_commit='cb9399ac',base_selection_sha256=sha(base/'link-selection.json'))
save(O/'link-selection.json',sel);save(O/'source-verification.json',dict(git_inputs=verified,inherited='Conserved by hash; no full source provenance PASS',handoff=str(R/'out/t3567/handoff.json')))
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],O/'link.log')
loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(sel['selected']['switch'])<=loads
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def dis(path,sym):
 return subprocess.check_output([prefix+'objdump','-d','--disassemble='+sym,str(path)],text=True)
old=dis(base/'switch.elf','mutexLock');new=dis(B/'switch.elf','mutexLock');wrapper=dis(B/'switch.elf','__wrap_svcArbitrateLock')
assert '<__wrap_svcArbitrateLock>' in new and '<svcArbitrateLock>' in old
# Mutex instructions must match the selected base except relocated BL immediates.
def norm(t):
 return [('BL' if m[1]=='bl' else m[0]) for m in re.findall(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+(\w+)',t,re.M)]
assert norm(old)==norm(new) and len(norm(new))==50
assert '<__wrap_svcBreak>' in new and '<svcArbitrateLock>' in wrapper
assert 'mov\tw21, w0' in wrapper and wrapper.count('mov\tw0, w21')==2
(O/'link-interception.txt').write_text('BASE\n'+old+'\nCANDIDATE\n'+new+'\nWRAPPER\n'+wrapper)
save(O/'interception.json',dict(wrapper_intercepted=True,mutex_instructions_identical_except_BL=True,instructions=50,svcBreak_retained=True,real_svc_called=True,linked_Result_save_and_both_returns_verified=True,source_commit=rec['sources'][0]['commit'],classification='Diagnostic only; original Result returned; original mutex abort retained',review_required='Confirm linked wrapper Result preservation and bounded reporting'))
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],O/'patch.log');shutil.copyfile(base/'F4.nacp',O/'F4.nacp')
nro=O/'T3591-BLACKBOX-MUTEX-ME1.nro';run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],O/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],O/'check_nro.log')
for n in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/n,O/n)
assert all(sha(p)==h for p,h in before.items());save(O/'protected-after.json',dict(unchanged=True,files=before))
save(O/'delivery.json',dict(task='T3591',status='PASS_LINK_AND_CHECK_NRO_STRUCTURE',nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,classification='DIAGNOSTIC_ONLY_NOT_RUNTIME_FIX',base_nro=str(base_nro),base_sha256=sha(base_nro),added_object=str(obj),added_flag='--wrap=svcArbitrateLock',original_inputs_unchanged=True,abort_preserved=True,timing_comparison_allowed=True,review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,configuration='Diagnosis OFF for CP; cfg absent; Blackbox autonomous 100 s/progress/persistence/exit retained',provenance='New object receipt checked; inherited inputs hash-only, no global provenance PASS'))
# Reuse E1 directed tests by exact artifact hashes; do not rerun them.
assert sha(R/'out/t3567/test.elf')==hand['test_elf_sha256']
assert (R/'out/t3567/qemu.log').read_text()==hand['qemu']
save(O/'directed-tests.json',dict(status='PASS_REUSED_NOT_RERUN',result=hand['qemu'],test_elf_sha256=hand['test_elf_sha256'],evidence=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in [R/'out/t3567/test.elf',R/'out/t3567/qemu.log',R/'out/t3567/handoff.json']],scope='Injected SVC errors; linked checks in interception.json; no PC graphics bank',performance_authorization='Team decision 883 requires this observer on every next-batch NRO; supersedes original exclusion from timing comparisons'))
files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(O.iterdir())if p.is_file()]
files.extend(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in [obj,receipt,R/'out/t3567/handoff.json'])
save(O/'review-isa-inputs.json',dict(task='T3591',files=files,review='PENDING',ISA='PENDING',delivery_enabled=False,scope='Incremental error-only observer; verify real interception, Result preservation, original mutex abort and diagnostics bounds'))
print('PASS LINK/CHECK_NRO; FOR REVIEW/ISA',sha(nro),flush=True)
