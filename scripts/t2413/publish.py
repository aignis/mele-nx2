"""Seal read-only final ISA evidence to the entire delivered NRO SHA256."""
from pathlib import Path
import hashlib,json,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2409-fp';E=R/'out/t2413-fp-final-isa'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
s=load(E/'binding-summary.json');r=load(E/'resolved-relocations.json');assert r['status']=='PASS' and r['error_count']==0
assert s['changed']==93 and s['additional_changed']==0
assert all(sha(O/n)==h for n,h in s['artifacts'].items())
proof={p.name:sha(p) for p in E.iterdir() if p.is_file() and p.name!='receipt.json'}
result=dict(task='T2413',status='PASS_ISA_ONLY_INCREMENTAL_FINAL_BINDING',NRO='out/t2409-fp/FP32-ME1.nro',NRO_sha256=s['artifacts']['FP32-ME1.nro'],artifacts=s['artifacts'],proof_sha256=proof,reference_ISA_sha256=s['reference_ISA_sha256'],object_ISA_sha256=s['object_ISA_sha256'],ordered_LOAD_count=s['LOAD_count'],unique_inputs=s['unique_inputs'],reused_object_audits=93,unchanged_inputs=460,additional_changed_inputs=0,resolved_executable_relocations=r['relocations'],resolved_veneers=r['resolved_veneers'],guards=load(E/'guards.json'),scripts={p.name:sha(p) for p in Path(__file__).parent.glob('*.py')},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),limits=['Inherited ISA policy and audits by exact hash; no repeated object scans','Resolved executable relocations checked for all 93 changed objects; unchanged inputs inherited from T2334','ISA and binding only; no semantic equivalence, source provenance, performance or Thor approval','Candidate artifacts untouched; no compiler or link invoked'])
(E/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['NRO_sha256'])
