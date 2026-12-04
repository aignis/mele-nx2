"""Verify E4 collection and retain exact failed bridge evidence."""
from pathlib import Path
import hashlib,json,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3139';rec=R/'out/t3138/collection/receipt.json';d=json.loads(rec.read_text());assert d['complete'] and d['closed'] and d['runs'][0]['verified']
for f in d['runs'][0]['files']:
 p=Path(f['local'].replace('\\','/').replace('V:/','/mnt/v/'));assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
s=json.loads((O/'summary.json').read_text());run=Path(s['run']);rows=[json.loads(l) for l in (run/'present-waits.jsonl').read_text().splitlines()];footer=rows[-1];assert footer['state']=='closed' and footer['dropped']==0
comp=json.loads((O/'comparison.json').read_text());needed={q for w in comp['telemetry']['f1']['windows'] for i in w['intervals'] for q in (i['seq']-1,i['seq'])};bad=[]
for line in (run/'t8-telemetry.log').read_text().splitlines():
 if 'SAMPLER seq=' not in line:continue
 f=dict(re.findall(r'(\w+)=([^ ]+)',line))
 if int(f['seq']) in needed and (f.get('present_bridge_valid')!='1' or f.get('present_before')!=f.get('present_after')):bad.append(f)
trace=json.loads((O/'invocations.json').read_text());s.update(collection_receipt=str(rec),collection_receipt_sha256=hashlib.sha256(rec.read_bytes()).hexdigest(),verified_files=len(d['runs'][0]['files']),footer=footer,invalid_required_bridges=bad,all_trace_ms_invocation=trace['ms_invocation'],all_trace_invocations=trace['frames'],anchor=comp['telemetry']['f1']['anchor'])
(O/'summary.json').write_text(json.dumps(s,indent=2));print(json.dumps(dict(footer=footer,bad_bridges=[dict(seq=r['seq'],valid=r.get('present_bridge_valid'),before=r.get('present_before'),after=r.get('present_after')) for r in bad],standalone_ms_invocation=trace['ms_invocation']),indent=2))
