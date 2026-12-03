"""Validate complete eight-pair evidence; no optimization acceptance under DVFS."""
from pathlib import Path
import hashlib,json,subprocess,statistics,re,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2597-thor-tree');D=W/'metadata/tasks/T2597';D.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
summary=json.loads((O/'summary.json').read_text());windows=json.loads((O/'windows.json').read_text());assert len(windows)==16
runs=[];envs=[]
for i in range(16):
 mode='on' if i%2 else 'off';d=O/('pair-run-'+str(i)+'-'+mode);r=json.loads((d/'result.json').read_text());assert r['failure'] is None
 records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};a,b=by['window-1-start'],by['window-1-end']
 assert all(x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'for x in records)
 delta={k:b['tree'][k]-a['tree'][k] for k in a['tree'] if k!='targets'}
 assert delta['t2597_child_entries']>0
 if mode=='on':assert delta['t2597_c_child_entries']>0
 else:assert not delta['t2597_c_child_entries'] and not delta['t2597_c_entries']
 clocks=[json.loads(l)for l in (d/'clocks.jsonl').read_text().splitlines()];assert len(clocks)>5
 observed={}
 for c in clocks:
  for policy,value in re.findall(r'CPU:([^\n]+)\n(\d+)',c['observed']):observed.setdefault(policy,[]).append(int(value))
 assert len(observed)==3
 observed={k:dict(min=min(v),max=max(v),median=statistics.median(v),samples=len(v))for k,v in observed.items()}
 text=(d/'run.sh').read_text();tokens=__import__('shlex').split(next(l for l in text.splitlines()if l.startswith('env -i ')))
 env={t.split('=',1)[0]:t.split('=',1)[1]for t in tokens if '='in t and not t.startswith('>')}
 for key in ['ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES']:env.pop(key,None)
 envs.append(env)
 runs.append(dict(index=i,mode=mode,root=str(d),binary=r['binary'],window=windows[i],clock_khz=observed,tree_delta=delta,targets=b['tree'].get('targets',[]),trace_capacity=4096,raw={n:sha(d/n)for n in ['snapshots.jsonl','clocks.jsonl','startup-proof.json','launch-manifest.json','measure.py','run.py','run.sh']}))
assert all(x==envs[0]for x in envs)
composition={}
for mode in ['off','on']:
 d=O/mode;receipt=json.loads((d/'receipt.json').read_text());assert sha(d/'thor.elf')==receipt['binary_sha256']
 receipt['artifacts']={n:dict(sha256=sha(d/n),bytes=(d/n).stat().st_size)for n in ['thor.elf','thor.map','code_386.s','code_245.s','code_386.o','code_245.o']};composition[mode]=receipt
assert composition['off']['production_sha256']==composition['on']['production_sha256']==sha(O/'production.o')
assert json.loads((O/'off/symbols.json').read_text())==json.loads((O/'on/symbols.json').read_text())
assert sha(O/'off/code_245.o')==sha(O/'on/code_245.o')
assert (O/'off/code_386.s').read_text().replace('t2597_enabled: .word 0','t2597_enabled: .word 1')==(O/'on/code_386.s').read_text()
q=json.loads((O/'qemu-receipt.json').read_text());assert q['status']=='PASS'
generated={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['adapter.S','bridge.S','production.o','adapter.o','bridge.o','commands.json']}
assert sha(O/'production.o')==sha(Path('V:/masseffect/me1-sw2/out/t2581-calls-02/production.o'))
for mode in ['off','on']:
 vals=[next(x['cpu_percent'] for x in w['threads'].values() if x['role']=='main')for w in windows if w['mode']==mode];med=statistics.median(vals);summary[mode]['main_cpu_percent']=dict(median=med,mean=statistics.mean(vals),sd=statistics.stdev(vals),min=min(vals),max=max(vals),mad=statistics.median(abs(x-med)for x in vals))
paired=summary['paired_flip_delta_percent'];summary['paired_flip_delta_median_percent']=statistics.median(paired);summary['paired_flip_delta_mad_percent']=statistics.median(abs(x-statistics.median(paired)) for x in paired)
summary['median_main_cpu_delta_percent']=100*(summary['on']['main_cpu_ms_frame']['median']/summary['off']['main_cpu_ms_frame']['median']-1)
result=dict(task='T2597',status='MEASURED_DVFS_NOT_OPTIMIZATION_ACCEPTANCE',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),common_environment=envs[0],runs=runs,summary=summary,composition=composition,generated=generated,generator_commit='9e8bafe5',qemu=q,limits=['SubmitFlip requests/s in the Thor CPU bank, not rendered FPS or Switch gain.','DVFS allowed by decision828; sampled policy frequencies do not establish executing-core residency or fixed clocks.','Compare medians, SD, range, CV and paired deltas; no gain accepted from this observational comparison.','OFF executes preserved original ARM bodies behind the same selector; the original F4 ELF remains intact.','C object is the exact production T2581 object, with selector/counter/dispatch telemetry overhead on both builds.','Guest C child entries are counted; direct C-to-C child calls bypass its adapter. Counters aggregate all threads and do not attribute invocations to the main TID.','Parent/indirect/HLE execution claims are limited to counters/targets actually observed; zero is unexercised, not validated.','At most the first4096 indirect destinations are recorded; a larger count means incomplete target coverage.','Semantic restoration witnesses and QEMU equivalence do not establish graphic correctness.','Inherited F4 objects retained by hash; historical source-to-object provenance gaps remain.','Reused harness result labels mention AF/F3/T2328; selected binary hashes, maps and counters identify T2597 F4, not those legacy labels.','No corpus expansion, NRO or FTP.'],space_free={p:shutil.disk_usage(p).free for p in ['C:/','V:/']})
(D/'result.json').write_text(json.dumps(result,indent=2)+'\n');(O/'final-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
