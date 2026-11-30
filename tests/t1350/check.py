from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];O=R/'out/t1350';O.mkdir(parents=True,exist_ok=True)
H=R/'renderer/switch_videocore/t1302';S=R/'runtime/switch/source'
commands=[['gcc','-std=gnu11','-g','-fsanitize=address,undefined','-I'+str(H),'-c',str(S/'lift_overlay.c'),'-o',str(O/'overlay-host.o')],['g++','-std=c++20','-g','-fsanitize=address,undefined','-ffunction-sections','-Wl,--gc-sections','-I'+str(S),'-I'+str(H),'-I/home/icasula/e3-t964-graphics72-import/out/t964/tree',str(R/'tests/t1350/layout.cpp'),str(O/'overlay-host.o'),'-o',str(O/'layout')],[str(O/'layout'),str(O)]]
for i,c in enumerate(commands):
 with (O/('check-'+str(i)+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
print((O/'check-2.log').read_text())
