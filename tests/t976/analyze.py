import argparse,hashlib,json,math,re,statistics
from pathlib import Path
T={4:3.182446305,8:2.364624252}
def ratio_summary(values,required):
 if len(values)!=required or any(x is None or x<=0 or not math.isfinite(x) for x in values):
  return dict(status='INCOMPLETE_NO_CALIBRATION',ratios=values,CI95=None,noise=None)
 logs=list(map(math.log,values));mean=statistics.mean(logs);half=T[required]*statistics.stdev(logs)/math.sqrt(required)
 ci=[math.exp(mean-half),math.exp(mean+half)]
 noise=max(max(math.exp(abs(x))-1 for x in logs),math.exp(max(abs(math.log(x)) for x in ci))-1)
 return dict(status='COMPLETE',ratios=values,geometric_mean=math.exp(mean),CI95=ci,noise=noise,threshold=max(.15,3*noise))
def ratios(rows,field,orders):
 out=[]
 for i,order in enumerate(orders):
  left,right=rows[2*i:2*i+2]
  a,b=(left,right) if order=='AB' else (right,left)
  x,y=a[field],b[field]
  out.append(y/x if x is not None and y is not None and x>0 and y>0 else None)
 return out
def historical(root):
 proto=json.loads((root/'aa-protocol.json').read_text());rows=[];pins={}
 def pin(p):pins[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
 pin(root/'aa-protocol.json');pin(root/'aa-results.json');original=json.loads((root/'aa-results.json').read_text())
 for name in proto['runs']:
  base=root/name;result=json.loads((base/'result.json').read_text());pin(base/'result.json')
  p=base/'device/startup.log';text=p.read_text();pin(p)
  marks=[dict(token.split('=',1) for token in l.split()[1:]) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
  functional=([int(x['flip']) for x in marks]==[30,150] and marks[0]['tid']==marks[1]['tid'] and result['sealed'] and not result['faults'] and result['stop_reason']=='intentional_after_seal')
  samples=[]
  for flip in [30,150]:
   p=base/f'device/boundary{flip}.main.stat'
   if not p.exists():samples.append(None);continue
   pin(p);raw=p.read_text();fields=raw[raw.rindex(')')+2:].split()
   if len(fields)<20:samples.append(None);continue
   tid=raw.split(' ',1)[0];assert tid==marks[0]['tid']
   samples.append((int(fields[11])+int(fields[12]),int(fields[19])))
  complete=all(x is not None for x in samples)
  if complete:assert samples[0][1]==samples[1][1] and samples[1][0]>=samples[0][0]
  # CLK_TCK=100 is recorded by T970 preflight; verify existing evidence, no device access.
  pre=base/'preflight.log';pin(pre)
  assert '100' in pre.read_text().splitlines(),'Missing recorded CLK_TCK100'
  cpu=(samples[1][0]-samples[0][0])/100 if complete else None
  rows.append(dict(run=name,functional=bool(functional),wall_seconds=(int(marks[1]['ns'])-int(marks[0]['ns']))/1e9,cpu_seconds=cpu,cpu_ms_per_flip=cpu*1000/120 if cpu is not None else None,cpu_status='OBSERVED_POLLED_WINDOW' if complete else 'INCOMPLETE_NOT_REPLACED',blocks_delta=int(marks[1]['blocks'])-int(marks[0]['blocks'])))
 cpu=ratio_summary(ratios(rows,'cpu_seconds',proto['pair_order']),4);wall=ratio_summary(ratios(rows,'wall_seconds',proto['pair_order']),4)
 wall.pop('threshold',None) # wall statistics never provide a CPU selection threshold
 valid=[x for x in cpu['ratios'] if x is not None]
 return dict(task='T976',runs=rows,functional_passes=sum(x['functional'] for x in rows),cpu=cpu,wall=wall,
 cpu_complete_pairs=len(valid),cpu_observed_pair_max_deviation=max(math.exp(abs(math.log(x)))-1 for x in valid),
 calibration='NOT_CALIBRATED',acceptance_threshold=None,aa07='PRESERVED_INCOMPLETE_NO_REPLACEMENT',
 exact_work='NOT_CERTIFIED',strict_signatures=original['equivalence_statuses'],input_sha256=pins,
 missing='Complete independent AA batch with exact-boundary main CPU measurement and identical instrumentation; no wall-to-CPU inference')
def evaluate(calibration,candidate):
 # Future normalized input records; outputs require acquisition evidence, not just numbers.
 for data,n in [(calibration,8),(candidate,16)]:
  assert data['measurement']=='main_thread_cpu_exact_boundary_v1'
  assert len(data['runs'])==n and data['identity_verified'] is True
  assert data['acquisition_evidence'] and data['policy_sha256']
 assert calibration['policy_sha256']==candidate['policy_sha256']
 assert candidate['calibration_sha256']==hashlib.sha256(json.dumps(calibration,sort_keys=True).encode()).hexdigest()
 expected=hashlib.sha256(Path(__file__).with_name('protocol.json').read_bytes()).hexdigest()
 assert calibration['protocol_sha256']==candidate['protocol_sha256']==expected
 orders=['AB','BA']*2
 c=ratio_summary(ratios(calibration['runs'],'cpu_seconds',orders),4)
 functional=all(x['functional'] for x in calibration['runs']+candidate['runs'])
 v=ratio_summary(ratios(candidate['runs'],'cpu_seconds',['AB','BA']*4),8)
 threshold=c.get('threshold')
 accepted=bool(functional and threshold is not None and threshold<1 and v['status']=='COMPLETE' and v['CI95'][1]<=1-threshold and v['geometric_mean']<=1-threshold)
 return dict(calibration=c,candidate=v,functional=functional,native_selected=accepted,Switch_validated=False,identical_work_certified=False)
def main():
 p=argparse.ArgumentParser();p.add_argument('--t970',type=Path);p.add_argument('--calibration',type=Path);p.add_argument('--candidate',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 if a.t970:out=historical(a.t970)
 else:out=evaluate(json.loads(a.calibration.read_text()),json.loads(a.candidate.read_text()))
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps({k:v for k,v in out.items() if k not in ['runs','input_sha256']},indent=2))
if __name__=='__main__':main()
