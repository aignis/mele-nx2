from pathlib import Path
import subprocess,os,json,hashlib,datetime
H=Path(__file__).resolve().parent;ROOT=H.parents[1];O=ROOT/'out/night-20261201/fast-strlen';R=Path('/home/icasula/e1-spin-fastpath/src');B=Path('/tmp/me1-build/t1833')
def git(*args,**kw):return subprocess.check_output(['git',*args],cwd=R,**kw)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
recipe=json.loads((O/'compose-recipe.json').read_text());assert recipe['objects_ready'];assert sha(O/'ON/lift_dispatch.o')==recipe['objects'][0]['sha256'];binding={str(p.relative_to(ROOT)):sha(p) for p in H.rglob('*') if p.is_file()};(O/'execution-source-binding.json').write_text(json.dumps(dict(sha256=binding,note='Final exact bank sources published with delivery commit; compile receipts cite earlier source commit for unchanged candidate/headers.'),indent=2)+'\n')
# Add binding to sealed recipe without changing binary or other evidence.
recipe['evidence']['execution-source-binding.json']=sha(O/'execution-source-binding.json');(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
parent=json.loads((O/'precompile-remote.json').read_text())['commit'];env=os.environ.copy();env['GIT_INDEX_FILE']=str(B/'final.index');subprocess.run(['git','read-tree',parent],cwd=R,env=env,check=True)
files=[p for p in H.rglob('*') if p.is_file()]+[p for p in O.rglob('*') if p.is_file() and p.suffix in ['.json','.log'] and p.name!='publication.json']
for p in files:
 rel=str(p.relative_to(ROOT));blob=git('hash-object','-w','--stdin',input=p.read_bytes()).decode().strip();subprocess.run(['git','update-index','--add','--cacheinfo','100644',blob,rel],cwd=R,env=env,check=True)
tree=subprocess.check_output(['git','write-tree'],cwd=R,env=env,text=True).strip();commit=git('commit-tree',tree,'-p',parent,input='T1833 seal isolated strlen ON object and real-bridge contracts\n',text=True).strip();branch='entrega/1833-fast-strlen'
for ref in ['e2/t1833-strlen',branch]:
 subprocess.run(['git','update-ref','refs/heads/'+ref,commit],cwd=R,check=True);subprocess.run(['git','push','origin',ref],cwd=R,check=True);remote=git('ls-remote','origin','refs/heads/'+ref,text=True).split()[0];assert remote==commit
assert git('status','--porcelain',text=True)==''
(O/'publication.json').write_text(json.dumps(dict(commit=commit,branch=branch,remote_sha=remote,push_verified=True,repo=str(R),source_commit=parent,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n');print('PUBLISHED',branch,commit,remote)
