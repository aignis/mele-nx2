import json,importlib.util,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3216';spec=importlib.util.spec_from_file_location('joint',W/'scripts/t3181/joint.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);reports=[];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for row in json.loads((O/'test.json').read_text())['results']:
 mode=row['mode'];run=Path(row['run']);trace=run/'sdmc:/switch/joint-main.jsonl';events=run/'events.jsonl';j=m.read(trace);ev=[json.loads(l)for l in events.read_text().splitlines()];done=next(e['sequence']for e in ev if e['kind']=='DONE3');cuts=[e['sequence']for e in ev if e['kind']=='CUT'];cp=json.loads((run/'sdmc:/switch/capture.bin.tickets.json').read_text());assert cp['completed']==3
 if mode=='missing-C3':assert not j['eligible'] and len(cuts)==3
 else:assert j['eligible'] and len(cuts)==4 and done<cuts[3] and len(j['intervals'])==3
 f=[json.loads(l)for l in (run/'sdmc:/switch/frame-cpu-waits.jsonl').read_text().splitlines()];assert len([r for r in f if r['kind']=='cut'])==len(cuts) and f[-1]['kind']=='closed'
 assert len([r for r in trace.read_text().splitlines() if '"kind":"closed"'in r])==1
 reports.append(dict(mode=mode,joint=j,events=ev,DONE3_sequence=done,C3_sequence=cuts[3]if len(cuts)>3 else None,E1_collector_closed=True,CP_completed=3,files=[dict(path=str(p),sha256=sha(p))for p in [trace,events,run/'sdmc:/switch/frame-cpu-waits.jsonl',run/'bank.log']]))
(O/'bank-result.json').write_text(json.dumps(dict(status='PASS',cases=reports,scope='Actual T3213 capture/allocator, reconciled writer, E1 collector, E3 context and combined E4 exit helper. Mock OS CPU/presentation/scene; no NRO or physical claim.'),indent=2));print('PASS normal/late observed DONE3 before C3; incomplete CP=3 without C3; E1 outputs close once')
