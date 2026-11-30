from pathlib import Path
import subprocess,shutil,argparse,json
R=Path(__file__).resolve().parents[2];T=R/'tests/t1198';O=R/'out/t1198/verify';W=Path('/mnt/v/masseffect/me1-sw2/out/t1198');O.mkdir(parents=True,exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('--thor',action='store_true');a=p.parse_args()
commands=[]
def run(c):
 commands.append(c);p=subprocess.run(c,capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stdout+p.stderr;return p.stdout+p.stderr
for cc,flags,name in [('gcc',['-fsanitize=address,undefined'],'read-test-host'),('aarch64-linux-gnu-gcc',['-static'],'read-test')]:
 run([cc,'-O2',*flags,'-Wall','-Wextra',str(T/'read_test.c'),'-o',str(O/name)])
(O/'read-host.log').write_text(run([str(O/'read-test-host')]))
if a.thor:
 adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];remote='/data/local/tmp/me1-bank/t1198-tests'
 run(adb+['shell','mkdir -p '+remote])
 for name in ['bridge-test','read-test']:
  shutil.copyfile(O/name,W/name);run(adb+['push','V:/masseffect/me1-sw2/out/t1198/'+name,remote+'/'+name]);s=run(adb+['shell','chmod 755 '+remote+'/'+name+' && '+remote+'/'+name]);assert 'PASS' in s and 'FAIL' not in s;(O/(name+'-thor.log')).write_text(s)
(O/'read-commands.json').write_text(json.dumps(commands,indent=2));print('SAFE READ AND BRIDGE PASS', 'Thor' if a.thor else 'host')
