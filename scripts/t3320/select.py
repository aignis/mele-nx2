import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3320';G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','e2/t3320-exact-objects'],text=True).strip()
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=load(R/'out/t3319/selection.json');rows=[]
for obj in load(O/'objects.json')['objects']+load(R/'out/t3317/objects.json')['objects']:
 rec=load(obj['receipt']);assert sha(obj['path'])==obj['sha256']==rec['object']['sha256'];diff=[];deps=[]
 for d in rec['sources']+rec['headers']:
  if d.get('origin')!='git':continue
  h=hashlib.sha256(subprocess.check_output(G+['show',C+':'+d['git_path']])).hexdigest();deps.append(dict(path=d['git_path'],compiled=d['sha256_after'],integrated=h))
  if h!=d['sha256_after']:diff.append(d['git_path'])
 row=dict(obj,dependencies=deps,eligible=not diff,differences=diff);rows.append(row)
 if not diff:
  for p in list(s['selected']):
   if Path(p).name==Path(obj['path']).name:del s['selected'][p]
  s['selected'][obj['path']]=obj['sha256']
s.update(task='T3320',source_commit=C,updated_objects=rows,pending=['r0v3_capture.o deferred until T3318 final segments.inc and clock contract','runtime contracts from T3319 remain incomplete'],global_pass=False,nro_linked=False,prior_bank='out/t3319/bank.json',prior_bank_sha256=sha(R/'out/t3319/bank.json'))
(O/'selection.json').write_text(json.dumps(s,indent=2));print([(Path(r['path']).name,r['eligible'],r['differences'])for r in rows])
