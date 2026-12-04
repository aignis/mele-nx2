"""Frame-aligned CP windows: measured thread CPU, sampled estimates and elapsed time stay distinct."""
import collections,json,math,argparse,csv

def cpu_intervals(samples):
 previous=None;valid=[];excluded=collections.Counter()
 for s in samples:
  if s.get('rc',0) or not s.get('handle') or s.get('frequency_hz',0)<=0:
   excluded['read_failure']+=1;previous=None;continue
  if previous is None:excluded['first_reading']+=1;previous=s;continue
  p=previous;previous=s
  if s['handle']!=p['handle']:excluded['handle_change']+=1;continue
  if s['frequency_hz']!=p['frequency_hz']:excluded['frequency_change']+=1;continue
  if s['cp_ticks']<p['cp_ticks'] or s['frame']<=p['frame']:excluded['regression_or_bad_border']+=1;continue
  valid.append(dict(start_frame=p['frame'],end_frame=s['frame'],cpu_ns=(s['cp_ticks']-p['cp_ticks'])*1e9/s['frequency_hz']))
 return valid,dict(excluded)

def analyze(profile,cpu,windows,samples=()):
 marks=profile['metadata']['completed_frame_marks'];frames={r['frame']:r for r in profile['frames']};intervals,excluded=cpu_intervals(samples);output=[]
 p=1/cpu['period_packets'];hz=cpu['frequency_hz'];observations=cpu['observations'];bins=cpu['opcodes']
 handles={o['thread_handle']for o in observations};bad_sampling=bool(cpu['outstanding_samples'] or cpu['dropped_observation_records'] or cpu['read_failures'] or len(handles)!=1 or not hz or any(r['failed'] or r['cross_frame'] or r['selected']!=r['valid']+r['failed']+r['cross_frame'] for r in bins))
 for start,end in windows:
  if not 1<=start<end<=marks:raise ValueError('window must exclude first partial frame and terminate at a completed border')
  if any(f not in frames for f in range(start,end)):raise ValueError('missing frame counters')
  fs=[frames[f]for f in range(start,end)];rows=[r for r in profile['rows']if start<=r['frame']<end];obs=[o for o in observations if start<=o['frame']<end]
  packets=sum(f['packets']for f in fs);draws=sum(f['draws']for f in fs);elapsed=sum(r['ns']for r in rows)
  opcode_unknown=sum(r['ns']for r in rows if r['opcode']==257);ticket_unknown=sum(r['ns']for r in rows if r['ticket']==0);intersection=sum(r['ns']for r in rows if r['opcode']==257 and r['ticket']==0)
  relevant=[i for i in intervals if start<=i['start_frame'] and i['end_frame']<=end];cursor=start;measured=0
  for i in relevant:
   if i['start_frame']!=cursor:break
   measured+=i['cpu_ns'];cursor=i['end_frame']
  measured=measured if cursor==end else None
  by_opcode=[]
  for route,opcode in sorted({(o['route'],o['opcode'])for o in obs}|{(r['route'],r['opcode'])for r in rows}):
   os=[o for o in obs if (o['route'],o['opcode'])==(route,opcode)];ticks=sum(o['cpu_ticks']for o in os);observed=ticks*1e9/hz if hz else None
   eligible=not bad_sampling and bool(os);estimate=observed/p if eligible else None;se=math.sqrt((1-p)/p**2*sum(o['cpu_ticks']**2 for o in os))*1e9/hz if eligible else None
   by_opcode.append(dict(route=route,opcode=opcode,observations=len(os),observed_cpu_ticks=ticks,observed_cpu_ns=observed,estimated_cpu_ns=estimate,estimated_standard_error_ns=se,elapsed_ns=sum(r['ns']for r in rows if (r['route'],r['opcode'])==(route,opcode))))
  estimate=sum(r['estimated_cpu_ns']or 0 for r in by_opcode) if not bad_sampling and obs else None
  output.append(dict(start_frame=start,end_frame=end,frames=end-start,packets=packets,draws=draws,measured_cp_cpu_ns=measured,observed_packet_cpu_ns=sum(o['cpu_ticks']for o in obs)*1e9/hz if hz else None,estimated_opcode_cpu_ns=estimate,opcode_elapsed_ns=elapsed,measured_cp_cpu_ns_per_draw=measured/draws if measured is not None and draws else None,estimated_opcode_cpu_ns_per_draw=estimate/draws if estimate is not None and draws else None,elapsed_ns_per_draw=elapsed/draws if draws else None,elapsed_detail_complete=not(profile['lost_detail_chunks'] or profile['unattributed_table_ns']),observed_packet_fraction=len(obs)/packets if packets else None,opcode_257_ns=opcode_unknown,ticket_0_ns=ticket_unknown,overlap_ns=intersection,unattributed_union_ns=opcode_unknown+ticket_unknown-intersection,by_opcode=by_opcode,measured_cpu_minus_estimate_ns=measured-estimate if measured is not None and estimate is not None else None))
 return dict(windows=output,source_totals={k:sum(f[k]for f in profile['frames'])for k in ['packets','draws','state_changes','pipelines_created']},source_elapsed_ns=sum(r['ns']for r in profile['rows']),excluded_cpu_readings=excluded,sampling_estimates_suppressed=bad_sampling,coverage=dict(first_frame_excluded=True,completed_frame_marks=marks,lost_detail_chunks=profile['lost_detail_chunks'],unattributed_table_ns=profile['unattributed_table_ns'],retained_observations=len(observations),dropped_observations=cpu['dropped_observation_records']),units='All duration columns are ns; per_draw columns are ns/emitted draw API call, not GPU draw latency.',limits=['Elapsed CP resumed time includes blocking; thread CPU snapshots measure executed CPU only.','Observed packet deltas are measured; Bernoulli estimates model unselected packets and retain instrumentation overhead.','Per-opcode normal errors are heuristic; sparse/heavy-tailed samples are not guaranteed covered.','Opcode257 and ticket0 overlap; union subtracts intersection; never add category totals directly.','No interpolation, partial-frame prorating or allocation of whole-run CPU to frames.','Any lost details, unavailable CPU borders or suppressed estimates remain explicit.'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('profile');p.add_argument('cpu');p.add_argument('output');p.add_argument('--cpu-snapshots');p.add_argument('--start-frame',type=int,default=1);p.add_argument('--end-frame',type=int);a=p.parse_args();profile=json.load(open(a.profile));cpu=json.load(open(a.cpu));end=a.end_frame or profile['metadata']['completed_frame_marks'];result=analyze(profile,cpu,[(a.start_frame,end)],json.load(open(a.cpu_snapshots))if a.cpu_snapshots else []);open(a.output,'w').write(json.dumps(result,indent=2)+'\n')
 with open(a.output+'.csv','w',newline='')as f:
  keys=[k for k in result['windows'][0]if k!='by_opcode'];writer=csv.DictWriter(f,fieldnames=keys);writer.writeheader();writer.writerows({k:r[k]for k in keys}for r in result['windows'])
