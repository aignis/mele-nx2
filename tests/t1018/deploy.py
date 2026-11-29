import json,subprocess,hashlib,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t1018';adb='/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
for v in ['A','B']:
 p=O/('lift-host-t1018'+v);remote='/data/local/tmp/me1-bank/'+p.name
 dest=Path('/mnt/v/masseffect/me1-sw2/out/t1018')/p.name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
 win=subprocess.check_output(['wslpath','-w',str(dest)],text=True).strip()
 subprocess.run([adb,'-s','ff1a3e43','push',win,remote],check=True)
 subprocess.run([adb,'-s','ff1a3e43','shell','chmod 700 '+remote],check=True)
 got=subprocess.check_output([adb,'-s','ff1a3e43','shell','sha256sum '+remote],text=True).split()[0]
 assert got==hashlib.sha256(p.read_bytes()).hexdigest()
 print(v,got)
