"""Prepare committed dependency union for four canonical Snapshots consumers."""
import os,json,subprocess,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3204';B=Path('/tmp/me1-build/t3204');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];plan=json.loads((O/'plan.json').read_text());files={}
contract=json.loads((R/'out/t3177/handoff.json').read_text())['contract']['headers']
for u in plan['units']:
 for row in u['receipt']['sources']+u['receipt']['headers']:
  if row['origin']!='git':continue
  gp=row['git_path'];pin='d51d6c1' if gp in contract else 'e267140a';oid=subprocess.check_output(G+['rev-parse',pin+':'+gp],text=True).strip();files[gp]=dict(oid=oid,pin=pin)
parent=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip();env=dict(os.environ,GIT_INDEX_FILE=str(B/'index'));subprocess.run(G+['read-tree',parent],env=env,check=True);subprocess.run(G+['update-index','--index-info'],input=''.join('100644 '+r['oid']+'\t'+p+'\n' for p,r in files.items()),text=True,env=env,check=True);tree=subprocess.check_output(G+['write-tree'],env=env,text=True).strip();c=subprocess.check_output(G+['commit-tree',tree,'-p',parent],input='T3204 canonical Snapshots 952 plus final published graphical V2 dependencies\n',text=True).strip();subprocess.run(G+['update-ref','refs/heads/e2/t3204-consumers',c],check=True)
(O/'source.json').write_text(json.dumps(dict(commit=c,branch='e2/t3204-consumers',files=files),indent=2)+'\n');print(c,flush=True)
