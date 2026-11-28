#!/usr/bin/env python3
"""Exact70 differential: production dispatch, VideoOut state, and reject classification."""
import json,subprocess,sys,hashlib,re
from pathlib import Path
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False)
inc=['-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/bare'),'-I'+str(o)]
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=60);(o/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-1500:]);return p.stdout
original=lambda f:subprocess.check_output(['git','-C',str(r),'show','3e9e0ba6:'+f],text=True)
(o/'vo-original.c').write_text(original('runtime/switch/source/lift_videoout.c'))
(o/'dispatch-original.c').write_text(original('runtime/switch/source/lift_dispatch.c'))
# Existing VideoOut behavioral bank, routed through classified API in candidate.
test=(r/'runtime/switch/test/test_videoout.c').read_text()
shim='\n#include "lift_hle_class.h"\nint lift_videoout_dispatch_classified(const char*,const uint64_t*,uint64_t*,int);\nstatic int classified(const char*n,const uint64_t*a,uint64_t*v){return lift_videoout_dispatch_classified(n,a,v,lift_hle_may_videoout(n));}\n'
idx=test.index('static int fails');candidate=test[:idx]+shim+test[idx:];candidate=candidate.replace('if (!lift_videoout_dispatch(name, a, &r))','if (!classified(name, a, &r))')
(o/'vo-test.c').write_text(candidate)
outputs=[]
for tag,source,fixture in [('original',o/'vo-original.c',r/'runtime/switch/test/test_videoout.c'),('candidate',r/'runtime/switch/source/lift_videoout.c',o/'vo-test.c')]:
 exe=o/('vo-'+tag);run(['gcc','-O2','-pthread','-DLIFT_VIDEOOUT_TEST',*inc,fixture,source,'-o',exe],'build-vo-'+tag);outputs.append(run([exe],'vo-'+tag))
assert [re.sub(r"WaitVblank .*", "WaitVblank timed", x) for x in outputs[0].splitlines()]==[re.sub(r"WaitVblank .*", "WaitVblank timed", x) for x in outputs[1].splitlines()],outputs
# Real exported production stage, original vs candidate, same imports, returns and order.
imports=Path('/home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final/import_map.h')
(o/'import_map.h').write_bytes(imports.read_bytes())
fixture=(r/'tests/t808/stages.c').read_text();(o/'stages.c').write_text(fixture)
outputs=[]
for tag,source in [('original',o/'dispatch-original.c'),('candidate',r/'runtime/switch/source/lift_dispatch.c'),('fallback',r/'runtime/switch/source/lift_dispatch.c')]:
 exe=o/('stages-'+tag);run(['gcc','-O2','-pthread','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',*(['-DT808_NO_CLASSIFIED'] if tag=='fallback' else []),*inc,o/'stages.c',source,'-o',exe],'build-stages-'+tag);outputs.append(run([exe],'stages-'+tag))
