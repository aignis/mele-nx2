from pathlib import Path
import subprocess,json,os,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False);rows=[]
for enabled in ['0','1']:
 for target in ['host','switch']:
  if target=='host':
   cmd=['make','-n','-B','-C',str(r/'runtime/host'),'GUEST_GENERATION_PAUSE='+enabled,'ARTIFACT_ROOT=/home/icasula/e1-t40-game/artifacts','build/main.o','build/lift_dispatch.o','build/lift_threads.o','build/sw_libc_shims.o','build/lift_generation_pause.o'];cwd=out
  else:
   build='build-runtime-lift-'+enabled;cwd=out/build;cwd.mkdir();cmd=['make','-n','-B','-f',str(r/'runtime/switch/Makefile.runtime-lift'),'BUILD='+build,'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'GUEST_GENERATION_PAUSE='+enabled,'ME1_NATIVE_2CORE=1','runtime_lift.o','lift_dispatch.o','lift_threads.o','sw_libc_shims.o','lift_generation_pause.o']
  p=subprocess.run(cmd,cwd=cwd,env={**os.environ,'DEVKITPRO':'/opt/devkitpro'},capture_output=True,text=True);text=p.stdout+p.stderr;(out/(target+'-'+enabled+'.log')).write_text(text);assert p.returncode==0,text[-3000:]
  compiles=[line for line in text.splitlines() if ' -c ' in line and not line.startswith('true add ')];assert len(compiles)==5,len(compiles)
  assert all(('-DLIFT_GENERATION_PAUSE' in line)==(enabled=='1') for line in compiles)
  assert not any('.h -o ' in line for line in compiles)
  assert any('lift_generation_pause.c -o' in line for line in compiles)
  var=subprocess.run(cmd[:3]+['-p']+cmd[3:],cwd=cwd,env={**os.environ,'DEVKITPRO':'/opt/devkitpro'},capture_output=True,text=True);assert not var.returncode
  name='OFILES' if target=='switch' else 'OBJS';value=next(line for line in var.stdout.splitlines() if line.startswith(name+' := '));assert ('lift_generation_pause' in value)==(enabled=='1'),value
  rows.append(dict(target=target,enabled=enabled,command=cmd,rc=p.returncode,compiles=compiles,objects=value));print(target,enabled,'PASS',flush=True)
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
