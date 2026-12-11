"""Create isolated source snapshot: exact F1 production plus only 2.1/2.2."""
from pathlib import Path
import subprocess,os,json
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2191-f2a';O.mkdir(exist_ok=True)
assert not (O/'source-selection.json').exists(),'Refuse replacing frozen source selection'
def git(*args,**kw):return subprocess.check_output(['git',*args],**kw)
base=git('rev-parse','fea1d058').decode().strip();integration=git('rev-parse','integration/me1').decode().strip()
env=os.environ.copy();env['GIT_INDEX_FILE']=str(O/'source.index');git('read-tree',integration,env=env)
for prefix in ['renderer','runtime']:
 paths=git('ls-files','-z',prefix,env=env)
 subprocess.run(['git','update-index','--force-remove','-z','--stdin'],input=paths,env=env,check=True)
 subprocess.run(['git','update-index','-z','--index-info'],input=git('ls-tree','-rz',base,'--',prefix),env=env,check=True)
deltas=[]
for src in ['4ef2fe14','bd33f1ec']:
 paths=git('diff','--name-only','0f17de30',src,'--','renderer','runtime').decode().splitlines()
 for p in paths:
  subprocess.run(['git','update-index','--index-info'],input=git('ls-tree',src,'--',p),env=env,check=True)
 deltas+=paths
# Ensure tree differs from physical F1 production exactly in allowed paths.
tree=git('write-tree',env=env).decode().strip();changed=git('diff','--name-only',base,tree,'--','renderer','runtime').decode().splitlines();assert sorted(changed)==sorted(deltas)
commit=git('commit-tree',tree,'-p',integration,input=b'T2191 isolated F1 plus 2.1 and 2.2 source snapshot; no 2.3\n').decode().strip()
git('update-ref','refs/heads/e2/t2191-f2a-sources',commit);git('update-ref','refs/heads/entrega/2191-f2a-sources',commit)
(O/'source-selection.json').write_text(json.dumps(dict(task='T2191',source_commit=commit,integration_start=integration,physical_F1_source=base,allowed_production_delta=changed,excluded='All 2.3 and subsequent renderer/runtime changes; F1 unaffected'),indent=2)+'\n')
print(commit,len(changed))
