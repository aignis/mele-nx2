from pathlib import Path
import subprocess,json,shutil,os
R=Path(__file__).resolve().parents[2];O=R/'out/t1428';B=R/'runtime/switch/build-123-cpu-energy-ME1';B.mkdir(parents=True,exist_ok=True)
ref=Path('/home/icasula/e2-t1422-compose122/runtime/switch/build-122-memory-recovery-ME1')
for f in ref.glob('*.o'):shutil.copy2(f,B/f.name)
for n in ['lift_threads.o','lift_dispatch.o','lift_overlay.o','lift_perf.o']:shutil.copy2(O/n,B/n)
for n in ['lift-gen','pd3-gen','codex-imports']:
 s=ref.parents[2]/'out'/n;d=R/'out'/n
 if s.exists() and not d.exists():d.symlink_to(s,target_is_directory=True)
c=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve/link-command.json').read_text());c['cwd']=str(R/'runtime/switch');c['command']=[x.replace('122-memory-recovery-ME1','123-cpu-energy-ME1') for x in c['command'] if x!='dist'];c['command']=[('T1214_PROFILER_LIB='+str(O/'libguest_profiler_switch.a')) if x.startswith('T1214_PROFILER_LIB=') else x for x in c['command']]
for f in [R/'runtime/switch/123-cpu-energy-ME1.elf',R/'runtime/switch/123-cpu-energy-ME1.nro',B/'123-cpu-energy-ME1-nx2.elf']:f.unlink(missing_ok=True)
(O/'link-command.json').write_text(json.dumps(c,indent=2));env=os.environ.copy();env.update(c['env'])
with (O/'run-link.log').open('w') as f:subprocess.run(c['command'],cwd=c['cwd'],env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
