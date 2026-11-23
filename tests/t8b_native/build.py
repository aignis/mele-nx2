"""Compile only backend and native adapter TUs, relink the untouched f952 T5 inventory."""
from pathlib import Path
import subprocess,json,shutil,sys,os
project=Path(__file__).resolve().parents[2];base=Path.home()/'e3-t5-f952-20261123';root=Path.home()/'e3-t8b-nodrain-native-20261123';root.mkdir(exist_ok=True);src=root/'src';src.mkdir(exist_ok=True)
for original in [project/'renderer/switch_videocore/abi/backend.cpp',project/'renderer/switch_videocore/abi/lift_videocore_abi.h',project/'tests/t8b_native/main.cpp',project/'tests/t8b_native/readback.cpp',project/'renderer/replay/capture.h',project/'renderer/switch_videocore/include/t8_guest_memory.h']:shutil.copy2(original,src/original.name)
for rel in ['renderer/replay/pm4_alloc_probe.h','renderer/replay/capture.h','runtime/switch/source/lift_diag.h']:
 dest=src/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(project/rel,dest)
env=os.environ.copy();(root/'compiler-temp').mkdir(exist_ok=True);env['TMPDIR']=str(root/'compiler-temp')
command=json.loads((base/'adapter-tu-v15/result.json').read_text())['command'];flags=command[:command.index('-o')];flags[1:1]=['-I'+str(src),'-DT8B_NATIVE_DIAGNOSTICS'];results=[]
for name in ['backend','main','readback']:
 selected='backend' if '--backend-only' in sys.argv else next((x.split('=',1)[1] for x in sys.argv if x.startswith('--only=')),None)
 if selected and name!=selected:
  assert (root/(name+'.o')).exists();continue
 cmd=[*flags,'-c',str(src/(name+'.cpp')),'-o',str(root/(name+'.o'))];r=subprocess.run(cmd,cwd=base/'build',env=env,capture_output=True,text=True);(root/(name+'-compile.log')).write_text(r.stdout+r.stderr);results.append(dict(command=cmd,exit=r.returncode));(root/'commands.json').write_text(json.dumps(results,indent=2));print(name,r.returncode,flush=True)
 if r.returncode:print(r.stdout+r.stderr);raise SystemExit(r.returncode)
cmd=json.loads((base/'metadata-fullcap-link-v12/result.json').read_text())['command'];cmd=[str(root/'main.o') if '/adapter-tu-' in x and x.endswith('t5_fullcap.o') else x for x in cmd];cmd[cmd.index('-o')+1]=str(root/'native-replay');cmd.extend([str(root/'backend.o'),str(root/'readback.o')]);r=subprocess.run(cmd,cwd=base/'build',env=env,capture_output=True,text=True);(root/'link.log').write_text(r.stdout+r.stderr);results.append(dict(command=cmd,exit=r.returncode));(root/'commands.json').write_text(json.dumps(results,indent=2));print('link',r.returncode);raise SystemExit(r.returncode)
