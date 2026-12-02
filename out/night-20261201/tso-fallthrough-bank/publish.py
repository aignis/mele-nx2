from pathlib import Path
import subprocess,os,json,datetime,hashlib,shutil,sys
O=Path(__file__).resolve().parent;R=O.parents[2];repo='/home/icasula/e1-spin-fastpath/src';phase=sys.argv[1]
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1881-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
branches=['e2/t1881-tso-fallthrough-bank','entrega/1881-tso-fallthrough-bank'];parent='1e8feef530b67d46f4cd34a6245ca478d29fba2e' if phase=='pre' else json.loads((O/'prepublication.json').read_text())['commit']
identity={'phase':phase,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':parent,'head':git('rev-parse','HEAD'),'integration':git('rev-parse','integration/me1'),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode(),'scope':'Linux/AArch64 isolated bank only, no corpus/runtime changes'}
assert min(identity['free_bytes'].values())>40*1024**3
(O/(phase+'-identity.json')).write_text(json.dumps(identity,indent=2)+'\n')
if phase=='pre':
 for b in branches: assert not git('ls-remote','origin','refs/heads/'+b)
git('read-tree',parent)
files=[p for p in O.iterdir() if p.is_file() and p.suffix in ['.py','.c','.h','.S','.ld','.json','.log','.txt'] and p.name not in ['publication.json']]
for p in files:
 assert p.stat().st_size<8*1024**2
 blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=('T1881 '+phase+': isolated AArch64 TSO fallthrough bank\n').encode());remote={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,'0'*40 if phase=='pre' else parent);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remote[b]=git('ls-remote','origin','refs/heads/'+b);assert remote[b].split()[0]==commit
assert git('rev-parse','HEAD')==identity['head'] and git('rev-parse','integration/me1')==identity['integration']
receipt={'phase':phase,'commit':commit,'remote':remote,'push_verified':True,'files':{str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
(O/('prepublication.json' if phase in ['pre','source'] else 'publication.json')).write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'phase':phase,'commit':commit,'push_verified':True,'files':len(files)}))
