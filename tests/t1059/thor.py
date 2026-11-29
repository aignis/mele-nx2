from pathlib import Path
import subprocess,shutil,time,json,sys
R=Path(__file__).resolve().parents[2];O=R/'out/t1059';W=Path('/mnt/v/masseffect/me1-sw2/out/t1059');W.mkdir(parents=True,exist_ok=True)
shutil.copy2(O/'fixture-arm',W/'fixture-arm')
adb='/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';cmd=[adb,'-s','ff1a3e43'];remote='/data/local/tmp/me1-bank/t1059-'+str(time.time_ns())
def run(args):return subprocess.run(cmd+args,text=True,capture_output=True,check=True)
run(['push',r'V:\masseffect\me1-sw2\out\t1059\fixture-arm','/data/local/tmp/me1-bank/t1059-fixture'])
ret=run(['shell','chmod 755 /data/local/tmp/me1-bank/t1059-fixture && /data/local/tmp/me1-bank/t1059-fixture '+remote]);(O/'thor.log').write_text(ret.stdout+ret.stderr)
name=remote.split('/')[-1];run(['pull',remote,'V:\\masseffect\\me1-sw2\\out\\t1059\\'+name]);folder=W/name
sys.path.insert(0,str(R/'tests/t1059'));from validate import validate
result=validate(folder/'shader-input-0',Path('/home/icasula/e2-t73-offline-reader/out/t985/decoder-state/decode'))
for i in range(1,12):assert not (folder/('shader-input-'+str(i))/'complete').exists()
result['device']='ff1a3e43';result['negative_captures']=11;(O/'thor-result.json').write_text(json.dumps(result,indent=2));print('PASS Thor',result)
