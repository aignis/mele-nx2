from pathlib import Path
import argparse,subprocess,json
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
cmd=['gcc','-O1','-g','-Wall','-Wextra','-Werror','-pthread','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I'+str(R/'runtime/switch/source'),str(R/'tests/t1174/selector_cases.c'),str(R/'runtime/switch/source/lift_cpp_core_select.c'),'-Wl,--wrap=fopen','-o',str(o/'selector')];subprocess.run(cmd,check=True)
cases=[]
with (o/'sanitizers.log').open('w') as f:
 for c in ['arm64','cpp','cpp\n','prefix','cpp-prefix','missing','denied','invalid','nul','x'*32]:
  for m in ['dmb','acquire','rcpc','acquire\n','missing','denied','invalid','nul','x'*32]:
   want=[int(c.rstrip('\n') in ['cpp','cpp-prefix']),{'acquire':1,'rcpc':1}.get(m.rstrip('\n'),0)]
   subprocess.run([str(o/'selector'),c,m,*map(str,want)],stdout=f,stderr=subprocess.STDOUT,check=True)
   cases.append(dict(core=c,access=m,expected=want))
(o/'result.json').write_text(json.dumps(dict(status='PASS',sanitizers=['ASan','UBSan'],cases=cases,reader_iterations_per_case_source=400000,reader_scope='Four threads read frozen metadata; compiler may hoist repeated non-atomic reads. This is not a race stress.',core_default='arm64',memory_default='dmb',rcpc_unavailable_effective='acquire',frozen_before_readers=True,command=cmd),indent=2)+'\n');print('SELECTOR PASS',len(cases),'combinations,ASan/UBSan,concurrent frozen readers')
