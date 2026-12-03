"""WSL: build.py <pushed-source-commit>; only targeted objects and host tests, no link/FTP."""
from pathlib import Path
import subprocess,sys,json,hashlib,tarfile,io,shutil,tempfile
repo=Path('/mnt/v/masseffect/me1-sw2');G=['git','-C',str(repo)];C=subprocess.check_output(G+['rev-parse',sys.argv[1]],text=True).strip()
remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/2731-vulkan-timestamp-probe'],text=True).strip();assert remote
subprocess.run(G+['merge-base','--is-ancestor',C,remote.split()[0]],check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
B=Path('/tmp/me1-build/t2731');R=B/'source';O=repo/'out/t2731';R.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'scripts/t2731','scripts/t1987'])))as t:t.extractall(R,filter='data')
S=R/'scripts/t2731/source';shutil.copytree(S,O/'source',dirs_exist_ok=True)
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
 j,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(rec),command=cmd,source_repo=str(repo),source_commit=C,sources=[('scripts/t2731/source/'+src,str(S/src))],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
 (O/(obj.stem+'-compile.log')).write_text(stdout+stderr);assert rc==0,stderr
 assert all(sha(p)==h for p,h in before.items());assert all(e['git_blob_sha256']==e['sha256_before']==e['sha256_after']for e in j['sources']+j['headers'])
 (O/(obj.stem+'-dependencies.json')).write_text(json.dumps(before,indent=2));shutil.copyfile(obj,O/obj.name)
 assert int.from_bytes(obj.read_bytes()[18:20],'little')==183
 objects.append(dict(path='out/t2731/'+obj.name,sha256=sha(obj),receipt=rec.name,receipt_sha256=sha(rec),sources=j['sources'],headers=j['headers']))
 print('PASS Switch',obj.name,flush=True)
tests=[]
for name in ['test_va','test_workflow','test_timestamp']:
 modes=['plain','asan-ubsan']if name=='test_timestamp'else['plain']
 for mode in modes:
  exe=B/(name+'-'+mode);san=['-fsanitize=address,undefined']if mode!='plain'else[]
  compile=['clang++-19','-std=c++23','-g','-O1','-Wall','-Wextra',*san,str(S/(name+'.cpp')),'-o',str(exe)]
  run=[str(exe)]+([tempfile.mkdtemp(prefix='workflow-',dir=B)]if name=='test_workflow'else[])
  for phase,cmd in [('compile',compile),('run',run)]:
   p=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-'+mode+'-'+phase+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
   tests.append(dict(test=name,mode=mode,phase=phase,command=cmd,returncode=p.returncode));print('PASS',name,mode,phase,p.stdout.strip(),flush=True)
recipe=dict(task='T2731',base='1322890a',source_commit=C,compile_remote=remote,reused_sources=dict(T2715='fe3f11cf343cc96a2106010d2e0a6e60d201afaf',T2720='69e935d0d93984186bb4320de89690ce27ff0392'),objects=objects,tests=tests,entry='Standalone main.cpp.o + drv0.cpp.o replace prior standalone probe entry/probe; never link two mains',driver='E2 selects the driver of the accepted base; no independent control archive or SDK retained/required by this task',marker='sdmc:/switch/me1-gpu-timestamp.cfg exact bytes 31 0a; OFF if absent/invalid',output='sdmc:/switch/gpu-timestamp-start-<tick>.log; sdmc:/switch/gpu-timestamp/run-<tick>.log; gpu-timestamp-timeout-<tick>.log',deadline='Automatic only; three <=5s fence waits, <=500ms availability polls each, 100ms deliberate CPU delay per round; inherited 50s watchdog active through cleanup/display/exit',limits=['Physical execution NOT performed; <1min is target/watchdog design, not measured console duration','Real Vulkan code prepared; host directed tests use synthetic samples','Hardware wrap not forced: modular wrap/conversion tested synthetically','Guest reader acquisition remains pending E1; no controller connection','No gain presumed; no budget/floor/corpus/driver changes','Unresolved GPU ticket retains pool, buffers, device and instance; journal/display complete then process exit without invalid Vulkan destruction','Inherited linked harness objects remain for E2 to enumerate by hash; no full provenance PASS','Local labels and probe-local destinations only; no guest address relationship asserted','Timestamp origin/stages: queue-local clock, TOP_OF_PIPE start and BOTTOM_OF_PIPE end; no cross-queue calibration'])
(O/'composition.json').write_text(json.dumps(recipe,indent=2)+'\n');print('PASS T2731 targeted objects/tests; no link/FTP',flush=True)
