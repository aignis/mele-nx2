#!/usr/bin/env python3
"""Inventory new index fences against the sealed 790422fb experimental bank."""
from pathlib import Path
from collections import Counter
import json,re,sys
out=Path(sys.argv[1]);baseline=Path('/home/icasula/e1-b1-review425-final3-20261124')
old=json.loads((baseline/'sources/b1-manifest.json').read_text());new=json.loads((out/'sources/b1-manifest.json').read_text())
oldrows={r['file']:r for r in old['rows']};added=[];diag=[];types=Counter();changed=[]
key=lambda s:(s['function'],s['guest_pc'],s['arm'],s['fence'])
for row in new['rows']:
 prev=oldrows[row['file']];before=Counter(map(key,prev['sites']));after=Counter(map(key,row['sites']))
 assert not before-after,(row['file'],'prior fence removed')
 difference=after-before;bykey={key(s):s for s in row['sites']}
 for k,count in difference.items():
  s=bykey[k];assert not re.search(r'\[\s*(?:RBP|EBP)\b',s['guest']),(row['file'],s)
  assert '[x6' not in s['arm'],(row['file'],s)
  vector=bool(re.search(r'\s(?:[bhsdqv]\d|\{v\d)',s['arm']))
  kind=('load' if s['fence']=='dmb ishld' else 'store')+('_vector' if vector else '_gpr')
  types[kind]+=count;added.extend([dict(file=row['file'],kind=kind,**s)]*count)
 diag.extend(dict(file=row['file'],**d) for d in row['index_diagnostics'])
 if row['output_sha256']!=prev['output_sha256']:changed.append(row['file']);assert difference
 else:assert not difference
assert len(added)==new['barriers']-old['barriers']
origins=Counter(d['origin'] for d in diag);unknown=[d for d in diag if d['origin']=='indeterminate']
(out/'index-added-sites.json').write_text(json.dumps(added,indent=2))
(out/'index-diagnostics.json').write_text(json.dumps(diag,indent=2))
(out/'index-indeterminate.json').write_text(json.dumps(unknown,indent=2))
summary=dict(baseline='790422fb',previous_barriers=old['barriers'],total_barriers=new['barriers'],added_barriers=len(added),added_text_bytes=4*len(added),types=dict(types),delta_changed_files=changed,diagnostic_origins=dict(origins),indeterminate=len(unknown),prior_fences_preserved=True,no_new_x6_fences=True)
(out/'index-summary.json').write_text(json.dumps(summary,indent=2));print(summary)
