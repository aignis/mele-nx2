from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1174');B=R/'out/t1174-build03';D=W/'thor-01';adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];remote='/data/local/tmp/me1-bank/t1174-thor-01'
def call(*args):return subprocess.check_output(adb+list(args),text=True)
assert not call('shell','ps -A | grep -E "lift-host|t1134-compare|t1134-stress" || true').strip()
expected=hashlib.sha256((B/'compare.elf').read_bytes()).hexdigest();identity=call('shell','sha256sum '+remote+'/t1134-compare');assert identity.split()[0]==expected
rows=[]
for i in range(2):
 name='overhead-'+str(i);assert not (D/(name+'.log')).exists()
 cmd='cd '+remote+' && T1174_ACCESS_MODE=0 ./t1134-compare data '+name+' 0'
 v=subprocess.run(adb+['shell',cmd],capture_output=True,text=True,timeout=120);(D/(name+'.log')).write_text(v.stdout+v.stderr);assert not v.returncode
 win=subprocess.check_output(['wslpath','-w',str(D/name)],text=True).strip();call('pull',remote+'/'+name,win)
 rows.append(dict(name=name,command=cmd,returncode=v.returncode,binary_sha256=expected));print(name,'PASS',flush=True)
(D/'overhead-runs.json').write_text(json.dumps(dict(remote_identity_before=identity,runs=rows,scope='Incremental access-selector overhead within same adapter,old DMB C++ versus mode0 production candidate; not game timing'),indent=2)+'\n')
