"""T3606: add E1's error-only arbitration observer to exact corrected F4; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3606';B=Path('/mnt/v/masseffect/build/t3606')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout
d=load(R/'out/t3602/delivery.json');assert sha(d['archive'])==d['archive_sha256']=='b4f1e59da5616abdd3db8c703cdae129618f020196ba68ffb7bb4c58c87b5d04'
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v'])
verified=[];integrate={}
for row in d['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=load(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256']
 rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']
  if x.get('origin')=='git':
   blob=subprocess.check_output(['git','-C',x['repo'],'show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_before']==x['git_blob_sha256']
   if x in rec['sources'] or Path(x['git_path']).name in d['contract']['headers']:
    if x['git_path'] in integrate:assert integrate[x['git_path']]==blob
    integrate[x['git_path']]=blob
 verified.append(row)
for path,blob in integrate.items():(W/path).parent.mkdir(parents=True,exist_ok=True);(W/path).write_bytes(blob)
save(O/'source-integration.json',[dict(path=p,sha256=hashlib.sha256(b).hexdigest())for p,b in integrate.items()])
tests=R/'out/t3602/tests/result.json';assert load(tests)['status']=='PASS';save(O/'directed-tests.json',dict(reused_not_rerun=True,path=str(tests),sha256=sha(tests)))
root=O;build=B
for label,task,nroname in [('CONTROL','t3591','T3591-BLACKBOX-MUTEX-ME1.nro'),('CP','t3597','T3597-CP-BLACKBOX-MUTEX-ME1.nro')]:
 O=root/label;B=build/label;O.mkdir(exist_ok=True);B.mkdir(exist_ok=True);assert not (B/'switch.elf').exists()
 base=R/'out'/task;sel=copy.deepcopy(load(base/'link-selection.json'));before=dict(sel['selected']['switch'])
 for p,h in before.items():assert sha(p)==h
 repl={sel['archive']['archive']:d['archive']};repl.update({x['old']:x['new']for x in d['bindings'][task]['direct_replacements']})
 for old,new in repl.items():assert old in before;del sel['selected']['switch'][old];sel['selected']['switch'][new]=sha(new)
 cmd=[repl.get(x,x)for x in sel['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 assert '-Wl,--wrap=svcArbitrateLock' in cmd
 sel['commands']['switch']=cmd;sel['archive']=dict(archive=d['archive'],archive_sha256=d['archive_sha256']);sel['objects']=[x for x in sel['objects']if x['member']not in {r['member']for r in verified}]+verified;sel.update(task='T3606',variant=label,replacements=repl)
 save(O/'link-selection.json',sel);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
 os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],O/'link.log')
 tc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
 nm=subprocess.check_output([tc+'nm','-C','-S',str(B/'switch.elf')],text=True);(O/'final-symbols.txt').write_text(nm)
 snapshots=[l for l in nm.splitlines()if l.endswith(' T8::Profile::snapshots')];assert len(snapshots)==1 and int(snapshots[0].split()[1],16)==0x480
 providers=[l for l in nm.splitlines()if l.endswith(' lift_vc_presentation_snapshot')];assert len(providers)==1 and providers[0].split()[2]=='T'
 text=subprocess.check_output([tc+'objdump','-d','--disassemble=mutexLock',str(B/'switch.elf')],text=True);assert '<__wrap_svcArbitrateLock>' in text and '<__wrap_svcBreak>' in text
 (O/'mutex.txt').write_text(text);save(O/'linked-contract.json',dict(snapshot_bytes=1152,symbol=snapshots,unique_strong_provider=providers,retained_inputs={p:h for p,h in before.items()if p not in repl},replacement_inputs=repl))
 run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],O/'patch.log');shutil.copyfile(base/'F4.nacp',O/'F4.nacp')
 nro=O/('T3606-'+label+'-ME1.nro');run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],O/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],O/'check_nro.log')
 for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,O/name)
 save(O/'delivery.json',dict(task='T3606',variant=label,status='PASS_LINK_CHECK_NRO_AND_ABI',nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,base_nro=str(base/nroname),base_sha256=sha(base/nroname),review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,provenance='New receipts verified; inherited hash-only; no global provenance PASS'))
 files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(O.iterdir())if p.is_file()and p.name!='review-isa-inputs.json']
 files.extend(dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)for p in [R/'out/t3602/delivery.json',root/'source-integration.json',root/'directed-tests.json']+[x[k]for x in verified for k in ['path','receipt']])
 save(O/'review-isa-inputs.json',dict(task='T3606',variant=label,files=files,nro=str(nro),sha256=sha(nro),review='PENDING',ISA='PENDING',delivery_enabled=False))
 print(label,'PASS',sha(nro),nro.stat().st_size,flush=True)
