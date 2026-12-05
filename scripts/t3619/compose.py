"""T3619: compose coherent T3620 experimental ON over intact control; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3619';B=Path('/mnt/v/masseffect/build/t3619')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout

def archive(path):
 data=path.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;strings=b'';members={}
 while pos<len(data):
  header=data[pos:pos+60];assert len(header)==60 and header[58:]==b'`\n';size=int(header[48:58]);name=header[:16].decode().strip();payload=data[pos+60:pos+60+size];pos+=60+size+(size&1)
  if name=='//':strings=payload;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('/')and name[1:].isdigit():offset=int(name[1:]);name=strings[offset:strings.index(b'/\n',offset)].decode()
  else:name=name.rstrip('/')
  assert name not in members,('duplicate archive member',name);members[name]=payload
 return members
base=R/'out/t3613/RESTORED';inputs=R/'out/t3620';tc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
assert not (B/'switch.elf').exists(),'do not overwrite final link'
control=base/'T3613-CONTROL-ME1.nro';cp=R/'out/t3606/CP/T3606-CP-ME1.nro'
control_hash=sha(control);cp_hash=sha(cp)
assert control_hash=='a09f313e345e1e598c5c2ae451289911429b781ac7b84325baed760053ca1c00'
assert cp_hash=='5d91df7bfd6cf41fe11ea5177f7a0468f15c0926539879c83c5465d0ac5b8aa5'
delivery=load(inputs/'delivery.json');assert len(delivery['objects'])==6
source_commit=delivery['source_commit'];verified=[]
for row in delivery['objects']:
 obj=inputs/row['object'];rp=inputs/(row['object']+'.receipt.json');rec=load(rp)
 assert sha(obj)==row['sha256']==rec['object']['sha256'] and rec['compile_returncode']==0
 rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==digest
 for x in rec['sources']+rec['headers']:
  blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',source_commit+':'+x['git_path']])
  assert hashlib.sha256(blob).hexdigest()==x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 verified.append(dict(member=row['object'],path=str(obj),sha256=sha(obj),receipt=str(rp),receipt_sha256=sha(rp),source_commit=source_commit))
sel=copy.deepcopy(load(base/'link-selection.json'));before=dict(sel['selected']['switch'])
for p,h in before.items():assert sha(p)==h
old_archive=next(Path(p) for p in before if 'videocore' in p and p.endswith('.a'))
new_archive=O/'libvideocore-t3619.a';shutil.copyfile(old_archive,new_archive)
run([tc+'ar','r',new_archive,inputs/'backend.cpp.o'],O/'archive.log')
old=archive(old_archive);new=archive(new_archive);assert old.keys()==new.keys()
changed=[k for k in old if old[k]!=new[k]];assert changed==['backend.cpp.o']
assert hashlib.sha256(new['backend.cpp.o']).hexdigest()==sha(inputs/'backend.cpp.o')
repl={str(old_archive):str(new_archive)}
for name in delivery['replace_runtime']:
 candidates=[p for p in before if Path(p).name==name];assert len(candidates)==1
 repl[candidates[0]]=str(inputs/name)
assert len(repl)==4
for p,q in repl.items():del sel['selected']['switch'][p];sel['selected']['switch'][q]=sha(q)
on=inputs/'lift_async_present_on.o';sel['selected']['switch'][str(on)]=sha(on)
assert not any('lift_async_present_off' in p for p in sel['selected']['switch'])
cmd=[repl.get(x,x) for x in sel['commands']['switch']];cmd.insert(cmd.index(str(new_archive)),str(on))
cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map') if x.startswith('-Wl,-Map,') else x) for x in cmd]
assert cmd.count(str(on))==1 and '-Wl,--wrap=svcArbitrateLock' in cmd
assert not any('/t3592/' in x or '/t3606/CP/' in x for x in cmd)
sel['commands']['switch']=cmd;sel['objects']=[r for r in sel['objects'] if r['member'] not in delivery['replace_runtime']]+[r for r in verified if r['member'] in delivery['replace_runtime']+['lift_async_present_on.o']]
sel['archive']=dict(archive=str(new_archive),sha256=sha(new_archive),parent_archive=str(old_archive),parent_sha256=sha(old_archive),changed_members=changed,backend=next(r for r in verified if r['member']=='backend.cpp.o'))
sel.update(task='T3619',variant='ASYNC_ON',replacements=repl)
save(O/'link-selection.json',sel);(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);run(['sh',O/'run-link.sh'],O/'link.log')
nm=subprocess.check_output([tc+'nm','-C','-S',str(B/'switch.elf')],text=True);(O/'final-symbols.txt').write_text(nm)
snapshots=[l for l in nm.splitlines() if l.endswith(' T8::Profile::snapshots')];assert len(snapshots)==1 and int(snapshots[0].split()[1],16)==0x480
providers=[l for l in nm.splitlines() if l.endswith(' lift_vc_presentation_snapshot')];assert len(providers)==1 and providers[0].split()[2]=='T'
text=subprocess.check_output([tc+'objdump','-d','--disassemble=mutexLock',str(B/'switch.elf')],text=True);assert '<__wrap_svcArbitrateLock>' in text and '<__wrap_svcBreak>' in text
(O/'mutex.txt').write_text(text)
run(['python3',W/'scripts/t3620/verify.py',inputs,B/'switch.elf'],O/'verify.log')
save(O/'linked-contract.json',dict(snapshot_bytes=1152,symbol=snapshots,unique_strong_provider=providers,retained_inputs={p:h for p,h in before.items() if p not in repl},replacement_inputs=repl,added_on=dict(path=str(on),sha256=sha(on)),archive_members={k:dict(before=hashlib.sha256(old[k]).hexdigest(),after=hashlib.sha256(new[k]).hexdigest()) for k in old},PublishOutcome=load(inputs/'result.json')['backend_exact_control_plus_hooks'],autonomy='exact control objects retained: diagnostic OFF, 100s, automatic exit'))
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],O/'patch.log');shutil.copyfile(base/'F4.nacp',O/'F4.nacp')
nro=O/'T3619-ASYNC-ON-ME1.nro';run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(O/'F4.nacp')],O/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],O/'check_nro.log')
for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,O/name)
save(O/'delta.json',dict(base_sha256=control_hash,replacements=[dict(before=p,before_sha256=before[p],after=q,after_sha256=sha(q)) for p,q in repl.items()],added=dict(path=str(on),sha256=sha(on)),archive_changed_members=changed,retained_inputs=len(before)-len(repl),verified_six_objects=verified,directed_tests={str(p):sha(p) for p in [inputs/'result.json',inputs/'tests.json',inputs/'roots/bank.json',inputs/'ownership/worker-bank.json',inputs/'asc/worker-bank.json']}))
save(O/'delivery.json',dict(task='T3619',variant='ASYNC_ON',status='PASS_LINK_CHECK_NRO_AND_ABI',nro=str(nro),sha256=sha(nro),bytes=nro.stat().st_size,base_sha256=control_hash,source_commit=source_commit,review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False,provenance='New receipts verified; inherited hash-only; no global provenance PASS'))
files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) for p in sorted(O.iterdir()) if p.is_file() and p.name!='review-isa-inputs.json']
files.extend(dict(path=r[k],sha256=sha(r[k]),bytes=Path(r[k]).stat().st_size) for r in verified for k in ['path','receipt'])
save(O/'review-isa-inputs.json',dict(task='T3619',files=files,nro=str(nro),sha256=sha(nro),review='PENDING',ISA='PENDING',delivery_enabled=False))
assert sha(control)==control_hash and sha(cp)==cp_hash
print('ASYNC_ON PASS',sha(nro),nro.stat().st_size,flush=True)
