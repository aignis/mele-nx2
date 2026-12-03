"""Compile ONLY corrected Liverpool from the original frozen R1 sources. No link/FTP."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2641');B=O.parent/'t2611';R=B/'work/source';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
P=O.parent/'t2638/t2611-corrected-recipe.json';recipe=json.loads(P.read_text());n='src__video_core__amdgpu__liverpool.cpp.o';u=next(x for x in recipe['units']if x['unit']==n);cmd=u['command'].copy();obj=Path('/tmp/me1-build/t2641')/n;obj.parent.mkdir(parents=True,exist_ok=True);dep=obj.with_suffix('.o.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
scanner=O.parent/'t2638/f4-include/t8_dirty_scanner.h';sid=json.loads((O.parent/'t2638/scanner-identity.json').read_text());assert sha(scanner)==sid['git_blob_sha256'];(O/'recipe.json').write_text(json.dumps(dict(task='T2641',source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],units=[dict(unit=n,command=cmd)],corrected_recipe=dict(path=str(P),sha256=sha(P)),scanner_identity=sid),indent=2))
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj)+'.dependencies';p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in paths if Path(p).is_file()};assert str(scanner)in before
src=Path(cmd[cmd.index('-c')+1]);headers=[(Path(p).relative_to(R).as_posix().replace('header-overlay/','renderer/base133/base/'),p)for p in before if Path(p).is_relative_to(R)and p!=str(src)]
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=n,receipt_path=str(O/(n+'.receipt.json')),command=cmd,source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],sources=[(src.relative_to(R).as_posix(),str(src))],generated_sources=[str(scanner)],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']if x['origin']=='git')
(O/'dependencies.json').write_text(json.dumps(before,indent=2));shutil.copy2(obj,O/n);print('PASS R1 Liverpool',sha(O/n),flush=True)
