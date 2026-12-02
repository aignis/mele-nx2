from pathlib import Path
import json,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2301-registry-diagnostic';E=O/'isa-evidence-t2307';B=R/'out/t2248-diagnostic'
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
i=load(E/'identity-summary.json');delta=load(E/'input-delta.json');v=load(O/'verification.json');base=load(B/'isa-t2253.json')
assert i['status']=='IDENTITIES_AND_BINDING_PASS' and base['status']=='PASS_ISA_ONLY'
for n,h in i['artifacts'].items():assert sha(O/n)==h
for x in delta['inputs']:assert sha(Path(x['path']))==x['sha256']
scans=[]
for k,x in enumerate(load(E/'changed-input-binding.json')):
 assert x['all_executable_input_sections_accounted']
 a=load(E/('object-%02d.json'%k));assert not a['prohibited'] and not a['observed_sme_sve'] and a['elf']==x['path']
 scans.append(dict(path=x['path'],sha256=x['sha256'],decoded_words=a['decoded_words']))
for x in v['readiness']['objects']:
 assert sha(Path(x['receipt']))==x['receipt_sha256'];a=load(Path(x['receipt']))
 assert a['compile_returncode']==0 and a['object']['sha256']==x['sha256']
 assert all(y['git_blob_sha256']==y['sha256_before']==y['sha256_after'] for y in a['sources']+a['headers'])
for n in ('segment-coverage','nro-elf-binding','libgcc-final'):assert load(E/(n+'.json'))['status']=='PASS'
g=load(E/'guards.json');assert g['readonly_zero'] and len(g['proofs'])==2
assert v['global_gate']['pass_zero_calls'] and v['global_gate']['pf_bridge_calls']==v['global_gate']['corpus_calls']==0
assert v['global_gate']['sha256']==i['artifacts']['F2-hilos-registro-ME1-nx2.elf']
result=dict(task='T2307',status='PASS_ISA_ONLY_INCREMENTAL',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts=i['artifacts'],baseline='1f653dabe56586065005bc3a778d85a79a83cdb6',baseline_ISA_sha256=sha(B/'isa-t2253.json'),verification_sha256=sha(O/'verification.json'),ordered_LOAD_count=558,unique_inputs=i['direct_inputs'],unchanged_direct_inputs=i['unchanged_direct_inputs'],changed_objects=scans,guards=g,proof_sha256={str(p.relative_to(E)):sha(p) for p in E.rglob('*') if p.is_file()},limits=['Only changed input objects disassembled; baseline full ISA inherited by whole-input hash and map binding; no fresh full-ELF sweep','Retained renderer/corpus/runtime/support equality does not newly accredit their source-to-object provenance','Target relocations bound by map sections and final executable LOAD ranges; not complete control-flow proof','ISA only; no functional review, CPU/memory gain or physical correctness claim; no compiler invoked'])
(O/'isa-t2307.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(scans),'changed',i['unchanged_direct_inputs'],'unchanged',flush=True)
