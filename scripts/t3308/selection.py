"""Prepare combined object selection without linking or recompiling inherited units."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3308';G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=subprocess.check_output(G+['rev-parse','e2/t3314-verdict-hud'],text=True).strip();base=load(R/'out/t3280/link-selection.json');incoming=load(R/'out/t3309/selection.json');rows=[];selected=dict(base['selected']['switch']);corrected=load(R/'out/t3313/selection.json');incoming['objects']=[x for x in incoming['objects']if Path(x['path']).name!='lift_session.o']+corrected['objects']
for obj in incoming['objects']:
 p=Path(obj['path']);rec=load(obj['receipt']);assert sha(p)==obj['sha256']==rec['object']['sha256'] and rec['compile_returncode']==0
 changed=[];checked=[]
 for dep in rec['sources']+rec['headers']:
  if dep.get('origin')!='git':continue
  path=dep['git_path']
  try:blob=subprocess.check_output(G+['show',C+':'+path],stderr=subprocess.DEVNULL);h=hashlib.sha256(blob).hexdigest()
  except subprocess.CalledProcessError:h=None
  checked.append(path)
  if h!=dep['sha256_after']:changed.append(dict(path=path,compiled_sha256=dep['sha256_after'],integrated_sha256=h))
 old=[x for x in selected if Path(x).name==p.name];assert len(old)==1,old
 del selected[old[0]];selected[str(p)]=obj['sha256'];rows.append(dict(path=str(p),sha256=obj['sha256'],receipt=obj['receipt'],receipt_sha256=sha(obj['receipt']),source_commit=rec['sources'][0]['commit'],replaces=old[0],dependencies_checked=len(checked),dependency_differences=changed,eligible_current_sources=not changed))
result=dict(task='T3308',status='PROVISIONAL_SELECTION_NO_LINK',source_commit=C,selected=selected,T3309=rows,selection_source=str(R/'out/t3309/selection.json'),selection_source_sha256=sha(R/'out/t3309/selection.json'),corrected_session_selection=str(R/'out/t3313/selection.json'),corrected_session_selection_sha256=sha(R/'out/t3313/selection.json'),pending_rebuild=['T3296 calibration + selected consumers','T3298/T3306 backend + image/capture exit','T3304 context/OFF/runtime + final CP producer hooks','T3305 shared clock query endpoints and phase identities'],inherited='Conserved by hash; not full source attribution',global_pass=False,nro_linked=False)
(O/'joint-selection.json').write_text(json.dumps(result,indent=2));print('T3309 two receipt/object hashes verified; provisional combined selection; dependency differences:',[len(x['dependency_differences'])for x in rows])

