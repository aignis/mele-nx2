"""Read-only source comparison, pinned snapshots; no build or device access."""
from pathlib import Path
import subprocess,json,re,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t3013');O.mkdir(exist_ok=True)
U='/home/icasula/investigador-masseffect-nx';F='/home/icasula/e4-t2889-masseffect-nx';P='/mnt/v/masseffect/me1-sw2/.relevo/worktrees/t2432-collector'
def git(p,*a):return subprocess.check_output((['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'] if p==P else ['git','-C',p])+list(a),text=True)
u=git(U,'rev-parse','HEAD').strip();f=git(F,'rev-parse','HEAD').strip();p=git(P,'rev-parse','integration/me1').strip();rows=[]
requests={U:{
'sdk/src/core/threading_switch.cpp':r'affinity|Affinity|core|Core|Create|CreateThread|SetThread|Mask',
'sdk/src/graphics/command_processor.cpp':r'CommandProcessor::|worker|thread|Thread|Wait',
'sdk/src/graphics/vulkan/command_processor.cpp':r'VulkanCommandProcessor::(SetupContext|IssueDraw|IssueCopy|PerformSwap|BeginSubmission|EndSubmission)|Submit|pipeline_cache_|texture_cache_',
'sdk/src/graphics/vulkan/pipeline_cache.cpp':r'PipelineCache::|pipeline_creation|pipeline_cache|LoadShader|hash|Hash',
'sdk/src/graphics/vulkan/shared_memory.cpp':r'VulkanSharedMemory::|watch|Watch|Page|Invalidate',
'sdk/src/ui/vulkan/vulkan_presenter.cpp':r'VulkanPresenter::|present_mode|FIFO|MAILBOX|vkQueuePresentKHR|vkAcquireNextImage',
'sdk/src/codegen/builders/memory.cpp':r'::|base|MEMORY|Load|Store',
'sdk/include/rex/ppc/function.h':r'indirect|lookup|Lookup|Function',
'app/src/native/me_render_ring.cpp':r'^[a-zA-Z_].*\(|thread|affinity|core',
'app/src/native/me_ring_wait.cpp':r'^[a-zA-Z_].*\(|wait|Wait|yield',
'app/src/native/masseffect/masseffect_deferred_recording.cpp':r'^[a-zA-Z_].*\(|thread|Thread|cache',
'app/src/native/masseffect/masseffect_native_draws.cpp':r'^[a-zA-Z_].*\(|cache|Cache',
'app/src/native/me_shader_load_memo.h':r'^[a-zA-Z_].*\(|hash|cache|Cache',
'app/src/native/me_hot_call.h':r'^[a-zA-Z_].*\(|indirect|lookup|Lookup',
'sdk/include/rex/ppc/indirect_dispatch.h':r'Lookup|Register|Initialize|Resolve',
'sdk/src/system/xmemory.cpp':r'XMemory::|physical|Physical|base|Base',
},P:{
'renderer/base133/layers/09/liverpool.cpp':r'Liverpool::|process_thread|CondvarWait',
'runtime/switch/source/lift_affinity_policy.h':r'inline |LIFT_T73_SIX_CORE',
'runtime/switch/source/lift_threads.c':r'^static .*\(|^void .*\(|native_verify_affinity|native_apply|native_core_mask',
'runtime/switch/source/lift_videocore_bridge.c':r'^static .*\(|^[a-zA-Z_].*\(|submit|Submit|flip|Flip',
'runtime/switch/source/lift_safe_dispatch.h':r'^[a-zA-Z_].*\(|lookup|Lookup|cache|Cache',
'runtime/bare/dispatch_guest.S':r'^\w.*:|_recomp_lookup|br |blr ',
'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_cache.cpp':r'PipelineCache::|Find|Load|Compile|hash|Hash',
'renderer/base133/base/video_core/renderer_vulkan/vk_swapchain.cpp':r'Swapchain::|FIFO|MAILBOX|vkQueuePresent|acquireNext|presentKHR',
'renderer/base133/layers/10/vk_scheduler.cpp':r'Scheduler::|Submit|Flush|Wait|state',
'renderer/base133/layers/01/vk_rasterizer.cpp':r'Rasterizer::|pipeline_cache|buffer_cache|texture_cache',
'renderer/base133/layers/01/buffer_cache.cpp':r'BufferCache::|Invalidate|Obtain|Synchronize|Register',
'runtime/switch/source/lift_guest_arena.c':r'^[a-zA-Z_].*\(|mmap|svcSetHeap|GUEST_SIZE',
}}
for repo,files in requests.items():
 pin=u if repo==U else p
 for path,pattern in files.items():
  try:text=git(repo,'show',pin+':'+path)
  except subprocess.CalledProcessError:continue
  matches=[dict(line=i+1,text=line)for i,line in enumerate(text.splitlines())if re.search(pattern,line)]
  rows.append(dict(repo=repo,commit=pin,path=path,sha256=hashlib.sha256(text.encode()).hexdigest(),matches=matches))
  print(path,':',len(matches),'matches');print('\n'.join(str(x['line'])+':'+x['text']for x in matches[:24]))
(O/'source-evidence.json').write_text(json.dumps(dict(upstream=u,fork=f,ps4=p,rows=rows),indent=2)+'\n')
(O/'fork.diff').write_text(git(F,'diff',u,f))
