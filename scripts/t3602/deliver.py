"""Compose only a replacement archive; verify ABI census/receipts, never link NRO."""
import pathlib,json,subprocess,hashlib,shutil,sys,datetime,difflib
W=pathlib.Path(__file__).resolve().parents[2];R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3602';sys.path.insert(0,str(W/'scripts/t3177'));from check import definitions,archive_hashes
NM='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(pathlib.Path(p).read_text())
plan=load(O/'plan.json');data=load(O/'objects/objects.json');rows=data['objects'];assert {x['member']for x in rows}=={x['member']for x in plan['units']}
canonical={name:hashlib.sha256(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','entrega/3602-cp-profile-abi:renderer/base133/layers/01/'+name])).hexdigest()for name in ['t8_frame_profile.h','lift_vc_profile.h']};oldrows={x['member']:x for x in plan['units']};checks=[]
for row in rows:
 rec=load(row['receipt']);old=load(oldrows[row['member']]['receipt']);assert sha(row['path'])==rec['object']['sha256']==row['sha256'];body=dict(rec);digest=body.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==digest
 for item in rec['sources']+rec['headers']:
  blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',item['commit']+':'+item['git_path']]);assert hashlib.sha256(blob).hexdigest()==item['git_blob_sha256']==item['sha256_before']==item['sha256_after']
  if pathlib.Path(item['git_path']).name in canonical:assert item['sha256_before']==canonical[pathlib.Path(item['git_path']).name]
 oldguards={x['git_path']:x['sha256_before']for x in old['headers']if pathlib.Path(x['git_path']).name in ['blackbox116.h','commands116.h']};newguards={x['git_path']:x['sha256_before']for x in rec['headers']if pathlib.Path(x['git_path']).name in ['blackbox116.h','commands116.h']};assert oldguards==newguards
 if '-DT3367_BLACKBOX_GUARD=1'in old['command']:assert '-DT3367_BLACKBOX_GUARD=1'in rec['command']
 if row['member']!='backend.cpp.o':assert old['sources'][0]['sha256_before']==rec['sources'][0]['sha256_before']
 if row['member']=='backend.cpp.o':
  a=old['sources'][0];b=rec['sources'][0];git=['git','--git-dir='+str(R/'.git'),'show'];oldsource=subprocess.check_output(git+[a['commit']+':'+a['git_path']]).decode();newsource=subprocess.check_output(git+[b['commit']+':'+b['git_path']]).decode();(O/'selected-backend.patch').write_text(''.join(difflib.unified_diff(oldsource.splitlines(True),newsource.splitlines(True),fromfile='selected-Blackbox/backend.cpp',tofile='T3602/backend.cpp')))
 checks.append(dict(member=row['member'],headers_unified=True,source_preserved=row['member']!='backend.cpp.o',guards_preserved=True))
archive=O/'libvideocore-t3602.a';assert sha(plan['archive'])==plan['archive_sha256'];shutil.copyfile(plan['archive'],archive)
subprocess.run([AR,'r',str(archive)]+[x['path']for x in rows if x['kind']=='archive'],check=True);subprocess.run([AR,'s',str(archive)],check=True)
before=archive_hashes(plan['archive']);after=archive_hashes(archive);assert set(before)==set(after)
replacements={x['member']:x['sha256']for x in rows if x['kind']=='archive'}
for member,h in after.items():assert h==replacements.get(member,before[member])
defs=definitions(archive)
for row in rows:
 if row['kind']=='direct':defs+=definitions(row['path'])
assert defs and all(x['bytes']==0x480 for x in defs)
nm=subprocess.check_output([NM,'-A','-g',str(archive)],text=True);providers=[x for x in nm.splitlines()if x.endswith(' T lift_vc_presentation_snapshot')];assert len(providers)==1 and ':backend.cpp.o:'in providers[0]
(O/'provider.nm').write_text('\n'.join(providers)+'\n')
tests=load(O/'tests/result.json');assert tests['status']=='PASS' and tests['layout']['size']==0x480
bindings={}
for task in ['t3591','t3597']:
 selection=load(R/'out'/task/'link-selection.json');assert selection['selected']['switch'].get(plan['archive'])==plan['archive_sha256'];direct=[]
 for row in rows:
  if row['kind']!='direct':continue
  matches=[p for p in selection['selected']['switch']if pathlib.Path(p).name==row['member']]
  for oldpath in matches:direct.append(dict(old=oldpath,new=row['path'],sha256=row['sha256'],receipt=row['receipt']))
 bindings[task]=dict(requires_replacement=True,archive=str(archive),archive_sha256=sha(archive),direct_replacements=direct)
result=dict(task='T3602',status='READY_E2_COMPOSITION_REVIEW_ISA_FINAL_LINK_REQUIRED',source_commits=sorted({load(x['receipt'])['sources'][0]['commit']for x in rows}),archive=str(archive),archive_sha256=sha(archive),objects=rows,bindings=bindings,contract=dict(snapshot_bytes=1152,headers=canonical,layout=tests['layout'],definitions=defs),provider=providers,checks=checks,T3592='All five selected repair objects retained; only profile-contract consumers rebuilt',mutex='Retain selected diagnostic object and linker wrap flags unchanged',limits=['Object/archive ABI gate only; final linked provider resolution and ISA remain E2 gates','No graphics bank, physical success or corruption attribution','Inherited objects conserved by hash, no global provenance PASS'],created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'delivery.json').write_text(json.dumps(result,indent=2));print('READY',len(rows),'objects,',len(defs),'uniform Snapshots definitions, one real provider; CONTROL and CP replacements required')
