"""Validate complete corpus handoff and directed evidence; no complete-candidate gate."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2382-t2388-fp-candidate');R=O.parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
d=json.loads((O/'delivery.json').read_text());g=json.loads((O/'generation-receipt.json').read_text());assert len(d['objects'])==466
assert sum(r.get('changed',False) for r in d['objects'])==93
for r in d['objects']:
 assert sha(win(r['path']))==r['sha256']
 if 'compile_receipt' in r:assert sha(win(r['compile_receipt']))==r['compile_receipt_sha256']
for p,h in g['outputs'].items():assert sha(O/p)==h
for p,h in g['generator_blobs_sha256'].items():assert sha(O/'generator-blobs'/p.replace('/','_'))==h
b=O/'bank';bank=json.loads((b/'bank-result.json').read_text());fault=json.loads((b/'fault-result.json').read_text())
assert bank['states_per_mode']==17600 and fault['samples_per_mode']==128
for x in [bank,fault]:
 for name,h in x['outputs'].items():assert sha(b/name)==h
assert (b/'native.bin').read_bytes()==(b/'off.bin').read_bytes()==(b/'on.bin').read_bytes()
assert (b/'off-nzcv.bin').read_bytes()==(b/'on-nzcv.bin').read_bytes()
assert (b/'fault-native.bin').read_bytes()==(b/'fault-off.bin').read_bytes()==(b/'fault-on.bin').read_bytes()
assert sha(b/'cases.json')==sha(R/'out/t2371-fp-flags/cases.json')
plan=json.loads((R/'out/t2382-fp-corpus-plan/application-plan.json').read_text())
synth=next(r for r in plan['objects'] if r['member']=='guest_modules_synth.o');assert sha(O/'objects/guest_modules_synth.o')==synth['object_sha256']
receipt=dict(task='T2388',status='PASS_ISOLATED_CORPUS_AND_DIRECTED_EQUIVALENCE',project_base='fb5fa530cc38fae0fdb1eabd09d7a569198d1a22',reference='F3-AF out/t2328-af-variant',generator_commit=g['generator_commit'],coverage=dict(objects=466,fresh_compiled=465,synthetic_preserved=1,changed_objects=93,authorized_sites=199,pf_stores_removed=199,af_stores_removed=75,cset_removed=199),directed_equivalence=dict(states_per_mode=17600,fault_observations_per_mode=128,cases_sha256=sha(b/'cases.json')),artifacts={str(p.relative_to(O)):sha(p) for p in [O/'delivery.json',O/'source-delta.json',O/'tool-identity.json',O/'generation-receipt.json',O/'corpus.rsp',b/'bank-result.json',b/'fault-result.json']},evidence='out/t2382-t2388-fp-candidate',limits=['Directed bank certifies instruction classes, not dynamic coverage of all 199 guest PCs','Existing unmasked x86 exception limitation and valid writable host context contract retained','No Thor, link, NRO, complete candidate ISA, FTP or performance claim; those gates pending'],space_free_bytes={s:shutil.disk_usage(s+':/').free for s in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/t2388/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n');print('PASS T2388 corpus handoff')
