"""Targeted Switch compile check; final composition must rebuild the full header closure."""
from pathlib import Path
import subprocess,shlex,json,hashlib,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2221-runtime-trace';B=Path('/tmp/me1-build/t2221');B.mkdir(parents=True,exist_ok=True)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
plan=json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text(encoding='utf-8-sig'))
rows=[]
for name in ['lift_sync','lift_threads','lift_2c0','lift_dispatch']:
 unit=next(u for u in plan['units'] if u['unit']==name+'.o')
 line=next(l for l in unit['command'].splitlines() if l.startswith('aarch64-none-elf-gcc -MMD'))
 cmd=shlex.split(line);cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
 old='/tmp/me1-build/t1958/final-src'
 cmd=[x.replace(old+'/runtime',str(W/'runtime')) for x in cmd]
 for flag in ['-o','-MF']:cmd[cmd.index(flag)+1]=str(B/(name+('.o' if flag=='-o' else '.d')))
 cmd+=['-DLIFT_RUNTIME_TRACE=1']
 source=W/'runtime/switch/source'/(name+'.c');before=hashlib.sha256(source.read_bytes()).hexdigest()
 with (O/(name+'.switch.log')).open('w') as f:p=subprocess.run(cmd,cwd=unit['cwd'],stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,(name,(O/(name+'.switch.log')).read_text()[-2500:])
 assert hashlib.sha256(source.read_bytes()).hexdigest()==before
 rows.append(dict(source=str(source),source_sha256=before,command=cmd,object=str(B/(name+'.o')),sha256=hashlib.sha256((B/(name+'.o')).read_bytes()).hexdigest()))
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-D__SWITCH__','-DLIFT_RUNTIME_TRACE=1','-I/opt/devkitpro/libnx/include','-I'+str(W/'runtime/switch/source'),'-mcpu=cortex-a78c+crypto','-O2','-c',str(W/'runtime/switch/source/lift_runtime_trace_thread_wrap.c'),'-o',str(B/'lift_runtime_trace_thread_wrap.o')]
subprocess.run(cmd,check=True)
rows.append(dict(source=str(W/'runtime/switch/source/lift_runtime_trace_thread_wrap.c'),command=cmd,object=str(B/'lift_runtime_trace_thread_wrap.o'),sha256=hashlib.sha256((B/'lift_runtime_trace_thread_wrap.o').read_bytes()).hexdigest()))
(O/'switch-check.json').write_text(json.dumps(dict(status='TARGETED_COMPILE_PASS',units=rows,limits=['Not final NRO provenance; E2 must compile the complete LiftMutex/LiftCond header closure with uniform diagnostic macros.','Shared sink separately validated against fcffee02 by sink.py.']),indent=2)+'\n')
print('SWITCH_COMPILE_PASS',len(rows))
