"""Publish incremental F3 ISA only after every changed object and target binding pass."""
from pathlib import Path
import hashlib,json,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2330-af';E=O/'isa-evidence-t2334'
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
i=load(E/'identity-summary.json');d=load(E/'input-delta.json');v=load(O/'verification.json')
assert i['status']=='IDENTITIES_AND_BINDING_PASS'
for n,h in i['artifacts'].items():assert sha(O/n)==h
for x in d['inputs']:assert sha(Path(x['path']))==x['sha256']
changes=load(E/'changed-input-binding.json');scans=[]
for k,x in enumerate(changes):
 a=load(E/('object-%02d.json'%k));assert a['elf']==x['path'] and not a['prohibited'] and not a['observed_sme_sve'];assert x['all_executable_input_sections_accounted']
 scans.append(dict(path=x['path'],owner=x['owner'],sha256=x['sha256'],decoded_words=a['decoded_words']))
for n in ('segment-coverage','nro-elf-binding','libgcc-final'):assert load(E/(n+'.json'))['status']=='PASS'
g=load(E/'guards.json');assert g['readonly_zero'] and len(g['proofs'])==2
assert v['global_gate']['pass_zero_calls'] and v['global_gate']['pf_bridge_calls']==v['global_gate']['corpus_calls']==0
assert v['global_gate']['sha256']==i['artifacts']['F3-AF-ME1-nx2.elf']
dispatch=load(O/'dispatch-binding.json')['selected'];a=load(Path(dispatch['receipt']));assert '-mtp=soft' in a['command'] and a['object']['sha256']==dispatch['sha256']
corpus=[x for x in d['inputs'] if (Path(x['path']).name.startswith('code_') and Path(x['path']).suffix=='.o') or Path(x['path']).name=='guest_modules_synth.o'];assert len(corpus)==466
result=dict(task='T2334',status='PASS_ISA_ONLY_INCREMENTAL',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts=i['artifacts'],baseline='F3 T2309; accredited ISA T2317',baseline_ISA_sha256=i['reference_sha256'],ordered_LOAD_count=556,unique_inputs=i['direct_inputs'],unchanged_direct_inputs=i['unchanged_direct_inputs'],corpus_objects=466,corpus_changed=sum(not x['equal'] for x in corpus),changed_objects=scans,dispatch_mtp_soft=True,guards=g,proof_sha256={str(p.relative_to(E)):sha(p) for p in E.rglob('*') if p.is_file()},verification_sha256=sha(O/'verification.json'),limits=['Every changed object disassembled; unchanged inputs inherited by hash from F3 baseline; no repeated full ELF disassembly','No global source-to-object provenance or semantic equivalence claim','Map sections and final executable LOAD ranges bind changed objects/relocations; not complete control-flow proof','ISA only; no functional review, CPU/memory or physical gain claim; no compiler invoked'])
(O/'isa-t2334.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(scans),'changed',i['unchanged_direct_inputs'],'unchanged',flush=True)
