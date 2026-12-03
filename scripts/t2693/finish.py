"""Validate complete eight-pair evidence; no optimization acceptance under DVFS."""
from pathlib import Path
import hashlib,json,subprocess,statistics,re,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2693-final');D=W/'metadata/tasks/T2693';D.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
if not (O/'local-profile.json').exists():subprocess.run([__import__('sys').executable,str(Path(__file__).with_name('local.py'))],check=True)
summary=json.loads((O/'summary.json').read_text());windows=json.loads((O/'windows.json').read_text());assert len(windows)==16
runs=[];envs=[]
for i in range(16):
 mode='on' if i%2 else 'off';d=O/('pair-run-'+str(i)+'-'+mode);r=json.loads((d/'result.json').read_text());assert r['failure'] is None
 records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};a,b=by['window-1-start'],by['window-1-end']
 assert all(x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'for x in records)
 delta={k:b['tree'][k]-a['tree'][k] for k in a['tree'] if k!='targets'}
 exposure_complete=delta['t2693_child_entries']>0 and delta['t2693_entries']>0
 if mode=='on':exposure_complete=exposure_complete and delta['t2693_c_child_entries']>0 and delta['t2693_c_entries']>0
 else:assert not delta['t2693_c_child_entries'] and not delta['t2693_c_entries']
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
 runs.append(dict(exposure_complete=exposure_complete,index=i,mode=mode,root=str(d),binary=r['binary'],window=windows[i],clock_khz=observed,tree_delta=delta,targets=b['tree'].get('targets',[]),trace_capacity=4096,raw={n:sha(d/n)for n in ['snapshots.jsonl','clocks.jsonl','startup-proof.json','launch-manifest.json','measure.py','run.py','run.sh']}))
assert all(x==envs[0]for x in envs)
composition={}
for mode in ['off','on']:
 d=O/mode;receipt=json.loads((d/'receipt.json').read_text());assert sha(d/'thor.elf')==receipt['binary_sha256']
 receipt['artifacts']={n:dict(sha256=sha(d/n),bytes=(d/n).stat().st_size)for n in ['thor.elf','thor.map','code_451.s','code_149.s','code_451.o','code_149.o']};composition[mode]=receipt
assert composition['off']['production_sha256']==composition['on']['production_sha256']==sha(O/'production.o')
assert json.loads((O/'off/symbols.json').read_text())==json.loads((O/'on/symbols.json').read_text())
assert sha(O/'off/code_149.o')==sha(O/'on/code_149.o')
assert (O/'off/code_451.s').read_text().replace('t2693_enabled: .word 0','t2693_enabled: .word 1')==(O/'on/code_451.s').read_text()
q=json.loads((O/'qemu-receipt.json').read_text());assert q['status']=='PASS'
generated={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['adapter.S','bridge.S','production.o','adapter.o','bridge.o','commands.json']}
assert json.loads((O/'accepted-base.json').read_text())['source_object_link_verified']
for mode in ['off','on']:
 vals=[next(x['cpu_percent'] for x in w['threads'].values() if x['role']=='main')for w in windows if w['mode']==mode];med=statistics.median(vals);summary[mode]['main_cpu_percent']=dict(median=med,mean=statistics.mean(vals),sd=statistics.stdev(vals),min=min(vals),max=max(vals),mad=statistics.median(abs(x-med)for x in vals))
paired=summary['paired_flip_delta_percent'];summary['paired_flip_delta_median_percent']=statistics.median(paired);summary['paired_flip_delta_mad_percent']=statistics.median(abs(x-statistics.median(paired)) for x in paired)
summary['median_main_cpu_delta_percent']=100*(summary['on']['main_cpu_ms_frame']['median']/summary['off']['main_cpu_ms_frame']['median']-1)
accepted=json.loads((O/'accepted-base.json').read_text())
result=dict(effective_execution_of_both_in_all_windows=all(x['exposure_complete']for x in runs),local_profile=json.loads((O/'local-profile.json').read_text()),accepted_base=accepted,task='T2693',status='MEASURED_DVFS_NOT_OPTIMIZATION_ACCEPTANCE',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),common_environment=envs[0],runs=runs,summary=summary,composition=composition,generated=generated,generator_commit='b59188c2',qemu=q,limits=['SubmitFlip requests/s in the Thor CPU bank, not rendered FPS or Switch gain.','DVFS allowed by decision828; sampled policy frequencies do not establish executing-core residency or fixed clocks.','Compare medians, SD, range, CV and paired deltas; no gain accepted from this observational comparison.','OFF executes preserved original ARM bodies behind the same selector; the original F4 ELF remains intact.','C objects are the exact T2548/T2686 production objects combined by ld -r; selector/counter telemetry in both builds.','Entries and C entries for both leaves are counted; counters aggregate all threads and do not attribute invocations to the main TID.','Both leaf guest and C counters must advance in every selected ON window; no C executes in OFF.','At most the first4096 indirect destinations are recorded; a larger count means incomplete target coverage.','Semantic restoration witnesses and QEMU equivalence do not establish graphic correctness.','Inherited F4 objects retained by hash; historical source-to-object provenance gaps remain.','Reused harness result labels mention AF/F3/T2328; selected binary hashes, maps and counters identify T2693 F4, not those legacy labels.','No corpus expansion, NRO or FTP.'],space_free={p:shutil.disk_usage(p).free for p in ['C:/','V:/']})
(D/'result.json').write_text(json.dumps(result,indent=2)+'\n');(O/'final-summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
