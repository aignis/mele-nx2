#!/usr/bin/env python3
"""T590: snapshot current NRO54 inputs and adapt only the Linux platform boundary."""
from pathlib import Path
import argparse,hashlib,json,re,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t285';OVER=OUT/'overlay'
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,default=Path('/home/icasula/e2-integration-me1/out/nro54-library/tree'));p.add_argument('--command',type=Path,default=Path('/home/icasula/e2-integration-me1/out/nro54-library/backend.cpp.o.json'));p.add_argument('--upstream',type=Path,default=Path('/home/icasula/e3-t5-f952-20261123/upstream'));a=p.parse_args();UP=a.upstream
if OVER.exists():raise SystemExit('Refuse to overwrite a prepared snapshot')
shutil.copytree(a.tree,OVER,symlinks=True)
provenance=[]
def arena_wrapper(text):
 lines=text.splitlines(keepends=True)
 for start,line in enumerate(lines):
  if line.strip()!='#ifdef __SWITCH__':continue
  depth=1;has_else=False
  for end in range(start+1,len(lines)):
   directive=lines[end].lstrip()
   if re.match(r'#\s*(if|ifdef|ifndef)\b',directive):depth+=1
   elif re.match(r'#\s*endif\b',directive):
    depth-=1
    if not depth:break
   elif re.match(r'#\s*else\b',directive) and depth==1:has_else=True
  if depth==0 and has_else and not ''.join(lines[end+1:]).strip():
   lines[start]=line.replace('__SWITCH__','T285_ARENA');return ''.join(lines)
 return text
for src in sorted(OVER.rglob('*')):
 if not src.is_file() or src.suffix not in ['.h','.hpp','.cpp']:continue
 if src.suffix=='.cpp' and src.relative_to(OVER).parts[0] not in ['video_core','shader_recompiler'] and src.name not in ['backend.cpp','platform.cpp']:continue
 text=src.read_text();provenance.append({'relative':str(src.relative_to(OVER)),'sha256':hashlib.sha256(src.read_bytes()).hexdigest()})
 text=arena_wrapper(text).replace('cntpct_el0','cntvct_el0')
 if src.name=='t8_dirty_scanner.h':text=text.replace('#ifdef __SWITCH__','#if defined(__SWITCH__) || defined(T285_ARENA)')
 if src.name=='srt_runtime.h':text=text.replace('#ifdef __SWITCH__','#if defined(__SWITCH__) || defined(T285_ARENA)').replace('#ifndef __SWITCH__','#if !defined(__SWITCH__) && !defined(T285_ARENA)')
 if src.name=='t8_guest_memory.h':text=text.replace('#ifdef __SWITCH__','#ifdef T285_ARENA')
 if src.relative_to(OVER).as_posix()=='core/emulator_settings.h':text=text.replace('bool IsPipelineCacheEnabled()const{return true;}','bool IsPipelineCacheEnabled()const{return false;}')
 if src.name=='vk_pipeline_cache.cpp':
  needle='    Storage::DataBase::Instance().Open(&profile,sizeof(profile));'
  assert text.count(needle)==1
  text=text.replace(needle,'''    {FILE* dump=std::fopen("t590-vulkan-profile.bin","wb");
     if(!dump)throw std::runtime_error("T590 Vulkan profile dump open failed");
     const bool written=std::fwrite(&profile,1,sizeof(profile),dump)==sizeof(profile);
     const int close_rc=std::fclose(dump);
     if(!written || close_rc)throw std::runtime_error("T590 Vulkan profile dump write failed");
     std::fprintf(stderr,"T590_VULKAN_PROFILE bytes=%zu persistence=disabled_missing_build_id\\n",sizeof(profile));}
'''+needle,1)
 if src.name=='texture_cache.cpp':text=text.replace('#ifndef __SWITCH__\n#include <atomic>\nextern "C" { std::atomic<uint64_t> t450_gpu_dirty_marks{0}; }','#if !defined(__SWITCH__) && !defined(T285_ARENA)\n#include <atomic>\nextern "C" { std::atomic<uint64_t> t450_gpu_dirty_marks{0}; }',1)
 if src.name=='sdl_window.h':text=text.replace('NWindow* nwindow=nwindowGetDefault()','NWindow* nwindow=nullptr').replace('type=WindowSystemType::Switch','type=WindowSystemType::Headless')
 if src.name=='vk_platform.cpp':
  begin=text.index('    const VkViSurfaceCreateInfoNN info');end=text.index('\n}',begin)
  text=text[:begin]+'    return {}; // headless WSI; Vulkan image output uses native_readback\n'+text[end:]
 src.write_text(text)
