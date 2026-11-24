"""Compose pinned 9c37e40b producers + E2 sinks/JSON on the closed lavapipe bank."""
from pathlib import Path
import hashlib,importlib.util,json,os,resource,shutil,subprocess,sys,shlex
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=False)
base=Path('/home/icasula/e3-gc-submit-test-20261124release');u=Path('/home/icasula/e3-t5-f952-20261123/upstream');build=u.parent/'build'
pinned=json.loads(subprocess.check_output(['git','-C',r,'show','9c37e40b:docs/reports/gc-submit-fatal-20261124/source-hashes.json'],text=True))
for name,h in pinned.items():
 if name.startswith(str(base)) or name.endswith('lift_trace_sink.inc'):assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,name
for name in ['include','src']:shutil.copytree(base/name,out/name)
for name in ['lift_gc_submit.h','t8_gc_request.h']:
 p=r/('runtime/switch/source' if name.startswith('lift_') else 'renderer/switch_videocore/include')/name;assert (out/'include'/name).read_bytes()==p.read_bytes()
# Restore exact point-2 fatal before composing JSON, then E3 fatal binding.
for name in ['t8_buffer_fatal_diag.cpp','t8_buffer_fatal_diag.h']:
 (out/'include'/name).write_bytes(subprocess.check_output(['git','-C',r,'show','02cb8240:renderer/switch_videocore/diagnostics/'+name]))
sys.path.insert(0,str(r/'scripts'))
from t8_gc_series_binding_overlay import apply as binding_apply
binding_apply(r,u,out)
t=(out/'include/t8_buffer_fatal_diag.cpp').read_text();assert t.index('persist_fatal(line.data')<t.index('t8_vma_json_oom(')<t.index('T8::GcTrace::persist_context(')<t.index('lift_session_trace_flush(0, 1)')<t.index('std::abort();')
(out/'composition.json').write_text(json.dumps({'source_commit':'9c37e40b','point2':'02cb8240','order':['point2','vma-json','gc-trace-fatal'],'fatal_hash':hashlib.sha256(t.encode()).hexdigest()},indent=2)+'\n')
commands=[]
def run(c,label,cwd=build,env=None,expected=0):
 c=list(map(str,c));p=subprocess.run(c,cwd=cwd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
 (out/(label+'.log')).write_text(p.stdout);commands.append({'label':label,'command':c,'cwd':str(cwd),'returncode':p.returncode,'expected':expected});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 if p.returncode!=expected:raise RuntimeError(label+': '+str(p.returncode)+'\n'+p.stdout[-6000:])
 return p
old=json.loads((base/'commands.json').read_text())
# Common compiler flags taken from the exact bank recipe; O2, preserving NDEBUG consistently with inherited Vulkan-Hpp objects.
cmd=next(x['command'] for x in old if x['name']=='compile-test');flags=cmd[1:cmd.index('-c')]
flags=[x.replace(str(base),str(out)) for x in flags if x not in ['-O3','-O2']];flags+=['-O2','-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics')]
source=(base/'test.cpp').read_text()
source=source.replace('#include "lift_gc_submit.h"','#include "lift_gc_submit.h"\n#include "lift_2c0.h"\n#include "lift_vc_profile.h"\n#include "t8_memory_metrics.h"\nextern "C" void lift_profile_integration_register(void);\nextern bool force_gc_busy;\nstatic T8::MemoryMetrics::Sampler memory_series;')
source=source.replace('    Common::PSFAttributes attributes{};','    check(lift_session_attach_path("t8-telemetry.log"),"attach telemetry");\n    lift_profile_integration_register();\n    check(lift_profile_sample(0,0),"absent GC sample");\n    Common::PSFAttributes attributes{};')
start=source.index('        unsetenv("T8_FORCE_BUFFER_GC");');end=source.index('\n    });',start);source=source[:start]+source[end:]
anchor='    check(std::memcmp(reinterpret_cast<void*>(addr_clean)';idx=source.index(anchor)
series='''    memory_series.Sample(instance.GetAllocator(),0,true);
    check(lift_profile_sample(5000,0),"first actual GC series");
    check(lift_profile_sample(10000,0),"repeat marker without duplicate deltas");
    force_gc_busy=true;
    check(lift_profile_sample(15000,0),"busy GC distinct from absent");
    force_gc_busy=false;
    unsetenv("T8_FORCE_BUFFER_GC");
    for(u64 tick=1;tick<=32;tick++) {
        liverpool.SendCommand<true>([&]{
            buffer_cache.RunGarbageCollector();
            memory_series.Sample(instance.GetAllocator(),tick);
        });
        check(lift_profile_sample(15000+5000*tick,0),"post-start GC series persisted");
    }
    check(lift_profile_sample(200000,1),"final GC sample");
    lift_session_end();

'''
# buffer_cache is declared only inside original CP lambda; use rasterizer getter.
print('GETTER_DECL',[l for l in source.splitlines() if 'buffer_cache =' in l])
series=series.replace('buffer_cache.RunGarbageCollector();','rasterizer.GetBufferCache().RunGarbageCollector();')
source=source[:idx]+series+source[idx:];(out/'test.cpp').write_text(source)
# Profile/affinity adapters only; GC getter and memory statistics are real providers.
stub=(r/'tests/e2_memory_metrics/test.cpp').read_text();stub=stub[stub.index('extern "C" int lift_vc_telemetry_snapshot'):stub.index('static void expect(')]
(out/'observers.cpp').write_text('''#include "lift_2c0.h"
#include "lift_vc_profile.h"
#include "t8_memory_metrics.h"
#include "t8_vma_json.cpp"
#include "lift_gc_submit.h"
#include <string>
#include <chrono>
#include <cstdio>
#include <unistd.h>
extern "C" int lift_vc_memory_snapshot(LiftVcMemorySample *out){return T8::MemoryMetrics::snapshots.Read(*out);}
bool force_gc_busy=false;
extern "C" int __real_lift_vc_gc_submit_snapshot(LiftGcSubmitSample*);
extern "C" int __wrap_lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out){return force_gc_busy?-2:__real_lift_vc_gc_submit_snapshot(out);}
extern "C" int __real_lift_profile_sample(uint64_t,int);
extern "C" int __wrap_lift_profile_sample(uint64_t tick,int final){
 const auto begin=std::chrono::steady_clock::now();const int rc=__real_lift_profile_sample(tick,final);
 const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
 std::fprintf(stderr,"E2_SAMPLE_COST tick=%llu final=%d rc=%d total_ns=%lld\\n",(unsigned long long)tick,final,rc,(long long)ns);return rc;
}
static unsigned minimum_syncs,json_syncs,trace_syncs;
extern "C" int __real_fsync(int);
extern "C" int __wrap_fsync(int fd){
 char name[64],path[512];snprintf(name,sizeof name,"/proc/self/fd/%d",fd);ssize_t n=readlink(name,path,sizeof(path)-1);if(n<0)n=0;path[n]=0;
 const int rc=__real_fsync(fd);
 if(!rc){std::string p(path);if(p.ends_with("t8-buffer-fatal.log"))minimum_syncs++;if(p.ends_with("-oom.json"))json_syncs++;if(p.ends_with("trace.bin"))trace_syncs++;}
 return rc;
}
extern "C" void __real_vmaBuildStatsString(VmaAllocator,char**,VkBool32);
extern "C" void __wrap_vmaBuildStatsString(VmaAllocator a,char **out,VkBool32 detailed){if(!minimum_syncs)std::abort();__real_vmaBuildStatsString(a,out,detailed);}
extern "C" [[noreturn]] void __real_abort();
extern "C" [[noreturn]] void __wrap_abort(){
 std::fprintf(stderr,"E2_FATAL_SYNC minimum=%u json=%u trace=%u\\n",minimum_syncs,json_syncs,trace_syncs);std::fflush(stderr);__real_abort();
}
'''+stub)
# Preserve E3's explicit normal-bank sampler adapter, using current production sink.
sink=(r/'runtime/switch/source/lift_session.c').read_text().replace('#include "lift_session.h"','#define lift_session_trace_emit t8_real_trace_emit\n#include "lift_session.h"',1)
old_sink=(base/'sink.c').read_text();sink+=old_sink[old_sink.index('\n#undef lift_session_trace_emit'):];(out/'sink.c').write_text(sink)
for name,path in [('sink',out/'sink.c'),('profile',r/'runtime/switch/source/lift_profile_integration.c')]:run(['clang-19','-std=gnu11','-O2','-I'+str(r/'runtime/switch/source'),'-c',path,'-o',out/(name+'.o')],'compile-'+name)
for name in ['test','observers']:run([cmd[0],*flags,'-c',out/(name+'.cpp'),'-o',out/(name+'.o')],'compile-'+name)
replacements={}
for name in ['buffer_cache','buffer','vk_instance']:
 c=next(x['command'] for x in old if x['name']=='compile-'+name);c=[x.replace(str(base),str(out)) for x in c if x not in ['-O3','-O2']];c[1:1]=['-O2','-I'+str(out/'include'),'-I'+str(r/'renderer/switch_videocore/include')];run(c,'compile-'+name)
