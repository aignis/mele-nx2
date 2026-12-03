"""Re-evaluate existing overwrite witness on the effective accepted corpus, never old approval."""
from pathlib import Path
import json,os,subprocess,hashlib,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2737/witness';O.mkdir(exist_ok=True);S=O/'sources';S.mkdir(exist_ok=True)
old=R/'out/t2382-fp-corpus-plan';port=json.loads((R/'out/t2737/port.json').read_text())
for row in port['rows']:
 p=S/(Path(row['member']).stem+'.s')
 if not p.exists():shutil.copyfile(row['source'],p)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==row['source_sha256']
over=json.loads((old/'overlay.json').read_text());snapshot=Path(next(k for k in over['Replace'] if k.endswith('go.mod'))).parent
# Original immutable overlays and old tests, new input/output only.
env=dict(os.environ,T2382_ROOT=str(O),T2382_IMAGE=str(R/'out/wt-yield/out/lift/guest_image.bin'),T2382_REASONS=str(R/'out/t2360-context-census/reasons.csv'),T2382_CENSUS=str(O/'census.json'))
cmd=['go','-C',str(snapshot),'test','-overlay',str(old/'overlay.json'),'./pkg/lifter','-run','^TestT2382Census$','-count=1','-v']
with (O/'go.log').open('w') as f:subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
x=json.loads((O/'census.json').read_text());ref=json.loads((old/'census.json').read_text());assert x['selected']==ref['selected'];assert len(x['selected'])==199
(O/'receipt.json').write_text(json.dumps(dict(status='PASS_REEVALUATED_EFFECTIVE_CORPUS_199_SITES',command=cmd,overlay_sha256=hashlib.sha256((old/'overlay.json').read_bytes()).hexdigest(),selected=x['selected'],limits=['Existing bounded local overwrite and old conservative liveness masks; guest bytes unchanged','No whole-game or exception-unmasking equivalence']),indent=2));print('PASS_REEVALUATED_199')

