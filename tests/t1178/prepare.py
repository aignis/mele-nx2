"""Freeze existing HLE executables and T1169 policy without deploying or running."""
from pathlib import Path
import argparse,datetime,hashlib,json,shutil
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=Path('/mnt/v/masseffect/me1-sw2/out/thor-frame-aa-20261129');pr=json.loads((old/'preregistration.json').read_text())
gate=R.parents[1]/'out/t1178/build-case/build.json';g=json.loads(gate.read_text());variants={}
for label,v in g['variants'].items():
 assert sha(v['binary'])==v['sha256']
 variants[label]=dict(binary=v['binary'],sha256=v['sha256'],manifest=str(gate),remote='/data/local/tmp/me1-bank/lift-host-t1178-case-'+label)
nro=Path('/mnt/v/masseffect/me1-sw2/out/t1173-hle/100-hle-indexed-ME1.nro');assert sha(nro)=='a33cf31b728c31f7c9eed7e64c6f1dd386714fde4ebf7af627278d0f1fd3733a'
shutil.copyfile(old/'frame-snapshot',w/'frame-snapshot')
refs=[gate,old/'receipt.json',old/'preregistration.json',nro]+list(R.glob('*.py'))+list(R.glob('*.c'))
pr.update(task='T1178 (despacho HLE en Thor)',time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),variants=variants,binary_sha256=variants['control']['sha256'],pins={str(f):sha(f) for f in refs},c_free_before=shutil.disk_usage('/mnt/c').free)
assert pr['environment']['ME1_FAST_HLE']=='1' and pr['environment']['ME1_FAST_TIER2']=='0' and pr['environment']['T84_MODE']=='passive'
pr['limits'] += ['Fresh control84 AA required before eight AB/BA alternating candidate100 pairs; inherited 72 calibration is historical only.','Selection requires reduction >= max(15%,3*new AA noise), functional gate and explicit work review. Different work prohibits claiming equivalent-work savings.','Exact100 NRO retained. Native VC mock and silent audio do not validate Switch renderer, physical OOM recovery or Switch performance.']
(w/'preregistration.json').write_text(json.dumps(pr,indent=2)+'\n')
print(w)
