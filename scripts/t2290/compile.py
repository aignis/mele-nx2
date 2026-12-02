"""Compile both candidate modes for Switch, with source/header/object receipts."""
from pathlib import Path
import subprocess,shlex,json,hashlib,shutil,sys,os
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2290-native-registry');B=Path('/tmp/me1-build/t2290-switch');B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
for p in [W/'runtime/switch/source'/name for name in ['partial-mode.h','lift_safe_dispatch.h','lift_sync.h','lift_service_owner.h','lift_wait_graph.h','lift_runtime_trace.h','lift_trace_capture.h','lift_session.h','lift_native_registry.inc']]:
 gp=p.relative_to(W).as_posix();q=subprocess.run(['git','-C',str(W),'show',commit+':'+gp],capture_output=True)
 if not q.returncode:assert p.read_bytes().replace(b'\r\n',b'\n')==q.stdout,gp;p.write_bytes(q.stdout)
plan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text(encoding='utf-8-sig'));rows=[]
for mode in [0,1]:
 objects=[]
 for name in ['lift_sync','lift_trace_capture']:
  unit=next(x for x in plan['units'] if x['unit']==('lift_sync.o' if name=='lift_sync' else 'lift_threads.o'))
  line=next(x for x in unit['command'].splitlines() if x.startswith('aarch64-none-elf-gcc '));cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';cmd=[x.replace('/tmp/me1-build/t1958/final-src/runtime',str(W/'runtime')) for x in cmd]
  source=W/'runtime/switch/source'/(name+'.c');cmd[cmd.index('-c')+1]=str(source)
  obj=B/(name+f'-{mode}.o');dep=B/(name+f'-{mode}.d')
  for flag,value in [('-o',obj),('-MF',dep)]:cmd[cmd.index(flag)+1]=str(value)
  cmd+=['-DLIFT_RUNTIME_TRACE='+str(mode),'-DT2217_TRACE='+str(mode)]
  blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+source.relative_to(W).as_posix()]);assert source.read_bytes().replace(b'\r\n',b'\n')==blob;source.write_bytes(blob)
  receipt=O/(name+f'-{mode}.compile.json')
  rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,sources=[(source.relative_to(W).as_posix(),str(source))],depfile=str(dep),depfile_repo_root=str(W));(O/(name+f'-{mode}.compile.log')).write_text(out+err);assert rc==0,(name,err[-2500:])
  symbols=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(obj)],text=True);assert 'svcGetThreadList' not in symbols
  if name=='lift_sync' and mode==0:assert 'lift_rt_native_' not in symbols
  if name=='lift_sync' and mode==1:assert 'lift_rt_native_snapshot' in symbols and 'mutexLock' in symbols
  dest=O/obj.name;shutil.copyfile(obj,dest);objects.append(str(dest));rows.append(dict(mode=mode,name=dest.name,path=str(dest),sha256=sha(dest),receipt=str(receipt),receipt_sha256=sha(receipt)))
 archive=O/f'libt2290-native-registry-{mode}.a';subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),*objects],check=True)
(O/'switch.json').write_text(json.dumps(dict(task='T2290',status='PASS_TARGETED_SWITCH_ON_OFF',commit=commit,rows=rows,required_link_flags=['-Wl,--wrap=threadCreate','-Wl,--wrap=threadClose'],limits=['Two changed translation units; use coherent candidate runtime/renderer diagnostic macros.','Include lift_native_registry.inc in lift_sync compile dependency closure.','No new object required for registry; included exactly once by lift_sync.c.','Final NRO, check_nro and linked ISA belong to E2 composition.']),indent=2)+'\n')
print('PASS Switch ON/OFF two changed units, archives, receipts; no svcGetThreadList')
