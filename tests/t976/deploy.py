from pathlib import Path
import subprocess,hashlib,shutil,json
R=Path(__file__).resolve().parents[2];O=R/'out/t976';W=Path('/mnt/v/masseffect/me1-sw2/out/t976')
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(*a):return subprocess.check_output(adb+list(a),text=True)
def win(p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
subprocess.run(['aarch64-linux-gnu-gcc','-O2','-static',str(R/'tests/t976/clock_probe.c'),'-o',str(O/'clock-probe')],check=True)
for local,remote in [('lift-host-t976','lift-host-t976'),('build.json','manifest-t976.json'),('clock-probe','clock-probe-t976')]:
 shutil.copyfile(O/local,W/local);print(call('push',win(W/local),'/data/local/tmp/me1-bank/'+remote))
print(call('shell','chmod 755 /data/local/tmp/me1-bank/lift-host-t976 /data/local/tmp/me1-bank/clock-probe-t976; sha256sum /data/local/tmp/me1-bank/lift-host-t976; /data/local/tmp/me1-bank/clock-probe-t976'))
(W/'clock-probe.txt').write_text(call('shell','/data/local/tmp/me1-bank/clock-probe-t976'))
