"""Incremental E3 submit/fatal regression on the ABI-closed trace bank.
Requires /home/icasula/e3-gc-trace-test-20261124c. No E1 fixtures are modified.
"""
from pathlib import Path
import os,json,subprocess,shlex,shutil,sys,runpy,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=Path(__file__).resolve().parents[1]
base=Path.home()/"e3-gc-trace-test-20261124c"
root=Path(sys.argv[1]).resolve();root.mkdir(exist_ok=False)
u=Path.home()/"e3-t5-f952-20261123/upstream"
build=u.parent/"build"
e2=Path.home()/"e2-integration-09-b5-2c0-oom"
coverage_test = bool(os.environ.get("T8_COVERAGE_TEST"))
lru_test = bool(os.environ.get("T8_LRU_STOP_TEST"))
command_log=[]
def run(cmd,name,cwd=build,env=None,expect=0):
 command_log.append(dict(name=name,command=[str(x) for x in cmd],cwd=str(cwd)))
 (root/"commands.json").write_text(json.dumps(command_log,indent=2))
 r=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,text=True,capture_output=True,timeout=300)
 (root/(name+".log")).write_text(r.stdout+r.stderr)
 if r.returncode!=expect:raise RuntimeError(f"{name}: {r.returncode}")
 return r
# Generate the exact E3 overlay, then compose the accepted E2 fatal hook.
env=dict(os.environ,T8_OVERLAY_ROOT=str(root),T8_DRAIN_OVERLAY_INPUT=str(p/"scripts/t8_drain_overlay.py"),T8_DRAIN_LIBRARY=str(Path.home()/"e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a"))
run([sys.executable,p/"scripts/t8_prepare_overlay.py"],"overlay",env=env)
(root/"include/sdl_window.h").unlink()
stage=root/"point2"; (stage/"scripts").mkdir(parents=True);(stage/"renderer/switch_videocore/diagnostics").mkdir(parents=True)
files=["scripts/t8_unique_buffer_fatal_overlay.py"]+["renderer/switch_videocore/diagnostics/"+n for n in ["t8_oom_diag.h","t8_oom_diag.cpp","t8_buffer_fatal_diag.h","t8_buffer_fatal_diag.cpp"]]
for f in files:
 (stage/f).write_bytes(subprocess.check_output(["git","-C",p,"show","02cb8240:"+f]))
sys.path.insert(0,str(p/"scripts"))
def save(rel,text):
 (root/("src" if rel.endswith(".cpp") else "include")/rel).write_text(text)
runpy.run_path(str(stage/"scripts/t8_unique_buffer_fatal_overlay.py"))["apply"](u,root,save,None)
runpy.run_path(str(p/"scripts/t8_gc_trace_fatal_overlay.py"))["apply"](root)
# Fault injection replaces only the VMA call, keeping productive CreateBuffer path.
f=root/"src/video_core/buffer_cache/buffer.cpp";text=f.read_text()
a="""    const VkResult result = vmaCreateBuffer(allocator, &buffer_ci_unsafe, &alloc_ci, &unsafe_buffer,
                                            &new_allocation, out_alloc_info);"""
b="""    const bool fail_join = std::getenv("T8_INJECT_JOIN_VMA") && T8::GcTrace::current_context() && T8::GcTrace::current_context()->request.sources;
    if (fail_join) {
        if (std::getenv("T8_TRACE_SATURATE")) for(unsigned i=0;i<300;i++) lift_session_trace_emit(1,0,0,nullptr,0);
        LiftTraceStatus before{}; lift_session_trace_snapshot(&before);
        std::fprintf(stderr, "INJECT_JOIN queued=%llu written=%llu\\n",(unsigned long long)before.queued,(unsigned long long)before.written);
    }
    const VkResult result = fail_join ? VK_ERROR_OUT_OF_DEVICE_MEMORY :
        vmaCreateBuffer(allocator, &buffer_ci_unsafe, &alloc_ci, &unsafe_buffer,
                        &new_allocation, out_alloc_info);"""
assert text.count(a)==1
text='#include "t8_gc_request.h"\n'+text.replace(a,b)
f.write_text(text)
if coverage_test:
 from t8_gc_coverage_test import stage_test_hooks
 stage_test_hooks(root)
