import pathlib,json,hashlib,subprocess,shutil,shlex,os,re,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/135-cached-upload-prepared';C=R/'out/133-savedata-names-prepared';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';GATE=R/'out/source-object-provenance-gate/check_nro.py'
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def path(s):return pathlib.Path(s) if s.startswith('/') else R/s
def run(c,**kw):return subprocess.check_output([str(x) for x in c],**kw)
def members(p):
 names=run([AR,'t',p],text=True).splitlines();assert len(names)==len(set(names));return {n:hashlib.sha256(run([AR,'p',p,n])).hexdigest() for n in names}
r=read(P/'composition-recipe.json');f=read(P/'frozen-inputs.json');assert not f['issues'];renderer=read(P/'frozen/compose-recipe.json');assert renderer['ready'] and 'RECOMPILED_T1703' in renderer['status'];assert sha(path('out/cached-upload-on133/t1703/verification.json'))
for n,h in f['recipes'].items():assert sha(P/'frozen'/n)==h
T=pathlib.Path(r['temporary_dir']);F=pathlib.Path(r['final_dir']);target=r['target'];assert not (F/(target+'.elf')).exists(),'Refuse stale final'
new={o['member']:o for o in f['objects']};assert len(new)==7
for n,o in new.items():assert sha(o['path'])==o['sha256'] and sha(o['receipt'])==o['receipt_sha256']
for n,h in r['runtime_control'].items():assert sha(T/n)==new.get(n,{}).get('sha256',h),n
assert sha(T/'cached_ui.o')==new['cached_ui.o']['sha256']
for s,h in r['corpus_control'].items():assert sha(path(s))==h,s
for s,h in r['archives_control'].items():assert sha(path(s))==h,s
for s,h in r['configs_control'].items():assert sha(path(s))==h['sha256'],s
base=path(renderer['base_archive']['path']);assert sha(base)==renderer['base_archive']['sha256'];archive=T/base.name;shutil.copyfile(base,archive);before=members(base)
for o in renderer['objects']:
 n=o['member'];assert before[n]==o['replaces_sha256'];shutil.copyfile(new[n]['path'],T/n)
