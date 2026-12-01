#!/usr/bin/env python3
import json, hashlib, subprocess, struct, collections
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2'); BASE=ROOT/'out/135-cached-upload-prepared'; OUT=BASE/'isa-evidence'
OUT.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(p,d):Path(p).write_text(json.dumps(d,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else ROOT/p
V=read(BASE/'verification.json');P=read(BASE/'provenance-manifest.json');R=read(BASE/'composition-recipe.json')
initial={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()}
assert all(initial[k]==v['sha256'] for k,v in V['artifacts'].items())
assert initial['nro']=='edd9df4253525493658e1284697057abbf2f3b18f9b3835d195d73ca38596cf5'
control=ROOT/'out/133-savedata-names-prepared'; CI=read(control/'isa-final.json'); C=read(resolve(R['control']))
assert CI['status']=='PASS' and sha(resolve(R['control']))==CI['hashes']['identity_effective_sha256']==R['control_sha256']
for key,name in [('nro_sha256','133-savedata-names-ME1.nro'),('elf_sha256','133-savedata-names-ME1-nx2.elf')]:assert sha(control/name)==CI['hashes'][key]
for k,c in [('runtime_control','runtime'),('corpus_control','corpus'),('archives_control','effective_archives')]:assert R[k]==C[c]
verified={}
for n,m in P['linked_objects'].items():
 actual=sha(m['path']); assert actual==m['selected_sha256'],n
 verified[n]={'path':m['path'],'sha256':actual}
runtime_changed=[n for n,h in C['runtime'].items() if verified[n]['sha256']!=h]
assert set(runtime_changed)=={'runtime_lift.o','lift_overlay.o'}
assert 'cached_ui.o' in verified and 'cached_ui.o' not in C['runtime']
for n,h in C['corpus'].items(): assert verified['corpus/'+Path(n).name]['sha256']==h,n
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
A=read(BASE/'archive-comparison.json')
basearchive=Path(A['base_archive']);assert sha(basearchive)==C['effective_archives'][str(basearchive)]
def members(p):
 return {n:hashlib.sha256(subprocess.check_output([AR,'p',str(p),n])).hexdigest() for n in subprocess.check_output([AR,'t',str(p)],text=True).splitlines()}
assert members(basearchive)==A['before']
renderer=Path(R['temporary_dir'])/'libshadps4_videocore_sw2.a'
assert sha(renderer)==A['selected_archive_sha256'] and members(renderer)==A['after']
assert set(A['before'])==set(A['after'])
changed_members=[n for n in A['before'] if A['before'][n]!=A['after'][n]]
assert set(changed_members)==set(A['changed'])
for n,h in C['effective_archives'].items():assert sha(resolve(n))==h,n
for n,h in A['after'].items():assert verified['renderer/'+n]['sha256']==h,n
new=[n for n,m in P['objects'].items() if m['kind']=='new']
assert set(new)=={'runtime_lift.o','lift_overlay.o','cached_ui.o'}|{'renderer/'+n for n in changed_members}
auditor=ROOT/'out/isa-candidate-runner/templates/audit.py'
assert sha(auditor)==CI['hashes']['accredited_auditor_sha256']
changed={}
for n in new:
 dest=OUT/(n.replace('/','_')+'.json')
 subprocess.run(['python3',str(auditor),verified[n]['path'],str(dest)],check=True)
 a=read(dest);assert not a['prohibited'] and not a['observed_sme_sve']
 changed[n]={'sha256':verified[n]['sha256'],'decoded_words':a['decoded_words'],'prohibited':0,'receipt':P['objects'][n]['compile_receipt']}
dump(OUT/'input-hashes.json',verified)
print('All input identities verified; full ELF audit starts',flush=True)
ELF=resolve(V['artifacts']['elf_final']['path'])
subprocess.run(['python3',str(auditor),str(ELF),str(OUT/'full-elf.json')],check=True)
audit=read(OUT/'full-elf.json');assert not audit['prohibited']
assert len(audit['observed_sme_sve'])==20 and all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in audit['observed_sme_sve'])
exec((Path(__file__).parent/'elf_checks.py').read_text())
final={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()};assert final==initial
for n,m in verified.items():assert sha(m['path'])==m['sha256'],n
result={'task':'T1707 (ISA memoria cached)','status':'PASS_ISA_ONLY','verdict':'PASS_ISA_ONLY','scope':'FULL_ELF_PLUS_SEVEN_CHANGED_OBJECTS','scope_policy':'#745','scope_reason':'Runtime and renderer changed, full executable image audited; corpus unchanged by hash','global_pass':False,'global_provenance':'NOT_ACCREDITED_INHERITED_HASH_ONLY','source_object_coverage':V['source_object_coverage'],'hashes_initial':initial,'hashes_final':final,'control_isa_sha256':sha(control/'isa-final.json'),'control_nro_sha256':CI['hashes']['nro_sha256'],'control_elf_sha256':CI['hashes']['elf_sha256'],'control_receipt_sha256':sha(resolve(R['control'])),'auditor_sha256':sha(auditor),'changed_objects':changed,'unchanged_runtime':64,'runtime_added':['cached_ui.o'],'unchanged_corpus':466,'unchanged_renderer_members':183,'input_hashes':str(OUT/'input-hashes.json'),'executable_coverage':cov,'segments':seg_cov,'guards':read(OUT/'guards.json'),'prohibited':0,'remaining_guarded_observations':20,'inherited_classification':'conservados por hash, sin acreditar fuente a objeto','limits':V['limits']+['ISA static inspection does not execute Horizon or validate 10 minutes gameplay. QEMU selector evidence inherited, not rerun; Linux directed tests do not establish physical GPU recovery.'],'qemu_evidence_sha256':sha(BASE/'qemu-selector.json'),'qemu':read(BASE/'qemu-selector.json'),'candidate_modified':False,'candidate_recompiled':False,'ftp_used':False,'physical_validation':False}
dump(BASE/'isa-final.json',result)
print('PASS_ISA_ONLY; no global provenance PASS',flush=True)