# All inherited ABI headers and unchanged generated sources must match the closed bank.
for old in (base/"include").rglob("*.h"):
 new=root/"include"/old.relative_to(base/"include")
 if new.exists() and old.read_bytes()!=new.read_bytes():
  if old.relative_to(base/"include").as_posix()=="common/lru_cache.h" and new.read_text()==old.read_text().replace("std::invoke_result<Func, ObjectType>","std::invoke_result_t<Func&, ObjectType&>"):continue
  if coverage_test and old.relative_to(base/"include").as_posix() in ["video_core/renderer_vulkan/vk_presenter.h","video_core/renderer_vulkan/vk_rasterizer.h","video_core/texture_cache/texture_cache.h","t8_cache_identity.h"]:continue
  # Request/submit are new headers; previous sink API is byte-identical.
  raise RuntimeError("Inherited ABI header changed: "+str(old))
# Test removes previous fake immediate writer and links E2 production queued sink.
text=(p/"tests/t8_gc_preventive_test.cpp").read_text()
start=text.index('// ---- 5b host trace sink');end=text.index('using namespace VideoCore;')
text=text[:start]+"""extern "C" {
#include "lift_session.h"
}
#include "lift_gc_submit.h"
#include <filesystem>
#include <sys/prctl.h>
"""+text[end:]
text=text.replace('    Common::PSFAttributes attributes{};', """    (void)prctl(PR_SET_DUMPABLE, 0); // avoid WSL crash collector for intentional aborts
    std::filesystem::create_directories("sdmc:/me1");
    check(lift_session_start("run.partial", "0123456789abcdef0123456789abcdef", 1, 2) == 1, "session start");
    Common::PSFAttributes attributes{};""")
text=text.replace('        buffer_cache.RunGarbageCollector();', """        buffer_cache.RunGarbageCollector();
        LiftGcSubmitSample sample{};
        check(lift_vc_gc_submit_snapshot(&sample)==1,"getter available");
        check(sample.version==1 && sample.size==sizeof(sample) && sample.submit==0,"getter ABI/cadence");
        check(sample.evicted_bytes==98304 && sample.evicted_count==2,"getter evicted");
        check(sample.omitted_bytes==16941056 && sample.omitted_count==510,"getter omitted");
        check(sample.eligible_clean_bytes==131072 && sample.eligible_clean_count==3,"dry full LRU beyond scan cap");
        std::fprintf(stderr,"GETTER_PASS size=%zu age_bytes=%llu eligible_clean=%llu\\n",sizeof(sample),(unsigned long long)sample.age_bytes[0],(unsigned long long)sample.eligible_clean_bytes);""")
text=text.replace('        buffer_cache.ReadMemory(addr_clean, kBuf);', """        buffer_cache.ReadMemory(addr_clean, kBuf);
        unsetenv("T8_FORCE_BUFFER_GC");
        for (u64 tick=1;tick<=32;tick++) {
            buffer_cache.RunGarbageCollector();
            LiftGcSubmitSample later{};
            check(lift_vc_gc_submit_snapshot(&later)==1 && later.submit==tick,"getter every call below threshold");
            check(later.evicted_bytes==0 && later.omitted_bytes==0 && later.dma_marked_count==0,"per-submit reset");
            check(later.age_sample_submit==(tick<32?0:32),"dry age cadence");
            if (tick==32) {
                check(later.age_bytes[0]==65536 && later.age_bytes[1]==19333120,"age boundary 32");
            }
        }""")
if lru_test:
 from t8_gc_lru_stop_test import augment_test
 text=augment_test(text)
if coverage_test:
 from t8_gc_coverage_test import augment_coverage
 text=augment_coverage(text)
