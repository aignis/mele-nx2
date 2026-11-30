from pathlib import Path
import subprocess,json,shutil
R=Path('/home/icasula/e2-t1510-normandy');O=Path(__file__).resolve().parent;P=Path('/home/icasula/e1-t1428-cpu-energy');obj=O/'objects';obj.mkdir(exist_ok=True)
commands=json.loads((O.parent/'123-cpu-energy-prepared/compile-commands.json').read_text());used=[]
for cmd in commands:
 c=[x.replace(str(P),str(R)) for x in cmd];c=[x.replace('-DPF_DELAY_SECONDS=210','-DPF_DELAY_SECONDS=0') for x in c]
 name=Path(c[c.index('-o')+1]).name;c[c.index('-o')+1]=str(obj/name)
 with (O/(name+'.compile.log')).open('w') as f:subprocess.run(c,cwd=R,stdout=f,stderr=subprocess.STDOUT,check=True)
 used.append(c);print(name,'PASS',flush=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(O/'libguest_profiler_switch.a'),*[str(obj/n) for n in ('profiler.c.o','capture.c.o','switch_capture.c.o','bridge.S.o')]],check=True)
(O/'compile-commands.json').write_text(json.dumps(used,indent=2))
