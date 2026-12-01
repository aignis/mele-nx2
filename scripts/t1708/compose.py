import pathlib,json,hashlib,subprocess,shutil,shlex,os,re,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/136-profile-owner-prepared';C=R/'out/128c-profile-visible-prepared';E=R/'out/profile-owner-fix';F=pathlib.Path('/mnt/v/masseffect/build/t1708');T=pathlib.Path('/tmp/me1-build/t1708/build-136-profile-owner-fixed-on133-ME1');TARGET='136-profile-owner-fixed-on133-ME1';REPO='/home/icasula/e1-spin-fastpath/src';GATE=R/'out/source-object-provenance-gate/check_nro.py';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def path(s):
 s=s.replace(chr(92),'/');return pathlib.Path('/mnt/v'+s[2:]) if s.startswith('V:') else pathlib.Path(s) if s.startswith('/') else R/s
def run(c,**kw):return subprocess.check_output([str(x) for x in c],**kw)
r=read(E/'compose-recipe.json');assert r['ready'] and r['replace_only']=='runtime_lift.o';assert sha(C/'verification.json')==r['base_verification_sha256'];c=read(C/'verification.json');assert sha(path(c['artifacts']['map']['path']))==c['artifacts']['map']['sha256'];assert sha(path(c['artifacts']['nro']['path']))==r['base_nro_sha256'];assert sha(path(c['artifacts']['elf_final']['path']))==c['artifacts']['elf_final']['sha256']
for src,key in [('object','object_sha256'),('source','source_sha256'),('receipt','receipt_sha256')]:assert sha(path(r[src]))==r[key]
(P/'compose-recipe.frozen.json').write_bytes((E/'compose-recipe.json').read_bytes());(P/'compile-receipt.json').write_bytes(path(r['receipt']).read_bytes())
rec=read(P/'compile-receipt.json');assert rec['object']['sha256']==r['object_sha256']
for a in rec['sources']+rec['headers']:assert sha(a['local_path'])==a['sha256_before']==a['sha256_after'],a['local_path']
assert read(E/'bank-results.json')['status']=='PASS';assert read(E/'creation-error-check.json')['status']=='PASS';assert read(P/'qemu-boundary.json')['status']=='PASS'
(P/'credited-bank-results.json').write_bytes((E/'bank-results.json').read_bytes());(P/'credited-creation-error-check.json').write_bytes((E/'creation-error-check.json').read_bytes())
b=read(R/'out/128b-on133-driver-profile-prepared/receipt.json');inv=read(C/'inherited-inventory.json');assess=read(C/'provenance-assessment.json');runtime=dict(inv['inherited_runtime']);runtime.update({n:assess['e1_changed_objects_verified_by_hash'][n] for n in ['lift_session.o','lift_overlay.o']});assert len(runtime)==66 and runtime['runtime_lift.o']==r['old_object_sha256'];unused_heap={n:runtime.pop(n) for n in ['lift_heap.o','lift_heap_core.o']};assert len(runtime)==64
old=pathlib.Path(c['build_dir'])/'build-128c-profile-visible-on133-ME1';T.mkdir(exist_ok=True,parents=True);F.mkdir(exist_ok=True,parents=True)
for n,h in runtime.items():assert sha(old/n)==h,n;shutil.copyfile(old/n,T/n)
shutil.copyfile(path(r['object']),T/'runtime_lift.o')
corpus=shlex.split((C/'corpus.rsp').read_text());assert len(corpus)==466
for s in corpus:assert sha(s)==b['corpus_hashes'][pathlib.Path(s).name],s
shutil.copyfile(C/'corpus.rsp',F/'corpus.rsp')
prof=C/'libguest_profiler_switch-128c.a';renderer=R/'out/profile-lifecycle-fix/libshadps4_videocore_sw2-t1662.a';assert sha(prof)==c['artifacts']['profiler_archive']['sha256']
baseloads=re.findall(r'^LOAD (.+)$',path(c['artifacts']['map']['path']).read_text(),re.M)
oldprof=next(s for s in baseloads if s.endswith('/libguest_profiler_switch-128c.a'));assert str(renderer) in baseloads
archives={}
for s,h in b['effective_archives'].items():
 if s.endswith('/libguest_profiler_switch.a') or 'libshadps4_videocore_sw2' in s:continue
 assert sha(path(s))==h,s;archives[s]=h
