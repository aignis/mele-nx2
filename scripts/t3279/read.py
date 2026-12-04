"""T3273 interval reader. Wire names are explicit/configurable, never inferred."""
import argparse,importlib.util,json,re,hashlib
from pathlib import Path
DEFAULT_FIELDS={k:'presentation_'+k for k in ('valid','generation','last_sequence','completed','images','blanks','failed','host_sequence','state')}
DEFAULT_FIELDS['last_sequence']='presentation_sequence'
DEFAULT_FIELDS.update(available='presentation_available',cpu_coherent='cpu_snapshot_coherent',cpu_generation='cpu_snapshot_generation',cpu_sequence='cpu_snapshot_sequence',cpu_after_generation='cpu_snapshot_after_generation',cpu_after_sequence='cpu_snapshot_after_sequence')
REQUIRED_CONSUMERS=['backend.cpp.o','texture_cache.cpp.o','t8_diag_switches.cpp.o']
def interval(a,b):
 reasons=[];dt=b['tick']-a['tick'];delta={k:b[k]-a[k] for k in ('images','blanks','failed','completed')}
 if b['seq']!=a['seq']+1 or not 0<dt<=7000:reasons.append('sequence/time gap')
 if a['generation']!=b['generation']:reasons.append('generation changed')
 for r in (a,b):
  if r['available']!=1 or r['cpu_coherent']!=1 or (r['cpu_generation'],r['cpu_sequence'])!=(r['generation'],r['last_sequence']) or (r['cpu_after_generation'],r['cpu_after_sequence'])!=(r['generation'],r['last_sequence']):reasons.append('CPU/presentation snapshot association incoherent')
  if any(r[k]<0 for k in ('images','blanks','failed','completed','host_sequence','last_sequence')):reasons.append('negative counter')
  if r['valid']!=1 or r['state'] not in (1,2):reasons.append('unpublished/incoherent/sticky gap state')
  if r['completed']!=r['images']+r['blanks']:reasons.append('completed != images + blanks')
  if r['errno'] or r['snapshot_error'] or r['snapshot_busy'] or r['final']:reasons.append('sampler error/final boundary')
  if r['clocks']!=(998,1007,3200):reasons.append('clock mismatch')
 if any(v<0 for v in delta.values()) or b['host_sequence']<a['host_sequence'] or b['last_sequence']<a['last_sequence']:reasons.append('counter/identity rollback')
 if b['host_sequence']-a['host_sequence']!=delta['images']:reasons.append('host sequence/image mismatch')
 if b['last_sequence']-a['last_sequence']!=delta['completed']+delta['failed']:reasons.append('terminal sequence/outcome mismatch')
 if b['main_ms']<0 or b['cp_ms']<0:reasons.append('missing/negative CPU interval')
 if delta['images']==0:reasons.append('zero image denominator')
 n=delta['images'];ok=not reasons
 return dict(start_tick=a['tick'],end_tick=b['tick'],generation=a['generation'],last_generation=b['generation'],state=[a['state'],b['state']],delta=delta,eligible=ok,reasons=sorted(set(reasons)),wall_ms=dt,main_ms=b['main_ms'],cp_ms=b['cp_ms'],wall_ms_per_image=dt/n if ok else None,main_ms_per_image=b['main_ms']/n if ok else None,cp_ms_per_image=b['cp_ms']/n if ok else None)
def analyze(run,fields=None):
 fields=fields or DEFAULT_FIELDS;run=Path(run);data=(run/'t8-telemetry.log').read_bytes();rows={};identity=set();missing=set()
 for line in data.decode(errors='replace').splitlines():
  if 'SAMPLER seq=' not in line:continue
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));tick=int(re.search(r' tick=(\d+) SAMPLER',line).group(1));identity.add((f['build'],f['run']));seq=int(f['seq'])
  row=dict(seq=seq,tick=tick,clocks=tuple(int(f.get('clk_'+x+'_mhz',-1))for x in ('cpu','gpu','emc')),main_ms=int(f.get('cpu_main_ms',-1)),cp_ms=int(f.get('cpu_cp_ms',-1)),historical_publications=int(f.get('frames',-1)))
  for k in ('errno','snapshot_busy','snapshot_error','final'):row[k]=int(f.get(k,0))
  for k,wire in fields.items():
   if wire not in f:missing.add(wire)
   row[k]=int(f.get(wire,-1))
  if seq in rows and row!=rows[seq]:raise ValueError('conflicting duplicate SAMPLER')
  rows[seq]=row
 if len(identity)!=1:raise ValueError('mixed/absent session identity')
 if missing:return dict(unit='historical completed lift_vc_present publication only',historical_reader='scripts/t3251/read.py',new_metric_available=False,missing_fields=sorted(missing),guest_fps=None,guest_85ms_evaluable=False)
 events=set()
 for name in ('overlay.log','emergency.log','t8-telemetry.log'):
  p=run/name
  if p.exists():events.update((int(n),int(ts))for n,ts in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',p.read_text(errors='replace')))
 if len(events)!=1:raise ValueError('expected one unique mark')
 marker,ns=events.pop();anchor=ns//1000000;rows=sorted(rows.values(),key=lambda r:r['tick']);windows=[]
 for i in range(3):
  lo=anchor+35000+i*20000;hi=lo+20000;touch=[(a,b)for a,b in zip(rows,rows[1:])if a['tick']<hi and b['tick']>lo];ints=[interval(a,b)for a,b in touch if lo<=a['tick']<b['tick']<=hi];valid=[x for x in ints if x['eligible']];n=sum(x['delta']['images']for x in valid);coverage=sum(x['wall_ms']for x in valid)
  bracket=bool(touch and touch[0][0]['tick']<=lo and touch[-1][1]['tick']>=hi);gaps=any(b['seq']!=a['seq']+1 or b['tick']-a['tick']>7000 for a,b in touch)
  windows.append(dict(seconds=[35+i*20,55+i*20],intervals=ints,eligible=bracket and not gaps and bool(ints) and all(x['eligible']for x in ints) and coverage>=6000,accepted_images=n,accepted_ms=coverage,observed_blanks=sum(x['delta']['blanks']for x in ints),observed_failed=sum(x['delta']['failed']for x in ints),wall_ms_per_image=coverage/n if n else None,main_ms_per_image=sum(x['main_ms']for x in valid)/n if n else None,cp_ms_per_image=sum(x['cp_ms']for x in valid)/n if n else None))
 return dict(unit='ms per successful host presentation with image',new_metric_available=True,identity=list(identity.pop()),field_map=fields,telemetry_sha256=hashlib.sha256(data).hexdigest(),windows=windows,eligible=all(w['eligible']for w in windows),guest_fps=None,guest_85ms_evaluable=False,limits=['Repeated image contents count; not physical scanout or guest-frame count.','CPU comes from SAMPLER per-interval CPU values; no ticket association or overlap inferred.','Partial accepted values remain diagnostic when a window is ineligible.'],composition_gate=dict(required_recompiled_consumers=REQUIRED_CONSUMERS,partial_renderer_archive_forbidden=True))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('output',type=Path);p.add_argument('--field-map',type=Path);a=p.parse_args();r=analyze(a.run,json.loads(a.field_map.read_text())if a.field_map else None);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n');print(r['unit'])
