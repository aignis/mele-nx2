"""Read-only verification of published T2825 evidence; never runs measurements."""
import hashlib,json,math,statistics,subprocess
from pathlib import Path
ROOT=Path('V:/masseffect/me1-sw2/out/t2825')
COMMIT='cecbdb05ef9b9d63850befefc18b30138f6f7d5f'
def git(*args):
    return subprocess.check_output(['git',*args])
def load(p):
    return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def path(s):
    return ROOT / s.replace('\\','/')
remote=git('ls-remote','origin','refs/heads/e1/t2825-threadid-pilot','refs/heads/entrega/2825-threadid-pilot').decode().splitlines()
assert len(remote)==2 and all(x.split()[0]==COMMIT for x in remote)
for n in ['evaluation.json','identity.json']:
    assert (ROOT/n).read_bytes().replace(b'\r\n',b'\n')==git('show',COMMIT+':metadata/tasks/T2825/'+n).replace(b'\r\n',b'\n'),n
identity=load(ROOT/'identity.json');evaluation=load(ROOT/'evaluation.json')
for n,item in identity['artifacts'].items():
    p=path(n);assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],n
recovery=load(ROOT/'recovery-t2831.json')
assert recovery['valid_preserved']==list(range(9)) and recovery['incomplete']==9
for n,digest in recovery['preserved_valid_file_hashes'].items():
    assert sha(path(n))==digest,n
assert Path('V:/masseffect/me1-sw2',recovery['incomplete_preserved'].replace('\\','/')).is_dir()
windows=evaluation['windows'];assert len(windows)==16
transforms=set()
for run,w in enumerate(windows):
    mode='on' if run%2 else 'off';assert w['run']==run and w['mode']==mode and w['seconds']>=60 and w['flips']>0
    folder=ROOT/f'pair-run-{run}-{mode}'
    result=load(folder/'result.json');reduced=load(folder/'results.json')
    assert result['status']=='PASS_AF_THOR2_MEASURED' and result['failure'] is None
    assert len(reduced['windows'])==1
    assert all(w[k]==v for k,v in reduced['windows'][0].items())
    expected=identity['candidate_sha256' if mode=='on' else 'control_sha256']
    assert result['binary']['sha256']==expected
    for reading in result['readings']:
        assert reading['status']=='PASS_TYPED_RESTORATION'
        transforms.add((reading['logical_map'],reading['transform_hex']))
    for name,digest in evaluation['evidence'][str(run)].items():
        assert sha(folder/name)==digest,(run,name)
assert len(transforms)==1
metrics=evaluation['metrics']['principal']
pairs=[100*(windows[i+1]['cpu_ms_frame']['main']/windows[i]['cpu_ms_frame']['main']-1) for i in range(0,16,2)]
mean=statistics.mean(pairs);sd=statistics.stdev(pairs);ci=[mean-2.364624251*sd/math.sqrt(8),mean+2.364624251*sd/math.sqrt(8)]
assert abs(mean-metrics['paired_mean_percent'])<1e-10
assert all(abs(x-y)<0.001 for x,y in zip(ci,metrics['paired_95CI_percent']))
assert ci[0]<0<ci[1] and evaluation['conclusion']=='NULL_OR_NOT_ABOVE_VARIATION' and not evaluation['optimization_accepted']
verdict={'task':'T2838','closes_pending_review':'T2828','status':'PASS_LIMITED_REVIEW_NULL_RESULT','reviewed_commit':COMMIT,'remote':remote,'evaluation_sha256':sha(ROOT/'evaluation.json'),'identity_sha256':sha(ROOT/'identity.json'),'published_evaluation_blob_sha256':hashlib.sha256(git('show',COMMIT+':metadata/tasks/T2825/evaluation.json')).hexdigest(),'published_comparison':'evaluation/identity equal published blobs after CRLF-to-LF normalization; artifact checks use exact raw bytes','artifacts_verified':len(identity['artifacts']),'recovery_sha256':sha(ROOT/'recovery-t2831.json'),'recovery_preserved_hashes_verified':len(recovery['preserved_valid_file_hashes']),'recovery':'Runs 0..8 unchanged; incomplete run9 preserved separately; completed run9..15 included. No synthetic window used.','windows':16,'pairs':8,'seconds_range':[min(w['seconds'] for w in windows),max(w['seconds'] for w in windows)],'principal_paired_mean_percent':mean,'principal_paired_95CI_percent':metrics['paired_95CI_percent'],'principal_paired_sd_points':sd,'conclusion':'NULL: effect does not exceed variation; no candidate composition or NRO.','limits':evaluation['limits']+['Artifact integrity and existing reductions reviewed; no measurements, functional banks or new certifications executed. Inherited source/object provenance remains partial.'],'pending_gates':'Conditional SIMD negative exclusivity, both Thor atomic branches and Switch ELF bridge certification are not newly certified by this review and are not requested after null result.','integration':'None; runtime/renderer untouched.'}
print(json.dumps(verdict,indent=2))
