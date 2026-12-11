"""Read immutable T3213 original traces through session adapter, no bank rerun."""
import json,importlib.util,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3215';O.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('session',W/'scripts/t3181/run.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
test=R/'out/t3213/test.json';reports=R/'out/t3213/joint-test.json';data=json.loads(test.read_text());assert json.loads(reports.read_text())['status']=='PASS'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
nro=R/'out/t2643/F4-V1-T2592-ME1.nro';ns=sha(nro);results=[]
for mode in ['complete','late-tail','missing-C3']:
 run=Path(next(r['run']for r in data['results']if r['mode']==mode));trace=run/'sdmc:/switch/joint-main.jsonl';segments=run/'sdmc:/switch/capture.bin.segments.json';tickets=run/'sdmc:/switch/capture.bin.tickets.json';raw=[json.loads(l)for l in trace.read_text().splitlines()];footer=raw[-1]
 e=O/(mode+'-evidence.json');e.write_text(json.dumps(dict(nro_sha256=ns,joint_trace=str(trace))))
 r=m.run(nro,ns,O/mode,e);j=r['results']['joint_trace'];assert not r['eligible'] # no final NRO/session claimed
 assert [p['admitted']for p in j['presentations'] if p['admitted']]==[[102],[103],[104]]
 assert [p['waited']for p in j['presentations'] if p['waited']]==[[102],[103],[104]]
 assert not any(i['code']=='DUPLICATE_ADMISSIONS'for i in j['issues'])
 cp=json.loads(segments.read_text());ticket_rows=json.loads(tickets.read_text());assert cp['global']['complete'] and ticket_rows['completed']==3 and all(t['done'] for t in ticket_rows['tickets'])
 if mode=='missing-C3':
  assert not j['eligible'] and j['cut_ids']==[0,1,2] and len(j['intervals'])==2 and any(i['code']=='FRAME_ENDPOINTS' for i in j['issues'])
 else:
  assert j['eligible'] and j['cut_ids']==[0,1,2,3] and len(j['intervals'])==3 and j['post_third_done_cut_verified']
  assert all(i['main_cpu_ticks']==10 and i['main_cpu_ns']==320 for i in j['intervals'])
 results.append(dict(mode=mode,local_rows_eligible=j['eligible'],cuts=j['cut_ids'],intervals=j['intervals'],footer=footer,CP_complete=True,files=[dict(path=str(p),sha256=sha(p))for p in [trace,segments,tickets,run/'bank.log']],post_DONE_scope=j['done_evidence']))
result=dict(status='PASS_ORIGINAL_ROWS',inputs=[dict(path=str(p),sha256=sha(p))for p in [test,reports]],cases=results,ordered_event_stream='NOT_SUPPLIED; order evidenced by producer done3_cut_count and post_done_cut only',final_NRO_verified=False,manifest_revision_check='PENDING_FINAL_E3_MANIFEST')
(O/'result.json').write_text(json.dumps(result,indent=2));print('PASS normal/late C0..C3 and three intervals; incomplete despite CP complete; post-DONE producer footer checked')
