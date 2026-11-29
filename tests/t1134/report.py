from pathlib import Path
import sys,json,subprocess,hashlib,re,statistics,shutil
R=Path(__file__).resolve().parents[2];B=Path(sys.argv[1]).resolve();D=Path(sys.argv[2]).resolve();O=D.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
run_receipt=json.loads((D/'runs.json').read_text());assert len(run_receipt)==8 and all(r['returncode']==0 for r in run_receipt)
audit=json.loads((B/'site-audit.json').read_text());assert audit['status']=='PASS' and audit['sites']==23
P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');validator=(P/'sources/validate_results.py').read_text();assert sha(P/'sources/validate_results.py')==json.loads((P/'receipt.json').read_text())['artifacts']['sources/validate_results.py']
# Reuse every canonical consumed-field and binary/ordered-write check. Timing
# schema alone changes from eight TIMING rounds to COMPARE (or verify-only).
lines=validator.splitlines();omit=[l for l in lines if l.startswith('assert len(re.findall') and 'TIMING round=' in l];assert len(omit)==1
validator='\n'.join(l for l in lines if l not in omit)
canonical=[];comparisons=[]
for name in ['verify','fallback']+['compare-'+str(i) for i in range(4)]:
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
 assert all(r['calls_per_path']==4096 and r['mask']==32 and r['cpu_before']==5 and r['cpu_after']==5 and r['freq_before_khz']>0 and r['freq_after_khz']>0 for r in rows)
 measured=[r for r in rows if r['phase']=='measure'];assert len(measured)==16 and [r['round'] for r in measured]==list(range(128,144))
 stats={}
 for a,b in [('candidate','current'),('candidate','arm'),('current','arm')]:
  ratios=[r[a+'_ns']/r[b+'_ns'] for r in measured];stats[a+'/'+b]=dict(median=statistics.median(ratios),minimum=min(ratios),maximum=max(ratios),cv=statistics.stdev(ratios)/statistics.mean(ratios))
 per_call={p:statistics.median(r[p+'_ns']/r['calls_per_path'] for r in measured) for p in ['arm','current','candidate']}
 comparisons.append(dict(name=name,stats=stats,median_ns_per_call=per_call,affinity_mask=32,cpu=5,measured_frequency_khz=sorted(set(r[k] for r in measured for k in ['freq_before_khz','freq_after_khz'])),warmup_wall_seconds=sum(r['wall_ns'] for r in rows[:128])/1e9,measured_wall_seconds=sum(r['wall_ns'] for r in measured)/1e9,rounds=rows))
stress=[]
for name in ['stress','stress-fallback']:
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
summary=dict(stress_revision=stress_revision,task='T1134',description='ordered C++ accesses',base='79246b6a',status='PASS Thor-only experiment',scope='Only tests/t1134 changed. Original ARM64 translator, corpus and runtime unchanged. No NRO or Switch promotion.',model=dict(capability='HWCAP_LRCPC via getauxval at static initialization before main; const for lifetime. Disable-only environment control also frozen before tests; forced-capability-off verified.',fast='Natural alignment checked on actual host pointer. Eligible 1/4-byte loads use LDAPRB/LDAPR, 2/4-byte stores use STLRH/STLR. Same volatile ASM and memory clobber, no restrict/native atomic casts, no folding/widening.',preserved='All unaligned or capability-off accesses use original T1122 DMB fallback. Fixed DMB loads 0x6051a7,0x6051bf,0x60525d unchanged; six stack DMB sites retained. No LOCK/atomic RMW lowering changed.',justification='FEX ordinary scalar TSO mapping uses LRCPC loads and release stores, retaining half-barrier unaligned fallback. This core matches original acquire/release-eligible sites more conservatively: natural alignment only, plus original DMB paths and stronger baseline stack barriers. Normal cacheable guest arena only. Existing fallback orders memory but does not guarantee unaligned atomicity.',sources=['https://github.com/FEX-Emu/FEX/blob/main/FEXCore/docs/MemoryModelEmulation.md','https://fex-emu.com/Scourge-of-emulation/']),canonical_validation=canonical,validator_schema='Only old TIMING-count assertion removed; new complete 144-round schema verified separately; all binary roundtrips, consumed-field and ordered-write checks retained.',site_audit='site-audit.json',comparisons=comparisons,stress=stress,limits='Complete four-run local-core comparison, not game CPU/FPS. Frequencies are before/after round samples, not a locked-frequency guarantee; no run/round exclusions. Unaligned tearing witnessed in control and candidate, retained per case. Stress is necessary evidence, not a proof of full x86-TSO or unaligned atomicity.',recommendation='Retain as Thor-only ordered-lowering experiment. No Switch promotion or NRO in this task; review performance and inherited unaligned tearing limits before extending scope.')
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for name in ['candidate.cpp','sites.json','build.json','build.log','site-audit.json','candidate.disasm','stress-build.json','stress-build.log','site-probes.cpp','probe.cpp','platform.o','candidate-core-raw.o','compare.elf','stress.elf']:shutil.copyfile(B/name,O/name)
print('CANONICAL PASS six corpora; site audit PASS; stress PASS with inherited unaligned tearing recorded')
for r in comparisons:print(r['name'],'ns/call',r['median_ns_per_call'],'ratios',r['stats'],'frequency_khz',r['measured_frequency_khz'])
print('STRESS',[(s['name'],s['policies']) for s in stress])
