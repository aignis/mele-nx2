from pathlib import Path
import argparse,subprocess,json,shutil,hashlib,time,shlex
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1198');B=R/'out/t1198/build'
p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--seconds',type=int,default=75);a=p.parse_args();assert a.attempt.isalnum() and 1<=a.seconds<=180
O=W/a.attempt;O.mkdir(parents=True,exist_ok=False);adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(c):
 v=subprocess.run(adb+c,capture_output=True,text=True,timeout=90)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(args=c,rc=v.returncode,out=v.stdout,err=v.stderr))+'\n')
 assert v.returncode==0,v.stderr
 return v.stdout.strip()
def shell(s):return call(['shell',s])
assert not shell('ps -A | grep -E "lift-host|simpleperf|t1174-reference|t1198-guest" || true')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((B/'build.json').read_text());assert sha(B/'lift-host')==manifest['sha256'];shutil.copyfile(B/'lift-host',O/'t1198-guest')
remote='/data/local/tmp/me1-bank/t1198-'+a.attempt;shell('mkdir '+remote);call(['push','V:/masseffect/me1-sw2/out/t1198/'+a.attempt+'/t1198-guest',remote+'/t1198-guest']);shell('chmod 755 '+remote+'/t1198-guest');assert shell('sha256sum '+remote+'/t1198-guest').split()[0]==manifest['sha256']
env=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1189/plan.json').read_text())['environment'];env['HOST_POLL_TRACE']='1'
script='#!/system/bin/sh\ncd REMOTE || exit 1\nexec > runner.log 2>&1\nenv -i PATH=/system/bin:/system/xbin ENV ./t1198-guest > startup.log 2>&1 &\npid=$!\necho $pid > guest.pid\nsleep SECONDS\ncat /proc/$pid/maps > process.maps\ncat /proc/$pid/status > process.status\nkill -TERM $pid\nsleep 1\nkill -KILL $pid 2>/dev/null\nwait $pid\necho $? > returncode\necho intentional_diagnostic_stop > stop-reason\necho complete > runner.complete\n'
script=script.replace('REMOTE',remote).replace('SECONDS',str(a.seconds)).replace('ENV',shlex.join([k+'='+v for k,v in sorted(env.items())]));(O/'run.sh').write_text(script);call(['push','V:/masseffect/me1-sw2/out/t1198/'+a.attempt+'/run.sh',remote+'/run.sh'])
(O/'execution.json').write_text(json.dumps(dict(remote=remote,binary_sha256=manifest['sha256'],environment=env,duration=a.seconds,diagnostic=True),indent=2))
shell('setsid sh '+remote+'/run.sh </dev/null >/dev/null 2>&1 &');print('LAUNCH',remote,flush=True)
for i in range((a.seconds+20)//5):
 time.sleep(5)
 if i%4==0:print(shell('tail -n 2 '+remote+'/startup.log')[-700:],flush=True)
 if shell('test -f '+remote+'/runner.complete; echo $?')=='0':break
call(['pull',remote,'V:/masseffect/me1-sw2/out/t1198/'+a.attempt+'/device']);print('CAPTURED',O,flush=True)
