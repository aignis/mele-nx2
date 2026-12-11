"""Feed original real-bank artifacts to T3449 and its existing wire readers.
No success records, NRO identities, cuts or presentation witnesses are generated.
Run inside WSL after bank.py; missing original contracts stay incomplete.
"""
import hashlib,importlib.util,json,sys
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3452');O.mkdir(exist_ok=True)
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
j=mod('joint',W/'scripts/t3299/read.py');control=mod('control',W/'scripts/t3299/control.py')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def attempt(f):
 try:return dict(available=True,result=f())
 except (ValueError,KeyError,TypeError,OSError,AssertionError,StopIteration)as e:return dict(available=False,reason=str(e))
bank=json.loads((O/'producer/tests.json').read_text());results=[]
for case in bank['cases']:
 d=Path(case['log']).parent;raw=(d/'scene-lines.log').read_text();cid=int(case['result']['capture']);gen=int(case['result']['generation'])
 originals={str(p):sha(p)for p in d.iterdir()if p.is_file()}
 spec=dict(build='1'*32,run='2'*32,marker=dict(tramo=1,timestamp_ns=cid),capture=cid,generation=gen,phase='joint',epoch=3,session_log=str(d/'scene-lines.log'),overlay_log=str(d/'hud-progress.log'),joint_trace=str(d/'joint-main.jsonl'),frame_trace=str(d/'frame-cpu-waits.jsonl'),tickets_trace=str(d/'r0v3-1000000000.bin.tickets.json'),segments_trace=str(d/'r0v3-1000000000.bin.segments.json'),cp_binding_role=2,image_run=str(d))
 # The bank does not produce an NRO/session/overlay binding, renderer cut ledger
 # or OFF image telemetry. Do not copy fixture contracts from previous banks.
 sp=O/(case['case']+'-spec.json');sp.write_text(json.dumps(spec,indent=2))
 full=j.read(spec);assert not full['complete'] and not full['acquisition_control']['eligible']
 (O/(case['case']+'-reader.json')).write_text(json.dumps(full,indent=2))
 arm=control.parse(raw,cid,gen);assert arm['eligible']==(case['reason']=='complete'),arm
 frame=attempt(lambda:j.frame_reader.read(spec['frame_trace']))
 events=attempt(lambda:j.module('t3334').extract(spec['joint_trace'],spec['tickets_trace']))
 tail=attempt(lambda:j.tail_reader.tail(events['result']))if events['available']else dict(available=False,reason='original event/ticket stream unavailable')
 clock=attempt(lambda:j.module('t3318').read(spec['joint_trace'],spec['segments_trace'],{k:spec[k]for k in ('build','run','marker','phase','epoch','generation')}))
 if case['reason']=='complete':
  assert frame['available'] and frame['result']['complete'],frame
  assert events['available'] and tail['available'] and tail['result']['valid'],tail
  assert clock['available'] and clock['result']['eligible'],clock
 if case['case']=='missing-C3':
  assert not tail.get('result',{}).get('valid') and not clock.get('result',{}).get('eligible')
  assert 'missing RV_FRAME after third DONE'==tail.get('reason'),tail
 losses={suffix:attempt(lambda suffix=suffix:json.loads(next(d.glob('*.'+suffix+'.json')).read_text())) for suffix in ['profile','cpu','breakdown']}
 if case['reason']=='complete':
  assert losses['profile']['result']['lost_detail_chunks']==0
  assert losses['cpu']['result']['read_failures']==0 and losses['cpu']['result']['dropped_observation_records']==0
  detail=losses['breakdown']['result'];assert detail['complete']and not any(detail[k]for k in ['loss','invalid','overflow','cut'])
 life=json.loads((d/'lifecycle.json').read_text());assert life['auto_exit']and life['result_presented']and life['closed']and life['finalized']==1
 hud=(d/'hud-progress.log').read_text();assert 'phase=1' in hud and 'phase=3'in hud and 'phase=5'in hud
 assert ('Captura incompleta - ERROR'in hud)==(case['reason']!='complete')
 counters=json.loads((d/'counters.json').read_text());assert all(counters[k]==v for k,v in dict(expected=11,started=11,finished=11,opened=0,finalize=1).items())
 image=attempt(lambda:j.module('t3332').image_witness({k:spec[k]for k in ('build','run','marker')},d/'scene.ppm',d/'scene.json'))
 assert image['available'],image
 assert all(sha(Path(p))==h for p,h in originals.items()),'original mutated'
 r=dict(case=case['case'],scope='Real bank originals; NRO identity and physical/renderer evidence remain unbound',full_reader=str(O/(case['case']+'-reader.json')),spec=str(sp),control=arm,frame=frame,events=events,tail=tail,clock=clock,losses=losses,image=image,lifecycle=life,counters=counters,hud_original=str(d/'hud-progress.log'),originals=originals,missing_original_contracts=['NRO and original RUN_BEGIN/RUN_END session binding','original OVERLAY MARK identity log','renderer presentation-cut ledger','OFF image interval telemetry','physical HUD/scene context'])
 results.append(r);print('PASS originals',case['case'],'control='+arm['status'],'strict_complete=False',flush=True)
(O/'reader-tests.json').write_text(json.dumps(dict(status='PASS_INCOMPLETE_EXPLAINED',integral_pass=False,cases=results,reader_commit='06c5fdeecf6a424cc50a4be5256dc7b1371956a8',command='python3 scripts/t3452/read.py',limits=['No fabricated NRO identity or successful renderer/OFF fixture supplied.','Success validates real internal acquisition layers; strict integral reader stays incomplete.','HUD text and auto-exit execute in bank; physical legibility and Horizon remain unobserved.']),indent=2))
