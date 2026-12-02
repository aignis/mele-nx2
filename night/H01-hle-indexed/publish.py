from pathlib import Path
import subprocess,os,json,hashlib,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/night-20261201/H01-hle-indexed';env=os.environ.copy();env['GIT_INDEX_FILE']=str(O/'publication.index')
def git(*args,input=None):return subprocess.check_output(['git','-C',str(R),*args],input=input,env=env).decode().strip()
assert (O/'verification.json').exists(),'finalize must complete first'
parent=git('rev-parse','integration/me1');current=git('rev-parse','HEAD');index=R/'.git/index';index_before=hashlib.sha256(index.read_bytes()).hexdigest()
identity={'integration_parent_commit':parent,'HEAD_preserved':current,'integration_reference_linux':json.loads((O/'repository-identity.json').read_text()),'explanation':'Publish as child of Windows integration/me1; frozen exact133 link does not compile checkout sources; Linux integration ref separately recorded, no ref synchronization or merge performed.'}
(O/'publication-identity.json').write_text(json.dumps(identity,indent=2))
git('read-tree',parent)
files=[p for p in O.rglob('*') if p.is_file() and p.suffix in ['.py','.json','.log'] and p.name!='publication.json']
for p in files:
 oid=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',oid,p.relative_to(R).as_posix())
commit=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1900: H01 isolated indexed HLE on exact133; clean link and startup dossier\n')
branches=['e2/t1900-H01-hle-indexed','entrega/1900-H01-hle-indexed']
for branch in branches:
 assert not git('branch','--list',branch);git('update-ref','refs/heads/'+branch,commit)
assert git('rev-parse','HEAD')==current and hashlib.sha256(index.read_bytes()).hexdigest()==index_before
(O/'publication.json').write_text(json.dumps({'commit':commit,'parent':parent,'branches':branches,'HEAD_preserved':current,'real_index_unchanged':True,'files':[p.relative_to(R).as_posix() for p in files],'binary_files_in_commit':False},indent=2));print(commit)
