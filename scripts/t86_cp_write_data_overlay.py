"""Opt-in WRITE_DATA admission on the complete T85 overlay; activation stays off."""
from pathlib import Path
import sys,shutil
source=Path(sys.argv[1]);out=Path(sys.argv[2]);shutil.copytree(source,out)
f=out/'src/video_core/amdgpu/liverpool.cpp';cp=f.read_text()
def end(text,start):
 i=text.index('{',start)+1;n=1
 while n:
  if text[i]=='{':n+=1
  elif text[i]=='}':n-=1
  i+=1
 return i
start=0;count=0
while (a:=cp.find('case PM4ItOpcode::WriteData: {',start))>=0:
 b=end(cp,a);yld='YIELD_ASC(vqid)' if cp.rfind('Liverpool::ProcessCompute(',0,a)>cp.rfind('Liverpool::ProcessGraphics(',0,a) else 'YIELD_GFX()'
 body="""case PM4ItOpcode::WriteData: {
 const auto* packet=reinterpret_cast<const PM4CmdWriteData*>(header);
 ASSERT(packet->dst_sel.Value()==2 || packet->dst_sel.Value()==5);
 if(packet->wr_one_addr.Value()){UNREACHABLE();}
 const uint32_t bytes=(header->type3.count.Value()-2)*4;
 void* const target=packet->Address<void*>();
 const uint64_t address=CompletionAddress(target);
 // Own the payload before any yield: the submitting thread may reuse its buffer.
 const std::vector<u32> data(packet->data,packet->data+bytes/4);
 auto completion=std::make_shared<T8::CpCompletion>(address,bytes,"CP WRITE_DATA publication");
#ifdef T86_WRITE_DATA_TEST
 t86_write_pending(address,bytes);
#endif
 const auto publish=[&]{
#ifdef T86_WRITE_DATA_TEST
 t86_write_publication(address,bytes);
#endif
  auto*memory=Core::Memory::Instance();
  if(bytes&&!memory->TryWriteBacking(target,data.data(),bytes))memcpy(target,data.data(),bytes);
  if(rasterizer&&bytes)rasterizer->InvalidateMemory(address,bytes);
  completion->MarkPublished();
#ifdef T86_WRITE_DATA_TEST
 t86_write_done(address,bytes);
#endif
 };
 if(rasterizer)for(;;){
  auto prepared=rasterizer->PublishCpCompletion(address,bytes,publish);
  while(prepared.wait_for(std::chrono::nanoseconds(0))!=std::future_status::ready){YIELD;}
  auto result=prepared.get();if(!result.error)break;if(result.error!=EBUSY)abort();YIELD;
 }else{
  while(!completion->TryEnter()){YIELD;}
  publish();completion->Retire();
 }
 break;}
""".replace('YIELD',yld)
 cp=cp[:a]+body+cp[b:];start=a+len(body);count+=1
assert count==4,count
# Place hooks after the includes so fixed width types are defined.
cp=cp.replace('namespace AmdGpu {','''#ifdef T86_WRITE_DATA_TEST
extern "C" void t86_write_pending(uint64_t,uint32_t);
extern "C" void t86_write_publication(uint64_t,uint32_t);
extern "C" void t86_write_done(uint64_t,uint32_t);
#endif
namespace AmdGpu {''')
f.write_text(cp)
