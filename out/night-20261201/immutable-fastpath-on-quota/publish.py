from pathlib import Path
import subprocess,os,json
D=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');repo='/home/icasula/e1-spin-fastpath/src';T=Path('/tmp/me1-build/t1810');T.mkdir(exist_ok=True,parents=True);env=os.environ.copy();env['GIT_INDEX_FILE']=str(T/'publication-index')
def git(*a,input=None):return subprocess.check_output(['git','-C',repo,*a],input=input,env=env).decode().strip()
branch='entrega/1810-immutable-fastpath-on-quota';old=git('branch','--list',branch);parent=git('rev-parse',branch if old else 'entrega/1806-I02-quota-native');git('read-tree',parent)
for p in D.iterdir():
 if p.is_file() and p.suffix in ['.py','.c','.S','.h','.json','.log'] and p.name!='publication.json':
  obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1810: immutable lookup on exact native quota correction\n');git('update-ref','refs/heads/'+branch,c);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==c
(D/'publication.json').write_text(json.dumps(dict(branch=branch,commit=c,remote=remote,repository=repo),indent=2));print(c)
