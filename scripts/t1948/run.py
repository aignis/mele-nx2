"""One bounded console-save working-copy attempt; CROSS only, no dialog response."""
from pathlib import Path
import json,hashlib,subprocess,shlex,time,datetime,uuid,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t1951-thor-console-load';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
DEADLINE=datetime.datetime(2026,12,2,11,10,tzinfo=datetime.timezone.utc).timestamp()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def remaining():return int(DEADLINE-time.time())
def call(args,timeout=680):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
assert remaining()>60
assert not (O/'game-attempt.launched').exists(), 'one game attempt only'
m=json.loads((O/'manifest.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());test=json.loads((R/'out/t1943-thor-console-load/enum-test.json').read_text());assert test['status']=='PASS_ENUM_GATE_QEMU'
assert inv['originals_verified'] and {x['kind'] for x in inv['slots']}=={'manual','autosave'}
def verify_local():
 for x in inv['files']:
  assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']
  assert sha(Path(inv['working_root'])/x['relative'])==x['sha256']
verify_local();exe=O/'lift-host-thor133-t1951';assert sha(exe)==m['binary']['sha256']
assert not shell('ps -A | grep -E "lift-host|pad-input|pad-absent" || true')
clock=int(shell('date +%s'));assert abs(clock-time.time())<5
prior=json.loads((R/'out/t1931-thor133/startup-proof.json').read_text());assert shell('sha256sum '+prior['guest_image']['remote']).split()[0]==prior['guest_image']['sha256']
remote='/data/local/tmp/me1-t1943-'+uuid.uuid4().hex;target=remote+'/'+exe.name
shell('mkdir '+remote+' && mkdir '+remote+'/savedata');call(['push',str(exe),target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==sha(exe)
call(['push',str(O/'seed/268435457'),remote+'/savedata/'])
paths=[remote+'/savedata/'+x['relative'] for x in inv['files']];actual=shell('sha256sum '+' '.join(map(shlex.quote,paths)))
remote_hashes={line.split(maxsplit=1)[1]:line.split()[0] for line in actual.splitlines()}
assert all(remote_hashes[p]==x['sha256'] for p,x in zip(paths,inv['files']))
(O/'seed-proof.json').write_text(json.dumps(dict(source_inventory_sha256=sha(O/'save-inventory.json'),remote=remote,verified_files=remote_hashes,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
env=dict(prior['environment']);env.pop('ME1_SAMPLE_MS',None);env['ME1_T1943_RUN_ROOT']=remote;env['ME1_T1948_RET_PC']=m['ret_probe']['host_pc'];env['ME1_PAD_SCRIPT']='+'.join(f'{3+5*i}-{3+5*i+0.3:g}:0x4000' for i in range(120))
command='env -i PATH=/system/bin:/system/xbin '+' '.join(k+'='+shlex.quote(v) for k,v in env.items())+' '+target
assert remaining()>30;seconds=min(600,remaining()-20)
script='#!/system/bin/sh\ncd DIR || exit 1\nexec > runner.log 2>&1\necho $$ > runner.pid\nnow=$(date +%s)\nremaining=$((DEADLINE-now-10))\ntest "$remaining" -gt 0 || exit 2\nseconds=SECONDS\ntest "$seconds" -le "$remaining" || seconds=$remaining\ndate -u > start-utc\nCOMMAND > startup.log 2>&1 &\nguest_pid=$!\necho "$guest_pid" > guest.pid\n( sleep "$seconds"; if kill -0 "$guest_pid" 2>/dev/null; then echo watchdog_timeout > stop-reason; kill -INT "$guest_pid"; sleep 3; kill -KILL "$guest_pid" 2>/dev/null; fi ) &\nwatchdog=$!\nwait "$guest_pid"\nrc=$?\necho "$rc" > returncode\nkill "$watchdog" 2>/dev/null\ntest -f stop-reason || echo exited > stop-reason\ndate -u > end-utc\ntouch runner.complete\n'.replace('DIR',remote).replace('DEADLINE',str(int(DEADLINE))).replace('SECONDS',str(seconds)).replace('COMMAND',command)
local=O/'run.sh';local.write_bytes(script.encode());call(['push',str(local),remote+'/run.sh']);assert remaining()>seconds+5
shutil.copyfile(O/'manifest.json',O/'launch-manifest.json');(O/'game-attempt.launched').write_text(remote+'\n');shell('sh '+remote+'/run.sh');d=O/'device';d.mkdir(exist_ok=True)
for name in ['startup.log','runner.log','runner.pid','guest.pid','returncode','stop-reason','runner.complete','start-utc','end-utc']:call(['pull',remote+'/'+name,str(d/name)])
call(['pull',remote+'/savedata',str(d/'savedata-after')]);verify_local()
prefixes=('T1935_FATAL','HOST_BLOCK_FAULT','T1943_ENUM','T1943_SAVE_ENUM','T1943_HLE sceSaveData','T1943_FILE','PAD_SCRIPT','T1943_PAD_BUFFER','T1948_')
with (d/'startup.log').open(encoding='utf-8',errors='replace') as f:lines=[x.rstrip('\n') for x in f if x.startswith(prefixes)]
assert (d/'runner.complete').exists()
proof=dict(task='T1951',serial=serial,remote=remote,deadline_utc='2026-12-02T11:10:00Z',watchdog_seconds=seconds,source_manifest_sha256=sha(O/'launch-manifest.json'),source_inventory_sha256=sha(O/'save-inventory.json'),binary_sha256=sha(exe),environment=env,returncode=(d/'returncode').read_text().strip(),stop_reason=(d/'stop-reason').read_text().strip(),start_utc=(d/'start-utc').read_text().strip(),end_utc=(d/'end-utc').read_text().strip(),startup_log_sha256=sha(d/'startup.log'),fatal_lines=[x for x in lines if x.startswith(('T1935_FATAL','HOST_BLOCK_FAULT'))],enum_lines=[x for x in lines if x.startswith(('T1943_ENUM','T1943_SAVE_ENUM'))],savedata_lines=[x for x in lines if x.startswith('T1943_HLE sceSaveData')],file_lines=[x for x in lines if x.startswith('T1943_FILE')],pad_edges=[x for x in lines if x.startswith('PAD_SCRIPT')],pad_masks=sorted(set(x.split('buttons=')[1].split()[0] for x in lines if x.startswith('T1943_PAD_BUFFER'))),originals_unchanged=True,local_working_seed_unchanged=True,claims=dict(Normandy=False,restored=False,sampling=False),scope='Only console-save working copy and CROSS-only intervals; no alternate route, renderer or NRO')
proof['witness_lines']=[x for x in lines if x.startswith('T1948_')]
if any(x.startswith('T1948_IDENTITY') for x in lines):
 call(['pull',remote+'/world-witness.jsonl',str(d/'world-witness.jsonl')])
 proof['world_witnesses']=[json.loads(x) for x in (d/'world-witness.jsonl').read_text().splitlines()]
 proof['world_witness']=proof['world_witnesses'][-1]
 proof['neutral_release_observed']=any(x.startswith('T1948_RELEASE') for x in lines)
(O/'startup-proof.json').write_text(json.dumps(proof,indent=2)+'\n');print('RUN_COMPLETE',proof['returncode'],proof['stop_reason'],'pad_masks',proof['pad_masks'],'savedata',len(proof['savedata_lines']))
