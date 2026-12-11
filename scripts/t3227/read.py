import json,importlib.util
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3227')
s=(W/'scripts/t3225/read.py').read_text().replace('out/t3225','out/t3227');exec(compile(s,'joined-session-read','exec'))
reports=[]
for row in json.loads((O/'test.json').read_text())['results']:
 mode=row['mode'];run=Path(row['run']);trace=next(run.rglob('frame-cpu-waits.jsonl'));raw=[json.loads(l)for l in trace.read_text().splitlines()];life=[r for r in raw if r['kind']=='lifetime'];cuts=[r for r in raw if r['kind']=='cut'];assert [c['cut']for c in cuts]==list(range(len(cuts)))
 assert len(life)==6 and [r['exit']for r in life]==[0,1,2,0,1,2] and {r['generation']for r in life}=={1,2} and {r['tid']for r in life}=={42}
 report=json.loads((O/('reader-'+mode)/'result.json').read_text())['results']['whole_frames'];workers=[]
 for f in report['frames']:
  ts=f.get('thread_cpu',[]);assert len({tuple(t['identity'][:2])for t in ts})==len(ts)
  assert len([t for t in ts if t['identity'][2]==-1])<=1
  for t in ts:
   if t['identity'][0]==42:assert t['cpu_ns']>0 and t['valid'] and not t['whole_frame'];workers.append(t)
 if mode!='missing-C3':assert len(workers)==2 and len({t['identity'][1]for t in workers})==2
 reports.append(dict(mode=mode,workers=workers,frames=report['frames'],trace=str(trace),CP_alias='CP coroutine executes on main; no second CPU entry',observed='worker CLOCK_THREAD_CPUTIME_ID and monotonic lifecycle bounds, real std::thread computation and join',injected='main CPU ticks, SDK handles/tid42 and frequency, slot/role provider; main wall observed CLOCK_MONOTONIC',registry_source='7cb1c622:t3192_registry.h',all_game_threads_accredited=False))
(O/'worker-result.json').write_text(json.dumps(dict(status='PASS',cases=reports,scope='Actual registry/collector/session writers with native worker under AArch64 QEMU; main/CP alias not split or summed twice. No Horizon/NRO performance evidence.'),indent=2));print('PASS observed worker lifetime CPU; tid42 generations1/2 independent; CP alias counted once')
