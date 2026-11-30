from pathlib import Path
import hashlib,json,subprocess,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/127-jumptable-corpus-prepared');B=O.parent/'126-jumptable-savedata-prepared';P=O.parent/'127-cpu-jumptables';R=Path('/home/icasula/e2-t1516-compose127')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
i=read(O/'identity-effective.json');base=read(B/'identity-effective.json')
p=read(P/'receipt.json');assert p['qemu']['status']=='PASS' and p['qemu']['cases']==64 and read(O/'effective-controls.json')['status']=='PASS'
assert len(read(O/'effective-controls.json')['recovered_127_targets'])==12
assert i['runtime']['sw_libc_shims.o']==base['runtime']['sw_libc_shims.o']
assert i['runtime']==base['runtime'] and i['effective_archives']==base['effective_archives'] and i['configs']==base['configs']
rep=p['replacements'][0];expected=dict(base['corpus']);del expected[rep['reference_path']];expected[str(P/rep['path'])]=rep['sha256'];assert i['corpus']==expected
for key in ('ELF','NRO'):assert sha(O/i[key]['name'])==i[key]['sha256']
assert sha(O/'binary/converted.nro')==i['NRO']['sha256']
checks={}
for package in (B,P,O.parent/'128-normandy-profile-runtime',O.parent/'128-normandy-profile-prepared'):
 n=0
 for line in (package/'SHA256SUMS').read_text().splitlines():
  h,name=line.split(None,1);assert sha(package/name.lstrip('*'))==h,name;n+=1
 checks[package.name]=dict(files=n,manifest_sha256=sha(package/'SHA256SUMS'))
# Preserve original native evidence and its explicit limits, without rerunning it.
(O/'credited-evidence').mkdir(exist_ok=True)
for n in ('qemu/comparison.json','function-code-proof.json','replacement-proof.json','result.json'):
 src=P/'t1511'/n
 if not src.exists():src=P/n
 shutil.copy2(src,O/'credited-evidence'/Path(n).name)
i.update(status='LINK CHECK_NRO ELF_TO_NRO CONTROLS QEMU PASS; REVIEW ISA PENDING',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),immutable_packages_verified=checks,qemu=p['qemu'],controls=read(O/'effective-controls.json'),physical_validation=False,limitations=p['remaining'],new_targets=p['new_targets'],audit_scope=p['result'])
(O/'identity-effective.json').write_text(json.dumps(i,indent=2)+'\n');(O/'receipt.json').write_text(json.dumps(i,indent=2)+'\n')
files=[x for x in O.rglob('*') if x.is_file() and not x.is_symlink() and x.name!='SHA256SUMS' and '__pycache__' not in x.parts and not any(z.startswith('input-') for z in x.relative_to(O).parts)]
(O/'SHA256SUMS').write_text(''.join(sha(x)+'  '+str(x.relative_to(O))+'\n' for x in sorted(files)))
print('FINAL PASS',len(files),'hashes;',i['NRO'])
