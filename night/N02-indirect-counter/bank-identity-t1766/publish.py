from pathlib import Path
import subprocess,os,json,datetime,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N02-indirect-counter';D=O/'bank-identity-t1766';repo='/home/icasula/e1-spin-fastpath/src'
assert json.loads((O/'bank-identity.json').read_text())['status']=='PASS_PUBLISHED_PAYLOAD_REEXECUTED'
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1763-N02/index-t1766'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='bf679585df5033906f26ee75022406d9879a3196';branch='entrega/1766-bank-identity';assert not git('branch','--list',branch)
(D/'closure.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'source_repo':repo,'parent':parent,'tree_status':git('status','--porcelain'),'compiled':False,'ftp':False},indent=2))
git('read-tree',parent)
for p in [O/'bank-identity.json',*D.glob('*.py'),*D.glob('*.log'),D/'closure.json']:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1766: bind republished QEMU banks to N02 provider and rerun affected payloads\n');git('update-ref','refs/heads/'+branch,commit);git('push','origin','refs/heads/'+branch+':refs/heads/'+branch);remote=git('ls-remote','origin','refs/heads/'+branch);assert remote.split()[0]==commit
(D/'publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote},indent=2));print(branch,commit,'push verified',remote)
