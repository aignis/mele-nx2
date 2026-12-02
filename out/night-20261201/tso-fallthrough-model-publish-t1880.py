from pathlib import Path
import subprocess,os,json,datetime,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';report=O/'tso-fallthrough-model.json'
j=json.loads(report.read_text());assert j['status']=='PASS_ISOLATED_TRACE_MODEL_ONLY' and not j['global_pass']
assert j['model']['equivalence_cases']==276480 and j['model']['island_equivalence_cases']==276480
assert j['model']['nzcv_extra_cases']==4608 and j['model']['mapped_instruction_interior_cases']>0 and len(j['mutants'])==8
repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1880-publication-index'
def git(*args,data=None):return subprocess.check_output(['git','-C',repo,*args],input=data,env=env).decode().strip()
parent='87c1114a4325012939e897c734f4a4b4b5b88981';branches=['e2/t1880-tso-fallthrough-model','entrega/1880-tso-fallthrough-model']
status=subprocess.check_output(['git','-C',repo,'status','--porcelain']).decode()
identity={'task':'T1880','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent':parent,'head':git('rev-parse','HEAD'),'status_sha256':hashlib.sha256(status.encode()).hexdigest(),'status_entries':len(status.splitlines()),'integration':git('rev-parse','integration/me1'),'integration_remote':git('ls-remote','origin','refs/heads/integration/me1'),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'df_root':subprocess.check_output(['df','-h','/']).decode(),'windows_disk':'out/night-20261201/tso-fallthrough-model-windows-disk-t1880.json','scope':'Isolated model only; isolated index/commit-tree, no checkout/integration changes, no compilation.'}
(O/'tso-fallthrough-model-identity-t1880.json').write_text(json.dumps(identity,indent=2)+'\n')
for b in branches:
 assert not git('ls-remote','origin','refs/heads/'+b)
 assert subprocess.run(['git','-C',repo,'show-ref','--verify','--quiet','refs/heads/'+b],env=env).returncode==1
git('read-tree',parent)
files=[report]+[O/('tso-fallthrough-model-'+x+'t1880.'+ext) for x,ext in [('', 'py'),('publish-', 'py'),('identity-', 'json'),('windows-disk-', 'json'),('examples-', 'json')]]
for p in files:
 assert p.is_file();blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(R)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1880: model TSO fast fallthrough with primitive and layout contracts\n');remotes={}
for b in branches:
 git('update-ref','refs/heads/'+b,commit,'0'*40);git('push','origin','refs/heads/'+b+':refs/heads/'+b);remotes[b]=git('ls-remote','origin','refs/heads/'+b);assert remotes[b].split()[0]==commit
assert git('rev-parse','HEAD')==identity['head'] and git('rev-parse','integration/me1')==identity['integration']
# Confirm actual committed bytes and only authorized evidence paths changed.
assert subprocess.check_output(['git','-C',repo,'show',commit+':out/night-20261201/tso-fallthrough-model.json'])==report.read_bytes()
changed=git('diff-tree','--no-commit-id','--name-only','-r',commit).splitlines()
assert set(changed)=={str(p.relative_to(R)) for p in files}
receipt={'task':'T1880','commit':commit,'branches':branches,'remote':remotes,'push_verified':True,'report_sha256':hashlib.sha256(report.read_bytes()).hexdigest(),'files':changed,'model':j['model']};(O/'tso-fallthrough-model-publication-t1880.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'commit':commit,'remote':remotes,'push_verified':True,'files':len(changed),'interior_cases':j['model']['mapped_instruction_interior_cases']}))
