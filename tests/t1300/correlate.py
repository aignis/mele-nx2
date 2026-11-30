"""Only whole periodic intervals within a marked window; no proportional slicing.
Inputs are normalized cumulative raw counters, never latest display deltas.
CPU is deduplicated by (handle,lifetime); role labels are aliases.
"""
def correlate(a,b,start,end):
 if not start<=a['ns']<b['ns']<=end:return {'valid':False,'reason':'partial interval'}
 if a['generation']!=b['generation']:return {'valid':False,'reason':'reset'}
 out={'valid':True,'start_ns':a['ns'],'end_ns':b['ns'],'cpu_ticks':{},'counters':{},'per_frame':{},'scope':'correlation, no additive total or CPU per HLE'}
 for label in b['cpu']:
  v=b['cpu'][label];p=a['cpu'].get(label)
  if not p or not v['valid'] or not p['valid'] or (p['handle'],p['lifetime'])!=(v['handle'],v['lifetime']) or v['ticks']<p['ticks']:
   out['cpu_ticks'][label]=None;continue
  key=str((v['handle'],v['lifetime']));delta=v['ticks']-p['ticks']
  if key in out['cpu_ticks'] and out['cpu_ticks'][key]!=delta:out['valid']=False;out['reason']='inconsistent alias'
  out['cpu_ticks'][key]=delta
 for k,v in b['counters'].items():
  p=a['counters'].get(k);out['counters'][k]=v-p if p is not None and v>=p else None
 frames=out['counters'].get('frames')
 for k,v in out['counters'].items():out['per_frame'][k]=v/frames if frames and v is not None else None
 return out
