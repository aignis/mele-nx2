import argparse,json,hashlib,shutil,subprocess,difflib
from pathlib import Path
R=Path('/home/icasula/e2-t1404-merged');P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
a=argparse.ArgumentParser();a.add_argument('--out',type=Path,required=True);x=a.parse_args();o=x.out;o.mkdir(parents=True,exist_ok=False);src=o/'source';shutil.copytree(R/'source',src)
identity=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve/identity-effective.json').read_text());base=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/candidate-inputs/libshadps4_videocore_sw2.a');assert sha(base)==identity['archive_sha256']
bindings=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve/source-object-binding.json').read_text());changed_names=['buffer.cpp','image.cpp','vk_instance.cpp','vk_master_semaphore.cpp','vk_scheduler.cpp']
for row in bindings:
 if row['source'] in changed_names:assert sha(src/row['source'])==row['source_sha256']
for n in ['terminal_gpu.h','terminal_record.h','terminal_gpu_snapshot.h']:shutil.copy2(Path(__file__).with_name(n),src/n)
p=src/'t196_buffer_diag.cpp';s=p.read_text();s='#include "terminal_gpu.h"\n#include "t8_diag_switches.h"\n'+s
s=rep(s,' if(result==VK_ERROR_OUT_OF_DEVICE_MEMORY) Blackbox116::Dump',' TerminalGPU::Reservation(admitted,int(result),info->allocationSize,info->memoryTypeIndex);\n if(result==VK_ERROR_OUT_OF_DEVICE_MEMORY) Blackbox116::Dump')
s=rep(s,'extern "C" void t196_vma_end(int32_t result) {','extern "C" void t196_vma_end(int32_t result) {\n TerminalGPU::Vma(result,request_size);')
s+='''
extern "C" size_t lift_terminal_gpu_snapshot(char* output,size_t capacity){
 const auto b=T514::Capture();const auto m=T198::Capture();
 TerminalGPU::Values v{b.total_limit,b.host_visible_limit,b.total_committed,b.host_visible_committed,b.rejected,b.accounting_errors,m.live,m.peak,m.returned,m.errors,b.initialized,T8::Diag::Get(T8_DIAG_GC)};
 return TerminalGPU::Format(output,capacity,v);
}
extern "C" void lift_terminal_gpu_initialized(){
 char line[2048];int prefix=snprintf(line,sizeof line,"ns=%llu ",(unsigned long long)lift_terminal_clock_ns());
 if(prefix<0 || size_t(prefix)>=sizeof line)return;
 auto n=lift_terminal_gpu_snapshot(line+prefix,sizeof line-size_t(prefix));
 lift_terminal_record("gpu.initialized",line,size_t(prefix)+n);
}
''';p.write_text(s)
p=src/'image.cpp';s='#include "terminal_gpu.h"\n'+p.read_text();s=rep(s,'        // Query only after the first OOM;', '        TerminalGPU::Vma(int(result),0);\n        TerminalGPU::Image(int(result),0);\n        // Query only after the first OOM;');p.write_text(s)
p=src/'vk_instance.cpp';s='#include "terminal_gpu.h"\n'+p.read_text();s=s.replace('    const VmaVulkanFunctions functions = {','    lift_terminal_gpu_initialized();\n    const VmaVulkanFunctions functions = {',1);# Both PC and Switch functions exist; only selected Switch is instrumented.
s=s.replace('    if (device_result != vk::Result::eSuccess) {','    TerminalGPU::Error("gpu.create_device",int(device_result));\n    if (device_result != vk::Result::eSuccess) {',1);s=s.replace('    VA1354::allocator_bda = result==VK_SUCCESS', '    TerminalGPU::Error("gpu.vma.allocator",int(result));\n    VA1354::allocator_bda = result==VK_SUCCESS',1);p.write_text(s)
p=src/'vk_master_semaphore.cpp';s='#include "terminal_gpu.h"\n'+p.read_text();s=rep(s,'    ASSERT_MSG(semaphore_result == vk::Result::eSuccess,','    TerminalGPU::Error("gpu.create_semaphore",int(semaphore_result));\n    ASSERT_MSG(semaphore_result == vk::Result::eSuccess,');s=s.replace('        if(counter_result==vk::Result::eErrorDeviceLost)', '        TerminalGPU::Error("gpu.counter",int(counter_result));\n        if(counter_result==vk::Result::eErrorDeviceLost)',1);s=rep(s,'    if(result==vk::Result::eSuccess) Blackbox116::Observed','    TerminalGPU::Error("gpu.wait",int(result));\n    if(result==vk::Result::eSuccess) Blackbox116::Observed');p.write_text(s)
p=src/'vk_scheduler.cpp';s='#include "terminal_gpu.h"\n'+p.read_text();s=s.replace('        if (result != VK_SUCCESS) continue;', '        TerminalGPU::Error("gpu.timestamp_query",int(result));\n        if (result != VK_SUCCESS) continue;',1);anchor='    if (submit_result == vk::Result::eSuccess) T351::Submitted();';s=s.replace(anchor,'    TerminalGPU::Error("gpu.submit",int(submit_result));\n'+anchor,1);p.write_text(s)
modified=['t196_buffer_diag.cpp','image.cpp','vk_instance.cpp','vk_master_semaphore.cpp','vk_scheduler.cpp'];(o/'delta.patch').write_text(''.join(''.join(difflib.unified_diff((R/'source'/n).read_text().splitlines(True),(src/n).read_text().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in modified))
rows=json.loads((R/'merged-receipt.json').read_text())['objects'];built=[]
for row in rows:
 c=row['command'].copy();name=Path(c[c.index('-c')+1]).name
 if name not in changed_names:continue
 c.insert(1,'-I'+str(src));c[c.index('-c')+1]=str(src/name);c[c.index('-o')+1]=str(o/row['member']);c[c.index('-MF')+1]=str(o/row['member'])+'.d'
 with (o/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
 assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(o/row['member'])],text=True)
 built.append(dict(member=row['member'],command=c,sha256=sha(o/row['member'])))
lib=o/base.name;shutil.copy2(base,lib);subprocess.run([P+'ar','rD',str(lib),*[str(o/v['member']) for v in built]],check=True);subprocess.run([P+'ranlib','-D',str(lib)],check=True)
(o/'receipt.json').write_text(json.dumps(dict(task='T1445 (registro grafico permanente)',base122_archive_sha256=sha(base),base122_build=identity['build_id'],objects=built,archive_sha256=sha(lib)),indent=2));print('PASS',sha(lib))
