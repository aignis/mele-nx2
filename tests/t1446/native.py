from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1446';O.mkdir(parents=True,exist_ok=True)
base=json.loads(Path('/home/icasula/e2-t1214-profiler/out/t1214/runtime-commands.json').read_text())
objects=['runtime_lift.o','lift_threads.o','lift_dispatch.o','lift_nro_io.o','crash_report.o','lift_log_paths.o','lift_terminal_record.o','lift_terminal_exit.o','sw_trampoline.o']
used=[]
for name in objects:
 c=base[name if name in base else 'lift_threads.o'].copy()
 # Effective 122 compiler/SDK/profile configuration, local include only for changed sources.
 c.insert(1,'-I'+str(R/'runtime/switch/source'));c.insert(1,'-I'+str(R/'runtime/bare'));c.insert(1,'-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final')
 c[c.index('-c')+1]=str(R/'runtime/switch/source'/(name.replace('.o','.S') if name=='sw_trampoline.o' else name.replace('.o','.c')))
 c[c.index('-o')+1]=str(O/name)
 if '-MF' in c:c[c.index('-MF')+1]=str(O/(name+'.d'))
 if name=='lift_log_paths.o':c.insert(1,'-fdata-sections')
 result=subprocess.run(c,capture_output=True,text=True,cwd=R);(O/(name+'.log')).write_text(result.stdout+result.stderr)
 assert not result.returncode,(name,result.stderr[-3500:])
 used.append(c);print(name,'PASS',flush=True)
(O/'compile-commands.json').write_text(json.dumps(used,indent=2))
