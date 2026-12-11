"""Select T3344 object, revalidate retained bank and enumerate changed dependencies."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3350';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','e2/t3350-closure'],text=True).strip()
def blob(p):return hashlib.sha256(subprocess.check_output(G+['show',c+':'+p])).hexdigest()
s=load(R/'out/t3336/link-selection.json');incoming=load(R/'out/t3344/objects.json')['objects']
for row in incoming:
 assert sha(row['path'])==row['sha256']
 assert sha(row['receipt'])==row['receipt_sha256']
 rec=load(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256']
 for x in rec['sources']+rec['headers']:
  if x.get('origin')=='git':assert blob(x['git_path'])==x['sha256_after'],x['git_path']
 old=[p for p in s['selected']['switch']if Path(p).name==row['member']];assert len(old)==1
 s['selected']['switch'].pop(old[0]);s['selected']['switch'][row['path']]=row['sha256']
 s['commands']['switch']=[row['path']if a==old[0]else a for a in s['commands']['switch']]
s['objects']=[r for r in s['objects']if r['member']not in {x['member']for x in incoming}]+incoming
changed=set(subprocess.check_output(G+['diff','--name-only','691a1ffd',c],text=True).splitlines());rebuild=[]
for row in s['objects']:
 if not row.get('receipt'):continue
 rec=load(row['receipt']);diff=[x['git_path']for x in rec['sources']+rec['headers']if x.get('origin')=='git'and x['git_path']in changed and blob(x['git_path'])!=x['sha256_after']]
 if diff:rebuild.append(dict(member=row['member'],differences=diff,receipt=row['receipt']))
tests=load(R/'out/t3344/tests.json');assert tests['status']=='PASS'and len(tests['cases'])==6
for p,h in tests['sources'].items():assert blob(p)==h,p
for case in tests['cases']:assert case['output']in (Path(case['path'])/'qemu.log').read_text()
pins=load(R/'out/t3347/preparation.json')['retained_evidence']
for row in pins:assert sha(row['path'])==row['sha256'],row['path']
s.update(source_commit=c,stage='WAITING_FINAL_DELTAS_AND_REBUILDS')
(O/'staged-selection.json').write_text(json.dumps(s,indent=2))
(O/'closure-gate.json').write_text(json.dumps(dict(commit=c,status='PASS_T3344_OBJECT_AND_REUSED_CLOSURE_BANK',tests_sha256=sha(R/'out/t3344/tests.json'),tests=tests,retained_evidence=pins,rebuild=rebuild,pending=['observation registration delta','settings provider and consumer delta','final dependency gate, clean link and check_nro','new SHA review and ISA'],complete=False,global_pass=False),indent=2))
print('PASS selected T3344 receipt and six retained QEMU cases; OFF/lifecycle evidence unchanged; pending rebuilds:',json.dumps(rebuild))
