from pathlib import Path
import subprocess,os,json,datetime,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';D=O/'tso-diamond-contract';report=O/'tso-diamond-contract.json';j=json.loads(report.read_text());assert j['counts']['requested_narrow_diamonds']==1474760 and j['independent_raw_validation']['sites']==1474760
j['required_tests'].append('Control-only layout: signed TBZ/TBNZ branch displacement within +/-32KiB, relocations/local labels, slow outlined-block reachability and join dominance; no fallthrough into slow block from another path.')
report.write_text(json.dumps(j,indent=2)+'\n')
repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1879-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
parent='7108fa990d9d4b7b3d23db3d78e593e6589c8e24';branches=['e2/t1879-tso-diamond-contract','entrega/1879-tso-diamond-contract']
identity={'task':'T1879','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':parent,'head':git('rev-parse','HEAD'),'status':git('status','--porcelain'),'integration':git('rev-parse','integration/me1'),'integration_remote':git('ls-remote','origin','refs/heads/integration/me1'),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode(),'vhdx':'Previously unresolved Ubuntu registry BasePath; no shutdown/compact or disk mutation','scope':'Research only; isolated index, no checkout/integration changes, no compilation.'}
(O/'tso-diamond-contract-identity-t1879.json').write_text(json.dumps(identity,indent=2)+'\n')
for b in branches:
 assert not git('ls-remote','origin','refs/heads/'+b)
 assert subprocess.run(['git','-C',repo,'show-ref','--verify','--quiet','refs/heads/'+b],env=env).returncode==1
git('read-tree',parent)
files=list(D.iterdir())+[report]+[O/('tso-diamond-contract-'+x+'t1879.py') for x in ['', 'finalize-','binding-','publish-']]+[O/'tso-diamond-contract-identity-t1879.json']
for p in files:
 assert p.is_file();blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1879: characterize effective133 TSO diamonds and control-only model\n');remotes={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,'0'*40);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remotes[b]=git('ls-remote','origin','refs/heads/'+b);assert remotes[b].split()[0]==commit
assert git('rev-parse','HEAD')==identity['head'] and git('rev-parse','integration/me1')==identity['integration']
receipt={'task':'T1879','commit':commit,'branches':branches,'remote':remotes,'push_verified':True,'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest()};(O/'tso-diamond-contract-publication-t1879.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
