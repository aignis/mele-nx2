"""Correct Liverpool's accidental scanner selection without editing renderer logic.
WSL: python3 run.py. Reuses all T2636 frozen F4 sources and dependencies.
"""
from pathlib import Path
import subprocess,sys,json,hashlib,shutil,time,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/t2638');B=O.parent/'t2636';R=B/'work/source';O.mkdir(exist_ok=True);C=O/'f4-include';C.mkdir(exist_ok=True)
G=['git','-C','/mnt/v/masseffect/me1-sw2'];commit=subprocess.check_output(G+['rev-parse','e982ad08'],text=True).strip();gp='renderer/base133/layers/01/t8_dirty_scanner.h'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
blob=subprocess.check_output(G+['show',commit+':'+gp]);scanner=C/'t8_dirty_scanner.h';scanner.write_bytes(blob)
historic=json.loads((O.parent/'t2181-f2/src__video_core__amdgpu__liverpool.cpp.o.dependencies.json').read_text());oldscanner='/home/icasula/e2-t72-all-in-one/out/t72/library/tree/t8_dirty_scanner.h';assert sha(scanner)==historic[oldscanner]
recipe=json.loads((B/'recipe.json').read_text());u=next(x for x in recipe['units']if 'liverpool.cpp.o' in x['unit']);cmd=u['command'].copy();cmd.insert(1,'-I'+str(C));name=u['unit'];obj=Path('/tmp/me1-build/t2638')/name;obj.parent.mkdir(parents=True,exist_ok=True);dep=obj.with_suffix('.o.d')
cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
# Paths embedded by __FILE__ must use the historical spellings, independently of contents.
cmd+=['-fmacro-prefix-map='+str(C)+'=/home/icasula/e2-t72-all-in-one/out/t72/library/tree','-fmacro-prefix-map='+str(R/'header-overlay')+'=/mnt/v/masseffect/me1-sw2/out/t2181-f2/source/header-overlay']
identity=dict(repo='/mnt/v/masseffect/me1-sw2',commit=commit,git_path=gp,path=str(scanner),git_blob_sha256=hashlib.sha256(blob).hexdigest(),sha256_before=sha(scanner),historical_F4_dependency_sha256=historic[oldscanner])
(O/'recipe.json').write_text(json.dumps(dict(task='T2638',source_commit=recipe['source_commit'],units=[dict(unit=name,command=cmd)],scanner_identity=identity,delta=['Prepend isolated historical scanner include directory for Liverpool only; do not add the entire historical renderer fallback.','Preserve historical __FILE__ spellings for scanner and header-overlay.','Keep all other coherent F4 internal headers and compiler flags unchanged.'],not_for_other_units=True),indent=2))
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj)+'.dependencies';p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr
paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in paths if Path(p).is_file()};assert str(scanner)in before and not any(p.endswith('/layers/01/t8_dirty_scanner.h') for p in before)
src=Path(cmd[cmd.index('-c')+1]);headers=[(Path(p).relative_to(R).as_posix().replace('header-overlay/','renderer/base133/base/'),p)for p in before if Path(p).is_relative_to(R)and p!=str(src)]
start=time.monotonic();receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=recipe['source_repo'],source_commit=recipe['source_commit'],sources=[(src.relative_to(R).as_posix(),str(src))],generated_sources=[str(scanner)],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']if x['origin']=='git')
identity['sha256_after']=sha(scanner);assert identity['sha256_after']==identity['git_blob_sha256'];(O/'scanner-identity.json').write_text(json.dumps(identity,indent=2));(O/'dependencies.json').write_text(json.dumps(before,indent=2));shutil.copy2(obj,O/name)
print('compiled',name,'seconds',time.monotonic()-start,'original',sha(B/'originals'/name),'new',sha(O/name),flush=True)