# Attest unchanged selected renderer/profiler by hashes of the exact 128c map inputs.
assert sha(renderer)=='6e1109b2ffc3191577f0bc5d7530aad6eae9ba8ad2eab508a661c9ecd18b2c49' # exact retained 128c renderer archive
archives[str(prof)]=sha(prof);archives[str(renderer)]=sha(renderer)
for s,x in b['configs'].items():assert sha(path(s))==x['sha256'],s
base=c['commits']['integration_makefile'];m=run(['git','-C',REPO,'show',base+':runtime/switch/Makefile.runtime-lift']);assert hashlib.sha256(m).hexdigest()==inv['integration_makefile_sha256'];(F/'Makefile.runtime-lift').write_bytes(m)
(T/'link.mk').write_text('include '+str(F/'Makefile.runtime-lift')+'\nLDFLAGS += -Wl,-Map,'+str(F/(TARGET+'.map'))+'\n.PHONY: run-link\nrun-link:\n\t$(LD) $(LDFLAGS) $(OFILES) $(OVERLAY_LIBPATHS) $(LIBPATHS) $(LIBS) -o $(OUTPUT).elf\n')
cmd=['make','--no-print-directory','-C',str(T),'-f','link.mk','GFX=1','GFX_BACKEND=videocore','ME1_NATIVE_2CORE=1','ME1_AUDIO=1','HEAP=0','T73_SIX_CORE=1','NORING=1','STOP=0','FAULT=0','GFX_TARGET='+TARGET,'ROOT='+str(R),'TOPDIR='+str(F),'OUTPUT='+str(F/TARGET),'CORPUS_RSP='+str(F/'corpus.rsp'),'T1214_PROFILER_LIB='+str(prof),'VIDEOCORE_LIB='+str(renderer),'SWITCH_SPECS=/opt/devkitpro/libounce/switch.specs','run-link']
write(P/'preflight.json',dict(task='T1708 (perfil propiedad corregida)',status='INPUTS_VERIFIED',base_verification=r['base_verification'],base_verification_sha256=r['base_verification_sha256'],recipe_sha256=sha(P/'compose-recipe.frozen.json'),new_receipt_sha256=sha(P/'compile-receipt.json'),runtime_control=runtime,corpus_control=b['corpus_hashes'],archives_control=archives,configs_control=b['configs'],integration_makefile_commit=base,link_command=cmd,changed_runtime=['runtime_lift.o'],archive_changes=[],cached=False,new_selector=False,crash_resolution='NOT_ACCREDITED',ftp=False))
assert not (F/(TARGET+'.elf')).exists(),'Refuse stale final'
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro';env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
with (P/'run-link.log').open('w') as log:subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
raw=F/(TARGET+'.elf');final=F/(TARGET+'-nx2.elf');nro=F/(TARGET+'.nro')
with (P/'runtime-patch.log').open('w') as log:subprocess.run(['python3',str(R/'scripts/patch_replay_libgcc.py'),str(raw),str(final)],stdout=log,stderr=subprocess.STDOUT,check=True)
nacp=F/(TARGET+'.nacp');shutil.copyfile(pathlib.Path(c['build_dir'])/'128c-profile-visible-on133-ME1.nacp',nacp);run(['/opt/devkitpro/tools/bin/elf2nro',final,nro,'--nacp='+str(nacp)])
with (P/'check_nro.log').open('w') as log:subprocess.run(['python3',str(GATE),str(nro),str(final),'--json-out',str(P/'check_nro.json')],stdout=log,stderr=subprocess.STDOUT,check=True)
loads=re.findall(r'^LOAD (.+)$',(F/(TARGET+'.map')).read_text(),re.M);assert [oldprof if s==str(prof) else s for s in loads]==baseloads,'LOAD order mismatch'
write(P/'link-checkpoint.json',dict(task='T1708 (perfil propiedad corregida)',status='LINK_CHECK_NRO_AND_LOAD_ORDER_PASS',elf=str(final),nro=str(nro),nro_sha256=sha(nro),new_receipt_gate='RUNNING',crash_resolution='NOT_ACCREDITED',ftp=False));print('LINK + CHECK_NRO PASS',sha(nro),flush=True)
manifest=dict(schema_version='2.0',task='T1708 (perfil propiedad corregida)',delivery_mode='strict',visible_self_check=True,repo=REPO,linked_objects={},objects={})
def add(n,p,h,new=False):
 manifest['linked_objects'][n]=dict(path=str(p),selected_sha256=h);manifest['objects'][n]=dict(kind='new',compile_receipt=str(P/'compile-receipt.json')) if new else dict(kind='inherited',expected_sha256=h,classification='conservados por hash, sin acreditar')
