#!/usr/bin/env python3
"""Seal T905 raw coverage evidence; no QEMU, compiler, or PC attribution."""
from pathlib import Path
import fcntl,hashlib,json,struct,subprocess,shutil
root=Path(__file__).resolve().parents[2];out=root/'out/t905'
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
receipt=json.loads((out/'receipt.json').read_text());assert receipt['runs']
artifacts=[]
assert sha(Path(receipt['original_10ms_binary']))==receipt['original_10ms_sha256']
for period in sorted({x['period_ms'] for x in receipt['runs']} - {10}):
 build=out/f'build-{period}';ident=json.loads((build/'identity.json').read_text())
 assert sha(Path(ident['binary']))==ident['sha256'] and ident['period_ns']==period*1_000_000
 commands=json.loads((build/'commands.json').read_text())
 assert '-DSAMPLE_PERIOD_NS='+str(period*1_000_000)+'L' in commands[0]
 for name in ['identity.json','profile.elf','commands.json','main.c','link.map']:
  p=build/name;artifacts.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
for row in receipt['runs']:
 case=out/f'{row["period_ms"]}ms-{row["window"]}'
 meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()]
 assert [x['event'] for x in meta]==['created','boundary_ack','armed','boundary_ack','disarmed']
 assert [x['flip'] for x in [meta[1],meta[3]]]==[30,330]
 assert all(x['ack_tid']==row['main_tid'] and x['ack_slot']==-1 and x['ack_wall_ns']>=x['request_wall_ns'] for x in [meta[1],meta[3]])
 assert row['no_gdb'] and '-g' not in json.loads((case/'command.json').read_text())
 records=list(struct.iter_unpack('<QQqQQQQQ',(case/'raw.bin').read_bytes()))
 m=meta[-1];count=sum(m[k] for k in ['delivered','overruns','drained','drained_overruns'])
 assert m['cpu_end_ns']-meta[2]['cpu_ns']==m['cpu_delta_ns']>=10_000_000_000
 assert m['period_ns']==row['period_ms']*1_000_000
 expected=m['cpu_delta_ns']/m['period_ns'];known=count-len(records)
 assert len(records)==m['delivered'] and m['tid']==row['main_tid']
 assert all(x[0]==i+1 and x[1]==m['tid'] and x[2]==-1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(records))
 assert not any(m[k] for k in ['write_errors','write_errno','foreign_signals','counter_overflow'])
 assert abs(count-expected)/expected==row['count_relative_error']
 conservative=max(known,max(0,int(expected)-len(records)))/max(count,int(expected))
 assert conservative==row['conservative_loss_fraction']
 assert row['count_gate']==(abs(count-expected)/expected<=.05)
 assert row['coverage_gate']==(conservative<=.01)
 if row['wall_seconds'] is None:
  history=json.loads((out/'initial-text-only-verifier-rejection.json').read_text())['space_checks']
  stages={x['stage']:x['wall_ns'] for x in history}
  before=stages[f'before_capture_{row["period_ms"]}_{row["window"]}'];after=stages[f'after_capture_{row["period_ms"]}_{row["window"]}']
  row['wall_seconds_storage_bracket']=(after-before)/1e9
  row['wall_time_limit']='Storage bracket includes readelf/setup; not a performance measurement'
 for name in ['command.json','qemu.log','timer.jsonl','raw.bin','maps.txt','flips.json','result.json','acquisition.json']:
  p=case/name
  if p.exists():artifacts.append(dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
# Observe rather than infer T899 availability. Snapshot the latest producer receipt.
candidates=sorted(Path('/home/icasula/e2-t897-equivalence/out/t899').glob('integration-*/integration.json'))
if candidates:
 p=candidates[-1];text=p.read_text();data=json.loads(text)
 snapshot=out/'t899-observation.json';snapshot.write_text(text)
 valid=data.get('equivalence_valid') is True
 receipt['t899_observation']=dict(source=str(p),snapshot=str(snapshot),sha256=sha(snapshot),equivalence_valid=valid,status=data.get('status'))
 # Even a positive receipt would still require the paired overhead measurement.
 receipt['gates']['game_overhead']='PENDING_PAIRED_MEASUREMENT' if valid else 'PENDING_T899_EQUIVALENT_WORK'
receipt['artifacts']=artifacts
receipt['source_commit']=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
receipt['c_free_bytes_at_seal']=shutil.disk_usage('/mnt/c').free
receipt['coverage_note']='Count includes coalesced expirations; no PC/time is imputed to missing records'
(out/'delivery-t905.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(dict(gates=receipt['gates'],selected_period_ms=receipt.get('selected_period_ms'),runs=[dict(period_ms=x['period_ms'],window=x['window'],loss=x['conservative_loss_fraction']) for x in receipt['runs']],receipt=str(out/'delivery-t905.json'))))
