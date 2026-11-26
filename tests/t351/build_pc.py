"""Reuse T171 native T8 replay closure; replace exact27 cache sources only."""
import argparse,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--gc',choices=['0','1'],required=True);p.add_argument('--budget-mib',default='1');a=p.parse_args()
r=Path(__file__).resolve().parents[2];a.output.mkdir(parents=True,exist_ok=False)
base=Path('/home/icasula/e2-t272-nro27/out/t272/library-final/overlay')
import shutil
shutil.copytree(r/'renderer/switch_videocore/nro32',a.output/'overlay')
pcbuffer=a.output/'overlay/src/video_core/buffer_cache/buffer.cpp'
pcbuffer.write_text('#ifndef __SWITCH__\nstatic void t196_vma_begin(unsigned long long) {}\nstatic void t196_vma_end(int) {}\n#endif\n'+pcbuffer.read_text())
pcbuffer.write_text(pcbuffer.read_text()+'\n#ifndef __SWITCH__\nnamespace T249 { void t249_record(const Report&) {} }\nextern \"C\" int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t) { return 0; }\n#endif\n')
cs=json.loads(Path('/home/icasula/e3-t62-bank-20261125c/commands.json').read_text())
link=json.loads(Path('/home/icasula/e3-t171-bank/pc-commands.json').read_text())[-1][1]
commands=[]
for rel,name,old in [('renderer_vulkan/vk_scheduler.cpp','scheduler','CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_scheduler.cpp.o'),('renderer_vulkan/vk_master_semaphore.cpp','master','CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_master_semaphore.cpp.o'),('buffer_cache/buffer.cpp','buffer_impl','CMakeFiles/shadps4.dir/src/video_core/buffer_cache/buffer.cpp.o'),('buffer_cache/buffer_cache.cpp','buffer','/home/icasula/e3-t62-bank-20261125c/native/buffer.o'),('texture_cache/texture_cache.cpp','texture','/home/icasula/e3-t62-bank-20261125c/native/texture.o'),('renderer_vulkan/vk_instance.cpp','instance','CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_instance.cpp.o')]:
 c=next(x['command'].copy() for x in cs if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('/buffer.o'))
 c[1:1]=['-I'+str(a.output/'overlay/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),'-DT292_BUFFER_GC='+a.gc,'-DT292_BUDGET_MIB='+a.budget_mib,'-DT292_PC_BANK','-DME1_HOST_IMPORT_BUFFERS=1','-I'+str(r/'renderer/switch_videocore/include')]
 c[c.index('-c')+1]=str(a.output/'overlay/src/video_core'/rel);obj=str(a.output/(name+'.o'));c[c.index('-o')+1]=obj
 with (a.output/(name+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 commands.append(c);link=[obj if x==old else x for x in link]
# Real upstream PageManager; disable watcher updates only in the no-protection run.
page=Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core/page_manager.cpp').read_text()
page='#include <cstdlib>\n'+page
page=page.replace('    impl->UpdatePageWatchers<track, false>', '    if (!std::getenv("T292_PROTECTION")) return;\n    impl->UpdatePageWatchers<track, false>')
page=page.replace('    impl->UpdatePageWatchersForRegion<track, is_read>', '    if (!std::getenv("T292_PROTECTION")) return;\n    impl->UpdatePageWatchersForRegion<track, is_read>')
(a.output/'page.cpp').write_text(page)
c=next(x['command'].copy() for x in cs if '-c' in x.get('command',[]) and x['command'][x['command'].index('-o')+1].endswith('/page_manager.o'))
c[c.index('-c')+1]=str(a.output/'page.cpp');c[c.index('-o')+1]=str(a.output/'page.o')
with (a.output/'page.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
commands.append(c);link=[str(a.output/'page.o') if x=='/home/icasula/e3-t62-bank-20261125c/native/page_manager.o' else x for x in link]
main=Path('/home/icasula/e3-t171-bank/main.cpp').read_text()
main='#include "t351_host_import_plan.h"\n'+main
main=main.replace('auto* memory=Core::Memory::Instance();trace(', 'auto* memory=Core::Memory::Instance(); T351::test_host=(void*)0x400000; T351::test_bias=0x400000; T351::test_size=0x80000000ull-0x400000; trace(')
main=main.replace('extern Frontend::WindowSDL* g_window;', '#include "t292_budget.h"\nextern Frontend::WindowSDL* g_window;')
main=main.replace('  for(auto r:merged){', '  merged.push_back({0x6800000000,0x6802000000});\n  for(auto r:merged){')
main=main.replace('  const auto& info=', '  T292::bank_pending = true;\n  const auto& info=')
(a.output/'main.cpp').write_text(main)
c=json.loads(Path('/home/icasula/e3-t171-bank/pc-commands.json').read_text())
c=next(row[1].copy() for row in c if row[0]=='main')
c[1:1]=['-I'+str(a.output/'overlay/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),'-DT292_PC_BANK','-DT292_BUFFER_GC='+a.gc,'-DT292_BUDGET_MIB='+a.budget_mib,'-DME1_HOST_IMPORT_BUFFERS=1','-I'+str(r/'renderer/switch_videocore/include')]
c[c.index('-c')+1]=str(a.output/'main.cpp');c[c.index('-o')+1]=str(a.output/'main.o')
with (a.output/'main.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
commands.append(c);link=[str(a.output/'main.o') if x=='/home/icasula/e3-t171-bank/main.o' else x for x in link]
link[link.index('-o')+1]=str(a.output/'replay')
with (a.output/'link.log').open('w') as f:subprocess.run(link,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(a.output/'commands.json').write_text(json.dumps(commands+[link],indent=2))
print('T292_PC_BUILD_PASS')
