from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');D=R/'out/night-20261201';O=D/'N02-indirect-counter';repo='/home/icasula/e1-spin-fastpath/src'
receipt=json.loads((D/'upload-receipt-t1769.json').read_text());assert receipt['complete'] and receipt['files'][0]['remote_size']==189616184 and receipt['files'][0]['published']
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1763-N02/index-t1769'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='aa8b0bafbbaf743cc9734b0064ff8a0495634a3e';branch='entrega/1769-upload-N02';assert not git('branch','--list',branch)
(D/'closure-t1769.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'parent':parent,'tree_status':git('status','--porcelain'),'quota':3,'physical_tests':'PENDING'},indent=2))
git('read-tree',parent)
for p in [D/'MANANA.md',O/'INSTRUCCIONES.txt',D/'upload-manifest-t1769.json',D/'upload-receipt-t1769.json',D/'gates-t1769.json',D/'closure-t1769.json',D/'publish-t1769.py']:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1769: upload approved N02 and document four-run morning route\n');git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(D/'publication-t1769.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
