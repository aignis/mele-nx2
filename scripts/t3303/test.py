"""Synthetic sequence contract tests. No T3300 producer execution claim."""
import json,copy,importlib.util,hashlib
from pathlib import Path
O=Path('/mnt/v/masseffect/me1-sw2/out/t3303');O.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('read.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
root=dict(build='1'*32,run='a'*32,marker=dict(tramo=1,timestamp_ns=1000));header=bytearray(96);header[16:20]=b'NRO0';header[64:80]=bytes.fromhex(root['build']);nro=O/'synthetic-header.nro';nro.write_bytes(header)
records=[dict(kind='begin',identity=root),dict(kind='mark',root=root,time_ns=1000,timestamp_ns=1000)]
for i,phase in enumerate(['OFF','joint']):
 t=2000+i*10000;identity=dict(phase=phase,epoch=i+1,generation=i+10);base=dict(root=root,**identity)
 def add(kind,time,**kw):records.append(dict(kind=kind,time_ns=time,**base,**kw))
 add('phase_begin',t);add('context',t+1,settings_requested=dict(mode='performance'),settings_applied=dict(mode='performance'),clocks_mhz=dict(cpu=998,gpu=1007,emc=3200))
 a=dict(**identity,wall_ns=t+10,frequency=1000000000,handle=7,rc=0,ticks=100);b=dict(a,wall_ns=t+110,ticks=120)
 add('cpu_interval',t+110,begin=a,end=b,clocks_mhz=dict(cpu=998,gpu=1007,emc=3200))
 p=O/(phase+'-original.log');p.write_text(phase+' fixture only\n');add('artifact',t+111,name='fixture',path=str(p),sha256=m.sha(p))
 add('drain',t+112,pending=0,open_streams=0,loss=0,io_errors=0);add('phase_close',t+113,status='closed')
records.extend([dict(kind='exit',root=root,time_ns=20000),dict(kind='global_close',root=root,time_ns=20001,status='closed',pending=0,open_streams=0,io_errors=0)])
for i,r in enumerate(records):r['sequence']=i
spec=dict(nro=str(nro),nro_sha256=m.sha(nro),ledger=str(O/'ledger.jsonl'))
def run(rs,label):
 p=O/(label+'.jsonl');p.write_text(''.join(json.dumps(r)+'\n'for r in rs));q=dict(spec,ledger=str(p));return m.read(q)
r=run(records,'positive');assert r['sequence_valid']and not r['complete']and r['overlap_ns']is None;assert [p['phase']for p in r['phases']]==['OFF','joint'];(O/'positive-result.json').write_text(json.dumps(r,indent=2));(O/'spec.json').write_text(json.dumps(dict(spec,ledger=str(O/'positive.jsonl')),indent=2))
checks=[]
def reject(label,fn):
 rs=copy.deepcopy(records);fn(rs);q=run(rs,label);assert not q['sequence_valid'],(label,q);checks.append(dict(case=label,issues=q['issues']))
def first(rs,kind,phase=None):return next(r for r in rs if r['kind']==kind and(phase is None or r.get('phase')==phase))
reject('CPU-cross-transition',lambda rs:first(rs,'cpu_interval','joint')['begin'].update(epoch=1,phase='OFF'))
reject('wrong-CPU-generation',lambda rs:first(rs,'cpu_interval')['end'].update(generation=999))
reject('interval-before-phase',lambda rs:first(rs,'cpu_interval')['begin'].update(wall_ns=1999))
reject('artifact-other-phase',lambda rs:first(rs,'artifact','joint').update(epoch=1))
reject('reuse-file',lambda rs:first(rs,'artifact','joint').update(path=first(rs,'artifact','OFF')['path'],sha256=first(rs,'artifact','OFF')['sha256']))
reject('artifact-corruption',lambda rs:first(rs,'artifact').update(sha256='0'*64))
reject('exit-without-drain',lambda rs:first(rs,'drain','joint').update(pending=1))
reject('open-stream',lambda rs:first(rs,'drain').update(open_streams=1))
reject('phase-io-failure',lambda rs:first(rs,'drain').update(io_errors=1))
reject('loss',lambda rs:first(rs,'drain').update(loss=1))
reject('no-phase-drain',lambda rs:first(rs,'drain').update(kind='mark'))
reject('epoch-reuse',lambda rs:first(rs,'phase_begin','joint').update(epoch=1))
reject('generation-reuse',lambda rs:first(rs,'phase_begin','joint').update(generation=10))
reject('missing-clocks',lambda rs:first(rs,'context').pop('clocks_mhz'))
reject('unapplied-settings',lambda rs:first(rs,'context').update(settings_applied={}))
reject('clock-drift',lambda rs:first(rs,'cpu_interval').update(clocks_mhz=dict(cpu=1,gpu=1007,emc=3200)))
reject('phase-clock-change',lambda rs:first(rs,'context','joint')['clocks_mhz'].update(cpu=1))
reject('CPU-missing-endpoint',lambda rs:first(rs,'cpu_interval')['end'].pop('ticks'))
reject('CPU-query-failure',lambda rs:first(rs,'cpu_interval')['end'].update(rc=1))
reject('root-mismatch',lambda rs:first(rs,'context').update(root=dict(root,run='b'*32)))
reject('no-global-close',lambda rs:rs.pop())
reject('duplicate-global-close',lambda rs:rs.append(copy.deepcopy(rs[-1])))
reject('wrong-phase-order',lambda rs:first(rs,'phase_begin').update(phase='joint'))
reject('second-root-mark',lambda rs:first(rs,'context').update(kind='mark'))
(O/'tests.json').write_text(json.dumps(dict(status='PASS',scope='Synthetic proposed contract; no producer/NRO execution. T3299 selected-writer bank remains separate evidence.',positive_sequence_valid=True,full_coverage_complete=False,cases=checks),indent=2));print('PASS sequence contract and',len(checks),'negative cases; scene/image interfaces pending')

