
import subprocess,shutil,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1086';W=Path('/mnt/v/masseffect/me1-sw2/out/t1086');W.mkdir(parents=True,exist_ok=True)
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(*a):return subprocess.check_output(adb+list(a),text=True)
def win(p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
for name,remote in [('lift-host-t1086','lift-host-t1086'),('build.json','manifest-t1086.json'),('test/arm','lookup-test-t1086')]:
 dst=W/Path(name).name;shutil.copyfile(O/name,dst);print(call('push',win(dst),'/data/local/tmp/me1-bank/'+remote))
print(call('shell','chmod 755 /data/local/tmp/me1-bank/lift-host-t1086 /data/local/tmp/me1-bank/lookup-test-t1086; /data/local/tmp/me1-bank/lookup-test-t1086; sha256sum /data/local/tmp/me1-bank/lift-host-t1086'))
