# Offline capture equivalence and independent observed costs; never launches a process.
import hashlib,importlib.util,json,math,re,shutil,statistics
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t970');B=Path('/home/icasula/e2-t897-equivalence')
def loadmod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
fin=loadmod('t970finalize',B/'tests/t899/finalize.py');eq=loadmod('t970equivalence',B/'tests/t886/equivalence.py')
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
protocol=json.loads((W/'aa-protocol.json').read_text());costs=[]
for name in protocol['runs']:
 D=W/name/'device';result=json.loads((W/name/'result.json').read_text())
 assert result['sealed'] and not result['faults'] and result['stop_reason']=='intentional_after_seal'
 if not (D/'qemu.log').exists():shutil.copyfile(D/'startup.log',D/'qemu.log')
 if not (D/'capture.json').exists():fin.finalize(D)
 text=(D/'startup.log').read_text();markers=[]
 for line in text.splitlines():
  if line.startswith('T886_MAIN_PROGRESS '):markers.append(dict(re.findall(r'(\w+)=([^\s]+)',line)))
 assert [int(m['flip']) for m in markers]==[30,150]
 samples=[]
 for flip,m in zip([30,150],markers):
  if not (D/f'boundary{flip}.main.stat').exists():continue
  raw=(D/f'boundary{flip}.main.stat').read_text();tid=int(raw.split(' ',1)[0]);f=raw[raw.rindex(')')+2:].split()
  assert tid==int(m['tid'])
  samples.append(dict(tid=tid,utime=int(f[11]),stime=int(f[12]),starttime=int(f[19]),uptime_before=float((D/f'boundary{flip}.uptime.before').read_text().split()[0]),uptime_after=float((D/f'boundary{flip}.uptime.after').read_text().split()[0])))
 if len(samples)==2:assert samples[0]['tid']==samples[1]['tid'] and samples[0]['starttime']==samples[1]['starttime']
 wall=(int(markers[1]['ns'])-int(markers[0]['ns']))/1e9
 ticks=sum(samples[1][k]-samples[0][k] for k in ['utime','stime']) if len(samples)==2 else None
 row=dict(run=name,checkpoint_wall_seconds=wall,observed_main_cpu_seconds=ticks/100 if ticks is not None else None,CLK_TCK=100,cpu_scope='Principal task only; /proc reads after boundary detection, not exact boundary accounting',main_samples=samples,markers=markers,main_block_delta=int(markers[1]['blocks'])-int(markers[0]['blocks']))
 # Uptime may include suspend while CLOCK_MONOTONIC does not; retain raw times.
 row['boundary_sampling_interval_seconds']=[s['uptime_after']-s['uptime_before'] for s in samples]
 row['observed_sample_window_seconds']=(samples[1]['uptime_before']+samples[1]['uptime_after']-samples[0]['uptime_before']-samples[0]['uptime_after'])/2 if len(samples)==2 else None
 row['cpu_sample_status']='PRESENT' if len(samples)==2 else 'INCOMPLETE_NOT_REPLACED'
 costs.append(row)
pairs=[]
for i,(left,right) in enumerate(protocol['pairs']):
 report=eq.compare(W/left/'device',W/right/'device');save(W/f'equivalence-pair{i+1}.json',report)
 pairs.append(dict(pair=i+1,chronological_runs=[left,right],AB_order=protocol['pair_order'][i],equivalence=report))
summary={}
for field in ['checkpoint_wall_seconds','observed_main_cpu_seconds']:
 ratios=[]
 for i in range(4):
  a,b=costs[2*i:2*i+2]
  ratio=(b[field]/a[field] if protocol['pair_order'][i]=='AB' else a[field]/b[field]) if a[field] is not None and b[field] is not None else None
  ratios.append(ratio)
 if any(x is None for x in ratios):
  summary[field]=dict(B_over_A_ratios=ratios,CI95=None,pair_bounds_pass=False,CI_bounds_pass=False,status='INCOMPLETE_NO_STABILITY_CLAIM');continue
 logs=list(map(math.log,ratios));mean=statistics.mean(logs);half=3.182446305*statistics.stdev(logs)/2
 ci=[math.exp(mean-half),math.exp(mean+half)]
 summary[field]=dict(B_over_A_ratios=ratios,geometric_mean=math.exp(mean),CI95=ci,pair_bounds_pass=all(.85<=x<=1.15 for x in ratios),CI_bounds_pass=ci[0]>=.90 and ci[1]<=1.10)
matched=all(x['equivalence']['status']=='MATCHED_OBSERVED_SCOPE' for x in pairs)
provisional=matched and all(x['pair_bounds_pass'] and x['CI_bounds_pass'] for x in summary.values())
report=dict(task='T970',functional_access=True,functional_attempt='01',AA_runs=8,AA_pairs=4,all_sealed_no_fault=True,equivalence_statuses=[p['equivalence']['status'] for p in pairs],all_pairs_matched_observed_scope=matched,costs_observed_separately=summary,provisional_stability=provisional,cpu_work_equivalence='NOT_CERTIFIED',CPU_gain='NOT_ASSESSED',limitations=['Same bytes of referenced resources and complete CPU work not certified by T897','CPU measurements are polled main-task ticks only; raw sample timing retained','Matching wall times would not establish equivalent work','No optimization was introduced or compared'],costs=costs,pairs=pairs)
save(W/'aa-results.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ['costs','pairs']},indent=2))
