import argparse,datetime,hashlib,json,shutil,subprocess
from pathlib import Path
from analyze import sha
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args();w=a.out.resolve();repo=a.repo.resolve();src=Path(__file__).resolve().parent
pr=json.loads((w/'preregistration.json').read_text());summary=json.loads((w/'summary.json').read_text())
for path,digest in pr['pins'].items():assert sha(path)==digest,path
assert not (w/'receipt.json').exists()
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=no'],text=True).strip()
(w/'sources').mkdir()
for f in src.iterdir():
 if f.is_file() and f.suffix in ['.c','.py']:shutil.copyfile(f,w/'sources'/f.name)
files={str(f.relative_to(w)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(w.rglob('*')) if f.is_file() and f.name not in ['receipt.json','manifest.sha256.json']}
(w/'manifest.sha256.json').write_text(json.dumps(files,indent=2)+'\n')
receipt=dict(commit=commit,branch=subprocess.check_output(['git','-C',str(repo),'branch','--show-current'],text=True).strip(),time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),control_sha256=pr['binary_sha256'],preregistration_sha256=sha(w/'preregistration.json'),policy_sha256=pr['policy_sha256'],manifest_sha256=sha(w/'manifest.sha256.json'),artifacts=len(files),functional_passes=summary['functional_passes'],verdict=summary['verdict'],metrics=summary['metrics'],work_pairs=summary['work_pairs'],strict_signature_statuses=summary['strict_signature_statuses'],cpu_improvement_claimed=False,c_free_after=shutil.disk_usage('/mnt/c').free,reproduce=['python3 tests/t976/frame/build_observer.py --out NEW_OUTPUT','adb -s ff1a3e43 push NEW_OUTPUT/frame-snapshot /data/local/tmp/me1-bank/frame-snapshot','adb -s ff1a3e43 shell chmod 755 /data/local/tmp/me1-bank/frame-snapshot','python3 tests/t976/frame/freeze.py --out NEW_OUTPUT','python3 tests/t976/frame/batch.py --out NEW_OUTPUT','python3 tests/t976/frame/report.py --out NEW_OUTPUT'],audit='Check all manifest file sizes/SHA256; rerun report.py offline against unchanged frozen sources and preserved raw captures. Existing exact control, game tree and recovered receipts are required; no new game transfer.')
(w/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('SEALED',commit,len(files),receipt['verdict'])
