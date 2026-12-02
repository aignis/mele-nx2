from pathlib import Path
import subprocess,os,json,sys,datetime,shutil
root=Path('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/L01-renderer-lab';repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']=str(out/'git-index-final')
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
b='entrega/1772-L01-renderer-lab';parent=git('rev-parse',b);git('read-tree',parent)
for p in out.rglob('*'):
 if p.is_file() and p.suffix in ['.py','.c','.h','.json']:
  h=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',h,str(p.relative_to(root)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1772 L01 exact 133 composition and review dossier\n');git('update-ref','refs/heads/'+b,c);print(git('push','origin','refs/heads/'+b+':refs/heads/'+b));remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==c
(out/'publication-final.json').write_text(json.dumps(dict(branch=b,commit=c,remote=remote),indent=2));print(c)