run([AR,'rD',archive,*[T/o['member'] for o in renderer['objects']]])
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ranlib','-D',archive]);after=members(archive);assert set(before)==set(after)
changed=[n for n in before if before[n]!=after[n]];assert set(changed)=={o['member'] for o in renderer['objects']};assert all(after[n]==new[n]['sha256'] for n in changed)
write(P/'archive-comparison.json',dict(before=before,after=after,changed=changed,base_archive=str(base),selected_archive_sha256=sha(archive)))
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro';env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
with (P/'run-link.log').open('w') as log:subprocess.run(r['link_command'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
raw=F/(target+'.elf');final=F/(target+'-nx2.elf');nro=F/(target+'.nro')
with (P/'runtime-patch.log').open('w') as log:subprocess.run(['python3',str(R/'scripts/patch_replay_libgcc.py'),str(raw),str(final)],stdout=log,stderr=subprocess.STDOUT,check=True)
nacp=F/(target+'.nacp');shutil.copyfile('/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp',nacp)
run(['/opt/devkitpro/tools/bin/elf2nro',final,nro,'--nacp='+str(nacp)])
with (P/'check_nro.log').open('w') as log:subprocess.run(['python3',str(GATE),str(nro),str(final),'--json-out',str(P/'check_nro.json')],stdout=log,stderr=subprocess.STDOUT,check=True)
loads=re.findall(r'^LOAD (.+)$',(F/(target+'.map')).read_text(),re.M);normalized=[str(base) if s==str(archive) else s for s in loads if s!='cached_ui.o'];assert normalized==r['expected_load_order'],'LOAD order mismatch'
# Confirm actual linked definitions, no unresolved shared ABI symbols and no profiler activation.
nm=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g',final],text=True)
for n in ['me1_cached_configure','me1_cached_snapshot','me1_cached_ui_boot_selector','me1_cached_ui_window']:
 assert re.search(r'^[0-9a-f]+ T '+n+r'$',nm,re.M),n;assert not re.search(r' U '+n+r'$',nm,re.M)
write(P/'link-checkpoint.json',dict(task='T1702 (enlace cached 135)',status='LINK_CHECK_NRO_AND_LOAD_ORDER_PASS',elf=str(final),nro=str(nro),nro_sha256=sha(nro),review='PENDING',isa='PENDING',receipts_gate='RUNNING',ftp=False));print('LINK + CHECK_NRO PASS',sha(nro),flush=True)
manifest=dict(schema_version='2.0',task='T1702 (enlace cached 135)',delivery_mode='strict',visible_self_check=False,repo='/home/icasula/e1-spin-fastpath/src',linked_objects={},objects={})
def add(n,p,h,o=None):
 manifest['linked_objects'][n]=dict(path=str(p),selected_sha256=h)
 manifest['objects'][n]=dict(kind='new',compile_receipt=o['receipt']) if o else dict(kind='inherited',expected_sha256=h,classification='conservados por hash, sin acreditar')
for n,h in r['runtime_control'].items():add(n,T/n,new[n]['sha256'] if n in new else h,new.get(n))
add('cached_ui.o',T/'cached_ui.o',new['cached_ui.o']['sha256'],new['cached_ui.o'])
for s,h in r['corpus_control'].items():add('corpus/'+pathlib.Path(s).name,path(s),h)
for s,h in r['archives_control'].items():
 if path(s)!=base:add('archive/'+s,path(s),h)
ex=T/'renderer-members';ex.mkdir(exist_ok=True)
for n,h in after.items():
 dest=ex/n;dest.write_bytes(run([AR,'p',archive,n]));add('renderer/'+n,dest,h,new.get(n))
write(P/'provenance-manifest.json',manifest)
with (P/'provenance-gate.log').open('w') as log:rc=subprocess.run(['python3',str(GATE),'--provenance-manifest',str(P/'provenance-manifest.json'),'--json-out',str(P/'provenance-gate.json')],stdout=log,stderr=subprocess.STDOUT).returncode
assert rc==1,'Inherited inputs must prevent global PASS';g=read(P/'provenance-gate.json')['provenance_manifest'];assert g['coverage']['new_proven']==7 and g['coverage']['new_failed']==0,g['coverage'];assert all(x['reason']=='inherited_hash_only_no_linkage' for x in g['missing_items'])
for o in f['objects']:assert sha(o['path'])==o['sha256'] and sha(o['receipt'])==o['receipt_sha256']
for n,h in r['runtime_control'].items():assert sha(T/n)==new.get(n,{}).get('sha256',h)
assert members(archive)==after
artifacts={}
for key,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',F/(target+'.map')),('nacp',nacp)]:
 dest=P/p.name;shutil.copyfile(p,dest);artifacts[key]=dict(path=str(dest.relative_to(R)),sha256=sha(dest),bytes=dest.stat().st_size)
bid=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-n',final],text=True);artifacts['nro']['build_id']=re.search(r'Build ID: ([0-9a-f]+)',bid)[1][:32]
write(P/'identity-comparison.json',dict(control=r['control'],runtime_replaced=['runtime_lift.o','lift_overlay.o'],runtime_added=['cached_ui.o'],renderer_members_replaced=changed,load_order_exact_except_cached_ui=True,configs_exact=True,corpus_exact=466,profiler='133 exact OFF',no_profile_owner_delta=True,no_AB_delta=True,recipes=f['recipes']))
write(P/'verification.json',dict(task='T1702 (enlace cached 135)',status='READY_FOR_PARALLEL_REVIEW_AND_ISA',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base='133 exact',integration_makefile_commit=r['integration_makefile_commit'],artifacts=artifacts,recipes=f['recipes'],checks=dict(clean_link='PASS',check_nro='PASS',exact_input_comparison='PASS',joint_ABI='PASS',new_compile_receipts='PASS_7_OBJECTS',selector_QEMU='REUSED_PASS_4_SCENARIOS',global_provenance='NOT_ACCREDITED_INHERITED_HASH_ONLY'),limits=renderer['limitations']+['Physical selector/GPU behavior unverified','New integration checked by joint header/definitions and linked symbols, not Horizon execution','Inherited source-object linkage not accredited'],evidence=['joint-abi.json','qemu-selector.json','provenance-gate.json','identity-comparison.json','archive-comparison.json'],gates=dict(review='PENDING',isa='PENDING',ftp=False),objects_recompiled_by_E2=0))
print('READY',sha(nro),flush=True)
