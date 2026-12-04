"""T3270 unit correction; preserves values, withdraws guest-frame/FPS inference."""
import argparse,copy,hashlib,json
from pathlib import Path
UNIT='ms per completed lift_vc_present publication'
def key(k):
    if k=='frames':return 'completed_publications'
    return k.replace('_ms_frame','_ms_per_completed_publication')
def rename(x):
    if isinstance(x,dict):return {key(k):rename(v) for k,v in x.items()}
    if isinstance(x,list):return [rename(v) for v in x]
    if isinstance(x,str):return x.replace('rendered FPS claim','guest or rendered FPS claim').replace('SAMPLER interval durations','SAMPLER interval durations')
    return x
def correct(source,origin=None):
    r=rename(copy.deepcopy(source))
    if 'absolute_threshold' in r:
        proxy=r.pop('absolute_threshold');proxy['metric']=UNIT;proxy['interpretation']='Historical numerical proxy comparison only; its passes flag does not evaluate guest-frame threshold.'
        r['historical_proxy_threshold']=proxy
    r['absolute_threshold']=dict(threshold_ms=85,metric='ms per guest frame',evaluable=False,passes=None,reason='No demonstrated mapping from completed lift_vc_present publications to guest frames in these files.')
    r['le85ms_accredited']=False
    r['unit_correction']=dict(task='T3271',basis='T3270 finding transmitted by orchestrator',unit=UNIT,denominator='Completed lift_vc_present publications; not demonstrated guest-frame or rendered-frame count.',fps='No guest or rendered FPS inferred. Reciprocal is publication cadence only.',withdrawn='T3251/T3255 ms/cuadro wording and claim that T3143 fails 85 ms per guest frame.',retained='Numerical values and telemetry eligibility unchanged; F4 paired comparison remains ineligible.',original=origin)
    r['limits']=['Elapsed/CPU cost per completed lift_vc_present publication; no proven guest-frame or rendered-frame mapping.','Guest FPS and the 85 ms per guest-frame threshold cannot be evaluated from this denominator.','Scene/camera equivalence remains unestablished.']
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args();raw=a.input.read_bytes();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(correct(json.loads(raw),dict(path=str(a.input),sha256=hashlib.sha256(raw).hexdigest())),indent=2)+'\n')
