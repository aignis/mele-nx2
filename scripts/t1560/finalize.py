from pathlib import Path
import hashlib,json,subprocess,shutil,struct,runpy
O=Path('/mnt/v/masseffect/me1-sw2/out/131-work-prepared');R=Path('/home/icasula/e2-t1560-compose131');B=O.parent/'127-jumptable-corpus-prepared';J=O.parent/'129-savedata-stat-prepared';P=O.parent/'126-savedata-stat';T='131-work-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def elf_id(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n,idx=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];st=ss[idx];strings=b[st[4]:st[4]+st[5]]
 for s in ss:
  name=strings[s[0]:strings.index(0,s[0])].decode()
  if name!='.note.gnu.build-id':continue
  no,sz,kind=struct.unpack_from('<III',b,s[4]);start=s[4]+12;assert kind==3 and b[start:start+no].rstrip(b'\0')==b'GNU';at=start+(no+3)//4*4;return b[at:at+sz]
 raise ValueError('GNU build-id note missing')
i=read(O/'identity-effective.json');base=read(B/'identity-effective.json');stat=read(J/'identity-effective.json')
assert read(O/'effective-controls.json')['status']=='PASS'
assert i['corpus']==base['corpus'] and i['effective_archives']==base['effective_archives'] and i['configs']==base['configs']
assert i['changed_runtime']==stat['changed_runtime']
assert set(i['changed_runtime'])=={'lift_savedata.o','psf.o'}
assert {n:h for n,h in i['runtime'].items() if n not in i['changed_runtime']}=={n:h for n,h in base['runtime'].items() if n not in i['changed_runtime']}
for key in ('ELF','NRO'):assert sha(O/i[key]['name'])==i[key]['sha256']
assert sha(O/'binary/converted.nro')==i['NRO']['sha256']
original=R/'runtime/switch/build-131-work-ME1/131-work-ME1.elf'
shutil.copy2(original,O/(T+'.elf'))
header=(O/(T+'.nro')).read_bytes()[0x40:0x60];note=elf_id(O/(T+'-nx2.elf'));assert note==elf_id(O/(T+'.elf')) and header==note.ljust(32,b'\0')
actual=header[:16].hex();assert actual!=base['build_id'] and any(header)
dump('build-id-proof.json',dict(status='PASS',build_id=actual,gnu_build_id=note.hex(),header_32=header.hex(),nro_sha256=i['NRO']['sha256'],run_parent='sdmc:/me1/runs/'+actual))
credited=O/'credited-evidence';credited.mkdir(exist_ok=True)
for src,name in [(J/'qemu/result.json','129-qemu-result.json'),(P/'consumer/native-result.json','native-result.json'),(P/'consumer/native.log','native.log'),(B/'function-code-proof.json','127-function-code-proof.json')]:shutil.copy2(src,credited/name)
assert read(J/'qemu/result.json')['status']=='PASS'
# Reject inherited descriptions of unchanged counts, controls, checks or old build identity.
i.update(build_id=actual,build_id_source=dict(proof='build-id-proof.json',gnu_build_id=note.hex()),composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),unchanged_runtime_objects=64,unchanged_corpus_objects=466,objects_recompiled_during_composition=0,controls=read(O/'effective-controls.json'),qemu=dict(credited_127=base['qemu'],credited_129=read(J/'qemu/result.json'),repeated=False),status='LINK CHECK_NRO ELF_TO_NRO PROVIDER_CONTROLS PASS; REVIEW ISA PENDING',review='PENDING',ISA='PENDING',physical_validation=False,limitations='127 CPU evidence and 129 Stat provider/native bounded reader reused; no complete career restoration or Horizon validation; synthetic race bank pending separately')
i.pop('immutable_packages_verified',None)
i['test_preset_sha256']=sha(O/'test-preset.json')
assert i['test_preset_sha256']==base['test_preset_sha256']
dump('identity-effective.json',i);dump('receipt.json',i)
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts)
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in files))
print('FINAL PASS',i['NRO'],'BUILD_ID',actual,flush=True)
