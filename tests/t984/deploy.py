from pathlib import Path
import subprocess,hashlib,shutil,json
R=Path(__file__).resolve().parents[2];O=R/'out/t984';W=Path('/mnt/v/masseffect/me1-sw2/out/t984')
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def win(p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
for local,remote in [('lift-host-t984','lift-host-t984'),('build.json','manifest-t984.json')]:
 shutil.copyfile(O/local,W/local);subprocess.run(adb+['push',win(W/local),'/data/local/tmp/me1-bank/'+remote],check=True)
text=subprocess.check_output(adb+['shell','chmod 755 /data/local/tmp/me1-bank/lift-host-t984; sha256sum /data/local/tmp/me1-bank/lift-host-t976 /data/local/tmp/me1-bank/lift-host-t984 /data/local/tmp/me1-bank/manifest-t984.json'],text=True)
(W/'deploy.txt').write_text(text);print(text)
