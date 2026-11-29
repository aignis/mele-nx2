from pathlib import Path
import subprocess,sys,json,hashlib
R=Path(__file__).resolve().parents[2];T=R/'tests/t1134';B=Path(sys.argv[1]).resolve();sites=json.loads((B/'sites.json').read_text())
source=['#define T1134_EVENTS','#define T1134_AUDIT_PREFIX "t1134_probe_"','#include "ordered_model.h"']
for key,values in [('widths',[s['width'] for s in sites]),('kinds',[int(s['kind']=='wr') for s in sites]),('fixed',[int(s['policy']!='aligned_RCPC_else_DMB') for s in sites])]:source+=['extern const unsigned '+key+'[23]={'+','.join(map(str,values))+'};']
source+=['extern "C" __attribute__((noinline)) uint64_t t1134_probe(unsigned site,unsigned char *m,uint64_t a,uint64_t v){switch(site){']
for i,s in enumerate(sites):
 call=('wr_site' if s['kind']=='wr' else 'rd_site')+'<'+s['guest_pc']+'>(m,a,'+str(s['width'])+(',v)' if s['kind']=='wr' else ')')
 source+=['case '+str(i)+':'+(call+';return 0;' if s['kind']=='wr' else 'return '+call+';')]
source+=['default:__builtin_trap();}}'];(B/'site-probes.cpp').write_text('\n'.join(source)+'\n')
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-march=armv8.4-a','-O3','-g','-Wall','-Wextra','-Werror','-I'+str(T),'-I'+str(R/'runtime/switch/source'),'-pthread','-static']
cmd=cc+[str(T/'stress.cpp'),str(T/'platform.cpp'),str(B/'site-probes.cpp'),'-o',str(B/'stress.elf')]
with (B/'stress-build.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
(B/'stress-build.json').write_text(json.dumps(dict(command=cmd,sources={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [T/'stress.cpp',T/'platform.cpp',T/'platform.h',T/'ordered_model.h',R/'runtime/switch/source/lift_cpp_core_model.h',B/'site-probes.cpp']},elf_sha256=hashlib.sha256((B/'stress.elf').read_bytes()).hexdigest()),indent=2));print('STRESS BUILD PASS')
