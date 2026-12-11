import pathlib,json,subprocess,sys,hashlib,shutil
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2004-f2-owned-submit');R=O/'source';W=pathlib.Path('/tmp/me1-build/t2004');(W/'objects').mkdir(parents=True,exist_ok=True)
recipe=json.loads((O/'recipe.json').read_text());sys.path.insert(0,str(R/'scripts/t1987'))
from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
for bank in ['run_bank.py','worker_bank.py']:subprocess.run(['python3',str(R/'scripts/t2004'/bank),str(R),str(O)],check=True)
rows=[]
for u in recipe['units']:
 cmd=u['command'];src=pathlib.Path(cmd[cmd.index('-c')+1]);obj=pathlib.Path(cmd[cmd.index('-o')+1]);dep=pathlib.Path(cmd[cmd.index('-MF')+1]);gp=src.relative_to(R).as_posix()
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(W/'dependencies.txt')
 p=subprocess.run(probe,cwd=W,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert p.returncode==0,p.stderr.decode()[-3000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if pathlib.Path(p).is_file()}
 headers=[(pathlib.Path(p).relative_to(R).as_posix(),p) for p in before if pathlib.Path(p).is_relative_to(R) and p!=str(src)]
 alias=recipe['header_alias']
 if alias['path'] in before:headers.append((alias['git_path'],alias['path']))
 rec=O/(u['member']+'.receipt.json')
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=u['member'],receipt_path=str(rec),command=cmd,source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(u['member']+'.log')).write_text(stdout+stderr);assert rc==0,(u['member'],stderr[-3000:])
 assert all(sha(p)==h for p,h in before.items()),'Dependency changed'
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 (O/(u['member']+'.dependencies.json')).write_text(json.dumps(before,indent=2))
 target=O/u['member'];shutil.copy2(obj,target);rows.append(dict(member=u['member'],path=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),source=str(src),source_sha256=sha(src)))
 print('PASS compiled',u['member'],flush=True)
(O/'objects.json').write_text(json.dumps(dict(task='T2004',source_commit=recipe['source_commit'],objects=rows,status='PASS_TARGETED_OBJECTS',nro=False,physical=False),indent=2))
