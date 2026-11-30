from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t1428';O.mkdir(parents=True,exist_ok=True)
base=Path('/mnt/v/masseffect/me1-sw2/out/t1300');commands=json.loads((base/'switch-commands.json').read_text());used=[]
for name in ['lift_threads.o','lift_dispatch.o','lift_overlay.o','profiler.c.o','capture.c.o','switch_capture.c.o','bridge.S.o']:
 candidates=[c for c in commands if '-c' in c and c[-1].endswith('/'+name) and '/control/' not in c[-1]]
 c=candidates[-1].copy();src=Path(c[c.index('-c')+1]).name
 source=R/('runtime/switch/profiler' if name.endswith('.c.o') or name=='bridge.S.o' else 'runtime/switch/source')/src
 c[c.index('-c')+1]=str(source);c[c.index('-o')+1]=str(O/name)
 c.insert(1,'-I'+str(R/'runtime/switch/profiler'));c.insert(1,'-I'+str(R/'runtime/switch/source'))
 if name in ['lift_overlay.o','lift_threads.o','lift_dispatch.o']:c.insert(1,'-DLIFT_HLE_OBSERVER=1')
 r=subprocess.run(c,capture_output=True,text=True);(O/(name+'.log')).write_text(r.stdout+r.stderr);assert not r.returncode,(name,r.stderr[-2500:]);used.append(c);print(name,'PASS',flush=True)
# Energy uses the same effective runtime flags, not a different compiler profile.
c=used[2].copy();c[c.index('-c')+1]=str(R/'runtime/switch/source/lift_perf.c');c[c.index('-o')+1]=str(O/'lift_perf.o')
r=subprocess.run(c,capture_output=True,text=True);(O/'lift_perf.o.log').write_text(r.stdout+r.stderr);assert not r.returncode,r.stderr;used.append(c)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(O/'libguest_profiler_switch.a'),*[str(O/n) for n in ['profiler.c.o','capture.c.o','switch_capture.c.o','bridge.S.o']]],check=True)
(O/'compile-commands.json').write_text(json.dumps(used,indent=2))
