"""Compile the controller and changed entry/UI/snapshot units for Switch with receipts."""
from pathlib import Path
import subprocess,shlex,json,hashlib,shutil,sys,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2247-trace-controller';B=Path('/tmp/me1-build/t2247/switch');B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],stderr=subprocess.DEVNULL).decode().strip()
plan=json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text(encoding='utf-8-sig'))
rows=[]
for name in ['lift_trace_capture','lift_trace_capture_switch','runtime_lift','lift_overlay','lift_threads']:
 unit=next(u for u in plan['units'] if u['unit']==(name+'.o' if name in ['runtime_lift','lift_overlay','lift_threads'] else 'lift_threads.o'))
 line=next(l for l in unit['command'].splitlines() if l.startswith('aarch64-none-elf-gcc '))
 cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 old='/tmp/me1-build/t1958/final-src';cmd=[x.replace(old+'/runtime',str(W/'runtime')) for x in cmd]
 cmd[cmd.index('-c')+1]=str(W/'runtime/switch/source'/(name+'.c'))
 for flag in ['-o','-MF']:cmd[cmd.index(flag)+1]=str(B/(name+('.o' if flag=='-o' else '.d')))
 cmd+=['-DLIFT_RUNTIME_TRACE=1','-DT2217_TRACE=1']
 source=W/'runtime/switch/source'/(name+'.c')
 # Match checkout-only CRLF to the declared commit before the compiler sees bytes.
 for p in (W/'runtime').rglob('*.h'):
  gp=p.relative_to(W).as_posix()
  q=subprocess.run(['git','-C',str(W),'show',commit+':'+gp],capture_output=True)
  if q.returncode==0 and p.read_bytes()!=q.stdout:
   assert p.read_bytes().replace(b'\r\n',b'\n')==q.stdout,gp;p.write_bytes(q.stdout)
 blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+source.relative_to(W).as_posix()],stderr=subprocess.DEVNULL)
 if source.read_bytes()!=blob:
  assert source.read_bytes().replace(b'\r\n',b'\n')==blob;source.write_bytes(blob)
 assert source.read_bytes()==blob
 receipt=O/(name+'.compile.json');obj=B/(name+'.o')
 rec,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),receipt_path=str(receipt),command=cmd,source_repo=str(W),source_commit=commit,sources=[(source.relative_to(W).as_posix(),str(source))],depfile=str(B/(name+'.d')),depfile_repo_root=str(W))
 (O/(name+'.log')).write_text(stdout+stderr);assert rc==0,(name,stderr[-3000:])
 dest=O/(name+'.o');shutil.copyfile(obj,dest);rows.append(dict(name=dest.name,path=str(dest),sha256=sha(dest),receipt=str(receipt),receipt_sha256=sha(receipt)))
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(O/'libt2247-controller-check.a'),*[str(O/r['name']) for r in rows]],check=True)
(O/'switch-check.json').write_text(json.dumps(dict(task='T2247',source_commit=commit,objects=rows,limit='Targeted objects only; E2 owns full uniform runtime closure and final NRO link.'),indent=2)+'\n')
print('SWITCH_COMPILE_PASS',len(rows))
