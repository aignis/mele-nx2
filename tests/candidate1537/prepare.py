from pathlib import Path
import json,shutil,difflib,hashlib,subprocess
P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-stop');S=P/'source';S.mkdir(exist_ok=True)
W=Path(__file__).resolve().parent;B=Path('/home/icasula/e2-t1404-merged');T=Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree')
for n in ['graphics_stop1537.h','lift_vc_safe_stop.h']:shutil.copy2(W/n,S/n)
baselines={}
def emit(name,base,text):
 p=S/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);baselines[name]=base
s=(B/'source/backend.cpp').read_text();orig=s
s='#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP\n#include "graphics_stop1537.h"\n#include "lift_vc_safe_stop.h"\nextern "C" int lift_safe_graphics_external_quiescent(void) __attribute__((weak));\nnamespace { Graphics1537::Gate graphics_gate; std::atomic<std::thread*> graphics_stop_thread{}; }\n#define G1537_LEASE_OR_RETURN(value) Graphics1537::Lease graphics_lease(graphics_gate); if(!graphics_lease)return value;\n#else\n#define G1537_LEASE_OR_RETURN(value)\n#endif\n#line 1 \"/home/icasula/e2-t1404-merged/source/backend.cpp\"\n'+s
s=s.replace('std::unique_ptr<Context> context;', '#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP\n// Retain the graph on PARTIAL; only explicit certified shutdown resets it.\nstd::unique_ptr<Context>& context=*new std::unique_ptr<Context>;\n#else\nstd::unique_ptr<Context> context;\n#endif',1)
assert s.count(' char message[256]{};')==1
s=s.replace(' char message[256]{};',' G1537_LEASE_OR_RETURN(-ECANCELED);\n char message[256]{};',1)
s=s.replace('extern "C" void lift_vc_invalidate_memory(uint64_t address,uint64_t size){','extern "C" void lift_vc_invalidate_memory(uint64_t address,uint64_t size){\n G1537_LEASE_OR_RETURN();',1)
# Pin actual spelling rather than silently skipping the invalidation ABI.
if 'G1537_LEASE_OR_RETURN();' not in s:
 import re
 m=re.search(r'extern "C" void lift_vc_invalidate[^\n]+\{',s);assert m,m
 s=s[:m.end()]+'\n G1537_LEASE_OR_RETURN();'+s[m.end():]
