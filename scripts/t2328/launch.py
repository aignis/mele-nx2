import os
"""One bounded console-save working-copy attempt; CROSS only, no dialog response."""
from pathlib import Path
import json,hashlib,subprocess,shlex,time,datetime,uuid,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out'/'t2328-af-variant';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
DEADLINE=datetime.datetime(2026,12,2,11,10,tzinfo=datetime.timezone.utc).timestamp()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def remaining():return max(0,int(float(os.environ.get('T1966_DEADLINE_EPOCH','1796216366'))-time.time()))
def call(args,timeout=1000):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
assert remaining()>60
assert not (O/'game-attempt.launched').exists(), 'one game attempt only'
m=json.loads((O/'thor-manifest.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());test=json.loads((R/'out/t1943-thor-console-load/enum-test.json').read_text());assert test['status']=='PASS_ENUM_GATE_QEMU'
q=json.loads((R/'out/t1984-witness-v2/test.json').read_text());assert q['status']=='PASS_QEMU' and q['binary_sha256']=='975d4e0253998df295844ce477fb4a50e0996820b185a44321d38bd9c70539ac'
selected=next(x for x in m['retained_inputs'] if x['path'].endswith('/main-effective.o'));assert sha(Path(selected['path'].replace('/mnt/v/','V:/')))==selected['sha256']
assert json.loads((O/'qemu64.json').read_text())['status']=='PASS_FRESH_QEMU64'
assert json.loads((O/'inventory.json').read_text())['sites']==8300
hq=json.loads((O/'heap-test.json').read_text());assert hq['status']=='PASS_QEMU' and hq['binary_sha256']=='8de254fb6c989ec73e4b408683a81d89e02114546f36e859957d4eb5f4c9beda'
tq=json.loads((O/'task-test.json').read_text());assert tq['status']=='PASS_QEMU_TASK_LIFECYCLE' and tq['binary_sha256']=='8de254fb6c989ec73e4b408683a81d89e02114546f36e859957d4eb5f4c9beda'
assert inv['originals_verified'] and {x['kind'] for x in inv['slots']}=={'manual','autosave'}
def verify_local():
 for x in inv['files']:
  assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']
  assert sha(Path(inv['working_root'])/x['relative'])==x['sha256']
verify_local();exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe)==m['binary']['sha256']
assert not shell('ps -A | grep -E "lift-host|pad-input|pad-absent" || true')
clock=int(shell('date +%s'));assert abs(clock-time.time())<5
prior=json.loads((R/'out/t1931-thor133/startup-proof.json').read_text());assert shell('sha256sum '+prior['guest_image']['remote']).split()[0]==prior['guest_image']['sha256']
remote='/data/local/tmp/me1-t1943-'+uuid.uuid4().hex;target=remote+'/'+exe.name
shell('mkdir '+remote+' && mkdir '+remote+'/savedata');call(['push',str(exe),target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==sha(exe)
call(['push',str(R/'out/t2273-jump-metadata/seed/268435457'),remote+'/savedata/'])
paths=[remote+'/savedata/'+x['relative'] for x in inv['files']];actual=shell('sha256sum '+' '.join(map(shlex.quote,paths)))
remote_hashes={line.split(maxsplit=1)[1]:line.split()[0] for line in actual.splitlines()}
assert all(remote_hashes[p]==x['sha256'] for p,x in zip(paths,inv['files']))
(O/'seed-proof.json').write_text(json.dumps(dict(source_inventory_sha256=sha(O/'save-inventory.json'),remote=remote,verified_files=remote_hashes,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
env=dict(prior['environment']);env.update(ME1_FAST_HLE='1',ME1_FAST_TIER2='1');env.pop('ME1_SAMPLE_MS',None);env['ME1_T1943_RUN_ROOT']=remote;env['ME1_T1948_RET_PC']=m['ret_probe']['host_pc'];env['ME1_T1957_SITES']=','.join(x['host_pc']+':'+x['original']+':'+x['guest_pc'] for x in m['application_probes']+m['task_probes']);env['ME1_PAD_SCRIPT']='+'.join(f'{3+5*i}-{3+5*i+0.3:g}:0x4000' for i in range(120))
command='env -i PATH=/system/bin:/system/xbin '+' '.join(k+'='+shlex.quote(v) for k,v in env.items())+' '+target
assert remaining()>30;seconds=min(900,remaining()-20)
script='#!/system/bin/sh\ncd DIR || exit 1\nexec > runner.log 2>&1\necho $$ > runner.pid\nnow=$(date +%s)\nremaining=$((DEADLINE-now-10))\ntest "$remaining" -gt 0 || exit 2\nseconds=SECONDS\ntest "$seconds" -le "$remaining" || seconds=$remaining\ndate -u > start-utc\nCOMMAND > startup.log 2>&1 &\nguest_pid=$!\necho "$guest_pid" > guest.pid\n( sleep "$seconds"; if kill -0 "$guest_pid" 2>/dev/null; then echo watchdog_timeout > stop-reason; kill -INT "$guest_pid"; sleep 3; kill -KILL "$guest_pid" 2>/dev/null; fi ) &\nwatchdog=$!\nwait "$guest_pid"\nrc=$?\necho "$rc" > returncode\nkill "$watchdog" 2>/dev/null\ntest -f stop-reason || echo exited > stop-reason\ndate -u > end-utc\ntouch runner.complete\n'.replace('DIR',remote).replace('DEADLINE',str(int(time.time()+1020))).replace('SECONDS',str(seconds)).replace('COMMAND',command)
local=O/'run.sh';local.write_bytes(script.encode());call(['push',str(local),remote+'/run.sh']);assert remaining()>seconds+5
shutil.copyfile(O/'thor-manifest.json',O/'launch-manifest.json');(O/'game-attempt.launched').write_text(remote+'\n');shell('sh '+remote+'/run.sh')
print('GUEST_FINISHED; use collect.py for existing attempt',flush=True)
