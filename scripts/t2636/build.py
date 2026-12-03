from pathlib import Path
import json,sys,subprocess,hashlib,shutil,time
from concurrent.futures import ThreadPoolExecutor
O=Path('/mnt/v/masseffect/me1-sw2/out/t2636');W=O/'work';R=W/'source';recipe=json.loads((O/'recipe.json').read_text())
sys.path.insert(0,str(R/'scripts/t1987'))
from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build(u):
 start=time.time();cmd=u['command'];src=Path(cmd[cmd.index('-c')+1]);obj=Path(cmd[cmd.index('-o')+1]);dep=Path(cmd[cmd.index('-MF')+1]);gp=src.relative_to(R).as_posix();saved=O/u['unit'];rec=O/(u['unit']+'.receipt.json')
 if saved.exists() and rec.exists():
  previous=json.loads(rec.read_text());assert sha(saved)==previous['object']['sha256'];return dict(member=u['unit'],path=str(saved),sha256=sha(saved),retained=True)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj)+'.dependencies'
 p=subprocess.run(probe,cwd=W,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in deps if Path(p).is_file()}
 headers=[(Path(p).resolve().relative_to(R.resolve()).as_posix().replace('header-overlay/','renderer/base133/base/'),p)for p in before if Path(p).is_relative_to(R) and p!=str(src)]
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-3000:]);assert all(sha(p)==h for p,h in before.items())
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 (O/(u['unit']+'.dependencies.json')).write_text(json.dumps(before,indent=2));shutil.copy2(obj,saved)
 print('PASS compiled',u['unit'],round(time.time()-start,1),'s',flush=True)
 return dict(member=u['unit'],path=str(saved),sha256=sha(saved),receipt=str(rec),receipt_sha256=sha(rec),seconds=time.time()-start)
start=time.time()
with ThreadPoolExecutor(max_workers=3)as pool:rows=list(pool.map(build,recipe['units']))
(O/'objects.json').write_text(json.dumps(dict(task='T2636',source_commit=recipe['source_commit'],objects=rows,seconds=time.time()-start),indent=2))
