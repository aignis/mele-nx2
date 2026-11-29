from pathlib import Path
import sys,json,subprocess,hashlib,re,statistics,shutil
R=Path(__file__).resolve().parents[2];B=Path(sys.argv[1]).resolve();D=Path(sys.argv[2]).resolve();O=D.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
run_receipt=json.loads((D/'runs.json').read_text());assert len(run_receipt)==11 and all(r['returncode']==0 for r in run_receipt)
audit=json.loads((B/'site-audit.json').read_text());assert audit['status']=='PASS' and audit['sites']==23
P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');validator=(P/'sources/validate_results.py').read_text();assert sha(P/'sources/validate_results.py')==json.loads((P/'receipt.json').read_text())['artifacts']['sources/validate_results.py']
# Reuse every canonical consumed-field and binary/ordered-write check. Timing
# schema alone changes from eight TIMING rounds to COMPARE (or verify-only).
lines=validator.splitlines();omit=[l for l in lines if l.startswith('assert len(re.findall') and 'TIMING round=' in l];assert len(omit)==1
validator='\n'.join(l for l in lines if l not in omit)
canonical=[];comparisons=[]
for name in ['verify','dmb','acquire','fallback']+['compare-'+str(i) for i in range(4)]:
 text=(D/(name+'.log')).read_text();assert 'real=32 mutations=4096 covered=186/186' in text
 v=subprocess.run(['python3','-c',validator,str(D/name)],capture_output=True,text=True,check=True);validation=json.loads(v.stdout);assert validation['status']=='PASS' and not validation['physical'];canonical.append(dict(name=name,validation=validation))
 cap=re.search(r'CAPABILITY hwcap=([0-9a-f]+) lrcpc=(\d+)',text);assert cap and int(cap[1],16)&(1<<15) and cap[2]=='1'
 if name=='fallback':assert 'rcpc=0 frozen_before_tests=1' in text
 else:assert 'rcpc=1 frozen_before_tests=1' in text
 if not name.startswith('compare-'):continue
 rows=[]
 for line in text.splitlines():
  if line.startswith('COMPARE '):rows.append({k:(int(v) if v.lstrip('-').isdigit() else v) for k,v in (x.split('=',1) for x in line.split()[1:])})
 assert len(rows)==144 and [r['round'] for r in rows]==list(range(144))
 assert all(r['calls_per_path']==4096 and r['mask']==rows[0]['mask'] and r['mask']>0 and r['mask']&(r['mask']-1)==0 and r['cpu_before']==r['cpu_after']==rows[0]['cpu_before'] and r['mask']==1<<r['cpu_before'] and r['freq_before_khz']>0 and r['freq_after_khz']>0 for r in rows)
 measured=[r for r in rows if r['phase']=='measure'];assert len(measured)==16 and [r['round'] for r in measured]==list(range(128,144))
 stats={}
 for a,b in [('candidate','current'),('candidate','arm'),('current','arm')]:
  ratios=[r[a+'_ns']/r[b+'_ns'] for r in measured];stats[a+'/'+b]=dict(median=statistics.median(ratios),minimum=min(ratios),maximum=max(ratios),cv=statistics.stdev(ratios)/statistics.mean(ratios))
 per_call={p:statistics.median(r[p+'_ns']/r['calls_per_path'] for r in measured) for p in ['arm','current','candidate']}
 comparisons.append(dict(name=name,stats=stats,median_ns_per_call=per_call,affinity_mask=rows[0]['mask'],cpu=rows[0]['cpu_before'],measured_frequency_khz=sorted(set(r[k] for r in measured for k in ['freq_before_khz','freq_after_khz'])),warmup_wall_seconds=sum(r['wall_ns'] for r in rows[:128])/1e9,measured_wall_seconds=sum(r['wall_ns'] for r in measured)/1e9,rounds=rows))
stress=[]
for name in ['stress','stress-acquire','stress-fallback']:
 text=(D/(name+'.log')).read_text();assert 'STRESS PASS' in text and 'errors=0 fallback_atomicity=NOT_GUARANTEED' in text
 pubs=[];tears=[];workers=[]
 for l in text.splitlines():
  if l.startswith(('PUBLICATION ','TEARING ','WORKER ')):
   row={k:(int(v) if v.isdigit() else v) for k,v in (x.split('=',1) for x in l.split()[1:])}
   (pubs if l.startswith('PUBLICATION ') else tears if l.startswith('TEARING ') else workers).append(row)
 assert len(pubs)==64 and all(r['handoffs']==25000 and r['errors']==0 for r in pubs)
 assert len(tears)==64 and all(r['reads']==250000 for r in tears)
 assert all(r['witnesses']==0 for r in tears if r['aligned'])
 assert len(workers)==256
 for i in range(0,len(workers),2):assert workers[i]['mask']!=workers[i+1]['mask']
 bypolicy={p:dict(unaligned_witnesses=sum(r['witnesses'] for r in tears if r['policy']==p and not r['aligned']),aligned_witnesses=sum(r['witnesses'] for r in tears if r['policy']==p and r['aligned'])) for p in [0,1]}
 stress.append(dict(name=name,publication_handoffs=sum(r['handoffs'] for r in pubs),tearing_reads=sum(r['reads'] for r in tears),policies=bypolicy,site_route_probes=23*128,guard_edge_probes=46,workers_distinct=True,tearing_cases=tears))
stress_revision=json.loads((D/'stress-recheck.json').read_text()) if (D/'stress-recheck.json').exists() else None
summary=dict(stress_revision=stress_revision,task='T1174',description='production-compatible C++ scalar batch',base='83ca8868 tooling; T1171 destination pending',status='PASS Thor-only experiment',scope='Actual C++ core and independent frozen access selector. Original ARM64, conservative DMB helper and non-access C++ semantics unchanged. Switch library retained as experimental; destination integration pending T1171.',model=dict(default='DMB;ARM64 original remains default',modes='0 DMB,1 baseline LDAR/STLR,2 capability-checked RCPC else LDAR/STLR',Switch='Capability query unavailable;rcpc request is recorded and becomes acquire.',preserved='Three fixed DMB loads,six stack DMB sites,all unaligned fallback paths; no unaligned non-tearing claim'),canonical_validation=canonical,validator_schema='Only old TIMING-count assertion removed; new complete 144-round schema verified separately; all binary roundtrips, consumed-field and ordered-write checks retained.',site_audit='site-audit.json',comparisons=comparisons,stress=stress,limits='Complete four-run local-core comparison, not game CPU/FPS. Frequencies are before/after round samples, not a locked-frequency guarantee; no run/round exclusions. Unaligned tearing witnessed in control and candidate, retained per case. Stress is necessary evidence, not a proof of full x86-TSO or unaligned atomicity.',recommendation='Retain as opt-in C++ port artifact. LDAR/STLR path has actual Switch-object replay coverage; no advantage over original ARM64 is established, so no performance promotion. Physical validation and T1171 destination pending.')
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for name in ['candidate.cpp','sites.json','build.json','build.log','site-audit.json','candidate.disasm','stress-build.json','stress-build.log','site-probes.cpp','probe.cpp','platform.o','candidate-core-raw.o','compare.elf','stress.elf']:shutil.copyfile(B/name,O/name)
print('CANONICAL PASS eight corpora; site audit PASS; stress PASS with inherited unaligned tearing recorded')
for r in comparisons:print(r['name'],'ns/call',r['median_ns_per_call'],'ratios',r['stats'],'frequency_khz',r['measured_frequency_khz'])
print('STRESS',[(s['name'],s['policies']) for s in stress])
