from pathlib import Path
import json,statistics,hashlib,subprocess,re,shutil
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2');O=W/'out/t1130';D=O/'thor-cpu5-01';B=R/'out/t1130-build03'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
results=[]
for i in [0,1]:
 log=D/('run-'+str(i)+'.log');text=log.read_text();assert 'RESULT PASS real=32 mutations=4096 covered=186/186' in text
 assert len(re.findall(r'^VERIFY case=.*real=PASS mutations=128 ordered_writes=PASS roundtrip=PASS$',text,re.M))==32
 rows=[]
 for line in text.splitlines():
  if line.startswith('COMPARE '):rows.append({k:(int(v) if v.isdigit() else v) for k,v in (x.split('=',1) for x in line.split()[1:])})
 assert len(rows)==80 and [r['round'] for r in rows]==list(range(80))
 assert all(r['calls_per_path']==4096 for r in rows)
 measured=[r for r in rows if r['phase']=='measure'];assert len(measured)==16 and all(r['round']>=64 for r in measured)
 assert len([r for r in rows if r['phase']=='warm'])==64
 stats={}
 for numerator,denominator in [('old','arm'),('barrier','arm'),('gate','arm'),('prod','arm'),('barrier','old'),('gate','old'),('prod','barrier')]:
  ratios=[r[numerator+'_ns']/r[denominator+'_ns'] for r in measured]
  stats[numerator+'/'+denominator]=dict(median=statistics.median(ratios),minimum=min(ratios),maximum=max(ratios),cv=statistics.stdev(ratios)/statistics.mean(ratios))
 results.append(dict(run=i,log_sha256=sha(log),stats=stats,all_rounds=rows,warmup_wall_seconds=sum(r['wall_ns'] for r in rows[:64])/1e9,measured_wall_seconds=sum(r['wall_ns'] for r in measured)/1e9))
# Exact adapter/source comparison, not inference from timings.
P=W/'out/t1117/inputs';N=W/'out/t1122/79246b6a'
adapter=(P/'f_adapter.s').read_text().replace('t1111_f_guest_entry','lift_cpp_core_guest_entry').replace('t1111_f_cpp_core','lift_cpp_core_605120').replace('t1111_f_context','_recomp_guest_context_v2')
assert adapter==(R/'runtime/switch/source/lift_cpp_core_adapter.S').read_text()
cpp=(P/'core.cpp').read_text().replace('#include "model.h"','#include "lift_cpp_core_model.h"').replace('cpp_core(', 'lift_cpp_core_605120(')
assert (R/'runtime/switch/source/lift_cpp_core.cpp').read_text().split('\n',1)[1]==cpp
stats={}
for name,base in [('old',P),('prod',N)]:
 obj=base/'switch/f_core.o';disasm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d',str(obj)],text=True)
 (B/(name+'-core.disasm')).write_text(disasm)
 ops=re.findall(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+(\w+)',disasm,re.M)
 stats[name]=dict(instructions=len(ops),dmb=ops.count('dmb'),code_bytes=len(ops)*4,object_sha256=sha(obj),compiler=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-p','.comment',str(obj)],text=True).strip())
static=dict(core_cpp_statements_identical=True,adapter_source_identical_after_symbol_rename=True,core=stats,window='Same replay import/export and 768-byte ABI adapter. Restores/checks outside timed brackets. New gate is included. Per-call empty-clock overhead is not subtracted.',memory='Old unordered memcpy versus production volatile per-access loads/DMB ISHLD and DMB ISH/stores; production also fences stack accesses.',platform='Prior Switch result tests old core only; production local comparison here is Thor only.')
(B/'static-audit.json').write_text(json.dumps(static,indent=2))
# Reuse the canonical binary/ordered-trace validator, replacing only its old
# timing-log schema assertion. All 80 new-schema rounds were checked above.
validator=(P/'sources/validate_results.py').read_text();original_sha=sha(P/'sources/validate_results.py')
assert original_sha==json.loads((P/'receipt.json').read_text())['artifacts']['sources/validate_results.py']
lines=validator.splitlines();removed=[l for l in lines if l.startswith('assert len(re.findall') and 'TIMING round=' in l];assert len(removed)==1
validator='\n'.join(l for l in lines if l not in removed)
canonical=[]
for i in [0,1]:
 run=subprocess.run(['python3','-c',validator,str(D/('run-'+str(i)))],capture_output=True,text=True,check=True)
 result=json.loads(run.stdout);assert result['status']=='PASS' and not result['physical'];canonical.append(result)

historical={}
for name,path in [('old_thor',P/'switch-kernel-tests/thor.log'),('production_thor',N/'tests/thor.log'),('old_switch',W/'out/t1120/probe.log')]:
 rows=[]
 for l in path.read_text().splitlines():
  if l.startswith('TIMING '):rows.append(dict(x.split('=',1) for x in l.split()[1:]))
 historical[name]=dict(log_sha256=sha(path),rounds=rows,last_five_median_cpp_over_arm=statistics.median(int(r['cpp_ns'])/int(r['arm_ns']) for r in rows[-5:]))
summary=dict(task='T1130',description='C++ performance discrepancy',base='79246b6a',status='PASS diagnosis complete',production_changes=False,new_nro=False,static_audit=static,historical=historical,comparison=results,canonical_output_validation=canonical,validator_sha256=original_sha,validator_schema_change='Only eight-TIMING-line assertion omitted; replaced by complete 80-COMPARE-round checks above. Remaining consumed-field and strict binary/trace validation unchanged.',technical_failures=[dict(path='t1130-build03/run-0.log',reason='CPU7 taskset rejected before probe; no measurements'),dict(path='thor-cpu5-01/run-2.log',reason='CPU5 taskset rejected before third probe; no measurements')],completeness='Two of four planned runs completed. No replacements. All 64 warmup and 16 measured rounds retained in each complete run; affinity requested CPU5 mask20. Pre/post frequency metadata from completed runs was lost when the launcher failed before its final write; no constant-frequency claim or statistical CI.',conclusion='The production core lowering, not the 768-byte ABI adapter, causes the local regression. Core arithmetic statements and ABI adapter are identical after symbol renaming. Volatile per-access ASM and conservative DMBs also cover stack accesses; static code grows from 351 to 437 instructions, with 23 DMB sites instead of zero. Selector gate adds only about 3% to the old C++ path.',recommendation='PARK NRO92 as performance candidate; CORRECT memory lowering to preserve the original per-access ordering (plain stack loads, acquire ordinary loads with unaligned fallback, release stores), then rerun equivalence and equal-condition local comparison before another physical request. Do not restore unordered memcpy as a performance fix.',limits='Switch physical 0.3712 validates old core only; production is measured on Thor here. No frame, scene, FPS or game CPU gain is established. Any eventual Switch test confirms correctness and transfer; Thor slowdown does not quantify Switch slowdown.')
(O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for name in ['build.json','build.log','static-audit.json','old-core.disasm','prod-core.disasm','probe.cpp'] :shutil.copyfile(B/name,O/name)
for p in (R/'tests/t1130').glob('*.py'):shutil.copyfile(p,O/p.name)
print(json.dumps({k:v for k,v in summary.items() if k in ['task','conclusion','recommendation','limits','completeness']},indent=2))
for run in results:print('RUN',run['run'],'warm_seconds',run['warmup_wall_seconds'],'stats',run['stats'])
