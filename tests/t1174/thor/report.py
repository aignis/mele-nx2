"""Collect retained evidence, including incomplete or rejected comparisons."""
from pathlib import Path
import json,hashlib,statistics,math,subprocess,re
T=Path(__file__).resolve().parent;R=T.parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1174/thor-batch2')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
remote={l.split()[-1].split('/')[-1]:l.split()[0] for l in (W/'identity.json').read_text().splitlines()}
for n,h in remote.items():assert sha(W/n)==h,n
records=[]
for label in ['off','core','prefix']:
 d=W/label
 if not d.exists():records.append(dict(comparison=label,status='NOT_RUN'));continue
 rows=[json.loads(p.read_text()) for p in sorted(d.glob('*-analysis.json'))];aa=[r for r in rows if r['run'].startswith('aa')]
 metrics={k:__import__('analyze').summary([r[k] for r in aa]) for k in ['main_cpu_seconds','process_cpu_seconds','wall_seconds']}
 combined=json.loads((d/'comparison.json').read_text()) if (d/'comparison.json').exists() else None
 configs=[]
 for r in rows:
  lines=(d/r['run']/'device/startup.log').read_text().splitlines();configs.append(dict(run=r['run'],selection=[l for l in lines if l.startswith(('CPU_ACCESS ','CPU_REGIONS ','CPU_CORE '))]))
 records.append(dict(comparison=label,status='COMPLETE' if combined else 'INCOMPLETE',functional_runs=sum(r['functional'] for r in rows),aa=metrics,result=combined,configurations=configs,snapshot_limit_violations=[r['run'] for r in rows if not r['snapshot_within_limits']],failures={p.name:p.read_text() for p in d.glob('failure*')}))
package=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7/receipt.json')
out=dict(task='T1174 (medici?n lote congelado)',commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),branch='e1/t1174-thor-measure',package_sha256=sha(package),package_commit=json.loads(package.read_text())['commit'],bank_commit='85863e1b',native_validation=json.loads((W/'native-validation.json').read_text()),native_runs=json.loads((W/'native.json').read_text()),identities=remote,comparisons=records,selection=False,limits=['Local core timing is not game performance.','Publication executable has a historical hardware=QEMU literal; invocation and remote hashes establish actual native Thor execution.','Native bank reference is T1178 control84 adaptation; original84 Switch NRO remains intact and untested.','No equivalent CPU work proof or transfer to Switch is claimed. No FTP or Switch run.'],scripts={p.name:sha(p) for p in T.glob('*') if p.is_file()})
(W/'receipt.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(dict(commit=out['commit'],comparisons=[{k:v for k,v in x.items() if k not in ['configurations']} for x in records]),indent=2))
