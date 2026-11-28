#!/usr/bin/env python3
from pathlib import Path
import sys,json,collections,re
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from analyze_host_sample import Resolver,analyze
from symbolize_arm64 import symbolize
o=r/'out/t886_profile';ident=json.loads((o/'identity.json').read_text());elf=Path(ident['binary']);resolver=Resolver(elf)
hle={row[4] for row in resolver.ranges if row[4].startswith(('hle_','sce','lift_hle','lift_fast_hle'))}
(o/'hle-symbols.txt').write_text('\n'.join(sorted(hle))+'\n');reports=[];top_guest=[]
for window in [1,2]:
 case=o/str(window);result=json.loads((case/'result.json').read_text());gdb=(case/'gdb.log').read_text()
 runtime=int(re.search(r'anchor=(0x[0-9a-f]+)',(case/'qemu.log').read_text())[1],16)
 anchor=next(x[0] for x in resolver.ranges if x[4]=='host_sample');bias=runtime-anchor
 assert bias==0 and hex(runtime) in gdb
 report=analyze(case/'samples.log',elf,ident['binary_sha256'],result['main_tid'],bias,'GDB info files + &host_sample and HOST_SAMPLING runtime anchor; static ET_EXEC; maps.txt',hle)
 cats=collections.Counter();sites=collections.Counter()
 for rec in report['records']:
  name=rec['function'] or ''
  if name in ['__lll_lock_wait','__futex_abstimed_wait_cancelable64','futex_wait','__lll_lock_wake','__futex_abstimed_wait_common']:c='synchronization_site'
  elif name in ['sched_yield','__sched_yield','me1_time_yield','sceKernelUsleep','__clock_nanosleep','clock_nanosleep']:c='yield_or_pacing_site'
  elif rec['category']=='guest':c='guest_calculation_or_polling_unclassified';top_guest.append(int(rec['elf_pc'],16))
  elif rec['category']=='HLE':c='HLE'
  elif name:c='other_host'
  else:c='unknown'
  cats[c]+=1;sites[(rec['elf_pc'],name,c)]+=1
 report['separation']=dict(cats);report['sites']=[dict(pc=k[0],function=k[1],classification=k[2],samples=v) for k,v in sites.most_common()]
 (case/'analysis.json').write_text(json.dumps(report,indent=2));reports.append({k:report[k] for k in ['total','accepted','rejected','coverage','categories','separation','functions','sites']})
 print('WINDOW',window,'accepted',report['accepted'],'coverage',report['coverage'],'separation',dict(cats),flush=True);print('TOP',report['functions'][:12],flush=True)
pc=[x for x,n in collections.Counter(top_guest).most_common(15)]
if pc:(o/'guest-sites.json').write_text(json.dumps(symbolize(elf,pc),indent=2))
(o/'summary.json').write_text(json.dumps(dict(windows=reports,metric='wall-sample counts only; no CPU fraction or performance conclusion',limits=['No work equivalence accredited by T886; diagnostic only','Guest symbols alone do not distinguish computation from polling','Host synchronization symbols are interrupted sites, not time accounting','Signal delivery/coalescing and debugger perturbation remain; sent count and raw records retained']),indent=2))
