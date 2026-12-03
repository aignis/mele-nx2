"""Run frozen targeted Switch compiler recipes with generated provenance receipts."""
import pathlib, json, subprocess, hashlib, shutil, sys, time
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2642'); W=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2642/work');(W/'objects').mkdir(parents=True,exist_ok=True)
R=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2632/work/source'); recipe=json.loads((O/'recipe.json').read_text()); sys.path.insert(0,str(R/'scripts/t1987'))
from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
rows=[]
for u in recipe['units']:
 cmd=u['command'];src=pathlib.Path(cmd[cmd.index('-c')+1]);obj=pathlib.Path(cmd[cmd.index('-o')+1]);dep=pathlib.Path(cmd[cmd.index('-MF')+1]);gp=src.relative_to(R).as_posix()
 # Reuse only an already receipted object from this exact frozen source.
 saved=O/u['unit']; recpath=O/(u['unit']+'.receipt.json')
 if saved.exists() and recpath.exists() and any(x.get('origin')=='generated' for x in json.loads(recpath.read_text())['sources']):
  previous=json.loads(recpath.read_text())
  assert all(x.get('commit',recipe['source_commit'])==recipe['source_commit'] and x.get('git_blob_sha256',x['sha256_before'])==x['sha256_before']==x['sha256_after'] for x in previous['sources']+previous['headers'])
  assert sha(saved)==previous['object']['sha256']
  rows.append(dict(member=u['unit'],path=str(saved),sha256=sha(saved),receipt=str(recpath),receipt_sha256=sha(recpath),source=str(src),source_sha256=sha(src)))
  print('PASS retained',u['unit'],flush=True)
  continue
 # Discover and snapshot all real compiler dependencies before compilation.
 probe=cmd.copy(); probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(W/'dependencies.txt')
 result=subprocess.run(probe,cwd=W,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE);assert result.returncode==0,result.stderr.decode()[-2000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
 before={p:sha(p) for p in deps if pathlib.Path(p).is_file()}; headers=[(pathlib.Path(p).resolve().relative_to(R.resolve()).as_posix().replace('header-overlay/','renderer/base133/base/'),p) for p in before if pathlib.Path(p).is_relative_to(R) and p!=str(src)]
 rec=O/(u['unit']+'.receipt.json')
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(rec),command=cmd,source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],sources=[(gp,str(src))],generated_sources=[recipe['T2638_correction']['scanner']],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(u['unit']+'.log')).write_text(stdout+stderr);assert rc==0,(u['unit'],stderr[-2000:])
 assert all(sha(p)==h for p,h in before.items()),'Dependency changed'
 assert all(x.get('git_blob_sha256',x['sha256_before'])==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 (O/(u['unit']+'.dependencies.json')).write_text(json.dumps(before,indent=2))
 target=O/u['unit'];shutil.copy2(obj,target);rows.append(dict(member=u['unit'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),source=str(src),source_sha256=sha(src)))
 print('PASS compiled',u['unit'],flush=True)
(O/'objects.json').write_text(json.dumps(dict(task=recipe.get('task','T2068'),source_commit=recipe['source_commit'],objects=rows,status='PASS_TARGETED_OBJECTS',nro=False,physical=False),indent=2))
