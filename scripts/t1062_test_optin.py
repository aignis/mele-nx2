from pathlib import Path
import json,subprocess,shutil,time
R=Path(__file__).resolve().parents[1];O=R/'out/t1062';T=R/'out/t1059/tree';P=Path('/mnt/v/masseffect/me1-sw2/out/t1059/7469f700')
shutil.copyfile(P/'serializers.inc',O/'serializers.inc')
c=json.loads((P/'arm-command.json').read_text())
c=[x.replace('-I/home/icasula/e1-t1059-shader-capture/out/t1059/fixture-include','-I'+str(T)).replace('-I/home/icasula/e1-t1059-shader-capture/out/t1059/tree','-I'+str(T)).replace('-I/home/icasula/e1-t1059-shader-capture/out/t1059','-I'+str(O)).replace('/home/icasula/e1-t1059-shader-capture/out/t1059/tree/t8_guest_memory.h',str(T/'t8_guest_memory.h')) for x in c]
c=[str(R/'tests/t1059/fixture_optin.cpp') if x.endswith('/tests/t1059/fixture.cpp') else x for x in c];c[c.index('-o')+1]=str(O/'fixture-optin-arm');c.insert(1,'-I'+str(R/'runtime/switch/source'))
(O/'optin-arm-command.json').write_text(json.dumps(c,indent=2))
with (O/'optin-arm-build.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
d=O/('optin-'+str(time.time_ns()))
with (O/'optin-qemu.log').open('w') as f:subprocess.run(['qemu-aarch64-static',str(O/'fixture-optin-arm'),str(d)],stdout=f,stderr=f,check=True)
subprocess.run(['python3',str(R/'tests/t1059/validate.py'),str(d/'shader-input-0'),str(P/'t985-decode')],check=True)
