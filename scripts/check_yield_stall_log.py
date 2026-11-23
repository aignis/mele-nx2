"""Additive YIELD records inside the existing STALL stream. No causal/visual PASS."""
import argparse,hashlib,json,re
from pathlib import Path
from check_stall_pair import groups,require
from check_hle_stall_pair import hle_groups
YP_FIELDS=('lifetime token parent depth kind phase target event event_token event_depth hle_token hle_epoch hle_site hle_identity shim_phase yield_token yield_epoch io_origin slot_yields global_yields slot_decisions global_decisions slot_switches global_switches slot_arrivals global_arrivals slot_resumes global_resumes slot_rejected global_rejected slot_shims global_shims slot serial effective_switches').split()
HLE_FIELDS='probe_token probe_epoch lifetime identity site depth route event event_identity event_site event_depth event_route'.split()
FIELDS=['live_generation','fiber_generation','hle_generation']+['yp_'+k for k in YP_FIELDS]+['hle_'+k for k in HLE_FIELDS]
CHUNK=6;PARTS=(len(FIELDS)+CHUNK-1)//CHUNK
META='build run seq schema probe status tick_begin tick_end parts values'.split()
END='build run seq parts values checksum io_ok'.split()
MAX=2**64-1

def checksum(lines):
 h=14695981039346656037
 for line in lines:
  for c in (line+'\n').encode():h=((h^c)*1099511628211)&MAX
 return h

def row(line,kind,fields,build):
 require(len(line)<640,'YIELD line exceeds sink bound')
 require(line.startswith(kind+' '),'indented/incomplete YIELD prefix')
 pairs=[t.split('=',1) for t in line.split()[1:]]
 require(all(len(p)==2 for p in pairs) and [p[0] for p in pairs]==fields,'YIELD schema/order')
 raw=dict(pairs);require(raw.pop('build')==build,'YIELD build')
 values={}
 for k,v in raw.items():
  require(re.fullmatch(r'0|[1-9][0-9]{0,19}',v) is not None,'YIELD unsigned number')
  values[k]=int(v);require(values[k]<=MAX,'YIELD overflow')
 return values

def interpret(v):
 kind=v['yp_kind'];phase=v['yp_shim_phase']
 if kind==3:return 'callback_pm4'
 if kind==7:return 'io_crumb' if v['yp_io_origin']==8 else 'io'
 if kind==4:return {10:'shim_prefix',11:'shim_body',12:'shim_epilogue'}.get(phase,'shim_transition')
 return {0:'outside_observed_frame',1:'yield',2:'pm4',5:'direct_switch',6:'thread_start',8:'crumb'}.get(kind,'unknown_kind')

def validate_payload(meta,v):
 if meta['status']!=1:
  require(all(x==0 for x in v.values()),'unavailable YIELD payload not zero')
  return 'unknown' if meta['status']==0 else 'busy_or_moved'
 require(all(v[k]>0 and v[k]%2==0 for k in FIELDS[:3]),'YIELD generation')
 require(v['yp_lifetime']>0 and v['yp_serial']>0 and v['hle_lifetime']>0,'YIELD lifetime/serial')
 slot=v['yp_slot'];slot=slot if slot<2**63 else slot-2**64
 require(-1<=slot<=47,'YIELD slot')
 require(v['yp_event'] in (1,2,3,5,6,7,9,10,11,12),'YIELD transitional/reset event')
 require(v['yp_kind']<=8 and v['yp_phase']<=13 and v['yp_shim_phase'] in (0,10,11,12),'YIELD phase/kind')
 require(v['hle_probe_token']==v['yp_hle_token'] and v['hle_probe_epoch']==v['yp_hle_epoch'],'YIELD HLE token/epoch')
 if v['yp_hle_token']:
  require(v['yp_hle_epoch']>0 and v['hle_depth']>0 and v['hle_identity']==v['yp_hle_identity'] and v['hle_site']==v['yp_hle_site'],'YIELD HLE identity/depth')
 else:require(all(v[k]==0 for k in ('yp_hle_epoch','yp_hle_identity','yp_hle_site','hle_depth')),'YIELD inactive HLE')
 require(bool(v['yp_depth'])==bool(v['yp_token']),'YIELD frame token/depth')
 for k in ('yields','decisions','switches','arrivals','resumes','rejected','shims'):
  require(v['yp_global_'+k]>=v['yp_slot_'+k],'YIELD slot count exceeds global')
 return interpret(v)

