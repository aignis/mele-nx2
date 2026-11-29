import subprocess,shutil,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1018')
p=R/'out/t1018/abi-test';shutil.copyfile(p,W/p.name)
a=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
subprocess.run(a+['push',r'V:\masseffect\me1-sw2\out\t1018\abi-test','/data/local/tmp/me1-bank/t1018-abi-test'],check=True)
v=subprocess.run(a+['shell','chmod 700 /data/local/tmp/me1-bank/t1018-abi-test && /data/local/tmp/me1-bank/t1018-abi-test'],capture_output=True,text=True,timeout=15)
(W/'abi-native.log').write_text(v.stdout+v.stderr);assert v.returncode==0 and 'PASS ABI snapshots=3' in v.stdout
(W/'abi-native.json').write_text(json.dumps(dict(binary_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),serial='ff1a3e43',stdout=v.stdout,returncode=v.returncode),indent=2))
print(v.stdout)
