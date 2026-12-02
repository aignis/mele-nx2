from pathlib import Path
import subprocess,os,json,sys
root=Path('/mnt/v/masseffect/me1-sw2'); out=root/'out/night-20261201/L01-renderer-lab/overlay'; repo='/home/icasula/e1-spin-fastpath/src'; env=os.environ.copy(); env['GIT_INDEX_FILE']=str(out/('git-index-'+sys.argv[1]))
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
b='entrega/1772-L01-renderer-lab'; parent=sys.argv[2];git('read-tree',parent)
paths=[p for p in out.iterdir() if p.suffix in ['.c','.h','.py','.txt','.json']]+[out.parent/'renderer_lab_v1.h']
for p in paths:
 h=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',h,str(p.relative_to(root)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=('T1772 renderer overlay adapter '+sys.argv[1]+'\n').encode());git('update-ref','refs/heads/'+b,c);print(git('push','origin','refs/heads/'+b+':refs/heads/'+b)); remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==c
(out/('publication-'+sys.argv[1]+'.json')).write_text(json.dumps(dict(branch=b,commit=c,remote=remote),indent=2)); print(c)
