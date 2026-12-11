import json,hashlib,importlib.util,copy
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3334')
def module(task):
 s=importlib.util.spec_from_file_location(task,W/'scripts'/task/'read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
native=module('t3318');joint=module('t3299');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
results=[]
for label,pattern in [('controlled','complete-*')]:
 d=max((p for p in (O/'producer').glob(pattern)if (p/'joint-main.jsonl').exists()),key=lambda p:p.stat().st_mtime);j=d/'joint-main.jsonl';cp=next(d.glob('*.segments.json'));data=native.load(joint_trace=j,segments_trace=cp);expected=data['identity'];raw=[json.loads(l)for l in j.read_text().splitlines()];identity=raw[0]
 frame=[json.loads(l)for l in (d/'frame-cpu-waits.jsonl').read_text().splitlines()if json.loads(l)['kind']=='cut'];cuts=[r for r in raw if r['kind']=='cut'];assert len(frame)==len(cuts)==4
 for a,b in zip(frame,cuts):
  p=next(x for x in a['threads']if x['slot']==-1);assert (p['handle'],p['ticks'],p['frequency'],p['wall_end'])==(b['handle'],b['ticks'],b['frequency'],b['wall_ns']);assert p['wall_begin']<=b['wall_ns']<=p['wall_end']
 # External session/image witnesses are deliberately incomplete. They
 # cannot turn clock coverage into whole-diagnostic coverage.
 header=bytearray(96);header[16:20]=b'NRO0';header[64:80]=bytes.fromhex(identity['build']);h=d/'identity-header.bin';h.write_bytes(header)
 (d/'session.log').write_text('RUN_BEGIN build='+identity['build']+' run='+identity['run']+'\n');(d/'overlay.log').write_text('OVERLAY MARK tramo='+str(identity['marker']['tramo'])+' ts='+str(identity['marker']['timestamp_ns'])+'\n')
 spec=dict(nro=str(h),nro_sha256=sha(h),build=identity['build'],run=identity['run'],marker=identity['marker'],capture=identity['capture'],generation=identity['generation'],phase=expected['phase'],epoch=expected['epoch'],session_log=str(d/'session.log'),overlay_log=str(d/'overlay.log'),joint_trace=str(j),frame_trace=str(d/'frame-cpu-waits.jsonl'),segments_trace=str(cp),cp_binding_role=2,tickets_trace=str(next(d.glob('*.tickets.json'))))
 r=joint.read(spec);assert r['tail']['valid'],r['issues'];q=r['interval_concurrency'];assert q['eligible']==(label=='controlled'),q['issues'];assert not r['complete'];assert 'thread_wait_report'in r,r['issues']
 if label=='natural':assert any('CPU regression or exceeds possible wall'in x for x in q['issues']),q['issues']
 if label=='controlled':
  for frame in r['thread_wait_report']['frames']:
   point=next(x for x in q['intervals']if x['id']=='main-'+str(frame['begin_cut']));assert point['cpu_ns']==frame['main_cpu_ns'];assert frame['wait_nonexecuting_ns']['ticket']>0
 for original,interval in zip(data['intervals'],q['intervals']):
  if interval['valid']:assert interval['cpu_ticks']==original['end']['cpu_ticks']-original['begin']['cpu_ticks']
 (O/(label+'-spec.json')).write_text(json.dumps(spec,indent=2));(O/(label+'-result.json')).write_text(json.dumps(r,indent=2));(O/(label+'-trace.json')).write_text(json.dumps(data,indent=2));results.append(dict(case=label,clock_coverage=r['clock_coverage'],complete=r['complete'],clock_issues=q['issues'],issues=r['issues']))
 # Identity and unchanged raw values must survive producer -> native files -> joint reader.
 assert q['identity']==expected and not q['cpu_prorated'];assert q['sources']['segments_trace']['sha256']==sha(cp)
positive_spec=spec
positive_dir=d
(O/'joint-tests.json').write_text(json.dumps(dict(status='PASS',cases=results,scope='Real main/CP/frame-ledger writers; real OS natural case plus controlled OS case. External session header/logs are fixtures; renderer/image/scene coverage stays incomplete.'),indent=2));print('PASS joint reader: original ledger endpoints match, controlled clock and original tail accepted')

original_rows=[json.loads(l)for l in Path(positive_spec['joint_trace']).read_text().splitlines()];negatives=[]
for case in ['missing-DONE','missing-RV_FRAME','duplicate-sequence','reorder','loss','open','missing-footer','ticket-mismatch']:
 d=O/('negative-'+case);d.mkdir(exist_ok=True);rows=copy.deepcopy(original_rows);ticket=json.loads(Path(positive_spec['tickets_trace']).read_text());events=[r for r in rows if r['kind']=='capture_event']
 if case=='missing-DONE':rows.remove(next(r for r in rows if r.get('event')=='DONE'))
 elif case=='missing-RV_FRAME':rows.remove(next(r for r in rows if r.get('event')=='RV_FRAME'and r['cut']==3))
 elif case=='duplicate-sequence':events[1]['sequence']=events[0]['sequence']
 elif case=='reorder':a,b=rows.index(events[0]),rows.index(events[1]);rows[a],rows[b]=rows[b],rows[a]
 elif case=='loss':next(r for r in rows if r['kind']=='event_close')['loss']=1
 elif case=='open':next(r for r in rows if r['kind']=='event_close')['closed']=False
 elif case=='missing-footer':rows=[r for r in rows if r['kind']!='event_close']
 else:ticket['tickets'][0]['ticket']=999
 jp=d/'joint-main.jsonl';jp.write_text(''.join(json.dumps(r)+'\n'for r in rows));tp=d/'tickets.json';tp.write_text(json.dumps(ticket));bad=dict(positive_spec,joint_trace=str(jp),tickets_trace=str(tp));r=joint.read(bad);assert not r.get('tail',{}).get('valid')and not r['core_complete'],(case,r)
 (d/'result.json').write_text(json.dumps(r,indent=2));negatives.append(dict(case=case,issues=r['issues']))
(O/'event-tests.json').write_text(json.dumps(dict(status='PASS',positive_sources=json.loads((O/'controlled-result.json').read_text())['sources'],source_joint=positive_spec['joint_trace'],source_tickets=positive_spec['tickets_trace'],negative_cases=negatives,scope='Real runtime event publication and writer; bank supplies callback dispatch, OS queries, scene and presentation inputs. No generated or reconstructed event records; overall diagnostic remains incomplete.'),indent=2));print('PASS original events and eight event-loss/identity/ordering rejections')
