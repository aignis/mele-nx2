from pathlib import Path
import hashlib,json,subprocess,shutil,time
R=Path(__file__).resolve().parents[3];P=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7');B=R/'out/t1174-thor-build';W=Path('/mnt/v/masseffect/me1-sw2/out/t1174/thor-batch2');W.mkdir(exist_ok=False)
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];remote='/data/local/tmp/me1-bank/t1174-native-batch2'
def call(*args):return subprocess.check_output(adb+list(args),text=True)
def win(p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
assert not call('shell','ps -A | grep -E "lift-host|t1174-replay|prefix-replay" || true').strip()
shutil.copyfile(B/'build.json',W/'build.json');v=json.loads((B/'build.json').read_text())['variants']
for n in ['reference','off']:shutil.copyfile(v[n]['binary'],W/('t1174-'+('reference' if n=='reference' else 'candidate')))
for src,n in [(B/'io-probe','io-probe'),(P/'core-replay.elf','core-replay'),(P/'evidence/prefix/prefix-replay.elf','prefix-replay'),(P/'evidence/prefix/prefix-publication.elf','prefix-publication')]:shutil.copyfile(src,W/n)
shutil.copytree('/mnt/v/masseffect/me1-sw2/out/t1117/inputs/romfs/t1111',W/'data')
call('shell','mkdir '+remote);call('push',win(W)+'/.',remote)
for n in ['reference','candidate']:
 src=W/('t1174-'+n);call('push',win(src),'/data/local/tmp/me1-bank/'+src.name)
call('shell','chmod 755 '+remote+'/* /data/local/tmp/me1-bank/t1174-reference /data/local/tmp/me1-bank/t1174-candidate; printf dmb > /data/local/tmp/me1-bank/t1174-cpu-access.txt')
records=[]
for name,cmd in [('io','./io-probe'),('core','./core-replay data core-results 0'),('prefix-on','./prefix-replay 0 1'),('prefix-off','./prefix-replay 0 0'),('publication','./prefix-publication 0')]:
 z=subprocess.run(adb+['shell','cd '+remote+' && '+cmd],capture_output=True,text=True,timeout=180);(W/(name+'.log')).write_text(z.stdout+z.stderr);records.append(dict(name=name,command=cmd,returncode=z.returncode));(W/'native.json').write_text(json.dumps(records,indent=2));print(name,z.returncode,z.stdout[-250:],flush=True);assert z.returncode==0,name
call('pull',remote+'/core-results',win(W/'core-results'))
with (W/'native-validation.json').open('w') as f:subprocess.run(['python3',str(R/'tests/t1111/validate_results.py'),str(W/'core-results')],stdout=f,check=True)
(W/'identity.json').write_text(call('shell','sha256sum '+remote+'/*replay '+remote+'/prefix-publication /data/local/tmp/me1-bank/t1174-reference /data/local/tmp/me1-bank/t1174-candidate'))
print('NATIVE PASS',flush=True)
