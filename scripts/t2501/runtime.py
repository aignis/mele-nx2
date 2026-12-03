"""Compile only ABI-independent controller/UI files; keep runtime sync trace OFF."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2501-trace/runtime';B=Path('/tmp/me1-build/t2501/runtime');S=B/'source'
for p in [O,B,S]:p.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];commit=sys.argv[1]
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'runtime','scripts/t1987']))) as t:t.extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
recipe=json.loads((R/'out/t2309-f3/recipe.json').read_text());rows=[]
for u in recipe['units']:
 if u['unit'] not in ['lift_trace_capture.o','lift_trace_capture_switch.o','lift_overlay.o']:continue
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(S)) for x in u['command'] if not x.startswith(('-DLIFT_RUNTIME_TRACE=','-DT2217_TRACE='))]
 cmd+=['-DLIFT_RUNTIME_TRACE=1','-DT2217_TRACE=1','-DLIFT_RENDERER_CAPTURE_ONLY=1']
 obj=B/u['unit'];dep=B/(u['unit']+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';subprocess.run(probe,capture_output=True,check=True)
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();assert not any(p.endswith('/lift_sync.h') for p in deps),'would cross runtime lock ABI'
 src=Path(cmd[cmd.index('-c')+1]);headers=[(Path(p).relative_to(S).as_posix(),p) for p in deps if Path(p).is_relative_to(S) and Path(p)!=src and Path(p).is_file()]
 rec,rc,out,err=compile_with_receipt(object_path=str(obj),object_name=u['unit'],receipt_path=str(O/(u['unit']+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=commit,sources=[(src.relative_to(S).as_posix(),str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
 (O/(u['unit']+'.log')).write_text(out+err);assert rc==0,err[-2000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
 shutil.copyfile(obj,O/u['unit']);rows.append(dict(member=u['unit'],path=str(O/u['unit']),sha256=sha(obj),receipt=str(O/(u['unit']+'.receipt.json'))));print('PASS',u['unit'],flush=True)
assert len(rows)==3
(O/'objects.json').write_text(json.dumps(dict(commit=commit,objects=rows,runtime_sync_abi='unchanged trace OFF; no lift_sync dependency'),indent=2)+'\n')
