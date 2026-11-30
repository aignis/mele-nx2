from pathlib import Path
import subprocess,hashlib,json,shutil
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1198');P=W/'delivery';P.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True).strip()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
for source,dest in [(R/'tests/t1198',P/'sources'),(R/'out/t1198/verify',P/'verification'),(R/'out/t1198/build',P/'build')]:
 shutil.copytree(source,dest,dirs_exist_ok=True)
for name in ['capture01','capture02']:
 src=R/'out/t1198'/('build-'+name)
 # First version retained including exact diagnostic payload and generated bridge.
 shutil.copytree(src,P/('build-'+name),dirs_exist_ok=True)
original=Path('/home/icasula/e2-t1178-hle-thor/out/t1178/build-case/build.json');v=json.loads(original.read_text())['variants']['control'];assert sha(v['binary'])==v['sha256']=='35262cc24ac6d87fe4972916b41828b26f89ed3a4a46c6411482938bf91e1337'
shutil.copyfile(original,P/'reference-build.json')
for source in ['plan.json','conclusions.json']:
 shutil.copyfile(W.parent/'t1189'/source,P/('t1189-'+source))
j=json.loads((W/'analysis.json').read_text());assert len(j['runs'])==3 and j['runs'][-1]['positive_records']>0
for run in j['runs']:
 assert not run['unpaired_enters'] and not run['unpaired_leaves'];assert run['functional_30'] and run['functional_150'] and run['sealed'];assert run['positive_range_consistency']
receipt=dict(commit=commit,branch='e1/t1198-poll-trace',reference84='f3d2e32abe4d41d9b773c97bcdeef722beaf7c57',adapter='85863e1b',reference_bank_sha256=v['sha256'],production_changed=False,wait_or_response_policy_changed=False,FTP=False,performance_comparison=False,artifacts={str(p.relative_to(W)):sha(p) for p in sorted(W.rglob('*')) if p.is_file() and p.name not in ['receipt.json','verification.log']})
(W/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('SEALED',commit,len(receipt['artifacts']))
