from pathlib import Path
import subprocess,json,hashlib
root=Path.home()/'e3-t5-f952-20261123';src=root/'upstream';build=root/'build'
assert json.loads((root/'linux-submodules-result.json').read_text())['exit']==0
assert subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()=='f952ac205b8b31f52e47c37a15e0b22b9558f2aa'
assert not subprocess.check_output(['git','-C',str(src),'diff','--ignore-submodules=all','--name-only'],text=True).strip()
paths=subprocess.check_output(['git','-C',str(src),'config','--file','.gitmodules','--get-regexp','path'],text=True)
paths=[l.split(None,1)[1] for l in paths.splitlines() if not l.endswith(('externals/mesa-kosmickrisp','externals/vulkan-loader'))]
status=subprocess.check_output(['git','-C',str(src),'submodule','status','--recursive','--',*paths],text=True)
(root/'linux-submodule-status.log').write_text(status)
assert all(line.startswith(' ') for line in status.splitlines())
commands=[('configure',['cmake','-S',str(src),'-B',str(build),'-G','Ninja','-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_SCAN_FOR_MODULES=OFF','-DCMAKE_C_COMPILER=clang-19','-DCMAKE_CXX_COMPILER=clang++-19','-DCMAKE_CXX_FLAGS=-stdlib=libc++ -fexperimental-library','-DCMAKE_EXE_LINKER_FLAGS=-fuse-ld=mold','-DCMAKE_SHARED_LINKER_FLAGS=-fuse-ld=mold','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DCMAKE_C_COMPILER_LAUNCHER=ccache','-DCMAKE_CXX_COMPILER_LAUNCHER=ccache']),('build',['cmake','--build',str(build),'--target','shadps4','--parallel','6'])]
results=[]
for name,cmd in commands:
 with (root/(name+'-v3.log')).open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
 results.append(dict(stage=name,command=cmd,exit=r.returncode));(root/'build-result-v3.json').write_text(json.dumps(results,indent=2));print(name,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
