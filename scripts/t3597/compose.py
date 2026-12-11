"""T3597: add E1's error-only arbitration observer to exact corrected F4; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3597';B=Path('/mnt/v/masseffect/build/t3597')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout
assert not (B/'switch.elf').exists()
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v'])
base=R/'out/t3591';cp=R/'out/t3569/CP';d=load(R/'out/t3592/delivery.json')
assert sha(R/'out/t3592/selected-source-delta.patch')==d['delta_sha256']
assert sha(cp/'link-selection.json')==d['baseline_selection_sha256']
sel=copy.deepcopy(load(cp/'link-selection.json'));control=load(base/'link-selection.json')
assert sha(base/'T3591-BLACKBOX-MUTEX-ME1.nro')=='43698ca648fbc8d4f02045452577add26802d2f18c518694b145a811123fb5a9'
for p,h in list(sel['selected']['switch'].items())+list(control['selected']['switch'].items()):assert sha(p)==h
repl={};verified=[]
for row in d['changed_objects']:
 n=row['new'];assert sha(n['path'])==n['sha256'];assert sha(n['receipt'])==n['receipt_sha256']
 rec=load(n['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==n['sha256']
 rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']
  if x.get('origin')=='git':
   blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_before']==x['git_blob_sha256']
 for x in rec['sources']:assert sha(W/x['git_path'])==x['sha256_before']
 old=[p for p in sel['selected']['switch']if Path(p).name==row['member']];assert len(old)==1 and old[0]==row['baseline']['path'];repl[old[0]]=n['path'];verified.append(n)
oldarchive=sel['archive']['archive'];newarchive=control['archive']['archive'];repl[oldarchive]=newarchive
for old,new in repl.items():del sel['selected']['switch'][old];sel['selected']['switch'][new]=sha(new)
obj=R/'out/t3567/lift_mutex_failure.o';assert sha(obj)=='67fdafa8a47713af3f5adca818bd6298142f08eda8927cdc7942c24364f8e8d8'
sel['selected']['switch'][str(obj)]=sha(obj)
cmd=[repl.get(x,x)for x in sel['commands']['switch']];cmd.insert(1,str(obj));cmd.insert(2,'-Wl,--wrap=svcArbitrateLock');cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
sel['commands']['switch']=cmd;sel['archive']=control['archive'];sel['objects']=[x for x in sel['objects']if x['member']not in {r['member']for r in d['changed_objects']}]+verified
sel.update(task='T3597',base_control='T3591',cp_base='T3569',replacement_inputs=repl)
save(O/'link-selection.json',sel);save(O/'source-verification.json',verified)
for name,hkey in [('sequence','sequence_sha256'),('identity_errors','identity_errors_sha256')]:assert sha(d['local_tests'][name])==d['local_tests'][hkey]
save(O/'directed-tests.json',dict(reused_not_rerun=True,tests=d['local_tests']))
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],O/'link.log')
loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(sel['selected']['switch'])<=loads
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def dis(path,sym):return subprocess.check_output([prefix+'objdump','-d','--disassemble='+sym,str(path)],text=True)
old=dis(base/'switch.elf','mutexLock');new=dis(B/'switch.elf','mutexLock');wrapper=dis(B/'switch.elf','__wrap_svcArbitrateLock')
def norm(t):return [('BL' if m[1]=='bl' else m[0])for m in re.findall(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+(\w+)',t,re.M)]
assert norm(old)==norm(new) and len(norm(new))==50
assert '<__wrap_svcArbitrateLock>' in new and '<__wrap_svcBreak>' in new and '<svcArbitrateLock>' in wrapper
assert 'mov\tw21, w0' in wrapper and wrapper.count('mov\tw0, w21')==2
(O/'link-interception.txt').write_text(new+'\n'+wrapper)
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],O/'patch.log');shutil.copyfile(cp/'F4.nacp',O/'F4.nacp')
nro=O/'T3597-CP-BLACKBOX-MUTEX-ME1.nro';run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],O/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],O/'check_nro.log')
for n in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/n,O/n)
save(O/'delivery.json',dict(task='T3597',status='PASS_LINK_CHECK_NRO_PENDING_REVIEW_ISA',nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,configuration='CP overlay 55093066 and autonomous sequence inherited; Blackbox archive and mutex retained',provenance='Five generated receipts verified; inherited hash-only, no global provenance PASS'))
files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(O.iterdir())if p.is_file()and p.name!='review-isa-inputs.json']
files.extend(dict(path=str(Path(p)),sha256=sha(p),bytes=Path(p).stat().st_size)for p in [R/'out/t3592/delivery.json',R/'out/t3592/selected-source-delta.patch']+[x[k]for x in verified for k in ['path','receipt']])
save(O/'review-isa-inputs.json',dict(task='T3597',files=files,nro=str(nro),sha256=sha(nro),review='PENDING',ISA='PENDING',delivery_enabled=False))
print('PASS',sha(nro),nro.stat().st_size,flush=True)
