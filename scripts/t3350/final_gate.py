"""Final selected-input census, preserving the accepted inherited attribution limits."""
import json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3350';G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(G+['rev-parse','e2/t3350-closure'],text=True).strip()
s=load(R/'out/t3336/link-selection.json');incoming=[]
for t in ['t3344','t3348','t3349']:
 for row in load(R/'out'/t/'objects.json')['objects']:
  assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];incoming.append(row)
if (O/'objects.json').exists():incoming+=load(O/'objects.json')['objects']
objects={r['member']:r for r in s['objects']};objects.update({r['member']:r for r in incoming})
changed=set(subprocess.check_output(G+['diff','--name-only','691a1ffd',C],text=True).splitlines());rebuild=[];rows=[]
for name,row in objects.items():
 assert sha(row['path'])==row['sha256'],row['path']
 if not row.get('receipt'):continue
 rec=load(row['receipt']);assert rec['object']['sha256']==row['sha256']
 diff=[]
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git' or (x['git_path']not in changed and row not in incoming):continue
  h=hashlib.sha256(subprocess.check_output(G+['show',C+':'+x['git_path']])).hexdigest()
  if h!=x['sha256_after']:diff.append(x['git_path'])
 rows.append(dict(member=name,differences=diff))
 if diff:rebuild.append(dict(member=name,receipt=row['receipt'],differences=diff))
(O/'final-objects.json').write_text(json.dumps(dict(commit=C,objects=list(objects.values())),indent=2))
(O/'dependency-gate.json').write_text(json.dumps(dict(commit=C,rows=rows,rebuild=rebuild,inherited_limit='Accepted T3336 gate and its lift_threads added-declaration exception retained; no full source-to-object reaccreditation.'),indent=2))
print(json.dumps(rebuild,indent=2))
