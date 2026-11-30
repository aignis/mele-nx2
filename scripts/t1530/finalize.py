from pathlib import Path
import json,hashlib,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/128-normandy-profile-fixed');R=Path('/home/icasula/e2-t1530-compose128-fixed');B=O.parent/'126-jumptable-savedata-prepared'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
i=read(O/'identity-effective.json');p=read(O/'preparation.json');base=read(B/'identity-effective.json');d=read(O/'dictionary128.json')
assert read(O/'effective-controls.json')['status']=='PASS'
binary=(O/i['ELF']['name']).read_bytes();assert all(x in binary for x in (b'texture-identity.enable',b'Normandy',b'PF_CONFIG'))
assert i['corpus']==base['corpus'] and i['runtime']==p['runtime'] and i['effective_archives']==p['effective_archives']
original=read(O.parent/'128-normandy-profile-prepared/identity-effective.json');assert i['runtime']==original['runtime'] and i['corpus']==original['corpus']
old_arch=original['effective_archives'];new_arch=dict(i['effective_archives']);prof_new=str(O/'libguest_profiler_switch.a');prof_old=str(O.parent/'128-normandy-profile-prepared/libguest_profiler_switch.a');assert new_arch[prof_new]==old_arch[prof_old];new_arch[prof_old]=new_arch.pop(prof_new);removed=set(old_arch)-set(new_arch);added=set(new_arch)-set(old_arch);assert len(removed)==len(added)==1 and next(iter(removed)).endswith('/128-texture-identity/libshadps4_videocore_sw2.a') and next(iter(added)).endswith('/128-texture-identity-gating-fixed/libshadps4_videocore_sw2.a');assert all(old_arch[k]==new_arch[k] for k in set(old_arch)&set(new_arch))
assert i['runtime']['sw_libc_shims.o']==base['runtime']['sw_libc_shims.o']
for key in ('ELF','NRO'):assert sha(O/i[key]['name'])==i[key]['sha256']
assert sha(O/'binary/converted.nro')==i['NRO']['sha256']
assert d['elf_sha256']==i['ELF']['sha256'] and d['nro_sha256']==i['NRO']['sha256'] and len(d['guest_functions'])==75320
for n,h in p['OFF'].items():assert sha(O/'off'/n)==h
checks={}
for name in ('126-jumptable-savedata-prepared','128-normandy-profile-runtime','128-texture-identity-gating-fixed','128-normandy-profile-prepared','127-jumptable-corpus-prepared','129-savedata-stat-prepared'):
 folder=O.parent/name;count=0
 for line in (folder/'SHA256SUMS').read_text().splitlines():
  h,n=line.split(None,1);assert sha(folder/n)==h,n;count+=1
 checks[name]=count
for n,h in p['tests_t1428'].items():assert sha(O/'reference-tests-t1428'/n)==h
ref=read(O/'dictionary126.json');old={x['guest']:x['host'] for x in ref['guest_functions']}
i.update(status='LINK CHECK_NRO ELF_TO_NRO CONTROLS DICTIONARY PASS; REVIEW ISA PENDING',composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),dictionary=dict(path='dictionary128.json',sha256=sha(O/'dictionary128.json'),elf_sha256=d['elf_sha256'],nro_sha256=d['nro_sha256'],guest_functions=75320,relocated_hosts=sum(old[x['guest']]!=x['host'] for x in d['guest_functions'])),immutable_packages_verified=checks,physical_validation=False,texture_content_identity='INDETERMINATE: legacy hash_valid=0',losses='lost/file_lost/pending; missing END incomplete',unit_tests_repeated=False)
(O/'identity-effective.json').write_text(json.dumps(i,indent=2)+'\n');(O/'receipt.json').write_text(json.dumps(i,indent=2)+'\n')
(O/'verification.json').write_text(json.dumps(dict(status='PASS',final_NRO=True,clean_link=True,check_nro=True,elf_to_nro_exact=True,linked_texture_flag_manual_mark_and_PF_CONFIG=True,controls=True,dictionary=i['dictionary'],OFF_exact=True,tests_t1428_preserved=True,unit_tests_repeated=False,review='PENDING',ISA='PENDING',physical_validation=False,FTP=False),indent=2)+'\n')
files=[x for x in O.rglob('*') if x.is_file() and x.name!='SHA256SUMS' and '__pycache__' not in x.parts]
(O/'SHA256SUMS').write_text(''.join(sha(x)+'  '+str(x.relative_to(O))+'\n' for x in sorted(files)))
print('FINAL PASS',len(files),'hashes',i['NRO'],i['dictionary'])
