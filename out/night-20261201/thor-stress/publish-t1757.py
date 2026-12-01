from pathlib import Path
import subprocess,os,json
root=Path('/mnt/v/masseffect/me1-sw2'); out=root/'out/night-20261201/thor-stress'; env=os.environ.copy(); env['GIT_INDEX_FILE']=str(out/'git-index-t1757')
def git(*args,input=None): return subprocess.check_output(['git','-C','/home/icasula/e1-spin-fastpath/src',*args],input=input,env=env).decode().strip()
parent='a9ed5b92fd46f9eaf331b5e831fc5ccda43946d2'; git('read-tree',parent)
for n in ['receipt.json','publish-t1757.py']:
 p=out/n; h=git('hash-object','-w','--stdin',input=p.read_bytes()); git('update-index','--add','--cacheinfo','100644',h,str(p.relative_to(root)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1757: record existing ADB access unavailable, no Thor device\n'); b='entrega/1757-thor-stress'; git('update-ref','refs/heads/'+b,c); print(git('push','origin','refs/heads/'+b+':refs/heads/'+b)); remote=git('ls-remote','origin','refs/heads/'+b); assert remote.split()[0]==c; (out/'publication.json').write_text(json.dumps(dict(branch=b,commit=c,remote=remote),indent=2)); print(c,remote)
