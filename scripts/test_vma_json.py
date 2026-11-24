"""Recover VMA JSON after actual SIGABRT using real VMA over a fake Vulkan driver."""
from pathlib import Path
import importlib.util,json,subprocess,sys,shutil,os,hashlib
r=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(r/'scripts'));from t8_vma_dump_overlay import support,apply
upstream=Path('/home/icasula/e3-t5-f952-20261123/upstream');support(r,upstream,out)
# Use the accepted point-2 source verbatim before applying this diagnostic-only overlay.
for name in ['t8_buffer_fatal_diag.cpp','t8_buffer_fatal_diag.h','t8_oom_diag.cpp','t8_oom_diag.h']:
 (out/'include'/name).write_bytes(subprocess.check_output(['git','-C',str(r),'show','02cb8240:renderer/switch_videocore/diagnostics/'+name]))
# A two-branch Instance snippet checks exact detach insertion; real object compilation
# is a separate Switch check, not this fake-driver host program.
p=out/'src/video_core/renderer_vulkan/vk_instance.cpp';p.parent.mkdir(parents=True);p.write_text('#include <vk_mem_alloc.h>\nvoid first(){\n    vmaDestroyAllocator(allocator);\n}\n#include <vk_mem_alloc.h>\nvoid second(){\n    vmaDestroyAllocator(allocator);\n}\n')
apply(r,upstream,out)
source=(r/'tests/e2_memory_metrics/test.cpp').read_text().split('int main(){',1)[0].replace('#define VMA_IMPLEMENTATION\n','')
source=source.replace('static uint64_t next_handle=1;','static uint64_t next_handle=1;\nstatic bool fail_device;\nstatic std::map<VkBuffer,VkMemoryRequirements> buffer_requests;')
source=source.replace('*out=(VkDeviceMemory)(uintptr_t)next_handle++;','if(fail_device)return VK_ERROR_OUT_OF_DEVICE_MEMORY;*out=(VkDeviceMemory)(uintptr_t)next_handle++;')
source=source.replace('static VKAPI_ATTR void VKAPI_CALL reqbuf(VkDevice,VkBuffer,VkMemoryRequirements*){assert(false);}','static VKAPI_ATTR void VKAPI_CALL reqbuf(VkDevice,VkBuffer b,VkMemoryRequirements *out){*out=buffer_requests.at(b);}')
source=source.replace('static VKAPI_ATTR VkResult VKAPI_CALL createbuf(VkDevice,const VkBufferCreateInfo*,const VkAllocationCallbacks*,VkBuffer*){assert(false);return VK_ERROR_UNKNOWN;}','static VKAPI_ATTR VkResult VKAPI_CALL createbuf(VkDevice,const VkBufferCreateInfo *ci,const VkAllocationCallbacks*,VkBuffer *out){*out=(VkBuffer)(uintptr_t)next_handle++;buffer_requests[*out]={ci->size,256,3};return VK_SUCCESS;}')
source=source.replace('static VKAPI_ATTR void VKAPI_CALL destroybuf(VkDevice,VkBuffer,const VkAllocationCallbacks*){}','static VKAPI_ATTR void VKAPI_CALL destroybuf(VkDevice,VkBuffer b,const VkAllocationCallbacks*){assert(buffer_requests.erase(b)==1);}')
source+=(r/'tests/vma_json/fixture.cpp.in').read_text();(out/'fixture.cpp').write_text(source)
implementation='''#define VMA_IMPLEMENTATION
#define VMA_STATIC_VULKAN_FUNCTIONS 0
#define VMA_DYNAMIC_VULKAN_FUNCTIONS 0
#define VMA_VULKAN_VERSION 1000000
#include <vk_mem_alloc.h>
''';(out/'vma.cpp').write_text(implementation)
commands=[]
def run(command,label,cwd=r,expected=0):
 command=list(map(str,command));p=subprocess.run(command,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(p.stdout);commands.append({'command':command,'cwd':str(cwd),'rc':p.returncode,'expected':expected});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==expected,p.stdout[-5000:];return p.stdout
common=['-std=c++20','-O2','-g','-pthread','-I'+str(out/'include'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'runtime/switch/source'),'-I'+str(upstream/'externals/vulkan-headers/include')]
for san in [False,True]:
 tag='san' if san else 'o2';extra=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie'] if san else []
 objects=[]
 for name in ['lift_session','lift_profile_integration']:
  obj=out/(tag+'-'+name+'.o');objects.append(obj);run(['gcc','-std=gnu11','-O2','-g',*extra,'-Iruntime/switch/source','-c',r/('runtime/switch/source/'+name+'.c'),'-o',obj],tag+'-'+name)
 vma=out/(tag+'-vma.o');run(['g++',*common,*extra,'-c',out/'vma.cpp','-o',vma],tag+'-vma');objects.append(vma)
 executable=out/tag;run(['g++',*common,*extra,out/'fixture.cpp',*objects,'-Wl,--wrap=fsync','-Wl,--wrap=pwrite','-Wl,--wrap=vmaBuildStatsString','-Wl,--wrap=abort','-o',executable],tag+'-build')
 for mode in ['periodic','bounds','lifetime','budget','oom','null','throw','cpufail','openfail','writefail','syncfail','short']:
  directory=out/(tag+'-'+mode);directory.mkdir();fatal=mode not in ['periodic','bounds','lifetime'];run(['timeout','60',executable,mode],tag+'-'+mode,directory,-6 if fatal else 0)
  logs=directory/'sdmc:/me1';jsons=list(logs.glob('*oom.json')) if fatal else list(logs.glob('*periodic-*.json'))
  if mode in ['oom','short','periodic','bounds','lifetime','budget']:
   assert jsons
   for path in jsons:
    data=json.loads(path.read_text());assert data['General']['API']=='Vulkan';meta=data['ME1Telemetry'];assert meta['build']=='0123456789abcdef0123456789abcdef' and meta['driver_budget_valid'] is False
    assert 'DefaultPools' in data
  if fatal:
   assert 'VMA_JSON_FATAL_MEASURE' in (out/(tag+'-'+mode+'.log')).read_text()
   text=(logs/'t8-buffer-fatal.log').read_text();assert 'cause=vma_create vk_result_available=1 vk_result=-2' in text and 'allocation_retries=0 stop=abort' in text
   if mode in ['null','throw','cpufail']:assert 'event=build_failed' in next(logs.glob('*status.log')).read_text()
  else:
   telemetry=(directory/'t8-telemetry.log').read_text();assert 'tick=240000' in telemetry and 'VMA_JSON owner=1' in telemetry and 'RUN_END' in telemetry
# Negative control: upstream serializer aborts on a CPU allocation failure.
pristine=out/'pristine-vma.o';flags=[x for x in common if x!='-I'+str(out/'include')];flags.insert(4,'-I'+str(upstream/'externals/vma/include'));run(['g++',*flags,'-c',out/'vma.cpp','-o',pristine],'pristine-vma')
run(['g++',*common,out/'fixture.cpp',out/'o2-lift_session.o',out/'o2-lift_profile_integration.o',pristine,'-Wl,--wrap=fsync','-Wl,--wrap=pwrite','-Wl,--wrap=vmaBuildStatsString','-Wl,--wrap=abort','-o',out/'pristine'],'pristine-build')
directory=out/'pristine-bounds';directory.mkdir();log=run(['timeout','60',out/'pristine','bounds'],'pristine-bounds',directory,-6);assert 'CPU memory allocation failed' in log
# Normal detailed pool data must be unchanged by the serializer guard.
pristine_json=json.loads(next((out/'pristine-bounds/sdmc:/me1').glob('*periodic-0.json')).read_text());bounded_json=json.loads(next((out/'o2-periodic/sdmc:/me1').glob('*periodic-0.json')).read_text());assert pristine_json['DefaultPools']==bounded_json['DefaultPools']
vis=upstream/'externals/vma/tools/GpuMemDumpVis/GpuMemDumpVis.py';native=next((out/'o2-oom/sdmc:/me1').glob('*oom.json'));recovered=out/'recovered-oom.json';shutil.copy2(native,recovered)
python=os.environ.get('T8_VMA_VIS_PYTHON',sys.executable);arguments=[vis,recovered,out/'oom-memory-map.png']
if python.lower().endswith('.exe'):
 arguments=[subprocess.check_output(['wslpath','-w',str(p)],text=True).strip() for p in arguments]
run([python,arguments[0],arguments[1],'-o',arguments[2]],'visualize')
(out/'summary.json').write_text(json.dumps({'recovered_json':str(recovered),'json_bytes':recovered.stat().st_size,'json_sha256':hashlib.sha256(recovered.read_bytes()).hexdigest(),'visualization':str(out/'oom-memory-map.png'),'visualizer_sha256':hashlib.sha256(vis.read_bytes()).hexdigest(),'allocator':'real VMA, fake Vulkan allocation API, no GPU/NVK'},indent=2)+'\n')
print('VMA_JSON_OOM_RECOVERED_VISUALIZED_O2_ASAN_UBSAN_PASS')
