from pathlib import Path
import json,statistics as st,hashlib,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3386';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rows=json.loads((O/'windows.json').read_text());runs=[]
for i,r in enumerate(rows):
 assert r['run']==i and r['mode']==('on'if i%2 else 'off')
 D=O/('pair-'+str(i)+'-'+r['mode']);result=json.loads((D/'result.json').read_text());assert result['failure']is None
 by={x['label']:x for x in map(json.loads,(D/'snapshots.jsonl').read_text().splitlines())}
 for x in by.values():
  assert x['witness']['status']=='PASS_TYPED_RESTORATION'and x['witness']['logical_map']=='MapNOR01'and x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
  assert x['variant']['native_enabled']==0
 a,b=by['window-1-start']['variant'],by['window-1-end']['variant']
 if i%2:assert b['draw_priority_enabled']==1 and b['lift_draw_priority_matches']>0 and b['lift_draw_priority_turns']>a['lift_draw_priority_turns']
 runs.append(dict(run=i,pid=result['pid'],remote=result['remote'],result_sha256=sha(D/'result.json'),snapshots_sha256=sha(D/'snapshots.jsonl'),variant_start=a,variant_end=b))
def stats(a):return dict(median=st.median(a),mean=st.mean(a),sd=st.stdev(a)if len(a)>1 else None)
summary={}
for n,f in [('cooperative_host_cpu_ms_frame',lambda r:r['cpu_ms_frame']['main']),('submitflip_s',lambda r:r['submitflip_s'])]:
 off=[f(r)for r in rows if r['mode']=='off'];on=[f(r)for r in rows if r['mode']=='on'];p=[100*(b/a-1)for a,b in zip(off,on)]
 if p:summary[n]=dict(off=stats(off),on=stats(on),paired=p,paired_stats=stats(p))
x=dict(task='T3386',valid_pairs=len(rows)//2,status='COMPLETE_EIGHT_PAIRS'if len(rows)==16 else 'IN_PROGRESS',summary=summary,runs=runs,base_sha256=sha(R/'out/t2592-thor-01/thor.elf'),candidate_sha256=sha(O/'thor.elf'),limits=['Both sides use ME1_NATIVE_THREADS=0 and quota4096; comparison is within cooperative mode, not against historical native Thor results.','Common host main CPU includes all guest fibers; no per-fiber CPU attribution.','SubmitFlip requests are not rendered FPS.','Switch inherited native flags retain an inactive cooperative route; no physical improvement or IME claim.'])
if (O/'pause-request.json').exists():
 x['status']='PAUSED_BY_ORCHESTRATOR';x['pause']=json.loads((O/'pause-request.json').read_text());x['physical_candidate']=False
(O/'evaluation.json').write_text(json.dumps(x,indent=2));print(x['status'],x['valid_pairs'],json.dumps(summary))
