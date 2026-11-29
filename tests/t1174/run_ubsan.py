from pathlib import Path
import argparse,subprocess,hashlib,json,shutil
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--name',required=True);a=p.parse_args();assert a.name.replace('-','').isalnum();b=a.build.resolve();o=Path('/mnt/v/masseffect/me1-sw2/out/t1174')/a.name;o.mkdir(exist_ok=False)
shutil.copyfile(b/'compare.elf',o/'replay');adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43'];call=lambda *args:subprocess.check_output(adb+list(args),text=True)
assert not call('shell','ps -A | grep -E "lift-host|t1134-compare|t1134-stress| replay$" || true').strip()
remote='/data/local/tmp/me1-bank/t1174-'+a.name;call('shell','mkdir '+remote)
win=lambda p:subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
call('push',win(o/'replay'),remote+'/replay');call('shell','chmod 755 '+remote+'/replay')
identity=call('shell','sha256sum '+remote+'/replay');assert hashlib.sha256((o/'replay').read_bytes()).hexdigest()==identity.split()[0];(o/'remote-sha256.txt').write_text(identity)
rows=[]
for mode in range(3):
 dst='mode'+str(mode);cmd='cd '+remote+' && T1174_ACCESS_MODE='+str(mode)+' T1134_VERIFY_ONLY=1 ./replay /data/local/tmp/me1-bank/t1174-thor-01/data '+dst+' 0'
 v=subprocess.run(adb+['shell',cmd],capture_output=True,text=True,timeout=120);(o/(dst+'.log')).write_text(v.stdout+v.stderr);assert v.returncode==0
 call('pull',remote+'/'+dst,win(o/dst));rows.append(dict(mode=mode,rc=v.returncode,command=cmd));print('UBSAN',mode,'PASS',flush=True)
(o/'runs.json').write_text(json.dumps(rows,indent=2)+'\n')
