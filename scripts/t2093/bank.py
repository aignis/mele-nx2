"""Run effective DirtyScanner header regressions and identical baseline/candidate workload in WSL."""
import pathlib,subprocess,sys,json,statistics,hashlib
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
recipe=json.loads((R.parent/'recipe.json').read_text());W=pathlib.Path('/tmp/me1-build/t2093/bank');W.mkdir(parents=True,exist_ok=True)
base=R/'renderer/base133/base';layer=R/'renderer/base133/layers/01';stubs=W/'stubs'
(stubs/'core').mkdir(parents=True,exist_ok=True);(stubs/'common').mkdir(exist_ok=True)
(stubs/'common/assert.h').write_text('#pragma once\n#include <stdexcept>\n#define ASSERT_MSG(x,...) do {if(!(x))throw std::runtime_error("GPU thread assertion");}while(0)\n')
(stubs/'core/memory.h').write_text('#pragma once\n#include "common/types.h"\nnamespace Core {struct Memory {static Memory* Instance(){static Memory m;return &m;}bool IsValidMapping(VAddr a,u64 n){return a>=0x50000000 && a<0x51000000 && n<=0x51000000-a;}};}\n')
h='renderer/base133/layers/01/t8_dirty_scanner.h'
old=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+h]);(W/'baseline.h').write_bytes(old)
flags=['g++','-std=c++23','-O2','-g','-pthread','-DT2093_SCANNER_ONLY','-DT8_DIRTY_SCANNER_TEST','-DXXH_INLINE_ALL',f'-I{stubs}',f'-I{layer}',f'-I{base}','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/ext-boost']
# Boost modular headers are part of the existing compiler recipe.
plan=json.loads(pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/replay-plan.json').read_text());unit=next(u for u in plan['units'] if 'fetch_shader.cpp.o'==u['unit'].split('__')[-1]);flags += [x for x in unit['command'] if x.startswith('-I') and 'ext-boost/' in x]
source=R/'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp'
results={};commands=[]
for variant,header in [('baseline',W/'baseline.h'),('candidate',R/h),('sanitized',R/h)]:
 cmd=flags+[f'-DT2093_HEADER="{header}"']
 if variant=='baseline':cmd+=['-DT2093_REFERENCE']
 if variant=='sanitized':cmd+=['-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer']
 cmd += [str(source),'-o',str(W/variant)];commands.append(cmd)
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(variant+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
 samples=[]
 for i in range(1 if variant=='sanitized' else 5):
  p=subprocess.run([str(W/variant)],capture_output=True,text=True);(O/f'{variant}-{i}.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
  if variant!='baseline':assert 'REGRESSIONS_PASS' in p.stdout
  fields=next(l for l in p.stdout.splitlines() if l.startswith('BENCH ')).split()
  samples.append(dict(pages_visited=int(fields[1]),scan_ns=int(fields[2]),invalidations=int(fields[3]),wall_ns=int(fields[4])))
 results[variant]=dict(samples=samples,median_scan_ns=statistics.median(s['scan_ns'] for s in samples),median_wall_ns=statistics.median(s['wall_ns'] for s in samples))
b=results['baseline'];c=results['candidate'];assert all(s['invalidations']==600 for v in results.values() for s in v['samples'])
assert c['samples'][0]['pages_visited']<b['samples'][0]['pages_visited'];assert c['median_scan_ns']<b['median_scan_ns']
r=dict(status='PASS_SCANNER_CONTRACTS_AND_CONTROLLED_CPU_WORKLOAD',base_commit=recipe['base_commit'],source_commit=recipe['source_commit'],baseline_header_sha256=hashlib.sha256(old).hexdigest(),candidate_header_sha256=hashlib.sha256((R/h).read_bytes()).hexdigest(),results=results,commands=commands,scope='Real effective header, real RangeSet/xxhash/profile; fixture memory and invalidation callbacks. Existing full Vulkan-device branch preserved, not executed.',limits=['Synthetic CPU workload; no GPU/visual equivalence or physical performance claim.','Five benchmark runs per variant; ASan/UBSan candidate once. No TSAN run.'])
(O/'bank.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k not in ['commands']},indent=2))
