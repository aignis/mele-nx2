"""CPU tick observations and explicit Bernoulli estimates; no guessed failed samples."""
import json,math,pathlib,sys
def analyze(data):
 p=1/data['period_packets'];hz=data['frequency_hz'];out=[]
 for row in data['opcodes']:
  r=dict(row);r['incomplete_samples']=r['selected']-r['valid']-r['failed']-r['cross_frame'];r['packet_coverage']=r['valid']/r['packets'] if r['packets'] else None
  scale=1e9/hz if hz else None
  r['observed_cpu_ns']=r['observed_cpu_ticks']*scale if scale else None
  eligible=bool(scale and r['valid'] and not (r['failed'] or r['cross_frame'] or r['incomplete_samples'] or data['outstanding_samples']))
  r['estimate_total_cpu_ns']=r['observed_cpu_ns']/p if eligible else None
  r['estimated_standard_error_ns']=math.sqrt((1-p)/p**2*r['sum_squared_cpu_ticks'])*scale if eligible else None
  r['normal_95_interval_ns']=None
  if eligible:
   est=r['estimate_total_cpu_ns'];width=1.96*r['estimated_standard_error_ns'];r['normal_95_interval_ns']=[max(0,est-width),est+width]
  r['uncertainty']='Heuristic normal interval for Bernoulli selection; unreliable for sparse/heavy-tailed samples; not a guaranteed bound.' if eligible else 'No estimate: no valid readings or non-random missing/cross-frame/outstanding samples.'
  out.append(r)
 return {'opcodes':out,'reader_mean_wall_ns':data['reader_wall_ns']/data['read_calls'] if data['read_calls'] else None,'limits':data['limits']+['Observed ticks are direct deltas; estimates and intervals model unselected packets, not GPU duration or presentation wait.','Opcode coverage is a packet fraction, not a fraction of true CPU time.','Unselected CPU duration is unknown; estimates retain reader overhead and never subtract its wall cost.']}
if __name__=='__main__':
 src=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.write_text(json.dumps(analyze(json.loads(src.read_text())),indent=2)+'\n')
