from pathlib import Path
import shutil,json,hashlib,subprocess
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;W=Path('/mnt/v/masseffect/me1-sw2/out/t1198/time');D=W/'delivery';D.mkdir(exist_ok=True)
for p in T.iterdir():
 if p.is_file():shutil.copy2(p,D/p.name)
for name,source in [('build',R/'out/t1198/time-build'),('bridge',R/'out/t1198/time-verify'),('model',R/'out/t1198/time-model'),('analysis-test',R/'out/t1198/time-analysis-test')]:
 shutil.copytree(source,D/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('time-*.bin'))
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_139.s');shutil.copyfile(source,D/'original-code_139.s')
ref=Path('/mnt/v/masseffect/me1-sw2/out/t1198/analysis.json');shutil.copyfile(ref,D/'prior-poll-analysis.json')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
paths=list(D.rglob('*'))+[p for p in W.iterdir() if p.is_file() and p.name not in ['receipt.json','verification.log']]
for run in ['r01','d08','d09','r03']:paths+=list((W/run).rglob('*'))
artifacts={str(p.relative_to(W)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths if p.is_file()}
receipt={'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'branch':'e1/t1198-poll-time','parent':'c0d72041ece786b015b12183f9e977c338dfc9a3','reference':'84 f3d2e32a, bank 85863e1b','retained_nonfinal_attempts':['d01 capacity failure','d03 unrelated whole-function marks capacity failure','d05 and d07 schema2 exploratory','d06 prevented by serial guard; no guest launched','r02 supplemental exact reference'],'artifacts':artifacts}
(W/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PACKAGED',len(artifacts),'files',sum(v['bytes'] for v in artifacts.values()),'bytes')
