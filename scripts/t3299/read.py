"""Join original diagnostic records. Missing measurements stay unknown.
CLI: read.py SPEC.json RESULT.json. Paths in SPEC are original producer files.
"""
import importlib.util,json,hashlib,sys
from pathlib import Path
BASE=Path(__file__).parents[1]
def module(task):
 s=importlib.util.spec_from_file_location('joint_'+task,BASE/task/'read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
identity_reader=module('t3168');frame_reader=module('t3191');tail_reader=module('t3195');image_reader=module('t3279')
def rows(p):return [json.loads(l) for l in Path(p).read_text().splitlines()]
def require(ok,msg):
 if not ok:raise ValueError(msg)
def read(spec):
 result=dict(schema='T3299-v1',complete=False,issues=[],frames=[],units=dict(wall='ns',cpu='ns from absolute kernel ticks/frequency',presentation='successful host presentation with image; not guest frame/FPS'),overlap_ns=None,sources={})
 def source(name):
  p=Path(spec[name]);result['sources'][name]=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest());return p
 try:
  joint=identity_reader.read(spec);result['joint']=joint
  identity=joint['identity'];result['identity']=identity
  for key in ('nro','session_log','overlay_log'):source(key)
  raw=rows(source('frame_trace'));sessions=[r for r in raw if r['kind']=='session'];require(len(sessions)==1,'missing/duplicate frame session')
  require(all(sessions[0][k]==identity[k] for k in ('build','run','capture')),'frame session mismatch')
  require(raw[-1]['kind']=='closed' and raw[-1]['capture']==identity['capture'],'missing/mixed frame close')
  cuts=[r for r in raw if r['kind']=='cut'];jcuts=[r for r in rows(source('joint_trace')) if r['kind']=='cut']
  require([r['cut'] for r in cuts]==[r['cut'] for r in jcuts],'frame/joint cut sequence mismatch')
  require(all(r['capture']==identity['capture'] for r in raw if 'capture' in r),'foreign frame capture')
  for a,b in zip(cuts,jcuts):
   main=[t for t in a['threads'] if t['slot']==-1];require(len(main)==1,'main endpoint absent/duplicate');t=main[0]
   require((t['handle'],t['ticks'],t['frequency'])==(b['handle'],b['ticks'],b['frequency']),'joint/frame main endpoint mismatch')
   require(t['wall_begin']<=b['wall_ns']<=t['wall_end'],'joint/frame wall endpoint outside query bounds')
  frame=frame_reader.read(source('frame_trace'));result['thread_wait_report']=frame
  events=module('t3334').extract(source('joint_trace'),source('tickets_trace'))if 'tickets_trace'in spec else json.loads(source('event_trace').read_text());require(events['identity']==identity,'event identity mismatch');result['tail']=tail_reader.tail(events)
  require([e['cut'] for e in events['events'] if e['kind']=='RV_FRAME']==[c['cut'] for c in cuts],'event/cpu cuts mismatch')
  require([r['cut'] for r in cuts]==[0,1,2,3],'three intervals require real C0..C3')
  footer=rows(spec['joint_trace'])[-1];require(footer.get('post_done_cut') is True and footer.get('required_cuts')==4,'joint final-cut contract not attested')
  if 'renderer_evidence'in spec:
   _p=BASE/'t3336/contracts.py';_s=importlib.util.spec_from_file_location('renderer_contract',_p);_m=importlib.util.module_from_spec(_s);_s.loader.exec_module(_m);_m.integrate(spec,result,module,require)
  for f in frame['frames']:
   q=dict(begin_cut=f['begin_cut'],end_cut=f['end_cut'],complete=f['complete'],main_cpu_ns=f['main_cpu_ns'],wall_ns=f.get('wall_ns'),waits=f['wait_nonexecuting_ns'],unattributed_ns=f['unattributed_nonexecuting_ns'],threads=f.get('thread_cpu'),cp_cpu_ns=None,presentation=None,issues=list(f['issues']))
   cpkeys={(p['tid'],p['generation']) for c in cuts if c['cut'] in (q['begin_cut'],q['end_cut']) for p in c['threads'] if p.get('binding_role')==spec['cp_binding_role']}
   require(len(cpkeys)==1,'CP binding absent/ambiguous')
   cp=[t for t in f['thread_cpu'] if tuple(t['identity'][:2]) in cpkeys];require(len(cp)==1 and cp[0]['valid'] and cp[0]['whole_frame'],'CP whole-cut endpoints unavailable')
   q['cp_cpu_ns']=cp[0]['cpu_ns']
   explicit=result.get('presentation_cut_coverage',False)
   candidates=result['renderer_report']['presentation_intervals']if explicit else joint['intervals']
   ps=[p for p in candidates if str(p['start_cut'])==str(q['begin_cut']) and str(p['end_cut'])==str(q['end_cut'])]
   require(len(ps)==1,'ambiguous or missing presentation/cut association');q['presentation']=ps[0]
   if not explicit:require(q['main_cpu_ns']==ps[0]['main_cpu_ns'] and q['wall_ns']==ps[0]['wall_ns'],'reader main deltas disagree')
   result['frames'].append(q)
  result['core_complete']=frame['complete'] and len(result['frames'])==3 and (result.get('presentation_cut_coverage',False)or not joint['ambiguous_edges'])
 except (ValueError,KeyError,TypeError,OSError,AssertionError) as e:
  result['core_complete']=False;result['issues'].append(str(e))
 # Existing image interval reader keeps its independent interval and unit.
 try:
  if 'image_adapter'in spec:
   _p=BASE/'t3339/images.py';_s=importlib.util.spec_from_file_location('strict_images',_p);_m=importlib.util.module_from_spec(_s);_s.loader.exec_module(_m);a=_m.read(spec);result['image_adapter']=a;require(a['accepted'],'T3338 adapter: '+str(a['issues']));spec=dict(spec,**a['spec_patch'])
  result['image_intervals']=image_reader.analyze(spec['image_run']);result['image_interval_complete']=result['image_intervals'].get('eligible',False)
  require(result['image_intervals'].get('identity')==[spec['build'],spec['run']],'image interval identity mismatch')
 except (ValueError,KeyError,TypeError,OSError) as e:result['image_interval_complete']=False;result['issues'].append('images: '+str(e))
 # T3332/T3333 validate native endpoint-bound originals without scene claims.
 import importlib.util as _iu
 if 'renderer_report'not in result:
  _p=BASE/'t3336/contracts.py';_s=_iu.spec_from_file_location('renderer_contract',_p);_m=_iu.module_from_spec(_s);_s.loader.exec_module(_m);_m.integrate(spec,result,module,require)
 _p=BASE/'t3299/control.py';_s=_iu.spec_from_file_location('capture_control',_p);_m=_iu.module_from_spec(_s);_s.loader.exec_module(_m)
 try:result['acquisition_control']=_m.read(spec)
 except (ValueError,KeyError,TypeError,OSError) as e:result['acquisition_control']=dict(status='record_incomplete',eligible=False,reasons=[str(e)])
 if not result['acquisition_control']['eligible']:result['issues'].append('acquisition control: '+result['acquisition_control']['status']+' '+str(result['acquisition_control']['reasons']))
 result['clock_coverage']=False
 try:
  clock=module('t3310');expected=dict(build=spec['build'],run=spec['run'],marker=spec['marker'],phase=spec['phase'],epoch=spec['epoch'],generation=spec['generation'])
  if 'segments_trace' in spec:
   result['interval_concurrency']=module('t3318').read(source('joint_trace'),source('segments_trace'),expected)
  else:result['interval_concurrency']=clock.read(source('common_clock_trace'),expected)
  result['clock_coverage']=result['interval_concurrency']['eligible']
  if result['clock_coverage']:
   for f in result['frames']:
    intervals=[q for q in result['interval_concurrency']['intervals'] if q.get('role')=='main' and q.get('begin_cut')==f['begin_cut'] and q.get('end_cut')==f['end_cut']]
    require(len(intervals)==1 and intervals[0]['cpu_ns']==f['main_cpu_ns'],'common clock main interval does not match native cut CPU')
  if not result['clock_coverage']:result['issues'].append('common clock concurrency incomplete')
 except (ValueError,KeyError,TypeError,OSError)as e:result['clock_coverage']=False;result['issues'].append('common clock: '+str(e))
 result['complete']=result['acquisition_control']['eligible'] and result['clock_coverage'] and result['core_complete'] and result['image_interval_complete'] and result['presentation_cut_coverage'] and result['scene_coverage'] and not result['issues']
 result['limits']=['CP and main CPU may overlap; overlap duration is unknown from endpoint totals.','Registry coverage only; unregistered threads not accredited.','CP opcode timing is distinct from CP thread CPU; no division by admitted or waited tickets.','Images/blanks/failed remain independent from RV_FRAME until original per-cut producer mapping validates.']
 return result
if __name__=='__main__':
 spec=json.loads(Path(sys.argv[1]).read_text());r=read(spec);Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('core_complete',r['core_complete'],'complete',r['complete'])