backend=(OVER/'backend.cpp').read_text()
# Select only arena/ownership branches; all Horizon diagnostics stay compiled out.
for first in [' Frontend::WindowSDL window;',' return addr>=',' T8::mapped.clear();',' if(!guest_base)return -EINVAL;','  std::filesystem::create_directories','  Common::PSFAttributes attributes{};','  next->rasterizer->MapMemory',' invalidations.Open(Core::MemoryManager']:
 backend=backend.replace('#ifdef __SWITCH__\n'+first,'#ifdef T285_ARENA\n'+first)
backend=backend.replace('!native_window || !width','!width').replace('(reinterpret_cast<uintptr_t>(guest_base)&0xffff)','(reinterpret_cast<uintptr_t>(guest_base)&0xfff)')
backend=backend.replace('std::filesystem::create_directories("sdmc:/me1/t8-cache")','std::filesystem::create_directories("cache")')
backend=backend.replace('next->swapchain=std::make_unique<Vulkan::Swapchain>(*next->instance,next->window);','')
backend=backend.replace('output_buffer(c,index,"present",true);','output_buffer(c,index,"present",false);')
backend=backend.replace('const auto props=physical.getProperties();','const auto props=physical.getProperties();\n   std::fprintf(stderr,"T285_DEVICE name=%s type=%u\\n",props.deviceName.data(),unsigned(props.deviceType));')
(OVER/'backend.cpp').write_text(backend)
platform=(OVER/'platform.cpp').read_text().replace('#include "lift_session.h"','').replace('#include "lift_2c0.h"','')
platform=platform.replace('char path[512];if(!lift_session_path(path,sizeof path,"sdmc:/me1/t8-upstream.log"))std::abort();','const char* path="upstream.log";')
platform=platform.replace('(void)lift_session_failure("assert","upstream_assert",INT64_MIN,0,-1,0);','').replace(' lift_2c0_bind(name,0);','')
(OVER/'platform.cpp').write_text(platform)
original=json.loads(a.command.read_text());include=[v for v in original if v.startswith('-I') and '/opt/devkitpro' not in v]
include=[v.replace(str(a.tree),str(OVER)) for v in include]
include=['-I'+str(OVER),*include,'-I'+str(UP/'externals/sirit/src')]
flags=['--target=aarch64-linux-gnu','--sysroot='+str(OUT/'sysroot'),'-stdlib=libc++','-nostdinc++','-isystem',str(OUT/'sysroot/usr/lib/llvm-19/include/c++/v1'),'-O2','-g','-std=gnu++23','-fexperimental-library','-DNDEBUG','-DT285_ARENA','-DME1_PC_PIPELINE_CACHE_OVERLAY=1','-DME1_HOST_IMPORT_BUFFERS=1','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0','-DT8B_NATIVE_DIAGNOSTICS','-ffunction-sections','-fdata-sections','-Wno-ignored-attributes','-MD',*include,'-include',str(OVER/'t8_guest_memory.h')]
flags.append('-DT590_DIAGNOSTIC_BUILD=\"'+hashlib.sha256(json.dumps(provenance,sort_keys=True).encode()).hexdigest()[:32]+'\"')
(OUT/'flags.json').write_text(json.dumps(flags,indent=2))
video=[x for x in (UP/'src/video_core').rglob('*.cpp') if x.name not in ['vk_presenter.cpp','renderdoc.cpp'] and 'host_passes' not in x.parts]
sources=video+list((UP/'src/shader_recompiler').rglob('*.cpp'))+list((UP/'externals/sirit/src').rglob('*.cpp'))
items=[]
for src in sources:
 rel=src.relative_to(UP);candidate=OVER/rel
 if not candidate.exists():candidate=OVER/str(rel).removeprefix('src/')
 items.append(str(candidate if candidate.exists() else src))