def validate(data,build):
 require(re.fullmatch(r'[A-Za-z0-9_.-]{1,63}',build) is not None,'YIELD build syntax')
 hle_groups(data,build)  # retain the existing 49-slot completeness contract
 base=groups(data,build);byseq={g['sample']['seq']:g for g in base}
 result=[];active=None;capture=None;seen=set();run=None;history=None;slots={}
 for line in data.decode('utf-8',errors='strict').replace('\r\n','\n').splitlines():
  if line.startswith('STALL_SAMPLE '):
   require(capture is None,'unfinished YIELD capture')
   active=int(re.search(r' seq=(\d+)',line)[1]);continue
  if line.startswith('STALL_END '):
   require(active in seen and capture is None,'missing YIELD records/trailer')
   active=None;continue
  if not line.lstrip().startswith('YIELD_'):continue
  require(active is not None and active in byseq,'orphan YIELD record')
  if line.startswith('YIELD_CAPTURE '):
   require(capture is None and active not in seen,'duplicate YIELD capture')
   m=row(line,'YIELD_CAPTURE',META,build);sample=byseq[active]['sample']
   require(m['seq']==active and m['run']>0 and m['schema']==1 and m['probe']==2 and m['status'] in (0,1,2),'YIELD identity/version/status')
   if run is None:run=m['run'];require(run==base[0]['sample']['tick_begin'],'YIELD run token origin')
   require(m['run']==run,'YIELD mixed run')
   require(m['tick_begin']==sample['tick_begin'] and m['tick_end']==sample['tick_end'],'YIELD capture outside STALL interval')
   require(m['parts']==PARTS and m['values']==len(FIELDS),'YIELD declared counts')
   capture={'meta':m,'values':{},'lines':[line],'part':0}
  elif line.startswith('YIELD_DATA '):
   require(capture is not None,'orphan YIELD data')
   part=capture['part'];names=FIELDS[part*CHUNK:(part+1)*CHUNK];require(names,'YIELD excess chunk')
   d=row(line,'YIELD_DATA',['build','run','seq','part']+names,build)
   require(d['run']==run and d['seq']==active and d['part']==part,'YIELD chunk identity/order')
   capture['values'].update({k:d[k] for k in names});capture['part']+=1;capture['lines'].append(line)
  elif line.startswith('YIELD_END '):
   require(capture is not None,'orphan YIELD trailer')
   e=row(line,'YIELD_END',END,build)
   require(e['run']==run and e['seq']==active and e['parts']==PARTS and e['values']==len(FIELDS) and e['io_ok']==1,'YIELD end identity/IO')
   require(capture['part']==PARTS and e['checksum']==checksum(capture['lines']),'YIELD incomplete/checksum')
   m=capture['meta'];v=capture['values'];label=validate_payload(m,v)
   if m['status']==1:
    if history:
     require(v['yp_serial']>=history['yp_serial'],'YIELD serial regression')
     if v['yp_serial']==history['yp_serial']:require(v==history,'YIELD same publication changed')
     for k in YP_FIELDS:
      if k.startswith('global_'):require(v['yp_'+k]>=history['yp_'+k],'YIELD global counter regression')
    slot=v['yp_slot'];old=slots.get(slot)
    if old:
     require(v['yp_lifetime']>=old['yp_lifetime'],'YIELD slot epoch regression')
     for k in YP_FIELDS:
      if k.startswith('slot_'):require(v['yp_'+k]>=old['yp_'+k],'YIELD slot counter regression')
    history=v;slots[slot]=v
   result.append({'seq':active,'run':run,'reader_status':m['status'],'classification':label,'values':v});seen.add(active);capture=None
  else:raise ValueError('unknown YIELD record')
 require(capture is None and seen==set(byseq),'incomplete YIELD coverage')
 unavailable=sum(r['reader_status']!=1 for r in result)
 return {'status':'YIELD_LOG_UNAVAILABLE' if unavailable else 'COMPLETE_YIELD_LOG','schema_complete':True,'build':build,'run_token':run,'sha256':hashlib.sha256(data).hexdigest(),'samples':result,'unavailable':unavailable,'limits':'UI samples, not PC or transition history; tick interval excludes sink IO; run token binds to first STALL tick plus existing unique boot/context, not kernel UUID; no Horizon, renderer, visual or causal PASS'}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('partial',type=Path);p.add_argument('--build-id',required=True);a=p.parse_args()
 try:
  r=validate(a.partial.read_bytes(),a.build_id);print(json.dumps(r,indent=2));p.exit(2 if r['unavailable'] else 0)
 except (ValueError,UnicodeError) as e:p.exit(1,'YIELD_LOG_UNKNOWN '+str(e)+'\n')
