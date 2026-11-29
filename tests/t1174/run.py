from pathlib import Path
import sys,subprocess,shutil,json,hashlib,time
R=Path(__file__).resolve().parents[2];B=Path(sys.argv[1]).resolve();D=Path('/mnt/v/masseffect/me1-sw2/out/t1174')/sys.argv[2];D.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(*args):return subprocess.check_output(adb+list(args),text=True)
active=call('shell','ps -A | grep -E "lift-host|t1111-probe|t1122-replay|t1130-compare|t1134-compare|t1134-stress" || true');assert not active.strip(),active
for a,b in [('compare.elf','t1134-compare'),('stress.elf','t1134-stress')]:shutil.copyfile(B/a,D/b)
shutil.copytree(B/'romfs/t1111',D/'data');remote='/data/local/tmp/me1-bank/t1174-'+D.name;call('shell','mkdir '+remote)
win=subprocess.check_output(['wslpath','-w',str(D)],text=True).strip();call('push',win+'/.',remote);call('shell','chmod 755 '+remote+'/t1134-compare '+remote+'/t1134-stress')
commands=[]
def run(name,cmd,resultdir=None):
 before=time.time();v=subprocess.run(adb+['shell','cd '+remote+' && '+cmd],capture_output=True,text=True,timeout=600);(D/(name+'.log')).write_text(v.stdout+v.stderr)
 commands.append(dict(name=name,command=cmd,returncode=v.returncode,wall_seconds=time.time()-before));(D/'runs.json').write_text(json.dumps(commands,indent=2))
 if resultdir:
  dest=D/resultdir;win=subprocess.check_output(['wslpath','-w',str(dest)],text=True).strip();call('pull',remote+'/'+resultdir,win)
 assert v.returncode==0,'failed '+name+': '+v.stdout[-500:]+v.stderr
 print(name,'PASS',flush=True)
run('verify','T1174_ACCESS_MODE=2 T1134_VERIFY_ONLY=1 ./t1134-compare data verify 0','verify')
run('dmb','T1174_ACCESS_MODE=0 T1134_VERIFY_ONLY=1 ./t1134-compare data dmb 0','dmb')
run('acquire','T1174_ACCESS_MODE=1 T1134_VERIFY_ONLY=1 ./t1134-compare data acquire 0','acquire')
run('fallback','T1134_DISABLE_RCPC=1 T1134_VERIFY_ONLY=1 ./t1134-compare data fallback 0','fallback')
run('stress','T1174_ACCESS_MODE=2 ./t1134-stress');run('stress-acquire','T1174_ACCESS_MODE=1 ./t1134-stress');run('stress-fallback','T1134_DISABLE_RCPC=1 ./t1134-stress')
for i in range(4):run('compare-'+str(i),'T1174_ACCESS_MODE=1 ./t1134-compare data compare-'+str(i)+' 0','compare-'+str(i))
print('ALL PASS',D)
