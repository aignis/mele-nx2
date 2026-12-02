from pathlib import Path
import subprocess,os,json,datetime,sys
O=Path(__file__).resolve().parent;R=O.parents[2];repo='/home/icasula/e1-spin-fastpath/src';env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/me1-build/t1783/publication-index'
def git(*args,input=None):return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
branch='entrega/1783-dead-flags';ref='refs/heads/'+branch
prior=git('for-each-ref','--format=%(objectname)',ref);parent=prior or 'dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707';git('read-tree',parent)
# Evidence and source only. Binaries, caches, listings and raw state dumps stay out of Git.
paths=[p for p in O.rglob('*') if p.is_file() and p.suffix in ['.py','.json','.go','.patch','.s','.S','.c'] and p.name!='publication.json']
for p in paths:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes());git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(R)))
tree=git('write-tree');commit=git('commit-tree',tree,'-p',parent,input=('T1783 local dead-flags pilot '+sys.argv[1]+'\n').encode());git('update-ref',ref,commit);git('push','origin',ref+':'+ref);remote=git('ls-remote','origin',ref);assert remote.split()[0]==commit
(O/'publication.json').write_text(json.dumps({'branch':branch,'commit':commit,'remote':remote,'parent':parent,'files':len(paths)},indent=2)+'\n');print(commit,remote)
