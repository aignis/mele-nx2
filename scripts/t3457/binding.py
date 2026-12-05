"""Compare controlled producer inputs with final selected object provenance."""
import json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3457'
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
pins=load(O/'producer/sources.json');rows=load(R/'out/t3453/objects.json')['objects'];result=[]
for row in rows:
 rec=load(row['receipt']);sources=[];headers=[]
 for key,out in [('sources',sources),('headers',headers)]:
  for x in rec[key]:
   gp=x.get('git_path');bp=pins.get(gp)
   out.append(dict(path=gp,selected_sha256=x['sha256_after'],bank_sha256=bp['sha256']if bp else None,matched=bp['sha256']==x['sha256_after']if bp else None))
 # Compared source bytes must match. Missing/noncompiled consumers stay explicit.
 assert all(x['matched']is not False for x in sources),(row['member'],sources)
 result.append(dict(member=row['member'],sources=sources,headers=headers,bank_source_covered=all(x['matched']is True for x in sources),scope='Common producer input bytes only; fixture ELF and final Switch object are different binaries/toolchains'))
report=dict(task='T3457',members=result,uncovered_consumers=[x['member']for x in result if not x['bank_source_covered']],integral_binary_execution=False)
(O/'bank-source-binding.json').write_text(json.dumps(report,indent=2));d=load(O/'delivery.json');d['bank_source_binding']=dict(path=str(O/'bank-source-binding.json'),sha256=sha(O/'bank-source-binding.json'));d['identity_negatives']=dict(path=str(O/'identity-negative.json'),sha256=sha(O/'identity-negative.json'));d['bank_source_uncovered_consumers']=report['uncovered_consumers'];(O/'delivery.json').write_text(json.dumps(d,indent=2))
print('PASS compared original input sources; uncovered consumers:',','.join(report['uncovered_consumers']))
