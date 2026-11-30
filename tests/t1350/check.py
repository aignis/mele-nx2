from pathlib import Path
import subprocess,json,os
R=Path(os.environ["T1350_ROOT"]) if "T1350_ROOT" in os.environ else Path(__file__).resolve().parents[2];O=R/'out/t1350';O.mkdir(parents=True,exist_ok=True)
H=R/'renderer/switch_videocore/t1302';S=R/'runtime/switch/source'
commands=[['gcc','-std=gnu11','-g','-fsanitize=address,undefined','-I'+str(H),'-c',str(S/'lift_overlay.c'),'-o',str(O/'overlay-host.o')],['g++','-std=c++20','-g','-fsanitize=address,undefined','-ffunction-sections','-Wl,--gc-sections','-I'+str(S),'-I'+str(H),'-I/home/icasula/e3-t964-graphics72-import/out/t964/tree',str(R/'tests/t1350/layout.cpp'),str(O/'overlay-host.o'),'-o',str(O/'layout')],[str(O/'layout'),str(O)]]
for i,c in enumerate(commands):
 with (O/('check-'+str(i)+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
print((O/'check-2.log').read_text())

c=['gcc','-std=gnu11','-O1','-g','-fsanitize=address,undefined','-I'+str(R/'tests/t1350/mock'),str(R/'tests/t1350/energy.c'),'-o',str(O/'energy')]
subprocess.run(c,check=True)
with (O/'energy.log').open('w') as f:subprocess.run([str(O/'energy')],stdout=f,stderr=f,check=True)
print((O/'energy.log').read_text())

subprocess.run(['gcc','-std=gnu11','-g','-fsanitize=address,undefined',str(R/'tests/t470_overlay_core_test.c'),str(S/'lift_overlay.c'),'-o',str(O/'core')],check=True)
with (O/'core.log').open('w') as f:subprocess.run([str(O/'core')],stdout=f,stderr=f,check=True)
print('PASS existing core regression: chord, pacing, markers, monitor, config persistence')
