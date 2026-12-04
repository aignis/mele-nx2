"""Freeze final candidate identities before/after a selected-object visual bank.
Does not certify images or dwell: those require the final selected bank execution.
"""
from pathlib import Path
import argparse,json,hashlib,subprocess
p=argparse.ArgumentParser();p.add_argument('--selection',type=Path,required=True);p.add_argument('--nro',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
R=Path('/mnt/v/masseffect/me1-sw2');G=['git','--git-dir='+str(R/'.git')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(a.nro)==a.sha256
selection=json.loads(a.selection.read_text());rows=[]
objects=selection['objects']+[selection['archive']['backend']]
for obj in objects:
 receipt=Path(obj['receipt']);r=json.loads(receipt.read_text());assert sha(receipt)==obj['receipt_sha256'];assert sha(obj['path'])==obj['sha256']
 bindings=[]
 for unit in r.get('sources',[])+r.get('headers',[]):
  if unit.get('origin')!='git':continue
  blob=subprocess.check_output(G+['show',unit['commit']+':'+unit['git_path']]);actual=hashlib.sha256(blob).hexdigest();assert actual==unit['sha256_after']==unit['git_blob_sha256']
  bindings.append(dict(path=unit['git_path'],commit=unit['commit'],sha256=actual))
 rows.append(dict(member=obj['member'],object_sha256=obj['sha256'],receipt=str(receipt),receipt_sha256=sha(receipt),inputs=bindings))
archive=selection['archive'];assert sha(archive['archive'])==archive['archive_sha256'];assert sha(a.nro)==a.sha256
result=dict(task='T3281',status='IDENTITY_BOUND_VISUAL_EXECUTION_PENDING',nro=str(a.nro),nro_sha256=a.sha256,selection=str(a.selection),selection_sha256=sha(a.selection),archive=archive,objects=rows,reference='2fce5a736c723c092db98c88360c286850817bf3',limits='Identity binding alone does not establish source-to-object provenance, final linked member selection, image legibility or two-second result dwell.')
a.output.parent.mkdir(exist_ok=True,parents=True);assert not a.output.exists();a.output.write_text(json.dumps(result,indent=2));print(result['status'])