# Periodic writer iterations are independent producers, not backend ABI calls.
anchor='  while(!stop.stop_requested()){'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP\n    Graphics1537::Lease cache_lease(graphics_gate);if(!cache_lease)break;\n#endif',1)
# Initialization is also admission-controlled (single session; no reopen after stop).
anchor='extern \"C\" int lift_vc_init(void* native_window,uint32_t width,uint32_t height,void* guest_base,size_t guest_size){'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'\n G1537_LEASE_OR_RETURN(-ECANCELED);',1)
marker='extern "C" void lift_vc_shutdown(){'
api='''#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP
namespace {
struct GraphicsStopHooks {
 void writer(){if(context && context->cache_writer.joinable()){context->cache_writer.request_stop();context->cache_writer.join();}}
 void drain(){require(bool(context),"safe stop without initialized graphics");apply_invalidations(*context,true);context->drain();}
 void pipelines(){context->rasterizer->GetPipelineCache().Sync();}
 void pm4(){context->gpu->SafeStopJoin1537();}
 void scheduler(){context->scheduler->SafeStopJoin1537();}
 void cache(){Storage::DataBase::Instance().Close();}
 void gpu(){require(context->instance->GetDevice().waitIdle()==vk::Result::eSuccess,"safe stop device idle failed");}
};
}
extern "C" int lift_vc_safe_stop_begin(){
 if(!graphics_gate.Begin())return 0;
 try {graphics_stop_thread.store(new std::thread([]{while(!graphics_gate.Idle())std::this_thread::yield();ApiLock lock(api_mutex);Graphics1537::Stop(graphics_gate,GraphicsStopHooks{});}));}
 catch(...){graphics_gate.Fail();return -EIO;}
 return 1;
}
extern "C" unsigned lift_vc_safe_stop_poll(int expired){return graphics_gate.Poll(expired!=0);}
extern "C" unsigned lift_vc_safe_stop_proofs(){return graphics_gate.Proofs();}
extern "C" int lift_vc_safe_stop_destroy_allowed(){return graphics_stop_thread.load() && graphics_gate.CanDestroy() && lift_safe_graphics_external_quiescent && lift_safe_graphics_external_quiescent()==1;}
#endif
'''
s=s.replace(marker,api+marker+'''
#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP
 if(!lift_vc_safe_stop_destroy_allowed())return;
 // A completed controller never takes api_mutex again; join before destruction.
 if(!graphics_gate.CommitDestroy())return;
 auto* control=graphics_stop_thread.load();if(control && control->joinable())control->join();
 {ApiLock lock(api_mutex);context.reset();clear_arena();}
 graphics_gate.FinishDestroy();
 return;
#endif
''',1)
assert s.count('G1537_LEASE_OR_RETURN(-ECANCELED);')==2
assert s.count('G1537_LEASE_OR_RETURN();')==1
assert s.count('graphics_gate.FinishDestroy();')==1
emit('backend.cpp',orig,s)
# Add methods only (no field/layout changes). All callers holding these resources
# must be covered by admission before stop is invoked.
for name,klass,thread,cv in [('video_core/amdgpu/liverpool.h','Liverpool','process_thread','submit_cv'),('video_core/renderer_vulkan/vk_scheduler.h','Scheduler','priority_pending_ops_thread','priority_pending_ops_cv')]:
 orig=(T/name).read_text();anchor='    ~'+klass+'();';assert anchor in orig
 s=orig.replace(anchor,anchor+f'''
#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP
    void SafeStopJoin1537() {{
        {thread}.request_stop();
        {cv}.notify_all();
        if ({thread}.joinable()) {thread}.join();
    }}
#endif
'''+f'\n#line {orig[:orig.index(anchor)].count(chr(10))+1} \"{str(Path("/home/icasula/e2-t72-all-in-one/out/t72/library/tree")/name) if klass=="Liverpool" else str(T/name)}\"\n',1)
 header_path=str(Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree')/name) if klass=='Liverpool' else str(T/name)
 s='#line 1 \"'+header_path+'\"\n'+s
 emit(name,orig,s)
for name,anchor in [('liverpool.cpp','    process_thread.join();'),('vk_scheduler.cpp','    priority_pending_ops_thread.join();')]:
 orig=((Path('/home/icasula/e3-t1445-terminal-v2/source') if name=='vk_scheduler.cpp' else B/'source')/name).read_text()
 # explicit string avoids edits to the non-Switch fallback implementation.
 thread='process_thread' if name=='liverpool.cpp' else 'priority_pending_ops_thread'
 s=orig.replace(anchor,f'#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP\n    if ({thread}.joinable()) {thread}.join();\n#else\n{anchor}\n#endif\n#line {orig[:orig.index(anchor)].count(chr(10))+2} \"{('/home/icasula/e3-t1445-terminal-v2/source' if name=='vk_scheduler.cpp' else '/home/icasula/e3-115/t1315-final-v2/source')+'/'+name}\"',1)
 source_path=('/home/icasula/e3-t1445-terminal-v2/source' if name=='vk_scheduler.cpp' else '/home/icasula/e3-115/t1315-final-v2/source')+'/'+name
 s='#line 1 \"'+source_path+'\"\n'+s
 emit(name,orig,s)
patch=''
for n,base in baselines.items():patch+=''.join(difflib.unified_diff(base.splitlines(True),(S/n).read_text().splitlines(True),fromfile='a/source/'+n,tofile='b/source/'+n))
for n in ['graphics_stop1537.h','lift_vc_safe_stop.h']:patch+=''.join(difflib.unified_diff([], (S/n).read_text().splitlines(True),fromfile='/dev/null',tofile='b/source/'+n))
(P/'delta.patch').write_text(patch)
(P/'baseline-hashes.json').write_text(json.dumps({n:hashlib.sha256(v.encode()).hexdigest() for n,v in baselines.items()},indent=2))
print('source overlay generated')
