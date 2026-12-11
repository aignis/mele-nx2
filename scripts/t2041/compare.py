"""Compare complete ordered F1 inputs against the accepted F1a ISA input inventory."""
from pathlib import Path
import json,hashlib
from archive import members
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2033-f1';P=R/'out/t1992-f1a';E=O/'isa-evidence-t2041'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
parent=load(P/'isa-t1997.json');assert parent['status']=='PASS_ISA_ONLY'
for k,h in parent['artifacts'].items():assert sha(P/k)==h,k
assert sha(P/'link-index.json')==parent['candidate_link_index_sha256']
oldproof=P/'isa-evidence-t1995/input-delta.json';assert sha(oldproof)==parent['proof_sha256']['input-delta.json']
old_delta=load(oldproof);hashes={x['path']:x['sha256'] for x in old_delta['inputs']}
v=load(O/'verification.json');receipt=load(O/'receipt.json');assert v['link']==v['check_nro']=='PASS'
for k,x in receipt['artifacts'].items():assert sha(O/k)==x['sha256']==v['artifacts'][k]['sha256'],k
old=[l[5:].strip() for l in (P/'F1a-quota-no-profiler-ME1.map').read_text().splitlines() if l.startswith('LOAD ')]
new=[l[5:].strip() for l in (O/'F1-runtime-ME1.map').read_text().splitlines() if l.startswith('LOAD ')]
assert len(old)==len(new)==554
rows=[];seen=set()
for before,after in zip(old,new):
 if before=='linker stubs':assert after==before;continue
 assert Path(before).name==Path(after).name,(before,after)
 if after in seen:continue
 seen.add(after);expected=hashes[before];h=sha(after)
 assert sha(before)==expected,('Parent input changed',before)
 row=dict(kind='archive' if after.endswith('.a') else 'object_or_script',baseline=before,path=after,sha256=h,baseline_sha256=expected,equal_F1a=h==expected)
 if after.endswith('.a'):assert h==expected,'Changed archive requires explicit member audit'
 if Path(after).name=='libvideocore.a':
  bm=members(before);am=members(after);assert set(bm)==set(am)
  row['members']=[dict(member=n,sha256=hashlib.sha256(am[n]).hexdigest(),baseline_sha256=hashlib.sha256(bm[n]).hexdigest(),equal=am[n]==bm[n]) for n in am]
  assert all(m['equal'] for m in row['members']),'Changed archive requires explicit member binding'
 rows.append(row)
# No recorded map input may silently evade this comparison.
assert set(hashes)=={x['baseline'] for x in rows},(set(hashes)-{x['baseline'] for x in rows})
result=dict(task='T2041',status='INPUT_DELTA_ONLY_NO_ISA_VERDICT',parent_ISA_sha256=sha(P/'isa-t1997.json'),candidate_map_sha256=sha(O/'F1-runtime-ME1.map'),candidate_link_index_sha256=sha(O/'link-index.json'),ordered_LOAD_count=len(new),inputs=rows,changed_direct_inputs=sum(not x['equal_F1a'] for x in rows),renderer_members_preserved=next(len(x['members']) for x in rows if Path(x['path']).name=='libvideocore.a'))
(E/'input-delta.json').write_text(json.dumps(result,indent=2));print('INPUT_DELTA',result['changed_direct_inputs'],'changed',len(rows),'unique inputs')
