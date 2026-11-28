#!/usr/bin/env python3
"""Read-only interval analysis; this does not certify FTP provenance or audio waveform."""
from pathlib import Path
import argparse,re,json,hashlib
ap=argparse.ArgumentParser();ap.add_argument('telemetry',type=Path);ap.add_argument('--output',type=Path);args=ap.parse_args()
batches={}
for line in args.telemetry.read_text(errors='replace').splitlines():
 if not any(x in line for x in [' LIFT_AUDIO_STATS ',' LIFT_AUDIO_PORT ']):continue
 kv=dict(re.findall(r'(\w+)=([^ ]+)',line));batch=int(kv['batch']);b=batches.setdefault(batch,{'ports':{}})
 if 'LIFT_AUDIO_STATS ' in line:b['stats']=kv
 else:b['ports'][int(kv['slot'])]=kv
previous=None;intervals=[]
for batch,b in sorted(batches.items()):
 if 'stats' not in b:continue
 s=b['stats']
 if previous:
  prev=previous['stats'];dt=int(s['ms'])-int(prev['ms'])
  if dt<=0:raise ValueError('Nonmonotonic batches; split repeated sessions first')
  ports={str(slot):int(v['accepted'])-int(previous['ports'].get(slot,{}).get('accepted',0)) for slot,v in b['ports'].items() if slot<16}
  intervals.append(dict(batch=batch,ms=int(s['ms']),dt_ms=dt,accepted_delta=ports,
   underruns=int(s['underrun'])-int(prev['underrun']),zeros=int(s['zero_frames'])-int(prev['zero_frames']),
   pcm_hz=(int(s['pop_frames'])-int(prev['pop_frames']))*1000/dt))
 previous=b
report=dict(path=str(args.telemetry),sha256=hashlib.sha256(args.telemetry.read_bytes()).hexdigest(),
 identity={k:previous['stats'].get(k) for k in ['build','run']},
 totals={k:int(previous['stats'][k]) for k in ['underrun','zero_frames','errors','pop_frames']},
 intervals=intervals,
 limits=['Interval overlap does not establish simultaneous playback.','No per-sample clipping or call-cadence measurements in schema1.','Backend underrun does not count possible device starvation while worker is unscheduled.','FTP completion and identity must be confirmed by collector.'])
if args.output:args.output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='intervals'},indent=2))
print('intervals',len(intervals),'underrun_intervals',sum(x['underruns']>0 for x in intervals),'overlap_intervals',sum(sum(v>0 for v in x['accepted_delta'].values())>1 for x in intervals))
