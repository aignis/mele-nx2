#!/usr/bin/env python3
import json, hashlib, subprocess, struct, collections
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2')
OUT=ROOT/'out/128d-crash-ab-prepared/B/isa-evidence'
OUT.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''): h.update(b)
 return h.hexdigest()
def dump(p,d): p.write_text(json.dumps(d,indent=2)+'\n')
def read(p):return json.loads(Path(p).read_text())
def resolve(p):return Path(p) if p.startswith('/') else ROOT/p
V=read(OUT.parent/'verification.json'); C=read(ROOT/'out/128b-on133-driver-profile-prepared/verification.json')
initial={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()}
assert all(initial[k]==v['sha256'] for k,v in V['artifacts'].items())
for k in ('nro','elf_final','map'):
 assert sha(resolve(C['artifacts'][k]['path']))==C['artifacts'][k]['sha256']
controlisa=read(ROOT/'out/128b-on133-driver-profile-prepared/isa-final.json')
assert controlisa['status']=='PASS'
exec((Path(__file__).parent/'control.py').read_text())
I=read(OUT.parent/'identity-comparison.json'); R=read(OUT.parent/'composition-recipe.json'); P=read(OUT.parent/'provenance-manifest.json')
verified={}
for name,m in P['linked_objects'].items():
 actual=sha(m['path']); assert actual==m['selected_sha256'],name
 verified[name]={'sha256':actual,'path':m['path']}
for n,h in R['runtime_control'].items():
 if n!='lift_overlay.o':assert verified[n]['sha256']==h,n
for n,h in R['corpus_control'].items():
 # Corpus names may use normalized logical keys.
 matches=[v for k,v in verified.items() if k==n or v['path']==n or Path(v['path']).name==Path(n).name]
 assert any(v['sha256']==h for v in matches),n
assert len(R['runtime_control'])==66 and len(R['corpus_control'])==466
changed={}
auditor=ROOT/'out/isa-candidate-runner/templates/audit.py'
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
for n,m in I['new_objects'].items():
 assert sha(m['path'])==m['sha256'] and sha(m['receipt'])==m['receipt_sha256']
 dest=OUT/(n+'.json')
 subprocess.run(['python3',str(auditor),m['path'],str(dest)],check=True)
 a=read(dest);assert not a['prohibited'] and not a['observed_sme_sve']
 changed[n]={'sha256':m['sha256'],'decoded_words':a['decoded_words'],'prohibited':0}
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
prof=R['temporary_dir']+'/libguest_profiler_switch.a'
assert sha(prof)==read(ROOT/'out/128c-crash-ab/compose-B.json')['archive']['sha256']
members={}
for n in subprocess.check_output([AR,'t',prof],text=True).splitlines():
 members[n]=hashlib.sha256(subprocess.check_output([AR,'p',prof,n])).hexdigest()
assert members==I['archive_members_after']
assert [n for n in members if members[n]!=I['archive_members_before'][n]]==['switch_capture.c.o']
for n,h in I['control_archives'].items():
 if n.endswith('/libguest_profiler_switch.a'):continue
 assert sha(resolve(n))==h,n
ELF=resolve(V['artifacts']['elf_final']['path'])
print('Identity verified; full ELF ISA audit starts',flush=True)
subprocess.run(['python3',str(auditor),str(ELF),str(OUT/'full-elf.json')],check=True)
audit=read(OUT/'full-elf.json');assert not audit['prohibited']
assert len(audit['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in audit['observed_sme_sve'])
exec((Path(__file__).parent/'elf_checks.py').read_text())
final={k:sha(resolve(v['path'])) for k,v in V['artifacts'].items()}; assert initial==final
for n,m in P['linked_objects'].items():assert sha(m['path'])==verified[n]['sha256']
dump(OUT/'input-hashes.json',verified)
gate=read(OUT.parent/'provenance-gate.json')['provenance_manifest']
result={'task':'T1697 (ISA HUD aislado)','status':'PASS_ISA_ONLY','verdict':'PASS_ISA_ONLY','scope':'FULL_ELF_PLUS_CHANGED_OBJECTS','scope_reason':'Runtime changed: expanded under #745; incremental input identity also checked.', 'global_pass':False,'global_provenance':'NOT_ACCREDITED','provenance_gate':{'global_verdict':gate['global_verdict'],'delivery_allowed':gate['delivery_allowed'],'coverage':gate['coverage']},'inherited_classification':'conservados por hash, sin acreditar fuente a objeto','control':{'verification':str(ROOT/'out/128b-on133-driver-profile-prepared/verification.json'),'isa_status':controlisa['status'],'artifacts':C['artifacts']},'hashes_initial':initial,'hashes_final':final,'changed_objects':changed,'unchanged_runtime':65,'unchanged_corpus':466,'profiler_members':members,'input_hashes':str(OUT/'input-hashes.json'),'executable_coverage':cov,'segments':seg_cov,'guards':read(OUT/'guards.json'),'prohibited':0,'remaining_guarded_observations':20,'qemu':read(ROOT/'out/128d-crash-ab-prepared/qemu-checks.json'),'qemu_limits':'Directed source-function Linux AArch64 test only; no Horizon NRO, GPU, physical crash or 10-minute gameplay validation. Not rerun by ISA auditor.','candidate_modified':False,'candidate_recompiled':False,'ftp_used':False,'physical_validation':False}
dump(OUT.parent/'isa-final.json',result)
print('PASS_ISA_ONLY; global provenance not accredited',flush=True)
