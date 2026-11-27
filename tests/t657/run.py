from pathlib import Path
import subprocess,sys
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
cmd=['g++','-std=c++20','-O2','-pthread','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-missing-field-initializers','-I'+str(r/'renderer/switch_videocore/include'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(r/'tests/t657/reconstruct.cpp'),'-o',str(out/'reconstruct')]
subprocess.run(cmd,check=True)
with (out/'reconstruct.log').open('w') as f:subprocess.run([str(out/'reconstruct')],stdout=f,stderr=f,check=True,timeout=30)
print((out/'reconstruct.log').read_text())

for flags,name in [([],"capacity"),(["-fsanitize=thread","-g"],"capacity-tsan")]:
 command=['g++','-std=c++20','-O1','-pthread','-I'+str(r/'renderer/switch_videocore/include'),str(r/'tests/t657/capacity.cpp'),'-o',str(out/name)]+flags
 subprocess.run(command,check=True)
 with (out/(name+'.log')).open('w') as f:subprocess.run([str(out/name)],stdout=f,stderr=f,check=True,timeout=60)
 print((out/(name+'.log')).read_text())
