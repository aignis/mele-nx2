"""Validate emitted object receipts and publish the isolated F2/2.4 recipe for E2."""
import pathlib,json,hashlib,subprocess,shutil,datetime,struct,sys
O=pathlib.Path('V:/masseffect/me1-sw2/out/t2093-f2-dirty-ranges');M=pathlib.Path('metadata/t2093');M.mkdir(parents=True,exist_ok=True)
local=lambda p:pathlib.Path(str(p).replace('/mnt/v/','V:/'))
sha=lambda p:hashlib.sha256(local(p).read_bytes()).hexdigest()
recipe=json.loads((O/'recipe.json').read_text());obj=json.loads((O/'objects.json').read_text());bank=json.loads((O/'bank-final/bank.json').read_text());H='renderer/base133/layers/01/t8_dirty_scanner.h'
assert bank['status']=='PASS_SCANNER_CONTRACTS_AND_CONTROLLED_CPU_WORKLOAD'
assert len(obj['objects'])==len(recipe['consumer_depfiles'])==5
assert bank['candidate_header_sha256']==sha(O/'source'/H)
base=recipe['base_commit'];source=recipe['source_commit'];changed=subprocess.check_output(['git','diff','--name-only',base,source,'--','renderer/base133'],text=True).splitlines();assert changed==[H],changed
assert subprocess.check_output(['git','show',source+':'+H])==subprocess.check_output(['git','show',bank['source_commit']+':'+H])
for row in obj['objects']:
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(local(row['receipt']).read_text());assert rec['compile_returncode']==0
 digest={k:v for k,v in rec.items() if k!='receipt_digest_sha256'}
 assert hashlib.sha256(json.dumps(digest,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rec['receipt_digest_sha256']
 assert rec['object']['sha256']==row['sha256']
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
 assert all(x['commit']==source for x in rec['sources']+rec['headers'])
 effective=[x for x in rec['headers'] if x['git_path']==H];assert effective and all(x['sha256_before']==bank['candidate_header_sha256'] for x in effective)
 data=local(row['path']).read_bytes();assert data[:4]==b'\x7fELF' and data[4:6]==b'\x02\x01' and struct.unpack_from('<HH',data,16)==(1,183)
 deps=json.loads((O/(row['member']+'.dependencies.json')).read_text());assert any(p.endswith('/source/'+H) for p in deps)
 row['verified_elf']='ELF64 little-endian AArch64 ET_REL'
remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/entrega/t2093-f2-dirty-ranges'],text=True).strip();assert subprocess.run(['git','merge-base','--is-ancestor',source,remote.split()[0]]).returncode==0
v=dict(task='T2093',status='PASS_TARGETED_SCANNER_CONTRACTS_AND_SWITCH_OBJECTS',ready=True,base_commit=base,source_commit=source,bank_source_commit=bank['source_commit'],remote_verified=remote,production_delta=changed,objects=obj['objects'],bank=bank,consumer_scan=recipe['consumer_scan'],inherited_effective_recipe=recipe['inherited_effective_recipe'],nro=False,thor=False,physical=False,limits=[
 'Real effective header and RangeSet tested on native CPU with fixture memory/invalidation callbacks; original full Vulkan regression branch preserved, not executed.',
 'R1/R3b/R4 scanner contracts PASS; complete renderer/GPU equivalence and joint validation remain pending.',
 'Controlled CPU workload: exact invalidated-page multiset checked against expected in both variants; timing unpinned and other team compilations may run concurrently. No Switch performance claim.',
 'Five targeted objects only, generated receipts with stable dependencies; external compiler dependencies inherited and hashed before/after, not a hermetic rebuild or global provenance PASS.',
 'Superseded pre-F2 recipe compiled two objects before missing include was detected; preserved separately and excluded. All five final objects use integrated T2068 recipe.',
 'No NRO, link, FTP or Thor; no #5112 or #5219 changes.',
],disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),C_free_bytes=shutil.disk_usage('C:/').free,V_free_bytes=shutil.disk_usage('V:/').free,vhdx_bytes=pathlib.Path('C:/Users/halco/AppData/Local/Packages/CanonicalGroupLimited.Ubuntu_79rhkp1fndgsc/LocalState/ext4.vhdx').stat().st_size,wsl_df=subprocess.check_output(['wsl','-d','Ubuntu','--','df','-h','/'],text=True)))
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n')
compose=dict(task='T2093',ready=True,branch='entrega/t2093-f2-dirty-ranges',base_commit=base,source_commit=source,delta=changed,verification='out/t2093-f2-dirty-ranges/verification.json',objects=obj['objects'],constraints=['Merge production header and test/scripts evidence; no NRO composed.','Replace exactly these five library members after verifying compiled source/header blob identities against integrated sources.','If overlapping F2 files changed since the pinned base, rebuild affected objects using the combined T2068 recipe; never discard earlier F2 changes.','Full renderer equivalence, visual validation and Switch/THOR-2 performance remain pending.'])
compose['reproduce']=[
 'python scripts/t2093/prepare.py',
 'python scripts/t2093/prepare_bank.py',
 'wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t2093-f2-dirty-ranges/final-bank-input/source/scripts/t2093/bank.py /mnt/v/masseffect/me1-sw2/out/t2093-f2-dirty-ranges/final-bank-input/source /mnt/v/masseffect/me1-sw2/out/t2093-f2-dirty-ranges/bank-final',
 'wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t2093-f2-dirty-ranges/source/scripts/t2093/build.py',
 'python scripts/t2093/publish.py',
]
(O/'compose-recipe.json').write_text(json.dumps(compose,indent=2)+'\n')
for name in ['verification.json','recipe.json','objects.json','compose-recipe.json','bank-final/bank.json']+[pathlib.Path(r['receipt']).name for r in obj['objects']]:shutil.copy2(O/name,M/pathlib.Path(name).name)
index={str(p.relative_to(O)):sha(p) for p in O.glob('*.json')};(M/'evidence-index.json').write_text(json.dumps(index,indent=2)+'\n')
print(json.dumps(dict(status=v['status'],objects=len(obj['objects']),base=base,source=source,bank=bank['results'],disk=v['disk']),indent=2))
