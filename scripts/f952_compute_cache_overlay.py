"""Bounded immutable-fixture adaptations; upstream algorithms stay in generated copies."""
from pathlib import Path
import difflib,re
from f952_checked_source import CheckedSource, sub_once

def generate(r,s,o):
 inc=o/'include';generated=[];patch=[]
 def save(rel,body,original=None):
  p=(inc/rel if rel.endswith('.h') else o/rel);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(str(body),encoding='utf-8')
  if original:
   patch.extend(difflib.unified_diff(original.read_text(encoding='utf-8').splitlines(True),body.splitlines(True),fromfile='a/'+str(original.relative_to(s)).replace('\\','/'),tofile='b/'+str(original.relative_to(s)).replace('\\','/')))
  if p.suffix=='.cpp':generated.append(p)
  return p
 def source(rel):return CheckedSource((s/'src'/rel).read_text(encoding='utf-8'),rel)
 def adapt(rel,transform):return save(Path(rel).name,transform(source(rel)),s/'src'/rel)
 # Retain the tested domain and frozen inline-descriptor compiler boundary.
 save('video_core/buffer_cache/buffer_cache.h',(r/'out/e3-nonsparse-domain32/include/video_core/buffer_cache/buffer_cache.h').read_text())
 save('shader_recompiler/info.h',(r/'out/e3-gcn-f952-full/include/shader_recompiler/info.h').read_text())
 names=set()
 for path in [x for x in list((s/'src/video_core').rglob('*'))+list((s/'src/shader_recompiler').rglob('*')) if x.suffix in ['.h','.cpp']]:names.update(re.findall(r'EmulatorSettings\.(\w+)\(',path.read_text(encoding='utf-8')))
 settings='#pragma once\n#include <cstdlib>\nenum GpuReadbacksMode {Disabled,Relaxed,Precise};\nstruct E3ComputeSettings {\n'
 for name in sorted(names):
  if name=='GetReadbacksMode':
   settings+='GpuReadbacksMode GetReadbacksMode()const{return Disabled;}\n';continue
  if name.startswith('Is'):
   val='true' if name=='IsCopyGpuBuffers' else 'false'
   if name in ['IsVkValidationEnabled','IsVkValidationCoreEnabled','IsVkValidationSyncEnabled']:val='std::getenv("ME1_VALIDATE_GPU")!=nullptr'
   settings+='bool '+name+'()const{return '+val+';}\n'
  else:settings+='int '+name+'()const{return '+('-1' if name=='GetGpuId' else '0')+';}\n'
 settings+='};\ninline const E3ComputeSettings EmulatorSettings;\n';save('core/emulator_settings.h',settings)
 save('core/debug_state.h','''#pragma once
#include <atomic>
struct E3DiagnosticState {
 std::atomic<unsigned> dispatches{},draws{};
 void IncDispatch(){++dispatches;} void IncDrawCall(){++draws;}
 bool DumpingCurrentReg()const{return false;}
 template<class... T>void PushRegsDump(T&&...){}
 template<class... T>void PushRegsDumpCompute(T&&...){}
 template<class... T>void CollectShader(T&&...){}
}; inline E3DiagnosticState DebugState;
''')
 save('core/memory.h','''#pragma once
#include "f952_compute_memory.h"
#include "common/enum.h"
namespace Vulkan {class Rasterizer;}
namespace Core {
enum class MemoryPermission:u32 {None=0,Read=1,Write=2,ReadWrite=3};DECLARE_ENUM_FLAG_OPERATORS(MemoryPermission)
class MemoryManager {
public:
 void SetRasterizer(Vulkan::Rasterizer*){}
 void CopySparseMemory(VAddr a,u8* out,u64 n){E3::guest->Read(a,out,n);}
 bool TryWriteBacking(void*,const void*,u64){throw std::runtime_error("PM4 CPU write outside frozen fixture cut");}
 u64 ClampRangeSize(VAddr a,u64 n){if(!n||a>=0x100000000ULL||n>0x100000000ULL-a)throw std::runtime_error("resource outside guest domain");if(!E3::guest->Valid(a,n))throw std::runtime_error("resource mapping incomplete");return n;}
 bool IsValidMapping(VAddr a){return IsValidGpuMapping(a,1);}
 bool IsValidGpuMapping(VAddr a,u64 n){return E3::guest->Valid(a,n?n:1);}
};struct Memory {static MemoryManager* Instance(){static MemoryManager manager;return &manager;}};
}
''')
 regs=source('video_core/amdgpu/regs_shader.h');regs=regs.replace('#include "common/assert.h"','#include "common/assert.h"\n#include "f952_compute_memory.h"')
 start=regs.index('static constexpr Shader::ShaderParams GetParams(');end=regs.index('\n} // namespace AmdGpu',start)
 regs=regs[:start]+'''static inline Shader::ShaderParams GetParams(const auto& sh) {
 const auto address=u64(sh.address)<<8;const auto code=E3::Program(address);
 const auto metadata=E3::guest->ProgramMetadata(address);BinaryInfo bininfo{};
 static_assert(sizeof(BinaryInfo)==32 && offsetof(BinaryInfo,shader_hash)==16);
 if(metadata.size()!=sizeof(bininfo))throw std::runtime_error("BinaryInfo extent");memcpy(&bininfo,metadata.data(),sizeof(bininfo));
 if(!bininfo.Valid()||bininfo.length!=code.size_bytes()||bininfo.length%4)throw std::runtime_error("BinaryInfo validity/code length");
 printf("PROGRAM_PARAMS guest=0x%llx code_bytes=%zu BinaryInfo_hash=0x%llx\\n",(unsigned long long)address,code.size_bytes(),(unsigned long long)bininfo.shader_hash);
 return {.user_data=sh.user_data,.code=code,.hash=bininfo.shader_hash};
}
'''+regs[end:];save('video_core/amdgpu/regs_shader.h',regs,s/'src/video_core/amdgpu/regs_shader.h')
 def page(x):
  x=x.replace('#include "core/signals.h"','').replace('#include "common/signal_context.h"','')
  a=x.index('#ifndef _WIN64');b=x.index('namespace VideoCore',a);x=x[:a]+'#include "common/spin_lock.h"\n'+x[b:]
  x=x.replace('ADDRESS_BITS = 40','ADDRESS_BITS = 32').replace('(40 - PM_PAGE_BITS)','(32 - PM_PAGE_BITS)')
  x=x.replace('                    return ++num_read_watchers;','                    if(num_read_watchers==1)throw std::runtime_error("read watcher overflow");\n                    return ++num_read_watchers;').replace('                    return ++num_write_watchers;','                    if(num_write_watchers==127)throw std::runtime_error("write watcher overflow");\n                    return ++num_write_watchers;')
  a=x.index('#ifdef ENABLE_USERFAULTFD');b=x.index('    template <bool track, bool is_read>',a)
  x=x[:a]+'''    Impl(Vulkan::Rasterizer* r){rasterizer=r;}
    void OnMap(VAddr a,size_t n){E3::guest->MapEvent(a,n,false);}
    void OnUnmap(VAddr a,size_t n){E3::guest->MapEvent(a,n,true);}
    void Protect(VAddr a,size_t n,Core::MemoryPermission p){E3::guest->Protect(a,n,static_cast<u32>(p));}
'''+x[b:];return x
 adapt('video_core/page_manager.cpp',page)
 # A host fallback is accepted only with an explicitly registered container extent.
 def buffer_header(x):
  old='            std::memcpy(data, reinterpret_cast<const void*>(src), size);'
  assert old in x
  return x.replace(old,'            E3::guest->RequireHost(reinterpret_cast<const void*>(src),size);\n'+old)
 save('video_core/buffer_cache/buffer.h',buffer_header(source('video_core/buffer_cache/buffer.h')),s/'src/video_core/buffer_cache/buffer.h')

 def raster(x):
  x=x.replace('if (ExecuteShaderHLE(cs, liverpool->regs, cs_program, *this)) {','if (ExecuteShaderHLE(cs, liverpool->regs, cs_program, *this)) {\n        throw std::runtime_error("upstream HLE selected");')
  x=x.replace('if (IsComputeImageCopy(pipeline) || IsComputeMetaClear(pipeline) ||\n        IsComputeImageClear(pipeline)) {','if (IsComputeImageCopy(pipeline) || IsComputeMetaClear(pipeline) ||\n        IsComputeImageClear(pipeline)) {\n        throw std::runtime_error("upstream image copy/clear selected");')
  x=x.replace('// Perform image copy','throw std::runtime_error("upstream image copy selected");\n    // Perform image copy').replace('// Perform image clear','throw std::runtime_error("upstream image clear selected");\n    // Perform image clear').replace('                // Assume all slices were updates','                throw std::runtime_error("upstream meta clear selected");\n                // Assume all slices were updates')
  x=x.replace('    texture_cache.RunGarbageCollector();','    // Frozen cut: retain resources; GC intentionally disabled.').replace('    buffer_cache.RunGarbageCollector();','')
  x=x.replace('    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);','    E3::guest->CheckFrozen();\n    E3::guest->CheckRequiredProtection();\n    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);\n    E3::guest->RecordDispatch();')
  x=x.replace('Shader::PushData& push_data) {','Shader::PushData& push_data) {\n    E3::guest->CountBind();')
  x=x.replace('                const u64 offset =\n                    vk_buffer.Copy(stage.flattened_ud_buf.data(), ubo_size, alignment);','                E3::HostSpanScope host_span(stage.flattened_ud_buf.data(),ubo_size);\n                const u64 offset =\n                    vk_buffer.Copy(stage.flattened_ud_buf.data(), ubo_size, alignment);')
  x=x.replace('                    const u64 offset = vk_buffer.Copy(planes.data(), ubo_size, alignment);','                    E3::HostSpanScope host_span(planes.data(),ubo_size);\n                    const u64 offset = vk_buffer.Copy(planes.data(), ubo_size, alignment);')
  return x
 adapt('video_core/renderer_vulkan/vk_rasterizer.cpp',raster)
 adapt('video_core/renderer_vulkan/vk_shader_hle.cpp',lambda x:x.replace('        return ExecuteCopyShaderHLE(info, cs_program, rasterizer);','        throw std::runtime_error("upstream HLE copy selected");'))
 adapt('video_core/renderer_vulkan/vk_shader_util.cpp',lambda x:x.replace('<glslang/SPIRV/GlslangToSpv.h>','<SPIRV/GlslangToSpv.h>'))

 def cache(x):
  x=x.replace('#include "video_core/texture_cache/texture_cache.h"','#include "video_core/texture_cache/texture_cache.h"\n#include <vk_mem_alloc.h>')
  for name,val in [('StagingBufferSize','32_MB'),('DownloadBufferSize','16_MB'),('UboStreamBufferSize','4_MB'),('DeviceBufferSize','16_MB')]:x=sub_once(r'('+name+r' = )[^;]+;',r'\g<1>'+val+';',x)
  # Instrument original ObtainBuffer and retain its implementation.
  pattern=r'(BufferCache::ObtainBuffer\([^\{]+\{)';x=sub_once(pattern,r'\1\n    E3::guest->CountObtain();',x)
  # Keep the original synchronous download algorithm but make its writeback explicit,
  # checked, destination-only and ordered after transfer completion/invalidation.
  old='''            memory->TryWriteBacking(std::bit_cast<u8*>(copy_device_addr), download + dst_offset,
                                    copy.size);'''
  assert old in x
  x=x.replace('    cmdbuf.copyBuffer(buffer.buffer, download_buffer.Handle(), copies);','''    cmdbuf.copyBuffer(buffer.buffer, download_buffer.Handle(), copies);
    const vk::MemoryBarrier2 host_barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
    cmdbuf.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&host_barrier});''')
  x=x.replace('            const u64 dst_offset = copy.dstOffset - offset;','            const u64 dst_offset = copy.dstOffset - offset;\n            if(copy.dstOffset<offset||dst_offset>total_size_bytes||copy.size>total_size_bytes-dst_offset)\n                throw std::runtime_error("download host span outside mapped extent");')
  x=x.replace(old,'''            E3::HostSpanScope download_span(download + dst_offset,copy.size);
            E3::guest->Write(copy_device_addr,download + dst_offset,copy.size);''')
  x=x.replace('''    if constexpr (async) {
        scheduler.DeferOperation(write_data);
    } else {
        scheduler.Finish();
        write_data();
    }''','''    if constexpr (async) {
        throw std::runtime_error("async download outside retained compute cut");
    } else {
        scheduler.Finish();
        if(vmaInvalidateAllocation(instance.GetAllocator(),download_buffer.buffer.allocation,offset,total_size_bytes)!=VK_SUCCESS)
            throw std::runtime_error("post-fence download invalidate");
        E3::guest->DownloadFenceReached();
        write_data();
    }''')
  return x
 adapt('video_core/buffer_cache/buffer_cache.cpp',cache)

 def pipeline(x):
  x='#include "f952_compute_memory.h"\n'+x
  x=x.replace('    LOG_INFO(Render_Vulkan, "Compiling {} shader', '    E3::guest->CountCompile();\n    info.pgm_base=E3::GuestProgramBase(info.pgm_base);\n    LOG_INFO(Render_Vulkan, "Compiling {} shader')
  x=x.replace('info.pgm_base = params.Base();','info.pgm_base = E3::GuestProgramBase(params.Base());')
  x='#include <unordered_set>\n'+x
  x=x.replace('PipelineCache::~PipelineCache() = default;','''PipelineCache::~PipelineCache() {
    // The retained fixture finishes the scheduler before cache destruction.
    graphics_pipelines.clear();compute_pipelines.clear();
    if(std::getenv("ME1_CACHE_KEEP_MODULE"))return; // Negative lifetime gate only.
    std::unordered_set<vk::ShaderModule> destroyed;
    for(auto& entry:program_cache)for(auto& m:entry.second->modules)
        if(m.module && destroyed.insert(m.module).second)instance.GetDevice().destroyShaderModule(m.module);
}''')

  old='    const auto ir_program = Shader::TranslateProgram(code, pools, info, runtime_info, profile);'
  assert old in x
  x=x.replace(old,old+"\n    for(auto* block:ir_program.post_order_blocks)for(auto& inst:block->Instructions())if(inst.GetOpcode()==Shader::IR::Opcode::ReadConst)throw std::runtime_error(\"ReadConst outside frozen inline cut\");\n    if(info.translation_failed||info.uses_dma||info.srt_info.walker_func||!info.images.empty()||!info.samplers.empty())throw std::runtime_error(\"outside frozen inline buffer cut\");")

  marker='    using namespace Common::FS;';start=x.index('std::optional<std::vector<u32>> PipelineCache::GetShaderPatch') if 'std::optional<std::vector<u32>> PipelineCache::GetShaderPatch' in x else x.index('PipelineCache::GetShaderPatch')
  a=x.index(marker,start);x=x[:a]+'    if (!EmulatorSettings.IsPatchShaders()) return {};\n'+x[a:]
  return x
 adapt('video_core/renderer_vulkan/vk_pipeline_cache.cpp',pipeline)
 def instance(x):
  a=x.index('    if (enable_validation)',x.index('Instance::Instance(Frontend::WindowSDL&'));b=x.index('\nInstance::~Instance()');body=x[a:b].rstrip();assert body.endswith('}')
  x=x.replace('physical_devices{EnumeratePhysicalDevices(instance)} {}','physical_devices{EnumeratePhysicalDevices(instance)} {\n const s32 physical_device_index=-1;\n'+body)
  block='    ASSERT_MSG(add_extension(VK_KHR_SWAPCHAIN_EXTENSION_NAME),\n               "Required Vulkan extension unavailable: {}", VK_KHR_SWAPCHAIN_EXTENSION_NAME);'
  assert block in x
  x=x.replace(block,'    // Headless compute scope: no swapchain or surface is created.')
  x=x.replace('    ImGui::Core::Shutdown(GetDevice());','    // No ImGui state in this headless bank.')
  return x.replace('    vmaDestroyAllocator(allocator);','    vmaDestroyAllocator(allocator);allocator=nullptr;\n    device.reset(); // Keep debug_callback alive through device destruction.')
 adapt('video_core/renderer_vulkan/vk_instance.cpp',instance)
 def platform(x):
  x='#include "f952_compute_validation.h"\n'+x
  x=x.replace('        level = spdlog::level::err;','        ++E3::validation_errors;\n        level = spdlog::level::err;')
  return x.replace('syncval_submit_time_validation','syncval_full_validation')
 adapt('video_core/renderer_vulkan/vk_platform.cpp',platform)

 adapt('video_core/renderer_vulkan/vk_scheduler.cpp',lambda x:x.replace('    ImGui::Core::TextureManager::Submit();','    // No ImGui submissions in this headless bank.'))
 from f952_inline_srt_portable import portable
 rel='shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
 save('srt_inline_portable.cpp',portable(source(rel)),s/'src'/rel)
 (o/'adaptations.patch').write_text(''.join(patch),encoding='utf-8')
 return inc,generated
