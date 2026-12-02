from pathlib import Path
import subprocess,os,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/L01-renderer-lab';repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']=str(O/'git-index-t1779')
def git(*a,input=None):return subprocess.check_output(['git','-C',repo,*a],input=input,env=env).decode().strip()
b='entrega/1779-L01-TLS';parent='7413739e98b89915ccd5e65f513bd7f40248451c';git('read-tree',parent)
report=json.loads((O/'tls-equivalence.json').read_text());assert report['status']=='PASS_STATIC_TLS_EQUIVALENCE'
for p in [O/n for n in ['tls-audit.py','tls-equivalence.json','tls-words.json','tls-consumers.json','publish-t1779.py']]:
 h=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',h,str(p.relative_to(R)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1779 prove L01 TLS initialization equivalence to 133\n');git('update-ref','refs/heads/'+b,c);print(git('push','origin','refs/heads/'+b+':refs/heads/'+b));remote=git('ls-remote','origin','refs/heads/'+b);assert remote.split()[0]==c
(O/'publication-t1779.json').write_text(json.dumps(dict(branch=b,commit=c,remote=remote),indent=2));print(c)
