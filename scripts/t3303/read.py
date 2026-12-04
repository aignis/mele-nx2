"""T3303 proposed producer contract for T3300 OFF -> joint sequence.
Input is a producer-emitted sequence ledger, not a reconstructed sidecar.
CLI: read.py SPEC.json RESULT.json. See contract.json for pending interfaces.
"""
import hashlib,json,importlib.util,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('joint3299',Path(__file__).parents[1]/'t3299/read.py');joint=importlib.util.module_from_spec(s);s.loader.exec_module(joint)
def require(ok,message):
 if not ok:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(spec):
 out=dict(schema='T3303-v1',sequence_valid=False,complete=False,issues=[],phases=[],overlap_ns=None,controls='Separate binary runs; never aliases of a phase in this candidate.',pending_interfaces=['E1 scene/settings witness','E3 image/per-cut presentation witness'],sources={})
 try:
  ledger=Path(spec['ledger']);out['sources']['ledger']=dict(path=str(ledger),sha256=sha(ledger));records=[json.loads(l)for l in ledger.read_text().splitlines()]
  require([r['sequence']for r in records]==list(range(len(records))),'ledger sequence gap/duplicate/reorder')
  require(records[0]['kind']=='begin' and records[-1]['kind']=='global_close','missing sequence begin/global close')
  require(sum(r['kind']=='begin'for r in records)==sum(r['kind']=='global_close'for r in records)==1,'duplicate global begin/close')
  root=records[0]['identity'];require(set(root)=={'build','run','marker'},'invalid root identity fields');require(root['marker']['tramo']>0 and root['marker']['timestamp_ns']>0,'invalid root mark')
  nro=Path(spec['nro']);require(sha(nro)==spec['nro_sha256'],'candidate SHA mismatch')
  with nro.open('rb') as f:h=f.read(96)
  require(h[16:20]==b'NRO0' and h[64:80].hex()==root['build'],'NRO identity mismatch')
  require(all(r['root']==root for r in records[1:]),'mixed root mark/build/run')
  require(sum(r['kind']=='mark'for r in records)==1,'one root mark required')
  require(next(r for r in records if r['kind']=='mark')['timestamp_ns']==root['marker']['timestamp_ns'],'root mark timestamp mismatch')
  active=None;closed=[];epochs=set();generations=set();last_time=None;paths=set();exit_seen=False
  for r in records[1:]:
   t=r['time_ns'];require(isinstance(t,int)and t>=0 and(last_time is None or t>=last_time),'nonmonotonic sequence time');last_time=t
   kind=r['kind']
   if kind=='phase_begin':
    require(active is None and not exit_seen,'phase begins before previous drain/after exit');expected=['OFF','joint'][len(closed)] if len(closed)<2 else None;require(r['phase']==expected,'expected OFF then joint only')
    require(r['epoch']>0 and r['epoch']not in epochs and r['generation']>0 and r['generation']not in generations,'reused/invalid phase epoch or generation')
    epochs.add(r['epoch']);generations.add(r['generation']);active=dict(phase=r['phase'],epoch=r['epoch'],generation=r['generation'],begin_ns=t,close_ns=None,intervals=[],artifacts={},context=None,drained=False)
   elif kind in ('context','cpu_interval','artifact','drain','phase_close'):
    require(active is not None,'phase record outside active phase');require(all(r[k]==active[k]for k in ('phase','epoch','generation')),'foreign phase/epoch/generation')
    require(not active['drained'] or kind=='phase_close','record after phase drain')
    if kind=='context':
     require(active['context'] is None,'duplicate phase context');require(r['settings_requested'] and r['settings_applied']==r['settings_requested'],'settings absent or not applied');require(set(r['clocks_mhz'])=={'cpu','gpu','emc'}and all(type(v)is int and v>0 for v in r['clocks_mhz'].values()),'missing actual per-phase clocks');active['context']=r
    elif kind=='cpu_interval':
     require(active['context'] is not None,'CPU interval before context');a,b=r['begin'],r['end']
     require(all(all(p[k]==active[k]for k in ('phase','epoch','generation')) for p in (a,b)),'CPU interval crosses phase transition')
     require(active['begin_ns']<=a['wall_ns']<b['wall_ns']<=t,'CPU endpoints outside phase/time');require(r['clocks_mhz']==active['context']['clocks_mhz'],'clock drift within phase')
     require(a['frequency']>0 and a['frequency']==b['frequency'] and a['handle']>0 and a['handle']==b['handle'] and a['rc']==b['rc']==0,'CPU endpoint identity/frequency/query failure')
     require(b['ticks']>=a['ticks'],'CPU counter regression');cpu=(b['ticks']-a['ticks'])*1000000000//a['frequency'];require(cpu<=b['wall_ns']-a['wall_ns'],'CPU exceeds wall')
     if active['intervals']:require(a['wall_ns']>=active['intervals'][-1]['end_ns'],'duplicate/overlapping CPU interval')
     active['intervals'].append(dict(begin_ns=a['wall_ns'],end_ns=b['wall_ns'],cpu_ns=cpu,wall_ns=b['wall_ns']-a['wall_ns'],unit='ns; main thread interval, not per ticket'))
    elif kind=='artifact':
     p=Path(r['path']).resolve();require(str(p)not in paths,'artifact reused across phases');require(r['name']not in active['artifacts'],'duplicate artifact name');require(p.is_file()and sha(p)==r['sha256'],'artifact missing/hash mismatch');paths.add(str(p));active['artifacts'][r['name']]=dict(path=str(p),sha256=r['sha256'])
    elif kind=='drain':
     require(r['pending']==r['open_streams']==r['loss']==r['io_errors']==0,'phase not drained or lost/error');require(active['context']is not None and active['intervals'],'missing phase context or CPU interval');active['drained']=True
    elif kind=='phase_close':
     require(active['drained'],'phase close before drain');require(r['status']=='closed','incomplete phase close');active['close_ns']=t;closed.append(active);out['phases'].append(active);active=None
   elif kind=='exit':
    require(active is None and len(closed)==2 and all(p['drained']for p in closed),'exit without both phase drains');require(not exit_seen,'duplicate exit');exit_seen=True
   elif kind=='global_close':
    require(active is None and len(closed)==2 and exit_seen,'global close before phase close/drain/exit');require(r['status']=='closed' and r['pending']==r['open_streams']==r['io_errors']==0,'global close incomplete')
   elif kind=='mark':require(active is None and not closed,'late root mark')
   else:raise ValueError('unknown ledger record '+kind)
  require(len(closed)==2 and records[-1]['kind']=='global_close','missing completed phases')
  require(closed[0]['context']['settings_applied']==closed[1]['context']['settings_applied'] and closed[0]['context']['clocks_mhz']==closed[1]['context']['clocks_mhz'],'phase settings/clocks differ')
  out['sequence_valid']=True;out['identity']=root
  # Native originals retain T3299 readers; hashes must be registered by joint phase.
  if 'joint_spec' in spec:
   js=spec['joint_spec'];require(js['nro_sha256']==spec['nro_sha256'] and js['nro']==spec['nro'],'joint candidate mismatch');require(js['generation']==closed[1]['generation'] and js['marker']==root['marker'] and js['run']==root['run'],'joint generation/root mismatch')
   for name in ('frame_trace','joint_trace','event_trace','session_log','overlay_log'):
    require(name in closed[1]['artifacts'],'missing joint phase artifact '+name);require(Path(js[name]).resolve()==Path(closed[1]['artifacts'][name]['path']),'joint file from another phase')
   out['joint_report']=joint.read(js)
  else:out['issues'].append('missing joint native originals/spec')
  if 'off_image_run' in spec:
   telemetry=Path(spec['off_image_run'])/'t8-telemetry.log';a=closed[0]['artifacts'].get('telemetry');require(a is not None and Path(a['path'])==telemetry.resolve(),'OFF telemetry from another phase');out['off_image_report']=joint.image_reader.analyze(spec['off_image_run']);require(out['off_image_report'].get('identity')==[root['build'],root['run']],'OFF image identity mismatch')
  else:out['issues'].append('missing OFF image originals')
 except (ValueError,KeyError,TypeError,OSError,IndexError) as e:
  out['sequence_valid']=False;out['issues'].append(str(e))
  # Per-phase originals must carry their own accredited clock and phase identity.
 out['clock_coverage']=False;out['common_clock_reports']={}
 try:
  for phase in out['phases']:
   if phase['phase']=='joint' and 'segments_trace' in phase['artifacts']:
    expected=dict(out['identity'],phase=phase['phase'],epoch=phase['epoch'],generation=phase['generation'])
    out['common_clock_reports']['joint']=joint.module('t3318').read(phase['artifacts']['joint_trace']['path'],phase['artifacts']['segments_trace']['path'],expected);continue
   path=spec['common_clock_traces'][phase['phase']];artifact=phase['artifacts']['common_clock_trace']
   require(Path(path).resolve()==Path(artifact['path']),'clock file from another phase')
   expected=dict(out['identity'],phase=phase['phase'],epoch=phase['epoch'],generation=phase['generation'])
   out['common_clock_reports'][phase['phase']]=joint.module('t3310').read(path,expected)
  out['clock_coverage']=len(out['common_clock_reports'])==2 and all(r['eligible']for r in out['common_clock_reports'].values())
  if not out['clock_coverage']:out['issues'].append('per-phase clock concurrency incomplete')
 except (KeyError,ValueError,TypeError,OSError)as e:out['issues'].append('common clock: '+str(e))
 # Unknown external contracts cannot accidentally turn into complete coverage.
 out['issues'].extend('pending '+p for p in out['pending_interfaces']);return out
if __name__=='__main__':
 r=read(json.loads(Path(sys.argv[1]).read_text()));Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('sequence_valid',r['sequence_valid'],'complete',r['complete'])

