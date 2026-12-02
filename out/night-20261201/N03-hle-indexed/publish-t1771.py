from pathlib import Path
import subprocess,os,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N03-hle-indexed';repo='/home/icasula/e1-spin-fastpath/src'
assert (O/'preflight.json').exists();env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1771-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='bc2f5fa64c3e53dce952043e4b268e90c0615d9d';branch='entrega/1771-N03-preflight';assert not git('branch','--list',branch)
git('read-tree',parent)
for p in O.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.json','.txt']:
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1771: freeze exact N02 inputs and N03 link commands pending HLE package\n');git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(O/'publication-t1771.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