for n,h in runtime.items():add(n,T/n,r['object_sha256'] if n=='runtime_lift.o' else h,n=='runtime_lift.o')
for s in corpus:add('corpus/'+pathlib.Path(s).name,s,b['corpus_hashes'][pathlib.Path(s).name])
for s,h in archives.items():add('archive/'+s,path(s),h)
write(P/'provenance-manifest.json',manifest)
with (P/'provenance-gate.log').open('w') as log:rc=subprocess.run(['python3',str(GATE),'--provenance-manifest',str(P/'provenance-manifest.json'),'--json-out',str(P/'provenance-gate.json')],stdout=log,stderr=subprocess.STDOUT).returncode
assert rc==1;g=read(P/'provenance-gate.json')['provenance_manifest'];assert g['coverage']['new_proven']==1 and g['coverage']['new_failed']==0;assert all(i['reason']=='inherited_hash_only_no_linkage' for i in g['missing_items'])
for n,h in runtime.items():assert sha(T/n)==(r['object_sha256'] if n=='runtime_lift.o' else h)
for s,h in archives.items():assert sha(path(s))==h
artifacts={}
for key,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',F/(TARGET+'.map')),('nacp',nacp)]:
 dest=P/p.name;shutil.copyfile(p,dest);artifacts[key]=dict(path=str(dest.relative_to(R)),sha256=sha(dest),bytes=dest.stat().st_size)
bid=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-n',final],text=True);buildid=re.search(r'Build ID: ([0-9a-f]+)',bid)[1][:32];artifacts['nro']['build_id']=buildid
# Rebind the existing profiler dictionary to the final artifact and actual linked guest addresses.
d=read(C/'dictionary128c-on133.json');nm=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',final],text=True);syms={l.split()[-1]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())>=3};updated=0
for item in d['guest_functions']:
 name=item['name'];assert name in syms,name;item['host']=hex(syms[name]);updated+=1
assert updated==75320;d.update(build_id=buildid,elf_sha256=sha(final),nro_sha256=sha(nro),target=TARGET);dictionary=P/'dictionary136-on133.json';write(dictionary,d);artifacts['dictionary']=dict(path=str(dictionary.relative_to(R)),sha256=sha(dictionary),bytes=dictionary.stat().st_size,guest_functions=updated)
write(P/'identity-comparison.json',dict(base_verification=str(C/'verification.json'),base_nro_sha256=r['base_nro_sha256'],runtime_changed=['runtime_lift.o'],runtime_inherited=63,corpus_inherited=466,archives_unchanged=archives,configs_unchanged=b['configs'],load_order_exact=True,profile_visible_state='preserved by exact lift_overlay and profiler archive hashes',cached=False,new_selector=False,crash_resolution='NOT_ACCREDITED'))
write(P/'verification.json',dict(task='T1708 (perfil propiedad corregida)',status='READY_FOR_PARALLEL_REVIEW_AND_ISA',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_verification=str(C/'verification.json'),base_nro_sha256=r['base_nro_sha256'],integration_makefile_commit=base,producer_commit=r['commit'],artifacts=artifacts,checks=dict(clean_link='PASS',check_nro='PASS',exact_input_comparison='PASS_RUNTIME_LIFT_ONLY',new_compile_receipt='PASS',bank='REUSED_E1_PASS_6_SCENARIOS',qemu='PASS_ACTUAL_HANDOFF_BOUNDARY_3_PATHS',visible_profile='PRESERVED_HASHES',global_provenance='NOT_ACCREDITED'),coverage=g['coverage'],limits=r['limits']+['QEMU exercises actual handoff code with Thread stubs; no Horizon/GPU','Crash remains without accredited resolution; physical test required'],gates=dict(review='PENDING',isa='PENDING',ftp=False),objects_recompiled_by_E2=0))
print('READY',sha(nro),flush=True)
