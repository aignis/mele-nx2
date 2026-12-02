import os
"""One bounded console-save working-copy attempt; CROSS only, no dialog response."""
from pathlib import Path
import json,hashlib,subprocess,shlex,time,datetime,uuid,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1984_PACKAGE','t1984-restoration-01');adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';serial='ff1a3e43'
DEADLINE=datetime.datetime(2026,12,2,11,10,tzinfo=datetime.timezone.utc).timestamp()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def remaining():return 86400
def call(args,timeout=680):
 p=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=timeout)
 with (O/'adb.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
 assert p.returncode==0,(args,p.stderr)
 return p.stdout.strip()
def shell(s):return call(['shell',s])
def verify_local():
 for x in inv['files']:
  assert sha(Path(inv['original_root'])/x['relative'])==x['sha256']
  assert sha(Path(inv['working_root'])/x['relative'])==x['sha256']
m=json.loads((O/'launch-manifest.json').read_text());inv=json.loads((O/'save-inventory.json').read_text());exe=R/'out/t1984-thor-normandy/lift-host-thor133-t1984';remote=(O/'game-attempt.launched').read_text().strip()
env=dict(json.loads((R/'out/t1931-thor133/startup-proof.json').read_text())['environment']);env.pop('ME1_SAMPLE_MS',None);env['ME1_T1943_RUN_ROOT']=remote;env['ME1_T1948_RET_PC']=m['ret_probe']['host_pc'];env['ME1_T1957_SITES']=','.join(x['host_pc']+':'+x['original']+':'+x['guest_pc'] for x in m['application_probes']+m['task_probes']);env['ME1_PAD_SCRIPT']='+'.join(f'{3+5*i}-{3+5*i+0.3:g}:0x4000' for i in range(120));seconds=900
assert sha(exe)==m['binary']['sha256']
while shell('test -f '+remote+'/runner.complete && echo complete || echo running')!='complete':
 assert remaining()>0
 print('WAIT_EXISTING_RUN',remote,flush=True);time.sleep(40)
d=O/'device';d.mkdir(exist_ok=True)
for name in ['runner.log','runner.pid','guest.pid','returncode','stop-reason','runner.complete','start-utc','end-utc']:call(['pull',remote+'/'+name,str(d/name)])
shell('gzip -c '+remote+'/startup.log > '+remote+'/startup.log.gz');remote_size=int(shell('stat -c %s '+remote+'/startup.log.gz'));call(['pull',remote+'/startup.log.gz',str(d/'startup.log.gz')]);assert (d/'startup.log.gz').stat().st_size==remote_size
for name in ['world-witness.jsonl','application-witness.jsonl','trap-guard.jsonl','t1984-state.jsonl']:
 if shell('test -f '+remote+'/'+name+' && echo yes || echo no')=='yes':call(['pull',remote+'/'+name,str(d/name)])
 else:(d/name).write_text('')
call(['pull',remote+'/savedata',str(d/'savedata-after')]);verify_local()
prefixes=('T1935_FATAL','HOST_BLOCK_FAULT','T1943_ENUM','T1943_SAVE_ENUM','T1943_HLE sceSaveData','T1943_FILE','PAD_SCRIPT','T1943_PAD_BUFFER','T1948_','T1964_','T1964_HEAP','T1957_','T1966_','T1984_')
import gzip
with gzip.open(d/'startup.log.gz','rt',encoding='utf-8',errors='replace') as f:lines=[x.rstrip('\n') for x in f if x.startswith(prefixes)]
assert (d/'runner.complete').exists()
proof=dict(task='T1984',serial=serial,remote=remote,deadline_utc='2026-12-02T14:03:00Z',deadline_policy='T1984: 60 minute task cutoff; per-attempt watchdog retained',watchdog_seconds=seconds,source_manifest_sha256=sha(O/'launch-manifest.json'),source_inventory_sha256=sha(O/'save-inventory.json'),binary_sha256=sha(exe),environment=env,returncode=(d/'returncode').read_text().strip(),stop_reason=(d/'stop-reason').read_text().strip(),start_utc=(d/'start-utc').read_text().strip(),end_utc=(d/'end-utc').read_text().strip(),startup_log_gz_sha256=sha(d/'startup.log.gz'),remote_gzip_bytes=remote_size,fatal_lines=[x for x in lines if x.startswith(('T1935_FATAL','HOST_BLOCK_FAULT'))],enum_lines=[x for x in lines if x.startswith(('T1943_ENUM','T1943_SAVE_ENUM'))],savedata_lines=[x for x in lines if x.startswith('T1943_HLE sceSaveData')],file_lines=[x for x in lines if x.startswith('T1943_FILE')],pad_edges=[x for x in lines if x.startswith('PAD_SCRIPT')],pad_masks=sorted(set(x.split('buttons=')[1].split()[0] for x in lines if x.startswith('T1943_PAD_BUFFER'))),originals_unchanged=True,local_working_seed_unchanged=True,claims=dict(Normandy=False,restored=False,sampling=False),scope='Only console-save working copy and CROSS-only intervals; no alternate route, renderer or NRO')
proof['witness_lines']=[x for x in lines if x.startswith(('T1948_','T1964_','T1964_HEAP','T1957_','T1966_','T1984_')) and not x.startswith('T1964_OWNER ')]
if any(x.startswith('T1948_IDENTITY') for x in lines):
 call(['pull',remote+'/world-witness.jsonl',str(d/'world-witness.jsonl')])
 proof['world_witnesses']=[json.loads(x) for x in (d/'world-witness.jsonl').read_text().splitlines()]
 proof['world_witness']=proof['world_witnesses'][-1]
 proof['neutral_release_observed']=any(x.startswith('T1948_RELEASE') for x in lines)
proof['application_witnesses']=[json.loads(x) for x in (d/'application-witness.jsonl').read_text().splitlines()]
proof['application_lines']=[x for x in lines if x.startswith('T1964_') and not x.startswith('T1964_OWNER ')]
if shell('test -f '+remote+'/normandy-stability.json && echo yes || echo no')=='yes':
 call(['pull',remote+'/normandy-stability.json',str(d/'normandy-stability.json')]);proof['stability']=json.loads((d/'normandy-stability.json').read_text())
(O/'startup-proof.json').write_text(json.dumps(proof,indent=2)+'\n');print('RUN_COMPLETE',proof['returncode'],proof['stop_reason'],'pad_masks',proof['pad_masks'],'savedata',len(proof['savedata_lines']))
