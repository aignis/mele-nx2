# Isolated Thor launch; no game resource transfers. Detached runner records rc/stop reason.
import argparse,hashlib,json,shlex,shutil,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t993')
p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--variant',choices=['A','B'],required=True);p.add_argument('--seconds',type=int,default=90);p.add_argument('--aa',action='store_true',default=True);p.add_argument('--frequency',type=int,default=199);a=p.parse_args()
assert a.attempt.replace('-','').isalnum();assert 1<=a.seconds<=300
O=W/a.attempt;O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
adb='/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def call(args,timeout=30,check=True):
 v=subprocess.run([adb,'-s',serial,*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(args=args,rc=v.returncode,stdout=v.stdout,stderr=v.stderr))+'\n')
 if check and v.returncode:raise RuntimeError(v.stderr)
 return v.stdout.strip()
def shell(s,**kw):return call(['shell',s],**kw)
def win(p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
control=a.variant=='A'
manifest=Path('/home/icasula/e1-t976-thor-calibration/out/t976/build.json') if control else Path('/mnt/v/masseffect/me1-sw2/out/t984/build.json')
m=json.loads(manifest.read_text());expected=m['binary_sha256' if control else 'candidate_binary_sha256']
binary='lift-host-t976' if control else 'lift-host-t984'
remote_manifest='manifest-t976.json' if control else 'manifest-t984.json'
assert shell('sha256sum /data/local/tmp/me1-bank/'+binary).split()[0]==expected
assert shell('sha256sum /data/local/tmp/me1-bank/'+remote_manifest).split()[0]==sha(manifest)
assert not shell('pidof lift-host-t976 lift-host-t984 lift-host-t935',check=False)
(O/'preflight.log').write_text(shell('date; uname -a; getconf CLK_TCK; getconf PAGESIZE; df -k /data/local/tmp; ps -A | grep lift-host; command -v setsid; getprop security.perf_harden; cat /proc/sys/kernel/perf_event_paranoid; cat /proc/sys/kernel/kptr_restrict; cat /proc/meminfo')+'\n')
remote='/data/local/tmp/me1-bank/t993-'+a.attempt
shell('mkdir '+remote)
env=json.loads(Path('/mnt/c/Users/halco/AppData/Local/Temp/t937-20261129-080446/plan.json').read_text())['environment']
assert env==json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/preregistration.json').read_text())['environment'];assert env['ME1_FAST_HLE']=='1';save(O/'environment.json',env)
script='''#!/system/bin/sh
cd REMOTE || exit 1
exec > runner.log 2>&1
echo $$ > runner.pid
env -i PATH=/system/bin:/system/xbin ENV /data/local/tmp/me1-bank/BINARY > startup.log 2>&1 &
guest_pid=$!
echo "$guest_pid" > guest.pid
(
 sleep SECONDS
 if kill -0 "$guest_pid" 2>/dev/null; then
  echo watchdog_timeout > stop-reason
  kill -KILL "$guest_pid"
 fi
) &
watchdog_pid=$!
(
 perf_pid=
 while kill -0 "$guest_pid" 2>/dev/null; do
  for boundary in 30 150; do
   if [ ! -f boundary$boundary.main.stat ]; then
    line=$(grep "^T886_MAIN_PROGRESS .*flip=$boundary " startup.log)
    if [ -n "$line" ]; then
     tid=${line#*tid=}; tid=${tid%% *}
     cat /proc/uptime > boundary$boundary.uptime.before
     cat /proc/$guest_pid/task/$tid/stat > boundary$boundary.main.stat
     cat /proc/$guest_pid/task/$tid/status > boundary$boundary.main.status
     cat /proc/$guest_pid/stat > boundary$boundary.process.stat
     mkdir -p boundary$boundary.tasks
     for task in /proc/$guest_pid/task/*; do
      taskid=${task##*/}
      cat "$task/stat" > boundary$boundary.tasks/$taskid.stat 2>/dev/null
      cat "$task/comm" > boundary$boundary.tasks/$taskid.comm 2>/dev/null
     done
     cat /proc/uptime > boundary$boundary.uptime.after
    fi
   fi
  done
  if [ -z "$perf_pid" ] && [ -f boundary30.main.stat ]; then
   simpleperf record --no-inherit -p "$guest_pid" -e cpu-clock -f FREQUENCY --call-graph dwarf,8192 -o profile.perf > simpleperf.log 2>&1 &
   perf_pid=$!
   echo "$perf_pid" > simpleperf.pid
   cat /proc/uptime > profile-start.uptime
  fi
  if grep -q T899_CAPTURE_SEALED startup.log; then
  for boundary in 30 150; do
   if [ ! -f boundary$boundary.main.stat ]; then
    line=$(grep "^T886_MAIN_PROGRESS .*flip=$boundary " startup.log)
    if [ -n "$line" ]; then
     tid=${line#*tid=}; tid=${tid%% *}
     cat /proc/uptime > boundary$boundary.uptime.before
     cat /proc/$guest_pid/task/$tid/stat > boundary$boundary.main.stat
     cat /proc/$guest_pid/task/$tid/status > boundary$boundary.main.status
     cat /proc/$guest_pid/stat > boundary$boundary.process.stat
     mkdir -p boundary$boundary.tasks
     for task in /proc/$guest_pid/task/*; do
      taskid=${task##*/}
      cat "$task/stat" > boundary$boundary.tasks/$taskid.stat 2>/dev/null
      cat "$task/comm" > boundary$boundary.tasks/$taskid.comm 2>/dev/null
     done
     cat /proc/uptime > boundary$boundary.uptime.after
    fi
   fi
  done
   echo intentional_after_seal > stop-reason
   kill -TERM "$guest_pid"
   break
  fi
  for f in /proc/$guest_pid/fd/*; do readlink "$f" 2>/dev/null; done >> opens.log
  if grep -q 'flip=30 ' startup.log && [ ! -f boundary30.stat ]; then
   cat /proc/$guest_pid/stat > boundary30.stat
   cat /proc/$guest_pid/status > boundary30.status
  fi
  sleep 0.1
 done
 if [ -n "$perf_pid" ]; then
  kill -INT "$perf_pid" 2>/dev/null
  wait "$perf_pid"
  echo $? > simpleperf.returncode
 fi
 echo profile_monitor_done > monitor.complete
) &
monitor_pid=$!
wait "$guest_pid"
rc=$?
echo "$rc" > returncode
wait "$monitor_pid"
[ -f stop-reason ] || echo spontaneous_exit > stop-reason
echo complete > runner.complete
kill "$watchdog_pid" "$monitor_pid" 2>/dev/null
exit 0
'''.replace('BINARY',binary).replace('REMOTE',remote).replace('SECONDS',str(a.seconds)).replace('FREQUENCY',str(a.frequency)).replace('ENV',shlex.join([k+'='+v for k,v in sorted(env.items())]))
if a.aa:script=script.replace('  for f in /proc/$guest_pid/fd/*; do readlink "$f" 2>/dev/null; done >> opens.log\n','')
(O/'run.sh').write_text(script)
call(['push',win(O/'run.sh'),remote+'/run.sh'])
start=time.time();save(O/'execution.json',dict(variant=a.variant,binary_sha256=expected,manifest_sha256=sha(manifest),remote=remote,seconds=a.seconds,serial=serial,environment=env,c_free_before=shutil.disk_usage('/mnt/c').free))
print('LAUNCH',a.attempt,flush=True)
print(shell('setsid sh '+remote+'/run.sh </dev/null >/dev/null 2>&1 & echo $!'),flush=True)
last=0
while time.time()-start<a.seconds+15:
 time.sleep(3)
 state=shell('if [ -f '+remote+'/runner.complete ]; then cat '+remote+'/returncode '+remote+'/stop-reason; else tail -n 3 '+remote+'/startup.log; fi',check=False)
 if time.time()-start-last>=20:print('PROGRESS',int(time.time()-start),state[-450:],flush=True);last=time.time()-start
 if shell('test -f '+remote+'/runner.complete; echo $?')=='0':break
else:print('RUNNER_INCOMPLETE',flush=True)
call(['pull',remote,win(O/'device')],timeout=90)
text=(O/'device/startup.log').read_text(errors='replace')
stop=(O/'device/stop-reason').read_text().strip() if (O/'device/stop-reason').exists() else 'NO_MARKER'
rc=(O/'device/returncode').read_text().strip() if (O/'device/returncode').exists() else None
opens=(O/'device/opens.log').read_text().splitlines() if (O/'device/opens.log').exists() else []
result=dict(returncode=rc,stop_reason=stop,complete=(O/'device/runner.complete').exists(),faults=[l for l in text.splitlines() if l.startswith(('HOST_BLOCK_FAULT','HOST_FAULT_','T899_CAPTURE_REJECT'))],principal=[l for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS')],sealed='T899_CAPTURE_SEALED' in text,positive_game_paths=sorted({p for p in opens if p.startswith(env['ME1_GAME_ROOT']+'/')}),log_sha256=sha(O/'device/startup.log'),c_free_after=shutil.disk_usage('/mnt/c').free)
save(O/'result.json',result);print(json.dumps(result,indent=2),flush=True)