(root/"test.cpp").write_text(text)
# Wrapper delegates to the byte-identical production queue. Normal bank flushes
# every 64 admitted events to avoid a deliberate 5-second sampler gap. Injection
# run disables sampler entirely so pending queued records survive only fatal flush.
sink=(e2/"runtime/switch/source/lift_session.c").read_text()
sink=sink.replace('#include "lift_session.h"','#define lift_session_trace_emit t8_real_trace_emit\n#include "lift_session.h"',1)
sink += """
#undef lift_session_trace_emit
int lift_session_trace_emit(uint32_t kind,uint64_t submit,uint64_t tick,const void *data,uint32_t size) {
 int rc=t8_real_trace_emit(kind,submit,tick,data,size);
 static unsigned calls;
 if(!getenv("T8_INJECT_JOIN_VMA") && ++calls%64==0) lift_session_trace_flush(tick,0);
 return rc;
}
"""
(root/"sink.c").write_text(sink)
run(["clang-19","-O2","-I"+str(e2/"runtime/switch/source"),"-c",root/"sink.c","-o",root/"sink.o"],"compile-sink")
commands=json.loads((Path.home()/"e3-t8b-nodrain-native-20261123/commands.json").read_text())
common=commands[0]["command"];si=next(i for i,x in enumerate(common) if x.endswith('/src/backend.cpp'))
flags=[x.replace(str(Path.home()/"e3-t8b-nodrain-native-20261123"),str(base/"native")) for x in common[1:si]]
flags[:0]=["-I"+str(root/"include"),"-I"+str(root/"src"),"-I"+str(e2/"runtime/switch/source"),"-DT8_BUFFER_GC_HOST_TEST","-DME1_PC_PIPELINE_CACHE_OVERLAY","-DT8_GC_PREVENTIVE"]
run([common[0],*flags,"-c",root/"test.cpp","-o",root/"test.o"],"compile-test")
db=json.loads((build/"compile_commands.json").read_text());replacements={}
if coverage_test:
 run([common[0],*flags,"-c",base/"native/src/backend.cpp","-o",root/"backend.o"],"compile-backend")
 replacements[str(base/"native/backend.o")]=str(root/"backend.o")
extra_coverage=["video_core/cache_storage.cpp","video_core/renderer_vulkan/vk_pipeline_cache.cpp","video_core/texture_cache/image.cpp","video_core/renderer_vulkan/vk_rasterizer.cpp","video_core/renderer_vulkan/vk_compute_pipeline.cpp","video_core/renderer_vulkan/vk_graphics_pipeline.cpp","video_core/renderer_vulkan/vk_pipeline_common.cpp","video_core/renderer_vulkan/vk_presenter.cpp"] if coverage_test else []
for rel in ["video_core/buffer_cache/buffer_cache.cpp","video_core/buffer_cache/buffer.cpp","video_core/renderer_vulkan/vk_instance.cpp","video_core/texture_cache/texture_cache.cpp"]+extra_coverage:
 entry=next(e for e in db if e["file"]==str(u/"src"/rel))
 cmd=shlex.split(entry["command"]);cmd[1:1]=flags[:6]
 selected_source=root/"src"/rel
 cmd[cmd.index(str(u/"src"/rel))]=str(selected_source if selected_source.exists() else u/"src"/rel)
 obj=root/(Path(rel).name+".o");cmd[cmd.index('-o')+1]=str(obj)
 run(cmd,"compile-"+Path(rel).stem)
 replacements[str(base/"native/objects"/(rel.replace('/','__')+".o"))]=str(obj)
 replacements[entry["output"]]=str(obj)
raw=commands[3]["command"]
link=[]
for x in raw:
 if x.endswith('.a') and (base/"native/archives"/x).exists():x=str(base/"native/archives"/x)
 elif x.endswith('.o'):
  original=next((e for e in db if e.get('output')==x),None)
  if original and Path(original['file']).is_relative_to(u/"src"):
   rel=str(Path(original['file']).relative_to(u/"src"));candidate=base/"native/objects"/(rel.replace('/','__')+".o")
   if candidate.exists():x=str(candidate)
  x=x.replace(str(Path.home()/"e3-t8b-nodrain-native-20261123"),str(base/"native"))
 link.append(replacements.get(x,x))
link[link.index(str(base/"native/main.o"))]=str(root/"test.o")
link[link.index('-o')+1]=str(root/"bank")
link += [str(root/"sink.o")]
run(link,"link")
layer=Path.home()/"e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr"
for case in (['normal','quota','allomit'] if lru_test else ['normal','abort','abort-full']):
 d=root/case;d.mkdir();(d/"user-data").mkdir()
 env=dict(os.environ,VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/"share/vulkan/explicit_layer.d"),LD_LIBRARY_PATH=str(layer/"lib/x86_64-linux-gnu"),XDG_DATA_HOME=str(d/"user-data"),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',T8_FORCE_BUFFER_GC='1')
 if lru_test and case!='normal':env['T8_GC_LRU_MODE']=case
 if not lru_test and case!='normal':env['T8_INJECT_JOIN_VMA']='1'
 if case=='abort-full':env['T8_TRACE_SATURATE']='1'
 result=run(['xvfb-run','-a',str(root/"bank")],case,cwd=d,env=env,expect=134 if not lru_test and case!='normal' else 0)
print(root)

if not lru_test:
 run([sys.executable,p/"scripts/t8_gc_submit_verify.py",root],"verify",cwd=p)
