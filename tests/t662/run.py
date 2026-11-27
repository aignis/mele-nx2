#!/usr/bin/env python3
"""Real Vulkan integration gate with exact production fragments.
The fixture provides a minimal device/rasterizer shell, not the full game.
PM4 packet, EOS case, priority enqueue, wait/stop loop and submit-success guard
are extracted without rewriting their bodies. Payload allocation has explicit
invalidate; this does not prove arbitrary guest-arena noncoherent visibility.
"""
from pathlib import Path
import subprocess,json,os,sys,hashlib,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
r=Path(__file__).resolve().parents[2];out=r/'out/t662/pc';out.mkdir(parents=True,exist_ok=True)
u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
sys.path.insert(0,str(r/'scripts'));from t662_eos_overlay import transform
sources={}
def function(text,signature):
 a=text.index(signature);brace=text.index('{',a);depth=1;b=brace+1
 while depth:
  if text[b]=='{':depth+=1
  elif text[b]=='}':depth-=1
  b+=1
 return text[a:b]
def emit(name,text,source):
 (out/name).write_text(text+'\n');sources[name]={'source':source,'sha256':hashlib.sha256(text.encode()).hexdigest()}
pm4=(u/'src/video_core/amdgpu/pm4_cmds.h').read_text()
emit('packet.inc',function(pm4,'struct PM4CmdEventWriteEos')+';',str(u/'src/video_core/amdgpu/pm4_cmds.h'))
eop='\n'.join(function(pm4,k)+';' for k in ['enum class InterruptSelect','enum class DataSelect','struct PM4CmdEventWriteEop'])
emit('eop-packet.inc',eop,str(u/'src/video_core/amdgpu/pm4_cmds.h'))
h=(u/'src/video_core/renderer_vulkan/vk_scheduler.h').read_text()
emit('enqueue.inc',function(h,'void DeferPriorityOperation('),str(u/'src/video_core/renderer_vulkan/vk_scheduler.h'))
s=(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text()
emit('worker.inc',function(s,'void Scheduler::PriorityPendingOpsThread('),str(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp'))
guard=next(line.strip() for line in s.splitlines() if 'ASSERT_MSG(submit_result == vk::Result::eSuccess' in line)
emit('submit_check.inc',guard,str(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_scheduler.cpp'))
base=Path('/home/icasula/e3-t529-nro49-build/tree/video_core/amdgpu/liverpool.cpp')
s=transform(base.read_text());a=s.index('            case PM4ItOpcode::EventWriteEos:');b=s.index('            case PM4ItOpcode::EventWriteEop:',a)
emit('case.inc',s[a:b],str(r/'scripts/t662_eos_overlay.py'))
a=s.index('            case PM4ItOpcode::EventWriteEop:');b=s.index('            case PM4ItOpcode::DmaData:',a)
emit('eop-case.inc',s[a:b],str(base))
gds=r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp'
emit('gds.inc',function(gds.read_text(),'u32 Rasterizer::ReadDataFromGds('),str(gds))
(out/'fragments.json').write_text(json.dumps(sources,indent=2)+'\n')
cmd=['g++','-std=c++23','-O2','-g','-pthread','-DVULKAN_HPP_NO_CONSTRUCTORS','-I'+str(u/'externals/vulkan-headers/include'),'-I'+str(u/'src'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(out),str(r/'tests/t662/probe.cpp'),'-lvulkan','-o',str(out/'probe')]
p=subprocess.run(cmd,capture_output=True,text=True);(out/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-4000:]
layer=Path('/home/icasula/e3-t507-tools/root/usr')
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu'))
p=subprocess.run([str(out/'probe')],env=env,capture_output=True,text=True,timeout=25);(out/'vulkan.log').write_text(p.stdout+p.stderr);print(p.stdout,p.stderr[-1500:]);assert p.returncode==0,p.returncode
assert 'T662 VULKAN PASS' in p.stdout
assert 'VUID-' not in p.stdout+p.stderr and 'Validation Error' not in p.stdout+p.stderr
(out/'result.json').write_text(json.dumps({'status':'PASS','validation':'PASS','fragments':sources,'command':cmd,'noncoherent_exercised':'noncoherent=1' in p.stdout,'pending_guarantee':'Arbitrary imported-arena GPU-to-CPU cache invalidation is not established by this gate.'},indent=2)+'\n')

cmd=['cc','-std=c11','-D_GNU_SOURCE','-O2',str(r/'tests/t662/overlay.c'),str(r/'runtime/switch/source/lift_overlay.c'),'-o',str(out/'overlay')]
subprocess.run(cmd,check=True);subprocess.run([str(out/'overlay')],check=True)
print('T662 OVERLAY navigation PASS')
