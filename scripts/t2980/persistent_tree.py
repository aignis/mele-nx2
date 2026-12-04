"""Persistent checkpointed continuation; originals remain untouched."""
from pathlib import Path
import json,hashlib,subprocess,sys,datetime,importlib.util,traceback
O=Path('V:/masseffect/me1-sw2/out/t2980');HERE=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
status=O/'resume-status.json'
def save(state,**kw):status.write_text(json.dumps(dict(state=state,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),**kw),indent=2)+'\n')
try:
 spec=importlib.util.spec_from_file_location('pairs',HERE/'tree_pairs.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 m=json.loads((O/'tree-manifest.json').read_text());mod.gate(m);assert m['cpu_mask']=='1'
 old=O/'thor-tree';original=json.loads((old/'windows.json').read_text());assert len(original)==5
 for i,x in enumerate(original):
  mode='instruction'if i%2==0 else'block';assert x['leg']==i and x['mode']==mode and x['binary_sha256']==m[mode]['binary_sha256'];assert x['timing']['diagnostics']is False and x['timing']['traversals']==1152*256
  d=old/f'{i:02d}-{mode}';assert sha(d/'clocks.jsonl')==x['clocks_sha256'];assert 'PASS cases=1152 callbacks=576' in (d/'stdout').read_text()
 assert len({x['timing']['checksum']for x in original})==1
 assert not (old/'05-block/stdout').exists()
 resume=O/'thor-tree-resume';assert not resume.exists()
 nm=dict(m,output=str(resume));manifest=O/'tree-resume-manifest.json';manifest.write_text(json.dumps(nm,indent=2)+'\n')
 cut=dict(accepted_original_legs=[0,1,2,3],accepted_original_pairs=[1,2],unpaired_original_leg=4,first_repeated_leg=4,remaining_pairs=[3,4,5,6,7,8],original_output=str(old),resume_output=str(resume),original_windows_sha256=sha(old/'windows.json'),same_binary_hashes=True,same_core=0,same_repeats=256,diagnostics=False,stabilization_seconds=30,launcher_timeout_before=240,launcher_timeout_after=900,reason='Preserve complete pairs; repeat unpaired leg with its missing partner; timeout only affects launcher, no timed code change',resume_start_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
 (O/'session-cut.json').write_text(json.dumps(cut,indent=2)+'\n');save('RUNNING',cut=cut)
 subprocess.run([sys.executable,'-u',str(HERE/'resume_tree.py'),str(manifest),'--execute'],check=True)
 new=json.loads((resume/'windows.json').read_text());assert [x['leg']for x in new]==list(range(4,16))
 rows=[]
 for x in original[:4]+new:
  x=dict(x,source_session='original'if x['leg']<4 else'resume');rows.append(x)
 assert len({x['timing']['checksum']for x in rows})==1
 C=O/'thor-tree-combined';C.mkdir(exist_ok=False);(C/'windows.json').write_text(json.dumps(rows,indent=2)+'\n');(C/'evaluation.json').write_text(json.dumps(mod.evaluate(rows),indent=2)+'\n');cut['resume_end_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(C/'sessions.json').write_text(json.dumps(cut,indent=2)+'\n')
 subprocess.run([sys.executable,str(HERE/'final_tree.py'),'--out-only'],check=True)
 save('COMPLETE',pairs=8,receipt='out/t2980/tree-receipt.json')
except BaseException:
 save('FAILED',error=traceback.format_exc());raise
