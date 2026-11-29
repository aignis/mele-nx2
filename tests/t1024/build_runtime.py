from pathlib import Path
import subprocess,json,os,shlex,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1024/runtime';O.mkdir(parents=True,exist_ok=True)
B=Path('/home/icasula/e2-t1008-nro84');BD=B/'runtime/switch/build-84-object-wakes-ME1'
receipt=json.loads((B/'out/t1008/link-command.json').read_text());env=os.environ|receipt['env'];cfg=[x for x in receipt['command'] if '=' in x and not x.startswith('MAKE=')]
changed=subprocess.check_output(['git','diff','--name-only','f3d2e32a'],cwd=R,text=True).splitlines()+['runtime/switch/source/lift_instrumentation.h']
changed=[p for p in changed if p.startswith('runtime/')]
plans=[]
for dep in BD.glob('*.d'):
 text=dep.read_text().replace(chr(92)+chr(10),' ');tokens=text.split()[1:]
 reasons=[c for c in changed if any(x.endswith('/'+c) for x in tokens)]
 if not reasons:continue
 name=dep.stem+'.o'
 dry=subprocess.run(['make','-n','-B','-f',str(B/'runtime/switch/Makefile.runtime-lift'),*cfg,name],cwd=BD,env=env,text=True,capture_output=True,check=True)
 command=next(shlex.split(line) for line in dry.stdout.splitlines() if line.startswith(('aarch64-none-elf-gcc ','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++ ')))
 command[0]='/opt/devkitpro/devkitA64/bin/'+Path(command[0]).name
 command[command.index('-MF')+1]=str(O/dep.name)
 source=Path(command[command.index('-c')+1]);candidate=R/'runtime/switch/source'/source.name
 if candidate.is_file():command[command.index('-c')+1]=str(candidate)
 command[command.index('-o')+1]=str(O/name)
 for i,arg in enumerate(command):
  if arg=='-I'+str(B/'runtime/switch/source'):command[i]='-I'+str(R/'runtime/switch/source')
  if arg=='-I/runtime/bare':command[i]='-I'+str(R/'runtime/bare')
 # Source-relative includes pick this worktree's source and bare headers first.
 command.insert(1,'-I'+str(R/'runtime/switch/source'))
 with (O/(name+'.log')).open('w') as log:subprocess.run(command,cwd=BD,env=env,stdout=log,stderr=log,check=True)
 plans.append(dict(object=name,reasons=reasons,command=command,sha256=hashlib.sha256((O/name).read_bytes()).hexdigest()))
 print('RUNTIME PASS',name,flush=True)
assert {'lift_overlay.o','lift_threads.o','lift_perf.o','lift_session.o','lift_videocore_bridge.o'}.issubset({p['object'] for p in plans})
(O/'objects.json').write_text(json.dumps(plans,indent=2));print('RUNTIME VERIFIED',len(plans))
