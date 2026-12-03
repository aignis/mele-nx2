from pathlib import Path
import hashlib,json,subprocess,statistics as st,re,shutil
W=Path.cwd();O=Path('V:/masseffect/me1-sw2/out/t2625-math');D=W/'metadata/tasks/T2625';D.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
summary=json.loads((O/'summary.json').read_text());windows=json.loads((O/'windows.json').read_text());assert len(windows)==16
ops=json.loads(subprocess.check_output(['git','show','f68da6bc:scripts/t2592/operations.json'],text=True));runs=[];samples={};clocks={}
for i in range(16):
 mode='on'if i%2 else 'off';d=O/('pair-run-'+str(i)+'-'+mode);r=json.loads((d/'result.json').read_text());assert r['failure'] is None
 snaps=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];assert all(x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'for x in snaps)
 report=(d/'perf-report.txt').read_text();hits=[l.strip()for l in report.splitlines()if 'me1_math_'in l or any(re.search(r'\b'+re.escape(n)+r'\b',l)for n in ops.values())];samples[str(i)]=hits
 env={}
 for c in [json.loads(l)for l in (d/'clocks.jsonl').read_text().splitlines()]:
  for policy,value in re.findall(r'CPU:([^\n]+)\n(\d+)',c['observed']):env.setdefault(policy,[]).append(int(value))
 clocks[str(i)]={p:dict(min=min(v),max=max(v),median=st.median(v),samples=len(v))for p,v in env.items()}
 runs.append(dict(run=i,mode=mode,binary=r['binary'],window=windows[i],clock_khz=clocks[str(i)],sampled_math_symbols=hits,evidence={str(p.relative_to(O)):sha(p)for p in d.iterdir()if p.is_file()}))
paired={}
for key in ['submitflip_s','main_cpu_ms_frame']:
 vals=[100*((windows[i+1]['submitflip_s']if key=='submitflip_s'else windows[i+1]['cpu_ms_frame']['main'])/(windows[i]['submitflip_s']if key=='submitflip_s'else windows[i]['cpu_ms_frame']['main'])-1)for i in range(0,16,2)]
 med=st.median(vals);paired[key]=dict(values=vals,mean=st.mean(vals),median=med,sd=st.stdev(vals),mad=st.median(abs(x-med)for x in vals),min=min(vals),max=max(vals))
x=dict(task='T2625',status='MEASURED_DVFS_PARTIAL_COVERAGE_NOT_ACCEPTED',candidate_commit='f68da6bcc1583052846486a51474c2425d3670df',binary_unchanged=True,protocol='Eight alternating OFF/ON pairs; typed Normandy same transform, 30s stabilization +60s measured; simpleperf 99Hz both modes',summary=summary,paired=paired,runs=runs,coverage=dict(operations=ops,per_id_counts=None,executed_aggregate='me1_math_dispatch_op sampled',unexecuted_ids=None,limitation='No per-ID counters in immutable candidate; sampled common dispatcher cannot identify its operation argument. Absence of samples is not zero execution; 57/57 coverage not established.'),limits=['DVFS; policy clocks are observations, not executing-core residency or fixed clocks','SubmitFlip requests/s in CPU bank, not rendered FPS/Switch improvement','CPU reduction below plan threshold30%; no optimization acceptance','Samples collected equally in OFF and ON; sampling overhead present','No NRO or FTP'],space_free={p:shutil.disk_usage(p).free for p in ['C:/','V:/']})
(D/'result.json').write_text(json.dumps(x,indent=2)+'\n');(O/'final-result.json').write_text(json.dumps(x,indent=2)+'\n');print(json.dumps(paired))
