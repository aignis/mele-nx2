#!/usr/bin/env python3
from pathlib import Path
import ast,hashlib,json,os,signal,struct,subprocess,sys
repo=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);assert not out.exists();out.mkdir(parents=True)
overlay=out/'overlay';env=dict(os.environ,T8_OVERLAY_ROOT=str(overlay),T8_DRAIN_OVERLAY_INPUT=str(repo/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY='/home/icasula/e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a')
p=subprocess.run(['python3',str(repo/'scripts/t8_prepare_overlay.py')],env=env,capture_output=True,text=True);(out/'overlay.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
header=(overlay/'include/video_core/buffer_cache/buffer.h').read_text();cpp=(overlay/'src/video_core/buffer_cache/buffer.cpp').read_text()
a=header.index('enum class MemoryUsage');b=header.index('};',a)+2;enum=header[a:b]
a=header.index('struct UniqueBuffer');b=header.index('\n};',a)+3;declaration=header[a:b]
a=cpp.index('[[nodiscard]] VkMemoryPropertyFlags MemoryUsagePreferredVmaFlags');b=cpp.index('\nBuffer::Buffer(',a);definitions=cpp[a:b]
# Original Create comes verbatim from the G3 replacement literal pinned by a51363f2.
source=subprocess.check_output(['git','show','a51363f2:scripts/t8_gc_g3_overlay.py'],cwd=repo,text=True)
original=next(node.value.value for node in ast.walk(ast.parse(source)) if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str) and node.value.value.startswith('VkResult UniqueBuffer::Create'))
start=definitions.index('VkResult UniqueBuffer::Create');negative=definitions[:start]+original+'\n'
pre='#include <utility>\n#include <vulkan/vulkan.hpp>\n#include <vk_mem_alloc.h>\n#include "t8_buffer_fatal_diag.cpp"\nnamespace VideoCore {\n'
upstream=Path('/home/icasula/e3-t5-f952-20261123/upstream')
flags=['-std=c++20','-O2','-g','-Wall','-Wextra','-Werror','-Wno-missing-field-initializers','-DVULKAN_HPP_NO_CONSTRUCTORS','-DVULKAN_HPP_DISPATCH_LOADER_DYNAMIC=1','-DVULKAN_HPP_NO_EXCEPTIONS','-I'+str(upstream/'externals/vulkan-headers/include'),'-I'+str(upstream/'externals/vma/include'),'-I'+str(overlay/'include')]
commands=[];results=[]
for variant,body in [('fixed',definitions),('negative-a513',negative)]:
 folder=out/variant;folder.mkdir();(folder/'generated_unique.inc').write_text(pre+enum+'\n'+declaration+'\n'+body+'\n}\n')
 cmd=['g++',*flags,'-I'+str(folder),str(repo/'tests/buffer_fatal/fixture.cpp'),'-Wl,--wrap=abort','-Wl,--wrap=write','-Wl,--wrap=fsync','-o',str(folder/'test')];commands.append(cmd)
 p=subprocess.run(cmd,capture_output=True,text=True);(folder/'build.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
 for cause in ['vma','bda']:
  run=folder/cause;run.mkdir();(run/'sdmc:/me1').mkdir(parents=True);state=run/'state.bin'
  p=subprocess.run([str(folder/'test'),cause,str(state)],cwd=run,capture_output=True,text=True);(run/'process.log').write_text(p.stdout+p.stderr)
  values=struct.unpack('10i',state.read_bytes());row=dict(zip(['attempts','queries','destroys','returned','published','used','sync_attempts','sync_completed','empty_at_stop','live'],values));row.update(variant=variant,cause=cause,rc=p.returncode)
  if variant=='fixed':
   assert p.returncode==-signal.SIGABRT,row
   assert row['attempts']==1 and row['returned']==row['published']==row['used']==0 and row['empty_at_stop']==1,row
   assert row['destroys']==(cause=='bda') and row['live']==0 and row['queries']==(cause=='bda'),row
   assert row['sync_completed'] >= (2 if cause=='vma' else 1),row
   fatal=(run/'sdmc:/me1/t8-buffer-fatal.log').read_text();assert fatal.endswith('stop=abort\n') and 'build=0123456789abcdef0123456789abcdef run=11111111111111112222222222222222' in fatal
   rich=(run/'sdmc:/me1/t8-oom.log').read_text()
   if cause=='vma':assert 'cause=vma_create vk_result_available=1 vk_result=-1' in fatal and 'result_u32=4294967295' in rich
   else:assert 'cause=bda_zero vk_result_available=0' in fatal and 'vk_result=' not in fatal and not rich
  else:assert p.returncode==0 and row['returned']==row['published']==row['used']==1 and row['attempts']==1,row
  results.append(row)
(out/'commands.json').write_text(json.dumps(commands,indent=2));(out/'results.json').write_text(json.dumps(results,indent=2));print(json.dumps(results,indent=2))
