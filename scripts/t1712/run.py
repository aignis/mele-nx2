import json,hashlib,subprocess,struct,collections,re
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');BASE=ROOT/'out/136-profile-owner-prepared';OUT=BASE/'isa-evidence';OUT.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else ROOT/p
V=read(BASE/'verification.json');P=read(BASE/'provenance-manifest.json');R=read(BASE/'compose-recipe.frozen.json');C=ROOT/'out/128c-profile-visible-prepared';CI=read(C/'isa-final.json');CV=read(C/'verification.json')
initial={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()};assert all(initial[k]==v['sha256'] for k,v in V['artifacts'].items())
assert CI['status']=='PASS'
for k,key in [('nro','nro_sha256'),('elf_final','elf_sha256'),('map','map_sha256')]:assert sha(resolve(CV['artifacts'][k]['path']))==CI['hashes'][key]
assert sha(C/'verification.json')==R['base_verification_sha256']
inv=read(C/'inherited-inventory.json');assess=read(C/'provenance-assessment.json');runtime=dict(inv['inherited_runtime']);runtime.update({n:assess['e1_changed_objects_verified_by_hash'][n] for n in ['lift_session.o','lift_overlay.o']})
for n in ['lift_heap.o','lift_heap_core.o']:runtime.pop(n)
assert len(runtime)==64
B=read(ROOT/'out/128b-on133-driver-profile-prepared/receipt.json')
verified={}
for n,m in P['linked_objects'].items():
 actual=sha(m['path']);assert actual==m['selected_sha256'],n
 verified[n]={'path':m['path'],'sha256':actual}
changed=[n for n,h in runtime.items() if verified[n]['sha256']!=h];assert changed==['runtime_lift.o']
assert verified['runtime_lift.o']['sha256']==R['object_sha256'] and runtime['runtime_lift.o']==R['old_object_sha256']
for n,h in B['corpus_hashes'].items():assert verified['corpus/'+Path(n).name]['sha256']==h
expected_archives={s:h for s,h in B['effective_archives'].items() if not s.endswith('/libguest_profiler_switch.a') and 'libshadps4_videocore_sw2' not in s}
expected_archives[str(C/'libguest_profiler_switch-128c.a')]=CI['hashes']['profiler_archive_sha256']
expected_archives[str(ROOT/'out/profile-lifecycle-fix/libshadps4_videocore_sw2-t1662.a')]=CI['hashes']['renderer_archive_sha256']
for s,h in expected_archives.items():assert verified['archive/'+s]['sha256']==h
assert set(verified)==set(runtime)|{'corpus/'+Path(n).name for n in B['corpus_hashes']}|{'archive/'+s for s in expected_archives}
for s,x in B['configs'].items():assert sha(resolve(s))==x['sha256']
loads=lambda p:re.findall(r'^LOAD (.+)$',Path(p).read_text(),re.M)
a=loads(resolve(CV['artifacts']['map']['path']));b=loads(resolve(V['artifacts']['map']['path']));oldprof=next(s for s in a if s.endswith('/libguest_profiler_switch-128c.a'));assert [oldprof if s==str(C/'libguest_profiler_switch-128c.a') else s for s in b]==a
assert [n for n,m in P['objects'].items() if m['kind']=='new']==['runtime_lift.o']
auditor=ROOT/'out/isa-candidate-runner/templates/audit.py';assert sha(auditor)==CI['hashes']['accredited_auditor_sha256']
subprocess.run(['python3',str(auditor),verified['runtime_lift.o']['path'],str(OUT/'runtime_lift.json')],check=True)
obj=read(OUT/'runtime_lift.json');assert not obj['prohibited'] and not obj['observed_sme_sve']
dump(OUT/'input-hashes.json',verified)
print('Identities PASS: runtime_lift only; full ELF audit starting',flush=True)
ELF=resolve(V['artifacts']['elf_final']['path']);subprocess.run(['python3',str(auditor),str(ELF),str(OUT/'full-elf.json')],check=True)
audit=read(OUT/'full-elf.json');assert not audit['prohibited'];assert len(audit['observed_sme_sve'])==20 and all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in audit['observed_sme_sve'])
exec((Path(__file__).parent/'elf_checks.py').read_text())
final={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()};assert final==initial
for n,m in verified.items():assert sha(m['path'])==m['sha256']
dump(BASE/'isa-final.json',dict(task='T1712 (ISA propiedad del perfil)',status='PASS_ISA_ONLY',verdict='PASS_ISA_ONLY',scope='FULL_ELF_PLUS_CHANGED_RUNTIME_OBJECT',scope_policy='#745',global_pass=False,global_provenance='NOT_ACCREDITED_INHERITED_HASH_ONLY',hashes_initial=initial,hashes_final=final,control_isa_sha256=sha(C/'isa-final.json'),control_nro_sha256=CI['hashes']['nro_sha256'],control_elf_sha256=CI['hashes']['elf_sha256'],auditor_sha256=sha(auditor),changed_objects={'runtime_lift.o':dict(verified['runtime_lift.o'],decoded_words=obj['decoded_words'],prohibited=0)},unchanged_runtime=63,unchanged_corpus=466,unchanged_archives=len(expected_archives),load_order_exact=True,configs_unchanged=True,source_object_coverage=V['coverage'],input_hashes=str(OUT/'input-hashes.json'),executable_coverage=cov,segments=seg_cov,guards=read(OUT/'guards.json'),prohibited=0,remaining_guarded_observations=20,limits=V['limits']+['Static ISA only; no Horizon/GPU execution or physical gameplay validation. Inherited objects conserved by hash, source to object not accredited.'],candidate_modified=False,candidate_recompiled=False,ftp_used=False,retention_holder_touched=False,physical_validation=False))
print('PASS_ISA_ONLY',flush=True)
