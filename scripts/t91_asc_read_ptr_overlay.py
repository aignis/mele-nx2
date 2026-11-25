"""Protect ProcessCompute ring progress on top of T86; opt-in only."""
from pathlib import Path
import sys,shutil,re
source=Path(sys.argv[1]);out=Path(sys.argv[2]);shutil.copytree(source,out)
f=out/'src/video_core/amdgpu/liverpool.cpp';cp=f.read_text()
pattern=r'\*queue.read_addr \+= (acb.size\(\)|next_dw_off);\s*\*queue.read_addr %= queue.ring_size_dw;'
def replace(m):
 delta=m.group(1)
 return """{
 const u32 increment=DELTA;
 u32*const read_addr=queue.read_addr;
 const u32 ring_size=queue.ring_size_dw;
 const uint64_t address=CompletionAddress(read_addr);
 auto progress=std::make_shared<T8::CpCompletion>(address,4,"CP ASC read_ptr publication");
#ifdef T91_READ_PTR_TEST
 t91_read_ptr_pending(address,increment);
#endif
 const auto publish=[&]{
#ifdef T91_READ_PTR_TEST
 t91_read_ptr_publication(address,increment);
#endif
  auto*memory=Core::Memory::Instance();
  // Read only after the previous GPU bytes have been downloaded, with admission
  // closed throughout this read/modify/write. Preserve both original stores.
  u32 value=*read_addr;
  const auto write=[&](u32 data){
   if(!memory->TryWriteBacking(read_addr,&data,4))memcpy(read_addr,&data,4);
#ifdef T91_READ_PTR_TEST
   t91_read_ptr_store(address,data);
#endif
  };
  value+=increment;write(value);value%=ring_size;write(value);
  if(rasterizer)rasterizer->InvalidateMemory(address,4);
  progress->MarkPublished();
#ifdef T91_READ_PTR_TEST
 t91_read_ptr_done(address,increment);
#endif
 };
 if(rasterizer)for(;;){
  auto prepared=rasterizer->PublishCpCompletion(address,4,publish);
  while(prepared.wait_for(std::chrono::nanoseconds(0))!=std::future_status::ready){YIELD_ASC(vqid);}
  auto result=prepared.get();if(!result.error)break;if(result.error!=EBUSY)abort();YIELD_ASC(vqid);
 }else{
  while(!progress->TryEnter()){YIELD_ASC(vqid);}
  publish();progress->Retire();
 }
 }""".replace('DELTA',delta)
cp,count=re.subn(pattern,replace,cp);assert count==6,count
cp=cp.replace('namespace AmdGpu {','''#ifdef T91_READ_PTR_TEST
extern "C" void t91_read_ptr_pending(uint64_t,uint32_t);
extern "C" void t91_read_ptr_publication(uint64_t,uint32_t);
extern "C" void t91_read_ptr_store(uint64_t,uint32_t);
extern "C" void t91_read_ptr_done(uint64_t,uint32_t);
#endif
namespace AmdGpu {''')
f.write_text(cp)
