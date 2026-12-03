"""Compile only lift_threads for Switch, baseline/candidate, with real receipts."""
from pathlib import Path
import subprocess,json,tarfile,io,sys,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2472';B=Path('/tmp/me1-build/t2472-switch');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
head=subprocess.check_output(G+['rev-parse','e1/t2472-semaphore-condvars'],text=True).strip()
old=json.loads((R/'out/t2309-f3/recipe.json').read_text());template=next(x['command'] for x in old['units'] if x['unit']=='lift_threads.o')
rows=[]
for label,commit in [('baseline','756caf45'),('candidate',head)]:
 S=O/(label+'-source');S.mkdir(exist_ok=True)
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'runtime','scripts/t1987']))) as t:t.extractall(S,filter='data')
 sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
 cmd=[x.replace(str(R/'out/t2309-f3/source'),str(S)) for x in template];obj=B/(label+'.o');dep=B/(label+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 src=Path(cmd[cmd.index('-c')+1]);probe=cmd[:];probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/(label+'.deps'))
 p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p) for p in deps if Path(p).is_relative_to(S) and Path(p).is_file() and p!=str(src)]
 rec=O/(label+'.o.receipt.json')
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name='lift_threads.o',receipt_path=str(rec),command=cmd,source_repo=str(R),source_commit=commit,sources=[(src.relative_to(S).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
 (O/(label+'.compile.log')).write_text(stdout+stderr);assert rc==0,stderr
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 target=O/(label+'-lift_threads.o');shutil.copy2(obj,target)
 rows.append(dict(label=label,commit=receipt['sources'][0]['commit'],object=str(target),sha256=sha(target),receipt=str(rec),receipt_sha256=sha(rec),headers=len(headers)))
 print('COMPILED',label,flush=True)
assert rows[0]['sha256']!=rows[1]['sha256']
(O/'switch-objects.json').write_text(json.dumps(dict(task='T2472',objects=rows,modified_objects=['lift_threads.o'],unchanged_headers=True,scope='Only lift_threads.c changed; no NRO or link. Baseline compiled with identical flags and toolchain.'),indent=2))
