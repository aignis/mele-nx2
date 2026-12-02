from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hit-prologue';repo=Path('/home/icasula/e1-spin-fastpath/src');env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1865-publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',str(repo),*args],input=input,env=env).decode().strip()
parent=json.loads((O/'publication.json').read_text())['commit'] if (O/'publication.json').exists() else '7d3524fe1d5ef9dfeefea781e0bec0451cde322c'
identity={'repository':str(repo),'parent':parent,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'integration':git('rev-parse','integration/me1'),'status':git('status','--porcelain'),'df_root':subprocess.check_output(['df','-h','/']).decode()}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2)+'\n');git('read-tree',parent)
files=[R/'out/night-20261201/indirect-hit-prologue-prepare-t1865.py']+list(O.glob('*'))
for p in files:
 if p.is_file() and p.suffix in ['.py','.S','.h','.json','.log','.txt'] and p.name!='publication.json':
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1865: isolated indirect-hit prologue pilot and reproducible evidence\n')
for b in ['e2/t1865-indirect-hit-prologue','entrega/1865-indirect-hit-prologue']:
 git('update-ref','refs/heads/'+b,commit);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==commit
(O/'publication.json').write_text(json.dumps({'commit':commit,'branch':b,'remote':remote,'push_verified':True},indent=2)+'\n');print(commit,remote)
