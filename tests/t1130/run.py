from pathlib import Path
import subprocess,shutil,json,sys,time
R=Path(__file__).resolve().parents[2];B=Path(sys.argv[1]).resolve();run_name=sys.argv[2] if len(sys.argv)>2 else B.name;O=Path('/mnt/v/masseffect/me1-sw2/out/t1130')/run_name;O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(*a):return subprocess.check_output(adb+list(a),text=True)
active=call('shell','ps -A | grep -E "lift-host|t1111-probe|t1122-replay|t1130-compare" || true');assert not active.strip(),active
remote='/data/local/tmp/me1-bank/t1130-'+run_name
call('shell','mkdir '+remote)
shutil.copyfile(B/'compare.elf',O/'t1130-compare');shutil.copytree(B/'romfs/t1111',O/'data')
win=subprocess.check_output(['wslpath','-w',str(O)],text=True).strip();call('push',win+'/.',remote)
call('shell','chmod 755 '+remote+'/t1130-compare')
metadata=[]
for i in range(4):
 snapshot=lambda:call('shell','cat /sys/devices/system/cpu/cpu5/cpufreq/scaling_cur_freq; dumpsys battery | grep temperature')
 before=snapshot();begin=time.time()
 v=subprocess.run(adb+['shell','cd '+remote+' && taskset 20 ./t1130-compare data run-'+str(i)+' 0'],capture_output=True,text=True,timeout=180)
 (O/('run-'+str(i)+'.log')).write_text(v.stdout+v.stderr)
 if v.returncode!=0:
  (O/'technical-failure.json').write_text(json.dumps(dict(run=i,returncode=v.returncode,stdout=v.stdout,stderr=v.stderr,metadata=metadata,before=before),indent=2))
  raise RuntimeError('Technical failure; preserve all results and do not replace selectively')
 after=snapshot();metadata.append(dict(run=i,before=before,after=after,wall_seconds=time.time()-begin,returncode=v.returncode))
 (O/'run-metadata.json').write_text(json.dumps(metadata,indent=2))
 print('RUN',i,'PASS',flush=True)
for i in range(4):
 dest=O/('run-'+str(i));win=subprocess.check_output(['wslpath','-w',str(dest)],text=True).strip();call('pull',remote+'/run-'+str(i),win)
 (B/'run-metadata.json').write_text(json.dumps(metadata,indent=2))
(O/'run-metadata.json').write_text(json.dumps(metadata,indent=2));print('THOR PASS',O)
