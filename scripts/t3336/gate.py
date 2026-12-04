import json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3336';O.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','e2/t3336-joint-candidate'],text=True).strip()
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
d=load(R/'out/t3330/link-selection.json');incoming=load(R/'out/t3334/objects.json')['objects']+[dict(member='backend.cpp.o',path=str(R/'out/t3336/backend.cpp.o'),receipt=str(R/'out/t3336/backend.cpp.o.receipt.json'))];changes=set(subprocess.check_output(G+['diff','--name-only','943cffed',C],text=True).splitlines());rows=[];rebuild=[]
objects={r['member']:r for r in d['objects']};objects.update({r['member']:r for r in incoming})
for name,row in objects.items():
 if not row.get('receipt'):continue
 rec=load(row['receipt']);diff=[]
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='git' or (x['git_path']not in changes and row not in incoming):continue
  h=hashlib.sha256(subprocess.check_output(G+['show',C+':'+x['git_path']])).hexdigest()
  if h!=x['sha256_after']:diff.append(x['git_path'])
 if name=='lift_threads.o' and diff==['runtime/switch/source/lift_joint_capture.h']:
  dep=next(x for x in rec['headers']if x['git_path']==diff[0]);blob=subprocess.check_output(G+['show',C+':'+diff[0]]);assert hashlib.sha256(blob.replace(b'void lift_joint_event_done(uint64_t ticket);\n',b'')).hexdigest()==dep['sha256_after'];rows.append(dict(member=name,inherited_preserved_by_hash=True,compatibility='Only added unused function declaration; no layout/signature change; inherited source-to-object not reaccredited',differences=diff));continue
 if diff:rebuild.append(dict(member=name,receipt=row['receipt'],differences=diff))
 rows.append(dict(member=name,differences=diff))
(O/'dependency-gate.json').write_text(json.dumps(dict(commit=C,rows=rows,rebuild=rebuild),indent=2));print(json.dumps(rebuild,indent=2))


