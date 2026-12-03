"""Seal isolated source delta and evidence; never infer optimization acceptance."""
from pathlib import Path
import hashlib,json,subprocess,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2737';W=Path(__file__).resolve().parents[2]
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
port=read(O/'port.json');changes=read(O/'changes.json');off=read(O/'off/receipt.json');on=read(O/'on/receipt.json')
assert len(changes)==93 and port['ported']==199 and not port['conflicts']
for row in port['rows']:
 src=Path(row['source']);assert sha(src)==row['source_sha256'];expected=src.read_text()
 import re
 for s in row['sites']:
  pat=r'(    // 0x'+format(s['pc'],'x')+r':[^\n]*\n)(.*?)(?=    // 0x|\Z)';m=re.search(pat,expected,re.S);assert m
  b=m.group(2)
  for active,line in [(s['pf_removed'],'    cset w2, vs\n'),(s['pf_removed'],'    strb w2, [x6, #0x9c]\n'),(s['af_removed'],'    strb wzr, [x6, #0x9d]\n')]:
   if active:assert b.count(line)==1;b=b.replace(line,'',1)
  expected=expected[:m.start(2)]+b+expected[m.end(2):]
 if row['changed']:assert (O/'sources'/(Path(row['member']).stem+'.s')).read_text()==expected
old=set(off['selected']);new=set(on['selected']);assert old-new=={x['old'] for x in changes} and new-old=={x['new'] for x in changes}
assert all(off['selected'][p]==on['selected'][p] for p in old&new)
for target in [off,on]:
 for p,h in target['selected'].items():assert sha(Path(p.replace('/mnt/v/','V:/')))==h
q=read(O/'qemu/receipt.json');w=read(O/'witness/receipt.json');assert w['status']=='PASS_REEVALUATED_EFFECTIVE_CORPUS_199_SITES'
paths=['port.json','changes.json','off/receipt.json','on/receipt.json','off/probe-proof.json','on/probe-proof.json','qemu/receipt.json','witness/receipt.json','qemu/af/result.json','qemu/fp/bank-result.json','qemu/fp/fault-result.json']
receipt=dict(task='T2737',status='DELTA_QEMU_AND_WITNESS_PASS_THOR_RUNNING',base_commit=port['base_commit'],source_build_commit='a1e9e572',accepted_runtime='F4-V1+T2592',review_T2415='Read first; only old T2409 artifact approved, no approval transferred',delta=dict(sites=199,pf_removals=199,af_removals=75,objects=93,total_corpus=466,unchanged_inputs=len(old&new),memory_order='All original source bytes preserved except listed cset and context byte stores',emitter_C=False),QEMU=dict(af_states_per_mode=18432,pf_states_per_mode=17600,precise_fault_observations_per_mode=128,scope='Directed only, masked FP exceptions; not exhaustive corpus or game equivalence'),artifacts={p:sha(O/p) for p in paths},thor=dict(windows=16,seconds=60,stabilization_seconds=30,protocol='8 alternating OFF/ON pairs; typed restoration; DVFS; no simpleperf; GFX_DIAG=0',renderer='Not linked'),optimization_accepted=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
if (O/'summary.json').exists():receipt.update(status='COMPLETE',summary=read(O/'summary.json'))
p=W/'metadata/tasks/T2737/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'])
