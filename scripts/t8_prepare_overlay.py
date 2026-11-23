"""Generate explicit Switch-only host bridges from pristine f952; do not edit T5."""
from pathlib import Path
import difflib,json,shutil,re
root=Path.home()/'e3-t8-videocore-20261123';u=Path.home()/'e3-t5-f952-20261123/upstream';inc=root/'include';src=root/'src';patch=[]
def save(rel,text):
 dest=(src/rel if rel.endswith('.cpp') else inc/rel);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(text)
 original=u/'src'/rel
 if original.exists():patch.extend(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True),fromfile='a/src/'+rel,tofile='b/src/'+rel))
def switch(rel,text):save(rel,'#ifdef __SWITCH__\n'+text+'\n#else\n'+(u/'src'/rel).read_text()+'\n#endif\n')
# Plain captured VideoOut ABI declarations; no PC Asio event-loop backend.
x=(u/'src/core/libraries/kernel/equeue.h').read_text();a=x.index('namespace Libraries::Kernel {');b=x.index('struct EqueueEvent {',a)
switch('core/libraries/kernel/equeue.h','#pragma once\n#include "common/types.h"\n'+x[a:b]+'\n}\n')
x=(u/'src/common/rdtsc.h').read_text();x=x.replace('mrs %0, cntvct_el0','mrs %0, cntpct_el0');switch('common/rdtsc.h',x)
switch('sdl_window.h','''#pragma once
#include "common/types.h"
struct NWindow;
extern "C" NWindow* nwindowGetDefault(void);
namespace Frontend {
enum class WindowSystemType:u8 {Headless,Switch,Windows,X11,Wayland,Metal};
// Compatibility spelling only: no SDL implementation or ImGui dependency.
struct WindowSDL {
 u32 width=1920,height=1080;NWindow* nwindow=nwindowGetDefault();
 struct Info {WindowSystemType type=WindowSystemType::Switch;};
 Info GetWindowInfo()const{return {};}
 u32 GetWidth()const{return width;}u32 GetHeight()const{return height;}
};
}
''')
switch('video_core/page_manager.cpp','''#include <cstdio>
#include "video_core/page_manager.h"
namespace VideoCore {
struct PageManager::Impl{};
static void explicit_tracking(){static const bool once=[]{std::fprintf(stderr,"T8 PageManager explicit tracking: no recoverable traps\\n");return true;}();(void)once;}
PageManager::PageManager(Vulkan::Rasterizer*):impl(std::make_unique<Impl>()){explicit_tracking();}
PageManager::~PageManager()=default;
void PageManager::OnGpuMap(VAddr,size_t){}
void PageManager::OnGpuUnmap(VAddr,size_t){}
template<bool track>void PageManager::UpdatePageWatchers(VAddr,u64)const{}
template<bool track,bool read>void PageManager::UpdatePageWatchersForRegion(VAddr,RegionBits&)const{}
template void PageManager::UpdatePageWatchers<true>(VAddr,u64)const;
template void PageManager::UpdatePageWatchers<false>(VAddr,u64)const;
template void PageManager::UpdatePageWatchersForRegion<true,true>(VAddr,RegionBits&)const;
template void PageManager::UpdatePageWatchersForRegion<true,false>(VAddr,RegionBits&)const;
template void PageManager::UpdatePageWatchersForRegion<false,true>(VAddr,RegionBits&)const;
template void PageManager::UpdatePageWatchersForRegion<false,false>(VAddr,RegionBits&)const;
}
''')
for rel in ['video_core/renderer_vulkan/vk_instance.cpp','video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_swapchain.cpp']:
 x=(u/'src'/rel).read_text();x=re.sub(r'#include "imgui/[^"\n]+"','',x)
 # Remove only standalone frontend lifecycle callbacks; no GCN/render state changes.
 x=x.replace('    ImGui::Core::Shutdown(GetDevice());','').replace('    ImGui::Core::TextureManager::Submit();','').replace('    ImGui::Core::Initialize(instance, window, image_count, surface_format.format);','')
 x=re.sub(r'    ImGui::Core::OnSurfaceFormatChange\([^;]+;','',x,flags=re.S)
 switch(rel,x)
rel='video_core/renderer_vulkan/vk_platform.cpp';x=(u/'src'/rel).read_text();a=x.index('// Include the vulkan platform specific header');b=x.index('#include <vector>',a);x=x[:a]+'#define VK_USE_PLATFORM_VI_NN\n'+x[b:]
a=x.index('    const auto& window_info =');b=x.index('\n}',a);x=x[:a]+'''    const VkViSurfaceCreateInfoNN info{VK_STRUCTURE_TYPE_VI_SURFACE_CREATE_INFO_NN,nullptr,0,emu_window.nwindow};
    const auto create=reinterpret_cast<PFN_vkCreateViSurfaceNN>(vkGetInstanceProcAddr(VkInstance(instance),"vkCreateViSurfaceNN"));
    ASSERT_MSG(create,"VK_NN_vi_surface unavailable");VkSurfaceKHR surface{};
    const auto rc=create(VkInstance(instance),&info,nullptr,&surface);
    ASSERT_MSG(rc==VK_SUCCESS,"VI surface failed {}",int(rc));return vk::SurfaceKHR(surface);'''+x[b:]
x=x.replace('    switch (window_type) {','    switch (window_type) {\n    case Frontend::WindowSystemType::Switch: extensions.push_back(VK_NN_VI_SURFACE_EXTENSION_NAME);break;',1)
x=x.replace('namespace Vulkan {','extern \"C\" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance,const char*);\nnamespace Vulkan {',1)
x=x.replace('    static vk::detail::DynamicLoader dl;\n    VULKAN_HPP_DEFAULT_DISPATCHER.init(\n        dl.getProcAddress<PFN_vkGetInstanceProcAddr>("vkGetInstanceProcAddr"));','    VULKAN_HPP_DEFAULT_DISPATCHER.init(&vkGetInstanceProcAddr);')
switch(rel,x)
(root/'switch-host-bridges.patch').write_text(''.join(patch));print('overlay generated',len(patch),'diff lines')
