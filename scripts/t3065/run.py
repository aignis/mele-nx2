"""T3065 integrated VideoOut -> real capture/API FIFO -> Liverpool worker/marker.
Extracts the actual ProcessGraphics loop with Nop and ContextControl cases only;
all other opcode arms are excluded and abort if reached. Vulkan is controlled.
"""
from pathlib import Path
import subprocess,hashlib,json,tarfile,io,difflib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3065');B=Path('/tmp/me1-build/t3065');O.mkdir(parents=True,exist_ok=True);B.mkdir(parents=True,exist_ok=True)
G='/mnt/v/masseffect/me1-sw2/.git';PIN='7ef80ab78f452bf27c7e87fd7157eae975d463a1'
def blob(p):return subprocess.check_output(['git','--git-dir='+G,'show',PIN+':'+p]).decode()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
archive=subprocess.check_output(['git','--git-dir='+G,'archive',PIN,'runtime/switch/source','runtime/bare','renderer/base133/layers/01'])
with tarfile.open(fileobj=io.BytesIO(archive)) as t:t.extractall(B,filter='data')
backend=blob('renderer/base133/layers/01/backend.cpp');original=backend
header=B/'renderer/base133/layers/01/t3065_submit_class.h';header.write_bytes((W/'scripts/t3065/t3065_submit_class.h').read_bytes())
backend=backend.replace('#include "t2538_indirect_owner.h"','#include "t2538_indirect_owner.h"\n#include "t3065_submit_class.h"')
old='out.live_indirect=commands->has_indirect && commands->live;'
new='''bool protected_inline=!commands->live;
  for(const auto& c:out.c)protected_inline=protected_inline && c.dwords==0;
  for(const auto& d:out.d)protected_inline=protected_inline && T3065::Protected({d.words,d.dwords});
  // All other classes retain synchronous CP ownership, including unknown direct packets.
  out.live_indirect=!protected_inline;'''
