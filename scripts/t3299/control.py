"""T3436 persistent coordinator receipt. Success is necessary, never sufficient."""
import hashlib,re
from pathlib import Path
NUMBERS='ms capture generation phase transition_result arm_generation arm admitted config mode arm_error error acquisition_success'.split()
FIELDS=set(NUMBERS+['event','reason','close_reason'])

def parse(text, capture, generation):
 r=dict(status='record_absent',eligible=False,reasons=[],rows=[],acquisition_valid=False)
 try:
  for line in text.splitlines():
   if 'CAPTURE_CONTROL' not in line:continue
   pairs=[x.split('=',1) for x in line.split('CAPTURE_CONTROL',1)[1].split()]
   if any(len(x)!=2 for x in pairs):raise ValueError('malformed control row')
   row=dict(pairs)
   if len(row)!=len(pairs) or set(row)!=FIELDS:raise ValueError('missing/duplicate/unknown control fields')
   for k in NUMBERS:row[k]=int(row[k])
   r['rows'].append(row)
  rows=r['rows']
  if not rows:return r
  r['status']='record_incomplete'
  if any(x['capture']!=capture or x['generation']!=generation for x in rows):raise ValueError('foreign capture/generation in control receipt')
  if any(b['ms']<a['ms'] for a,b in zip(rows,rows[1:])):raise ValueError('control time regressed')
  final=rows[-1];r['close_reason']=final['close_reason'];r['error']=final['error'];r['arm_error']=final['arm_error']
  phases=[x['phase'] for x in rows if x['event']=='phase']
  if phases[:3]!=[1,2,3] or phases[-1]!=5 or 4 not in phases:raise ValueError('missing control phase history/closure')
  requests=[x for x in rows if x['event']=='arm_request']
  if len(requests)!=1 or requests[0]['arm']!=1:raise ValueError('missing/duplicate arm request')
  armrows=rows[rows.index(requests[0]):]
  # Failed snapshots are evidence of failure, not a valid arm history.
  reason=final['close_reason']
  if reason!='complete' or final['error'] or final['arm_error']:
   r['status']={'arm_request_not_consumed_timeout':'request_not_consumed','joint_no_admission_timeout':'no_admission','arm_rejected':'rejected'}.get(reason,'failed')
   r['reasons'].append(reason);return r
  if phases!=[1,2,3,4,5]:raise ValueError('unexpected successful phase history')
  for a,b in zip(armrows,armrows[1:]):
   if b['arm']<a['arm'] or b['admitted']<a['admitted']:raise ValueError('arm state/admission regressed')
  if any(x['arm_generation']!=generation or x['arm'] not in (1,2,3) or not 0<=x['admitted']<=3 or (x['admitted'] and x['arm']!=3) or x['error'] or x['arm_error'] for x in armrows):raise ValueError('incoherent successful arm history')
  if any(x['arm']==3 and (x['config']!=51 or x['mode']!=6) for x in armrows):raise ValueError('invalid effective arm configuration')
  if not any(x['event']=='arm_result' and x['arm']==3 and x['admitted']==3 for x in armrows):raise ValueError('missing accepted three-ticket snapshot')
  if final['acquisition_success']!=1 or final['arm']!=3 or final['admitted']!=3 or final['transition_result']!=1 or any(x['event']=='abort' for x in rows):raise ValueError('success contradicts receipt history')
  r.update(status='success',eligible=True)
 except (ValueError,TypeError) as e:
  r['status']='record_incomplete';r['reasons'].append(str(e))
 return r

def read(spec):
 p=Path(spec['session_log']);text=p.read_text();r=parse(text,spec['capture'],spec['generation'])
 r['source']=dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 try:
  nro=Path(spec['nro']);digest=hashlib.sha256(nro.read_bytes()).hexdigest()
  with nro.open('rb') as f:h=f.read(96)
  build=h[64:80].hex()
  if h[16:20]!=b'NRO0' or digest!=spec['nro_sha256'] or build!=spec['build']:raise ValueError('control NRO identity mismatch')
  ids=set(re.findall(r'build=([0-9a-f]{32}) run=([0-9a-f]{32})',text))
  if ids!={(build,spec['run'])} or 'RUN_BEGIN build='+build+' run='+spec['run'] not in text:raise ValueError('control session identity mismatch')
  marks=set((int(a),int(b)) for a,b in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',Path(spec['overlay_log']).read_text()))
  if marks!={(spec['marker']['tramo'],spec['marker']['timestamp_ns'])}:raise ValueError('control marker mismatch')
  r['identity_verified']=True
 except (ValueError,KeyError,OSError) as e:
  r.update(eligible=False,identity_verified=False);r['reasons'].append(str(e))
 return r
