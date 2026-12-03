"""Reproducible descriptive comparison; no acceptance decision from partial pairs."""
from pathlib import Path
import json,statistics as st,hashlib
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out/t2693-final')
w=json.loads((R/'windows.json').read_text());assert len(w)==16 and [x['run']for x in w]==list(range(16))
def stats(v):
 m=st.mean(v);med=st.median(v);sd=st.stdev(v)
 return dict(mean=m,median=med,sd=sd,cv_percent=100*sd/abs(m),min=min(v),max=max(v),mad=st.median(abs(x-med)for x in v))
out={}
for name,fn in [('main_ms_frame',lambda r:r['cpu_ms_frame']['main']),('submitflip_s',lambda r:r['submitflip_s']),('draw_submit_ms_frame',lambda r:r['cpu_ms_frame']['draw-submit'])]:
 off=[fn(r)for r in w if r['mode']=='off'];on=[fn(r)for r in w if r['mode']=='on'];paired=[100*(b/a-1)for a,b in zip(off,on)]
 paired_stats=stats(paired) if st.mean(paired) else dict(mean=0,sd=st.stdev(paired));paired_stats.pop('cv_percent',None)
 out[name]=dict(off=stats(off),on=stats(on),paired_delta_percent=paired,paired_delta_stats=paired_stats,median_delta_percent=100*(st.median(on)/st.median(off)-1))
result=json.loads((W/'metadata/tasks/T2693/result.json').read_text())
out.update(task='T2721',base=result['accepted_base']['base'],effective_execution_of_both_in_all_windows=result['effective_execution_of_both_in_all_windows'],exposure=[dict(run=r['index'],mode=r['mode'],complete=r['exposure_complete'],tree=r['tree_delta'])for r in result['runs']],qemu=result['qemu'],local_profile=result['local_profile'],limits=result['limits'])
for rel,h in json.loads((R/'recovery-t2721/preserved0-7.json').read_text()).items():assert hashlib.sha256((R/rel).read_bytes()).hexdigest()==h
(R/'recovery-t2721/comparison.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items()if k in ['main_ms_frame','submitflip_s','draw_submit_ms_frame','effective_execution_of_both_in_all_windows']},indent=2))