assert all([l for l in outputs[0].splitlines() if l.startswith('STAGES_PASS')]==[l for l in x.splitlines() if l.startswith('STAGES_PASS')] for x in outputs[1:]),outputs
# Exhaust the real dump name set plus adversarial prefixes/capitalizations.
name_inputs=[imports.with_name('import_map.c'),Path('/home/icasula/e2-t735-nro70-audio-observable/out/lift-gen/shims_gen.c')]
text='\n'.join(p.read_text() for p in name_inputs);names=sorted(set(re.findall(r'"([^"\n]*)"',text)))
names+=['','s','sc','sce','sceGnm','sceGnmUnknown','sceVideoOut','sceVideoOutUnknown','SceVideoOutOpen','sceLibcMspaceMalloc','sceLibcMspaceFree','sceLibcMspaceCalloc','sceLibcMspaceRealloc','sceLibcMspaceMemalign','sceLibcMspacePosixMemalign','sceLibcMspaceMallocUsableSize','unknown']
(o/'names.inc').write_text(',\n'.join(json.dumps(n) for n in names))
# Include the actual TU so its private state can be hashed before/after rejected calls.
src=(r/'runtime/switch/test/test_videoout.c').read_text();src=src[:src.index('int main(void)')]
src+='#include "lift_hle_class.h"\n#include "'+str(r/'runtime/switch/source/lift_videoout.c')+'"\n'
src+=r"""
static const char*names[]={
#include "names.inc"
};
static unsigned locks,unlocks;
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*p){locks++;return __real_pthread_mutex_lock(p);}
int __wrap_pthread_mutex_unlock(pthread_mutex_t*p){unlocks++;return __real_pthread_mutex_unlock(p);}
int main(void){guest=calloc(1,64u<<20);uint64_t a[38]={0};unsigned rejects=0;
for(unsigned i=0;i<sizeof(names)/sizeof(*names);i++)if(!lift_hle_may_videoout(names[i])){
 unsigned char before[sizeof vo];memcpy(before,&vo,sizeof vo);
 for(unsigned j=0;j<32;j++){for(unsigned k=0;k<38;k++)a[k]=(uint64_t)(i*131+j*17+k)*0x123456789ull;
 uint64_t x=0x12345,y=x;int p=lift_videoout_dispatch(names[i],a,&x),q=lift_videoout_dispatch_classified(names[i],a,&y,0);
 if(p || q || x!=y || memcmp(before,&vo,sizeof vo))abort();if(locks!=unlocks)abort();}rejects++;
}if(locks!=rejects*32*2 || unlocks!=locks)abort();printf("REJECTS_PASS names=%zu rejects=%u samples=32\n",sizeof(names)/sizeof(*names),rejects);}
"""
(o/'rejects.c').write_text(src);exe=o/'rejects';run(['gcc','-O2','-pthread','-DLIFT_VIDEOOUT_TEST',*inc,o/'rejects.c','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_mutex_unlock','-o',exe],'build-rejects');rejects=run([exe],'rejects')
# Existing real equeue/VideoOut integration, including infinite-wait guard.
for tag,source in [('original',o/'vo-original.c'),('candidate',r/'runtime/switch/source/lift_videoout.c')]:
 exe=o/('equeue-'+tag);run(['gcc','-O2','-pthread','-DLIFT_VIDEOOUT_TEST',*inc,r/'runtime/switch/test/test_equeue.c',r/'runtime/switch/source/lift_equeue.c',source,'-o',exe],'build-equeue-'+tag);text=run([exe],'equeue-'+tag);assert 'PASSED' in text,text
report={'base' :'3e9e0ba6','equeue_bank_pass_both':True,'videoout_bank_equal':True,'stages_equal':True,'rejects':rejects,'physical_validation':False,'name_inputs':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in name_inputs},'scope':'Heap and equeue full executions unchanged; classified VideoOut retains lock/unlock. Source70 control, same test fixtures.'}
(o/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))

# Cost experiment uses the actual stage and keeps its lock. Not FPS evidence.
head=(r/'runtime/switch/test/test_videoout.c').read_text().split('int main(void)')[0]
bench=head+"\n#ifndef CANDIDATE\n#define CANDIDATE 0\n#endif\nint lift_videoout_dispatch_classified(const char*,const uint64_t*,uint64_t*,int);\nint main(void){uint64_t a[38]={0},v=7;struct timespec b,e;clock_gettime(CLOCK_MONOTONIC,&b);for(unsigned i=0;i<2000000;i++){int h;\n#if CANDIDATE\nh=lift_videoout_dispatch_classified(\"sceKernelGetProcessTimeCounter\",a,&v,0);\n#else\nh=lift_videoout_dispatch(\"sceKernelGetProcessTimeCounter\",a,&v);\n#endif\nif(h||v!=7)abort();}clock_gettime(CLOCK_MONOTONIC,&e);printf(\"%.3f\\n\",((e.tv_sec-b.tv_sec)*1e9+e.tv_nsec-b.tv_nsec)/2000000.0);}" 
(o/'bench.c').write_text(bench);cost={}
for tag,source in [('original',o/'vo-original.c'),('candidate',r/'runtime/switch/source/lift_videoout.c')]:
 exe=o/('bench-'+tag);run(['gcc','-O2','-pthread','-DLIFT_VIDEOOUT_TEST','-DCANDIDATE='+str(int(tag=='candidate')),*inc,o/'bench.c',source,'-o',exe],'build-bench-'+tag);cost[tag]=[float(run([exe],'bench-'+tag+'-'+str(i)).strip()) for i in range(5)]
(o/'cost.json').write_text(json.dumps({'ns_per_call_host':cost,'iterations':2000000,'includes':'production VideoOut lock/unlock, same rejected sceKernel name','limits':'Host microbenchmark only; classification miss cost excluded, no Switch or frame performance claim'},indent=2));print('COST',cost)
