from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t1302-renderer';O.mkdir(parents=True,exist_ok=True)
H=Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree')
c=['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-ffunction-sections','-Wl,--gc-sections','-I'+str(R/'renderer/switch_videocore/t1302'),'-I'+str(H),str(R/'tests/t1302/renderer.cpp'),'-o',str(O/'renderer')]
subprocess.run(c,check=True)
with (O/'renderer.log').open('w') as log: subprocess.run([str(O/'renderer')],stdout=log,stderr=log,check=True)
print((O/'renderer.log').read_text())
