from pathlib import Path
import argparse,subprocess,json,shutil,hashlib,time,shlex
R=Path(__file__).resolve().parents[3];W=Path('/mnt/v/masseffect/me1-sw2/out/t1198/time');B=R/'out/t1198/time-build'
p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--mode',choices=['reference','off','on'],default='on');a=p.parse_args();assert a.attempt.isalnum()
O=W/a.attempt;O.mkdir(parents=True,exist_ok=False);adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(c):
 v=subprocess.run(adb+c,capture_output=True,text=True,timeout=120)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(args=c,rc=v.returncode,out=v.stdout,err=v.stderr))+'\n')
 assert v.returncode==0,v.stderr
 return v.stdout.strip()
def shell(s):return call(['shell',s])
assert not shell('ps -A | grep -E "lift-host|simpleperf|t1198-guest" || true')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((B/'build.json').read_text());binary=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/control/lift-host') if a.mode=='reference' else B/'lift-host';shutil.copyfile(binary,O/'t1198-guest')
remote='/data/local/tmp/me1-bank/t1198-time-'+a.attempt;shell('mkdir '+remote);call(['push','V:/masseffect/me1-sw2/out/t1198/time/'+a.attempt+'/t1198-guest',remote+'/t1198-guest']);shell('chmod 755 '+remote+'/t1198-guest');assert shell('sha256sum '+remote+'/t1198-guest').split()[0]==sha(binary)
env=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1189/plan.json').read_text())['environment'];env['HOST_POLL_TIME']='1' if a.mode=='on' else '0'
script=r"""#!/system/bin/sh
cd REMOTE || exit 1
exec > runner.log 2>&1
env -i PATH=/system/bin:/system/xbin ENV ./t1198-guest > startup.log 2>&1 &
pid=$!
echo $pid > guest.pid
i=0
post=0
while kill -0 $pid 2>/dev/null && [ $i -lt 120 ]; do
  if [ $post -eq 0 ] && grep -q 'T976_BOUNDARY.*flip=150 ' startup.log; then post=$i; fi
  { echo SNAP $i; cat /proc/uptime; for t in /proc/$pid/task/*; do cat $t/stat; cat $t/schedstat 2>/dev/null; done; } >> tasks.log
  if [ $post -gt 0 ] && [ $((i-post)) -ge 32 ]; then break; fi
  sleep 1
  i=$((i+1))
done
cat /proc/$pid/maps > process.maps
cat /proc/$pid/status > process.status
kill -STOP $pid
# The final unfinished observer record is outside the release-published prefix.
for f in time-*.bin; do
 [ -f "$f" ] || continue
 n=$(od -An -tu8 -j40 -N8 "$f" | tr -d ' ')
 truncate -s $((128+128*n)) "$f"
done
kill -KILL $pid
wait $pid
echo $? > returncode
echo intentional_temporal_stop > stop-reason
echo complete > runner.complete
"""
script=script.replace('REMOTE',remote).replace('ENV',shlex.join([k+'='+v for k,v in sorted(env.items())]));(O/'run.sh').write_text(script);call(['push','V:/masseffect/me1-sw2/out/t1198/time/'+a.attempt+'/run.sh',remote+'/run.sh'])
(O/'execution.json').write_text(json.dumps(dict(remote=remote,binary_sha256=sha(binary),environment=env,mode=a.mode,windows=['flip30->flip150','flip150->monotonic+30s'],ceiling_seconds=120,diagnostic=True),indent=2))
shell('setsid sh '+remote+'/run.sh </dev/null >/dev/null 2>&1 &');print('LAUNCH',remote,flush=True)
for i in range(30):
 time.sleep(5)
 if i%4==0:print(shell('tail -n 2 '+remote+'/startup.log')[-500:],flush=True)
 if shell('test -f '+remote+'/runner.complete; echo $?')=='0':break
assert shell('test -f '+remote+'/runner.complete; echo $?')=='0','runner did not finish'
call(['pull',remote,'V:/masseffect/me1-sw2/out/t1198/time/'+a.attempt+'/device']);print('CAPTURED',O,flush=True)
