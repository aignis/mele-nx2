"""T93 optional HLE initialization integration atop T91."""
from pathlib import Path
import sys,shutil
source=Path(sys.argv[1]);up=Path(sys.argv[2]);header=Path(sys.argv[3]);out=Path(sys.argv[4]);shutil.copytree(source,out)
f=out/'src/video_core/amdgpu/liverpool.cpp';cp=f.read_text()
addition='''
void Liverpool::InitializeAscReadPointer(u32* target){
 const uint64_t address=CompletionAddress(target);
 auto initialization=std::make_shared<T8::CpCompletion>(address,4,"ASC map initialization");
 // HLE admission must be released before requesting the exclusive publication.
 // The pending token and caller frame retain the target until it has completed.
 T8::GuestIdleWait idle("ASC map initialization wait");
 const auto publish=[&]{
  const u32 zero=0;auto*memory=Core::Memory::Instance();
  if(!memory->TryWriteBacking(target,&zero,4))memcpy(target,&zero,4);
  if(rasterizer)rasterizer->InvalidateMemory(address,4);
  initialization->MarkPublished();
#ifdef T93_CREATE_TEST
  t93_zero_written(address);
#endif
 };
 if(rasterizer)for(;;){
  auto result=rasterizer->PublishCpCompletion(address,4,publish).get();
  if(!result.error)break;if(result.error!=EBUSY)abort();std::this_thread::yield();
 }else{
  while(!initialization->TryEnter())std::this_thread::yield();
  publish();initialization->Retire();
 }
}
'''
cp=cp.replace('namespace AmdGpu {','''#ifdef T93_CREATE_TEST
extern "C" void t93_zero_written(uint64_t);
#endif
namespace AmdGpu {''')
# Two target branches share the same declaration in the selected header.
assert cp.count('void Liverpool::SubmitGfx(')==2
cp=cp.replace('void Liverpool::SubmitGfx(',addition+'\nvoid Liverpool::SubmitGfx(');f.write_text(cp)
h=header.read_text();needle='    void SubmitAsc(u32 gnm_vqid, std::span<const u32> acb);';assert needle in h
h=h.replace(needle,needle+'\n    void InitializeAscReadPointer(u32* target);');f=out/'include/video_core/amdgpu/liverpool.h';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(h)
s=(up/'src/core/libraries/gnmdriver/gnmdriver.cpp').read_text();old='    *queue.read_addr = 0u;';assert s.count(old)==1;s=s.replace(old,'    liverpool->InitializeAscReadPointer(queue.read_addr);')
f=out/'src/core/libraries/gnmdriver/gnmdriver.cpp';f.parent.mkdir(parents=True,exist_ok=True);f.write_text(s)
