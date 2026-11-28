import hashlib,json,math,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests/t886'))
from equivalence import load,compare
out=ROOT/'out/t927';protocol=json.loads((out/'protocol.json').read_text());pairs=[]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for pi,order in enumerate(protocol['pairs'],1):
 runs=[];exclusions=[]
 for pos,label in enumerate(order,1):
  case=out/f'pair-{pi}'/str(pos)/'1';r=json.loads((case/'result.json').read_text());m=r['measurement'];cmd=json.loads((case/'command.json').read_text());text=(case/'qemu.log').read_text()
  if r['status']!='MEASURED_PENDING_EQUIVALENCE':exclusions.append(dict(position=pos,reason='technical_run_failure'))
  if r['conflicts'] or json.loads((out/f'pair-{pi}-{pos}.external-conflicts.json').read_text()):exclusions.append(dict(position=pos,reason='concurrency'))
  if m and max(m['boundary_latency_ms'])>10:exclusions.append(dict(position=pos,reason='boundary_observation_latency_over_10ms',latencies=m['boundary_latency_ms']))
  if not all(x in cmd for x in ['T84_MODE=passive','ME1_FAST_HLE=1','ME1_FAST_TIER2=0','T84_SEED=101','T923_HLE_COUNTS=0']) or cmd[:3]!=['taskset','-c','0,1'] or 'T84_PERTURB' in text or 'T923_BOUNDARY' in text or any('ME1_SAMPLE_MS=' in x or x=='-g' for x in cmd):exclusions.append(dict(position=pos,reason='incorrect_config'))
  try:
   c=load(case);signature=sha(case/'capture.json');semantic_hash=hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()
  except (ValueError,OSError,KeyError) as e:exclusions.append(dict(position=pos,reason='incomplete_capture',detail=str(e)));signature=None;semantic_hash=None
  runs.append(dict(label=label,path=str(case),result=r,capture_manifest_sha256=signature,strict_content_sha256=semantic_hash))
 bylabel={x['label']:x for x in runs};a=bylabel['A']['result']['measurement'];b=bylabel['B']['result']['measurement'];ratio=b['cpu_ms_per_flip']/a['cpu_ms_per_flip'] if a and b else None
 strict=compare(*(Path(x['path']) for x in runs));pairs.append(dict(pair=pi,order=order,runs=runs,ratio=ratio,technical_exclusions=exclusions,strict=strict))
complete=all(not p['technical_exclusions'] and p['ratio'] is not None for p in pairs)
ci=None;geomean=None
if complete:
 logs=[math.log(p['ratio']) for p in pairs];mean=statistics.mean(logs);margin=protocol['confidence']['student_t_critical']*statistics.stdev(logs)/math.sqrt(8);geomean=math.exp(mean);ci=[math.exp(mean-margin),math.exp(mean+margin)]
equivalence=all(p['strict']['status']=='MATCHED_OBSERVED_SCOPE' for p in pairs)
report=dict(status='COMPARISON_RETAINED',pairs=pairs,complete=complete,ratio_geomean=geomean,ci95=ci,timing_target_met=bool(ci and ci[1]<=.50),observed_signature_equivalence=equivalence,equivalence_accredited=False,improvement_accredited=False,limitations=['MISMATCH forbids improvement claim.','Even matched observed signatures do not certify uncaptured resource contents.'],protocol_sha256=sha(out/'protocol.json'),identity_sha256=sha(out/'identity.json'))
(out/'diagnosis.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(complete=complete,ci95=ci,ratio_geomean=geomean,pairs=[dict(pair=p['pair'],cpu=[x['result']['measurement']['cpu_ms_per_flip'] if x['result']['measurement'] else None for x in p['runs']],ratio=p['ratio'],strict=p['strict']['status'],exclusions=p['technical_exclusions']) for p in pairs]),indent=2))
