from pathlib import Path
import subprocess,shutil,json,hashlib
R=Path(__file__).resolve().parents[3];O=Path('/mnt/v/masseffect/me1-sw2/out/t1205/utility/native-gates');O.mkdir(exist_ok=True)
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(c):
 v=subprocess.run(adb+c,capture_output=True,text=True);assert not v.returncode,(c,v.stderr);return v.stdout
call(['shell','mkdir -p /data/local/tmp/me1-t1205-utility']);res={}
for name in ['gate','gate512','abi','abi-off']:
 shutil.copyfile(R/'out/t1205'/name,O/name);call(['push','V:/masseffect/me1-sw2/out/t1205/utility/native-gates/'+name,'/data/local/tmp/me1-t1205-utility/'+name]);call(['shell','chmod 755'+' /data/local/tmp/me1-t1205-utility/'+name])
 for arg in (['0','1'] if name.startswith('gate') else ['']):
  v=call(['shell','/data/local/tmp/me1-t1205-utility/'+name+' '+arg]);res[name+arg]=dict(output=v,sha256=hashlib.sha256((O/name).read_bytes()).hexdigest());print(name,arg,v.strip())
(O/'results.json').write_text(json.dumps(res,indent=2))
