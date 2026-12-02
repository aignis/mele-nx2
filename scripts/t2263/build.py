"""Compile exactly the four consumers selected from T2227's complete 187-member depfiles.
Run in WSL: python3 THIS_SCRIPT COMMIT. T2217_TRACE=0 for next ordinary renderer.
"""
from pathlib import Path
import subprocess,sys,json,shutil,hashlib,tarfile,io,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2263-bindings');R=O/'source';W=Path('/tmp/me1-build/t2263');repo='/mnt/v/masseffect/me1-sw2';git=['git','--git-dir='+repo+'/.git'];commit=subprocess.check_output([*git,'rev-parse',sys.argv[1]],text=True).strip();old='/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/source';oldW='/tmp/me1-build/t2227'
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
O.mkdir(exist_ok=True);R.mkdir(exist_ok=True);W.mkdir(parents=True,exist_ok=True)
data=subprocess.check_output([*git,'archive',commit,'renderer','scripts/t1987/compile_with_receipt.py'])
with tarfile.open(fileobj=io.BytesIO(data)) as t:t.extractall(R,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
byhash={sha(p):str(p.relative_to(R)) for p in (R/'renderer').rglob('*') if p.is_file()}
header='renderer/base133/base/video_core/renderer_vulkan/vk_rasterizer.h'
byhash[hashlib.sha256(subprocess.check_output([*git,'show',commit+'^:'+header])).hexdigest()]=header
alias={}
for p in (Path(old)/'header-overlay').rglob('*'):
 if not p.is_file():continue
 h=sha(p);assert h in byhash,(p,h);rel=byhash[h];q=R/p.relative_to(old);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/rel,q);alias[str(q)]=rel
recipe=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2227-trace-switch/recipe.json').read_text());scans=[]
for u in recipe['units']:
 c=u['command'];p=Path(c[c.index('-MF')+1]);assert p.is_file(),p
 deps=p.read_text();affected='vk_rasterizer.h' in deps
 scans.append(dict(unit=u['unit'],depfile=str(p),depfile_sha256=sha(p),affected=affected))
selected=[u for u,s in zip(recipe['units'],scans) if s['affected']];assert len(selected)==4
(O/'dependency-scan.json').write_text(json.dumps(scans,indent=2)+'\n')
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
results=[]
for u in selected:
 cmd=[x.replace(old,str(R)).replace(oldW,str(W)).replace('-DT2217_TRACE=1','-DT2217_TRACE=0') for x in u['command']];src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);obj.parent.mkdir(parents=True,exist_ok=True);dep=Path(cmd[cmd.index('-MF')+1])
 # Fresh preprocessor dependencies, including the actual selected overlay header.
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(dep)
 p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();hs=[]
 assert any(x.endswith('/vk_rasterizer.h') for x in deps)
 for x in deps:
  p=Path(x)
  if p==src or not p.is_relative_to(R) or not p.is_file():continue
  hs.append((alias.get(x,str(p.relative_to(R))),x))
 rec=O/(u['unit']+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=repo,source_commit=commit,sources=[(str(src.relative_to(R)),str(src))],headers=hs,depfile=str(dep),depfile_repo_root=str(R))
 (O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2000:]);assert all(h['git_blob_sha256']==h['sha256_before']==h['sha256_after'] for h in receipt['sources']+receipt['headers'])
 dest=O/u['unit'];shutil.copy2(obj,dest);results.append(dict(unit=u['unit'],path=str(dest),sha256=sha(dest),receipt=str(rec),receipt_sha256=sha(rec)));print('PASS',u['unit'],flush=True)
(O/'objects.json').write_text(json.dumps(dict(source_commit=commit,scanned=187,affected=len(selected),objects=results,trace=0,archive_or_link=False),indent=2)+'\n')

