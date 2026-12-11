"""T3613: add E1's error-only arbitration observer to exact corrected F4; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3613';B=Path('/mnt/v/masseffect/build/t3613')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout
root=O;build=B;O=root/'RESTORED';B=build/'RESTORED';O.mkdir(exist_ok=True);B.mkdir(exist_ok=True);assert not (B/'switch.elf').exists()
base=R/'out/t3591';label='CONTROL';reference=load(base/'link-selection.json');sel=copy.deepcopy(load(R/'out/t3606/CONTROL/link-selection.json'));before=dict(sel['selected']['switch'])
for p,h in before.items():assert sha(p)==h
names={'t3161_joint.o','t3187_frame.o','lift_capture_context.o'};verified=[x for x in reference['objects']if x['member']in names];assert len(verified)==3
pins=[]
for row in verified:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=load(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256']
 rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']
  if x.get('origin')=='git':
   blob=subprocess.check_output(['git','-C',x['repo'],'show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['sha256_before']==x['git_blob_sha256'];pins.append(dict(path=x['git_path'],commit=x['commit'],sha256=x['sha256_before']))
repl={}
for row in verified:
 old=[p for p in before if Path(p).name==row['member']];assert len(old)==1
 if old[0]!=row['path']:repl[old[0]]=row['path'];del sel['selected']['switch'][old[0]];sel['selected']['switch'][row['path']]=row['sha256']
assert len(repl)==1 and next(iter(repl))==str(R/'out/t3602/objects/t3161_joint.o')
# Before link: inherited historical cluster has the exact already-linked control providers.
tc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
refnm=subprocess.check_output([tc+'nm','-g',str(base/'switch.elf')],text=True);defined={l.split()[-1]for l in refnm.splitlines()if len(l.split())>=3 and l.split()[-2].upper()!='U'}
closure=[]
for row in verified:
 nm=subprocess.check_output([tc+'nm','-u',row['path']],text=True)
 deps=[l.split()[-1]for l in nm.splitlines()if l.split()and l.split()[-1].startswith('lift_')]
 assert set(deps)<=defined,(row['member'],set(deps)-defined);closure.append(dict(member=row['member'],required=deps,all_present_in_exact_inherited_control=True))
save(O/'restored-inputs.json',dict(objects=verified,pins=pins,closure=closure,contract='Historical control accounting only; no common CP endpoint claim'))
cp=R/'out/t3606/CP/T3606-CP-ME1.nro';cp_hash=sha(cp);assert cp_hash=='5d91df7bfd6cf41fe11ea5177f7a0468f15c0926539879c83c5465d0ac5b8aa5'
cmd=[repl.get(x,x)for x in sel['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
assert '-Wl,--wrap=svcArbitrateLock' in cmd
sel['commands']['switch']=cmd;sel['objects']=[x for x in sel['objects']if x['member']not in {r['member']for r in verified}]+verified;sel.update(task='T3613',variant=label,replacements=repl)
save(O/'link-selection.json',sel);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],O/'link.log')
tc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
nm=subprocess.check_output([tc+'nm','-C','-S',str(B/'switch.elf')],text=True);(O/'final-symbols.txt').write_text(nm)
snapshots=[l for l in nm.splitlines()if l.endswith(' T8::Profile::snapshots')];assert len(snapshots)==1 and int(snapshots[0].split()[1],16)==0x480
providers=[l for l in nm.splitlines()if l.endswith(' lift_vc_presentation_snapshot')];assert len(providers)==1 and providers[0].split()[2]=='T'
text=subprocess.check_output([tc+'objdump','-d','--disassemble=mutexLock',str(B/'switch.elf')],text=True);assert '<__wrap_svcArbitrateLock>' in text and '<__wrap_svcBreak>' in text
(O/'mutex.txt').write_text(text);save(O/'linked-contract.json',dict(snapshot_bytes=1152,symbol=snapshots,unique_strong_provider=providers,retained_inputs={p:h for p,h in before.items()if p not in repl},replacement_inputs=repl))
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],O/'patch.log');shutil.copyfile(base/'F4.nacp',O/'F4.nacp')
nro=O/('T3613-'+label+'-ME1.nro');run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],O/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],O/'check_nro.log')
for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,O/name)
save(O/'delivery.json',dict(task='T3613',variant=label,status='PASS_LINK_CHECK_NRO_AND_ABI',nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,base_nro=str(R/'out/t3591/T3591-BLACKBOX-MUTEX-ME1.nro'),base_sha256=sha(R/'out/t3591/T3591-BLACKBOX-MUTEX-ME1.nro'),review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,provenance='New receipts verified; inherited hash-only; no global provenance PASS'))
files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(O.iterdir())if p.is_file()and p.name!='review-isa-inputs.json']
files.extend(dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)for p in [O/'restored-inputs.json']+[x[k]for x in verified for k in ['path','receipt']])
save(O/'review-isa-inputs.json',dict(task='T3613',variant=label,files=files,nro=str(nro),sha256=sha(nro),review='PENDING',ISA='PENDING',delivery_enabled=False))
print(label,'PASS',sha(nro),nro.stat().st_size,flush=True)
assert sha(cp)==cp_hash
