"""Publish metadata to a local commit using an isolated index; network steps are separate."""
from pathlib import Path
import subprocess,os,json,hashlib
D=Path(__file__).resolve().parent;ROOT=D.parents[2];repo=str(ROOT);env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1885-meta-index';env['GIT_OPTIONAL_LOCKS']='0'
def git(*a,data=None):return subprocess.check_output(['git','-c','safe.directory='+repo,'-C',repo,*a],input=data,env=env).decode().strip()
parent=git('rev-parse','e2/t1885-tso-real-object');real_index=hashlib.sha256((ROOT/'.git/index').read_bytes()).hexdigest();head=git('rev-parse','HEAD');git('read-tree',parent)
for name in ['generate.py','publish.py','verification-first-cut.json','verification.json','single-site.patch','emitted-remap.json','decoded-edges.json','independent_audit.py','independent-audit.json']:
 p=D/name
 if not p.exists():continue
 blob=git('hash-object','-w','--stdin',data=p.read_bytes());git('update-index','--add','--cacheinfo','100644',blob,str(p.relative_to(ROOT)))
commit=git('commit-tree',git('write-tree'),'-p',parent,data=b'T1885: exact OFF reuse and bounded single-site real-object prototype\n')
for b in ['e2/t1885-tso-real-object','entrega/1885-tso-real-object']:git('update-ref','refs/heads/'+b,commit,parent)
assert hashlib.sha256((ROOT/'.git/index').read_bytes()).hexdigest()==real_index and git('rev-parse','HEAD')==head
print(commit)
