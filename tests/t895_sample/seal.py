#!/usr/bin/env python3
"""Recheck finite T901 evidence, no capture/build. Write ignored receipt."""
from pathlib import Path
import hashlib,json,re,struct,subprocess,shutil,fcntl
root=Path(__file__).resolve().parents[2];out=root/'out/t895_sample'
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
identity=json.loads((out/'identity.json').read_text())
assert sha(Path(identity['binary']))==identity['binary_sha256']
assert sha(Path(__file__).with_name('collector.h'))==identity['collector_sha256']
controls=json.loads((root/'out/t895_controls/result.json').read_text());assert controls['status']=='PASS'
assert controls['collector_sha256']==identity['collector_sha256']
checks=[]
for row in controls['results']:
 if not row['enabled']:continue
 m=row['timer'];case=Path(row['case']);raw=(case/'raw.bin').read_bytes()
 records=list(struct.iter_unpack('<QQqQQQQQ',raw));assert len(records)==m['delivered']
 assert all(x[0]==i+1 and x[1]==m['tid'] and x[2]==-1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(records))
 assert not any(m[k] for k in ['foreign_signals','counter_overflow','write_errors','write_errno'])
 count=sum(m[k] for k in ['delivered','overruns','drained','drained_overruns'])
 if row['mode'] in ('sleep','worker'):assert count==0 and m['cpu_delta_ns']<10_000_000
 else:
  assert m['cpu_delta_ns']>=10_000_000_000
  expected=m['cpu_delta_ns']/m['period_ns'];assert abs(count-expected)/expected<=.05
  if row['mode']=='blocked':assert m['overruns']+m['drained_overruns']>0
checks.append('standalone controls, origin/TID/slot/PC, CPU counts and blocked overruns')
runs=json.loads((out/'runs.json').read_text());assert len(runs)==2
for row in runs:
 case=out/str(row['window']);m=row['timer']
 meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()]
 assert [x['event'] for x in meta]==['created','boundary_ack','armed','boundary_ack','disarmed']
 assert row['reason']=='FLIP330' and not row['errors'] and not row['conflicts'] and row['gdb_rc']==0
 assert meta[1]['flip']==30 and meta[3]['flip']==330
 assert all(x['ack_tid']==row['main_tid'] and x['ack_slot']==-1 and x['ack_wall_ns']>=x['request_wall_ns'] for x in [meta[1],meta[3]])
 assert m['cpu_end_ns']-meta[2]['cpu_ns']==m['cpu_delta_ns']>=10_000_000_000
 count=sum(m[k] for k in ['delivered','overruns','drained','drained_overruns'])
 expected=m['cpu_delta_ns']/m['period_ns'];row['count_relative_error']=abs(count-expected)/expected
 assert row['count_relative_error']<=.05
 assert not any(m[k] for k in ['foreign_signals','counter_overflow','write_errors','write_errno'])
 records=list(struct.iter_unpack('<QQqQQQQQ',(case/'rawsamples.bin').read_bytes()))
 assert len(records)==m['delivered']>0
 assert all(x[0]==i+1 and x[1]==row['main_tid'] and x[2]==-1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(records))
 gdb=(case/'gdb.log').read_text();values={int(k):int(v,16) for k,v in re.findall(r'\$(\d+) = (0x[0-9a-f]+)',gdb)}
 assert values[2]==records[0][3] and values[3]==records[0][7], 'GDB ucontext differs from first record'
 assert f'Thread {row["main_tid"]}.{row["main_tid"]}' in gdb
 assert 'hit Breakpoint 1, host_sample' in gdb
 row['gdb_pc_matches_first_record']=True
 row['expiration_loss_fraction']=(m['overruns']+m['drained_overruns'])/count
checks.append('two complete main-acknowledged windows; GDB ucontext PC/x28 matches first T889 record')
manifest=json.loads(Path(identity['source_manifest']).read_text())
for obj in manifest['objects']:assert sha(Path(obj['path']))==obj['sha256']
checks.append('all original runtime/corpus objects unchanged')
files=[out/'profile.elf',out/'identity.json',out/'link.map',root/'out/t895_controls/result.json']
for window in [1,2]:files += [out/str(window)/n for n in ['timer.jsonl','rawsamples.bin','gdb.log','gdb-command.json','qemu.log','command.json','maps.txt','flips.json','result.json']]
artifacts=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in files]
receipt=dict(task='T901',status='timer_and_capture_checks_pass',reviewed_base='38cbfc97',
 source_commit=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),
 checks=checks,controls_result=str(root/'out/t895_controls/result.json'),runs=runs,artifacts=artifacts,
 game_overhead_gate='PENDING_T899_EQUIVALENT_WORK; synthetic result does not establish game overhead',
 profile_limit='Known coalesced expirations: PC samples are incomplete; no CPU attribution or optimization selected',
 c_free_bytes=shutil.disk_usage('/mnt/c').free)
(out/'delivery-t901.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(status=receipt['status'],checks=len(checks),runs=[dict(window=x['window'],records=x['records'],overruns=x['timer']['overruns'],error=x['count_relative_error']) for x in runs],receipt=str(out/'delivery-t901.json'))))
