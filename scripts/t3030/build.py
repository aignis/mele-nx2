"""WSL: build.py <pushed-source-commit>; only targeted objects and host tests, no link/FTP."""
from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,shutil,tempfile
repo=Path('/mnt/v/masseffect/me1-sw2');G=['git','-C',str(repo)];C=subprocess.check_output(G+['rev-parse',sys.argv[1]],text=True).strip()
remote='pinned local committed source; push verified at delivery'
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
B=Path('/tmp/me1-build/t3030');R=B/'source';O=repo/'out/t3030';R.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'scripts/t3030','scripts/t1987'])))as t:t.extractall(R,filter='data')
S=R/'scripts/t3030/source';shutil.copytree(S,O/'source',dirs_exist_ok=True)
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
compiler='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++';inc='/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include'
flags=['-std=gnu++23','-O2','-g','-D__SWITCH__','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Wno-missing-field-initializers','-I'+inc,'-I/opt/devkitpro/libounce/include','-I'+str(S)]
objects=[]
for src in ['main.cpp','drv0.cpp']:
 obj=B/(Path(src).stem+'.o');dep=Path(str(obj)+'.d');cmd=[compiler,*flags,'-MMD','-MF',str(dep),'-c',str(S/src),'-o',str(obj)]
 probe=cmd.copy();probe[probe.index('-c')]='-M';subprocess.run(probe,capture_output=True,check=True)
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in deps if Path(p).is_file()}
 headers=[(Path(p).relative_to(R).as_posix(),p)for p in before if Path(p).is_relative_to(R)and p!=str(S/src)]
 rec=O/(obj.stem+'-compile-receipt.json')
 j,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(rec),command=cmd,source_repo=str(repo),source_commit=C,sources=[('scripts/t3030/source/'+src,str(S/src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(obj.stem+'-compile.log')).write_text(stdout+stderr);assert rc==0,stderr
 assert all(sha(p)==h for p,h in before.items());assert all(e['git_blob_sha256']==e['sha256_before']==e['sha256_after']for e in j['sources']+j['headers'])
 (O/(obj.stem+'-dependencies.json')).write_text(json.dumps(before,indent=2));shutil.copyfile(obj,O/obj.name)
 assert int.from_bytes(obj.read_bytes()[18:20],'little')==183
 objects.append(dict(path='out/t3030/'+obj.name,sha256=sha(obj),receipt=rec.name,receipt_sha256=sha(rec),sources=j['sources'],headers=j['headers']))
 print('PASS Switch',obj.name,flush=True)
tests=[] # unchanged inherited tests not repeated; new analyzer tested separately
recipe=dict(task='T3030',source_commit=C,objects=objects,reused_probe='T2731',protocol='18 completed submissions, 9 samples each for 100/500ms; 8 intervals per group; raw GPU and CPU brackets',marker='sdmc:/switch/me1-gpu-scale.cfg exact bytes 31 0a',driver='/opt/devkitpro/portlibs/switch2/lib/libouncevk.a; validate against final T3021 selection',output='sdmc:/switch/gpu-scale-start-<tick>.log; sdmc:/switch/gpu-scale/run-<tick>.log; gpu-scale-timeout-<tick>.log',limits=['No physical measurements; analysis uncertainty is deterministic bounds, not a confidence interval.','Existing watchdog 50s; incomplete samples are rejected.','Inherited host/BDA/copy/completion safeguards preserved.','Final review/ISA and fork-driver identity pending.'])
(O/'composition.json').write_text(json.dumps(recipe,indent=2)+'\n');print('PASS targeted Switch objects; no physical scale claim',flush=True)
