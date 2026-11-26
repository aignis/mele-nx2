#!/usr/bin/env python3
"""T285: reuse the T171 arena adapters with a headless Linux AArch64 platform."""
from pathlib import Path
import json, re, shutil
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'out/t285'; OVER=OUT/'overlay'
BANK=Path('/home/icasula/e3-t171-bank'); UP=Path('/home/icasula/e3-t5-f952-20261123/upstream')
for part in ['include','src']:
 for src in (BANK/'overlay'/part).rglob('*'):
  if not src.is_file():continue
  dst=OVER/part/src.relative_to(BANK/'overlay'/part);dst.parent.mkdir(parents=True,exist_ok=True)
  text=src.read_text().replace('__SWITCH__','T285_ARENA').replace('cntpct_el0','cntvct_el0')
  if src.name=='t8_frame_profile.h':text=text.replace('#ifdef T285_ARENA','#if 0')
  if src.name=='sdl_window.h':text=text.replace('NWindow* nwindow=nwindowGetDefault()','NWindow* nwindow=nullptr').replace('type=WindowSystemType::Switch','type=WindowSystemType::Headless')
  if src.name=='vk_platform.cpp':
   a=text.index('    const VkViSurfaceCreateInfoNN info');b=text.index('\n}',a)
   text=text[:a]+'    return {}; // T285 headless, all rendering remains on Vulkan\n'+text[b:]
  if src.name=='vk_instance.cpp':
   decl='extern "C" PFN_vkVoidFunction t285_device_proc(VkDevice,const char*);\nextern "C" void t285_set_device_proc(PFN_vkGetDeviceProcAddr);\n'
   text=text.replace('namespace Vulkan {',decl+'namespace Vulkan {',1)
   text=text.replace('    const VmaVulkanFunctions functions = {','    t285_set_device_proc(VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr);\n    const VmaVulkanFunctions functions = {',1)
   text=text.replace('.vkGetDeviceProcAddr = VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr,','.vkGetDeviceProcAddr = t285_device_proc,',1)
  dst.write_text(text)
backend=(ROOT/'renderer/switch_videocore/abi/backend.cpp').read_text().replace('__SWITCH__','T285_ARENA')
backend=backend.replace('#include <switch.h>','')
backend=backend.replace('!native_window || !width','!width')
backend=backend.replace('(reinterpret_cast<uintptr_t>(guest_base)&0xffff)', '(reinterpret_cast<uintptr_t>(guest_base)&0xfff)')
backend=backend.replace('props.deviceName.data(),unsigned(props.deviceType)', 'props.deviceName.data(),unsigned(props.deviceType)')
backend=backend.replace('std::filesystem::create_directories("sdmc:/me1/t8-cache");','')
backend=backend.replace('next->swapchain=std::make_unique<Vulkan::Swapchain>(*next->instance,next->window);','')
backend=backend.replace('output_buffer(c,index,"present",true);','output_buffer(c,index,"present",false);')
backend=backend.replace('c.drain();}\n#if !defined', 'c.drain();std::fprintf(stderr,"T285_SUBMIT_OK pid=%d dwords=%zu\\n",getpid(),dcb[i].size());std::fflush(stderr);if(std::getenv("T285_SMOKE")){sleep(2);std::_Exit(0);} }\n#if !defined')
backend=backend.replace('props.vendorID,props.deviceID,props.driverVersion,family,bits,props.limits.timestampPeriod,','props.vendorID,props.deviceID,props.driverVersion,family,bits,props.limits.timestampPeriod,')
backend=backend.replace('const auto props=physical.getProperties();','const auto props=physical.getProperties();\n   std::fprintf(stderr,"T285_DEVICE pid=%d name=%s type=%u\\n",getpid(),props.deviceName.data(),unsigned(props.deviceType));')
(OVER/'backend.cpp').write_text(backend)
platform=(ROOT/'renderer/switch_videocore/platform.cpp').read_text()
platform=platform.replace('#include "lift_session.h"','').replace('#include "lift_2c0.h"','')
platform=platform.replace('char path[512];if(!lift_session_path(path,sizeof path,"sdmc:/me1/t8-upstream.log"))std::abort();','const char* path="upstream.log";')
platform=platform.replace('(void)lift_session_failure("assert","upstream_assert",INT64_MIN,0,-1,0);','')
platform=platform.replace(' lift_2c0_bind(name,0);','')
(OVER/'platform.cpp').write_text(platform)
flags=json.loads(Path('/home/icasula/e3-t8-videocore-20261123/toolchain-flags.json').read_text())['flags']
flags=[x.replace('/home/icasula/e3-t8-videocore-20261123/include',str(OVER/'include')) for x in flags if x.startswith('-I') and '/opt/devkitpro/' not in x]
flags=['--target=aarch64-linux-gnu','--sysroot='+str(OUT/'sysroot'),'-stdlib=libc++','-nostdinc++','-isystem',str(OUT/'sysroot/usr/lib/llvm-19/include/c++/v1'),'-O2','-g','-std=gnu++23','-fexperimental-library','-DNDEBUG','-DT285_ARENA','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-ffunction-sections','-fdata-sections','-Wno-ignored-attributes',*flags,'-I'+str(UP/'externals/sirit/src'),'-I'+str(ROOT/'runtime/switch/source'),'-include',str(OVER/'include/t8_guest_memory.h')]
(OUT/'flags.json').write_text(json.dumps(flags,indent=2))
sources=json.loads(Path('/home/icasula/e3-t8-videocore-20261123/source-manifest.json').read_text())
items=[]
for rel in sum(sources.values(),[]):
 f=OVER/rel
 # overlay src paths already correspond to upstream src paths
 if not f.exists():f=UP/rel
 items.append(str(f))
items += [str(OVER/'backend.cpp'),str(OVER/'platform.cpp'),str(ROOT/'tests/t285_phase1/vulkan_trace.cpp')]
items += [str(UP/'src/common'/f) for f in ['spin_lock.cpp','io_file.cpp','recursive_lock.cpp','serdes.cpp','number_utils.cpp'] if (UP/'src/common'/f).exists()]
(OUT/'sources.json').write_text(json.dumps(items,indent=2))
print('prepared',len(items),'translation units')
