import json,shutil,hashlib,subprocess,difflib
from pathlib import Path
O=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-gpu-fixed'); B=O.with_name('124-terminal-gpu'); P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
shutil.copytree(B,O,dirs_exist_ok=True)
s=O/'source';p=s/'t196_buffer_diag.cpp';old=p.read_text();new=old.replace(' const auto b=T514::Capture();const auto m=T198::Capture();',''' if(T514::budget_lock.test_and_set(std::memory_order_acquire))
  return TerminalGPU::Unavailable(output,capacity);
 const auto b=T514::budget;
 T514::budget_lock.clear(std::memory_order_release);
 const auto m=T198::Capture();''');assert new!=old;p.write_text(new)
p=s/'terminal_gpu.h';oldh=p.read_text();newh=oldh.replace('struct Values {','''// Contention is not an empty budget: omit all numerical samples.
inline size_t Unavailable(char* out,size_t capacity){
 if(!out || !capacity)return 0;
 int n=snprintf(out,capacity,"gpu_valid=0 gpu_state=unavailable reason=budget_contended truncated=0");
 if(n<0){out[0]=0;return 0;}
 if(size_t(n)>=capacity){constexpr char suffix[]=" truncated=1";if(capacity>sizeof suffix)std::memcpy(out+capacity-sizeof suffix,suffix,sizeof suffix);return capacity-1;}
 return size_t(n);
}
struct Values {''');p.write_text(newh)
(O/'fix.patch').write_text(''.join(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n,a,b in [('t196_buffer_diag.cpp',old,new),('terminal_gpu.h',oldh,newh)]))
# Complete delta is relative to the exact 122, with the original new headers shipped in source/.
r=Path('/home/icasula/e2-t1404-merged/source');names=['t196_buffer_diag.cpp','image.cpp','vk_instance.cpp','vk_master_semaphore.cpp','vk_scheduler.cpp']
(O/'delta.patch').write_text(''.join(''.join(difflib.unified_diff((r/n).read_text().splitlines(True),(s/n).read_text().splitlines(True),fromfile='a/'+n,tofile='b/'+n)) for n in names))
receipt=json.loads((B/'receipt.json').read_text());row=next(v for v in receipt['objects'] if 'buffer.cpp.o' in v['member']);c=[v.replace('/home/icasula/e3-t1445-terminal-v2',str(O)) for v in row['command']]
with (O/(row['member']+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
subprocess.run([P+'ar','rD',str(O/'libshadps4_videocore_sw2.a'),str(O/row['member'])],check=True);subprocess.run([P+'ranlib','-D',str(O/'libshadps4_videocore_sw2.a')],check=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
row.update(command=c,sha256=sha(O/row['member']));receipt.update(task='T1451 (captura sin espera)',blocked_archive_sha256=sha(B/'libshadps4_videocore_sw2.a'),archive_sha256=sha(O/'libshadps4_videocore_sw2.a'));(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
print('Switch buffer rebuilt',receipt['archive_sha256'])
