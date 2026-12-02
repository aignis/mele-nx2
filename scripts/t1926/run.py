"""T1926 isolated input; reuse T1178 runner hash/rc/completion protocol, no84 environment."""
from pathlib import Path
import subprocess,json,hashlib,time,shlex
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1926-thor133-input'
adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def call(args):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=40)
 with (O/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
m=json.loads((O/'build-manifest.json').read_text())
assert not shell('ps -A | grep -E "lift-host|pad-input|pad-absent" || true')
report={'task':'T1926','status':'PENDING','serial':serial,'scope':m['scope'],'cases':[],'build_manifest_sha256':sha(O/'build-manifest.json'),'runner_reference':{'path':'out/t1178-hle-thor-series04/sources/run.py','sha256':sha(R/'out/t1178-hle-thor-series04/sources/run.py'),'reuse':'ADB serial, hash gates, env-i, runner rc/stop/complete markers and watchdog; independent fixture environment, no historical link lists or snapshot gate.'},'physical_controller':False,'clock_changes':False}
report['device']=shell('uname -a; getconf PAGESIZE; df -k /data/local/tmp')
remote='/data/local/tmp/me1-t1926-'+str(int(time.time()));shell('mkdir '+remote)
for label,v in m['executables'].items():
 p=O/Path(v['path']).name;assert sha(p)==v['sha256'];target=remote+'/'+p.name
 call(['push',str(p),target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==v['sha256']
for case,label,spec in [('script','input','0.3-0.8:0x4010+1.2-1.7:0x2040'),('absent','absent','0.3-0.8:0x4010+1.2-1.7:0x2040'),('unset','input',None)]:
 d=remote+'/'+case;shell('mkdir '+d);env={'ME1_PAD_SCRIPT':spec} if spec else {}
 command='env -i PATH=/system/bin:/system/xbin '+('ME1_PAD_SCRIPT='+shlex.quote(spec)+' ' if spec else '')+remote+'/pad-'+label
 script='''#!/system/bin/sh
cd DIR || exit 1
exec > runner.log 2>&1
echo $$ > runner.pid
COMMAND > startup.log 2>&1 &
guest_pid=$!
echo "$guest_pid" > guest.pid
( sleep 10; if kill -0 "$guest_pid" 2>/dev/null; then echo watchdog_timeout > stop-reason; kill "$guest_pid"; fi ) &
watchdog=$!
wait "$guest_pid"
rc=$?
echo "$rc" > returncode
kill "$watchdog" 2>/dev/null
test -f stop-reason || echo exited > stop-reason
touch runner.complete
'''.replace('DIR',d).replace('COMMAND',command)
 local=O/(case+'-run.sh');local.write_bytes(script.encode());call(['push',str(local),d+'/run.sh']);shell('sh '+d+'/run.sh');call(['pull',d,str(O/('device-'+case))])
 p=O/('device-'+case);log=(p/'startup.log').read_text();rc=(p/'returncode').read_text().strip()
 assert (p/'runner.complete').exists() and rc=='0',log
 assert (p/'stop-reason').read_text().strip()=='exited' and 'PASS' in log,log
 if case=='script':
  assert 'PASS transitions=5' in log and 'PAD_SCRIPT first_read' in log and log.count('SCE_PAD_READ ')==5,log
  assert ' T me1_pad_get_buttons' in (O/'input-symbols.txt').read_text()
 elif case=='absent':
  assert 'PASS absent provider blocks script' in log and 'PAD_SCRIPT first_read' not in log,log
  assert ' T me1_pad_get_buttons' not in (O/'absent-symbols.txt').read_text()
 else:assert 'PASS transitions=1' in log and 'PAD_SCRIPT first_read' not in log,log
 report['cases'].append(dict(case=case,environment=env,returncode=rc,stdout=log,log_sha256=sha(p/'startup.log'),remote=d))
report['status']='PASS_ISOLATED_NATIVE_INPUT';report['remote']=remote
(O/'input-proof.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(report['cases']),'cases; no133 traversal claim')