# Replace original VMA implementation TU, not a second provider.
db=json.loads((build/'compile_commands.json').read_text());entry=next(x for x in db if x['file']==str(u/'src/video_core/renderer_vulkan/vk_common.cpp'));c=shlex.split(entry['command']);original=c[c.index('-o')+1];c=[x for x in c if x not in ['-O3','-O2']];c[1:1]=['-O2','-I'+str(out/'include')];c[c.index('-o')+1]=str(out/'vk_common.o');run(c,'compile-vk_common')
link=next(x['command'] for x in old if x['name']=='link');link=[x.replace(str(base),str(out)) for x in link];assert original in link;link[link.index(original)]=str(out/'vk_common.o');link += [str(out/'profile.o'),str(out/'observers.o'),'-Wl,--wrap=fsync','-Wl,--wrap=vmaBuildStatsString','-Wl,--wrap=abort','-Wl,--wrap=lift_vc_gc_submit_snapshot','-Wl,--wrap=lift_profile_sample'];run(link,'link')
layer=Path('/home/icasula/e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr')
for mode in ['normal','abort-full']:
 d=out/mode;d.mkdir();(d/'user-data').mkdir()
 env=dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu'),XDG_DATA_HOME=str(d/'user-data'),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',T8_FORCE_BUFFER_GC='1')
 if mode!='normal':env.update(T8_INJECT_JOIN_VMA='1',T8_TRACE_SATURATE='1')
 run(['xvfb-run','-a',out/'bank'],mode,d,env,134 if mode!='normal' else 0)
print('E2_GC_SERIES_AND_FATAL_BINDING_RUNS_COMPLETED')

run([sys.executable,r/"scripts/verify_gc_series_binding.py",out],"verify",cwd=r)
