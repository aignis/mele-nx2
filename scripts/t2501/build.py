from pathlib import Path
import subprocess,sys,json,shutil,hashlib,tarfile,io,concurrent.futures,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2501-trace');R=Path('/tmp/me1-build/t2501/source');W=Path('/tmp/me1-build/t2501');repo='/mnt/v/masseffect/me1-sw2';git=['git','--git-dir='+repo+'/.git'];commit=sys.argv[1];old='/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/source';oldW='/tmp/me1-build/t2227'
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
O.mkdir(exist_ok=True,parents=True);R.mkdir(exist_ok=True,parents=True);data=subprocess.check_output([*git,'archive',commit,'renderer','runtime/switch/source','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:
 for m in t.getmembers():assert str((R/m.name).resolve()).startswith(str(R.resolve())+'/')
 t.extractall(R)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
byhash={sha(p):str(p.relative_to(R)) for p in (R/'renderer').rglob('*') if p.is_file()}
alias={}
for p in (Path(old)/'header-overlay').rglob('*'):
 if not p.is_file():continue
 gp=p.relative_to(Path(old)/'header-overlay').as_posix().removeprefix('src/')
 src=R/'renderer/base133/base'/gp
 assert src.is_file(),src
 q=R/p.relative_to(old);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,q);alias[str(q)]=str(src.relative_to(R))

recipe=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/recipe.json').read_text());(W/'objects').mkdir(exist_ok=True)
def scan(u):
 cmd=[x.replace(old,str(R)).replace(oldW,str(W)) for x in u['command']];src=Path(cmd[cmd.index('-c')+1]);dep=W/(u['unit']+'.deps');prev=Path(oldW)/(u['unit']+'.deps')
 prev=Path(u['command'][u['command'].index('-MF')+1]) if '-MF' in u['command'] else prev
 probe=[x for x in cmd if x!='-MD'];probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(dep)
 if '-MF' in probe:probe[probe.index('-MF')+1]=str(dep)
 p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,(u['unit'],p.stderr[-1200:]);text=dep.read_text()

 deps=text.replace('\\\n',' ').split(':',1)[1].split();uses=any(x.endswith('/t2217_trace.h') for x in deps)
 return dict(unit=u['unit'],command=cmd,source=str(src),dependencies=deps,affected=uses)
audit=json.loads(subprocess.check_output([*git,'show','64a13b96:metadata/tasks/T2227/verification.json'],text=True))
assert audit['closure_scanned']==187
units=[u for u in recipe['units'] if u['unit'] in audit['affected_members']]
assert len(units)==6
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:scans=list(pool.map(scan,units))
(O/'dependency-scan.json').write_text(json.dumps(scans,indent=2)+'\n');selected=[s for s in scans if s['affected']];print('AFFECTED',len(selected),[s['unit'] for s in selected],flush=True)
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
results=[]
for s in selected:
 cmd=s['command'];src=Path(s['source']);obj=Path(cmd[cmd.index('-o')+1]);obj.parent.mkdir(parents=True,exist_ok=True);dep=cmd[cmd.index('-MF')+1]
 hs=[]
 for x in s['dependencies']:
  p=Path(x)
  if p==src or not p.is_relative_to(R) or not p.is_file():continue
  hs.append((alias.get(x,str(p.relative_to(R))),x))
 rec=O/(s['unit']+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=s['unit'],receipt_path=str(rec),command=cmd,source_repo=repo,source_commit=commit,sources=[(str(src.relative_to(R)),str(src))],headers=hs,depfile=dep,depfile_repo_root=str(R))
 (O/(s['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(s['unit'],stderr[-2000:]);assert all(h['git_blob_sha256']==h['sha256_before']==h['sha256_after'] for h in receipt['sources']+receipt['headers'])
 dest=O/s['unit'];shutil.copy2(obj,dest);results.append(dict(unit=s['unit'],path=str(dest),sha256=sha(dest),receipt=str(rec),receipt_sha256=sha(rec)));print('PASS',s['unit'],flush=True)
(O/'objects.json').write_text(json.dumps(dict(source_commit=subprocess.check_output([*git,'rev-parse',commit],text=True).strip(),affected=len(selected),objects=results,archive_or_link=False),indent=2)+'\n')