items.extend(str(OVER/f) for f in ['backend.cpp','platform.cpp'])
items.extend(str(UP/'src/common'/f) for f in ['spin_lock.cpp','io_file.cpp','recursive_lock.cpp','serdes.cpp','number_utils.cpp'] if (UP/'src/common'/f).exists())
# Reuse the existing GPU image->buffer readback. Only file serialization changes:
# emit PPM with std::ofstream, avoiding a new libpng installation in the sysroot.
readback=(Path('/home/icasula/e2-integration-me1/tests/t8b_native/readback.cpp')).read_text()
readback=readback.replace('#include <png.h>','#include <vector>')
readback=readback.replace('format!=vk::Format::eB8G8R8A8Srgb && format!=vk::Format::eR8G8B8A8Srgb','format!=vk::Format::eB8G8R8A8Srgb && format!=vk::Format::eR8G8B8A8Srgb && format!=vk::Format::eB8G8R8A8Unorm && format!=vk::Format::eR8G8B8A8Unorm')
start=readback.index(' png_image png{};');end=readback.index('\n {std::ofstream f(prefix+".rgba"',start)
readback=readback[:start]+r''' const bool bgra=format==vk::Format::eB8G8R8A8Srgb || format==vk::Format::eB8G8R8A8Unorm;
 std::vector<unsigned char> rgb(size_t(width)*height*3);
 const auto* rgba=static_cast<const unsigned char*>(mapped.pMappedData);
 for(size_t pixel=0;pixel<size_t(width)*height;++pixel){rgb[pixel*3]=rgba[pixel*4+(bgra?2:0)];rgb[pixel*3+1]=rgba[pixel*4+1];rgb[pixel*3+2]=rgba[pixel*4+(bgra?0:2)];}
 {std::ofstream f(prefix+".ppm",std::ios::binary);f<<"P6\n"<<width<<" "<<height<<"\n255\n";f.write(reinterpret_cast<const char*>(rgb.data()),rgb.size());if(!f)throw std::runtime_error("PPM readback write");}
'''+readback[end:]
readback=readback.replace('T8B_NATIVE PNG=%s','T8B_NATIVE IMAGE=%s').replace('(prefix+".png").c_str()','(prefix+".ppm").c_str()')
(OVER/'readback.cpp').write_text(readback)
items.extend([str(OVER/'readback.cpp'),str(OVER/'t8_diag_switches.cpp')])
from diagnostics import prepare_diagnostics
prepare_diagnostics(ROOT,OUT,OVER,items)
(OUT/'sources.json').write_text(json.dumps(items,indent=2))
(OUT/'source-inputs.json').write_text(json.dumps({'tree':str(a.tree),'command':str(a.command),'inputs':provenance},indent=2))
guard=OUT/'t196-platform-guards'
subprocess.run([sys.executable,str(ROOT/'scripts/t196_buffer_overlay.py'),'--source',str(OVER),'--cache-source',str(OVER),'--output',str(guard),'--guard-existing'],check=True)
shutil.copyfile(guard/'src/video_core/buffer_cache/buffer.cpp',OVER/'video_core/buffer_cache/buffer.cpp')
print('prepared current snapshot',len(items),'translation units')