assert old in backend;backend=backend.replace(old,new)
patch=''.join(difflib.unified_diff(original.splitlines(True),backend.splitlines(True),fromfile='a/renderer/base133/layers/01/backend.cpp',tofile='b/renderer/base133/layers/01/backend.cpp'))
patch+=''.join(difflib.unified_diff([],header.read_text(encoding='utf-8-sig').splitlines(True),fromfile='/dev/null',tofile='b/renderer/base133/layers/01/t3065_submit_class.h'))
(O/'backend.patch').write_text(patch);(W/'scripts/t3065/backend.patch').write_text(patch)
(B/'renderer/base133/layers/01/backend.cpp').write_text(backend)
# Existing audited runtime/backend bank supplies type scaffolding, never its PM4 decoder.
source=Path('/mnt/v/masseffect/me1-sw2/out/t3056/backend-bank.cpp');assert sha(source)=='acfae70cf7e6297ed279dc759daec68e983b5e0335e601bc3acef020a445727b';cpp=source.read_text().split('struct Result {')[0]
cpp=cpp.replace(cpp.splitlines()[2] if False else '#include "/tmp/me1-build/t3056/runtime/switch/source/lift_t633_queue.h"','#include "'+str(B/'runtime/switch/source/lift_t633_queue.h')+'"')
# Replace actual production FIFO/capture/submit functions, preserving test-only output tail.
for key in ['class ApiFifo {','struct CapturedSubmit {','extern "C" int lift_vc_submit_gfx_capture(','extern "C" int lift_vc_submit_gfx(']:cpp=cpp.replace(block(cpp,key),block(backend,key))
cpp='#include <cstring>\n#include "t3065_submit_class.h"\n'+cpp
# Selected production PM4 header types and case arms, not a handwritten interpreter.
U=Path('/home/icasula/e3-t5-f952-20261123/upstream');types=(U/'src/video_core/amdgpu/pm4_cmds.h').read_text();op=(U/'src/video_core/amdgpu/pm4_opcodes.h').read_text()
prefix=types[types.index('enum class PM4ShaderType'):types.index('// Write the PM4 header')]
nop=block(types,'struct PM4CmdNop')+';'
# Minimal selected enum is copied from upstream whole enum; bitfield template exact.
enum=block(op,'enum class PM4ItOpcode')+';'
bitfield=(B/'bit_field.h');bitfield.write_text((W/'renderer/base133/base/common/bit_field.h').read_text())
pm4='#include "bit_field.h"\nusing u8=uint8_t;\nnamespace AmdGpu {\n'+enum+'\n'+prefix+'\n'+nop+'\n}\n'
pos=cpp.index('namespace AmdGpu {');cpp=cpp[:pos]+pm4+cpp[pos:]
# Marker sink is the observation point of real Nop branch; copies bytes before return.
cpp=cpp.replace('std::atomic<bool> allowed[4]{};', 'std::vector<std::string> markers;\nstd::atomic<bool> allowed[4]{};')
cpp=cpp.replace('void InvalidateMemory(u64,size_t){++invalidates;}', 'void ScopeMarkerBegin(std::string_view s,bool){markers.emplace_back(s);}void ScopeMarkerEnd(bool){}void ScopedMarkerInsertColor(std::string_view,uint32_t,bool){assert(false);}void InvalidateMemory(u64,size_t){++invalidates;}')
cpp=cpp.replace('enum class InterruptId{GpuIdle}', 'enum class InterruptId{GpuIdle,GfxFlip}')
# Retain exact production coroutine loop, except unselected opcode arms and CE block.
liverpool=blob('renderer/base133/layers/09/liverpool.cpp');graphics=block(liverpool,'Liverpool::Task Liverpool::ProcessGraphics(')
start=graphics.index('    cblock.Reset();');end=graphics.index('    const bool host_markers_enabled',start)
graphics=graphics[:start]+'    Probe probe;while(!gate)std::this_thread::yield();\n    Task ce_task{};assert(ccb.empty());\n'+graphics[end:]
graphics=graphics.replace('EmulatorSettings.IsVkHostMarkersEnabled()','true').replace('EmulatorSettings.IsVkGuestMarkersEnabled()','true')
a=graphics.index('            case PM4ItOpcode::Nop:');z=graphics.rindex('            dcb = NextPacket')
cases=block(graphics[a:],'case PM4ItOpcode::Nop:')+'\n'+block(graphics[a:],'case PM4ItOpcode::ContextControl:')+'\n default: assert(false);\n            }\n'
graphics=graphics[:a]+cases+graphics[z:]
graphics=graphics[:-1]+'    co_return;\n}'
# End-of-CE code is unreachable (empty CCB); keep Reset/handle sequence.
macros='''
#define FIBER_ENTER(...) ((void)0)
#define FIBER_EXIT ((void)0)
#define RESUME_GFX(task) task.handle.resume()
#define YIELD_GFX() co_yield {}
namespace AmdGpu {
static std::span<const u32> NextPacket(std::span<const u32> w,size_t n){assert(n<=w.size());return w.subspan(n);}
'''
# Replace entire old controlled Read/ProcessGraphics with declaration; append real selected body.
a=cpp.index(' void Read(');z=cpp.index(' Task ProcessSubmitDone();',a);cpp=cpp[:a]+' Task ProcessGraphics(std::span<const u32>,std::span<const u32>);\n'+cpp[z:]
cpp += macros+graphics+'\n}\n'
# Runtime symbols come from the actual C units, not mocked completion callbacks.
cpp=cpp.replace('std::atomic<unsigned> presented{};', 'std::atomic<bool> allow_second{};std::atomic<unsigned> presented{};')
cpp=cpp.replace('++presented;completion->Complete(true);', '++presented;if(presented==2)while(!allow_second)std::this_thread::yield();std::fprintf(stdout,"TRACE completion sequence=%llu ticket=%llu\\n",(unsigned long long)completion->flip.sequence,(unsigned long long)completion->ticket);completion->Complete(true);completion->Complete(true);')
cpp += (W/'scripts/t3065/driver.inc').read_text(encoding='utf-8-sig')
for key in ['void Liverpool::Process(std::stop_token','u64 Liverpool::SubmitOwnedGfx(']:assert block(cpp,key)==block(liverpool,key),key
(B/'bank.cpp').write_text(cpp);(O/'bank.cpp').write_text(cpp)
flags=['-O1','-g','-pthread','-fsanitize=address,undefined','-fno-omit-frame-pointer','-DLIFT_VIDEOCORE','-DLIFT_VIDEOOUT_TEST','-D_POSIX_C_SOURCE=200809L','-I'+str(B/'runtime/switch/source'),'-I'+str(B/'runtime/bare'),'-I'+str(B/'renderer/base133/layers/01'),'-I'+str(B)]
commands=[]
def run(name,cmd):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(O/(name+'.log')).write_text(p.stdout+p.stderr);commands.append(dict(name=name,command=cmd,returncode=p.returncode));print(name,p.returncode,flush=True);assert p.returncode==0,(name,p.stderr[-3500:])
objects=[]
for name in ['lift_videoout','lift_render_job','lift_videocore_bridge']:
 obj=B/(name+'.o');run(name,['clang-19','-std=c11',*flags,'-c',str(B/'runtime/switch/source'/(name+'.c')),'-o',str(obj)]);objects.append(str(obj))
run('compile',['clang++-19','-std=c++23',*flags,str(B/'bank.cpp'),*objects,'-o',str(B/'bank')])
run('bank',[str(B/'bank')])
(O/'result.json').write_text(json.dumps(dict(task='T3065',status='PASS_SELECTED_REAL_PATH_LOCAL',source_pin=PIN,commands=commands,generated_bank_sha256=sha(O/'bank.cpp'),delta_sha256=sha(O/'backend.patch'),fixture_base_sha256=sha(source),upstream_pm4_sha256=sha(U/'src/video_core/amdgpu/pm4_cmds.h'),scope='Production capture/FIFO/ownership/ticket worker and runtime VideoOut path. Production ProcessGraphics Nop/ContextControl arms and packet loop; other arms excluded. Test gate and controlled Vulkan marker/output tail; not full renderer or physical proof.'),indent=2)+'\n')
