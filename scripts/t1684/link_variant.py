#!/usr/bin/env python3
import pathlib,json,hashlib,subprocess,shutil,os,datetime,shlex,sys,re,struct
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/128d-crash-ab-prepared';F=pathlib.Path('/mnt/v/masseffect/build/t1681-ab')
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';GATE=R/'out/source-object-provenance-gate/check_nro.py'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(c,**kw):return subprocess.check_output([str(x) for x in c],**kw)
def members(p):
 names=run([AR,'t',p],text=True).splitlines();assert len(names)==len(set(names))
 return {n:hashlib.sha256(run([AR,'p',p,n])).hexdigest() for n in names}
def path(s):
 s=s.replace(chr(92),'/')
 if s.startswith('V:'):return pathlib.Path('/mnt/v'+s[2:].replace('\\','/'))
 return pathlib.Path(s) if s.startswith('/') else R/s
v=sys.argv[1];out=P/v;r=read(out/'composition-recipe.json');tmp=pathlib.Path(r['temporary_dir']);target=r['target']
assert sha(GATE)==r['check_nro_sha256']
compose=R/('out/128c-crash-ab/compose-'+v+'.json');e=read(compose);assert e['ready'], 'Variant not ready'
# Explicit compile-generated receipts are supplied as NAME=RECEIPT. No inferred or historical object provenance.
receipts={n:path(p) for n,p in [s.split('=',1) for s in sys.argv[2:]]}
expected={*r['changed_runtime'],r['changed_archive_member']};assert set(receipts)==expected
new={}
for n,recpath in receipts.items():
 rec=read(recpath)
 promoted=[x for x in e['objects'] if pathlib.PureWindowsPath(x['compile_receipt']).name==recpath.name];assert len(promoted)==1
 obj=path(promoted[0]['path']);assert sha(obj)==rec['object']['sha256']
 matches=[x for x in e['objects'] if pathlib.PureWindowsPath(x['compile_receipt']).name==recpath.name]
 assert len(matches)==1 and matches[0]['sha256']==sha(obj) and matches[0]['receipt_sha256']==sha(recpath)
 assert any(src.get('commit')==e['source_commit'] for src in rec.get('sources',[]))
 new[n]=dict(path=str(obj),sha256=sha(obj),receipt=str(recpath),receipt_sha256=sha(recpath))
 subset=dict(schema_version='2.0',linked_objects={n:dict(path=str(obj),selected_sha256=sha(obj))},objects={n:dict(kind='new',compile_receipt=str(recpath))})
 write(out/(n+'.receipt-selection.json'),subset)
 cmd=['python3',str(GATE),'--provenance-manifest',str(out/(n+'.receipt-selection.json')),'--json-out',str(out/(n+'.receipt-check.json'))]
 with (out/(n+'.receipt-check.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
for n in r['changed_runtime']:shutil.copyfile(new[n]['path'],tmp/n)
original=pathlib.Path(r['changed_archive']);archive=tmp/original.name;shutil.copyfile(original,archive)
member=r['changed_archive_member']; replacement=tmp/member;shutil.copyfile(new[member]['path'],replacement)
before=members(original);run([AR,'rD',archive,replacement]);after=members(archive)
assert set(before)==set(after)
delta=[n for n in before if before[n]!=after[n]];assert delta==[member],delta
assert after[member]==new[member]['sha256']
cmd=[s.replace(str(original),str(archive)) for s in r['link_command']]
for n,h in r['runtime_control'].items():assert sha(tmp/n)==new.get(n,{}).get('sha256',h),n
# Verify every inherited link input immediately before the clean link.
for s,h in r['archives_control'].items():assert sha(path(s))==h,s
for s,h in r['configs_control'].items():assert sha(path(s))==h['sha256'],s
for p in shlex.split((F/('corpus-'+v+'.rsp')).read_text()):assert sha(p)==r['corpus_control'][pathlib.Path(p).name]
assert not (F/(target+'.elf')).exists(),'Refuse stale final; inspect previous attempt before relinking'
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro';env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
with (out/'run-link.log').open('w') as f:subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
raw=F/(target+'.elf');final=F/(target+'-nx2.elf');nro=F/(target+'.nro')
with (out/'runtime-patch.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/patch_replay_libgcc.py'),str(raw),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
nacp=F/(target+'.nacp');shutil.copyfile('/mnt/v/masseffect/build/t128b-on133/128b-driver-profile-on133-ME1.nacp',nacp)
run(['/opt/devkitpro/tools/bin/elf2nro',final,nro,'--nacp='+str(nacp)])
with (out/'check_nro.log').open('w') as f:subprocess.run(['python3',str(GATE),str(nro),str(final),'--json-out',str(out/'check_nro.json')],stdout=f,stderr=subprocess.STDOUT,check=True)
# Compare actual linker LOAD sequence, retaining exact runtime/corpus/system library order.
control=R/'out/128b-on133-driver-profile-prepared'
def loads(p):return re.findall(r'^LOAD (.+)$',p.read_text(errors='replace'),re.M)
baseline=loads(control/'128b-driver-profile-on133-ME1.map');actual=loads(F/(target+'.map'))
actual=[str(original) if s==str(archive) else s for s in actual]
assert actual==baseline,[(i,a,b) for i,(a,b) in enumerate(zip(baseline,actual)) if a!=b][:10]
# Inherited objects and members remain explicitly unaccredited. No visible self-check claim.
manifest=dict(schema_version='2.0',task='T1684 (composiciones crash A/B)',delivery_mode='strict',visible_self_check=False,repo='/home/icasula/e1-spin-fastpath/src',linked_objects={},objects={})
def add(n,p,h,receipt=None):
 manifest['linked_objects'][n]=dict(path=str(p),selected_sha256=h)
 manifest['objects'][n]=dict(kind='new',compile_receipt=str(receipt)) if receipt else dict(kind='inherited',expected_sha256=h,classification='conservados por hash, sin acreditar')
for n,h in r['runtime_control'].items():
 entry=new.get(n);add(n,tmp/n,entry['sha256'] if entry else h,entry['receipt'] if entry else None)
for p in shlex.split((F/('corpus-'+v+'.rsp')).read_text()):add('corpus/'+pathlib.Path(p).name,p,r['corpus_control'][pathlib.Path(p).name])
for s,h in r['archives_control'].items():
 p=path(s)
 if p!=original:add('archive/'+s,p,h)
# Extract the changed archive to attest selection of the changed member and preserve all others by hash.
extracted=tmp/'archive-members';extracted.mkdir(exist_ok=True)
for n,h in after.items():
 p=extracted/n;p.write_bytes(run([AR,'p',archive,n]));entry=new.get(n)
 add('member/'+n,p,h,entry['receipt'] if entry else None)
write(out/'provenance-manifest.json',manifest)
with (out/'provenance-gate.log').open('w') as f:
 rc=subprocess.run(['python3',str(GATE),'--provenance-manifest',str(out/'provenance-manifest.json'),'--json-out',str(out/'provenance-gate.json')],stdout=f,stderr=subprocess.STDOUT).returncode
assert rc==1,'Inherited inputs must prevent global PASS'
gate=read(out/'provenance-gate.json')['provenance_manifest']
assert gate['coverage']['new_proven']==2 and gate['coverage']['new_failed']==0
assert all(x['reason']=='inherited_hash_only_no_linkage' for x in gate['missing_items'])
proof=dict(control=str(control/'verification.json'),runtime_changed=r['changed_runtime'],archive_changed=str(original),archive_member_changed=member,archive_members_before=before,archive_members_after=after,runtime_inherited=65,corpus_inherited=466,configs_inherited=7,load_order_exact=True,new_objects=new,control_archives=r['archives_control'],configs=r['configs_control'],global_source_object_provenance='NOT_ACCREDITED',inherited_classification='conservados por hash, sin acreditar',visible_self_check_claimed=False)
write(out/'identity-comparison.json',proof)
artifacts={}
for key,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',F/(target+'.map')),('nacp',nacp)]:
 dest=out/p.name;shutil.copyfile(p,dest);artifacts[key]=dict(path=str(dest.relative_to(R)),sha256=sha(dest),bytes=dest.stat().st_size)
bid=run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-n',final],text=True);match=re.search(r'Build ID: ([0-9a-f]+)',bid);assert match
artifacts['nro']['build_id']=match[1][:32]
write(out/'verification.json',dict(task='T1684 (composiciones crash A/B)',variant=v,status='READY_FOR_PARALLEL_REVIEW_AND_ISA',timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),control=str(control/'verification.json'),integration_makefile_commit=r['integration_makefile_commit'],compose_recipe=str(compose),compose_recipe_sha256=sha(compose),artifacts=artifacts,checks=dict(clean_link='PASS',check_nro='PASS',exact_input_comparison='PASS',load_order_exact=True,changed_compile_receipts='PASS',global_provenance='NOT_ACCREDITED',visible_self_check_claimed=False),identity_comparison=str((out/'identity-comparison.json').relative_to(R)),provenance_manifest=str((out/'provenance-manifest.json').relative_to(R)),objective='Superar loader 1; sin medicion de rendimiento',gates=dict(review='PENDING',isa='PENDING',ftp=False),objects_recompiled_by_E2=0))
print(v,'READY',sha(nro),flush=True)
