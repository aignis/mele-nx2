"""T855 PC bank with relocated Switch guest arena; explicit opt-in. Upstream is read only."""
from pathlib import Path
import argparse,sys,shutil,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'out/t772'
OUT=ROOT/'out/t854'
UP=BASE/'upstream'

def prepare():
 h=OUT/'harness'; h.mkdir(parents=True,exist_ok=True)
 assert hashlib.sha256((BASE/'harness/main.cpp').read_bytes()).hexdigest()=='3de2737ef72e7eba4f59237dbbf1d6fe69bf0e7fcb87e8a806476ed422e0d6b0', 'frozen T853 main.cpp changed'
 assert hashlib.sha256((BASE/'harness/backend.cpp').read_bytes()).hexdigest()=='1c92b408a941a2aa3f7112ac0e0fbada4f6f9c7a1e0d6c40f5c89e99b434ec76', 'frozen T853 backend.cpp changed'
 shutil.copytree(BASE/'harness',h,dirs_exist_ok=True)
 # Use the frozen harness generator, removing the entire T850/T853 mapping plan.
 p=h/'main.cpp'; s=p.read_text()
 a=s.index('  struct Region'); b=s.index('  const auto& info=',a)
 s=s[:a]+(Path(__file__).with_name('t854_arena.inc')).read_text()+s[b:]
 s=s.replace('  t800_va("before_Memory_Instance"); auto* memory=Core::Memory::Instance(); t800_va("after_Memory_Instance");','')
 s=s.replace('  t800_va("before_vulkan"); trace("init",lift_vc_init(window,1920,1080,nullptr,0x100000000ULL));','')
 s=s.replace('std::memset(reinterpret_cast<void*>(sub.dcb)', 'std::memset(T8::GuestToHost(sub.dcb,sub.dcb_bytes)')
 s=s.replace('std::memset(reinterpret_cast<void*>(sub.ccb)', 'std::memset(T8::GuestToHost(sub.ccb,sub.ccb_bytes)')
 s='#define XXH_INLINE_ALL\n#include <xxhash.h>\n#include "t8_guest_memory.h"\n'+s
 p.write_text(s)
 # Reuse the address bridge transformations, not the Switch frontend or Vulkan surface.
 sys.path.insert(0,str(ROOT/'scripts'))
 script=(ROOT/'scripts/t8_prepare_overlay.py').read_text()
 changes=script[script.index('changes={'):script.index("x=(u/'externals/sirit")]
 ns={'u':UP,'switch':lambda rel,text: save(rel,text)}
 inc=OUT/'include'; src=OUT/'src'; sources=[]
 def save(rel,text):
  dest=(src if rel.endswith('.cpp') else inc)/rel
  dest.parent.mkdir(parents=True,exist_ok=True)
  text='#include "t8_guest_memory.h"\n'+text
  dest.write_text(text)
  if rel.endswith('.cpp'):sources.append(rel)
 for rel in ['video_core/amdgpu/pm4_cmds.h','video_core/amdgpu/regs_shader.h']:
  x=(UP/'src'/rel).read_text()
  if rel.endswith('pm4_cmds.h'):
   for old,new in [('std::bit_cast<T>(', 'T8::GuestCast<T>('),('reinterpret_cast<T>(', 'T8::GuestCast<T>('),('reinterpret_cast<T*>(', 'T8::GuestCast<T*>('),('std::bit_cast<bool*>(', 'T8::GuestCast<bool*>(')]: x=x.replace(old,new)
  else:x=x.replace('std::bit_cast<T>(address << 8)','T8::GuestCast<T>(address << 8)')
  save(rel,x)
 exec(changes,ns)
 # Existing Switch memory shim under a distinct class name avoids native MemoryManager ODR collision.
 for rel in ['core/memory.h','t8_guest_memory.h']:
  x=(ROOT/'renderer/switch_videocore/include'/rel).read_text()
  x=x.replace('#ifdef __SWITCH__','#if ME1_PC_GUEST_ARENA && defined(T854_RENDER_TRANSLATION_UNIT)')
  if rel=='t8_guest_memory.h':x=x.replace('ME1_PC_GUEST_ARENA && defined(T854_RENDER_TRANSLATION_UNIT)','ME1_PC_GUEST_ARENA')
  if rel=='core/memory.h':
   x=x.replace('MemoryManager','GuestArenaMemoryManager')
  if rel=='core/memory.h':x=x.replace('#include_next \"core/memory.h\"','#include \"'+str(UP/'src/core/memory.h')+'\"')
  dest=inc/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(x)
 # Keep native MemoryManager distinct; only renderer-owned memory fields use the shim.
 for rel in ['video_core/buffer_cache/buffer_cache.h','video_core/renderer_vulkan/vk_rasterizer.h']:
  x=(UP/'src'/rel).read_text().replace('class MemoryManager;','class MemoryManager;\nclass GuestArenaMemoryManager;').replace('Core::MemoryManager* memory;','Core::GuestArenaMemoryManager* memory;')
  save(rel,x)
 # Preserve the native rasterizer access expression: this trial changes addressing only.
 rel='video_core/renderer_vulkan/vk_rasterizer.cpp'
 x=(src/rel).read_text().replace('SelectForceGeneralAccessMask(image.binding.is_target)',ns['changes'][rel][1][0]);(src/rel).write_text(x)
 p=src/'video_core/renderer_vulkan/vk_rasterizer.cpp'
 x=p.read_text();mark='    DebugState.IncDrawCall();'
 assert mark in x
 x=x.replace(mark,mark+'\n    static bool first_recorded=false; if(!first_recorded){first_recorded=true;std::fprintf(stderr,"T855_FIRST_DRAW_RECORDED indexed=%d CB0=0x%llx\\n",int(is_indexed),u64(regs.color_buffers[0].Address()));}',1);p.write_text(x)
 from t8_srt_overlay import generate
 generate(UP,save)
 p=inc/'shader_recompiler/ir/passes/srt_runtime.h';x=p.read_text().replace('#ifdef __SWITCH__','#if ME1_PC_GUEST_ARENA').replace('#ifndef __SWITCH__','#if !ME1_PC_GUEST_ARENA');p.write_text(x)
 # Fetch shader bridge from existing generator.
 block=script[script.index("rel='shader_recompiler/frontend/fetch_shader.cpp'"):script.index('def switch_or_pc_cache')]
 exec(block,dict(ns,root=OUT,patch=[]))
 p=h/'backend.cpp';s=p.read_text()
 s=s.replace('  std::filesystem::create_directories("sdmc:/me1/t8-cache");Common::Log::Setup("t8b");','')
 for anchor in [' if(!guest_base)return -EINVAL;', '  T8::guest_base=static_cast<u8*>(guest_base);', '  next->rasterizer->MapMemory(', '  invalidations.Open(Core::MemoryManager::ManagedMinimum,guest_size);']:
  pos=s.index(anchor); start=s.rfind('#ifdef __SWITCH__',0,pos);s=s[:start]+s[start:].replace('#ifdef __SWITCH__','#if defined(__SWITCH__) || ME1_PC_GUEST_ARENA',1)
 s=s.replace('Core::MemoryManager::ManagedMinimum','Core::Memory::ManagedMinimum')
 p.write_text(s)
 # Switch page tracking shim; native Windows frontend and renderer remain intact.
 block=script[script.index("switch('video_core/page_manager.cpp'"):script.index('for rel in [')]
 exec(block,dict(ns))
 # T856: deferred hook runs in the original top-level source directory.
 replacements='\n'.join('list(TRANSFORM bank_sources REPLACE "^src/'+r+'$" "'+str(src/r)+'")' for r in sources)
 hook='option(ME1_PC_GUEST_ARENA "PC bank using Switch shim" OFF)\nif(NOT ME1_PC_GUEST_ARENA)\nmessage(FATAL_ERROR "T855 hook requires explicit opt-in")\nendif()\nfunction(me1_t854_apply)\nget_target_property(bank_sources shadps4 SOURCES)\n'+replacements+'\nforeach(source IN LISTS bank_sources)\nif(source MATCHES "(video_core|shader_recompiler)/.*[.]cpp$" OR source MATCHES "(main|backend)[.]cpp$")\nset_source_files_properties(${source} TARGET_DIRECTORY shadps4 PROPERTIES COMPILE_DEFINITIONS T854_RENDER_TRANSLATION_UNIT=1)\nendif()\nendforeach()\nset_property(TARGET shadps4 PROPERTY SOURCES "${bank_sources}")\ntarget_include_directories(shadps4 BEFORE PRIVATE "'+str(inc)+'")\ntarget_compile_definitions(shadps4 PRIVATE ME1_PC_GUEST_ARENA=1)\nendfunction()\ncmake_language(DEFER DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}" CALL me1_t854_apply)\n'
 (OUT/'pc_arena.cmake').write_text(hook.replace('/mnt/v/','V:/'))
 (OUT/'recipe.json').write_text(json.dumps({'bank':'PC with Switch shim','base':'6ef07ac3','arena_default':False,'T351':False,'overlay_sources':sources,'commands':['wsl -d Ubuntu -- python3 /mnt/v/masseffect/e1-t772-win/tests/t772_windows/t854_prepare.py','powershell -NoProfile -File tests/t772_windows/t854_build.ps1 -Action Configure','python tests/t772_windows/t855_audit_build.py','powershell -NoProfile -File tests/t772_windows/t854_build.ps1','powershell -NoProfile -File tests/t772_windows/t854_run.ps1 (ONCE)','wsl -d Ubuntu -- python3 tests/t772_windows/t855_audit_run.py RUN_DIRECTORY']},indent=2))
if __name__=='__main__':
 prepare()
 for base in [OUT/'include',OUT/'src',OUT/'project']:
  for p in base.rglob('*'):
   if p.is_file():p.write_text(p.read_text().replace('/mnt/v/','V:/'))

