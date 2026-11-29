from pathlib import Path
import subprocess,shutil,json,sys
R=Path(__file__).resolve().parents[2];O=R/('out/'+(sys.argv[1] if len(sys.argv)>1 else 't1087-capture'));W=Path('/mnt/v/masseffect/me1-sw2/out/t1087');W.mkdir(exist_ok=True)
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
for name,remote in [('lift-host-t1087','lift-host-t1087'),('build.json','manifest-t1087.json')]:
 shutil.copyfile(O/name,W/name)
 win=subprocess.check_output(['wslpath','-w',str(W/name)],text=True).strip()
 subprocess.run(adb+['push',win,'/data/local/tmp/me1-bank/'+remote],check=True)
subprocess.run(adb+['shell','chmod 755 /data/local/tmp/me1-bank/lift-host-t1087; sha256sum /data/local/tmp/me1-bank/lift-host-t1087'],check=True)
