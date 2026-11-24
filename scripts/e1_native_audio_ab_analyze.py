#!/usr/bin/env python3
"""Offline metrics only; no subprocess, emulator, guest writes or execution."""
from pathlib import Path
import argparse,re,json,collections
MASK=(1<<32)-1
def signed32(x):
 x&=MASK;return x-(1<<32) if x&(1<<31) else x
def ring_candidate(x):
 keys=['blocks','grain','minimum','write_byte','read_block','enabled','paused','channels']
 if x.get('coherent')!='1' or any(x[k+'0']!=x[k+'1'] for k in keys):return {'usable':False,'reason':'changed_endpoints'}
 v={k:int(x[k+'0']) for k in keys};capacity=(v['blocks']*v['grain'])&MASK;read_byte=(v['read_block']*v['grain'])&MASK;delta=(v['write_byte']-read_byte)&MASK
 value=(capacity-v['grain']-delta+(0 if delta<=capacity else -capacity))&MASK
 if value<v['minimum'] or not v['enabled']:value=0
 threshold=(v['channels']*0xd500)&MASK
 return dict(usable=True,availability_candidate_u32=value,availability_candidate_i32=signed32(value),threshold_from_current_channels_i32=signed32(threshold),candidate_loop=signed32(value)>=signed32(threshold),numeric_invariants=bool(v['blocks'] and v['grain'] and v['channels'] and v['read_block']<v['blocks'] and v['write_byte']<v['blocks']*v['grain']),note='x86 32-bit arithmetic; candidate from asynchronous fields, saved callback threshold is separate')
def summarize(run):
 lines=(run/'qemu.log').read_text().splitlines();fields=lambda s:dict(re.findall(r'(\w+)=([^ ]+)',s));flips=[fields(s) for s in lines if s.startswith('WG_FLIP phase=complete')];times=[float(x['elapsed_s']) for x in flips]
 owner=[fields(s) for s in lines if s.startswith('OWNER_MEMORY ')];rings=[fields(s) for s in lines if s.startswith('OWNER_RING ')];audio=[fields(s) for s in lines if s.startswith('OWNER_AUDIO ')];callback=[fields(s) for s in lines if s.startswith('OWNER_CALLBACK_STATE ')];latest={}
 for x in audio:
  if x.get('coherent')=='1':latest[x['port_index']]=x
 drops=[int(fields(s)['count']) for s in lines if s.startswith('OWNER_AUDIO_DROPPED ')];dropped=max(drops,default=0)
 cadence={}
 for i,x in latest.items():
  completed=int(x['completed']);frames=int(x['frames']);rate=int(x['rate']);first=int(x['first_end_ns']);last=int(x['last_end_ns']);span=last-first
  cadence[i]=dict(snapshot=x,grain_comparable=dropped==0 and not any(int(x[k]) for k in ['errors','drains','batches']) and int(x['submitted_frames'])==completed*frames,completion_gap_mean_ns=span/(completed-1) if completed>1 and span>=0 else None,service_mean_ns=int(x['service_sum_ns'])/completed if completed else None,expected_grain_ns=(frames*1000000000+rate-1)//rate if rate else None,submitted_frames=int(x['submitted_frames']),note='per-open epoch; submission/call timing, not physical playback; service excludes entry wait for existing io_lock')
 results=json.loads((run/'results.json').read_text());first_ns=int(flips[0]['mono_ns']) if flips else None;primary_end=first_ns+30000000000 if first_ns is not None else None;stop_s=float(results['stop'][0][1]) if results.get('stop') else results['elapsed_seconds'];primary=dict(available=first_ns is not None,complete=bool(times and stop_s>=times[0]+30),seconds=30,flips=sum(int(x['mono_ns'])<primary_end for x in flips) if primary_end else 0,owner_distribution=collections.Counter(x['word0']+'/'+x['depth0']+'/'+x['owner_slot'] for x in owner if first_ns is not None and first_ns<=int(x['begin_ns'])<primary_end and x['coherent']=='1'));return dict(primary_first30s_after_first_flip=primary,flips=len(flips),first_flip_s=times[0] if times else None,last_flip_s=times[-1] if times else None,interflip_max_s=max((b-a for a,b in zip(times,times[1:])),default=None),run_seconds=results['elapsed_seconds'],stop=results['stop'],owner_samples=len(owner),owner_distribution=collections.Counter(x['word0']+'/'+x['depth0']+'/'+x['owner_slot'] for x in owner if x['coherent']=='1'),owner_incoherent=sum(x['coherent']!='1' for x in owner),ring_samples=len(rings),ring_candidates=[dict(begin_ns=x['begin_ns'],end_ns=x['end_ns'],**ring_candidate(x)) for x in rings],saved_threshold_samples=callback,cadence=cadence,audio_metric_dropped=dropped,audio_unusable=sum(x.get('coherent')!='1' for x in audio),scope='sampled endpoints only; do not infer continuous ownership or cause from one sample')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('pair',type=Path);a=p.parse_args();out={}
 for label in ['instant','paced']:
  run=a.pair/('run-'+label)
  if not (run/'results.json').exists():raise SystemExit('NOT_EXECUTED: missing '+str(run/'results.json'))
  out[label]=summarize(run)
 instant=json.loads((a.pair/'run-instant/results.json').read_text());paced=json.loads((a.pair/'run-paced/results.json').read_text())
 assert instant['binary_sha256']==paced['binary_sha256'] and instant['image_sha256']==paced['image_sha256']
 normalize=lambda cmd:['ME1_HOST_AUDIO_BACKPRESSURE=<mode>' if x.startswith('ME1_HOST_AUDIO_BACKPRESSURE=') else x for x in cmd]
 assert normalize(instant['command'])==normalize(paced['command'])
 (a.pair/'comparison.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
