from pathlib import Path
import subprocess,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3179');B=Path('/tmp/me1-build/t3179')
cmd=['g++','-std=c++20','-O1','-g','-I'+str(W/'renderer/base133/layers/01'),'-I'+str(W/'runtime/switch/source'),str(W/'scripts/t3179/hud.cpp'),str(B/'exit-native.o'),'-o',str(B/'hud')]
subprocess.run(['gcc','-std=c11','-D_GNU_SOURCE','-c',str(W/'runtime/switch/source/lift_capture_exit.c'),'-o',str(B/'exit-native.o')],check=True)
p=subprocess.run(cmd,capture_output=True,text=True);(O/'hud-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
p=subprocess.run([str(B/'hud')],capture_output=True,text=True);(O/'hud.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
(O/'hud-test.json').write_text(json.dumps(dict(status='PASS',scope='Actual HUD State rasterization and presentation acknowledgment, CPU host bank; no final NRO image'),indent=2));print(p.stdout)
