"""Promote compact reproducible measurement receipt; preserve raw evidence in out."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2555-thor-c-emitter');D=W/'metadata/tasks/T2555';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
summary=json.loads((O/'summary.json').read_text());windows=json.loads((O/'windows.json').read_text())
for mode in ['off','on']:
 vals=[next(x['cpu_percent']for x in r['threads'].values()if x['role']=='main')for r in windows if r['mode']==mode]
 summary[mode]['main_cpu_percent']=dict(mean=__import__('statistics').mean(vals),sd=__import__('statistics').stdev(vals),min=min(vals),max=max(vals))
summary['paired_submitflip_delta_percent']=[100*(windows[i+1]['submitflip_s']/windows[i]['submitflip_s']-1)for i in [0,2,4]]
summary['delta_main_cpu_percent']=100*(summary['on']['main_cpu_ms_frame']['mean']/summary['off']['main_cpu_ms_frame']['mean']-1)
runs=[]
for i in range(6):
 mode='on' if i%2 else 'off';d=O/('run-'+str(i)+'-'+mode);r=json.loads((d/'result.json').read_text());assert r['failure'] is None
 snaps=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];assert all(x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'for x in snaps)
 runs.append(dict(index=i,mode=mode,root=str(d),binary=r['binary'],typed_status=r['status'],raw={n:sha(d/n)for n in ['snapshots.jsonl','startup-proof.json','run.stdout','run.stderr','launch-manifest.json','measure.py','run.py','run.sh']},window=windows[i]))
for mode in ['off','on']:
 d=O/mode;receipt=json.loads((d/'receipt.json').read_text())
 for name,h in {**receipt['inputs'],**receipt['objects']}.items():assert sha(d/name)==h,(mode,name)
 receipt['final_artifacts']={name:dict(sha256=sha(d/name),bytes=(d/name).stat().st_size)for name in ['thor.elf','thor.map','code_451.s','core.cpp','adapter.S']}
 (d/'receipt.json').write_text(json.dumps(receipt,indent=2))
assert sha(Path('V:/masseffect/me1-sw2/out/t2438-f4-thor/thor.elf'))=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
actual_env=[]
for run in runs:
 text=(Path(run['root'])/'run.sh').read_text();tokens=__import__('shlex').split(next(l for l in text.splitlines()if l.startswith('env -i ')))
 env={t.split('=',1)[0]:t.split('=',1)[1]for t in tokens if '='in t and not t.startswith('>')}
 for key in ['ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES']:env.pop(key,None)
 actual_env.append(env)
assert all(x==actual_env[0]for x in actual_env)
result=dict(task='T2555',status='MEASURED_NOT_OPTIMIZATION_ACCEPTANCE',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),common_actual_environment=actual_env[0],source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),summary=summary,runs=runs,composition={mode:json.loads((O/mode/'receipt.json').read_text()) for mode in ['off','on']},probe_checks={mode:json.loads((O/mode/'probe-check.json').read_text())for mode in ['off','on']},reproduce=['wsl -d Ubuntu -- python3 scripts/t2555/compose.py','python scripts/t2555/check-probes.py','python scripts/t2555/prepare-runs.py','python scripts/t2555/run.py','python scripts/t2555/finish.py'],reference=dict(path='out/t2438-f4-thor/thor.elf',sha256='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',restoration='Unmodified ELF preserved; all OFF runs exercise original leaf behind selector'),microcost=None,limits=['SubmitFlip requests/s in Thor CPU bank, not rendered FPS or Switch gain.','OFF includes selector gate cost; comparison isolates selector state over same function and bridge, not zero-overhead F4.','Inherited F4 objects conserved by hash, source-to-object provenance gaps retained.','Typed functional witnesses and prior QEMU equivalence; no graphics coverage and no runtime per-leaf call counter.','Android DVFS/thermal state not pinned; sequential OFF/ON alternation reduces but does not eliminate temporal confounding.','Historical 42/9290 self samples (0.4521%) are ranking evidence only, not a speedup or acceptance.','No microcost timing bank available; not inferred from whole-game data.','No NRO, FTP, expansion to 135cb60, or optimization acceptance.'],space_free={p:shutil.disk_usage(p).free for p in ['C:/','V:/']})
(D/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(summary,indent=2))
